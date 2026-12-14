// Crosswords: an original letter game on a 19 × 13 grid with its own bonus pattern and
// letter values. Four play, on the long sides. The moment shown: Eve has just played QUOTA;
// it is Ada's turn and she is placing ZERO through the E of GAME.

import {
  INK, SANS, SERIF, PLAYERS, rr, text, label, hexA, mix, pulse, ground, centerSpace,
  seatSpace, seatGround, button,
} from './style.js';
import { plate, plateStat } from './plate.js';
import { idleSeat } from './idle.js';

export const SEATS = [0, 1, 3, 4];
export const COLS = 19, ROWS = 13;
export const VALUES = {
  A: 1, B: 4, C: 3, D: 2, E: 1, F: 4, G: 3, H: 3, I: 1, J: 7, K: 5, L: 2, M: 3,
  N: 1, O: 1, P: 3, Q: 9, R: 1, S: 1, T: 1, U: 2, V: 5, W: 4, X: 7, Y: 4, Z: 9,
};

// Bonus squares in one quarter; mirrored across both axes.
const QUARTER = {
  W3: [[0, 0], [9, 0], [0, 6]],
  W2: [[2, 2], [4, 4], [6, 5], [9, 6]],
  L3: [[5, 0], [1, 4], [7, 2]],
  L2: [[3, 1], [0, 3], [8, 4], [3, 6], [9, 3]],
};
export const BONUS = {};
for (const [k, cells] of Object.entries(QUARTER)) {
  for (const [c, r] of cells) {
    for (const [cc, rr_] of [[c, r], [COLS - 1 - c, r], [c, ROWS - 1 - r], [COLS - 1 - c, ROWS - 1 - r]]) BONUS[`${cc},${rr_}`] = k;
  }
}
const START = [9, 6];

// Words on the board: [word, col, row, 'a'cross | 'd'own, seat who played it]
export const PLAYED = [
  ['HARBOR', 6, 6, 'a', 0],
  ['WALNUT', 7, 5, 'd', 1],
  ['BRASS', 9, 6, 'd', 3],
  ['TOSS', 7, 10, 'a', 4],
  ['ROOK', 11, 6, 'd', 0],
  ['TRIO', 10, 3, 'd', 1],
  ['JESTER', 7, 3, 'a', 3],
  ['KNIGHT', 11, 9, 'a', 4],
  ['PAWN', 4, 8, 'a', 0],
  ['SPADE', 4, 7, 'd', 1],
  ['GAME', 14, 9, 'd', 3],
  ['TILE', 1, 11, 'a', 0],
  ['FAIR', 12, 0, 'd', 1],
  ['QUOTA', 16, 6, 'd', 4],
];
const LAST = PLAYED[PLAYED.length - 1];
const TURN = 0;
// Over time the turn passes round the table (Ada, Eve, Dot, Ben, every four seconds) and the
// tiles on the board turn, one after another, to face whoever's turn it is.
const ORDER = [0, 4, 3, 1];
const FACING = [0, Math.PI, Math.PI, 2 * Math.PI];
const STEP = 4;
function phase(t) { const L = STEP * ORDER.length; return ((t % L) + L) % L; }
export function turnAt(t) { return ORDER[Math.floor(phase(t) / STEP)]; }
function tileRot(t, c, r) {
  const p = phase(t);
  const k = Math.floor(p / STEP);
  const prev = k === 0 ? FACING[ORDER.length - 1] - 2 * Math.PI : FACING[k - 1];
  const u = Math.max(0, Math.min(1, (p - k * STEP - (c + r) * 0.03) / 0.9));
  return prev + (FACING[k] - prev) * u * u * (3 - 2 * u);
}
const SCORES = { 0: 142, 1: 158, 3: 131, 4: 167 };
const BAG = 38;
const RACKS = {
  0: ['Z', 'R', 'O', 'A', 'I', 'N', 'D'],
  1: ['E', 'T', 'L', 'M', 'S', 'A', 'U'],
  3: ['B', 'G', 'E', 'I', 'O', 'P', 'C'],
  4: ['H', 'Y', 'N', 'E', 'L', 'R', 'T'],
};
// Ada's word in progress: ZERO across row 12, through the E already on the board.
export const DRAFT = { word: 'ZERO', col: 13, row: 12, dir: 'a', from: [0, 1, 2] };

