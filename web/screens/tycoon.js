// Tycoon: an original property-trading board set in an invented harbor town, 36 spaces in a
// ring around the screen. The moment shown: Ben has landed on Ropewalk and paid Ada $300 rent
// for its two houses; Dot has sent Finn an offer for Orchard Rise.

import {
  INK, SANS, SERIF, PLAYERS, rr, text, label, hexA, mix, pulse, ground, centerSpace,
  seatSpace, seatGround, button, inkOn, die, disc,
} from './style.js';
import { plate, plateStat } from './plate.js';
import { street, scene, corner } from './tycoon-art.js';

const GROUPS = {
  A: { name: 'Lanes', colour: '#8a5a3c' },
  B: { name: 'Courts', colour: '#c47b8e' },
  C: { name: 'Wharves', colour: '#d08a3a' },
  D: { name: 'Hills', colour: '#6f8f45' },
  E: { name: 'Quays', colour: '#3f8f95' },
  F: { name: 'Heights', colour: '#5d64b8' },
  G: { name: 'Squares', colour: '#a33a4e' },
  H: { name: 'Landmarks', colour: '#c9a13b' },
};

// [name, kind, group or icon, price, owner, houses]
const SPACES = [
  ['Harbor Gate', 'corner', 'gate'],
  ['Tallow Lane', 'lot', 'A', 60, 0, 0],
  ['Ledger', 'card'],
  ['Cinder Row', 'lot', 'A', 60, 0, 0],
  ['Harbor Dues', 'tax', null, 100],
  ['Ferry South', 'ferry', null, 200, 3],
  ['Customs House', 'corner', 'customs'],
  ['Pennywhistle Court', 'lot', 'B', 100, 1, 0],
  ['Ice House', 'works', 'ice', 150, 5],
  ['Lark Steps', 'lot', 'B', 100, 1, 0],
  ['Thimble Yard', 'lot', 'B', 120, 4, 0],
  ['Tram Depot', 'tram', null, 200, 2],
  ["Cooper's Wharf", 'lot', 'C', 140, 2, 2],
  ['Ledger', 'card'],
  ['Saltpan Road', 'lot', 'C', 160, 2, 2],
  ['Fernhill', 'lot', 'D', 180, 3, 0],
  ['Orchard Rise', 'lot', 'D', 180, 5, 0],
  ['Mossgate', 'lot', 'D', 200, 3, 0],
  ['Night Market', 'corner', 'market'],
  ['Kingfisher Quay', 'lot', 'E', 220, 0, 2],
  ['Ledger', 'card'],
  ['Ropewalk', 'lot', 'E', 240, 0, 2],
  ['Ferry North', 'ferry', null, 200, 3],
  ['Market Day', 'bonus', null, 50],
  ['Patrol Boat', 'corner', 'patrol'],
  ['Observatory Hill', 'lot', 'F', 260, 4, 1],
  ['Starling Crescent', 'lot', 'F', 260, 4, 1],
  ['Windmill', 'works', 'mill', 150],
  ["Bellfounders' Way", 'lot', 'F', 280, 4, 1],
  ['Tram Terminus', 'tram', null, 200],
  ['Glasshouse Row', 'lot', 'G', 300, 5, 0],
  ['Ledger', 'card'],
  ['Lamplighter Square', 'lot', 'G', 320],
  ['Toll Bridge', 'tax', null, 75],
  ['The Clocktower', 'lot', 'H', 350, 1, 0],
  ['Admiralty Point', 'lot', 'H', 400],
].map(([name, kind, g, price, owner, houses], i) => ({ i, name, kind, g, price, owner, houses }));

const TOKENS = { 0: 8, 1: 21, 2: 15, 3: 29, 4: 34, 5: 3 };
const CASH = [1480, 620, 940, 1110, 760, 1020];
const TURN = 1;
const RENT = { from: 1, to: 0, space: 21, amount: 300 };
const DICE = [4, 3];
const OFFER = { from: 3, to: 5, space: 16, cash: 240 };

// Board geometry, mm on the center screen.
const B = { x: 520, y: 250, corner: 92 };
const LONG = (2 * B.x - 2 * B.corner) / 11;
const SHORT = (2 * B.y - 2 * B.corner) / 5;

