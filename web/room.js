// Light from the real room: web/env/<light>.hdr are 360-degree Cycles renders of the dining
// room from the table's center at 0.95 m, without the table. Everything this file needs from
// them is measured when they load, so a re-rendered panorama needs no change here:
// - white balance: the average colour of the lit room (its warm-grey walls, white trim and
//   floor, leaving out the darkest pixels and the lamps themselves) is taken as the light's
//   colour and turned toward a warm white, as a camera set near 3200 K would;
// - exposure and key light: from the light falling on the table top (the upper hemisphere,
//   cosine-weighted), so the top sits at the same rich mid-tone in any panorama.
// The balanced panorama lights the table (PMREM), and, softened, is projected from the point it
// was taken onto a box the size of the room in spec.room, so its floor lies on the ground and its
// walls stand where the walls are. A wall between the camera and the table is not drawn.
import * as THREE from 'three';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';

const lin = (r, g, b) => new THREE.Color().setRGB(r, g, b, THREE.LinearSRGBColorSpace);

// The panoramas look north (-Z) at their center; three's equirect lookup puts the image center
// on +X, so the room turns a quarter turn about the vertical.
export const ENV_YAW = Math.PI / 2;
const CAPTURE_HEIGHT = 0.95;

const LIGHTS = {
  // `white`: the colour the panorama's light should keep after balancing (warm for lamps).
  evening: { file: 'env/evening.hdr', white: [1.0, 0.79, 0.57], key: 0.9, keyFrom: [0.15, 3.2, 0.1], backdrop: 0.7, mid: 1.0 },
  day: { file: 'env/day.hdr', white: [1.0, 0.975, 0.93], key: 0.7, keyFrom: [0.2, 2.4, -4.0], backdrop: 0.72, mid: 1.0 },
};

function radial(stops, size = 256) {
  const a = document.createElement('canvas');
  a.width = a.height = size;
  const g = a.getContext('2d');
  const grad = g.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  for (const [o, c] of stops) grad.addColorStop(o, c);
  g.fillStyle = grad; g.fillRect(0, 0, size, size);
  return new THREE.CanvasTexture(a);
}

const luma = (r, g, b) => 0.2126 * r + 0.7152 * g + 0.0722 * b;

// Measure and balance a float RGBA equirect in place; returns what the lighting needs.
function balance(data, w, h, white) {
  const n = w * h;
  const L = new Float32Array(n);
  for (let i = 0; i < n; i++) L[i] = luma(data[i * 4], data[i * 4 + 1], data[i * 4 + 2]);
  const sorted = Float32Array.from(L).sort();
  const lo = sorted[Math.floor(n * 0.4)], hi = sorted[Math.floor(n * 0.97)];
  let r = 0, g = 0, b = 0;
  for (let i = 0; i < n; i++) if (L[i] >= lo && L[i] <= hi) { r += data[i * 4]; g += data[i * 4 + 1]; b += data[i * 4 + 2]; }
  const gain = [white[0] / Math.max(r, 1e-6), white[1] / Math.max(g, 1e-6), white[2] / Math.max(b, 1e-6)];
  const norm = luma(r * gain[0], g * gain[1], b * gain[2]) / Math.max(luma(r, g, b), 1e-6);
  for (let k = 0; k < 3; k++) gain[k] /= norm;
  // light on a horizontal surface: upper hemisphere, cosine and solid-angle weighted
  let up = 0, wsum = 0;
  for (let y = 0; y < h / 2; y++) {
    const theta = ((y + 0.5) / h) * Math.PI; // from the zenith
    const wgt = Math.cos(theta) * Math.sin(theta);
    for (let x = 0; x < w; x++) {
      const i = y * w + x;
      data[i * 4] *= gain[0]; data[i * 4 + 1] *= gain[1]; data[i * 4 + 2] *= gain[2];
      up += luma(data[i * 4], data[i * 4 + 1], data[i * 4 + 2]) * wgt;
      wsum += wgt;
    }
  }
  for (let i = (h / 2) * w; i < n; i++) { data[i * 4] *= gain[0]; data[i * 4 + 1] *= gain[1]; data[i * 4 + 2] *= gain[2]; }
  return { gain, up: up / wsum };
}

