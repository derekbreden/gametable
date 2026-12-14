// Conquest: an original map of five invented lands in a dark sea. Armies are counts in the
// six player colours. The moment shown: Cal, at the east end, attacks Eve's Dunmore from Varn
// and has just rolled 6 4 2 against her 5 4; each side lost one army.

import {
  INK, SANS, SERIF, PLAYERS, SEAT_EDGE, rr, text, label, hexA, mix, pulse, ground, centerSpace,
  seatSpace, seatGround, button, rng, inkOn, die, sideNumber, outwardRot,
} from './style.js';
import { plate, plateStat } from './plate.js';

const LANDS = [
  {
    name: 'Northmarch', bonus: 5, c: [-300, -128], r: [205, 118], seed: 3, label: [-115, -262, Math.PI],
    regions: [
      ['Fellgate', -440, -140, 0, 4], ['Ashby Moor', -345, -195, 0, 3], ['Tollen', -235, -175, 0, 6],
      ['Quarrow', -335, -85, 0, 2], ['Hesk', -170, -95, 5, 3],
    ],
  },
  {
    name: 'Saltreach', bonus: 3, c: [-318, 148], r: [175, 100], seed: 7, label: [-318, 266, 0],
    regions: [
      ['Merrow', -430, 140, 1, 5], ['Gannet Point', -320, 192, 1, 2], ['Sallow Fen', -325, 100, 1, 3], ['Wick', -210, 140, 5, 4],
    ],
  },
  {
    name: 'Cindral', bonus: 5, c: [62, 10], r: [150, 228], seed: 11, label: [62, 266, 0],
    regions: [
      ['Emberlee', 25, -160, 2, 4], ['Kettle Reach', 115, -110, 2, 3], ['Dunmore', 30, -40, 4, 2],
      ['Varn', 120, 40, 2, 7], ['Ostra', 0, 90, 4, 5], ['Thistledown', 85, 165, 3, 2],
    ],
  },
  {
    name: 'Oriel', bonus: 2, c: [400, -150], r: [132, 92], seed: 5, label: [400, -262, Math.PI],
    regions: [['Lumen', 335, -150, 3, 4], ['Spirehold', 440, -190, 3, 7], ['Glimmerholt', 445, -110, 3, 3]],
  },
  {
    name: 'Lanthorn', bonus: 2, c: [405, 140], r: [122, 96], seed: 9, label: [405, 262, 0],
    regions: [['Brightwater', 350, 140, 4, 2], ['Lantern Key', 455, 105, 5, 5], ['Corran', 430, 190, 4, 4]],
  },
];
const REGIONS = [];
LANDS.forEach((L, li) => L.regions.forEach(([name, x, y, owner, armies]) => REGIONS.push({ name, x, y, owner, armies, land: li })));
const R = Object.fromEntries(REGIONS.map((r) => [r.name, r]));
const LANES = [['Hesk', 'Emberlee'], ['Quarrow', 'Sallow Fen'], ['Wick', 'Ostra'], ['Kettle Reach', 'Lumen'], ['Varn', 'Brightwater'], ['Glimmerholt', 'Lantern Key']];
const BATTLE = { from: 'Varn', to: 'Dunmore', attack: [6, 4, 2], defend: [5, 4] };

