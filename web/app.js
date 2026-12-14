import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { upgrade, screenMaterial, screenFrame } from './materials.js';
import { buildRoom } from './room.js';

// What each variation is, in docs/design.md's own lines.
const CENTERS = {
  leaf: { name: 'Leaf', say: 'Three hardwood leaves lift out.', part: 'Leaves' },
  turn: { name: 'Turn', say: 'The whole center is one slab that turns over.', part: 'Slab' },
};
const SEATS = {
  fold: { name: 'Fold', say: 'A strip of the top is a hinged lid with the screen inside it.', part: 'Lids', kind: 'bar' },
  rise: { name: 'Rise', say: 'The screen comes up out of a slot.', part: 'Screens', kind: 'bar' },
  slide: { name: 'Slide', say: 'A drawer in the apron.', part: 'Drawers', kind: 'slate' },
};
const FALLBACK_GAMES = [
  { id: 'pitch', title: '13-Point Pitch' }, { id: 'conquest', title: 'Conquest' },
  { id: 'tycoon', title: 'Tycoon' }, { id: 'words', title: 'Crosswords' },
];
const SHORT = { pitch: 'Pitch' };

const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const smooth = (x) => x * x * (3 - 2 * x);

// ---------- state, kept in the URL ----------
const params = new URLSearchParams(location.search);
const pick = (v, ok, d) => (ok.includes(v) ? v : d);
const num01 = (v, d) => { const n = parseFloat(v); return Number.isFinite(n) ? Math.min(1, Math.max(0, n)) : d; };
const state = {
  center: pick(params.get('center'), Object.keys(CENTERS), 'leaf'),
  seat: pick(params.get('seat'), Object.keys(SEATS), 'fold'),
  game: params.get('game') || 'pitch',
  view: params.get('view') || 'three-quarter',
  c: num01(params.get('c'), 1),
  s: num01(params.get('s'), 1),
  xray: params.get('xray') === '1',
  light: params.get('light') === 'day' ? 'day' : 'evening',
  chairs: params.get('chairs') !== '0',
  cam: params.get('cam'),
};

let urlTimer = 0;
function writeURL() {
  clearTimeout(urlTimer);
  urlTimer = setTimeout(() => {
    const q = new URLSearchParams();
    q.set('center', state.center); q.set('seat', state.seat); q.set('game', state.game);
    q.set('view', state.view);
    q.set('c', +state.c.toFixed(2)); q.set('s', +state.s.toFixed(2));
    if (state.xray) q.set('xray', '1');
    if (state.light !== 'evening') q.set('light', state.light);
    if (!state.chairs) q.set('chairs', '0');
    if (state.view === 'free') q.set('cam', [...camera.position.toArray(), ...controls.target.toArray()].map((v) => v.toFixed(2)).join(','));
    history.replaceState(null, '', '?' + q.toString().replace(/%2C/g, ','));
  }, 250);
}

// ---------- renderer, scene, light ----------
const canvas = $('#scene');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
const small = Math.min(innerWidth, innerHeight) < 600;
renderer.setPixelRatio(Math.min(devicePixelRatio || 1, small ? 2 : 1.75));
renderer.setClearColor(0x000000, 0);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.95;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;

const scene = new THREE.Scene();

// Screens are lit displays: their brightness holds whatever exposure the room's light needs.
const screenGain = () => 1 / renderer.toneMappingExposure;
const room = buildRoom(scene, renderer, small, () => {
  if (screens.length) drawScreens(performance.now() / 1000);
  if (current) $('#status').hidden = true;
  invalidate();
}, () => spec);
room.set(state.light);

// ---------- camera and controls ----------
const camera = new THREE.PerspectiveCamera(35, innerWidth / innerHeight, 0.02, 60);
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
function orbitLimits() {
  Object.assign(controls, {
    enableZoom: true, enablePan: true, rotateSpeed: 0.7, minDistance: 0.7, maxDistance: 12,
    minPolarAngle: 0.0001, maxPolarAngle: THREE.MathUtils.degToRad(84),
    minAzimuthAngle: -Infinity, maxAzimuthAngle: Infinity, screenSpacePanning: true,
  });
}
function seatedLimits() {
  Object.assign(controls, {
    enableZoom: false, enablePan: false, rotateSpeed: -0.32, minDistance: 0, maxDistance: Infinity,
    minPolarAngle: 0.2, maxPolarAngle: Math.PI - 0.2,
  });
}
orbitLimits();
const ROOM = new THREE.Box3(new THREE.Vector3(-1.6, 0.25, -1.3), new THREE.Vector3(2.1, 1.3, 1.3));
controls.addEventListener('change', () => {
  if (!seated()) {
    ROOM.clampPoint(controls.target, controls.target);
    if (camera.position.y < 0.15) camera.position.y = 0.15;
  }
  invalidate();
});
controls.addEventListener('start', () => { tween = null; });
controls.addEventListener('end', () => {
  if (!seated() && state.view !== 'free') { state.view = 'free'; syncUI(); }
  writeURL();
});
const seated = () => /^(seat|glance)-\d$/.test(state.view);

// ---------- spec ----------
let spec = null;
const specReady = fetch('models/table.json').then((r) => (r.ok ? r.json() : null)).then((j) => {
  if (j && j.seats) spec = j;
  for (const b of $$('[data-sit]')) b.disabled = !spec;
  invalidate();
}).catch(() => {});

// ---------- screens ----------
let screensModule = null;
let GAMES = FALLBACK_GAMES;
// A dropped request must not leave the screens blank for the visit: the import is retried with a
// growing delay (each try under a fresh URL, so the browser does not reuse the failure). The table
// waits for the first three tries at most; later successes still light the screens.
const screensReady = new Promise((settle) => {
  let tries = 0;
  const attempt = () => {
    tries += 1;
    import(tries === 1 ? './screens/index.js' : `./screens/index.js?try=${tries}`).then((m) => {
      screensModule = m;
      if (Array.isArray(m.GAMES) && m.GAMES.length) GAMES = m.GAMES;
      buildGameButtons();
      settle();
    }).catch((e) => {
      if (tries === 3) { buildGameButtons(); settle(); }
      if (tries < 8) setTimeout(attempt, 400 * tries);
      else console.warn('screens:', e);
    });
  };
  attempt();
});

