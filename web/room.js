// Light from the real room: web/env/<light>.hdr are 360-degree Cycles renders of the dining
// room from the table's center at 0.95 m, without the table. They light the table (PMREM) and,
// blurred, stand behind it. A plank floor under the table fades into them; a key light casts the
// table's shadow from the chandelier (evening) or the door (day).
import * as THREE from 'three';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';

const lin = (r, g, b) => new THREE.Color().setRGB(r, g, b, THREE.LinearSRGBColorSpace);

// The panoramas look north (-Z) at their center; three's equirect lookup puts the image center
// on +X, so the room turns a quarter turn about the vertical.
export const ENV_YAW = Math.PI / 2;

const LIGHTS = {
  evening: {
    file: 'env/evening.hdr', env: 1.1, backdrop: 0.26,
    key: { color: lin(1.0, 0.74, 0.48), intensity: 1.5, from: [0.15, 3.2, 0.1] },
    floor: lin(0.32, 0.31, 0.30), exposure: 1.22,
  },
  day: {
    file: 'env/day.hdr', env: 0.42, backdrop: 0.08,
    key: { color: lin(0.92, 0.95, 1.0), intensity: 1.3, from: [0.2, 2.4, -4.0] },
    floor: lin(0.42, 0.41, 0.39), exposure: 0.8,
  },
};

function planks() {
  const c = document.createElement('canvas');
  c.width = 1024; c.height = 1024;
  const g = c.getContext('2d');
  let seed = 11;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  g.fillStyle = '#7d756c'; g.fillRect(0, 0, 1024, 1024);
  const rowH = 1024 / 8;
  for (let r = 0; r < 8; r++) {
    let x = -rnd() * 1024;
    while (x < 1024) {
      const len = 500 + rnd() * 700;
      const l = 120 + rnd() * 22 - 11;
      const y0 = r * rowH;
      g.fillStyle = `rgb(${l + 10},${l + 5},${l - 3})`;
      g.fillRect(x + 1, y0 + 1, len - 2, rowH - 2);
      for (let k = 0; k < 40; k++) {
        g.fillStyle = `rgba(${60 + rnd() * 30},${52 + rnd() * 20},${46},${0.025 + rnd() * 0.05})`;
        g.fillRect(x, y0 + 2 + rnd() * (rowH - 4), len, 0.6 + rnd() * 1.6);
      }
      g.fillStyle = 'rgba(38,32,26,0.55)';
      g.fillRect(x, y0, 1.5, rowH);
      x += len;
    }
    g.fillStyle = 'rgba(38,32,26,0.5)';
    g.fillRect(0, r * rowH, 1024, 1.5);
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = 8;
  return t;
}

function radial(stops) {
  const a = document.createElement('canvas');
  a.width = a.height = 256;
  const g = a.getContext('2d');
  const grad = g.createRadialGradient(128, 128, 0, 128, 128, 128);
  for (const [o, c] of stops) grad.addColorStop(o, c);
  g.fillStyle = grad; g.fillRect(0, 0, 256, 256);
  return new THREE.CanvasTexture(a);
}

export function buildRoom(scene, renderer, small, onChange) {
  const pmrem = new THREE.PMREMGenerator(renderer);
  const loader = new HDRLoader();
  const cache = {};
  scene.environmentRotation.set(0, ENV_YAW, 0);
  scene.backgroundRotation.set(0, ENV_YAW, 0);
  scene.backgroundBlurriness = 0.3;

  // floor: boards about 180 mm wide running east-west, fading into the backdrop
  const size = 12;
  const map = planks();
  map.repeat.set(size / 2.6, size / (8 * 0.18));
  const floorMat = new THREE.MeshStandardMaterial({
    map, roughness: 0.6, transparent: true, depthWrite: false, dithering: true,
    alphaMap: radial([[0, '#fff'], [0.22, '#fff'], [0.42, '#777'], [0.62, '#000']]),
  });
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(size, size), floorMat);
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  floor.renderOrder = -3;
  scene.add(floor);

  const contact = new THREE.Mesh(new THREE.PlaneGeometry(2.5, 1.95), new THREE.MeshBasicMaterial({
    map: radial([[0, 'rgba(0,0,0,0.6)'], [0.5, 'rgba(0,0,0,0.38)'], [1, 'rgba(0,0,0,0)']]),
    transparent: true, depthWrite: false, toneMapped: false,
  }));
  contact.rotation.x = -Math.PI / 2;
  contact.position.y = 0.002;
  contact.renderOrder = -2;
  scene.add(contact);

  const key = new THREE.DirectionalLight(0xffffff, 1);
  key.castShadow = true;
  key.shadow.mapSize.set(small ? 1024 : 2048, small ? 1024 : 2048);
  Object.assign(key.shadow.camera, { left: -2.3, right: 2.5, top: 2.2, bottom: -2.2, near: 0.5, far: 9 });
  key.shadow.bias = -0.0004;
  key.shadow.normalBias = 0.02;
  key.shadow.radius = 6;
  scene.add(key, key.target);

  let token = 0;
  async function set(name) {
    const L = LIGHTS[name] || LIGHTS.evening;
    const mine = ++token;
    if (!cache[name]) {
      cache[name] = loader.loadAsync(L.file).then((tex) => {
        tex.mapping = THREE.EquirectangularReflectionMapping;
        const env = pmrem.fromEquirectangular(tex).texture;
        return { tex, env };
      });
    }
    let got;
    try { got = await cache[name]; } catch (e) { delete cache[name]; console.warn('room light:', e); return; }
    if (mine !== token) return;
    scene.environment = got.env;
    scene.environmentIntensity = L.env;
    scene.background = got.tex;
    scene.backgroundIntensity = L.backdrop;
    key.color.copy(L.key.color);
    key.intensity = L.key.intensity;
    key.position.set(...L.key.from);
    floorMat.color.copy(L.floor);
    renderer.toneMappingExposure = L.exposure;
    onChange?.();
  }
  return { set, key };
}
