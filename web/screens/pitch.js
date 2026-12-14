// 13-Point Pitch: four players in two partnerships on the long sides, partners diagonal.
// The moment shown at t = 0: third trick of six, hearts are trump on Eve's bid of 8, Ben led
// the king, Ada and Eve have followed, and it is Dot's play. With t the trick plays on: Dot's
// ace eases in and takes it, then the trick clears and replays from Ben's lead, on a loop.

import {
  INK, SANS, SERIF, PLAYERS, SEAT_EDGE, rr, text, label, hexA, mix, pulse, ground, felt, centerSpace,
  seatSpace, seatGround,
} from './style.js';
import { card, suit, star, cardName } from './cards.js';
import { plate, plateStat } from './plate.js';
import { idleSeat } from './idle.js';

export const SEATS = [0, 1, 3, 4];
const TEAMS = [
  { seats: [0, 3], name: 'Ada & Dot', score: 31 },
  { seats: [1, 4], name: 'Ben & Eve', score: 38 },
];
const teamOf = (seat) => (TEAMS[0].seats.includes(seat) ? 0 : 1);
const partnerOf = (seat) => TEAMS[teamOf(seat)].seats.find((s) => s !== seat);
const TARGET = 52;
const TRUMP = 'H';
const BID = { seat: 4, amount: 8 };
const DEALER = 1;
const TRICK_NO = 3;
const TRICKS = [1, 1]; // tricks taken per team this hand, before this one
// The trick in progress, in play order (clockwise: 1, 0, 4, then 3).
const TRICK = [
  { seat: 1, card: 'KH' },
  { seat: 0, card: '4H' },
  { seat: 4, card: '3H' },
  { seat: 3, card: 'AH' },
];
// The trick before: Eve led, Dot's jack took it.
const LAST_TRICK = { plays: [['6H', 4], ['JH', 3], ['2H', 1], ['9H', 0]], winner: 3 };
const HANDS = {
  0: ['QH', '8D', '2C'],
  1: ['HJ', '5H', '10S'],
  3: ['JD', '7H', '5C'],
  4: ['10H', 'LJ', '8H'],
};
const TRUMPS = new Set(['AH', 'KH', 'QH', 'JH', '10H', '9H', '8H', '7H', '6H', '5H', '4H', '3H', '2H', 'JD', '3D', 'HJ', 'LJ']);

// The thirteen points of a hand: High, Low, Jack, Off-Jack, both Jokers, Ten, Three, Off-Three.
const POINTS = [
  { key: 'H', mark: 'H', pts: 1 },
  { key: 'J', mark: 'J', pts: 1, won: 0 },
  { key: 'OJ', mark: 'J', off: true, pts: 1 },
  { key: 'HJ', star: 'high', pts: 1 },
  { key: 'LJ', star: 'low', pts: 1 },
  { key: '10', mark: '10', pts: 1 },
  { key: '3', mark: '3', pts: 3 },
  { key: 'O3', mark: '3', off: true, pts: 3, won: 1 },
  { key: 'L', mark: 'L', pts: 1, won: 0 },
];

// ---- the loop: everything that moves is a function of t ----
const LOOP = 14;
const ease = (u) => (u <= 0 ? 0 : u >= 1 ? 1 : u * u * (3 - 2 * u));
// When each card of the trick lands (seconds into the loop); the first three replay late in
// the loop so that the loop starts and ends on the same still.
const LAND = { KH: [10.0, 10.8], '4H': [11.2, 12.0], '3H': [12.4, 13.2], AH: [4.5, 5.3] };
const CLEAR = [9.0, 9.8];