export const GRID = {};
for (const [w, c, r, d, seat] of PLAYED) {
  [...w].forEach((ch, i) => {
    const key = d === 'a' ? `${c + i},${r}` : `${c},${r + i}`;
    if (!GRID[key]) GRID[key] = { ch, seat };
  });
}

function cellsOf([w, c, r, d]) { return [...w].map((ch, i) => (d === 'a' ? [c + i, r, ch] : [c, r + i, ch])); }

// Score a word: bonuses count only on newly placed tiles.
export function scoreWord(entry, isNew) {
  let sum = 0, mult = 1;
  for (const [c, r, ch] of cellsOf(entry)) {
    let v = VALUES[ch];
    if (isNew(c, r)) {
      const b = BONUS[`${c},${r}`];
      if (b === 'L2') v *= 2; if (b === 'L3') v *= 3;
      if (b === 'W2') mult *= 2; if (b === 'W3') mult *= 3;
    }
    sum += v;
  }
  return sum * mult;
}
const DRAFT_SCORE = scoreWord([DRAFT.word, DRAFT.col, DRAFT.row, DRAFT.dir], (c, r) => !GRID[`${c},${r}`]);
const LAST_SCORE = scoreWord(LAST, () => true);

// Board geometry in center mm.
const CELL = 37;
const GX = (-COLS * CELL) / 2, GY = (-ROWS * CELL) / 2;

function bonusMark(ctx, kind, x, y, s) {
  const word = kind[0] === 'W';
  const n = +kind[1];
  ctx.save();
  ctx.fillStyle = word ? '#3b1517' : '#0f2b2c';
  ctx.fillRect(x, y, s, s);
  const cx = x + s / 2, cy = y + s / 2;
  const col = word ? '#c4554c' : '#4fa3a0';
  ctx.strokeStyle = col; ctx.fillStyle = col;
  if (word) {
    ctx.lineWidth = s * 0.045;
    for (let i = 0; i < n; i++) { ctx.beginPath(); ctx.arc(cx, cy, s * (0.14 + i * 0.11), 0, Math.PI * 2); ctx.stroke(); }
  } else {
    // n small diamonds around the middle
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2 + (n === 2 ? Math.PI / 4 : -Math.PI / 2);
      const dx = Math.cos(a) * s * 0.17, dy = Math.sin(a) * s * 0.17, d = s * 0.11;
      ctx.beginPath(); ctx.moveTo(cx + dx, cy + dy - d); ctx.lineTo(cx + dx + d, cy + dy); ctx.lineTo(cx + dx, cy + dy + d); ctx.lineTo(cx + dx - d, cy + dy); ctx.closePath(); ctx.fill();
    }
  }
  ctx.restore();
}