// Center of space i, its width along the edge, and the rotation that makes it read from
// outside the board edge it sits on.
function place(i) {
  const c = B.corner;
  if (i === 0) return { x: -B.x + c / 2, y: B.y - c / 2, w: c, rot: Math.PI / 4, corner: true };
  if (i === 6) return { x: -B.x + c / 2, y: -B.y + c / 2, w: c, rot: (3 * Math.PI) / 4, corner: true };
  if (i === 18) return { x: B.x - c / 2, y: -B.y + c / 2, w: c, rot: -(3 * Math.PI) / 4, corner: true };
  if (i === 24) return { x: B.x - c / 2, y: B.y - c / 2, w: c, rot: -Math.PI / 4, corner: true };
  if (i < 6) return { x: -B.x + c / 2, y: B.y - c - (i - 0.5) * SHORT, w: SHORT, rot: Math.PI / 2 };
  if (i < 18) return { x: -B.x + c + (i - 6.5) * LONG, y: -B.y + c / 2, w: LONG, rot: Math.PI };
  if (i < 24) return { x: B.x - c / 2, y: -B.y + c + (i - 18.5) * SHORT, w: SHORT, rot: -Math.PI / 2 };
  return { x: B.x - c - (i - 24.5) * LONG, y: B.y - c / 2, w: LONG, rot: 0 };
}

// ---- small line-art icons, brass on dark ----
function icon(ctx, kind, s, colour = INK.brassHi) {
  ctx.save();
  ctx.strokeStyle = colour; ctx.fillStyle = colour;
  ctx.lineWidth = s * 0.06; ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  ctx.beginPath();
  switch (kind) {
    case 'gate': // an arch with a star above
      ctx.moveTo(-s * 0.4, s * 0.4); ctx.lineTo(-s * 0.4, -s * 0.05); ctx.arc(0, -s * 0.05, s * 0.4, Math.PI, 0); ctx.lineTo(s * 0.4, s * 0.4);
      ctx.moveTo(-s * 0.22, s * 0.4); ctx.lineTo(-s * 0.22, 0); ctx.arc(0, 0, s * 0.22, Math.PI, 0); ctx.lineTo(s * 0.22, s * 0.4);
      ctx.stroke();
      break;
    case 'customs': // a key
      ctx.arc(-s * 0.2, 0, s * 0.16, 0, Math.PI * 2);
      ctx.moveTo(-s * 0.04, 0); ctx.lineTo(s * 0.42, 0); ctx.moveTo(s * 0.3, 0); ctx.lineTo(s * 0.3, s * 0.14); ctx.moveTo(s * 0.18, 0); ctx.lineTo(s * 0.18, s * 0.12);
      ctx.stroke();
      break;
    case 'market': // a lantern
      ctx.moveTo(-s * 0.18, -s * 0.28); ctx.lineTo(s * 0.18, -s * 0.28); ctx.lineTo(s * 0.24, s * 0.22); ctx.lineTo(-s * 0.24, s * 0.22); ctx.closePath();
      ctx.moveTo(0, -s * 0.28); ctx.lineTo(0, -s * 0.42); ctx.moveTo(-s * 0.3, s * 0.3); ctx.lineTo(s * 0.3, s * 0.3);
      ctx.stroke();
      ctx.beginPath(); ctx.arc(0, -s * 0.02, s * 0.07, 0, Math.PI * 2); ctx.fill();
      break;
    case 'patrol': // a boat with a flag
      ctx.moveTo(-s * 0.42, s * 0.1); ctx.lineTo(s * 0.42, s * 0.1); ctx.lineTo(s * 0.3, s * 0.3); ctx.lineTo(-s * 0.3, s * 0.3); ctx.closePath();
      ctx.moveTo(0, s * 0.1); ctx.lineTo(0, -s * 0.4); ctx.lineTo(s * 0.26, -s * 0.3); ctx.lineTo(0, -s * 0.2);
      ctx.stroke();
      break;
    case 'ferry':
      ctx.moveTo(-s * 0.42, 0); ctx.lineTo(s * 0.42, 0); ctx.lineTo(s * 0.32, s * 0.2); ctx.lineTo(-s * 0.32, s * 0.2); ctx.closePath();
      ctx.rect(-s * 0.22, -s * 0.18, s * 0.36, s * 0.18);
      ctx.moveTo(s * 0.06, -s * 0.18); ctx.lineTo(s * 0.06, -s * 0.34);
      ctx.moveTo(-s * 0.45, s * 0.32); ctx.quadraticCurveTo(-s * 0.3, s * 0.26, -s * 0.15, s * 0.32); ctx.quadraticCurveTo(0, s * 0.38, s * 0.15, s * 0.32); ctx.quadraticCurveTo(s * 0.3, s * 0.26, s * 0.45, s * 0.32);
      ctx.stroke();
      break;
    case 'tram':
      rr(ctx, -s * 0.28, -s * 0.22, s * 0.56, s * 0.42, s * 0.06);
      ctx.moveTo(-s * 0.28, -s * 0.02); ctx.lineTo(s * 0.28, -s * 0.02);
      ctx.moveTo(0, -s * 0.22); ctx.lineTo(-s * 0.12, -s * 0.4); ctx.lineTo(s * 0.12, -s * 0.4);
      ctx.stroke();
      ctx.beginPath(); ctx.arc(-s * 0.14, s * 0.26, s * 0.05, 0, Math.PI * 2); ctx.arc(s * 0.14, s * 0.26, s * 0.05, 0, Math.PI * 2); ctx.fill();
      break;
    case 'ice': // a snowflake
      for (let k = 0; k < 6; k++) {
        const a = (k * Math.PI) / 3;
        ctx.moveTo(0, 0); ctx.lineTo(Math.cos(a) * s * 0.36, Math.sin(a) * s * 0.36);
        const bx = Math.cos(a) * s * 0.22, by = Math.sin(a) * s * 0.22;
        ctx.moveTo(bx, by); ctx.lineTo(bx + Math.cos(a + 0.8) * s * 0.1, by + Math.sin(a + 0.8) * s * 0.1);
        ctx.moveTo(bx, by); ctx.lineTo(bx + Math.cos(a - 0.8) * s * 0.1, by + Math.sin(a - 0.8) * s * 0.1);
      }
      ctx.stroke();
      break;
    case 'mill':
      ctx.moveTo(-s * 0.12, s * 0.38); ctx.lineTo(-s * 0.07, -s * 0.05); ctx.lineTo(s * 0.07, -s * 0.05); ctx.lineTo(s * 0.12, s * 0.38);
      for (let k = 0; k < 4; k++) {
        const a = Math.PI / 4 + (k * Math.PI) / 2;
        ctx.moveTo(0, -s * 0.1); ctx.lineTo(Math.cos(a) * s * 0.36, -s * 0.1 + Math.sin(a) * s * 0.36);
      }
      ctx.stroke();
      break;
    case 'card': // a ledger book
      rr(ctx, -s * 0.26, -s * 0.32, s * 0.52, s * 0.64, s * 0.04);
      ctx.moveTo(-s * 0.14, -s * 0.32); ctx.lineTo(-s * 0.14, s * 0.32);
      ctx.moveTo(-s * 0.04, -s * 0.14); ctx.lineTo(s * 0.16, -s * 0.14); ctx.moveTo(-s * 0.04, -s * 0.02); ctx.lineTo(s * 0.16, -s * 0.02);
      ctx.stroke();
      break;
    case 'tax': // scales
      ctx.moveTo(0, -s * 0.34); ctx.lineTo(0, s * 0.3); ctx.moveTo(-s * 0.18, s * 0.3); ctx.lineTo(s * 0.18, s * 0.3);
      ctx.moveTo(-s * 0.34, -s * 0.24); ctx.lineTo(s * 0.34, -s * 0.24);
      ctx.moveTo(-s * 0.34, -s * 0.24); ctx.lineTo(-s * 0.44, 0); ctx.lineTo(-s * 0.24, 0); ctx.closePath();
      ctx.moveTo(s * 0.34, -s * 0.24); ctx.lineTo(s * 0.24, 0); ctx.lineTo(s * 0.44, 0); ctx.closePath();
      ctx.stroke();
      break;
    case 'bonus': // a coin
      ctx.arc(0, 0, s * 0.3, 0, Math.PI * 2); ctx.moveTo(s * 0.2, 0); ctx.arc(0, 0, s * 0.2, 0, Math.PI * 2);
      ctx.stroke();
      break;
    default:
  }
  ctx.restore();
}

