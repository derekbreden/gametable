// Development stand-in for web/models/<center>-<seat>.glb, used only with ?standin=1.
// Same node names, the `hidden` group, the `screen_*` meshes with 0-1 UVs (glTF orientation:
// v = 0 at the image's top) and the `center` and `seat` animations, in Y-up metres.
import * as THREE from 'three';

const FPS = 24;
const END = 100 / FPS;

const P = (x, y, z) => new THREE.Vector3(x / 1000, z / 1000, -y / 1000);

const COLORS = {
  walnut: [0.16, 0.085, 0.045], walnut_figured: [0.19, 0.10, 0.05], bronze: [0.11, 0.075, 0.045],
  steel: [0.25, 0.26, 0.27], leather: [0.20, 0.10, 0.05], felt: [0.07, 0.085, 0.07],
  glass_cover: [0.02, 0.02, 0.02], frit_black: [0.004, 0.004, 0.004], housing_black: [0.015, 0.015, 0.016],
};
const mats = {};
function mat(name) {
  if (!mats[name]) {
    const c = COLORS[name] || [0.05, 0.1, 0.12];
    mats[name] = new THREE.MeshStandardMaterial({ name, color: new THREE.Color().setRGB(...c, THREE.LinearSRGBColorSpace) });
  }
  return mats[name];
}

function box(name, size, material, pos) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(size[0] / 1000, size[2] / 1000, size[1] / 1000), mat(material));
  m.name = name;
  if (pos) m.position.copy(pos);
  return m;
}

function screen(name, w, h, facing) {
  const g = new THREE.PlaneGeometry(w / 1000, h / 1000);
  const uv = g.attributes.uv;
  for (let i = 0; i < uv.count; i++) uv.setY(i, 1 - uv.getY(i));
  if (facing === 'up') g.rotateX(-Math.PI / 2);
  if (facing === 'down') { g.rotateX(Math.PI / 2); }
  if (facing === 'lid') g.rotateX(Math.PI / 2);
  const m = new THREE.Mesh(g, mat(name));
  m.name = name;
  return m;
}