export function tile(ctx, ch, x, y, s, { ghost = false, edge = null, rot = 0, lift = false } = {}) {
  ctx.save();
  ctx.translate(x + s / 2, y + s / 2);
  ctx.rotate(rot);
  const p = s * 0.06, w = s - 2 * p;
  if (!ghost) {
    ctx.save();
    ctx.shadowColor = 'rgba(0,0,0,0.6)'; ctx.shadowBlur = s * (lift ? 0.25 : 0.12); ctx.shadowOffsetY = s * 0.04;
    rr(ctx, -w / 2, -w / 2, w, w, s * 0.1);
    const g = ctx.createLinearGradient(-w / 2, -w / 2, w / 2, w / 2);
    g.addColorStop(0, '#f4ecd9'); g.addColorStop(1, '#d9ccad');
    ctx.fillStyle = g; ctx.fill();
    ctx.restore();
  } else {
    rr(ctx, -w / 2, -w / 2, w, w, s * 0.1);
    ctx.fillStyle = 'rgba(236,226,200,0.62)'; ctx.fill();
    ctx.setLineDash([s * 0.1, s * 0.07]);
  }
  if (edge) {
    rr(ctx, -w / 2, -w / 2, w, w, s * 0.1);
    ctx.strokeStyle = edge; ctx.lineWidth = s * 0.07; ctx.stroke();
  }
  ctx.setLineDash([]);
  const ink = '#1c1712';
  text(ctx, ch, -s * 0.04, s * 0.22, { size: s * 0.62, family: SERIF, weight: 700, align: 'center', color: ink });
  text(ctx, String(VALUES[ch]), w / 2 - s * 0.1, w / 2 - s * 0.1, { size: s * 0.22, family: SANS, weight: 700, align: 'right', color: ink, alpha: 0.8 });
  ctx.restore();
}

function drawBoard(ctx, t, { rot = null, draft = false } = {}) {
  const rotOf = (c, r) => (rot === null ? tileRot(t, c, r) : rot);
  // grid cells
  for (let r = 0; r < ROWS; r++) {
    for (let c = 0; c < COLS; c++) {
      const x = GX + c * CELL, y = GY + r * CELL;
      const b = BONUS[`${c},${r}`];
      if (b) bonusMark(ctx, b, x, y, CELL);
      else { ctx.fillStyle = (r + c) % 2 ? '#0d1110' : '#0f1312'; ctx.fillRect(x, y, CELL, CELL); }
    }
  }
  // start star
  {
    const [c, r] = START;
    const cx = GX + (c + 0.5) * CELL, cy = GY + (r + 0.5) * CELL;
    ctx.save();
    ctx.beginPath();
    for (let i = 0; i < 16; i++) {
      const a = (i * Math.PI) / 8, rad = i % 2 ? CELL * 0.16 : CELL * 0.36;
      ctx.lineTo(cx + Math.cos(a) * rad, cy + Math.sin(a) * rad);
    }
    ctx.closePath(); ctx.fillStyle = INK.brass; ctx.fill();
    ctx.restore();
  }
  // grid lines
  ctx.save();
  ctx.strokeStyle = 'rgba(0,0,0,0.9)'; ctx.lineWidth = 1.4;
  for (let c = 0; c <= COLS; c++) { ctx.beginPath(); ctx.moveTo(GX + c * CELL, GY); ctx.lineTo(GX + c * CELL, -GY); ctx.stroke(); }
  for (let r = 0; r <= ROWS; r++) { ctx.beginPath(); ctx.moveTo(GX, GY + r * CELL); ctx.lineTo(-GX, GY + r * CELL); ctx.stroke(); }
  ctx.strokeStyle = hexA(INK.brass, 0.14); ctx.lineWidth = 0.4;
  for (let c = 0; c <= COLS; c++) { ctx.beginPath(); ctx.moveTo(GX + c * CELL, GY); ctx.lineTo(GX + c * CELL, -GY); ctx.stroke(); }
  for (let r = 0; r <= ROWS; r++) { ctx.beginPath(); ctx.moveTo(GX, GY + r * CELL); ctx.lineTo(-GX, GY + r * CELL); ctx.stroke(); }
  ctx.restore();
  // the last word, haloed in its player's colour
  const lastCol = PLAYERS[LAST[4]].colour;
  {
    const cells = cellsOf(LAST);
    const [c0, r0] = cells[0], [c1, r1] = cells[cells.length - 1];
    ctx.save();
    rr(ctx, GX + c0 * CELL - 3, GY + r0 * CELL - 3, (c1 - c0 + 1) * CELL + 6, (r1 - r0 + 1) * CELL + 6, 6);
    ctx.fillStyle = hexA(lastCol, 0.25 + 0.1 * pulse(t, 2.4));
    ctx.shadowColor = lastCol; ctx.shadowBlur = 18;
    ctx.fill();
    ctx.restore();
  }
  const lastCells = new Set(cellsOf(LAST).map(([c, r]) => `${c},${r}`));
  for (const [key, { ch }] of Object.entries(GRID)) {
    const [c, r] = key.split(',').map(Number);
    tile(ctx, ch, GX + c * CELL, GY + r * CELL, CELL, { rot: rotOf(c, r), edge: lastCells.has(key) ? lastCol : null });
  }
  if (draft) {
    cellsOf([DRAFT.word, DRAFT.col, DRAFT.row, DRAFT.dir]).forEach(([c, r, ch]) => {
      if (GRID[`${c},${r}`]) return;
      tile(ctx, ch, GX + c * CELL, GY + r * CELL, CELL, { rot: rotOf(c, r), ghost: true, edge: PLAYERS[TURN].colour });
    });
  }
  // board frame
  ctx.save();
  ctx.strokeStyle = INK.brass; ctx.lineWidth = 2;
  ctx.strokeRect(GX - 5, GY - 5, COLS * CELL + 10, ROWS * CELL + 10);
  ctx.strokeStyle = hexA(INK.brass, 0.4); ctx.lineWidth = 0.7;
  ctx.strokeRect(GX - 11, GY - 11, COLS * CELL + 22, ROWS * CELL + 22);
  ctx.restore();
}