const screens = []; // { mesh, canvas, ctx, texture, kind, seat }
function placeholder(ctx, w, h, title) {
  const g = ctx.createLinearGradient(0, 0, w, h);
  g.addColorStop(0, '#1c2a2a'); g.addColorStop(1, '#0e1414');
  ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
  ctx.fillStyle = 'rgba(235,225,210,0.75)';
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.font = `${Math.round(h * 0.16)}px Georgia, serif`;
  ctx.fillText(title, w / 2, h / 2);
}
let redrawLater = 0;
function drawScreens(time) {
  const game = GAMES.find((g) => g.id === state.game);
  let failed = false;
  for (const s of screens) {
    s.material.emissiveIntensity = game ? (s.seat == null ? 1.15 : 1.0) * screenGain() : 0;
    if (!game) continue;
    const { ctx, canvas: c } = s;
    ctx.save();
    placeholder(ctx, c.width, c.height, game.title);
    try {
      if (screensModule) {
        if (s.seat == null) screensModule.drawCenter(ctx, c.width, c.height, game.id, time);
        else screensModule.drawSeat(ctx, c.width, c.height, game.id, s.seat, s.kind, time);
      }
    } catch (e) {
      ctx.restore(); ctx.save();
      placeholder(ctx, c.width, c.height, game.title);
      if (!s.warned) { console.warn('screens:', e); s.warned = true; }
      failed = true;
    }
    ctx.restore();
    s.texture.needsUpdate = true;
    sampleColor(s);
  }
  tintGlow(!!game);
  // a draw that threw is tried again shortly, even when nothing else is redrawing the screens
  if (failed && !redrawLater) redrawLater = setTimeout(() => { redrawLater = 0; drawScreens(performance.now() / 1000); }, 1000);
  invalidate();
}

// Light from each screen onto the wood around it: a soft point light just in front of every
// lit area, coloured by what the screen shows.
const glowLights = Array.from({ length: 7 }, (_, i) => {
  const l = new THREE.PointLight(0xffffff, 0, i === 0 ? 1.1 : 0.45, 2);
  scene.add(l);
  return l;
});
const tiny = document.createElement('canvas');
tiny.width = tiny.height = 4;
const tinyCtx = tiny.getContext('2d', { willReadFrequently: true });
function sampleColor(s) {
  tinyCtx.drawImage(s.canvas, 0, 0, 4, 4);
  const d = tinyCtx.getImageData(0, 0, 4, 4).data;
  let r = 0, g = 0, b = 0;
  for (let i = 0; i < d.length; i += 4) { r += d[i]; g += d[i + 1]; b += d[i + 2]; }
  s.glow = new THREE.Color().setRGB(r / 16 / 255, g / 16 / 255, b / 16 / 255, THREE.SRGBColorSpace);
}
function placeGlow() {
  glowLights.forEach((l, i) => {
    const s = screens.find((k) => (i === 0 ? k.seat == null : k.seat === i - 1));
    l.userData.screen = s || null;
    if (!s) { l.intensity = 0; return; }
    const u = s.material.userData.uniforms;
    const n = u.gtNormal.value.clone().transformDirection(s.mesh.matrixWorld);
    const c = new THREE.Box3().setFromObject(s.mesh).getCenter(new THREE.Vector3());
    l.position.copy(c).addScaledVector(n, i === 0 ? 0.22 : 0.07);
  });
}
function tintGlow(on) {
  for (const [i, l] of glowLights.entries()) {
    const s = l.userData.screen;
    if (!s || !on || !s.glow) { l.intensity = 0; continue; }
    l.color.copy(s.glow);
    const lum = Math.max(0.15, s.glow.r * 0.3 + s.glow.g * 0.6 + s.glow.b * 0.1);
    const open = i === 0 ? smooth(state.c) : smooth(state.s);
    l.intensity = (i === 0 ? 1.6 : 0.22) / Math.sqrt(lum) * (state.xray ? 0 : 1) * open * screenGain();
  }
}

// The seat screens' privacy film: full strength when someone sits; faded out for the overview
// cameras, so the table shows all seven pictures.
const privacy = { value: 0, target: 0 };
function stepPrivacy(dt) {
  privacy.target = seated() ? 1 : 0;
  if (privacy.value === privacy.target) return false;
  const k = reduced.matches ? 1 : Math.min(1, dt / 450);
  privacy.value += Math.sign(privacy.target - privacy.value) * k;
  if (Math.abs(privacy.value - privacy.target) < 1e-3 || (privacy.target === 1 ? privacy.value > 1 : privacy.value < 0)) privacy.value = privacy.target;
  for (const s of screens) if (s.seat != null) s.material.userData.uniforms.gtPrivacy.value = privacy.value;
  return true;
}

function setupScreens(root) {
  for (const s of screens) { s.texture.dispose(); s.material.dispose(); }
  screens.length = 0;
  const kind = SEATS[state.seat].kind;
  root.traverse((o) => {
    if (!o.isMesh) return;
    const m = /^screen_(center|seat_(\d))$/.exec(o.name) || /^screen_(center|seat_(\d))$/.exec(o.parent?.name || '');
    if (!m) return;
    const seat = m[2] != null ? +m[2] : null;
    const c = document.createElement('canvas');
    if (seat == null) { c.width = small ? 1536 : 2048; c.height = Math.round(c.width * 680.4 / 1209.6); }
    else if (kind === 'bar') { c.width = 1280; c.height = Math.round(1280 * 97.9 / 341.9); }
    else { c.width = 1024; c.height = Math.round(1024 * 165.6 / 294.4); }
    const texture = new THREE.CanvasTexture(c);
    texture.colorSpace = THREE.SRGBColorSpace;
    texture.flipY = false;
    texture.anisotropy = 8;
    const frame = o.geometry.attributes.uv ? screenFrame(o.geometry) : {};
    const material = screenMaterial(texture, { privacy: seat != null, ...frame });
    if (ghostCache.has(o)) { ghostCache.get(o).dispose?.(); ghostCache.set(o, material); } else o.material = material;
    o.castShadow = false;
    material.userData.uniforms.gtPrivacy.value = seat != null ? privacy.value : 0;
    screens.push({ mesh: o, canvas: c, ctx: c.getContext('2d'), texture, kind, seat, material });
  });
  placeGlow();
  drawScreens(performance.now() / 1000);
}