function stateAt(t) {
  const p = ((t % LOOP) + LOOP) % LOOP;
  const plays = [];
  for (const play of TRICK) {
    const [a, b] = LAND[play.card];
    let k;
    if (play.card === 'AH') k = p >= a && p < CLEAR[1] ? ease((p - a) / (b - a)) : null;
    else k = p < CLEAR[1] ? 1 : p >= a ? ease((p - a) / (b - a)) : null;
    if (k !== null) plays.push({ ...play, k, alpha: p >= CLEAR[0] && p < CLEAR[1] ? 1 - ease((p - CLEAR[0]) / (CLEAR[1] - CLEAR[0])) : 1 });
  }
  const done = p >= LAND.AH[1] && p < CLEAR[1];
  let turn;
  if (p < LAND.AH[1]) turn = 3;
  else if (p < CLEAR[1]) turn = null;
  else if (p < LAND.KH[1]) turn = 1;
  else if (p < LAND['4H'][1]) turn = 0;
  else if (p < LAND['3H'][1]) turn = 4;
  else turn = 3;
  const inTrick = new Set(plays.map((q) => q.card));
  const winning = inTrick.has('AH') && done ? 'AH' : inTrick.has('KH') ? 'KH' : null;
  const points = POINTS.map((pt) => {
    if (pt.key === '3') return done ? { ...pt, won: 0 } : { ...pt, live: inTrick.has('3H') };
    if (pt.key === 'H') return done ? { ...pt, won: 0 } : pt;
    return pt;
  });
  // a card is in its player's hand until it starts toward the trick
  const hands = {};
  for (const s of SEATS) {
    hands[s] = [...HANDS[s]];
    for (const play of TRICK) if (play.seat === s && !inTrick.has(play.card)) hands[s].unshift(play.card);
  }
  return { p, plays, done, turn, winning, points, hands, tricks: done ? [TRICKS[0] + 1, TRICKS[1]] : TRICKS };
}

// Positions of each seat's played card on the center screen (mm, y down).
const CARD_AT = { 0: [-168, 124, 0], 1: [168, 124, 0], 3: [168, -124, Math.PI], 4: [-168, -124, Math.PI] };
const CW = 96;

// Two-colour disc for a team: half each partner's colour.
function teamDisc(ctx, x, y, r, team, rot = 0) {
  const [a, b] = TEAMS[team].seats.map((s) => PLAYERS[s].colour);
  ctx.save();
  ctx.translate(x, y); ctx.rotate(rot);
  ctx.beginPath(); ctx.arc(0, 0, r, Math.PI / 2, Math.PI * 1.5); ctx.closePath(); ctx.fillStyle = a; ctx.fill();
  ctx.beginPath(); ctx.arc(0, 0, r, -Math.PI / 2, Math.PI / 2); ctx.closePath(); ctx.fillStyle = b; ctx.fill();
  ctx.strokeStyle = INK.brassHi; ctx.lineWidth = r * 0.1; ctx.globalAlpha = 0.8;
  ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 2); ctx.stroke();
  ctx.restore();
}

// The felt is a stadium; the score track runs around it like a cribbage board.
const FELT = { a: 300, R: 236 };
function stadium(ctx, a, R) {
  ctx.beginPath();
  ctx.moveTo(-a, -R);
  ctx.lineTo(a, -R);
  ctx.arc(a, 0, R, -Math.PI / 2, Math.PI / 2);
  ctx.lineTo(-a, R);
  ctx.arc(-a, 0, R, Math.PI / 2, Math.PI * 1.5);
  ctx.closePath();
}
// Point at arc length s around a stadium, starting at the west end's middle, going north
// (clockwise as seen from above).
function stadiumAt(a, R, s) {
  const L = 4 * a + 2 * Math.PI * R;
  s = ((s % L) + L) % L;
  const arc = Math.PI * R;
  // west half-arc from (-a-R,0) up to (-a,-R)
  if (s < arc / 2) { const th = Math.PI + s / R; return [-a + R * Math.cos(th), R * Math.sin(th), th]; }
  s -= arc / 2;
  if (s < 2 * a) return [-a + s, -R, -Math.PI / 2];
  s -= 2 * a;
  if (s < arc) { const th = -Math.PI / 2 + s / R; return [a + R * Math.cos(th), R * Math.sin(th), th]; }
  s -= arc;
  if (s < 2 * a) return [a - s, R, Math.PI / 2];
  s -= 2 * a;
  const th = Math.PI / 2 + s / R;
  return [-a + R * Math.cos(th), R * Math.sin(th), th];
}