// The battle over time: at t = 0 the roll above has just landed. Every ten seconds Cal rolls
// again (the dice tumble for a second), the next result shows, and the counts change; then it
// settles back to the opening still.
const LOOP = 10;
const NEXT = { attack: [5, 3, 1], defend: [6, 2] };
function losses(att, def) {
  let a = 0, d = 0;
  def.forEach((dn, i) => { if (att[i] > dn) d++; else a++; });
  return [a, d];
}
function battleAt(t) {
  const p = ((t % LOOP) + LOOP) % LOOP;
  const A = R[BATTLE.from], D = R[BATTLE.to];
  const base = { attack: BATTLE.attack, defend: BATTLE.defend, a: A.armies, d: D.armies, rolling: 0, fade: 1 };
  if (p < 5) return base;
  if (p < 6.2) {
    // tumbling faces, deterministic in t
    const f = Math.floor(p * 11);
    const face = (k) => 1 + ((f * 7 + k * 13 + ((f * k) % 5)) % 6);
    return { ...base, attack: [face(1), face(2), face(3)], defend: [face(4), face(5)], rolling: 1 - (p - 5) / 1.2 };
  }
  const [la, ld] = losses(NEXT.attack, NEXT.defend);
  const after = { attack: NEXT.attack, defend: NEXT.defend, a: A.armies - la, d: D.armies - ld, rolling: 0, fade: 1 };
  if (p < 9.4) return after;
  if (p < 9.7) return { ...after, fade: 1 - (p - 9.4) / 0.3 };
  return { ...base, fade: (p - 9.7) / 0.3 };
}
const TURN = 2;
const PHASE = 'attack';
const CARDS = {
  0: [['tower', 'Tollen'], ['ship', 'Merrow']],
  1: [['sun', 'Corran']],
  2: [['ship', 'Varn'], ['tower', 'Lumen'], ['sun', 'Hesk']],
  3: [['tower', 'Spirehold'], ['ship', 'Wick'], ['ship', 'Ostra'], ['sun', 'Fellgate']],
  4: [['sun', 'Dunmore'], ['tower', 'Quarrow']],
  5: [['ship', 'Lantern Key']],
};

// ---- geometry ----

function coast(L) {
  const rand = rng(L.seed);
  const harm = [];
  for (let k = 2; k <= 9; k++) harm.push([k, (0.09 / Math.sqrt(k)) * (0.5 + rand()), rand() * Math.PI * 2]);
  const pts = [];
  const N = 160;
  for (let i = 0; i < N; i++) {
    const th = (i / N) * Math.PI * 2;
    let r = 1;
    for (const [k, a, p] of harm) r += a * Math.sin(k * th + p);
    pts.push([L.c[0] + Math.cos(th) * L.r[0] * r, L.c[1] + Math.sin(th) * L.r[1] * r]);
  }
  return pts;
}
const COASTS = LANDS.map(coast);

function smoothPath(ctx, pts) {
  ctx.beginPath();
  const n = pts.length;
  const mid = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
  let m = mid(pts[n - 1], pts[0]);
  ctx.moveTo(m[0], m[1]);
  for (let i = 0; i < n; i++) {
    const p = pts[i], q = pts[(i + 1) % n];
    m = mid(p, q);
    ctx.quadraticCurveTo(p[0], p[1], m[0], m[1]);
  }
  ctx.closePath();
}

function clipHalf(poly, s, o) {
  // keep points closer to s than to o
  const mx = (s.x + o.x) / 2, my = (s.y + o.y) / 2, nx = o.x - s.x, ny = o.y - s.y;
  const f = (p) => (p[0] - mx) * nx + (p[1] - my) * ny;
  const out = [];
  for (let i = 0; i < poly.length; i++) {
    const a = poly[i], b = poly[(i + 1) % poly.length];
    const fa = f(a), fb = f(b);
    if (fa <= 0) out.push(a);
    if ((fa <= 0) !== (fb <= 0)) {
      const t = fa / (fa - fb);
      out.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]);
    }
  }
  return out;
}
REGIONS.forEach((r) => {
  let poly = [[-700, -400], [700, -400], [700, 400], [-700, 400]];
  for (const o of REGIONS) if (o !== r && o.land === r.land) poly = clipHalf(poly, r, o);
  r.cell = poly;
});

function sharedEdge(a, b) {
  const pts = a.cell.filter(([x, y]) => Math.abs(Math.hypot(x - a.x, y - a.y) - Math.hypot(x - b.x, y - b.y)) < 0.01);
  return pts.length >= 2 ? pts.slice(0, 2) : null;
}

// ---- drawing ----

function tint(owner) { return owner === 5 ? mix('#2e261d', '#f4ead6', 0.5) : mix('#2e261d', PLAYERS[owner].colour, 0.36); }

