// House style shared by every game screen: palette, type, the six player colours,
// the physical frames of the center and seat screens, and small drawing helpers.

export const SERIF = '"Iowan Old Style", "Palatino Linotype", Palatino, "Book Antiqua", Georgia, serif';
export const SANS = '-apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif';

export const INK = {
  black: '#000000',
  night: '#07090a',
  panel: '#0d0f0f',
  panelHi: '#15181a',
  parchment: '#ece2c8',
  parchmentDim: '#b7ab8e',
  muted: '#7d7563',
  faint: '#3c382f',
  brass: '#b99a5b',
  brassHi: '#e0c78f',
  brassLo: '#6f5a32',
  felt: '#0f3a2b',
  feltDeep: '#05170f',
  leather: '#2a1a12',
  walnut: '#3b2618',
  red: '#b3322a',
  cardInk: '#18171a',
  ivory: '#f2ecdd',
};

// The six player colours, one per seat, used in every game.
export const PLAYERS = [
  { seat: 0, name: 'Ada', colour: '#c0493d', label: 'Garnet' },
  { seat: 1, name: 'Ben', colour: '#4a78c2', label: 'Lapis' },
  { seat: 2, name: 'Cal', colour: '#d6a032', label: 'Saffron' },
  { seat: 3, name: 'Dot', colour: '#3fa384', label: 'Jade' },
  { seat: 4, name: 'Eve', colour: '#9465bd', label: 'Plum' },
  { seat: 5, name: 'Finn', colour: '#d9d1bf', label: 'Pearl' },
];

// Center lit area in millimetres; image top is north (+Y), image right is east (+X).
export const CENTER_MM = [1209.6, 680.4];
export const SEAT_MM = { bar: [341.9, 97.9], slate: [294.4, 165.6] };

// Where each seat meets the center screen's edge, in center-screen mm with y down
// (south is +y), and the rotation that makes text upright for that seat's player.
const HW = CENTER_MM[0] / 2, HH = CENTER_MM[1] / 2;
export const SEAT_EDGE = [
  { x: -460, y: HH, rot: 0 },
  { x: 460, y: HH, rot: 0 },
  { x: HW, y: 0, rot: -Math.PI / 2 },
  { x: 460, y: -HH, rot: Math.PI },
  { x: -460, y: -HH, rot: Math.PI },
  { x: -HW, y: 0, rot: Math.PI / 2 },
];

// The caller's transform when a draw began, so drawing composes with whatever the caller set.
let BASE = null;
export function beginDraw(ctx) { BASE = ctx.getTransform ? ctx.getTransform() : null; }
function resetToBase(ctx) {
  if (BASE) ctx.setTransform(BASE); else ctx.setTransform(1, 0, 0, 1, 0, 0);
}

// Set ctx so that 1 unit = 1 mm on the center screen, origin in the middle, y down.
export function centerSpace(ctx, w, h) {
  const s = w / CENTER_MM[0];
  resetToBase(ctx);
  ctx.translate(w / 2, h / 2);
  ctx.scale(s, h / CENTER_MM[1]);
  return s;
}

// Set ctx so that 1 unit = 1 mm on a seat screen, origin top-left; returns [W, H] in mm.
export function seatSpace(ctx, w, h, kind) {
  const [mw, mh] = SEAT_MM[kind] || SEAT_MM.bar;
  resetToBase(ctx);
  ctx.scale(w / mw, h / mh);
  return [mw, mh];
}

// Move into a seat's frame on the center screen: origin on the screen edge in front of the
// seat, +x to the player's right, -y inward toward the middle of the table.
export function atSeat(ctx, seat, inset = 0) {
  const e = SEAT_EDGE[seat];
  ctx.translate(e.x, e.y);
  ctx.rotate(e.rot);
  ctx.translate(0, -inset);
}

// Rotation that makes text upright for a reader at the nearest edge of the center screen.
export function outwardRot(x, y) {
  const dx = HW - Math.abs(x), dy = HH - Math.abs(y);
  if (dy <= dx) return y >= 0 ? 0 : Math.PI;
  return x >= 0 ? -Math.PI / 2 : Math.PI / 2;
}