function scoreTrack(ctx) {
  const a = FELT.a, R = FELT.R - 22;
  const L = 4 * a + 2 * Math.PI * R;
  const step = L / TARGET;
  ctx.save();
  ctx.strokeStyle = hexA(INK.brass, 0.25);
  ctx.lineWidth = 0.6;
  stadium(ctx, a, R); ctx.stroke();
  for (let i = 0; i < TARGET; i++) {
    const [x, y] = stadiumAt(a, R, i * step);
    const major = i % 13 === 0;
    ctx.beginPath(); ctx.arc(x, y, major ? 4.2 : 2.4, 0, Math.PI * 2);
    ctx.fillStyle = major ? hexA(INK.brass, 0.85) : 'rgba(0,0,0,0.55)';
    ctx.fill();
    ctx.strokeStyle = hexA(INK.brass, major ? 0.9 : 0.45);
    ctx.lineWidth = 0.5; ctx.stroke();
  }
  // finish post at 52 (= start), marked with a small star
  const [fx, fy] = stadiumAt(a, R, 0);
  star(ctx, fx, fy, 9, 5, 0.45); ctx.fillStyle = INK.brassHi; ctx.fill();
  TEAMS.forEach((tm, k) => {
    const [x, y, th] = stadiumAt(a, R, tm.score * step);
    const nx = Math.cos(th), ny = Math.sin(th);
    const off = k ? -9 : 9;
    teamDisc(ctx, x + nx * off, y + ny * off, 10, k, th);
  });
  ctx.restore();
}

function pointToken(ctx, p, x, y, r, rot, t) {
  ctx.save();
  ctx.translate(x, y); ctx.rotate(rot);
  const won = p.won;
  if (won !== undefined) teamDisc(ctx, 0, 0, r, won, 0);
  else {
    ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 2);
    ctx.fillStyle = '#0b1310'; ctx.fill();
    ctx.strokeStyle = p.live ? INK.brassHi : hexA(INK.brass, 0.6);
    ctx.lineWidth = p.live ? 1.6 : 0.8;
    if (p.live) ctx.setLineDash([3, 2]);
    ctx.stroke();
    if (p.live) {
      ctx.setLineDash([]);
      ctx.globalAlpha = 0.35 * pulse(t, 1.8);
      ctx.beginPath(); ctx.arc(0, 0, r + 5, 0, Math.PI * 2); ctx.strokeStyle = INK.brassHi; ctx.lineWidth = 2; ctx.stroke();
      ctx.globalAlpha = 1;
    }
  }
  const col = won !== undefined ? '#0d0b08' : INK.parchment;
  if (p.star) {
    star(ctx, 0, -2, r * 0.55); ctx.fillStyle = col; ctx.fill();
    label(ctx, p.star === 'high' ? 'HI' : 'LO', 0, r * 0.68, { size: 6.5, align: 'center', color: col, spacing: 0.05 });
  } else {
    text(ctx, p.mark, p.off ? -2.5 : 0, p.sub ? 1 : 3.5, { size: p.mark.length > 1 ? 12 : 14, family: SERIF, weight: 700, align: 'center', color: col });
    if (p.off) {
      suit(ctx, 'D', 6.2, -4.2, 6.5, won !== undefined ? '#0d0b08' : '#d0483e');
    }
    if (p.sub) label(ctx, p.sub, 0, r * 0.7, { size: 5.5, align: 'center', color: col, spacing: 0.05 });
  }
  // value: one dot per point
  for (let i = 0; i < p.pts; i++) {
    ctx.beginPath(); ctx.arc((i - (p.pts - 1) / 2) * 4.4, -r - 4.5, 1.4, 0, Math.PI * 2);
    ctx.fillStyle = INK.brassHi; ctx.fill();
  }
  ctx.restore();
}

function medallion(ctx, t) {
  const R = 56;
  ctx.save();
  // ring
  const g = ctx.createRadialGradient(0, 0, R * 0.2, 0, 0, R);
  g.addColorStop(0, '#13110d'); g.addColorStop(1, '#050505');
  ctx.beginPath(); ctx.arc(0, 0, R, 0, Math.PI * 2); ctx.fillStyle = g; ctx.fill();
  ctx.strokeStyle = INK.brass; ctx.lineWidth = 2; ctx.stroke();
  ctx.beginPath(); ctx.arc(0, 0, R - 5, 0, Math.PI * 2); ctx.strokeStyle = hexA(INK.brass, 0.5); ctx.lineWidth = 0.6; ctx.stroke();
  // trump suit, large, reads from every side
  suit(ctx, TRUMP, 0, 0, 66, '#c9372e');
  // the bid, in the bidder's colour ring; 8 reads the same from every side
  ctx.beginPath(); ctx.arc(0, 0, R + 2.5, 0, Math.PI * 2); ctx.strokeStyle = PLAYERS[BID.seat].colour; ctx.lineWidth = 3; ctx.stroke();
  text(ctx, String(BID.amount), 0, 1.5, { size: 32, family: SANS, weight: 700, align: 'center', baseline: 'middle', color: '#f6ead2' });
  ctx.restore();
  // ring text: the contract, repeated so it reads from either long side
  ringText(ctx, '· TRUMP HEARTS · BID 8 · EVE ', R + 10, 9.5);
}