function house(ctx, x, y, s, colour = '#d9b56a') {
  ctx.save();
  ctx.beginPath();
  ctx.moveTo(x - s / 2, y + s * 0.45); ctx.lineTo(x - s / 2, y - s * 0.05); ctx.lineTo(x, y - s * 0.5); ctx.lineTo(x + s / 2, y - s * 0.05); ctx.lineTo(x + s / 2, y + s * 0.45); ctx.closePath();
  ctx.fillStyle = colour; ctx.fill();
  ctx.strokeStyle = 'rgba(0,0,0,0.6)'; ctx.lineWidth = s * 0.08; ctx.stroke();
  ctx.restore();
}

function wrapLines(ctx, str, maxW, size, family = SERIF) {
  ctx.save();
  ctx.font = `600 ${size}px ${family}`;
  const words = str.split(' ');
  const lines = [];
  let cur = '';
  for (const w of words) {
    const t = cur ? cur + ' ' + w : w;
    if (ctx.measureText(t).width > maxW && cur) { lines.push(cur); cur = w; } else cur = t;
  }
  lines.push(cur);
  ctx.restore();
  return lines;
}

function money(n) { return '$' + n.toLocaleString('en-US'); }

function drawSpace(ctx, sp, t) {
  const p = place(sp.i);
  const d = B.corner;
  ctx.save();
  ctx.translate(p.x, p.y);
  if (p.corner) {
    ctx.save();
    ctx.beginPath(); ctx.rect(-d / 2, -d / 2, d, d);
    ctx.fillStyle = '#100e0b'; ctx.fill();
    ctx.restore();
    // a corner faces the long side it sits on
    ctx.rotate(p.y > 0 ? 0 : Math.PI);
    corner(ctx, sp.g, 50);
    text(ctx, sp.name.toUpperCase(), 0, 30, { size: 9, family: SANS, weight: 700, align: 'center', color: INK.parchment, spacing: 0.08, maxWidth: d - 10 });
    const sub = { gate: 'collect $200 passing', customs: 'held, or visiting', market: 'rest a while', patrol: 'sail to Customs' }[sp.g];
    text(ctx, sub, 0, 41, { size: 8.5, italic: true, align: 'center', color: INK.parchmentDim, maxWidth: d - 10 });
    ctx.restore();
    return;
  }
  ctx.rotate(p.rot);
  // local: reader below, space spans x in [-w/2, w/2], y in [-d/2, d/2], inner side at -d/2
  const w = p.w;
  ctx.beginPath(); ctx.rect(-w / 2, -d / 2, w, d);
  ctx.fillStyle = '#100e0b'; ctx.fill();
  const owner = sp.owner;
  if (sp.kind === 'lot') {
    const g = GROUPS[sp.g];
    const bh = 19;
    ctx.fillStyle = g.colour;
    ctx.fillRect(-w / 2 + 1.5, -d / 2 + 1.5, w - 3, bh);
    const sh = ctx.createLinearGradient(0, -d / 2, 0, -d / 2 + bh);
    sh.addColorStop(0, 'rgba(255,255,255,0.15)'); sh.addColorStop(1, 'rgba(0,0,0,0.2)');
    ctx.fillStyle = sh; ctx.fillRect(-w / 2 + 1.5, -d / 2 + 1.5, w - 3, bh);
    for (let k = 0; k < (sp.houses || 0); k++) house(ctx, (k - (sp.houses - 1) / 2) * 15, -d / 2 + 11, 11);
    const lines = wrapLines(ctx, sp.name, w - 10, 9.5);
    lines.forEach((ln, k) => text(ctx, ln, 0, -d / 2 + bh + 13 + k * 11, { size: 9.5, weight: 600, align: 'center', color: INK.parchment, maxWidth: w - 6 }));
    const v = SPACES.filter((o) => o.g === sp.g && o.i < sp.i).length;
    const art = lines.length > 1 ? 26 : 34;
    ctx.save(); ctx.translate(0, lines.length > 1 ? 12 : 8);
    street(ctx, sp.g, sp.name, g.colour, art, v);
    ctx.restore();
  } else {
    const lines = wrapLines(ctx, sp.name, w - 10, 9.5);
    lines.forEach((ln, k) => text(ctx, ln, 0, -d / 2 + 13 + k * 11, { size: 9.5, weight: 600, align: 'center', color: INK.parchment, maxWidth: w - 6 }));
    ctx.save(); ctx.translate(0, lines.length > 1 ? 6 : 2);
    scene(ctx, sp.kind, sp.name, lines.length > 1 ? 34 : 38);
    ctx.restore();
  }
  if (sp.price) {
    const s = sp.kind === 'tax' ? `pay ${money(sp.price)}` : sp.kind === 'bonus' ? `+${money(sp.price)}` : money(sp.price);
    text(ctx, s, 0, d / 2 - 10, { size: 9.5, family: SANS, weight: 600, align: 'center', color: owner !== undefined ? INK.parchmentDim : INK.brassHi });
  }
  if (owner !== undefined) {
    ctx.fillStyle = PLAYERS[owner].colour;
    ctx.fillRect(-w / 2 + 6, d / 2 - 6, w - 12, 3.2);
  }
  if (sp.i === RENT.space && rentVisible(t) > 0) {
    ctx.save();
    ctx.globalAlpha = rentVisible(t);
    ctx.strokeStyle = hexA('#ffd98a', 0.6 + 0.4 * pulse(t, 1.4)); ctx.lineWidth = 2.4;
    ctx.shadowColor = '#ffc35a'; ctx.shadowBlur = 10;
    ctx.strokeRect(-w / 2 + 1.2, -d / 2 + 1.2, w - 2.4, d - 2.4);
    ctx.restore();
  }
  ctx.restore();
}