export function buildStandin(spec, center, seat) {
  const root = new THREE.Group();
  root.name = 'table';
  const T = spec.table;
  const topZ = T.height - T.top.thickness / 2;
  const L = T.length, W = T.width, oL = T.top.opening.length, oW = T.top.opening.width;
  const sw = (W - oW) / 2, rl = (L - oL) / 2;
  root.add(box('stile_south', [L, sw, 57], 'walnut', P(0, -(oW / 2 + sw / 2), topZ)));
  root.add(box('stile_north', [L, sw, 57], 'walnut', P(0, oW / 2 + sw / 2, topZ)));
  root.add(box('end_rail_east', [rl, oW, 57], 'walnut', P(oL / 2 + rl / 2, 0, topZ)));
  root.add(box('end_rail_west', [rl, oW, 57], 'walnut', P(-(oL / 2 + rl / 2), 0, topZ)));
  const legH = T.height - 57;
  for (const [sx, sy, n] of [[1, 1, 'ne'], [-1, 1, 'nw'], [1, -1, 'se'], [-1, -1, 'sw']]) {
    const x = sx * (L / 2 - 14 - 65), y = sy * (W / 2 - 14 - 65);
    root.add(box('leg_' + n, [130, 130, legH], 'walnut', P(x, y, legH / 2)));
    root.add(box('sabot_' + n, [104, 104, 62], 'bronze', P(x, y, 31)));
  }
  root.add(box('apron_south', [L - 300, 32, 76], 'walnut', P(0, -(W / 2 - 40), legH - 38)));
  root.add(box('apron_north', [L - 300, 32, 76], 'walnut', P(0, W / 2 - 40, legH - 38)));

  const hidden = new THREE.Group();
  hidden.name = 'hidden';
  hidden.add(box('steel_ring_south', [1334, 40, 80], 'steel', P(0, -382, legH - 40)));
  hidden.add(box('steel_ring_north', [1334, 40, 80], 'steel', P(0, 382, legH - 40)));
  hidden.add(box('steel_ring_east', [40, 724, 80], 'steel', P(647, 0, legH - 40)));
  hidden.add(box('steel_ring_west', [40, 724, 80], 'steel', P(-647, 0, legH - 40)));
  hidden.add(box('center_panel_electronics', [1100, 600, 30], 'housing_black', P(0, 0, legH - 120)));
  root.add(hidden);

  const tracks = { center: [], seat: [] };
  const times = [0, END * 0.45, END];

  if (center === 'leaf') {
    root.add(box('well', [oL, oW, 10], 'frit_black', P(0, 0, T.height - 25 - 12)));
    const sc = screen('screen_center', 1209.6, 680.4, 'up');
    sc.position.copy(P(0, 0, T.height - 25 + 0.5));
    root.add(sc);
    root.add(box('caddy', [210, 760, 40], 'walnut', P(1900, 600, 20)));
    for (let i = 0; i < 3; i++) {
      const leaf = box('leaf_' + (i + 1), [412, 710, 22], 'walnut', P((i - 1) * 413, 0, T.height - 11));
      root.add(leaf);
      const a = leaf.position.clone();
      const b = a.clone().add(new THREE.Vector3(0, 0.35, 0));
      const c = P(1900 + (i - 1) * 48, 600, 40 + 206);
      tracks.center.push(new THREE.VectorKeyframeTrack(leaf.name + '.position', times, [...a.toArray(), ...b.toArray(), ...c.toArray()]));
      const q0 = new THREE.Quaternion(), q1 = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), Math.PI / 2);
      const q2 = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), Math.PI / 2);
      tracks.center.push(new THREE.QuaternionKeyframeTrack(leaf.name + '.quaternion', times, [...q0.toArray(), ...q0.toArray(), ...q2.toArray()]));
      void q1;
    }
  } else {
    const slab = new THREE.Group();
    slab.name = 'turn_slab';
    slab.position.copy(P(0, 0, spec.center.variants.turn.axis_z));
    const body = box('turn_body', [1238, 708, 80], 'walnut_figured', new THREE.Vector3());
    slab.add(body);
    const sc = screen('screen_center', 1209.6, 680.4, 'down');
    sc.position.set(0, -0.0405, 0);
    slab.add(sc);
    root.add(slab);
    const q = (a) => new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), a).toArray();
    const base = slab.position;
    tracks.center.push(new THREE.VectorKeyframeTrack('turn_slab.position', [0, END * 0.15, END * 0.85, END],
      [...base.toArray(), base.x, base.y + 0.02, base.z, base.x, base.y + 0.02, base.z, ...base.toArray()]));
    tracks.center.push(new THREE.QuaternionKeyframeTrack('turn_slab.quaternion', [0, END * 0.15, END * 0.5, END * 0.85, END],
      [...q(0), ...q(0), ...q(Math.PI / 2), ...q(Math.PI), ...q(Math.PI)]));
  }

  for (const s of spec.seats.positions) {
    const n = s.id;
    const mod = new THREE.Group();
    mod.name = 'seat_module_' + n;
    mod.position.copy(P(s.at[0], s.at[1], T.height));
    const inn = new THREE.Vector3(s.in[0], 0, -s.in[1]);
    mod.rotation.y = Math.atan2(-inn.x, -inn.z);
    root.add(mod);
    if (seat === 'fold') {
      const pivot = new THREE.Group();
      pivot.name = 'fold_lid_' + n;
      pivot.position.set(0, 0, -0.154);
      const lid = box('fold_lid_body_' + n, [372, 124, 20], 'walnut', new THREE.Vector3(0, -0.010, 0.062));
      pivot.add(lid);
      const sc = screen('screen_seat_' + n, 341.9, 97.9, 'lid');
      sc.position.set(0, -0.0205, 0.062);
      pivot.add(sc);
      mod.add(pivot);
      const q = (a) => new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), a).toArray();
      tracks.seat.push(new THREE.QuaternionKeyframeTrack(pivot.name + '.quaternion', [0, END], [...q(0), ...q(-135 * Math.PI / 180)]));
    } else if (seat === 'rise') {
      const g = new THREE.Group();
      g.name = 'rise_screen_' + n;
      g.position.set(0, -0.004, -0.112);
      g.add(box('rise_housing_' + n, [376, 12, 126], 'housing_black', new THREE.Vector3(0, -0.063 - 0.012, 0)));
      g.add(box('rise_cap_' + n, [376, 30, 12], 'walnut', new THREE.Vector3(0, -0.002, 0)));
      const sc = screen('screen_seat_' + n, 341.9, 97.9);
      sc.position.set(0, -0.075, 0.0065);
      g.add(sc);
      mod.add(g);
      const p0 = g.position.toArray(), p1 = [0, 0.126, -0.112];
      tracks.seat.push(new THREE.VectorKeyframeTrack(g.name + '.position', [0, END * 0.7, END], [...p0, ...p1, ...p1]));
      const q = (a) => new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), a).toArray();
      tracks.seat.push(new THREE.QuaternionKeyframeTrack(g.name + '.quaternion', [0, END * 0.7, END], [...q(0), ...q(0), ...q(-18 * Math.PI / 180)]));
    } else {
      const d = new THREE.Group();
      d.name = 'slide_drawer_' + n;
      d.position.set(0, -0.057 - 0.040, -0.024 - 0.120);
      d.add(box('slide_front_' + n, [400, 20, 72], 'walnut', new THREE.Vector3(0, 0, 0.130)));
      d.add(box('slide_box_' + n, [380, 240, 10], 'felt', new THREE.Vector3(0, -0.02, 0)));
      const tilt = new THREE.Group();
      tilt.name = 'slide_slate_' + n;
      tilt.position.set(0, -0.005, 0.08);
      tilt.add(box('slide_slate_body_' + n, [310, 184, 8], 'housing_black', new THREE.Vector3(0, 0, -0.092)));
      const sc = screen('screen_seat_' + n, 294.4, 165.6, 'up');
      sc.position.set(0, 0.0045, -0.092);
      tilt.add(sc);
      d.add(tilt);
      mod.add(d);
      const p0 = d.position.toArray(), p1 = [p0[0], p0[1], p0[2] + 0.224];
      tracks.seat.push(new THREE.VectorKeyframeTrack(d.name + '.position', [0, END * 0.75, END], [...p0, ...p1, ...p1]));
      const q = (a) => new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), a).toArray();
      tracks.seat.push(new THREE.QuaternionKeyframeTrack(tilt.name + '.quaternion', [0, END * 0.75, END], [...q(0), ...q(0), ...q(16 * Math.PI / 180)]));
    }
  }

  const animations = [new THREE.AnimationClip('center', END, tracks.center), new THREE.AnimationClip('seat', END, tracks.seat)];
  const scene = new THREE.Group();
  scene.add(root);
  return { scene, animations };
}