function ringText(ctx, str, r, size) {
  ctx.save();
  ctx.font = `600 ${size}px ${SANS}`;
  const full = str + str;
  const chars = [...full];
  const widths = chars.map((c) => ctx.measureText(c).width * 1.12);
  const total = widths.reduce((a, b) => a + b, 0);
  let a0 = Math.PI / 2 + (total / r) / 2; // centred on south, reading left to right for the south side
  // text runs counter-clockwise along the bottom so it is upright from outside the ring
  for (let i = 0; i < chars.length; i++) {
    const wa = widths[i] / r;
    const a = a0 - wa / 2;
    ctx.save();
    ctx.rotate(a);
    ctx.translate(r, 0);
    ctx.rotate(-Math.PI / 2);
    ctx.fillStyle = INK.brassHi;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(chars[i], 0, 0);
    ctx.restore();
    a0 -= wa;
  }
  ctx.restore();
}

export function drawCenter(ctx, w, h, t = 0) {
  const st = stateAt(t);
  ground(ctx, w, h, '#0a0c0b');
  centerSpace(ctx, w, h);
  // felt stadium with a brass hairline
  ctx.save();
  stadium(ctx, FELT.a, FELT.R);
  ctx.clip();
  felt(ctx, -FELT.a - FELT.R, -FELT.R, 2 * (FELT.a + FELT.R), 2 * FELT.R, 0);
  ctx.restore();
  ctx.save();
  stadium(ctx, FELT.a, FELT.R); ctx.strokeStyle = INK.brass; ctx.lineWidth = 2.2; ctx.stroke();
  stadium(ctx, FELT.a + 7, FELT.R + 7); ctx.strokeStyle = hexA(INK.brass, 0.35); ctx.lineWidth = 0.7; ctx.stroke();
  ctx.restore();
  scoreTrack(ctx);

  // each team's tricks this hand, at the two ends: a face-down stack, the points it holds
  TEAMS.forEach((tm, k) => {
    const x = k ? 395 : -395;
    ctx.save();
    ctx.translate(x, 0); ctx.rotate(k ? -Math.PI / 2 : Math.PI / 2);
    for (let i = st.tricks[k] * 4 - 1; i >= 0; i--) {
      ctx.save(); ctx.rotate((i - 1.5) * 0.06);
      card(ctx, null, -28, -52, 52, { faceDown: true, back: '#4a1d1a' });
      ctx.restore();
    }
    teamDisc(ctx, 0, 62, 10, k);
    const won = st.points.filter((p) => p.won === k).reduce((a, p) => a + p.pts, 0);
    text(ctx, `+${won}`, 0, -64, { size: 32, family: SANS, weight: 600, align: 'center', color: INK.parchment });
    label(ctx, 'this hand', 0, -100, { size: 9, align: 'center', color: INK.muted });
    ctx.restore();
  });
  // the thirteen points, in a ring around the trump medallion; each faces outward
  const PR = 104;
  st.points.forEach((p, i) => {
    const a = -Math.PI / 2 + (i + 0.5) * ((Math.PI * 2) / POINTS.length);
    pointToken(ctx, p, Math.cos(a) * PR, Math.sin(a) * PR, 13, a - Math.PI / 2, t);
  });
  medallion(ctx, t);

  // the waiting slot in front of the player whose turn it is
  if (st.turn !== null && !st.plays.some((q) => q.seat === st.turn && q.k >= 1)) {
    const [x, y, rot] = CARD_AT[st.turn];
    const col = PLAYERS[st.turn].colour;
    ctx.save();
    ctx.translate(x, y); ctx.rotate(rot);
    rr(ctx, -CW / 2, -CW * 0.7, CW, CW * 1.4, CW * 0.07);
    ctx.fillStyle = hexA(col, 0.08 + 0.08 * pulse(t, 2.2));
    ctx.fill();
    ctx.setLineDash([5, 4]);
    ctx.strokeStyle = col; ctx.lineWidth = 1.6; ctx.stroke();
    ctx.setLineDash([]);
    text(ctx, PLAYERS[st.turn].name, 0, 8, { size: 28, align: 'center', color: mix(col, '#ffffff', 0.3), weight: 600 });
    label(ctx, 'to play', 0, 30, { size: 11, align: 'center', color: col });
    ctx.restore();
  }
  // the trick: each card in front of the player who played it, facing them; a card in flight
  // eases from its player's edge of the screen
  st.plays.forEach((play, n) => {
    const [x1, y1, rot] = CARD_AT[play.seat];
    const e = SEAT_EDGE[play.seat];
    const x0 = e.x, y0 = e.y * 0.82;
    const x = x0 + (x1 - x0) * play.k, y = y0 + (y1 - y0) * play.k;
    ctx.save();
    ctx.globalAlpha = play.alpha * (0.35 + 0.65 * play.k);
    ctx.translate(x, y); ctx.rotate(rot + (1 - play.k) * 0.25);
    const sc = 0.9 + 0.1 * play.k;
    ctx.scale(sc, sc);
    const win = play.card === st.winning && play.k >= 1;
    card(ctx, play.card, -CW / 2, -CW * 0.7, CW, { glow: win ? hexA(INK.brassHi, 0.9) : null });
    if (n === 0 && play.k >= 1) label(ctx, 'led', 0, CW * 0.7 + 17, { size: 12, align: 'center', color: INK.brassHi });
    if (win) label(ctx, st.done ? 'takes it' : 'winning', 0, -CW * 0.7 - 8, { size: 12, align: 'center', color: INK.brassHi });
    ctx.restore();
  });

  // public plates
  for (const s of SEATS) {
    const tm = teamOf(s);
    const took = st.done && s === 3;
    plate(ctx, s, {
      active: s === st.turn || took, t,
      sub: `with ${PLAYERS[partnerOf(s)].name} · ${st.tricks[tm]} trick${st.tricks[tm] === 1 ? '' : 's'}`,
      tag: took ? 'takes the trick' : s === st.turn ? 'to play' : s === BID.seat ? `bid ${BID.amount} ♥` : s === DEALER ? 'dealt' : null,
      right: (c, pw, ph) => {
        teamDisc(c, pw - 70, ph / 2, 7, tm);
        plateStat(c, pw, ph, String(TEAMS[tm].score), 'score');
      },
    });
  }
  for (const s of [2, 5]) plate(ctx, s, { absent: true });
}