// Ben's token over time: at t = 0 it rests on Ropewalk. Every fourteen seconds it fades back
// to where his roll began and walks the seven spaces again, one calm hop at a time.
const LOOP = 14;
function benAt(t) {
  const p = ((t % LOOP) + LOOP) % LOOP;
  const to = TOKENS[TURN], from = to - (DICE[0] + DICE[1]);
  if (p < 8) return { i: to, u: 0, alpha: 1, rest: true };
  if (p < 8.4) return { i: to, u: 0, alpha: 1 - (p - 8) / 0.4, rest: false };
  if (p < 8.8) return { i: from, u: 0, alpha: (p - 8.4) / 0.4, rest: false };
  const k = (p - 8.8) / 0.45;
  if (k < DICE[0] + DICE[1]) return { i: from + Math.floor(k), u: k - Math.floor(k), alpha: 1, rest: false };
  return { i: to, u: 0, alpha: 1, rest: p > 12.6 };
}
function rentVisible(t) {
  const p = ((t % LOOP) + LOOP) % LOOP;
  if (p < 8) return 1;
  if (p > 12.2) return Math.min(1, (p - 12.2) / 0.6);
  return 0;
}

function anchor(i, k, n) {
  const p = place(i);
  const lx = (k - (n - 1) / 2) * 24, ly = p.corner ? 0 : -B.corner / 2 - 15;
  const c = Math.cos(p.rot), s_ = Math.sin(p.rot);
  return { x: p.x + lx * c - ly * s_, y: p.y + lx * s_ + ly * c, rot: p.rot, lx, ly, p };
}