function glyph(ctx, kind, x, y, s, colour) {
  ctx.save();
  ctx.translate(x, y);
  ctx.strokeStyle = colour; ctx.fillStyle = colour;
  ctx.lineWidth = s * 0.07;
  ctx.lineJoin = 'round';
  ctx.beginPath();
  if (kind === 'tower') {
    const w = s * 0.5, h = s * 0.7;
    ctx.moveTo(-w / 2, h / 2); ctx.lineTo(-w / 2, -h / 2);
    for (let i = 0; i < 3; i++) {
      const x0 = -w / 2 + (i * w) / 2.5;
      ctx.lineTo(x0, -h / 2 - s * 0.1); ctx.lineTo(x0 + w / 5, -h / 2 - s * 0.1); ctx.lineTo(x0 + w / 5, -h / 2);
      if (i < 2) ctx.lineTo(x0 + w / 2.5, -h / 2);
    }
    ctx.lineTo(w / 2, -h / 2); ctx.lineTo(w / 2, h / 2); ctx.closePath();
    ctx.stroke();
    ctx.beginPath(); ctx.arc(0, h * 0.2, w * 0.18, Math.PI, 0); ctx.lineTo(w * 0.18, h / 2); ctx.lineTo(-w * 0.18, h / 2); ctx.closePath(); ctx.fill();
  } else if (kind === 'ship') {
    ctx.moveTo(-s * 0.42, s * 0.12); ctx.lineTo(s * 0.42, s * 0.12); ctx.lineTo(s * 0.28, s * 0.34); ctx.lineTo(-s * 0.28, s * 0.34); ctx.closePath();
    ctx.fill();
    ctx.beginPath(); ctx.moveTo(0, s * 0.08); ctx.lineTo(0, -s * 0.42); ctx.lineTo(s * 0.3, s * 0.02); ctx.closePath(); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(-s * 0.04, -s * 0.3); ctx.lineTo(-s * 0.26, s * 0.02); ctx.lineTo(-s * 0.04, s * 0.02); ctx.stroke();
  } else {
    ctx.arc(0, 0, s * 0.17, 0, Math.PI * 2); ctx.fill();
    for (let i = 0; i < 8; i++) {
      const a = (i * Math.PI) / 4;
      ctx.moveTo(Math.cos(a) * s * 0.27, Math.sin(a) * s * 0.27);
      ctx.lineTo(Math.cos(a) * s * 0.42, Math.sin(a) * s * 0.42);
    }
    ctx.stroke();
  }
  ctx.restore();
}

function token(ctx, x, y, r, owner, n, { ring = null, rot = 0 } = {}) {
  const col = PLAYERS[owner].colour;
  ctx.save();
  ctx.shadowColor = 'rgba(0,0,0,0.7)'; ctx.shadowBlur = r * 0.5;
  ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2);
  const g = ctx.createRadialGradient(x - r * 0.3, y - r * 0.35, r * 0.1, x, y, r);
  g.addColorStop(0, mix(col, '#ffffff', 0.22)); g.addColorStop(1, mix(col, '#000000', 0.18));
  ctx.fillStyle = g; ctx.fill();
  ctx.restore();
  ctx.save();
  ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2);
  ctx.strokeStyle = ring || 'rgba(255,240,210,0.55)'; ctx.lineWidth = ring ? r * 0.16 : r * 0.07; ctx.stroke();
  ctx.restore();
  ctx.save(); ctx.translate(x, y); ctx.rotate(rot);
  sideNumber(ctx, n, 0, r * 0.05, r * 1.2, inkOn(col));
  ctx.restore();
}

