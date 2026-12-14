// Playing cards drawn from scratch: ivory faces, standard ranks and suits, original court
// cards, and two jokers marked high and low.

import { INK, SERIF, SANS, rr, text, mix } from './style.js';

const RED = '#b02f28';
const BLACK = '#17161a';
export const SUIT_COLOUR = { H: RED, D: RED, S: BLACK, C: BLACK };

// Suit shapes, centered on 0,0, one unit tall.
export function suitPath(ctx, suit, x, y, size) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(size, size);
  ctx.beginPath();
  if (suit === 'H') {
    ctx.moveTo(0, 0.48);
    ctx.bezierCurveTo(-0.16, 0.32, -0.5, 0.12, -0.5, -0.16);
    ctx.bezierCurveTo(-0.5, -0.4, -0.3, -0.5, -0.2, -0.5);
    ctx.bezierCurveTo(-0.1, -0.5, -0.03, -0.43, 0, -0.33);
    ctx.bezierCurveTo(0.03, -0.43, 0.1, -0.5, 0.2, -0.5);
    ctx.bezierCurveTo(0.3, -0.5, 0.5, -0.4, 0.5, -0.16);
    ctx.bezierCurveTo(0.5, 0.12, 0.16, 0.32, 0, 0.48);
  } else if (suit === 'D') {
    ctx.moveTo(0, -0.5);
    ctx.quadraticCurveTo(0.14, -0.2, 0.38, 0);
    ctx.quadraticCurveTo(0.14, 0.2, 0, 0.5);
    ctx.quadraticCurveTo(-0.14, 0.2, -0.38, 0);
    ctx.quadraticCurveTo(-0.14, -0.2, 0, -0.5);
  } else if (suit === 'S') {
    ctx.moveTo(0, -0.5);
    ctx.bezierCurveTo(-0.14, -0.32, -0.5, -0.12, -0.5, 0.12);
    ctx.bezierCurveTo(-0.5, 0.34, -0.22, 0.42, -0.05, 0.24);
    ctx.quadraticCurveTo(-0.07, 0.42, -0.2, 0.5);
    ctx.lineTo(0.2, 0.5);
    ctx.quadraticCurveTo(0.07, 0.42, 0.05, 0.24);
    ctx.bezierCurveTo(0.22, 0.42, 0.5, 0.34, 0.5, 0.12);
    ctx.bezierCurveTo(0.5, -0.12, 0.14, -0.32, 0, -0.5);
  } else if (suit === 'C') {
    const c = (cx, cy, r) => { ctx.moveTo(cx + r, cy); ctx.arc(cx, cy, r, 0, Math.PI * 2); };
    c(0, -0.25, 0.21);
    c(-0.25, 0.08, 0.21);
    c(0.25, 0.08, 0.21);
    c(0, 0.02, 0.12);
    ctx.moveTo(-0.04, 0.1);
    ctx.quadraticCurveTo(-0.05, 0.4, -0.2, 0.5);
    ctx.lineTo(0.2, 0.5);
    ctx.quadraticCurveTo(0.05, 0.4, 0.04, 0.1);
    ctx.closePath();
  }
  ctx.restore();
}

export function suit(ctx, s, x, y, size, color) {
  suitPath(ctx, s, x, y, size);
  ctx.fillStyle = color || SUIT_COLOUR[s];
  ctx.fill('nonzero');
}

export function star(ctx, x, y, r, points = 5, inner = 0.45) {
  ctx.beginPath();
  for (let i = 0; i < points * 2; i++) {
    const a = -Math.PI / 2 + (i * Math.PI) / points;
    const rad = i % 2 ? r * inner : r;
    ctx.lineTo(x + Math.cos(a) * rad, y + Math.sin(a) * rad);
  }
  ctx.closePath();
}

const PIPS = {
  2: [[0, -1], [0, 1]],
  3: [[0, -1], [0, 0], [0, 1]],
  4: [[-1, -1], [1, -1], [-1, 1], [1, 1]],
  5: [[-1, -1], [1, -1], [0, 0], [-1, 1], [1, 1]],
  6: [[-1, -1], [1, -1], [-1, 0], [1, 0], [-1, 1], [1, 1]],
  7: [[-1, -1], [1, -1], [0, -0.5], [-1, 0], [1, 0], [-1, 1], [1, 1]],
  8: [[-1, -1], [1, -1], [0, -0.5], [-1, 0], [1, 0], [0, 0.5], [-1, 1], [1, 1]],
  9: [[-1, -1], [1, -1], [-1, -1 / 3], [1, -1 / 3], [0, 0], [-1, 1 / 3], [1, 1 / 3], [-1, 1], [1, 1]],
  10: [[-1, -1], [1, -1], [0, -2 / 3], [-1, -1 / 3], [1, -1 / 3], [-1, 1 / 3], [1, 1 / 3], [0, 2 / 3], [-1, 1], [1, 1]],
};