function tokenDisc(ctx, seat, x, y, rot, scale = 1, alpha = 1) {
  ctx.save();
  ctx.globalAlpha *= alpha;
  ctx.translate(x, y); ctx.rotate(rot); ctx.scale(scale, scale);
  ctx.shadowColor = 'rgba(0,0,0,0.8)'; ctx.shadowBlur = 8 * scale; ctx.shadowOffsetY = 3 * (scale - 1) * 6;
  disc(ctx, 0, 0, 12, PLAYERS[seat].colour, { ringW: 1.6 });
  ctx.shadowBlur = 0; ctx.shadowOffsetY = 0;
  text(ctx, PLAYERS[seat].name[0], 0, 0.8, { size: 14, weight: 700, align: 'center', baseline: 'middle', color: inkOn(PLAYERS[seat].colour) });
  ctx.restore();
}

function tokensOn(ctx, t = 0) {
  const ben = benAt(t);
  const by = {};
  for (const [seat, i] of Object.entries(TOKENS)) {
    if (+seat === TURN) continue;
    (by[i] = by[i] || []).push(+seat);
  }
  for (const [i, seats] of Object.entries(by)) {
    seats.forEach((s, k) => {
      const a = anchor(+i, k, seats.length);
      ctx.save();
      ctx.translate(a.p.x, a.p.y); ctx.rotate(a.p.rot);
      if (!a.p.corner) { ctx.strokeStyle = PLAYERS[s].colour; ctx.lineWidth = 1.6; ctx.beginPath(); ctx.moveTo(a.lx, a.ly + 12); ctx.lineTo(a.lx, -B.corner / 2); ctx.stroke(); }
      ctx.restore();
      tokenDisc(ctx, s, a.x, a.y, a.rot);
    });
  }
  // the moving token
  const A = anchor(ben.i, 0, 1), Bn = anchor(ben.i + 1, 0, 1);
  const u = ben.u, e = u * u * (3 - 2 * u);
  const x = A.x + (Bn.x - A.x) * e, y = A.y + (Bn.y - A.y) * e;
  let rot = A.rot;
  if (u > 0) { let d = Bn.rot - A.rot; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI; rot = A.rot + d * e; }
  if (ben.rest && !A.p.corner) {
    ctx.save(); ctx.translate(A.p.x, A.p.y); ctx.rotate(A.p.rot);
    ctx.strokeStyle = PLAYERS[TURN].colour; ctx.lineWidth = 1.6; ctx.beginPath(); ctx.moveTo(0, A.ly + 12); ctx.lineTo(0, -B.corner / 2); ctx.stroke();
    ctx.restore();
  }
  tokenDisc(ctx, TURN, x, y, rot, 1 + 0.3 * Math.sin(Math.PI * u), ben.alpha);
}

// Coins along an arc from the space where rent was paid to the owner's plate.
function rentTrail(ctx, t) {
  const p = place(RENT.space);
  const sx = p.x - 50, sy = p.y;
  const ex = -400, ey = 140;
  const cx = 60, cy = 190;
  ctx.save();
  ctx.setLineDash([2, 6]); ctx.lineCap = 'round';
  ctx.strokeStyle = hexA(INK.brassHi, 0.55); ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(sx, sy); ctx.quadraticCurveTo(cx, cy, ex, ey); ctx.stroke();
  ctx.setLineDash([]);
  const at = (u) => [(1 - u) ** 2 * sx + 2 * (1 - u) * u * cx + u * u * ex, (1 - u) ** 2 * sy + 2 * (1 - u) * u * cy + u * u * ey];
  const phase = (t * 0.25) % 0.2;
  for (let k = 0; k < 5; k++) {
    const u = 0.12 + k * 0.2 + phase;
    if (u > 0.98) continue;
    const [x, y] = at(u);
    coin(ctx, x, y, 7);
  }
  // arrow head at the end
  const [ax, ay] = at(0.97), [bx, by] = at(1);
  const a = Math.atan2(by - ay, bx - ax);
  ctx.translate(ex, ey); ctx.rotate(a);
  ctx.beginPath(); ctx.moveTo(6, 0); ctx.lineTo(-8, -7); ctx.lineTo(-8, 7); ctx.closePath();
  ctx.fillStyle = INK.brassHi; ctx.fill();
  ctx.restore();
}