// Draw the whole map in center-screen mm. `view.rot` makes labels upright for one reader
// (seat screens); without it each label faces its nearest edge.
function drawMap(ctx, t, view = {}) {
  const { labelRot = null, big = 1 } = view;
  const bt = battleAt(t);
  // sea
  ctx.save();
  const g = ctx.createRadialGradient(0, 0, 50, 0, 0, 700);
  g.addColorStop(0, '#0b1a24'); g.addColorStop(0.65, '#061018'); g.addColorStop(1, '#010305');
  ctx.fillStyle = g;
  ctx.fillRect(-700, -400, 1400, 800);
  // graticule
  ctx.strokeStyle = hexA(INK.brass, 0.09); ctx.lineWidth = 0.6;
  for (let x = -600; x <= 600; x += 60) { ctx.beginPath(); ctx.moveTo(x, -340); ctx.lineTo(x, 340); ctx.stroke(); }
  for (let y = -300; y <= 300; y += 60) { ctx.beginPath(); ctx.moveTo(-605, y); ctx.lineTo(605, y); ctx.stroke(); }
  ctx.restore();
  // sea lanes
  ctx.save();
  ctx.setLineDash([6, 5]); ctx.strokeStyle = hexA(INK.brassHi, 0.55); ctx.lineWidth = 1.4;
  for (const [a, b] of LANES) { ctx.beginPath(); ctx.moveTo(R[a].x, R[a].y); ctx.lineTo(R[b].x, R[b].y); ctx.stroke(); }
  ctx.restore();
  // lands
  LANDS.forEach((L, li) => {
    const pts = COASTS[li];
    // shoal glow
    ctx.save();
    smoothPath(ctx, pts);
    ctx.strokeStyle = 'rgba(90,150,160,0.10)'; ctx.lineWidth = 16; ctx.stroke();
    ctx.strokeStyle = 'rgba(90,150,160,0.16)'; ctx.lineWidth = 7; ctx.stroke();
    ctx.restore();
    ctx.save();
    smoothPath(ctx, pts);
    ctx.clip();
    for (const r of REGIONS.filter((q) => q.land === li)) {
      ctx.beginPath(); r.cell.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.closePath();
      const rg = ctx.createRadialGradient(r.x, r.y, 5, r.x, r.y, 140);
      rg.addColorStop(0, mix(tint(r.owner), '#ffffff', 0.04)); rg.addColorStop(1, mix(tint(r.owner), '#000000', 0.3));
      ctx.fillStyle = rg; ctx.fill();
      if (r.owner === 5) {
        // pearl: a warm nacre with a faint rose-to-blue sheen across it
        const sh = ctx.createLinearGradient(r.x - 90, r.y - 70, r.x + 90, r.y + 70);
        sh.addColorStop(0, 'rgba(255,214,222,0.20)'); sh.addColorStop(0.5, 'rgba(255,248,230,0.10)'); sh.addColorStop(1, 'rgba(196,224,255,0.20)');
        ctx.fillStyle = sh; ctx.fill();
      }
      ctx.strokeStyle = 'rgba(8,6,4,0.9)'; ctx.lineWidth = 2.2; ctx.stroke();
      ctx.strokeStyle = hexA(INK.brass, 0.25); ctx.lineWidth = 0.5; ctx.stroke();
    }
    // fine engraved hatching across the land
    ctx.strokeStyle = 'rgba(255,240,210,0.045)'; ctx.lineWidth = 0.5;
    ctx.beginPath();
    for (let k = -800; k < 800; k += 4) { ctx.moveTo(k, -400); ctx.lineTo(k + 400, 400); }
    ctx.stroke();
    ctx.restore();
    ctx.save();
    smoothPath(ctx, pts);
    ctx.strokeStyle = INK.brass; ctx.lineWidth = 1.6; ctx.stroke();
    ctx.restore();
  });
  // battle border
  const A = R[BATTLE.from], D = R[BATTLE.to];
  const edge = sharedEdge(A, D);
  if (edge) {
    ctx.save();
    ctx.strokeStyle = hexA('#ffd27a', 0.5 + 0.5 * pulse(t, 1.2)); ctx.lineWidth = 3.4; ctx.lineCap = 'round';
    ctx.shadowColor = '#ffb347'; ctx.shadowBlur = 12;
    ctx.beginPath(); ctx.moveTo(...edge[0]); ctx.lineTo(...edge[1]); ctx.stroke();
    ctx.restore();
  }
  // attack arrow
  arrow(ctx, A, D, PLAYERS[A.owner].colour);
  // labels and armies
  for (const r of REGIONS) {
    const rot = labelRot ?? outwardRot(r.x, r.y);
    ctx.save();
    ctx.translate(r.x, r.y);
    ctx.rotate(rot);
    label(ctx, r.name, 0, 34 * big, { size: 9 * big, align: 'center', color: '#e9dcc0', spacing: 0.1 });
    ctx.restore();
    const ring = r === A ? '#ffe2a0' : r === D ? '#ffe2a0' : null;
    const n = r === A ? bt.a : r === D ? bt.d : r.armies;
    token(ctx, r.x, r.y, 19.5 * big, r.owner, n, { ring, rot });
  }
}