// The bonus key and the tile bag, at both ends, each facing the long sides.
function endPiece(ctx, x) {
  ctx.save();
  ctx.translate(x, 0);
  // bag
  ctx.beginPath();
  ctx.moveTo(-30, -10); ctx.quadraticCurveTo(-40, 40, 0, 44); ctx.quadraticCurveTo(40, 40, 30, -10); ctx.quadraticCurveTo(0, -24, -30, -10);
  const g = ctx.createLinearGradient(0, -20, 0, 44);
  g.addColorStop(0, '#3a2a1c'); g.addColorStop(1, '#1b130c');
  ctx.fillStyle = g; ctx.fill();
  ctx.strokeStyle = hexA(INK.brass, 0.7); ctx.lineWidth = 1; ctx.stroke();
  ctx.beginPath(); ctx.ellipse(0, -14, 22, 6, 0, 0, Math.PI * 2); ctx.strokeStyle = INK.brass; ctx.lineWidth = 1.6; ctx.stroke();
  text(ctx, String(BAG), 0, 26, { size: 30, family: SANS, weight: 600, align: 'center', color: INK.parchment });
  ctx.restore();
  // key: one bonus square of each kind with its meaning, facing south and north
  for (const [ky, rot] of [[158, 0], [-158, Math.PI]]) {
    ctx.save();
    ctx.translate(x, ky); ctx.rotate(rot);
    const items = [['L2', '2× letter'], ['L3', '3× letter'], ['W2', '2× word'], ['W3', '3× word']];
    items.forEach(([k, s], i) => {
      const yy = -48 + i * 26;
      bonusMark(ctx, k, -46, yy, 20);
      label(ctx, s, -20, yy + 14, { size: 9, color: INK.parchmentDim });
    });
    ctx.restore();
  }
  ctx.save();
  ctx.translate(x, 64);
  label(ctx, 'tiles left', 0, 0, { size: 8.5, align: 'center', color: INK.muted });
  ctx.restore();
  ctx.save();
  ctx.translate(x, -64); ctx.rotate(Math.PI);
  label(ctx, 'tiles left', 0, 0, { size: 8.5, align: 'center', color: INK.muted });
  ctx.restore();
}