// A card id is rank + suit ('AH', '10D', 'JS') or 'HJ' / 'LJ' for the high and low jokers.
export function parseCard(id) {
  if (id === 'HJ' || id === 'LJ') return { joker: id === 'HJ' ? 'high' : 'low', rank: '★', suit: null };
  return { rank: id.slice(0, -1), suit: id.slice(-1) };
}

const COURT = { J: 'Jack', Q: 'Queen', K: 'King' };

function corner(ctx, c, W, colour) {
  const isTen = c.rank === '10';
  const rs = W * (isTen ? 0.2 : 0.22);
  const x = W * 0.13, y = W * 0.07;
  if (c.joker) {
    star(ctx, x + W * 0.005, y + W * 0.13, W * 0.09);
    ctx.fillStyle = colour; ctx.fill();
    text(ctx, c.joker === 'high' ? 'HI' : 'LO', x, y + W * 0.34, {
      size: W * 0.12, family: SANS, weight: 700, align: 'center', color: colour,
    });
    return;
  }
  text(ctx, c.rank, x, y + rs * 0.78, {
    size: rs, family: SERIF, weight: 700, align: 'center', color: colour, spacing: isTen ? -0.08 : 0,
  });
  suit(ctx, c.suit, x, y + rs * 1.25, W * 0.13, colour);
}

// Draw a card with its top-left at x,y and width W (height is 1.4 W).
export function card(ctx, id, x, y, W, o = {}) {
  const H = W * 1.4;
  const { faceDown = false, dim = false, glow = null, back = '#5a1f1c' } = o;
  ctx.save();
  ctx.translate(x, y);
  // shadow
  ctx.save();
  ctx.shadowColor = 'rgba(0,0,0,0.6)';
  ctx.shadowBlur = W * 0.12;
  ctx.shadowOffsetY = W * 0.03;
  rr(ctx, 0, 0, W, H, W * 0.07);
  ctx.fillStyle = faceDown ? back : INK.ivory;
  ctx.fill();
  ctx.restore();
  if (glow) {
    ctx.save();
    rr(ctx, -W * 0.03, -W * 0.03, W * 1.06, H + W * 0.06, W * 0.09);
    ctx.strokeStyle = glow;
    ctx.lineWidth = W * 0.025;
    ctx.stroke();
    ctx.restore();
  }
  if (faceDown) {
    drawBack(ctx, W, H, back);
    ctx.restore();
    return;
  }
  const c = parseCard(id);
  const colour = c.joker ? (c.joker === 'high' ? RED : BLACK) : SUIT_COLOUR[c.suit];
  // face paper: a faint warm gradient
  const g = ctx.createLinearGradient(0, 0, W, H);
  g.addColorStop(0, '#f7f2e6');
  g.addColorStop(1, '#e6dcc6');
  rr(ctx, 0, 0, W, H, W * 0.07);
  ctx.fillStyle = g;
  ctx.fill();
  corner(ctx, c, W, colour);
  ctx.save();
  ctx.translate(W, H); ctx.rotate(Math.PI);
  corner(ctx, c, W, colour);
  ctx.restore();
  // body
  const bx = W * 0.27, by = W * 0.17, bw = W * 0.46, bh = H - W * 0.34;
  if (c.joker) {
    ctx.save();
    rr(ctx, bx - W * 0.03, by, bw + W * 0.06, bh, W * 0.04);
    ctx.strokeStyle = mix(colour, '#e6dcc6', 0.4);
    ctx.lineWidth = W * 0.012;
    ctx.stroke();
    star(ctx, W / 2, H / 2 - W * 0.06, W * 0.2, 8, 0.42);
    ctx.fillStyle = colour; ctx.fill();
    text(ctx, c.joker === 'high' ? 'HIGH' : 'LOW', W / 2, H / 2 + W * 0.28, {
      size: W * 0.1, family: SANS, weight: 700, align: 'center', color: colour, spacing: 0.2,
    });
    text(ctx, 'JOKER', W / 2, H / 2 + W * 0.4, {
      size: W * 0.075, family: SANS, weight: 600, align: 'center', color: colour, spacing: 0.3, alpha: 0.75,
    });
    ctx.restore();
  } else if (COURT[c.rank]) {
    court(ctx, c, bx - W * 0.03, by, bw + W * 0.06, bh, colour);
  } else if (c.rank === 'A') {
    suit(ctx, c.suit, W / 2, H / 2, W * 0.42, colour);
  } else {
    const n = +c.rank;
    const ps = W * 0.17;
    for (const [px, py] of PIPS[n] || []) {
      const cx = W / 2 + px * bw * 0.36;
      const cy = H / 2 + py * (bh / 2 - ps * 0.55);
      ctx.save();
      ctx.translate(cx, cy);
      if (py > 0.01) ctx.rotate(Math.PI);
      suit(ctx, c.suit, 0, 0, ps, colour);
      ctx.restore();
    }
  }
  if (dim) {
    rr(ctx, 0, 0, W, H, W * 0.07);
    ctx.fillStyle = 'rgba(10,10,12,0.5)';
    ctx.fill();
  }
  ctx.restore();
}