// ---- seat screens ----

function trumpBlock(ctx, x, y, size) {
  suit(ctx, TRUMP, x + size / 2, y + size / 2, size, '#cf3a30');
}

function hand(ctx, seat, st, x0, x1, yBase, cw, { lift = 7, thumbScale = 1.2 } = {}) {
  const cards = st.hands[seat] || [];
  const mine = st.turn === seat;
  const playable = mine ? cards.filter((c) => TRUMPS.has(c)) : [];
  const thumb = mine ? (TRICK.find((q) => q.seat === seat) || {}).card : null;
  const n = cards.length;
  const span = x1 - x0;
  const tw = cw * thumbScale;
  const gap = Math.min(cw * 1.12, (span - tw) / Math.max(1, n - 1));
  const used = gap * (n - 1) + (thumb ? tw : cw);
  let x = x0 + (span - used) / 2;
  const items = [];
  cards.forEach((id) => {
    const isThumb = id === thumb;
    const isPlay = playable.includes(id);
    const W = isThumb ? tw : cw;
    const y = yBase - W * 1.4 - (isPlay ? lift : 0) - (isThumb ? lift * 0.6 : 0);
    items.push({ id, x, y, W, isThumb, isPlay });
    x += isThumb ? tw + (gap - cw) : gap;
  });
  for (const it of items) {
    card(ctx, it.id, it.x, it.y, it.W, {
      dim: mine && !it.isPlay,
      glow: it.isThumb ? PLAYERS[seat].colour : it.isPlay ? hexA(INK.brassHi, 0.6) : null,
    });
  }
  return items;
}

function scoreLine(ctx, seat, x, y, size, align = 'left') {
  const tm = teamOf(seat);
  const us = TEAMS[tm].score, them = TEAMS[1 - tm].score;
  return text(ctx, `${us} – ${them}`, x, y, { size, family: SANS, weight: 600, align });
}

