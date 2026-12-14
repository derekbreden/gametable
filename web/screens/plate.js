// A player's public plate on the center screen: at the edge nearest their seat, facing them.

import { INK, SANS, PLAYERS, rr, text, label, disc, hexA, mix, pulse, atSeat, SEAT_EDGE, CENTER_MM } from './style.js';

// Plate size in mm. It sits in the strip nearest the seat that the seat's own screen may hide
// from its player, so it is for everyone else to read; it never holds controls.
export const PLATE = { w: 320, h: 62, inset: 9 };

// Draw the plate for `seat`. `right(ctx, w, h)` draws the game-specific right-hand side,
// `sub` is a short line under the name. Coordinates inside are plate-local, upright for the
// seat's player.
export function plate(ctx, seat, { active = false, t = 0, sub = '', right = null, w = PLATE.w, absent = false, tag = null } = {}) {
  const p = PLAYERS[seat];
  const h = PLATE.h;
  ctx.save();
  atSeat(ctx, seat, PLATE.inset);
  // keep the plate inside the screen: slide it along the edge toward the middle if needed
  const e = SEAT_EDGE[seat];
  const half = Math.abs(e.rot) < 0.1 || Math.abs(Math.abs(e.rot) - Math.PI) < 0.1 ? CENTER_MM[0] / 2 : CENTER_MM[1] / 2;
  const along = Math.abs(e.rot) < 0.1 ? e.x : Math.abs(Math.abs(e.rot) - Math.PI) < 0.1 ? -e.x : 0;
  const lim = half - 8 - w / 2;
  const shift = Math.max(-lim, Math.min(lim, along)) - along;
  ctx.translate(-w / 2 + shift, -h);
  if (absent) {
    ctx.save();
    ctx.setLineDash([3, 3]);
    ctx.strokeStyle = hexA(INK.brass, 0.35);
    ctx.lineWidth = 0.8;
    rr(ctx, w * 0.2, h * 0.2, w * 0.6, h * 0.6, 8);
    ctx.stroke();
    ctx.restore();
    label(ctx, 'open seat', w / 2, h / 2 + 3, { size: 8.5, align: 'center', color: INK.muted });
    ctx.restore();
    return;
  }
  // glow for the player whose turn it is
  if (active) {
    const k = 0.55 + 0.45 * pulse(t, 2.2);
    ctx.save();
    ctx.shadowColor = hexA(p.colour, 0.9 * k);
    ctx.shadowBlur = 22;
    rr(ctx, 0, 0, w, h, 10);
    ctx.fillStyle = '#0c0d0d';
    ctx.fill();
    ctx.restore();
  }
  rr(ctx, 0, 0, w, h, 10);
  const g = ctx.createLinearGradient(0, 0, 0, h);
  g.addColorStop(0, '#171a1a');
  g.addColorStop(1, '#0b0c0c');
  ctx.fillStyle = g;
  ctx.fill();
  ctx.strokeStyle = active ? p.colour : hexA(INK.brass, 0.55);
  ctx.lineWidth = active ? 2 : 0.9;
  ctx.stroke();
  // colour band on the side nearest the player
  ctx.save();
  rr(ctx, 0, 0, w, h, 10);
  ctx.clip();
  ctx.fillStyle = p.colour;
  ctx.fillRect(0, h - 3.2, w, 3.2);
  ctx.restore();
  disc(ctx, 30, h / 2, 17, p.colour);
  text(ctx, p.name[0], 30, h / 2 + 0.8, { size: 20, weight: 700, align: 'center', baseline: 'middle', color: '#0d0b08' });
  text(ctx, p.name, 56, sub ? 32 : 40, { size: 27, weight: 600, color: INK.parchment });
  if (sub) label(ctx, sub, 57, 49, { size: 9, color: active ? mix(p.colour, '#ffffff', 0.35) : INK.parchmentDim });
  if (right) {
    ctx.save();
    right(ctx, w, h);
    ctx.restore();
  }
  if (tag) {
    // a small tab above the plate, toward the middle of the table
    const tw = Math.max(80, tag.length * 8.6 + 26);
    ctx.save();
    rr(ctx, w / 2 - tw / 2, -20, tw, 25, 7);
    ctx.fillStyle = active ? p.colour : '#1c1f1f';
    ctx.fill();
    ctx.restore();
    label(ctx, tag, w / 2, -3.5, { size: 11.5, align: 'center', color: active ? '#0d0b08' : INK.brassHi });
  }
  ctx.restore();
}

// Right-hand side helper: a big number with a small caption above it.
// The number everyone must read sits at least 20 mm in from the screen's edge and its digits
// are about 25 mm tall (the far-edge reading size for a long-side seat).
export function plateStat(ctx, w, h, value, caption, { color = INK.parchment, size = 35 } = {}) {
  label(ctx, caption, w - 14, 15, { size: 8.5, align: 'right', color: INK.muted });
  text(ctx, String(value), w - 14, h - 11, { size, weight: 600, align: 'right', color, family: SANS });
}