function arrow(ctx, A, D, colour) {
  const dx = D.x - A.x, dy = D.y - A.y, L = Math.hypot(dx, dy);
  const ux = dx / L, uy = dy / L;
  const sx = A.x + ux * 22, sy = A.y + uy * 22, ex = D.x - ux * 24, ey = D.y - uy * 24;
  const nx = -uy, ny = ux, bow = 14;
  const cx = (sx + ex) / 2 + nx * bow, cy = (sy + ey) / 2 + ny * bow;
  ctx.save();
  ctx.lineCap = 'round';
  ctx.strokeStyle = 'rgba(0,0,0,0.7)'; ctx.lineWidth = 9;
  ctx.beginPath(); ctx.moveTo(sx, sy); ctx.quadraticCurveTo(cx, cy, ex, ey); ctx.stroke();
  ctx.strokeStyle = colour; ctx.lineWidth = 5;
  ctx.beginPath(); ctx.moveTo(sx, sy); ctx.quadraticCurveTo(cx, cy, ex, ey); ctx.stroke();
  // head
  const hx = ex - cx, hy = ey - cy, hl = Math.hypot(hx, hy);
  const ax = hx / hl, ay = hy / hl;
  ctx.beginPath();
  ctx.moveTo(ex + ax * 6, ey + ay * 6);
  ctx.lineTo(ex - ax * 12 - ay * 9, ey - ay * 12 + ax * 9);
  ctx.lineTo(ex - ax * 12 + ay * 9, ey - ay * 12 - ax * 9);
  ctx.closePath();
  ctx.fillStyle = colour; ctx.fill();
  ctx.strokeStyle = 'rgba(0,0,0,0.7)'; ctx.lineWidth = 1.2; ctx.stroke();
  ctx.restore();
}

// The roll, in a small panel facing the attacker: attacker's dice above, defender's below.
function rollPanel(ctx, x, y, rot, s = 1, t = 0) {
  const A = R[BATTLE.from], D = R[BATTLE.to];
  const bt = battleAt(t);
  const ac = PLAYERS[A.owner].colour, dc = PLAYERS[D.owner].colour;
  ctx.save();
  ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s);
  const w = 104, h = 84;
  rr(ctx, -w / 2, -h / 2, w, h, 10);
  ctx.fillStyle = 'rgba(6,8,10,0.92)'; ctx.fill();
  ctx.strokeStyle = hexA(INK.brass, 0.7); ctx.lineWidth = 0.9; ctx.stroke();
  const ds = 21;
  ctx.globalAlpha = bt.fade;
  const tumble = (i, k) => (bt.rolling ? Math.sin(t * 23 + i * 1.7 + k) * 0.5 * bt.rolling : 0);
  const dieAt = (cx, cy, n, col, i, k) => {
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(tumble(i, k));
    die(ctx, 0, 0, ds, n, col);
    ctx.restore();
  };
  bt.attack.forEach((n, i) => dieAt(-w / 2 + 19 + i * 26, -h / 2 + 22, n, ac, i, 0));
  bt.defend.forEach((n, i) => dieAt(-w / 2 + 19 + i * 26, h / 2 - 22, n, dc, i, 2));
  if (bt.rolling) { ctx.restore(); return; }
  const [la, ld] = losses(bt.attack, bt.defend);
  // outcome marks between the pairs compared
  bt.defend.forEach((dn, i) => {
    const an = bt.attack[i];
    const win = an > dn;
    const cx = -w / 2 + 19 + i * 26;
    ctx.save();
    ctx.strokeStyle = win ? ac : dc; ctx.lineWidth = 2.2; ctx.lineCap = 'round';
    ctx.beginPath();
    if (win) { ctx.moveTo(cx, -5); ctx.lineTo(cx, 5); ctx.moveTo(cx - 4, 1); ctx.lineTo(cx, 5); ctx.lineTo(cx + 4, 1); }
    else { ctx.moveTo(cx, 5); ctx.lineTo(cx, -5); ctx.moveTo(cx - 4, -1); ctx.lineTo(cx, -5); ctx.lineTo(cx + 4, -1); }
    ctx.stroke();
    ctx.restore();
  });
  if (la) text(ctx, `−${la}`, w / 2 - 14, -h / 2 + 27, { size: 15, family: SANS, weight: 700, align: 'center', color: ac });
  if (ld) text(ctx, `−${ld}`, w / 2 - 14, h / 2 - 17, { size: 15, family: SANS, weight: 700, align: 'center', color: dc });
  ctx.restore();
}