function halfTexture(data, w, h) {
  const out = new Uint16Array(data.length);
  for (let i = 0; i < data.length; i++) out[i] = THREE.DataUtils.toHalfFloat(Math.min(data[i], 65000));
  const t = new THREE.DataTexture(out, w, h, THREE.RGBAFormat, THREE.HalfFloatType);
  t.mapping = THREE.EquirectangularReflectionMapping;
  t.colorSpace = THREE.LinearSRGBColorSpace;
  t.magFilter = t.minFilter = THREE.LinearFilter;
  t.generateMipmaps = false;
  t.flipY = true; // as the HDR loader leaves its own textures
  t.needsUpdate = true;
  return t;
}

// Half the size and a soft box blur: the room reads, its detail does not.
function soften(data, w, h, passes = 2) {
  const W = w / 2, H = h / 2;
  let a = new Float32Array(W * H * 4);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) for (let c = 0; c < 4; c++) {
    const s = (i, j) => data[((2 * y + j) * w + 2 * x + i) * 4 + c];
    a[(y * W + x) * 4 + c] = (s(0, 0) + s(1, 0) + s(0, 1) + s(1, 1)) / 4;
  }
  for (let p = 0; p < passes; p++) {
    const b = new Float32Array(a.length);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) for (let c = 0; c < 3; c++) {
      let sum = 0;
      for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) {
        const yy = Math.min(H - 1, Math.max(0, y + j)), xx = (x + i + W) % W;
        sum += a[(yy * W + xx) * 4 + c];
      }
      b[(y * W + x) * 4 + c] = sum / 9;
    }
    for (let i = 3; i < b.length; i += 4) b[i] = 1;
    a = b;
  }
  return { data: a, w: W, h: H };
}

function roomBox(spec) {
  const R = spec?.room || {};
  const east = (R.east_wall_x ?? 2038) / 1000;
  const north = (R.north_wall_y ?? 1950) / 1000;
  const south = north + (R.south_open ?? 5400) / 1000;
  const ceiling = (R.ceiling?.height_at_north_wall ?? 2440) / 1000 + 0.5;
  return { minX: -east, maxX: east, minZ: -north, maxZ: south, h: ceiling };
}