// ---------- models ----------
const loader = new GLTFLoader();
const cache = new Map();
let current = null; // { root, mixer, actions, hidden, key }
let loadToken = 0;
const status = $('#status');

async function loadModel(key) {
  if (cache.has(key)) return cache.get(key);
  const p = loader.loadAsync(`models/${key}.glb`, (e) => {
    if (!current && e.lengthComputable && key === `${state.center}-${state.seat}`) {
      status.textContent = `Setting the table · ${Math.round((100 * e.loaded) / e.total)}%`;
      status.hidden = false;
    }
  });
  cache.set(key, p);
  p.catch(() => cache.delete(key));
  return p;
}

function prepare(gltf) {
  if (gltf.prepared) return gltf.prepared;
  const root = gltf.scene;
  let hidden = null;
  const ghostable = [];
  root.traverse((o) => {
    if (o.name === 'hidden') hidden = o;
  });
  const inside = [];
  root.traverse((o) => {
    if (!o.isMesh) return;
    o.castShadow = true;
    o.receiveShadow = true;
    let inHidden = false;
    for (let p = o; p; p = p.parent) if (p === hidden) inHidden = true;
    o.userData.gtKind = classify(o, inHidden);
    const list = Array.isArray(o.material) ? o.material : [o.material];
    const up = list.map((m) => upgrade(m, o));
    o.material = Array.isArray(o.material) ? up : up[0];
    (inHidden ? inside : ghostable).push(o);
  });
  if (hidden) hidden.visible = false;
  const mixer = new THREE.AnimationMixer(root);
  const actions = {};
  for (const name of ['center', 'seat']) {
    const clip = gltf.animations.find((a) => a.name === name);
    if (!clip) continue;
    const a = mixer.clipAction(clip);
    a.setLoop(THREE.LoopOnce, 1);
    a.clampWhenFinished = true;
    a.play();
    a.paused = true;
    actions[name] = a;
  }
  gltf.prepared = { root, mixer, actions, hidden, ghostable, inside };
  gltf.prepared.bounds = measureBounds(gltf.prepared);
  return gltf.prepared;
}

// What the camera frames: the table alone, and everything the center ever touches (the Leaf
// caddy by the east wall, the slab's swing), over the whole of both animations.
function measureBounds(p) {
  const box = (filter) => {
    const b = new THREE.Box3();
    p.root.updateMatrixWorld(true);
    for (const o of p.ghostable) if (filter(o)) b.expandByObject(o);
    return b;
  };
  const sample = (c, s) => {
    for (const [name, a] of Object.entries(p.actions)) a.time = (name === 'center' ? c : s) * a.getClip().duration * 0.99999;
    p.mixer.update(0);
  };
  // the table is what stands within its own footprint; anything else (the leaf case) is not
  const half = { x: (spec?.table?.length ?? 1930) / 2000 + 0.15, z: (spec?.table?.width ?? 1372) / 2000 + 0.15 };
  const c3 = new THREE.Vector3();
  const isCaddy = (o) => { new THREE.Box3().setFromObject(o).getCenter(c3); return Math.abs(c3.x) > half.x || Math.abs(c3.z) > half.z; };
  const table = new THREE.Box3(), all = new THREE.Box3();
  for (const c of [0, 0.25, 0.5, 0.75, 1]) for (const s of [0, 1]) {
    sample(c, s);
    if (c === 0) table.union(box((o) => !isCaddy(o)));
    all.union(box(() => true));
  }
  return { table, all };
}

async function showVariation() {
  selectPart(null);
  const key = `${state.center}-${state.seat}`;
  const token = ++loadToken;
  if (!current) { status.textContent = 'Setting the table'; status.hidden = false; }
  let gltf;
  try {
    gltf = await loadModel(key);
  } catch (e) {
    if (token !== loadToken) return;
    status.textContent = `${CENTERS[state.center].name} and ${SEATS[state.seat].name} are still being made`;
    status.hidden = false;
    if (current) { scene.remove(current.root); current = null; }
    invalidate();
    return;
  }
  if (token !== loadToken) return;
  performance.mark('gt-model');
  if (scene.environment) status.hidden = true; else status.textContent = 'Lighting the room';
  const next = prepare(gltf);
  if (current && current.root !== next.root) scene.remove(current.root);
  current = { ...next, key };
  scene.add(next.root);
  applyPose();
  setupScreens(next.root);
  applyXray();
  syncTracks();
  invalidate();
  if (!framedOnce) {
    framedOnce = true;
    lastKind = framedKind();
    if (state.view !== 'free') setView(state.view, true);
  } else if (seated()) setView(state.view, true);
}
let framedOnce = false;

function applyPose() {
  if (!current) return;
  for (const [name, a] of Object.entries(current.actions)) {
    const t = name === 'center' ? state.c : state.s;
    a.time = t * a.getClip().duration * 0.99999;
  }
  current.mixer.update(0);
  current.root.updateMatrixWorld(true);
  placeGlow();
  placeChairs();
  tintGlow(state.game !== 'off');
  invalidate();
}

