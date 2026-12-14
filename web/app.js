import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { upgrade, screenMaterial, screenFrame } from './materials.js';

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

// The parts of spec/table.json the explorer needs, used until web/models/table.json is there.
const SPEC_FALLBACK = {
  table: { length: 1930, width: 1372, height: 762, top: { thickness: 57, opening: { length: 1242, width: 712 } } },
  center: { variants: { turn: { axis_z: 722 } } },
  seats: {
    positions: [
      { id: 0, name: 'south-west', at: [-460, -686], in: [0, 1] }, { id: 1, name: 'south-east', at: [460, -686], in: [0, 1] },
      { id: 2, name: 'east', at: [965, 0], in: [-1, 0] }, { id: 3, name: 'north-east', at: [460, 686], in: [0, -1] },
      { id: 4, name: 'north-west', at: [-460, 686], in: [0, -1] }, { id: 5, name: 'west', at: [-965, 0], in: [1, 0] },
    ],
    displays: { bar: { active: [341.9, 97.9] }, slate: { active: [294.4, 165.6] } },
  },
  people: { eye: { outside_edge: 200, z: 1190 } },
};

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
  cam: params.get('cam'),
};
const standin = params.get('standin') === '1';

let urlTimer = 0;
function writeURL() {
  clearTimeout(urlTimer);
  urlTimer = setTimeout(() => {
    const q = new URLSearchParams();
    q.set('center', state.center); q.set('seat', state.seat); q.set('game', state.game);
    q.set('view', state.view);
    q.set('c', +state.c.toFixed(2)); q.set('s', +state.s.toFixed(2));
    if (state.xray) q.set('xray', '1');
    if (state.view === 'free') q.set('cam', [...camera.position.toArray(), ...controls.target.toArray()].map((v) => v.toFixed(2)).join(','));
    if (standin) q.set('standin', '1');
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
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.42;

const key = new THREE.DirectionalLight(new THREE.Color(1.0, 0.9, 0.78), 2.4);
key.position.set(1.6, 4.2, 2.4);
key.castShadow = true;
key.shadow.mapSize.set(small ? 1024 : 2048, small ? 1024 : 2048);
Object.assign(key.shadow.camera, { left: -2.4, right: 2.6, top: 2.0, bottom: -2.0, near: 1, far: 9 });
key.shadow.bias = -0.0003;
key.shadow.normalBias = 0.03;
key.shadow.radius = 5;
scene.add(key, key.target);
const rim = new THREE.DirectionalLight(new THREE.Color(0.75, 0.82, 1.0), 0.5);
rim.position.set(-3, 2.5, -2.5);
scene.add(rim);

function floor() {
  const c = document.createElement('canvas');
  c.width = 512; c.height = 1024;
  const g = c.getContext('2d');
  g.fillStyle = '#8f877d'; g.fillRect(0, 0, 512, 1024);
  let seed = 7;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  for (let x = 0; x < 512; x += 64) {
    let y = -rnd() * 1024;
    while (y < 1024) {
      const len = 300 + rnd() * 600;
      const l = 128 + rnd() * 18 - 9;
      g.fillStyle = `rgb(${l + 14},${l + 6},${l - 4})`;
      g.fillRect(x + 1, y + 1, 62, len - 2);
      for (let k = 0; k < 18; k++) {
        g.fillStyle = `rgba(70,60,50,${0.03 + rnd() * 0.05})`;
        g.fillRect(x + 2 + rnd() * 60, y, 1 + rnd() * 1.5, len);
      }
      g.fillStyle = 'rgba(40,34,28,0.55)';
      g.fillRect(x, y, 64, 1.5);
      y += len;
    }
    g.fillStyle = 'rgba(40,34,28,0.5)';
    g.fillRect(x, 0, 1.5, 1024);
  }
  const map = new THREE.CanvasTexture(c);
  map.colorSpace = THREE.SRGBColorSpace;
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.anisotropy = 8;
  const size = 14;
  map.repeat.set(size / (8 * 0.18), size / 3.6);
  const a = document.createElement('canvas');
  a.width = a.height = 256;
  const ag = a.getContext('2d');
  const grad = ag.createRadialGradient(128, 128, 0, 128, 128, 128);
  grad.addColorStop(0, '#fff'); grad.addColorStop(0.24, '#fff'); grad.addColorStop(0.5, '#555'); grad.addColorStop(0.72, '#000');
  ag.fillStyle = grad; ag.fillRect(0, 0, 256, 256);
  const alphaMap = new THREE.CanvasTexture(a);
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(size, size), new THREE.MeshStandardMaterial({
    map, alphaMap, transparent: true, depthWrite: false, roughness: 0.62, color: new THREE.Color(0.62, 0.6, 0.58),
  }));
  mesh.rotation.x = -Math.PI / 2;
  mesh.receiveShadow = true;
  mesh.renderOrder = -2;
  scene.add(mesh);

  const s = document.createElement('canvas');
  s.width = s.height = 128;
  const sg = s.getContext('2d');
  const sgrad = sg.createRadialGradient(64, 64, 0, 64, 64, 64);
  sgrad.addColorStop(0, 'rgba(0,0,0,0.5)'); sgrad.addColorStop(0.55, 'rgba(0,0,0,0.32)'); sgrad.addColorStop(1, 'rgba(0,0,0,0)');
  sg.fillStyle = sgrad; sg.fillRect(0, 0, 128, 128);
  const contact = new THREE.Mesh(new THREE.PlaneGeometry(2.9, 2.2), new THREE.MeshBasicMaterial({
    map: new THREE.CanvasTexture(s), transparent: true, depthWrite: false, toneMapped: false,
  }));
  contact.rotation.x = -Math.PI / 2;
  contact.position.y = 0.002;
  contact.renderOrder = -1;
  scene.add(contact);
}
floor();

// ---------- camera and controls ----------
const camera = new THREE.PerspectiveCamera(35, innerWidth / innerHeight, 0.02, 60);
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
function orbitLimits() {
  Object.assign(controls, {
    enableZoom: true, enablePan: true, rotateSpeed: 0.7, minDistance: 0.7, maxDistance: 6.5,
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
let spec = SPEC_FALLBACK;
const specReady = fetch('models/table.json').then((r) => (r.ok ? r.json() : null)).then((j) => { if (j && j.seats) spec = j; }).catch(() => {});

// ---------- screens ----------
let screensModule = null;
let GAMES = FALLBACK_GAMES;
const screensReady = import('./screens/index.js').then((m) => {
  screensModule = m;
  if (Array.isArray(m.GAMES) && m.GAMES.length) GAMES = m.GAMES;
}).catch(() => {}).finally(buildGameButtons);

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
function drawScreens(time) {
  const game = GAMES.find((g) => g.id === state.game);
  for (const s of screens) {
    s.material.emissiveIntensity = game ? (s.seat == null ? 1.15 : 1.0) : 0;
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
    }
    ctx.restore();
    s.texture.needsUpdate = true;
  }
  invalidate();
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
    screens.push({ mesh: o, canvas: c, ctx: c.getContext('2d'), texture, kind, seat, material });
  });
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
  const p = (async () => {
    const [center, seat] = key.split('-');
    if (standin) {
      await specReady;
      const { buildStandin } = await import('./dev/standin.js');
      return buildStandin(spec, center, seat);
    }
    return loader.loadAsync(`models/${key}.glb`);
  })();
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
  root.traverse((o) => {
    if (!o.isMesh) return;
    o.castShadow = true;
    o.receiveShadow = true;
    let inHidden = false;
    for (let p = o; p; p = p.parent) if (p === hidden) inHidden = true;
    const list = Array.isArray(o.material) ? o.material : [o.material];
    const up = list.map((m) => upgrade(m, o));
    o.material = Array.isArray(o.material) ? up : up[0];
    if (!inHidden) ghostable.push(o);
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
  gltf.prepared = { root, mixer, actions, hidden, ghostable };
  return gltf.prepared;
}

async function showVariation() {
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
  status.hidden = true;
  const next = prepare(gltf);
  if (current && current.root !== next.root) scene.remove(current.root);
  current = { ...next, key };
  scene.add(next.root);
  applyPose();
  setupScreens(next.root);
  applyXray();
  syncTracks();
  invalidate();
  if (seated()) setView(state.view, true);
}

function applyPose() {
  if (!current) return;
  for (const [name, a] of Object.entries(current.actions)) {
    const t = name === 'center' ? state.c : state.s;
    a.time = t * a.getClip().duration * 0.99999;
  }
  current.mixer.update(0);
  current.root.updateMatrixWorld(true);
  invalidate();
}

// ---------- x-ray ----------
const ghostCache = new WeakMap();
function applyXray() {
  if (!current) return;
  if (current.hidden) current.hidden.visible = state.xray;
  for (const o of current.ghostable) {
    if (state.xray) {
      if (!ghostCache.has(o)) ghostCache.set(o, o.material);
      const orig = ghostCache.get(o);
      const ghost = (Array.isArray(orig) ? orig : [orig]).map((m) => new THREE.MeshStandardMaterial({
        color: (m.userData.uniforms?.gtBase?.value || m.color || new THREE.Color(0.16, 0.085, 0.045)).clone().multiplyScalar(1.5),
        roughness: 0.6, transparent: true, opacity: 0.18, depthWrite: false,
      }));
      o.material = Array.isArray(orig) ? ghost : ghost[0];
      o.castShadow = false;
    } else if (ghostCache.has(o)) {
      const orig = ghostCache.get(o);
      const prevs = Array.isArray(o.material) ? o.material : [o.material];
      prevs.forEach((m) => { if (m !== orig) m.dispose(); });
      o.material = orig;
      o.castShadow = !/^screen_/.test(o.name);
      ghostCache.delete(o);
    }
  }
  invalidate();
}

// ---------- views ----------
let tween = null; // { from: {pos, look, fov}, to: {...}, target, start, dur }
const TABLE_TOP = 0.762;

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
}
function applyOffset() {
  if (free.x || free.y) camera.setViewOffset(innerWidth, innerHeight, free.x, free.y, innerWidth, innerHeight);
  else camera.clearViewOffset();
}
function fitDistance(radius, fov) {
  const v = 2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(fov) / 2) * free.h / innerHeight);
  const h = 2 * Math.atan(Math.tan(v / 2) * free.w / free.h);
  return radius / Math.sin(Math.min(v, h) / 2);
}

function seatEye(i) {
  const s = spec.seats.positions[i];
  const e = spec.people.eye;
  const x = (s.at[0] - s.in[0] * e.outside_edge) / 1000;
  const y = (s.at[1] - s.in[1] * e.outside_edge) / 1000;
  return new THREE.Vector3(x, e.z / 1000, -y);
}

function screenCenter(i) {
  const s = screens.find((k) => k.seat === i);
  if (s) return new THREE.Box3().setFromObject(s.mesh).getCenter(new THREE.Vector3());
  const p = spec.seats.positions[i];
  return new THREE.Vector3((p.at[0] + p.in[0] * 90) / 1000, TABLE_TOP + 0.05, -(p.at[1] + p.in[1] * 90) / 1000);
}

function pose(view) {
  const portrait = free.w / free.h < 0.9;
  if (view === 'top') {
    const fov = portrait ? 50 : 35;
    const radius = portrait ? 1.0 : 1.12;
    const target = new THREE.Vector3(state.center === 'leaf' && state.c > 0.5 && !portrait ? 0.35 : 0, TABLE_TOP, 0);
    const d = fitDistance(radius, fov);
    const off = portrait ? new THREE.Vector3(0.002, d, 0) : new THREE.Vector3(0, d, 0.002);
    return { pos: target.clone().add(off), look: target, target, fov };
  }
  let m = /^(seat|glance)-(\d)$/.exec(view);
  if (m) {
    const i = +m[2];
    const eye = seatEye(i);
    let dir, fov;
    if (m[1] === 'glance') {
      dir = screenCenter((i + 1) % 6).sub(eye).normalize();
      fov = portrait ? 62 : 46;
    } else {
      const toC = new THREE.Vector3(0, TABLE_TOP, 0).sub(eye).normalize();
      const toS = screenCenter(i).sub(eye).normalize();
      dir = toC.clone().add(toS.clone().multiplyScalar(portrait ? 1.15 : 0.85)).normalize();
      const spread = THREE.MathUtils.radToDeg(toC.angleTo(toS));
      fov = THREE.MathUtils.clamp(spread + 30, 56, portrait ? 86 : 74);
    }
    return { pos: eye, look: eye.clone().add(dir), target: eye.clone().add(dir.multiplyScalar(0.05)), fov };
  }
  const fov = portrait ? 52 : 35;
  const target = new THREE.Vector3(state.center === 'leaf' ? 0.25 : 0.05, 0.5, 0);
  const dir = new THREE.Vector3(0.95, 0.78, 1.25).normalize();
  const d = fitDistance(portrait ? 1.45 : 1.42, fov);
  return { pos: target.clone().add(dir.multiplyScalar(d)), look: target, target, fov };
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
  invalidate();
}
function setT(which, t) {
  if (which === 'center') state.c = t; else state.s = t;
  applyPose();
  syncTracks();
  writeURL();
}
function stepAnims(now) {
  let moving = false;
  for (const which of ['center', 'seat']) {
    const a = anims[which];
    if (!a) continue;
    const k = Math.min(1, (now - a.start) / a.dur);
    const t = a.from + (a.to - a.from) * smooth(k);
    if (which === 'center') state.c = t; else state.s = t;
    if (k >= 1) { anims[which] = null; writeURL(); }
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
  glance.disabled = !m;
  glance.setAttribute('aria-pressed', !!m && m[1] === 'glance');
  $('#xray').setAttribute('aria-pressed', state.xray);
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
});
$('#xray').addEventListener('click', () => { state.xray = !state.xray; applyXray(); syncUI(); writeURL(); });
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
// Missing or empty, and the Pictures entry stays hidden.
fetch('renders/index.json').then((r) => (r.ok ? r.json() : [])).then((list) => {
  const items = (Array.isArray(list) ? list : list.pictures || [])
    .map((x) => (typeof x === 'string' ? { file: x } : x))
    .filter((x) => x && typeof x.file === 'string' && /\.jpe?g$/i.test(x.file) && !x.file.includes('/'));
  if (!items.length) return;
  const open = $('#pictures-open');
  const gallery = $('#gallery');
  const strip = $('#gallery-strip');
  open.hidden = false;
  open.addEventListener('click', () => {
    if (!strip.childElementCount) {
      for (const it of items) {
        const f = document.createElement('figure');
        const img = document.createElement('img');
        img.loading = 'lazy'; img.decoding = 'async';
        img.src = 'renders/' + encodeURIComponent(it.file);
        img.alt = it.title || it.file.replace(/^\d+-|\.jpe?g$/gi, '').replace(/-/g, ' ');
        f.append(img);
        if (it.title) { const c = document.createElement('figcaption'); c.textContent = it.title; f.append(c); }
        strip.append(f);
      }
    }
    gallery.hidden = false;
    $('#gallery-close').focus();
  });
  const close = () => { gallery.hidden = true; open.focus(); };
  $('#gallery-close').addEventListener('click', close);
  addEventListener('keydown', (e) => { if (e.key === 'Escape' && !gallery.hidden) close(); });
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

let lastScreens = 0;
function frame(now) {
  requestAnimationFrame(frame);
  const a = stepTween(now);
  const b = stepAnims(now);
  const c = !a && controls.update();
  if (state.game !== 'off' && !reduced.matches && screens.length && now - lastScreens > (small ? 200 : 120) && !document.hidden) {
    lastScreens = now;
    drawScreens(now / 1000);
  }
  if (needs || a || b || c) {
    needs = false;
    renderer.render(scene, camera);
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
    setView(state.view, true);
  }
  syncUI();
  requestAnimationFrame(frame);
  Promise.all([specReady, screensReady]).then(showVariation);
}
start();
reduced.addEventListener?.('change', () => invalidate());
if (params.has('debug')) window.__gt = { state, setView, setT, drawScreens, scene, camera, controls, THREE, get current() { return current; }, screens };