function coin(ctx, x, y, r) {
  ctx.save();
  const g = ctx.createRadialGradient(x - r * 0.3, y - r * 0.3, r * 0.1, x, y, r);
  g.addColorStop(0, '#f5dc9a'); g.addColorStop(1, '#9b7a37');
  ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fillStyle = g; ctx.fill();
  ctx.strokeStyle = 'rgba(60,40,10,0.8)'; ctx.lineWidth = r * 0.12; ctx.stroke();
  ctx.beginPath(); ctx.arc(x, y, r * 0.62, 0, Math.PI * 2); ctx.strokeStyle = 'rgba(90,60,15,0.6)'; ctx.lineWidth = r * 0.08; ctx.stroke();
  ctx.restore();
}

// The news line, written twice: once for each long side.
function news(ctx, y, rot) {
  ctx.save();
  ctx.translate(0, y); ctx.rotate(rot);
  label(ctx, 'rent paid', 0, -24, { size: 9, align: 'center', color: INK.brass });
  const a = PLAYERS[RENT.from], b = PLAYERS[RENT.to];
  const str1 = `${a.name} paid ${b.name} `;
  const str2 = money(RENT.amount);
  const w1 = ctx.measureText ? null : null;
  void w1;
  ctx.font = `400 31px ${SERIF}`;
  const total = ctx.measureText(str1).width + (() => { ctx.font = `700 31px ${SANS}`; return ctx.measureText(str2).width; })();
  let x = -total / 2;
  x += text(ctx, str1, x, 6, { size: 31, color: INK.parchment });
  text(ctx, str2, x, 6, { size: 31, family: SANS, weight: 700, color: '#f0cf7e' });
  text(ctx, 'Ropewalk · two houses', 0, 27, { size: 12, italic: true, align: 'center', color: INK.parchmentDim });
  ctx.restore();
}

export function drawCenter(ctx, w, h, t = 0) {
  ground(ctx, w, h, '#0d0b09');
  centerSpace(ctx, w, h);
  // board slab
  ctx.save();
  rr(ctx, -B.x - 6, -B.y - 6, 2 * B.x + 12, 2 * B.y + 12, 10);
  ctx.fillStyle = '#060505'; ctx.fill();
  ctx.restore();
  // inner field
  ctx.save();
  const ix = B.x - B.corner, iy = B.y - B.corner;
  rr(ctx, -ix, -iy, 2 * ix, 2 * iy, 4);
  const g = ctx.createRadialGradient(0, 0, 10, 0, 0, ix);
  g.addColorStop(0, '#1b2a26'); g.addColorStop(1, '#070b0a');
  ctx.fillStyle = g; ctx.fill();
  ctx.restore();
  // compass-rose motif and the board's name, quiet in the middle
  ctx.save();
  ctx.strokeStyle = hexA(INK.brass, 0.18); ctx.lineWidth = 1;
  for (const r of [60, 120, 180]) { ctx.beginPath(); ctx.ellipse(0, 0, r * 2.1, r * 0.82, 0, 0, Math.PI * 2); ctx.stroke(); }
  ctx.restore();
  for (const sp of SPACES) drawSpace(ctx, sp, t);
  // grid lines
  ctx.save();
  ctx.strokeStyle = hexA(INK.brass, 0.55); ctx.lineWidth = 0.9;
  ctx.strokeRect(-B.x, -B.y, 2 * B.x, 2 * B.y);
  ctx.strokeRect(-ix, -iy, 2 * ix, 2 * iy);
  for (let i = 0; i < 36; i++) {
    if (i % 6 === 0) continue;
    const p = place(i);
    ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(p.rot);
    ctx.beginPath(); ctx.moveTo(-p.w / 2, -B.corner / 2); ctx.lineTo(-p.w / 2, B.corner / 2); ctx.stroke();
    if (i % 6 === 5) { ctx.beginPath(); ctx.moveTo(p.w / 2, -B.corner / 2); ctx.lineTo(p.w / 2, B.corner / 2); ctx.stroke(); }
    ctx.restore();
  }
  ctx.restore();
  // center: dice, the ledger pile, the news facing both long sides
  news(ctx, 62, 0);
  news(ctx, -62, Math.PI);
  DICE.forEach((n, i) => die(ctx, -26 + i * 52, 0, 34, n, '#ece2c8', { pipColour: '#1a1410' }));
  // ledger deck (face down) and the bank
  for (const [x, rot, ttl] of [[-260, Math.PI / 2, 'LEDGER'], [260, -Math.PI / 2, 'BANK']]) {
    ctx.save();
    ctx.translate(x, 0); ctx.rotate(rot);
    for (let k = 3; k >= 0; k--) {
      rr(ctx, -55 + k * 1.2, -36 - k * 1.2, 110, 72, 6);
      ctx.fillStyle = k ? '#1f1812' : '#2b2017'; ctx.fill();
      ctx.strokeStyle = hexA(INK.brass, k ? 0.3 : 0.8); ctx.lineWidth = 0.8; ctx.stroke();
    }
    if (ttl === 'LEDGER') icon(ctx, 'card', 30); else icon(ctx, 'bonus', 30);
    label(ctx, ttl, 0, 27, { size: 9, align: 'center', color: INK.brassHi });
    ctx.restore();
  }
  tokensOn(ctx, t);
  const rv = rentVisible(t);
  if (rv > 0) { ctx.save(); ctx.globalAlpha = rv; rentTrail(ctx, t); ctx.restore(); }
  for (let s = 0; s < 6; s++) {
    const deeds = SPACES.filter((sp) => sp.owner === s).length;
    plate(ctx, s, {
      active: s === TURN, t,
      sub: `${deeds} deeds`,
      tag: s === TURN ? 'paid rent' : s === RENT.to ? '+$300' : s === OFFER.to ? 'offer waiting' : null,
      right: (c, pw, ph) => {
        plateStat(c, pw, ph, money(CASH[s]), 'cash');
      },
    });
  }
}