function projector(map, box, gain) {
  const geo = new THREE.BoxGeometry(box.maxX - box.minX, box.h, box.maxZ - box.minZ);
  geo.translate((box.maxX + box.minX) / 2, box.h / 2, (box.maxZ + box.minZ) / 2);
  const mat = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false,
    uniforms: { map: { value: map }, capture: { value: new THREE.Vector3(0, CAPTURE_HEIGHT, 0) }, yaw: { value: ENV_YAW }, gain: { value: gain } },
    vertexShader: `varying vec3 vW; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `#include <common>
      uniform sampler2D map; uniform vec3 capture; uniform float yaw; uniform float gain; varying vec3 vW;
      void main() {
        vec3 d = normalize(vW - capture);
        float c = cos(yaw), s = sin(yaw);
        d = vec3(c * d.x - s * d.z, d.y, s * d.x + c * d.z);
        vec2 uv = vec2(atan(d.z, d.x) * RECIPROCAL_PI2 + 0.5, asin(clamp(d.y, -1.0, 1.0)) * RECIPROCAL_PI + 0.5);
        gl_FragColor = vec4(texture2D(map, uv).rgb * gain, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  mat.toneMapped = true;
  const mesh = new THREE.Mesh(geo, mat);
  mesh.renderOrder = -4;
  return mesh;
}

export function buildRoom(scene, renderer, small, onChange, getSpec = () => null) {
  const pmrem = new THREE.PMREMGenerator(renderer);
  const loader = new HDRLoader().setDataType(THREE.FloatType);
  const cache = {};
  scene.environmentRotation.set(0, ENV_YAW, 0);

  // the table's own shadows on the panorama's floor, and a soft contact shadow
  const catcher = new THREE.Mesh(new THREE.PlaneGeometry(8, 8), new THREE.ShadowMaterial({ opacity: 0.45, depthWrite: false }));
  catcher.rotation.x = -Math.PI / 2;
  catcher.position.y = 0.001;
  catcher.receiveShadow = true;
  catcher.renderOrder = -2;
  scene.add(catcher);
  const contact = new THREE.Mesh(new THREE.PlaneGeometry(2.5, 1.95), new THREE.MeshBasicMaterial({
    map: radial([[0, 'rgba(0,0,0,0.6)'], [0.5, 'rgba(0,0,0,0.38)'], [1, 'rgba(0,0,0,0)']]),
    transparent: true, depthWrite: false, toneMapped: false,
  }));
  contact.rotation.x = -Math.PI / 2;
  contact.position.y = 0.002;
  contact.renderOrder = -1;
  scene.add(contact);
  // the floor falls off gently away from the table
  const falloff = new THREE.Mesh(new THREE.PlaneGeometry(16, 16), new THREE.MeshBasicMaterial({
    map: radial([[0, 'rgba(0,0,0,0)'], [0.14, 'rgba(0,0,0,0)'], [0.45, 'rgba(0,0,0,0.38)'], [1, 'rgba(0,0,0,0.6)']]),
    transparent: true, depthWrite: false, toneMapped: false,
  }));
  falloff.rotation.x = -Math.PI / 2;
  falloff.position.y = 0.0015;
  falloff.renderOrder = -2;
  scene.add(falloff);

  const key = new THREE.DirectionalLight(0xffffff, 1);
  key.castShadow = true;
  key.shadow.mapSize.set(small ? 1024 : 2048, small ? 1024 : 2048);
  Object.assign(key.shadow.camera, { left: -2.3, right: 2.5, top: 2.2, bottom: -2.2, near: 0.5, far: 9 });
  key.shadow.bias = -0.0004;
  key.shadow.normalBias = 0.02;
  key.shadow.radius = 6;
  scene.add(key, key.target);

  let sky = null;
  let token = 0;
  async function set(name) {
    const L = LIGHTS[name] || LIGHTS.evening;
    const mine = ++token;
    if (!cache[name]) {
      cache[name] = loader.loadAsync(L.file).then((tex) => {
        performance.mark(`gt-${name}-loaded`);
        const { data, width: w, height: h } = tex.image;
        const m = balance(data, w, h, L.white);
        const env = pmrem.fromEquirectangular(halfTexture(data, w, h)).texture;
        const soft = soften(data, w, h);
        const back = halfTexture(soft.data, soft.w, soft.h);
        tex.dispose();
        performance.mark(`gt-${name}-ready`);
        return { env, back, m };
      });
    }
    let got;
    try { got = await cache[name]; } catch (e) { delete cache[name]; console.warn('room light:', e); return; }
    if (mine !== token) return;
    const { m } = got;
    scene.environment = got.env;
    scene.environmentIntensity = 1;
    if (sky) { scene.remove(sky); sky.geometry.dispose(); sky.material.dispose(); }
    sky = projector(got.back, roomBox(getSpec()), L.backdrop);
    scene.add(sky);
    scene.background = null;
    // key light: the balanced light's colour, a share of what reaches the top from the room
    key.color.setRGB(L.white[0], L.white[1], L.white[2], THREE.LinearSRGBColorSpace);
    key.intensity = L.key * m.up * Math.PI;
    key.position.set(...L.keyFrom);
    // exposure: the top's light (room plus key) brought to one level
    renderer.toneMappingExposure = (L.mid * 1.15) / (m.up * (1 + L.key));
    onChange?.();
  }
  return { set, key, ready: (name) => cache[name] };
}