// ---------- x-ray ----------
// The wood turns to a pale ghost, the table's other parts to a faint bronze, and what hides
// inside shows in two plain tones: steel blue-grey, electronics a quiet green. Tap a part to
// read its label.
const XR = {
  wood: new THREE.MeshStandardMaterial({ color: new THREE.Color(0.55, 0.42, 0.32), roughness: 0.7, transparent: true, opacity: 0.1, depthWrite: false }),
  part: new THREE.MeshStandardMaterial({ color: new THREE.Color(0.5, 0.36, 0.2), roughness: 0.5, transparent: true, opacity: 0.32, depthWrite: false }),
  steel: new THREE.MeshStandardMaterial({ color: new THREE.Color(0.36, 0.42, 0.5), roughness: 0.38, metalness: 0.7 }),
  electronics: new THREE.MeshStandardMaterial({ color: new THREE.Color(0.11, 0.3, 0.24), roughness: 0.55, metalness: 0.1 }),
  picked: new THREE.MeshStandardMaterial({ color: new THREE.Color(0.9, 0.55, 0.2), emissive: new THREE.Color(0.55, 0.26, 0.06), roughness: 0.4 }),
};
const WOOD = /^(walnut|walnut_figured|ebony)$/;
function classify(o, inHidden) {
  const m = Array.isArray(o.material) ? o.material[0] : o.material;
  const name = (m?.name || '').replace(/\.\d+$/, '');
  if (name === 'steel') return 'steel';
  if (inHidden) return /steel|bolt|brace|core|ring/.test(o.name) && name !== 'housing_black' ? 'steel' : 'electronics';
  return WOOD.test(name) ? 'wood' : 'part';
}
const ghostCache = new WeakMap();
function xrayMaterial(o) {
  if (o.userData.gtPicked) return XR.picked;
  return XR[o.userData.gtKind] || XR.part;
}
function applyXray() {
  if (!current) return;
  if (current.hidden) current.hidden.visible = state.xray;
  if (!state.xray) selectPart(null);
  for (const o of current.ghostable.concat(current.inside)) {
    if (state.xray) {
      if (!ghostCache.has(o)) ghostCache.set(o, o.material);
      o.material = xrayMaterial(o);
      o.castShadow = o.userData.gtKind === 'steel' || o.userData.gtKind === 'electronics';
    } else if (ghostCache.has(o)) {
      o.material = ghostCache.get(o);
      o.castShadow = !/^screen_/.test(o.name);
      ghostCache.delete(o);
    }
  }
  tintGlow(state.game !== 'off');
  invalidate();
}

let picked = null; // the labelled node
const partLabel = $('#part-label');
function labelled(o) {
  for (let p = o; p && p !== current?.root; p = p.parent) if (p.userData?.gt_label) return p;
  return null;
}
function selectPart(node) {
  if (picked) picked.traverse((o) => { if (o.isMesh) { o.userData.gtPicked = false; if (state.xray && ghostCache.has(o)) o.material = xrayMaterial(o); } });
  picked = node;
  if (node) node.traverse((o) => { if (o.isMesh) { o.userData.gtPicked = true; if (ghostCache.has(o)) o.material = XR.picked; } });
  partLabel.textContent = node ? node.userData.gt_label : '';
  partLabel.hidden = !node;
  invalidate();
}
const ray = new THREE.Raycaster();
function shown(o) { for (let p = o; p; p = p.parent) if (!p.visible) return false; return true; }
function pickAt(x, y) {
  if (!current) return;
  const r = canvas.getBoundingClientRect();
  ray.setFromCamera(new THREE.Vector2(((x - r.left) / r.width) * 2 - 1, -((y - r.top) / r.height) * 2 + 1), camera);
  const hits = ray.intersectObject(current.root, true).filter((h) => h.object.isMesh && shown(h.object));
  const hit = hits.find((h) => h.object.userData.gtKind !== 'wood' && labelled(h.object)) || hits.find((h) => labelled(h.object));
  const node = hit ? labelled(hit.object) : null;
  selectPart(node && node === picked ? null : node);
}
{
  let down = null;
  canvas.addEventListener('pointerdown', (e) => { down = { x: e.clientX, y: e.clientY, t: performance.now() }; });
  canvas.addEventListener('pointerup', (e) => {
    if (!down || !state.xray) { down = null; return; }
    if (Math.hypot(e.clientX - down.x, e.clientY - down.y) < 6 && performance.now() - down.t < 500) pickAt(e.clientX, e.clientY);
    down = null;
  });
}

// ---------- chairs ----------
// web/models/chair.glb is one chair at the origin facing +Y in Blender; web/models/stage.json
// gives each seat's chair "tucked" (dinner) and "seated" (game). The chairs follow the
// dinner-to-game control. Without stage.json the places come from spec.chairs.
const chairs = { available: false, group: null, places: null, loading: null };
const chairsReady = Promise.all([
  fetch('models/chair.glb', { method: 'HEAD' }).then((r) => r.ok).catch(() => false),
  fetch('models/stage.json').then((r) => (r.ok ? r.json() : null)).catch(() => null),
]).then(([glb, stage]) => {
  chairs.available = glb;
  chairs.stage = stage;
  $('#chairs').hidden = !glb;
  if (glb && state.chairs) showChairs();
});

function toPlace(p) {
  if (!p) return null;
  let pos = p.position || p.at || p.location || p.translation;
  let rot = p.turn ?? p.rotation ?? p.yaw ?? p.rotation_z ?? p.rotation_deg ?? p.angle ?? 0;
  if (!Array.isArray(pos)) return null;
  pos = pos.map(Number);
  const mm = pos.some((v) => Math.abs(v) > 20);
  const k = mm ? 0.001 : 1;
  const yUp = chairs.stage?.up === 'y';
  const v = pos.length === 2 ? new THREE.Vector3(pos[0] * k, 0, -pos[1] * k)
    : yUp ? new THREE.Vector3(pos[0] * k, pos[1] * k, pos[2] * k) : new THREE.Vector3(pos[0] * k, pos[2] * k, -pos[1] * k);
  if (Array.isArray(rot)) rot = yUp ? rot[1] : rot[2];
  rot = Number(rot) || 0;
  if (Math.abs(rot) > Math.PI * 2 + 0.01 || p.rotation_deg != null || /deg/i.test(String(chairs.stage?.angles || ''))) rot = THREE.MathUtils.degToRad(rot);
  return { pos: v, yaw: rot };
}
function chairPlaces() {
  const st = chairs.stage;
  const list = Array.isArray(st) ? st : st && (st.chairs || st.seats || st.places);
  if (Array.isArray(list) && list.length) {
    const out = list.map((c) => ({ tucked: toPlace(c.tucked_as_rendered || c.tucked), seated: toPlace(c.seated_as_rendered || c.seated) }));
    if (out.every((c) => c.tucked && c.seated)) return out;
  }
  if (!spec) return null;
  const C = spec.chairs || { tucked_center_outside_edge: 135, seated_center_outside_edge: 330 };
  return spec.seats.positions.map((s) => {
    const at = (d) => new THREE.Vector3((s.at[0] - s.in[0] * d) / 1000, 0, -(s.at[1] - s.in[1] * d) / 1000);
    const yaw = Math.atan2(-s.in[0], s.in[1]);
    return { tucked: { pos: at(C.tucked_center_outside_edge), yaw }, seated: { pos: at(C.seated_center_outside_edge), yaw } };
  });
}
async function showChairs() {
  if (!chairs.available) return;
  if (!chairs.group) {
    chairs.loading ||= loader.loadAsync('models/chair.glb');
    let gltf;
    try { gltf = await chairs.loading; } catch (e) { console.warn('chair:', e); chairs.loading = null; return; }
    await specReady;
    chairs.places = chairPlaces();
    if (!chairs.places) return;
    gltf.scene.traverse((o) => {
      if (!o.isMesh) return;
      o.castShadow = o.receiveShadow = true;
      const list = Array.isArray(o.material) ? o.material : [o.material];
      const up = list.map((m) => upgrade(m, o));
      o.material = Array.isArray(o.material) ? up : up[0];
    });
    chairs.group = new THREE.Group();
    chairs.group.name = 'chairs';
    chairs.places.forEach((_, i) => {
      const c = i === 0 ? gltf.scene : gltf.scene.clone(true);
      const holder = new THREE.Group();
      holder.add(c);
      chairs.group.add(holder);
    });
    scene.add(chairs.group);
  }
  chairs.group.visible = state.chairs;
  placeChairs();
}
function placeChairs() {
  if (!chairs.group || !chairs.places) return;
  const t = smooth(state.c);
  chairs.group.children.forEach((h, i) => {
    const p = chairs.places[i];
    h.position.lerpVectors(p.tucked.pos, p.seated.pos, t);
    h.rotation.y = THREE.MathUtils.lerp(p.tucked.yaw, p.seated.yaw, t);
  });
  invalidate();
}