function landLabels(ctx) {
  for (const L of LANDS) {
    const [x, y, rot] = L.label;
    ctx.save();
    ctx.translate(x, y); ctx.rotate(rot);
    const wd = text(ctx, L.name.toUpperCase(), 0, 0, { size: 13, family: SERIF, italic: true, align: 'center', color: INK.brassHi, spacing: 0.3, alpha: 0.9 });
    text(ctx, `+${L.bonus}`, wd / 2 + 8, 0, { size: 13, family: SANS, weight: 700, color: INK.brass });
    ctx.restore();
  }
}

function compass(ctx, x, y, r) {
  ctx.save();
  ctx.translate(x, y);
  ctx.strokeStyle = hexA(INK.brass, 0.6); ctx.lineWidth = 0.8;
  ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 2); ctx.stroke();
  ctx.beginPath(); ctx.arc(0, 0, r * 0.75, 0, Math.PI * 2); ctx.stroke();
  for (let i = 0; i < 8; i++) {
    const a = (i * Math.PI) / 4, l = i % 2 ? r * 0.55 : r * 1.0;
    ctx.beginPath();
    ctx.moveTo(Math.cos(a) * l, Math.sin(a) * l);
    ctx.lineTo(Math.cos(a + Math.PI / 2) * r * 0.12, Math.sin(a + Math.PI / 2) * r * 0.12);
    ctx.lineTo(Math.cos(a - Math.PI / 2) * r * 0.12, Math.sin(a - Math.PI / 2) * r * 0.12);
    ctx.closePath();
    ctx.fillStyle = i === 6 ? INK.brassHi : hexA(INK.brass, 0.55); ctx.fill();
  }
  ctx.restore();
}

function stats(seat, t = 0) {
  const bt = battleAt(t);
  const live = (r) => (r.name === BATTLE.from ? bt.a : r.name === BATTLE.to ? bt.d : r.armies);
  const mine = REGIONS.filter((r) => r.owner === seat);
  return { regions: mine.length, armies: mine.reduce((a, r) => a + live(r), 0) };
}

function reinforcements(seat) {
  const s = stats(seat);
  let n = Math.max(3, Math.floor(s.regions / 3));
  LANDS.forEach((L, li) => { if (L.regions.every((r) => r[3] === seat)) n += L.bonus; });
  return n;
}

export function drawCenter(ctx, w, h, t = 0) {
  ground(ctx, w, h, '#070c10');
  centerSpace(ctx, w, h);
  drawMap(ctx, t);
  landLabels(ctx);
  compass(ctx, -118, 250, 20);
  // the roll sits in open water east of the battle, facing the attacker at the east end
  rollPanel(ctx, 238, -8, SEAT_EDGE[TURN].rot, 1.25, t);
  for (let s = 0; s < 6; s++) {
    const st = stats(s, t);
    plate(ctx, s, {
      active: s === TURN, t,
      sub: `${st.regions} lands · ${CARDS[s].length} card${CARDS[s].length === 1 ? '' : 's'}`,
      tag: s === TURN ? 'attacking' : s === R[BATTLE.to].owner ? 'defending' : null,
      right: (c, pw, ph) => {
        plateStat(c, pw, ph, String(st.armies), 'armies');
      },
    });
  }
}

// ---- seat screens ----

function cardFace(ctx, x, y, w, h, kind, region, seat) {
  const owned = R[region] && R[region].owner === seat;
  ctx.save();
  rr(ctx, x, y, w, h, 3);
  const g = ctx.createLinearGradient(x, y, x, y + h);
  g.addColorStop(0, '#2c2016'); g.addColorStop(1, '#17110b');
  ctx.fillStyle = g; ctx.fill();
  ctx.strokeStyle = owned ? PLAYERS[seat].colour : hexA(INK.brass, 0.8); ctx.lineWidth = owned ? 0.8 : 0.5; ctx.stroke();
  rr(ctx, x + 1.8, y + 1.8, w - 3.6, h - 3.6, 2); ctx.strokeStyle = hexA(INK.brass, 0.35); ctx.lineWidth = 0.25; ctx.stroke();
  ctx.restore();
  glyph(ctx, kind, x + w / 2, y + h * 0.4, w * 0.55, INK.brassHi);
  text(ctx, region, x + w / 2, y + h - 6, { size: 4.6, align: 'center', color: INK.parchment, maxWidth: w - 4 });
}

