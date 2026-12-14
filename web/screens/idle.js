// Idle screens: the table's mark on the center, and a quiet open-seat card at a seat.

import { INK, text, label, hexA, ground, centerSpace, seatSpace, seatGround, tableMark, rr } from './style.js';

const TITLES = ['13-Point Pitch', 'Conquest', 'Tycoon', 'Crosswords'];

export function drawIdleCenter(ctx, w, h, t = 0) {
  ground(ctx, w, h, '#0b0907');
  centerSpace(ctx, w, h);
  // a slow breathing glow behind the mark
  const k = 0.75 + 0.25 * Math.cos(t * 0.6);
  const g = ctx.createRadialGradient(0, 0, 0, 0, 0, 260);
  g.addColorStop(0, `rgba(60,38,22,${0.55 * k})`);
  g.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = g;
  ctx.fillRect(-300, -300, 600, 600);
  tableMark(ctx, 0, 0, 92);
  // the four games, one facing each side
  const places = [[0, 190, 0], [0, -190, Math.PI], [470, 0, -Math.PI / 2], [-470, 0, Math.PI / 2]];
  places.forEach(([x, y, rot], i) => {
    ctx.save();
    ctx.translate(x, y); ctx.rotate(rot);
    label(ctx, 'choose a game', 0, -14, { size: 8.5, align: 'center', color: INK.muted });
    text(ctx, TITLES.join('   ·   '), 0, 12, { size: 17, align: 'center', color: INK.parchmentDim, maxWidth: i > 1 ? 560 : 900 });
    ctx.restore();
  });
}

export function idleSeat(ctx, w, h, seat, kind, { game = null, note = '' } = {}) {
  const [W, H] = seatSpace(ctx, w, h, kind);
  seatGround(ctx, W, H, '#0e0c0a');
  const r = Math.min(H * 0.3, 26);
  const cx = kind === 'bar' ? 44 : W / 2;
  const cy = kind === 'bar' ? H / 2 : H * 0.36;
  tableMark(ctx, cx, cy, r, { alpha: 0.9 });
  const tx = kind === 'bar' ? 90 : W / 2;
  const align = kind === 'bar' ? 'left' : 'center';
  const y0 = kind === 'bar' ? 34 : H * 0.36 + r + 22;
  label(ctx, game ? `${game} · seat open` : 'seat open', tx, y0, { size: 4.4, align, color: INK.muted });
  text(ctx, game ? 'Watching' : 'Welcome', tx, y0 + 15, { size: 11, align, color: INK.parchment });
  if (note) text(ctx, note, tx, y0 + 25, { size: 5.2, align, color: INK.parchmentDim, italic: true });
  // join button
  const bw = 54, bh = 13;
  const bx = kind === 'bar' ? W - bw - 14 : W / 2 - bw / 2;
  const by = kind === 'bar' ? H / 2 - bh / 2 : H - bh - 14;
  rr(ctx, bx, by, bw, bh, 3);
  ctx.strokeStyle = hexA(INK.brass, 0.8); ctx.lineWidth = 0.4; ctx.stroke();
  label(ctx, game ? 'join next game' : 'tap to begin', bx + bw / 2, by + bh / 2 + 1.4, { size: 4.4, align: 'center', color: INK.brassHi });
}