// ---------- views ----------
let tween = null; // { from: {pos, look, fov}, to: {...}, target, start, dur }
const topY = () => (spec?.table?.height ?? 762) / 1000;

// The part of the screen the dock leaves free; the picture is centred in it.
const free = { w: innerWidth, h: innerHeight, x: 0, y: 0 };
function measureFree() {
  const W = innerWidth, H = innerHeight;
  Object.assign(free, { w: W, h: H, x: 0, y: 0 });
  const dock = $('#dock');
  if (!dock || dock.classList.contains('collapsed')) return;
  const r = dock.getBoundingClientRect();
  if (r.width > W * 0.6 && r.top > H * 0.35) { free.h = r.top; free.y = (H - r.top) / 2; }
  else if (r.left > W * 0.4 && r.height > H * 0.5) { free.w = r.left; free.x = (W - r.left) / 2; }
  const rootStyle = document.documentElement.style;
  rootStyle.setProperty('--label-bottom', `${H - free.h + 10}px`);
  rootStyle.setProperty('--label-left', `${free.w / 2}px`);
}
function applyOffset() {
  if (free.x || free.y) camera.setViewOffset(innerWidth, innerHeight, free.x, free.y, innerWidth, innerHeight);
  else camera.clearViewOffset();
}
// The distance at which the box fills the free part of the screen, seen along `dir`.
const probe = new THREE.PerspectiveCamera();
function fitBox(box, dir, fov, margin) {
  const vfov = 2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(fov) / 2) * free.h / innerHeight);
  probe.fov = THREE.MathUtils.radToDeg(vfov);
  probe.aspect = free.w / free.h;
  probe.near = 0.01; probe.far = 100;
  probe.updateProjectionMatrix();
  const target = box.getCenter(new THREE.Vector3());
  const corners = [];
  for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) corners.push(new THREE.Vector3(x, y, z));
  const fits = (d) => {
    probe.position.copy(target).addScaledVector(dir, d);
    probe.up.set(0, 1, 0);
    if (Math.abs(dir.y) > 0.99) probe.up.set(-dir.x, 0, -dir.z).normalize();
    probe.lookAt(target);
    probe.updateMatrixWorld();
    return corners.every((c) => { const p = c.clone().project(probe); return Math.abs(p.x) <= margin && Math.abs(p.y) <= margin && p.z < 1; });
  };
  let lo = 0.3, hi = 30;
  for (let k = 0; k < 30; k++) { const mid = (lo + hi) / 2; if (fits(mid)) hi = mid; else lo = mid; }
  return { target, d: hi };
}
// On a wide screen the leaf caddy stays in frame whenever the leaves are out; on a phone held
// upright the camera takes it in only while the leaves are travelling.
// The camera frames the table; it pulls back to take in the leaf case only while leaves travel.
function framedKind(c = state.c) {
  return state.center === 'leaf' && c > 0.02 && c < 0.98 ? 'all' : 'table';
}
function framed(c = state.c) {
  const b = current?.bounds;
  if (!b) return new THREE.Box3(new THREE.Vector3(-0.97, 0, -0.69), new THREE.Vector3(0.97, 0.78, 0.69));
  return b[framedKind(c)];
}

function seatEye(i) {
  if (!spec) return new THREE.Vector3(0, 1.19, 1.0);
  const s = spec.seats.positions[i];
  const e = spec.people.eye;
  const x = (s.at[0] - s.in[0] * e.outside_edge) / 1000;
  const y = (s.at[1] - s.in[1] * e.outside_edge) / 1000;
  return new THREE.Vector3(x, e.z / 1000, -y);
}

function screenCenter(i) {
  const s = screens.find((k) => k.seat === i);
  if (s) return new THREE.Box3().setFromObject(s.mesh).getCenter(new THREE.Vector3());
  const p = spec?.seats?.positions?.[i];
  if (!p) return new THREE.Vector3(0, topY(), 0);
  return new THREE.Vector3((p.at[0] + p.in[0] * 90) / 1000, topY() + 0.05, -(p.at[1] + p.in[1] * 90) / 1000);
}