// A close-up of the battle border, drawn from the center map, turned to this seat's view.
function closeUp(ctx, x, y, w, h, seat, t, k = 0.95) {
  const A = R[BATTLE.from], D = R[BATTLE.to];
  ctx.save();
  rr(ctx, x, y, w, h, 4);
  ctx.clip();
  ctx.translate(x + w / 2, y + h / 2);
  ctx.rotate(-SEAT_EDGE[seat].rot);
  ctx.scale(k, k);
  ctx.translate(-(A.x + D.x) / 2, -(A.y + D.y) / 2);
  drawMap(ctx, t, { labelRot: SEAT_EDGE[seat].rot });
  ctx.restore();
  ctx.save();
  rr(ctx, x, y, w, h, 4);
  ctx.strokeStyle = hexA(INK.brass, 0.8); ctx.lineWidth = 0.5; ctx.stroke();
  ctx.restore();
}

export function drawSeat(ctx, w, h, seat, kind, t = 0) {
  const [W, H] = seatSpace(ctx, w, h, kind);
  seatGround(ctx, W, H, '#0b1116');
  const me = PLAYERS[seat];
  const A = R[BATTLE.from], D = R[BATTLE.to];
  const attacker = seat === A.owner, defender = seat === D.owner;
  const st = stats(seat, t);
  const cards = CARDS[seat];
  const status = attacker ? 'Your attack' : defender ? 'Under attack' : `${PLAYERS[TURN].name} is attacking`;
  const bt = battleAt(t);
  const detail = `${A.name} ${bt.a} → ${D.name} ${bt.d}`;
  if (kind === 'bar') {
    // left: status and reinforcements; middle: cards; right: the border close-up and controls
    ctx.fillStyle = me.colour; ctx.fillRect(0, 0, 1.6, H);
    label(ctx, status, 8, 11, { size: 4.4, color: attacker || defender ? me.colour : INK.parchmentDim });
    text(ctx, detail, 8, 20, { size: 5.2, color: INK.parchment });
    label(ctx, attacker ? 'placed this turn' : 'next turn', 8, 36, { size: 4.4, color: INK.muted });
    text(ctx, `+${reinforcements(seat)}`, 8, 56, { size: 18, family: SANS, weight: 600, color: INK.parchment });
    label(ctx, 'armies', 34, 55, { size: 4.4, color: INK.muted });
    label(ctx, `${st.regions} lands · ${st.armies} armies`, 8, 70, { size: 4.4, color: INK.parchmentDim });
    // cards
    const cw = 30, ch = 44, cx0 = 76;
    cards.slice(0, 4).forEach(([k, r], i) => cardFace(ctx, cx0 + i * (cw + 3), 12, cw, ch, k, r, seat));
    if (cards.length >= 3) button(ctx, cx0, 66, 4 * (cw + 3) - 3, 12, attacker ? 'Trade 3 cards · +6' : 'Cards: trade on your turn', { primary: attacker });
    else label(ctx, `${cards.length} card${cards.length === 1 ? '' : 's'} · 3 to trade`, cx0, 72, { size: 4.4, color: INK.muted });
    // close-up
    const px = 212;
    closeUp(ctx, px, 6, 66, H - 12, seat, t, 0.42);
    const bx = px + 72, bw = W - bx - 6;
    if (attacker) {
      button(ctx, bx, 8, bw, 24, 'Attack', { primary: true, colour: me.colour, size: 6 });
      button(ctx, bx, 36, bw, 16, 'Blitz');
      button(ctx, bx, 56, bw, 16, 'Stop');
      label(ctx, '3 dice', bx + bw / 2, 84, { size: 4.4, align: 'center', color: INK.muted });
    } else if (defender) {
      button(ctx, bx, 8, bw, 30, 'Defend · 2', { primary: true, colour: me.colour, size: 5.6 });
      button(ctx, bx, 44, bw, 18, 'Defend · 1');
      label(ctx, 'dice', bx + bw / 2, 76, { size: 4.4, align: 'center', color: INK.muted });
    } else {
      label(ctx, 'watching', bx + bw / 2, H / 2 + 1.5, { size: 4.4, align: 'center', color: INK.muted });
    }
    return;
  }
  // slate
  ctx.fillStyle = me.colour; ctx.fillRect(0, 0, W, 1.4);
  label(ctx, status, 10, 13, { size: 4.6, color: attacker || defender ? me.colour : INK.parchmentDim });
  text(ctx, detail, 10, 24, { size: 7, color: INK.parchment });
  const mx = 10, my = 30, mw = 168, mh = 96;
  closeUp(ctx, mx, my, mw, mh, seat, t, 0.8);
  // right column: the roll and the controls
  const rx = mx + mw + 8, rw = W - rx - 10;
  label(ctx, 'last roll', rx, 13, { size: 4.4, color: INK.muted });
  ctx.save(); ctx.globalAlpha = bt.fade;
  bt.attack.forEach((n, i) => die(ctx, rx + 7 + i * 15, 23, 12, n, PLAYERS[A.owner].colour));
  bt.defend.forEach((n, i) => die(ctx, rx + 7 + i * 15, 38, 12, n, PLAYERS[D.owner].colour));
  ctx.restore();
  label(ctx, bt.rolling ? 'rolling' : (([la, ld]) => la && ld ? 'each −1' : la ? `you −${la}` : `them −${ld}`)(losses(bt.attack, bt.defend)), rx + 52, 33, { size: 4.4, color: INK.parchmentDim });
  if (attacker) {
    button(ctx, rx, 52, rw, 24, 'Attack · 3 dice', { primary: true, colour: me.colour, size: 5.6 });
    button(ctx, rx, 80, rw / 2 - 2, 16, 'Blitz');
    button(ctx, rx + rw / 2 + 2, 80, rw / 2 - 2, 16, 'Stop');
    label(ctx, 'then move in', rx, 106, { size: 4.4, color: INK.muted });
    text(ctx, 'up to 6 armies', rx, 114, { size: 5.2, color: INK.parchment });
  } else if (defender) {
    button(ctx, rx, 52, rw, 24, 'Defend · 2 dice', { primary: true, colour: me.colour, size: 5.6 });
    button(ctx, rx, 80, rw, 16, 'Defend · 1 die');
    label(ctx, `${D.name} holds ${bt.d}`, rx, 110, { size: 4.4, color: INK.parchmentDim });
  } else {
    label(ctx, 'lands', rx, 60, { size: 4.4, color: INK.muted });
    text(ctx, String(st.regions), rx, 76, { size: 14, family: SANS, weight: 600 });
    label(ctx, 'armies', rx + 44, 60, { size: 4.4, color: INK.muted });
    text(ctx, String(st.armies), rx + 44, 76, { size: 14, family: SANS, weight: 600 });
    text(ctx, 'Tap a land on the map above', rx, 96, { size: 4.6, italic: true, color: INK.parchmentDim, maxWidth: rw });
    text(ctx, 'to see it here.', rx, 103, { size: 4.6, italic: true, color: INK.parchmentDim, maxWidth: rw });
  }
  // bottom band: cards and reinforcements
  const by = mh + my + 6;
  ctx.fillStyle = hexA(INK.brass, 0.3); ctx.fillRect(10, by - 2, W - 20, 0.3);
  label(ctx, attacker ? 'placed this turn' : 'next turn', 10, by + 9, { size: 4.4, color: INK.muted });
  text(ctx, `+${reinforcements(seat)}`, 10, by + 26, { size: 16, family: SANS, weight: 600 });
  label(ctx, 'armies', 36, by + 25, { size: 4.4, color: INK.muted });
  const cw = 20, ch = 29;
  cards.slice(0, 4).forEach(([k, r], i) => cardFace(ctx, 76 + i * (cw + 3), by + 2, cw, ch, k, r, seat));
  const tx = 76 + 4 * (cw + 3) + 6;
  if (cards.length >= 3 && attacker) button(ctx, tx, by + 8, W - tx - 10, 16, 'Trade 3 cards · +6', { primary: true });
  else label(ctx, `${cards.length} card${cards.length === 1 ? '' : 's'} · trade 3 alike or 1 of each`, tx, by + 18, { size: 4.4, color: INK.muted, maxWidth: W - tx - 10 });
}