// ---- seat screens ----

function deed(ctx, sp, x, y, w, h) {
  ctx.save();
  rr(ctx, x, y, w, h, 2.4);
  ctx.fillStyle = '#ede3cc'; ctx.fill();
  ctx.clip();
  const col = sp.kind === 'lot' ? GROUPS[sp.g].colour : '#2a2219';
  ctx.fillStyle = col; ctx.fillRect(x, y, w, h * 0.3);
  ctx.restore();
  if (sp.kind !== 'lot') {
    ctx.save(); ctx.translate(x + w / 2, y + h * 0.15); icon(ctx, sp.kind === 'works' ? sp.g : sp.kind, h * 0.26, INK.brassHi); ctx.restore();
  }
  for (let k = 0; k < (sp.houses || 0); k++) house(ctx, x + w / 2 + (k - (sp.houses - 1) / 2) * 6, y + h * 0.15, 4.6);
  const lines = wrapLines(ctx, sp.name, w - 3, 4.4);
  lines.slice(0, 2).forEach((ln, k) => text(ctx, ln, x + w / 2, y + h * 0.3 + 6 + k * 5, { size: 4.4, weight: 600, align: 'center', color: '#1d1712', maxWidth: w - 2 }));
  text(ctx, money(sp.price), x + w / 2, y + h - 3, { size: 4.4, family: SANS, weight: 600, align: 'center', color: '#5a4a35' });
}