// Looking straight ahead from a seat: the player's own screen wholly in view, low in the frame,
// with the center screen above it. The lens is the narrowest that holds the own screen's corners
// and the near part of the center screen inside the free part of the screen.
function seatFrame(i, eye) {
  const p = spec.seats.positions[i];
  const ahead = new THREE.Vector3(p.in[0], 0, -p.in[1]).normalize();
  const own = screens.find((k) => k.seat === i);
  const ownBox = own ? new THREE.Box3().setFromObject(own.mesh) : new THREE.Box3().setFromCenterAndSize(screenCenter(i), new THREE.Vector3(0.34, 0.1, 0.34));
  const corners = [];
  for (const x of [ownBox.min.x, ownBox.max.x]) for (const y of [ownBox.min.y, ownBox.max.y]) for (const z of [ownBox.min.z, ownBox.max.z]) corners.push(new THREE.Vector3(x, y, z));
  const middle = new THREE.Vector3(0, topY(), 0);
  const down = (v) => Math.atan2(eye.y - v.y, new THREE.Vector3(v.x - eye.x, 0, v.z - eye.z).dot(ahead));
  const lowest = Math.max(...corners.map(down));
  const pitch = (lowest + down(middle)) / 2 + 0.02;
  const dir = ahead.clone().multiplyScalar(Math.cos(pitch)).setY(-Math.sin(pitch)).normalize();
  probe.aspect = free.w / free.h;
  probe.near = 0.01; probe.far = 50;
  probe.position.copy(eye);
  probe.up.set(0, 1, 0);
  probe.lookAt(eye.clone().add(dir));
  probe.updateMatrixWorld();
  let fov = 40;
  for (; fov < 110; fov += 2) {
    probe.fov = THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(fov) / 2) * free.h / innerHeight));
    probe.updateProjectionMatrix();
    const ok = corners.every((c) => { const q = c.clone().project(probe); return Math.abs(q.x) < 0.94 && Math.abs(q.y) < 0.94; })
      && Math.abs(middle.clone().project(probe).y) < 0.9;
    if (ok) break;
  }
  return { dir, fov };
}

function pose(view) {
  const portrait = free.w / free.h < 0.9;
  if (view === 'top') {
    const fov = portrait ? 50 : 35;
    const box = framed();
    const dir = portrait ? new THREE.Vector3(0.0015, 1, 0) : new THREE.Vector3(0, 1, 0.0015);
    dir.normalize();
    const { target, d } = fitBox(box, dir, fov, 0.9);
    return { pos: target.clone().addScaledVector(dir, d), look: target, target, fov };
  }
  let m = /^(seat|glance)-(\d)$/.exec(view);
  if (m && !spec) m = null; // seats come from table.json; until it is here, the corner view
  if (m) {
    const i = +m[2];
    const eye = seatEye(i);
    let dir, fov;
    if (m[1] === 'glance') {
      dir = screenCenter((i + 1) % 6).sub(eye).normalize();
      fov = portrait ? 62 : 46;
    } else {
      ({ dir, fov } = seatFrame(i, eye));
    }
    return { pos: eye, look: eye.clone().add(dir), target: eye.clone().add(dir.multiplyScalar(0.05)), fov };
  }
  // a standing guest's view from the south-west corner: low, a long lens, the table filling the frame
  const fov = portrait ? 36 : 28;
  const dir = new THREE.Vector3(-0.8, portrait ? 0.5 : 0.6, 1.3).normalize();
  const { target, d } = fitBox(framed(), dir, fov, portrait ? 0.98 : 0.8);
  const pos = target.clone().addScaledVector(dir, d);
  if (portrait) target.y += 0.12; // look a little above the table's middle: it sits nearer the dock
  return { pos, look: target, target, fov };
}

function setView(view, instant = false) {
  state.view = view;
  if (seated()) seatedLimits(); else orbitLimits();
  const to = pose(view);
  const from = { pos: camera.position.clone(), look: controls.target.clone(), fov: camera.fov };
  if (seated() && from.pos.distanceTo(to.pos) < 0.01) {
    from.look = camera.position.clone().add(camera.getWorldDirection(new THREE.Vector3()));
  }
  if (instant || reduced.matches) {
    camera.position.copy(to.pos); camera.fov = to.fov; camera.updateProjectionMatrix();
    controls.target.copy(to.target); controls.update();
    tween = null;
  } else {
    tween = { from, to, start: performance.now(), dur: seated() ? 1100 : 900 };
  }
  syncUI(); writeURL(); invalidate();
}

function stepTween(now) {
  if (!tween) return false;
  const k = Math.min(1, (now - tween.start) / tween.dur);
  const e = smooth(smooth(k));
  camera.position.lerpVectors(tween.from.pos, tween.to.pos, e);
  const look = new THREE.Vector3().lerpVectors(tween.from.look, tween.to.look, e);
  camera.fov = THREE.MathUtils.lerp(tween.from.fov, tween.to.fov, e);
  camera.updateProjectionMatrix();
  camera.lookAt(look);
  if (k >= 1) {
    controls.target.copy(tween.to.target);
    controls.update();
    tween = null;
  } else {
    controls.target.copy(look);
  }
  return true;
}

// ---------- animation of the table ----------
const anims = { center: null, seat: null }; // { from, to, start, dur }
function animateTo(which, to) {
  const from = which === 'center' ? state.c : state.s;
  if (reduced.matches) { setT(which, to); return; }
  const full = which === 'center' ? (state.center === 'leaf' ? 3200 : 2600) : 1700;
  anims[which] = { from, to, start: performance.now(), dur: Math.max(300, full * Math.abs(to - from)) };
  if (which === 'center') refit(0.5);
  invalidate();
}
// Preset cameras pull back to take in the leaf caddy while the leaves are out, and come in again.
let lastKind = null;
function refit(c = state.c) {
  const kind = framedKind(c);
  if (kind === lastKind) return;
  lastKind = kind;
  if (state.view === 'three-quarter' || state.view === 'top') {
    const keep = state.c; state.c = c; setView(state.view); state.c = keep;
  }
}
function setT(which, t) {
  if (which === 'center') state.c = t; else state.s = t;
  applyPose();
  syncTracks();
  writeURL();
  if (which === 'center') refit();
}
function stepAnims(now) {
  let moving = false;
  for (const which of ['center', 'seat']) {
    const a = anims[which];
    if (!a) continue;
    const k = Math.min(1, (now - a.start) / a.dur);
    const t = a.from + (a.to - a.from) * smooth(k);
    if (which === 'center') state.c = t; else state.s = t;
    if (k >= 1) { anims[which] = null; writeURL(); if (which === 'center') refit(); }
    moving = true;
  }
  if (moving) { applyPose(); syncTracks(); }
  return moving;
}