export function rr(ctx, x, y, w, h, r) {
  r = Math.max(0, Math.min(r, w / 2, h / 2));
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

export function font(size, { family = SERIF, weight = 400, italic = false } = {}) {
  return `${italic ? 'italic ' : ''}${weight} ${size}px ${family}`;
}

// Draw text; size is the em size in the current units. Returns the drawn width.
export function text(ctx, str, x, y, o = {}) {
  const {
    size = 10, family = SERIF, weight = 400, italic = false, color = INK.parchment,
    align = 'left', baseline = 'alphabetic', spacing = 0, alpha = 1, maxWidth,
  } = o;
  ctx.save();
  ctx.font = font(size, { family, weight, italic });
  ctx.fillStyle = color;
  ctx.textAlign = align;
  ctx.textBaseline = baseline;
  ctx.globalAlpha *= alpha;
  if ('letterSpacing' in ctx) ctx.letterSpacing = `${spacing * size}px`;
  let wid = ctx.measureText(str).width;
  if (maxWidth && wid > maxWidth) {
    const k = maxWidth / wid;
    ctx.translate(x, y); ctx.scale(k, k); x = 0; y = 0; wid = maxWidth;
  }
  ctx.fillText(str, x, y);
  ctx.restore();
  return wid;
}

export function measure(ctx, str, o = {}) {
  const { size = 10, family = SERIF, weight = 400, italic = false, spacing = 0 } = o;
  ctx.save();
  ctx.font = font(size, { family, weight, italic });
  if ('letterSpacing' in ctx) ctx.letterSpacing = `${spacing * size}px`;
  const wd = ctx.measureText(str).width;
  ctx.restore();
  return wd;
}

// Small capitals label: tracked, in the sans face.
export function label(ctx, str, x, y, o = {}) {
  return text(ctx, str.toUpperCase(), x, y, { family: SANS, weight: 600, spacing: 0.14, color: INK.parchmentDim, ...o });
}

export function hexA(hex, a) {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
}

function rgbOf(c) {
  if (c[0] === '#') { const n = parseInt(c.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
  return c.match(/[\d.]+/g).slice(0, 3).map(Number);
}

// Mix two colours (hex or rgb()) by k, 0 = first, 1 = second.
export function mix(a, b, k) {
  const A = rgbOf(a), B = rgbOf(b);
  const c = (i) => Math.round(A[i] * (1 - k) + B[i] * k);
  return `rgb(${c(0)},${c(1)},${c(2)})`;
}

// Deterministic pseudo-random numbers.
export function rng(seed) {
  let s = (seed * 2654435761) >>> 0 || 1;
  return () => {
    s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0;
    return s / 4294967296;
  };
}

// A gentle 0..1 pulse that is at full strength when t = 0.
export function pulse(t, period = 1.6) {
  return 0.5 + 0.5 * Math.cos((t * 2 * Math.PI) / period);
}

// A brass double rule around a rounded rectangle.
export function brassFrame(ctx, x, y, w, h, r, { gap = 3, line = 0.8, alpha = 1 } = {}) {
  ctx.save();
  ctx.globalAlpha *= alpha;
  ctx.strokeStyle = INK.brass;
  ctx.lineWidth = line;
  rr(ctx, x, y, w, h, r); ctx.stroke();
  ctx.globalAlpha *= 0.55;
  ctx.lineWidth = line * 0.6;
  rr(ctx, x + gap, y + gap, w - 2 * gap, h - 2 * gap, Math.max(0, r - gap)); ctx.stroke();
  ctx.restore();
}

// Fill the whole canvas with black and a soft vignette in the given tone.
export function ground(ctx, w, h, tone = '#0b0d0d') {
  ctx.save();
  resetToBase(ctx);
  ctx.fillStyle = '#000';
  ctx.fillRect(0, 0, w, h);
  const g = ctx.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, Math.hypot(w, h) / 2);
  g.addColorStop(0, tone);
  g.addColorStop(1, '#000');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, w, h);
  ctx.restore();
}

// A felt field: a rich radial gradient with a faint woven texture of fine lines.
export function felt(ctx, x, y, w, h, r, { base = INK.felt, deep = INK.feltDeep } = {}) {
  ctx.save();
  rr(ctx, x, y, w, h, r);
  const g = ctx.createRadialGradient(x + w / 2, y + h / 2, 0, x + w / 2, y + h / 2, Math.hypot(w, h) / 2);
  g.addColorStop(0, base);
  g.addColorStop(0.7, mix(base, deep, 0.55));
  g.addColorStop(1, deep);
  ctx.fillStyle = g;
  ctx.fill();
  ctx.clip();
  ctx.globalAlpha = 0.05;
  ctx.strokeStyle = '#ffffff';
  ctx.lineWidth = 0.25;
  ctx.beginPath();
  for (let i = -h; i < w; i += 3.2) { ctx.moveTo(x + i, y); ctx.lineTo(x + i + h, y + h); }
  ctx.stroke();
  ctx.restore();
}

// Draw a player token: a disc in the player's colour with a fine ring.
export function disc(ctx, x, y, r, colour, { ring = INK.brassHi, ringW } = {}) {
  ctx.save();
  const g = ctx.createRadialGradient(x - r * 0.35, y - r * 0.4, r * 0.1, x, y, r);
  g.addColorStop(0, mix(colour, '#ffffff', 0.25));
  g.addColorStop(1, mix(colour, '#000000', 0.3));
  ctx.fillStyle = g;
  ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
  ctx.strokeStyle = ring;
  ctx.globalAlpha = 0.8;
  ctx.lineWidth = ringW || r * 0.08;
  ctx.stroke();
  ctx.restore();
}

// A number that reads from any side: 6 and 9 carry a short bar beneath, as on billiard balls.
export function sideNumber(ctx, n, x, y, size, color, o = {}) {
  const s = String(n);
  text(ctx, s, x, y, { size, align: 'center', baseline: 'middle', color, weight: 600, family: SANS, ...o });
  if (s === '6' || s === '9') {
    ctx.save();
    ctx.fillStyle = color;
    ctx.fillRect(x - size * 0.22, y + size * 0.42, size * 0.44, size * 0.07);
    ctx.restore();
  }
}

// A touch button on a seat screen (dimensions in mm, at least 9 mm tall).
export function button(ctx, x, y, w, h, str, { primary = false, colour = INK.brass, size } = {}) {
  ctx.save();
  rr(ctx, x, y, w, h, Math.min(h / 2, 3));
  if (primary) {
    const g = ctx.createLinearGradient(0, y, 0, y + h);
    g.addColorStop(0, mix(colour, '#ffffff', 0.15));
    g.addColorStop(1, mix(colour, '#000000', 0.2));
    ctx.fillStyle = g;
    ctx.fill();
  } else {
    ctx.fillStyle = 'rgba(255,255,255,0.03)';
    ctx.fill();
    ctx.strokeStyle = colour;
    ctx.lineWidth = 0.45;
    ctx.stroke();
  }
  ctx.restore();
  text(ctx, str, x + w / 2, y + h / 2 + 0.2, {
    size: size || Math.min(h * 0.42, 6), family: SANS, weight: 600, align: 'center', baseline: 'middle',
    color: primary ? '#120f0a' : INK.parchment, spacing: 0.04,
  });
}

// A seat screen's background: deep panel with a hairline brass border inside the edge.
export function seatGround(ctx, W, H, tone = '#101213') {
  ctx.fillStyle = '#000';
  ctx.fillRect(0, 0, W, H);
  const g = ctx.createLinearGradient(0, 0, 0, H);
  g.addColorStop(0, tone);
  g.addColorStop(1, '#050606');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, W, H);
}