export function drawCenter(ctx, w, h, t = 0) {
  ground(ctx, w, h, '#0b0d0c');
  centerSpace(ctx, w, h);
  ctx.save();
  rr(ctx, GX - 22, GY - 22, COLS * CELL + 44, ROWS * CELL + 44, 12);
  ctx.fillStyle = '#050606'; ctx.fill();
  ctx.restore();
  drawBoard(ctx, t);
  endPiece(ctx, -460);
  endPiece(ctx, 460);
  for (const s of SEATS) {
    plate(ctx, s, {
      active: s === turnAt(t), t,
      sub: s === turnAt(t) ? 'placing a word' : s === LAST[4] ? `played ${LAST[0]} · +${LAST_SCORE}` : `${RACKS[s].length} tiles`,
      tag: s === turnAt(t) ? 'your turn' : null,
      right: (c, pw, ph) => {
        plateStat(c, pw, ph, String(SCORES[s]), 'score');
      },
    });
  }
  for (const s of [2, 5]) plate(ctx, s, { absent: true });
}

// ---- seat screens ----

function rack(ctx, seat, x, y, s, gap, drafting) {
  const tiles = RACKS[seat];
  const placed = drafting ? DRAFT.from : [];
  // the wooden rack
  ctx.save();
  const w = tiles.length * (s + gap) + gap;
  rr(ctx, x - gap, y + s - 1, w + gap, s * 0.32, 2);
  const g = ctx.createLinearGradient(0, y + s, 0, y + s * 1.3);
  g.addColorStop(0, '#5b3b24'); g.addColorStop(1, '#2a1a0f');
  ctx.fillStyle = g; ctx.fill();
  ctx.restore();
  tiles.forEach((ch, i) => {
    const tx = x + i * (s + gap);
    if (placed.includes(i)) {
      rr(ctx, tx + s * 0.06, y + s * 0.06, s * 0.88, s * 0.88, s * 0.1);
      ctx.setLineDash([1.5, 1.2]); ctx.strokeStyle = hexA(INK.parchment, 0.3); ctx.lineWidth = 0.4; ctx.stroke(); ctx.setLineDash([]);
    } else tile(ctx, ch, tx, y, s);
  });
}