function statusLine(st, seat) {
  if (st.turn === seat) return { str: 'your play', col: PLAYERS[seat].colour, mine: true };
  if (st.turn === null) return { str: `${PLAYERS[3].name} takes the trick`, col: PLAYERS[3].colour };
  return { str: `${PLAYERS[st.turn].name} to play`, col: PLAYERS[st.turn].colour };
}

// A small point token for the seat screens.
function miniPoint(ctx, p, x, y, r) {
  if (p.won !== undefined) teamDisc(ctx, x, y, r, p.won);
  else {
    ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fillStyle = '#0b1310'; ctx.fill();
    ctx.strokeStyle = p.live ? INK.brassHi : hexA(INK.brass, 0.6); ctx.lineWidth = p.live ? 0.6 : 0.35;
    if (p.live) ctx.setLineDash([1, 0.8]);
    ctx.stroke(); ctx.setLineDash([]);
  }
  const col = p.won !== undefined ? '#0d0b08' : INK.parchment;
  if (p.star) { star(ctx, x, y - 0.3, r * 0.5); ctx.fillStyle = col; ctx.fill(); text(ctx, p.star === 'high' ? 'H' : 'L', x + r * 0.62, y + r * 0.75, { size: r * 0.55, family: SANS, weight: 700, align: 'center', color: col }); }
  else {
    text(ctx, p.mark, x - (p.off ? r * 0.18 : 0), y + r * 0.38, { size: r * (p.mark.length > 1 ? 0.9 : 1.05), family: SERIF, weight: 700, align: 'center', color: col });
    if (p.off) suit(ctx, 'D', x + r * 0.5, y - r * 0.35, r * 0.5, p.won !== undefined ? '#0d0b08' : '#d0483e');
  }
}

