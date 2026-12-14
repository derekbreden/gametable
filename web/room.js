// The dining room at evening, from spec.room: plank floor, the north wall with its sliding glass
// door, the east wall the leaf caddy stands against, the kitchen island to the west and the
// chandelier over the table. Walls between the camera and the table step aside.
import * as THREE from 'three';

const lin = (r, g, b) => new THREE.Color().setRGB(r, g, b, THREE.LinearSRGBColorSpace);

function planks() {
  const c = document.createElement('canvas');
  c.width = 1024; c.height = 1024;
  const g = c.getContext('2d');
  let seed = 11;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  g.fillStyle = '#7d756c'; g.fillRect(0, 0, 1024, 1024);
  const rowH = 1024 / 8; // 8 boards across the tile
  for (let r = 0; r < 8; r++) {
    let x = -rnd() * 1024;
    while (x < 1024) {
      const len = 500 + rnd() * 700;
      const l = 120 + rnd() * 22 - 11;
      const y0 = r * rowH;
      g.fillStyle = `rgb(${l + 12},${l + 5},${l - 5})`;
      g.fillRect(x + 1, y0 + 1, len - 2, rowH - 2);
      for (let k = 0; k < 40; k++) {
        g.fillStyle = `rgba(${60 + rnd() * 30},${52 + rnd() * 20},${44},${0.025 + rnd() * 0.05})`;
        g.fillRect(x, y0 + 2 + rnd() * (rowH - 4), len, 0.6 + rnd() * 1.6);
      }
      g.fillStyle = 'rgba(38,32,26,0.6)';
      g.fillRect(x, y0, 1.5, rowH);
      x += len;
    }
    g.fillStyle = 'rgba(38,32,26,0.55)';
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

export function buildRoom(scene, spec, small) {
  const R = spec.room || {};
  const north = -(R.north_wall_y ?? 1950) / 1000;
  const east = (R.east_wall_x ?? 2038) / 1000;
  const west = -east;
  const wallH = (R.ceiling?.height_at_north_wall ?? 2440) / 1000;
  const group = new THREE.Group();
  group.name = 'room';
  scene.add(group);

  // floor: boards about 180 mm wide running east-west, fading out toward the open south
  const size = 16;
  const map = planks();
  map.repeat.set(size / 2.6, size / (8 * 0.18));
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(size, size), new THREE.MeshStandardMaterial({
    map, roughness: 0.55, color: lin(0.62, 0.58, 0.54), transparent: true, depthWrite: false, dithering: true,
    alphaMap: radial([[0, '#fff'], [0.3, '#fff'], [0.55, '#666'], [0.8, '#000']]),
  }));
  floor.rotation.x = -Math.PI / 2;
  floor.position.set(0, 0, 0.8);
  floor.receiveShadow = true;
  floor.renderOrder = -3;
  group.add(floor);

  const contact = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 2.05), new THREE.MeshBasicMaterial({
    map: radial([[0, 'rgba(0,0,0,0.55)'], [0.5, 'rgba(0,0,0,0.35)'], [1, 'rgba(0,0,0,0)']]),
    transparent: true, depthWrite: false, toneMapped: false,
  }));
  contact.rotation.x = -Math.PI / 2;
  contact.position.y = 0.002;
  contact.renderOrder = -2;
  group.add(contact);

  const paint = new THREE.MeshStandardMaterial({ color: lin(0.30, 0.27, 0.235), roughness: 0.92, envMapIntensity: 0.45, dithering: true });
  const trim = new THREE.MeshStandardMaterial({ color: lin(0.72, 0.71, 0.68), roughness: 0.5 });
  const dark = new THREE.MeshStandardMaterial({ color: lin(0.02, 0.018, 0.016), roughness: 0.4, metalness: 0.6 });
  const walls = [];
  const box = (w, h, d, m, x, y, z, parent = group) => {
    const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m);
    b.position.set(x, y, z);
    b.receiveShadow = true;
    parent.add(b);
    return b;
  };

  // north wall with the sliding glass door, night outside
  const nw = new THREE.Group();
  nw.userData.hideWhen = (cam) => cam.z < north + 0.05;
  const dw = (R.door?.width ?? 1830) / 1000, dh = (R.door?.height ?? 2032) / 1000, dx = (R.door?.center_x ?? 0) / 1000;
  const span = east - west;
  const leftW = dx - dw / 2 - west, rightW = east - (dx + dw / 2);
  box(leftW, wallH, 0.1, paint, west + leftW / 2, wallH / 2, north - 0.05, nw);
  box(rightW, wallH, 0.1, paint, east - rightW / 2, wallH / 2, north - 0.05, nw);
  box(dw, wallH - dh, 0.1, paint, dx, dh + (wallH - dh) / 2, north - 0.05, nw);
  const glass = new THREE.Mesh(new THREE.PlaneGeometry(dw, dh), new THREE.MeshPhysicalMaterial({
    color: lin(0.004, 0.006, 0.01), roughness: 0.05, metalness: 0, emissive: lin(0.012, 0.02, 0.04), clearcoat: 1,
  }));
  glass.position.set(dx, dh / 2, north - 0.04);
  nw.add(glass);
  box(0.04, dh, 0.06, dark, dx - dw / 2 + 0.02, dh / 2, north - 0.02, nw);
  box(0.04, dh, 0.06, dark, dx + dw / 2 - 0.02, dh / 2, north - 0.02, nw);
  box(0.05, dh, 0.06, dark, dx, dh / 2, north - 0.02, nw);
  box(dw, 0.04, 0.06, dark, dx, dh - 0.02, north - 0.02, nw);
  box(leftW, 0.1, 0.015, trim, west + leftW / 2, 0.05, north + 0.0075, nw);
  box(rightW, 0.1, 0.015, trim, east - rightW / 2, 0.05, north + 0.0075, nw);
  group.add(nw);
  walls.push(nw);
  void span;

  // east wall, where the leaf caddy stands
  const ew = new THREE.Group();
  ew.userData.hideWhen = (cam) => cam.x > east - 0.05;
  const depth = 4.2;
  box(0.1, wallH, depth, paint, east + 0.05, wallH / 2, north + depth / 2, ew);
  box(0.015, 0.1, depth, trim, east - 0.0075, 0.05, north + depth / 2, ew);
  group.add(ew);
  walls.push(ew);

  // the kitchen island to the west, dark espresso with a pale stone top
  const isl = new THREE.Group();
  isl.userData.hideWhen = (cam) => cam.x < west - 0.2;
  const espresso = new THREE.MeshStandardMaterial({ color: lin(0.03, 0.02, 0.015), roughness: 0.45, envMapIntensity: 0.5 });
  const stone = new THREE.MeshPhysicalMaterial({ color: lin(0.2, 0.19, 0.17), roughness: 0.3, clearcoat: 0.4, envMapIntensity: 0.5 });
  box(0.9, 0.88, 2.4, espresso, west - 0.55, 0.44, 0, isl);
  box(1.12, 0.03, 2.5, stone, west - 0.5, 0.895, 0, isl);
  group.add(isl);
  walls.push(isl);

  // the chandelier: a dark bronze ring of six warm lamps
  const ch = R.chandelier || {};
  const chY = (ch.bottom_z ?? 1700) / 1000;
  const bronze = new THREE.MeshStandardMaterial({ color: lin(0.09, 0.06, 0.035), roughness: 0.35, metalness: 1 });
  const lamp = new THREE.Group();
  lamp.position.set((ch.at?.[0] ?? 0) / 1000, chY, -(ch.at?.[1] ?? 0) / 1000);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.34, 0.012, 12, 64), bronze);
  ring.rotation.x = Math.PI / 2;
  ring.position.y = 0.06;
  lamp.add(ring);
  const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.006, 0.006, 1.2, 8), bronze);
  rod.position.y = 0.66;
  lamp.add(rod);
  const glow = new THREE.MeshStandardMaterial({ color: 0x000000, emissive: lin(1.0, 0.62, 0.3), emissiveIntensity: 6 });
  const shade = new THREE.MeshStandardMaterial({ color: lin(0.5, 0.42, 0.33), roughness: 0.9, emissive: lin(0.5, 0.3, 0.14), emissiveIntensity: 0.6, side: THREE.DoubleSide });
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * Math.PI * 2;
    const x = Math.cos(a) * 0.34, z = Math.sin(a) * 0.34;
    const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.018, 12, 8), glow);
    bulb.position.set(x, 0.09, z);
    lamp.add(bulb);
    const s = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.06, 0.09, 24, 1, true), shade);
    s.position.set(x, 0.11, z);
    lamp.add(s);
  }
  const spokes = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.03, 16), bronze);
  spokes.position.y = 0.06;
  lamp.add(spokes);
  lamp.userData.hideWhen = (cam) => cam.y > chY + 0.15;
  group.add(lamp);
  walls.push(lamp);

  const bulbLight = new THREE.PointLight(lin(1.0, 0.68, 0.4), 3.2, 0, 2);
  bulbLight.position.set(lamp.position.x, chY + 0.1, lamp.position.z);
  scene.add(bulbLight);

  // the shadow-casting light: the chandelier's spread, from overhead and a little south-east
  const key = new THREE.DirectionalLight(lin(1.0, 0.78, 0.55), 1.6);
  key.position.set(0.9, 4.5, 1.3);
  key.castShadow = true;
  key.shadow.mapSize.set(small ? 1024 : 2048, small ? 1024 : 2048);
  Object.assign(key.shadow.camera, { left: -2.2, right: 2.4, top: 2.0, bottom: -2.0, near: 1.5, far: 7 });
  key.shadow.bias = -0.0004;
  key.shadow.normalBias = 0.02;
  key.shadow.radius = 9;
  key.shadow.blurSamples = 16;
  scene.add(key, key.target);

  // dusk through the glass door
  const dusk = new THREE.DirectionalLight(lin(0.45, 0.55, 0.85), 0.35);
  dusk.position.set(-0.5, 1.6, -4);
  scene.add(dusk);

  return {
    update(camera) {
      let changed = false;
      for (const w of walls) {
        const v = !w.userData.hideWhen(camera.position);
        if (w.visible !== v) { w.visible = v; changed = true; }
      }
      return changed;
    },
  };
}