// ---------- UI ----------
function buildGameButtons() {
  const box = $('#games');
  box.innerHTML = '';
  const add = (id, label) => {
    const b = document.createElement('button');
    b.type = 'button'; b.setAttribute('role', 'radio'); b.dataset.game = id; b.textContent = label;
    b.addEventListener('click', () => { state.game = id; drawScreens(performance.now() / 1000); syncUI(); writeURL(); });
    box.append(b);
  };
  for (const g of GAMES) add(g.id, SHORT[g.id] || g.title);
  add('off', 'Off');
  if (state.game !== 'off' && !GAMES.some((g) => g.id === state.game)) state.game = GAMES[0].id;
  syncUI();
  if (screens.length) drawScreens(performance.now() / 1000);
}

function syncUI() {
  for (const b of $$('[data-center]')) b.setAttribute('aria-checked', b.dataset.center === state.center);
  for (const b of $$('[data-seat]')) b.setAttribute('aria-checked', b.dataset.seat === state.seat);
  for (const b of $$('[data-game]')) b.setAttribute('aria-checked', b.dataset.game === state.game);
  for (const b of $$('[data-view]')) b.setAttribute('aria-pressed', b.dataset.view === state.view);
  const m = /^(seat|glance)-(\d)$/.exec(state.view);
  for (const b of $$('[data-sit]')) b.setAttribute('aria-pressed', !!m && +b.dataset.sit === +m[2]);
  const glance = $('#glance');
  glance.setAttribute('aria-pressed', !!m && m[1] === 'glance');
  $('#xray').setAttribute('aria-pressed', state.xray);
  for (const b of $$('[data-light]')) b.setAttribute('aria-pressed', b.dataset.light === state.light);
  $('#chairs').setAttribute('aria-pressed', state.chairs);
  $('#cap-center').textContent = CENTERS[state.center].name;
  $('#cap-center-say').textContent = CENTERS[state.center].say;
  $('#cap-seat').textContent = SEATS[state.seat].name;
  $('#cap-seat-say').textContent = SEATS[state.seat].say;
  for (const tr of $$('.track')) {
    const which = tr.dataset.anim;
    let name = tr.querySelector('.name');
    if (!name) { name = document.createElement('span'); name.className = 'name'; tr.querySelector('.label').prepend(name); }
    name.textContent = which === 'center' ? CENTERS[state.center].part : SEATS[state.seat].part;
    tr.setAttribute('aria-label', `${name.textContent}: drag to move, tap to open or close`);
  }
  syncTracks();
}

function syncTracks() {
  for (const tr of $$('.track')) {
    const which = tr.dataset.anim;
    const t = which === 'center' ? state.c : state.s;
    tr.style.setProperty('--t', t.toFixed(4));
    tr.setAttribute('aria-valuenow', Math.round(t * 100));
    const has = !current || !!current.actions[which];
    tr.setAttribute('aria-disabled', !has);
  }
}

for (const b of $$('[data-center]')) b.addEventListener('click', () => { if (state.center !== b.dataset.center) { state.center = b.dataset.center; syncUI(); writeURL(); showVariation(); } });
for (const b of $$('[data-seat]')) b.addEventListener('click', () => { if (state.seat !== b.dataset.seat) { state.seat = b.dataset.seat; syncUI(); writeURL(); showVariation(); } });
for (const b of $$('[data-view]')) b.addEventListener('click', () => setView(b.dataset.view));
for (const b of $$('[data-sit]')) b.addEventListener('click', () => setView(`seat-${b.dataset.sit}`));
$('#glance').addEventListener('click', () => {
  const m = /^(seat|glance)-(\d)$/.exec(state.view);
  if (m) setView(`${m[1] === 'glance' ? 'seat' : 'glance'}-${m[2]}`);
  else setView('glance-0'); // not seated yet: sit at seat 1 and look at the neighbour's screen
});
$('#xray').addEventListener('click', () => { state.xray = !state.xray; applyXray(); syncUI(); writeURL(); });
for (const b of $$('[data-light]')) b.addEventListener('click', () => { state.light = b.dataset.light; room.set(state.light); syncUI(); writeURL(); });
$('#chairs').addEventListener('click', () => {
  state.chairs = !state.chairs;
  if (chairs.group) { chairs.group.visible = state.chairs; invalidate(); } else if (state.chairs) showChairs();
  syncUI(); writeURL();
});
$('#dock-toggle').addEventListener('click', () => {
  const dock = $('#dock');
  const collapsed = dock.classList.toggle('collapsed');
  $('#dock-toggle').setAttribute('aria-expanded', !collapsed);
  $('#dock-toggle').setAttribute('aria-label', collapsed ? 'Show controls' : 'Hide controls');
  resize();
});

// a track: tap to open or close, drag to scrub
for (const tr of $$('.track')) {
  const which = tr.dataset.anim;
  let down = null;
  const tAt = (x) => { const r = tr.getBoundingClientRect(); return Math.min(1, Math.max(0, (x - r.left) / r.width)); };
  tr.addEventListener('pointerdown', (e) => {
    down = { x: e.clientX, dragging: false, id: e.pointerId };
    tr.setPointerCapture(e.pointerId);
  });
  tr.addEventListener('pointermove', (e) => {
    if (!down || e.pointerId !== down.id) return;
    if (!down.dragging && Math.abs(e.clientX - down.x) > 5) { down.dragging = true; anims[which] = null; }
    if (down.dragging) setT(which, tAt(e.clientX));
  });
  const up = (e) => {
    if (!down || e.pointerId !== down.id) return;
    if (!down.dragging && e.type === 'pointerup') {
      const t = which === 'center' ? state.c : state.s;
      const going = anims[which] ? anims[which].to : null;
      animateTo(which, going != null ? (going > 0.5 ? 0 : 1) : (t > 0.5 ? 0 : 1));
    }
    down = null;
  };
  tr.addEventListener('pointerup', up);
  tr.addEventListener('pointercancel', up);
  tr.addEventListener('keydown', (e) => {
    const t = which === 'center' ? state.c : state.s;
    if (e.key === 'ArrowRight' || e.key === 'ArrowUp') { anims[which] = null; setT(which, Math.min(1, t + 0.05)); e.preventDefault(); }
    else if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') { anims[which] = null; setT(which, Math.max(0, t - 0.05)); e.preventDefault(); }
    else if (e.key === 'Enter' || e.key === ' ') { animateTo(which, t > 0.5 ? 0 : 1); e.preventDefault(); }
  });
}