export function drawSeat(ctx, w, h, seat, kind, t = 0) {
  if (!SEATS.includes(seat)) return idleSeat(ctx, w, h, seat, kind, { game: 'Crosswords', note: 'Up to four play on the long sides' });
  const [W, H] = seatSpace(ctx, w, h, kind);
  seatGround(ctx, W, H, '#101211');
  const me = PLAYERS[seat];
  const turn = turnAt(t);
  const mine = seat === turn;
  const drafting = mine && seat === TURN;
  const draftTiles = DRAFT.word.split('');
  if (kind === 'bar') {
    ctx.fillStyle = me.colour; ctx.fillRect(0, 0, 1.6, H);
    label(ctx, mine ? 'your turn' : `${PLAYERS[turn].name}'s turn`, 8, 11, { size: 4.4, color: mine ? me.colour : PLAYERS[turn].colour });
    label(ctx, `score ${SCORES[seat]}`, 8, 19, { size: 4.4, color: INK.parchmentDim });
    rack(ctx, seat, 10, 42, 25, 2.4, drafting);
    const rx = 214;
    ctx.fillStyle = hexA(INK.brass, 0.3); ctx.fillRect(rx - 6, 10, 0.3, H - 20);
    if (drafting) {
      label(ctx, 'your word', rx, 11, { size: 4.4, color: INK.muted });
      draftTiles.forEach((ch, i) => tile(ctx, ch, rx + i * 17, 16, 16, { ghost: i === 1, edge: i === 1 ? null : me.colour }));
      label(ctx, 'score', rx + 74, 11, { size: 4.4, color: INK.muted });
      text(ctx, String(DRAFT_SCORE), rx + 74, 31, { size: 16, family: SANS, weight: 600, color: INK.parchment });
      text(ctx, 'across, through the E of GAME', rx, 44, { size: 4.6, italic: true, color: INK.parchmentDim });
      button(ctx, rx, 52, 52, 16, 'Recall');
      button(ctx, rx + 56, 52, W - rx - 62, 16, `Play · ${DRAFT_SCORE}`, { primary: true, colour: me.colour });
      label(ctx, 'or drag a tile up to place it yourself', rx, 84, { size: 4.4, color: INK.muted, maxWidth: W - rx - 6 });
    } else {
      label(ctx, 'last word', rx, 11, { size: 4.4, color: INK.muted });
      [...LAST[0]].forEach((ch, i) => tile(ctx, ch, rx + i * 17, 16, 16, { edge: PLAYERS[LAST[4]].colour }));
      text(ctx, `${PLAYERS[LAST[4]].name} · +${LAST_SCORE}`, rx, 44, { size: 6, color: INK.parchment });
      button(ctx, rx, 52, 52, 16, 'Shuffle');
      button(ctx, rx + 56, 52, W - rx - 62, 16, mine ? 'Build a word' : 'Plan a word', { primary: mine, colour: me.colour });
      label(ctx, `${BAG} tiles in the bag`, rx, 84, { size: 4.4, color: INK.muted });
    }
    return;
  }
  // slate: a close-up of the board where the word goes, with the score, then the rack
  ctx.fillStyle = me.colour; ctx.fillRect(0, 0, W, 1.4);
  label(ctx, drafting ? 'your turn · placing' : mine ? 'your turn' : `${PLAYERS[turn].name}'s turn`, 10, 12, { size: 4.6, color: mine ? me.colour : PLAYERS[turn].colour });
  label(ctx, `score ${SCORES[seat]}`, W - 10, 12, { size: 4.6, align: 'right', color: INK.parchmentDim });
  // board close-up, turned so this seat reads it upright
  const bx = 10, by = 17, bw = 180, bh = 96;
  ctx.save();
  rr(ctx, bx, by, bw, bh, 4); ctx.clip();
  ctx.fillStyle = '#050606'; ctx.fillRect(bx, by, bw, bh);
  ctx.translate(bx + bw / 2, by + bh / 2);
  const flip = seat === 3 || seat === 4;
  const focusC = drafting ? 14.5 : 16, focusR = drafting ? 11.15 : 8.5;
  const k = 0.74;
  ctx.scale(k, k);
  if (flip) ctx.rotate(Math.PI);
  ctx.translate(-(GX + focusC * CELL), -(GY + focusR * CELL));
  drawBoard(ctx, t, { rot: flip ? Math.PI : 0, draft: drafting });
  ctx.restore();
  rr(ctx, bx, by, bw, bh, 4); ctx.strokeStyle = hexA(INK.brass, 0.8); ctx.lineWidth = 0.5; ctx.stroke();
  const rx = bx + bw + 8, rw = W - rx - 10;
  if (drafting) {
    label(ctx, 'ZERO scores', rx, 24, { size: 4.6, color: INK.muted });
    text(ctx, String(DRAFT_SCORE), rx, 46, { size: 22, family: SANS, weight: 600 });
    text(ctx, 'Z on a 3× letter', rx, 56, { size: 4.8, italic: true, color: INK.parchmentDim });
    button(ctx, rx, 64, rw, 22, `Play · ${DRAFT_SCORE}`, { primary: true, colour: me.colour, size: 6 });
    button(ctx, rx, 90, rw, 14, 'Recall');
  } else {
    label(ctx, 'last word', rx, 24, { size: 4.6, color: INK.muted });
    text(ctx, LAST[0], rx, 38, { size: 10, weight: 700 });
    text(ctx, `${PLAYERS[LAST[4]].name} · +${LAST_SCORE}`, rx, 48, { size: 5.4, color: PLAYERS[LAST[4]].colour });
    button(ctx, rx, 64, rw, 16, mine ? 'Build a word' : 'Plan a word', { primary: mine, colour: me.colour });
    button(ctx, rx, 84, rw, 16, 'Shuffle');
  }
  rack(ctx, seat, 22, H - 44, 31, 3.4, drafting);
  label(ctx, `${BAG} in the bag`, W - 10, H - 50, { size: 4.4, align: 'right', color: INK.muted });
}