function offerCard(ctx, x, y, w, h, seat, big = false) {
  const sp = SPACES[OFFER.space];
  const from = PLAYERS[OFFER.from], to = PLAYERS[OFFER.to];
  ctx.save();
  rr(ctx, x, y, w, h, 4);
  ctx.fillStyle = 'rgba(255,255,255,0.04)'; ctx.fill();
  ctx.strokeStyle = from.colour; ctx.lineWidth = 0.6; ctx.stroke();
  ctx.restore();
  if (seat === OFFER.to) {
    label(ctx, `offer from ${from.name}`, x + 5, y + 8, { size: 4.4, color: from.colour });
    text(ctx, `${money(OFFER.cash)} for`, x + 5, y + 17, { size: big ? 7 : 6, weight: 600, family: SANS });
    text(ctx, sp.name, x + 5, y + (big ? 26 : 24), { size: big ? 7 : 5.6, weight: 600 });
    const bw = (w - 15) / 2, bh = big ? 16 : 12;
    button(ctx, x + 5, y + h - bh - 4, bw, bh, 'Accept', { primary: true, colour: '#6f9a55' });
    button(ctx, x + 10 + bw, y + h - bh - 4, bw, bh, 'Decline');
  } else if (seat === OFFER.from) {
    label(ctx, `your offer to ${to.name}`, x + 5, y + 8, { size: 4.4, color: to.colour });
    text(ctx, `${money(OFFER.cash)} for ${sp.name}`, x + 5, y + 18, { size: 5.6, weight: 600, maxWidth: w - 10 });
    text(ctx, 'Waiting for Finn…', x + 5, y + 27, { size: 4.8, italic: true, color: INK.parchmentDim });
    button(ctx, x + 5, y + h - 14, w - 10, 11, 'Withdraw');
  } else if (seat === TURN) {
    label(ctx, 'you paid rent', x + 5, y + 8, { size: 4.4, color: PLAYERS[RENT.to].colour });
    text(ctx, `${money(RENT.amount)} to ${PLAYERS[RENT.to].name}`, x + 5, y + 18, { size: 6.4, weight: 600, family: SANS });
    text(ctx, 'Ropewalk, two houses', x + 5, y + 26, { size: 4.8, italic: true, color: INK.parchmentDim });
    const bw = (w - 15) / 2, bh = big ? 16 : 12;
    button(ctx, x + 5, y + h - bh - 4, bw, bh, 'Trade');
    button(ctx, x + 10 + bw, y + h - bh - 4, bw, bh, 'End turn', { primary: true, colour: PLAYERS[seat].colour });
  } else if (seat === RENT.to) {
    label(ctx, 'rent received', x + 5, y + 8, { size: 4.4, color: PLAYERS[RENT.from].colour });
    text(ctx, `+${money(RENT.amount)} from ${PLAYERS[RENT.from].name}`, x + 5, y + 18, { size: 6.4, weight: 600, family: SANS });
    text(ctx, 'Ropewalk, two houses', x + 5, y + 26, { size: 4.8, italic: true, color: INK.parchmentDim });
    button(ctx, x + 5, y + h - 15, w - 10, 12, 'Build on Quays');
  } else {
    label(ctx, `${PLAYERS[TURN].name}'s turn`, x + 5, y + 8, { size: 4.4, color: PLAYERS[TURN].colour });
    text(ctx, 'Make an offer', x + 5, y + 19, { size: 6, weight: 600 });
    text(ctx, 'pick a deed on the board', x + 5, y + 27, { size: 4.8, italic: true, color: INK.parchmentDim });
    button(ctx, x + 5, y + h - 15, w - 10, 12, 'New offer');
  }
}

export function drawSeat(ctx, w, h, seat, kind, t = 0) {
  const [W, H] = seatSpace(ctx, w, h, kind);
  seatGround(ctx, W, H, '#14110d');
  const me = PLAYERS[seat];
  const deeds = SPACES.filter((sp) => sp.owner === seat);
  const worth = CASH[seat] + deeds.reduce((a, sp) => a + sp.price + (sp.houses || 0) * 50, 0);
  if (kind === 'bar') {
    ctx.fillStyle = me.colour; ctx.fillRect(0, 0, 1.6, H);
    label(ctx, 'cash', 8, 12, { size: 4.4, color: INK.muted });
    text(ctx, money(CASH[seat]), 8, 32, { size: 16, family: SANS, weight: 600 });
    label(ctx, 'worth', 8, 48, { size: 4.4, color: INK.muted });
    text(ctx, money(worth), 8, 58, { size: 7, family: SANS, weight: 600, color: INK.parchmentDim });
    label(ctx, `${deeds.length} deeds`, 8, 86, { size: 4.4, color: INK.parchmentDim });
    const dw = 31, dh = 46, dx = 70;
    deeds.slice(0, 4).forEach((sp, i) => deed(ctx, sp, dx + i * (dw + 3), (H - dh) / 2 - 4, dw, dh));
    label(ctx, 'tap a deed to build or trade', dx, H - 9, { size: 4.4, color: INK.muted });
    offerCard(ctx, 212, 7, W - 212 - 7, H - 14, seat);
    return;
  }
  ctx.fillStyle = me.colour; ctx.fillRect(0, 0, W, 1.4);
  label(ctx, 'cash', 10, 14, { size: 4.6, color: INK.muted });
  text(ctx, money(CASH[seat]), 10, 34, { size: 18, family: SANS, weight: 600 });
  label(ctx, 'worth', 80, 14, { size: 4.6, color: INK.muted });
  text(ctx, money(worth), 80, 34, { size: 9, family: SANS, weight: 600, color: INK.parchmentDim });
  label(ctx, `${PLAYERS[TURN].name}'s turn · rolled ${DICE[0]} + ${DICE[1]}`, W - 10, 14, { size: 4.6, align: 'right', color: PLAYERS[TURN].colour });
  ctx.fillStyle = hexA(INK.brass, 0.3); ctx.fillRect(10, 42, W - 20, 0.3);
  label(ctx, 'your deeds', 10, 52, { size: 4.6, color: INK.muted });
  const dw = 34, dh = 50;
  deeds.slice(0, 4).forEach((sp, i) => deed(ctx, sp, 10 + (i % 2) * (dw + 4), 58 + Math.floor(i / 2) * (dh + 4), dw, dh));
  offerCard(ctx, 92, 52, W - 102, H - 62, seat, true);
}