// Court cards: a framed panel, mirrored top and bottom, with the rank's initial in a
// lozenge and the suit above and below. Geometric, not pictorial.
function court(ctx, c, x, y, w, h, colour) {
  ctx.save();
  rr(ctx, x, y, w, h, w * 0.06);
  ctx.fillStyle = mix(colour, '#efe6d2', 0.86);
  ctx.fill();
  ctx.strokeStyle = colour;
  ctx.lineWidth = w * 0.02;
  ctx.stroke();
  ctx.clip();
  // mirrored chevrons in brass
  ctx.strokeStyle = '#a8894d';
  ctx.lineWidth = w * 0.018;
  for (let k = 0; k < 3; k++) {
    const d = h * (0.1 + k * 0.08);
    ctx.beginPath();
    ctx.moveTo(x, y + d); ctx.lineTo(x + w / 2, y + d + w * 0.25); ctx.lineTo(x + w, y + d);
    ctx.moveTo(x, y + h - d); ctx.lineTo(x + w / 2, y + h - d - w * 0.25); ctx.lineTo(x + w, y + h - d);
    ctx.stroke();
  }
  ctx.restore();
  const cx = x + w / 2, cy = y + h / 2;
  // lozenge
  ctx.save();
  ctx.beginPath();
  ctx.moveTo(cx, cy - w * 0.42); ctx.lineTo(cx + w * 0.4, cy); ctx.lineTo(cx, cy + w * 0.42); ctx.lineTo(cx - w * 0.4, cy);
  ctx.closePath();
  ctx.fillStyle = '#f6f0e2';
  ctx.fill();
  ctx.strokeStyle = colour;
  ctx.lineWidth = w * 0.025;
  ctx.stroke();
  ctx.restore();
  text(ctx, c.rank, cx, cy + w * 0.13, { size: w * 0.4, weight: 700, align: 'center', color: colour, family: SERIF });
  suit(ctx, c.suit, cx, y + h * 0.13, w * 0.2, colour);
  ctx.save(); ctx.translate(cx, y + h * 0.87); ctx.rotate(Math.PI); suit(ctx, c.suit, 0, 0, w * 0.2, colour); ctx.restore();
}

function drawBack(ctx, W, H, back) {
  ctx.save();
  rr(ctx, W * 0.06, W * 0.06, W * 0.88, H - W * 0.12, W * 0.04);
  ctx.strokeStyle = '#c9a868';
  ctx.lineWidth = W * 0.012;
  ctx.stroke();
  ctx.clip();
  ctx.strokeStyle = mix(back, '#c9a868', 0.35);
  ctx.lineWidth = W * 0.008;
  for (let i = -H; i < W + H; i += W * 0.07) {
    ctx.beginPath(); ctx.moveTo(i, 0); ctx.lineTo(i + H, H); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(i + H, 0); ctx.lineTo(i, H); ctx.stroke();
  }
  ctx.restore();
}

// Short name for a card, for text ("A♥", "High Joker").
export function cardName(id) {
  const c = parseCard(id);
  if (c.joker) return c.joker === 'high' ? 'High Joker' : 'Low Joker';
  return c.rank + { H: '♥', D: '♦', S: '♠', C: '♣' }[c.suit];
}
