// The four games' screens for the gaming table, drawn with Canvas 2D at any resolution.
// drawCenter draws the shared 55-inch center screen (image top = north);
// drawSeat draws one seat's own screen, upright for that seat's player.

import * as pitch from './pitch.js';
import * as conquest from './conquest.js';
import * as tycoon from './tycoon.js';
import * as words from './words.js';
import { drawIdleCenter, idleSeat } from './idle.js';
import { beginDraw } from './style.js';

export const GAMES = [
  { id: 'pitch', title: '13-Point Pitch' },
  { id: 'conquest', title: 'Conquest' },
  { id: 'tycoon', title: 'Tycoon' },
  { id: 'words', title: 'Crosswords' },
];

const BY_ID = { pitch, conquest, tycoon, words };

export function drawCenter(ctx, w, h, gameId, t = 0) {
  ctx.save();
  beginDraw(ctx);
  const g = BY_ID[gameId];
  if (g) g.drawCenter(ctx, w, h, t);
  else drawIdleCenter(ctx, w, h, t);
  ctx.restore();
}

export function drawSeat(ctx, w, h, gameId, seat, kind, t = 0) {
  ctx.save();
  beginDraw(ctx);
  const g = BY_ID[gameId];
  const k = kind === 'slate' ? 'slate' : 'bar';
  const s = Math.max(0, Math.min(5, seat | 0));
  if (g) g.drawSeat(ctx, w, h, s, k, t);
  else idleSeat(ctx, w, h, s, k);
  ctx.restore();
}