// The table's mark: a brass ring with the six seats as pips in their places.
export function tableMark(ctx, x, y, r, { alpha = 1, colours = true } = {}) {
  ctx.save();
  ctx.translate(x, y);
  ctx.globalAlpha *= alpha;
  ctx.strokeStyle = INK.brass;
  ctx.lineWidth = r * 0.03;
  ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 2); ctx.stroke();
  ctx.lineWidth = r * 0.012;
  ctx.globalAlpha *= 0.6;
  ctx.beginPath(); ctx.arc(0, 0, r * 0.9, 0, Math.PI * 2); ctx.stroke();
  ctx.globalAlpha /= 0.6;
  // the table: a rectangle 1930 x 1372 scaled into the ring
  const k = (r * 1.08) / 1930;
  ctx.lineWidth = r * 0.02;
  rr(ctx, -965 * k, -686 * k, 1930 * k, 1372 * k, r * 0.04);
  ctx.stroke();
  ctx.globalAlpha *= 0.5;
  rr(ctx, -605 * k, -340 * k, 1210 * k, 680 * k, r * 0.01);
  ctx.stroke();
  ctx.globalAlpha *= 2;
  SEAT_EDGE.forEach((e, i) => {
    const sx = e.x === 0 ? 0 : e.x, sy = e.y;
    const px = (Math.abs(sx) > 600 ? Math.sign(sx) * 1080 : sx) * k;
    const py = (Math.abs(sy) > 300 ? Math.sign(sy) * 800 : sy) * k;
    ctx.fillStyle = colours ? PLAYERS[i].colour : INK.brass;
    ctx.beginPath(); ctx.arc(px, py, r * 0.055, 0, Math.PI * 2); ctx.fill();
  });
  ctx.restore();
}

// Text colour that reads on a filled player colour.
export function inkOn(hex) {
  const n = parseInt(hex.slice(1), 16);
  const L = 0.299 * ((n >> 16) & 255) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255);
  return L > 127 ? '#0d0b08' : '#f6f0e2';
}

// Dice pips that read from any side.
export function die(ctx, x, y, s, n, colour, { pipColour } = {}) {
  ctx.save();
  rr(ctx, x - s / 2, y - s / 2, s, s, s * 0.18);
  const g = ctx.createLinearGradient(x - s / 2, y - s / 2, x + s / 2, y + s / 2);
  g.addColorStop(0, mix(colour, '#ffffff', 0.2));
  g.addColorStop(1, mix(colour, '#000000', 0.25));
  ctx.fillStyle = g;
  ctx.fill();
  ctx.strokeStyle = 'rgba(0,0,0,0.5)';
  ctx.lineWidth = s * 0.03;
  ctx.stroke();
  const P = {
    1: [[0, 0]], 2: [[-1, -1], [1, 1]], 3: [[-1, -1], [0, 0], [1, 1]],
    4: [[-1, -1], [1, -1], [-1, 1], [1, 1]], 5: [[-1, -1], [1, -1], [0, 0], [-1, 1], [1, 1]],
    6: [[-1, -1], [1, -1], [-1, 0], [1, 0], [-1, 1], [1, 1]],
  }[n];
  ctx.fillStyle = pipColour || inkOn(colour);
  for (const [px, py] of P) {
    ctx.beginPath(); ctx.arc(x + px * s * 0.26, y + py * s * 0.26, s * 0.085, 0, Math.PI * 2); ctx.fill();
  }
  ctx.restore();
}