// ---------- pictures ----------
// web/renders/index.json lists the finished pictures in order:
//   [ { "file": "01-dinner-leaf-fold.jpg", "title": "Set for dinner" }, ... ]
// Each `file` is a .jpg in web/renders/; `title` is optional. A plain list of file names works too.
// Missing or empty, and the Pictures entry stays hidden. Pictures load only as they come near;
// swipe, tap either side, or use the arrow keys to step.
fetch('renders/index.json').then((r) => (r.ok ? r.json() : [])).then((list) => {
  const items = (Array.isArray(list) ? list : list.pictures || [])
    .map((x) => (typeof x === 'string' ? { file: x } : x))
    .filter((x) => x && typeof x.file === 'string' && /\.jpe?g$/i.test(x.file) && !x.file.includes('/'));
  if (!items.length) return;
  const open = $('#pictures-open');
  const gallery = $('#gallery');
  const strip = $('#gallery-strip');
  const count = $('#gallery-count');
  open.hidden = false;
  let index = 0;
  const go = (k) => {
    index = Math.max(0, Math.min(items.length - 1, k));
    strip.children[index]?.scrollIntoView({ behavior: reduced.matches ? 'auto' : 'smooth', inline: 'center', block: 'nearest' });
  };
  const build = () => {
    items.forEach((it, k) => {
      const f = document.createElement('figure');
      const img = document.createElement('img');
      img.loading = k < 2 ? 'eager' : 'lazy';
      img.decoding = 'async';
      img.src = 'renders/' + encodeURIComponent(it.file);
      img.alt = it.title || it.file.replace(/^\d+-|\.jpe?g$/gi, '').replace(/-/g, ' ');
      img.draggable = false;
      f.append(img);
      const c = document.createElement('figcaption');
      c.textContent = it.title || '';
      f.append(c);
      strip.append(f);
    });
    const seen = new IntersectionObserver((entries) => {
      for (const e of entries) if (e.isIntersecting) {
        index = [...strip.children].indexOf(e.target);
        count.textContent = `${index + 1} / ${items.length}`;
      }
    }, { root: strip, threshold: 0.6 });
    for (const f of strip.children) seen.observe(f);
    // a tap on the left or right third steps; a swipe scrolls
    let down = null;
    strip.addEventListener('pointerdown', (e) => { down = { x: e.clientX, y: e.clientY, t: performance.now() }; });
    strip.addEventListener('pointerup', (e) => {
      if (!down) return;
      const still = Math.hypot(e.clientX - down.x, e.clientY - down.y) < 8 && performance.now() - down.t < 400;
      down = null;
      if (!still) return;
      const w = strip.clientWidth;
      if (e.clientX < w / 3) go(index - 1); else if (e.clientX > (2 * w) / 3) go(index + 1);
    });
  };
  open.addEventListener('click', () => {
    if (!strip.childElementCount) build();
    gallery.hidden = false;
    count.textContent = `${index + 1} / ${items.length}`;
    $('#gallery-close').focus();
  });
  $('#gallery-prev').addEventListener('click', () => go(index - 1));
  $('#gallery-next').addEventListener('click', () => go(index + 1));
  const close = () => { gallery.hidden = true; open.focus(); };
  $('#gallery-close').addEventListener('click', close);
  addEventListener('keydown', (e) => {
    if (gallery.hidden) return;
    if (e.key === 'Escape') close();
    else if (e.key === 'ArrowRight') { go(index + 1); e.preventDefault(); }
    else if (e.key === 'ArrowLeft') { go(index - 1); e.preventDefault(); }
  });
}).catch(() => {});

// ---------- loop ----------
let needs = true;
function invalidate() { needs = true; }
function resize() {
  const w = innerWidth, h = innerHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  measureFree(); applyOffset();
  if (state.view !== 'free' && !tween) {
    const p = pose(state.view);
    camera.fov = p.fov;
    if (!seated()) { camera.position.copy(p.pos); controls.target.copy(p.target); }
  }
  camera.updateProjectionMatrix();
  controls.update();
  invalidate();
}
addEventListener('resize', resize);
new ResizeObserver(() => { const f = { ...free }; measureFree(); if (f.w !== free.w || f.h !== free.h) resize(); }).observe($('#dock'));

let lastScreens = 0, lastFrame = 0;
const marked = { first: false, table: false };
function frame(now) {
  requestAnimationFrame(frame);
  const dt = lastFrame ? now - lastFrame : 16;
  lastFrame = now;
  const a = stepTween(now);
  if (stepPrivacy(dt)) invalidate();
  const b = stepAnims(now);
  const c = !a && controls.update();
  if (state.game !== 'off' && !reduced.matches && screens.length && now - lastScreens > (small ? 200 : 120) && !document.hidden) {
    lastScreens = now;
    drawScreens(now / 1000);
  }
  if (needs || a || b || c) {
    needs = false;
    renderer.render(scene, camera);
    if (!marked.first) { marked.first = true; performance.mark('gt-first-frame'); }
    if (!marked.table && current && scene.environment) { marked.table = true; performance.mark('gt-table'); }
  }
}

// ---------- start ----------
function start() {
  camera.aspect = innerWidth / innerHeight;
  renderer.setSize(innerWidth, innerHeight, false);
  measureFree(); applyOffset();
  const cam = (state.cam || '').split(',').map(Number);
  if (state.view === 'free' && cam.length === 6 && cam.every(Number.isFinite)) {
    camera.position.set(cam[0], cam[1], cam[2]);
    controls.target.set(cam[3], cam[4], cam[5]);
    controls.update();
  } else {
    if (!['three-quarter', 'top', 'free'].includes(state.view) && !seated()) state.view = 'three-quarter';
    if (state.view === 'free') state.view = 'three-quarter';
    const wanted = state.view;
    setView('three-quarter', true);
    state.view = wanted;
  }
  syncUI();
  requestAnimationFrame(frame);
  loadModel(`${state.center}-${state.seat}`).catch(() => {});
  Promise.all([specReady, screensReady]).then(showVariation);
}
start();
reduced.addEventListener?.('change', () => invalidate());