export function drawSeat(ctx, w, h, seat, kind, t = 0) {
  if (!SEATS.includes(seat)) return idleSeat(ctx, w, h, seat, kind, { game: '13-Point Pitch', note: 'Four play on the long sides' });
  const st = stateAt(t);
  const [W, H] = seatSpace(ctx, w, h, kind);
  seatGround(ctx, W, H, '#0d1411');
  const me = PLAYERS[seat];
  const status = statusLine(st, seat);
  if (kind === 'bar') {
    // left: the contract and the score; right: the hand
    const L = 74;
    ctx.save();
    ctx.fillStyle = 'rgba(255,255,255,0.025)';
    ctx.fillRect(0, 0, L, H);
    ctx.fillStyle = me.colour; ctx.fillRect(0, 0, 1.6, H);
    ctx.restore();
    trumpBlock(ctx, 8, 9, 15);
    label(ctx, 'trump', 28, 14, { size: 4.4, color: INK.muted });
    text(ctx, 'Hearts', 28, 22, { size: 7, weight: 600 });
    label(ctx, `Eve bid ${BID.amount}`, 8, 36, { size: 4.4, color: INK.brassHi });
    label(ctx, `trick ${TRICK_NO} of 6`, 8, 43, { size: 4.4 });
    label(ctx, 'score', 8, 56, { size: 4.4, color: INK.muted });
    scoreLine(ctx, seat, 8, 67, 10);
    label(ctx, `to ${TARGET}`, 8, 74, { size: 4.4, color: INK.muted });
    if (status.mine) {
      rr(ctx, 6, 80, L - 12, 12, 3); ctx.fillStyle = me.colour; ctx.fill();
      label(ctx, 'your play', L / 2, 88, { size: 4.4, align: 'center', color: '#0d0b08' });
    } else {
      label(ctx, status.str, 8, 88, { size: 4.4, color: status.col, maxWidth: L - 12 });
    }
    hand(ctx, seat, st, L + 8, W - 8, H - 4, 47, { lift: 7 });
    if (status.mine) label(ctx, 'tap a lit card to play it', W - 8, 7, { size: 4.4, align: 'right', color: INK.muted });
    return;
  }
  // slate: header with contract, the trick as you see it, the score
  trumpBlock(ctx, 10, 10, 20);
  label(ctx, 'trump', 36, 15, { size: 4.4, color: INK.muted });
  text(ctx, 'Hearts', 36, 25, { size: 9, weight: 600 });
  label(ctx, `Eve bid ${BID.amount} · trick ${TRICK_NO} of 6`, 10, 40, { size: 4.4, color: INK.brassHi });
  label(ctx, 'us – them', W - 10, 15, { size: 4.4, align: 'right', color: INK.muted });
  scoreLine(ctx, seat, W - 10, 30, 13, 'right');
  label(ctx, `to ${TARGET}`, W - 10, 38, { size: 4.4, align: 'right', color: INK.muted });
  // the trick as seen from this seat: a little table with you at the bottom
  const flip = seat === 3 || seat === 4 ? -1 : 1;
  const miniTable = (tx, ty, tw, th, plays, cw) => {
    ctx.save();
    rr(ctx, tx - tw / 2, ty - th / 2, tw, th, 6);
    ctx.fillStyle = '#0c2a1f'; ctx.fill();
    ctx.strokeStyle = hexA(INK.brass, 0.6); ctx.lineWidth = 0.4; ctx.stroke();
    ctx.restore();
    for (const s of SEATS) {
      const [cx, cy] = CARD_AT[s];
      const px = tx + flip * Math.sign(cx) * tw * 0.24, py = ty + flip * Math.sign(cy) * th * 0.23;
      const c = plays[s];
      if (c) card(ctx, c, px - cw / 2, py - cw * 0.7, cw, {});
      else {
        rr(ctx, px - cw / 2, py - cw * 0.7, cw, cw * 1.4, 1);
        ctx.setLineDash([1.2, 1]); ctx.strokeStyle = PLAYERS[s].colour; ctx.lineWidth = 0.4; ctx.stroke(); ctx.setLineDash([]);
      }
      label(ctx, PLAYERS[s].name, tx + flip * Math.sign(cx) * (tw / 2 - 9), py + 1.3, { size: 4.4, align: 'center', color: PLAYERS[s].colour });
    }
  };
  const now = {};
  for (const q of st.plays) if (q.k >= 1) now[q.seat] = q.card;
  miniTable(W / 2, 26, 92, 44, now, 11);
  ctx.fillStyle = hexA(INK.brass, 0.3); ctx.fillRect(10, 50, W - 20, 0.3);
  // left: status and the hand
  if (status.mine) {
    rr(ctx, 10, 55, 40, 10, 3); ctx.fillStyle = me.colour; ctx.fill();
    label(ctx, 'your play', 30, 61.6, { size: 4.4, align: 'center', color: '#0d0b08' });
    label(ctx, 'tap a lit card', 56, 61.6, { size: 4.4, color: INK.muted });
  } else {
    label(ctx, status.str, 10, 61.6, { size: 4.4, color: status.col });
  }
  const RX = 196;
  hand(ctx, seat, st, 10, RX - 8, H - 6, 40, { lift: 7, thumbScale: 1.2 });
  // right: the last trick, the points this hand, your partner
  ctx.fillStyle = hexA(INK.brass, 0.3); ctx.fillRect(RX, 56, 0.3, H - 64);
  const rx = RX + 7, rw = W - rx - 10;
  label(ctx, 'last trick', rx, 61.6, { size: 4.4, color: INK.muted });
  const last = {};
  for (const [c, s_] of LAST_TRICK.plays) last[s_] = c;
  ctx.save(); ctx.translate(rx + rw / 2, 0);
  miniTable(0, 81, rw, 30, last, 9.5);
  ctx.restore();
  label(ctx, `${PLAYERS[LAST_TRICK.winner].name} took it`, rx, 103, { size: 4.4, color: PLAYERS[LAST_TRICK.winner].colour });
  label(ctx, 'points this hand', rx, 115, { size: 4.4, color: INK.muted });
  st.points.forEach((p, i) => miniPoint(ctx, p, rx + 4.6 + (i % 5) * 10.6, 124 + Math.floor(i / 5) * 11, 4.4));
  const tm = teamOf(seat);
  const ours = st.points.filter((p) => p.won === tm).reduce((a, p) => a + p.pts, 0);
  const theirs = st.points.filter((p) => p.won === 1 - tm).reduce((a, p) => a + p.pts, 0);
  label(ctx, `us ${ours} · them ${theirs}`, rx, 151, { size: 4.4, color: INK.parchmentDim });
  label(ctx, `partner ${PLAYERS[partnerOf(seat)].name}`, rx, 160, { size: 4.4, color: PLAYERS[partnerOf(seat)].colour });
  void cardName;
}
