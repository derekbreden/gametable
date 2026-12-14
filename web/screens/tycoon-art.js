// Small engraved scenes for the Tycoon board, in brass line with a wash of the space's colour.
// Every function draws centred on 0,0 inside a box about `s` wide and tall, in mm.

import { INK, hexA, rr } from './style.js';

const LINE = INK.brassHi;

function pen(ctx, s, w = 0.045) {
  ctx.strokeStyle = LINE;
  ctx.fillStyle = LINE;
  ctx.lineWidth = Math.max(0.7, s * w);
  ctx.lineJoin = 'round';
  ctx.lineCap = 'round';
}

function wash(ctx, colour, a = 0.35) {
  ctx.save();
  ctx.fillStyle = hexA(colour, a);
  ctx.fill();
  ctx.restore();
}

function waves(ctx, s, y, n = 3, amp = 0.05) {
  ctx.beginPath();
  const x0 = -s * 0.48, x1 = s * 0.48, step = (x1 - x0) / (n * 2);
  ctx.moveTo(x0, y);
  for (let i = 0; i < n * 2; i++) ctx.quadraticCurveTo(x0 + step * (i + 0.5), y + (i % 2 ? amp : -amp) * s, x0 + step * (i + 1), y);
  ctx.stroke();
}

function star(ctx, x, y, r) {
  ctx.beginPath();
  for (let i = 0; i < 8; i++) {
    const a = (i * Math.PI) / 4, rad = i % 2 ? r * 0.35 : r;
    ctx.lineTo(x + Math.cos(a) * rad, y + Math.sin(a) * rad);
  }
  ctx.closePath();
  ctx.fill();
}

// ---- streets, one scene per colour group; `v` varies it between the lots of a group ----
export function street(ctx, group, name, colour, s, v = 0) {
  ctx.save();
  pen(ctx, s);
  const g = s * 0.42; // ground line
  switch (group) {
    case 'A': { // lanes: a terrace of narrow houses with chimneys
      const n = 3, hw = s * 0.28;
      for (let i = 0; i < n; i++) {
        const x = (i - 1) * hw, top = -s * (0.12 + ((i + v) % 2) * 0.1);
        ctx.beginPath();
        ctx.moveTo(x - hw / 2, g); ctx.lineTo(x - hw / 2, top); ctx.lineTo(x, top - s * 0.16); ctx.lineTo(x + hw / 2, top); ctx.lineTo(x + hw / 2, g);
        ctx.closePath();
        wash(ctx, colour, 0.22 + 0.1 * i);
        ctx.stroke();
        ctx.beginPath(); ctx.rect(x - hw * 0.15, g - s * 0.2, hw * 0.3, s * 0.2); ctx.stroke();
        ctx.beginPath(); ctx.rect(x - hw * 0.15, top + s * 0.06, hw * 0.3, s * 0.08); ctx.stroke();
        if (i === (v + 1) % 3) { ctx.beginPath(); ctx.rect(x + hw * 0.12, top - s * 0.2, hw * 0.16, s * 0.12); ctx.stroke(); }
      }
      break;
    }
    case 'B': { // courts: an arched gateway onto a court with a fountain
      ctx.beginPath();
      ctx.moveTo(-s * 0.46, g); ctx.lineTo(-s * 0.46, -s * 0.12); ctx.arc(0, -s * 0.12, s * 0.46, Math.PI, 0); ctx.lineTo(s * 0.46, g);
      ctx.closePath(); wash(ctx, colour, 0.25); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(-s * 0.3, g); ctx.lineTo(-s * 0.3, -s * 0.08); ctx.arc(0, -s * 0.08, s * 0.3, Math.PI, 0); ctx.lineTo(s * 0.3, g); ctx.stroke();
      // fountain
      ctx.beginPath(); ctx.ellipse(0, g - s * 0.06, s * 0.18, s * 0.05, 0, 0, Math.PI * 2); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(0, g - s * 0.08); ctx.lineTo(0, -s * 0.08);
      ctx.moveTo(0, -s * 0.08); ctx.quadraticCurveTo(-s * 0.1, -s * 0.12, -s * 0.14, g - s * 0.1);
      ctx.moveTo(0, -s * 0.08); ctx.quadraticCurveTo(s * 0.1, -s * 0.12, s * 0.14, g - s * 0.1);
      ctx.stroke();
      break;
    }
    case 'C': { // wharves: a crane over stacked crates and water
      ctx.beginPath(); ctx.moveTo(-s * 0.28, g); ctx.lineTo(-s * 0.28, -s * 0.42); ctx.lineTo(s * 0.32, -s * 0.3); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(-s * 0.28, -s * 0.24); ctx.lineTo(-s * 0.04, -s * 0.37); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(s * 0.24, -s * 0.31); ctx.lineTo(s * 0.24, -s * 0.06); ctx.stroke();
      ctx.beginPath(); ctx.arc(s * 0.24, -s * 0.03, s * 0.03, 0, Math.PI); ctx.stroke();
      for (const [x, y] of [[0.02, 0], [0.24, 0], [0.13, -0.18]]) {
        ctx.beginPath(); ctx.rect(s * (x - 0.1), g - s * 0.18 + s * y, s * 0.2, s * 0.18);
        wash(ctx, colour, 0.35); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(s * (x - 0.1), g - s * 0.18 + s * y); ctx.lineTo(s * (x + 0.1), g + s * y); ctx.stroke();
      }
      ctx.beginPath(); ctx.moveTo(-s * 0.48, g); ctx.lineTo(s * 0.48, g); ctx.stroke();
      break;
    }
    case 'D': { // hills: rolling ground, a tree, a cottage
      ctx.beginPath();
      ctx.moveTo(-s * 0.48, g); ctx.quadraticCurveTo(-s * 0.2, -s * (0.2 + v * 0.05), s * 0.05, g - s * 0.12);
      ctx.quadraticCurveTo(s * 0.3, -s * 0.28, s * 0.48, g - s * 0.04); ctx.lineTo(s * 0.48, g); ctx.closePath();
      wash(ctx, colour, 0.35); ctx.stroke();
      const tx = v % 2 ? s * 0.28 : -s * 0.24;
      ctx.beginPath(); ctx.moveTo(tx, g - s * 0.12); ctx.lineTo(tx, -s * 0.18); ctx.stroke();
      ctx.beginPath(); ctx.arc(tx, -s * 0.28, s * 0.14, 0, Math.PI * 2); wash(ctx, colour, 0.5); ctx.stroke();
      const cx = v % 2 ? -s * 0.2 : s * 0.22;
      ctx.beginPath(); ctx.moveTo(cx - s * 0.1, g - s * 0.1); ctx.lineTo(cx - s * 0.1, g - s * 0.22); ctx.lineTo(cx, g - s * 0.3); ctx.lineTo(cx + s * 0.1, g - s * 0.22); ctx.lineTo(cx + s * 0.1, g - s * 0.1); ctx.stroke();
      break;
    }
    case 'E': { // quays: a bollard and its rope, a mast beyond, the water
      ctx.beginPath(); ctx.moveTo(-s * 0.48, g - s * 0.12); ctx.lineTo(s * 0.48, g - s * 0.12); ctx.stroke();
      ctx.beginPath(); rr(ctx, -s * 0.2, -s * 0.12, s * 0.16, s * 0.2, s * 0.03); wash(ctx, colour, 0.4); ctx.stroke();
      ctx.beginPath(); ctx.ellipse(-s * 0.12, -s * 0.14, s * 0.12, s * 0.04, 0, 0, Math.PI * 2); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(-s * 0.04, -s * 0.04); ctx.quadraticCurveTo(s * 0.15, s * 0.1, s * 0.3, -s * 0.06); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(s * 0.3, -s * 0.06); ctx.lineTo(s * 0.3, -s * 0.46); ctx.lineTo(s * 0.46, -s * 0.14); ctx.lineTo(s * 0.3, -s * 0.14); ctx.stroke();
      waves(ctx, s, g + s * 0.02, 3, 0.04);
      break;
    }
    case 'F': { // heights: an observatory dome under stars
      ctx.beginPath(); ctx.moveTo(-s * 0.3, g); ctx.lineTo(-s * 0.3, -s * 0.02); ctx.arc(0, -s * 0.02, s * 0.3, Math.PI, 0); ctx.lineTo(s * 0.3, g); ctx.closePath();
      wash(ctx, colour, 0.35); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(-s * 0.03, -s * 0.31); ctx.lineTo(-s * 0.03, -s * 0.02); ctx.moveTo(s * 0.05, -s * 0.31); ctx.lineTo(s * 0.05, -s * 0.02); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(s * 0.01, -s * 0.2); ctx.lineTo(s * 0.3, -s * 0.44); ctx.stroke();
      ctx.beginPath(); ctx.rect(-s * 0.08, g - s * 0.2, s * 0.16, s * 0.2); ctx.stroke();
      star(ctx, -s * 0.38, -s * 0.36, s * 0.06); star(ctx, s * 0.4, -s * 0.2, s * 0.045); star(ctx, -s * 0.2, -s * 0.46, s * 0.035);
      break;
    }
    case 'G': { // squares: a lamp-post in the paving, a tree and a bench
      ctx.beginPath(); ctx.moveTo(-s * 0.48, g); ctx.lineTo(s * 0.48, g); ctx.stroke();
      ctx.save(); ctx.globalAlpha = 0.5;
      for (let i = -3; i <= 3; i++) { ctx.beginPath(); ctx.moveTo(i * s * 0.14, g); ctx.lineTo(i * s * 0.14 - s * 0.05, g + s * 0.06); ctx.stroke(); }
      ctx.restore();
      ctx.beginPath(); ctx.moveTo(0, g); ctx.lineTo(0, -s * 0.22); ctx.moveTo(-s * 0.06, g); ctx.lineTo(s * 0.06, g); ctx.stroke();
      ctx.beginPath(); ctx.arc(0, -s * 0.31, s * 0.2, 0, Math.PI * 2); wash(ctx, '#ffd98a', 0.18);
      ctx.beginPath(); ctx.moveTo(-s * 0.08, -s * 0.22); ctx.lineTo(s * 0.08, -s * 0.22); ctx.lineTo(s * 0.06, -s * 0.38); ctx.lineTo(-s * 0.06, -s * 0.38); ctx.closePath();
      wash(ctx, '#ffd98a', 0.7); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(-s * 0.08, -s * 0.38); ctx.lineTo(0, -s * 0.45); ctx.lineTo(s * 0.08, -s * 0.38); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(-s * 0.32, g); ctx.lineTo(-s * 0.32, -s * 0.02); ctx.stroke();
      ctx.beginPath(); ctx.arc(-s * 0.32, -s * 0.14, s * 0.13, 0, Math.PI * 2); wash(ctx, colour, 0.45); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(s * 0.18, g - s * 0.12); ctx.lineTo(s * 0.46, g - s * 0.12); ctx.moveTo(s * 0.2, g); ctx.lineTo(s * 0.2, g - s * 0.12); ctx.moveTo(s * 0.44, g); ctx.lineTo(s * 0.44, g - s * 0.12);
      ctx.moveTo(s * 0.18, g - s * 0.24); ctx.lineTo(s * 0.46, g - s * 0.24); ctx.moveTo(s * 0.2, g - s * 0.12); ctx.lineTo(s * 0.2, g - s * 0.24); ctx.stroke();
      break;
    }
    case 'H': {
      if (/Clock/.test(name)) { // a clock tower
        ctx.beginPath(); ctx.moveTo(-s * 0.13, g); ctx.lineTo(-s * 0.13, -s * 0.24); ctx.lineTo(0, -s * 0.46); ctx.lineTo(s * 0.13, -s * 0.24); ctx.lineTo(s * 0.13, g); ctx.closePath();
        wash(ctx, colour, 0.3); ctx.stroke();
        ctx.beginPath(); ctx.arc(0, -s * 0.1, s * 0.09, 0, Math.PI * 2); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(0, -s * 0.1); ctx.lineTo(0, -s * 0.16); ctx.moveTo(0, -s * 0.1); ctx.lineTo(s * 0.05, -s * 0.08); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(-s * 0.42, g); ctx.lineTo(-s * 0.42, g - s * 0.16); ctx.lineTo(-s * 0.13, g - s * 0.16); ctx.moveTo(s * 0.13, g - s * 0.16); ctx.lineTo(s * 0.42, g - s * 0.16); ctx.lineTo(s * 0.42, g); ctx.stroke();
      } else { // a colonnaded hall with a flag
        ctx.beginPath(); ctx.moveTo(-s * 0.4, -s * 0.06); ctx.lineTo(0, -s * 0.26); ctx.lineTo(s * 0.4, -s * 0.06); ctx.closePath();
        wash(ctx, colour, 0.4); ctx.stroke();
        for (let i = 0; i < 5; i++) { const x = -s * 0.32 + i * s * 0.16; ctx.beginPath(); ctx.moveTo(x, -s * 0.06); ctx.lineTo(x, g); ctx.stroke(); }
        ctx.beginPath(); ctx.moveTo(-s * 0.44, g); ctx.lineTo(s * 0.44, g); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(0, -s * 0.26); ctx.lineTo(0, -s * 0.48); ctx.lineTo(s * 0.16, -s * 0.43); ctx.lineTo(0, -s * 0.38); ctx.stroke();
      }
      break;
    }
    default:
  }
  ctx.restore();
}

// ---- the other spaces ----
export function scene(ctx, kind, name, s) {
  ctx.save();
  pen(ctx, s);
  const g = s * 0.42;
  if (kind === 'ferry') {
    ctx.beginPath(); ctx.moveTo(-s * 0.44, -s * 0.02); ctx.lineTo(s * 0.44, -s * 0.02); ctx.lineTo(s * 0.32, s * 0.18); ctx.lineTo(-s * 0.34, s * 0.18); ctx.closePath();
    wash(ctx, '#3f8f95', 0.35); ctx.stroke();
    ctx.beginPath(); ctx.rect(-s * 0.26, -s * 0.2, s * 0.4, s * 0.18); ctx.stroke();
    for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.arc(-s * 0.18 + i * s * 0.12, -s * 0.11, s * 0.025, 0, Math.PI * 2); ctx.fill(); }
    ctx.beginPath(); ctx.rect(s * 0.0, -s * 0.36, s * 0.08, s * 0.16); ctx.stroke();
    ctx.globalAlpha = 0.6;
    ctx.beginPath(); ctx.moveTo(s * 0.06, -s * 0.4); ctx.quadraticCurveTo(s * 0.2, -s * 0.5, s * 0.34, -s * 0.44); ctx.stroke();
    ctx.globalAlpha = 1;
    waves(ctx, s, s * 0.28, 4, 0.04);
  } else if (kind === 'tram') {
    ctx.beginPath(); ctx.moveTo(-s * 0.48, -s * 0.42); ctx.lineTo(s * 0.48, -s * 0.42); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(0, -s * 0.24); ctx.lineTo(-s * 0.08, -s * 0.42); ctx.stroke();
    ctx.beginPath(); rr(ctx, -s * 0.34, -s * 0.24, s * 0.68, s * 0.42, s * 0.06); wash(ctx, '#b07a3a', 0.35); ctx.stroke();
    for (let i = 0; i < 4; i++) { ctx.beginPath(); ctx.rect(-s * 0.28 + i * s * 0.145, -s * 0.18, s * 0.11, s * 0.13); ctx.stroke(); }
    ctx.beginPath(); ctx.arc(-s * 0.18, s * 0.22, s * 0.05, 0, Math.PI * 2); ctx.arc(s * 0.18, s * 0.22, s * 0.05, 0, Math.PI * 2); ctx.fill();
    ctx.beginPath(); ctx.moveTo(-s * 0.48, s * 0.28); ctx.lineTo(s * 0.48, s * 0.28); ctx.stroke();
  } else if (kind === 'works' && /Ice/.test(name)) { // a stone ice house with a snowflake over the door
    ctx.beginPath(); ctx.moveTo(-s * 0.36, g); ctx.lineTo(-s * 0.36, -s * 0.06); ctx.quadraticCurveTo(0, -s * 0.44, s * 0.36, -s * 0.06); ctx.lineTo(s * 0.36, g); ctx.closePath();
    wash(ctx, '#7fb3c7', 0.3); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(-s * 0.1, g); ctx.lineTo(-s * 0.1, s * 0.12); ctx.arc(0, s * 0.12, s * 0.1, Math.PI, 0); ctx.lineTo(s * 0.1, g); ctx.stroke();
    for (let k = 0; k < 6; k++) {
      const a = (k * Math.PI) / 3;
      ctx.beginPath(); ctx.moveTo(0, -s * 0.1); ctx.lineTo(Math.cos(a) * s * 0.11, -s * 0.1 + Math.sin(a) * s * 0.11); ctx.stroke();
    }
  } else if (kind === 'works') { // a windmill on a rise
    ctx.beginPath(); ctx.moveTo(-s * 0.48, g); ctx.quadraticCurveTo(0, s * 0.2, s * 0.48, g); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(-s * 0.14, s * 0.3); ctx.lineTo(-s * 0.08, -s * 0.12); ctx.lineTo(s * 0.08, -s * 0.12); ctx.lineTo(s * 0.14, s * 0.3); ctx.closePath();
    wash(ctx, '#c9a13b', 0.3); ctx.stroke();
    for (let k = 0; k < 4; k++) {
      const a = Math.PI / 5 + (k * Math.PI) / 2;
      const ex = Math.cos(a) * s * 0.4, ey = -s * 0.14 + Math.sin(a) * s * 0.4;
      ctx.beginPath(); ctx.moveTo(0, -s * 0.14); ctx.lineTo(ex, ey); ctx.stroke();
      const px = -Math.sin(a) * s * 0.07, py = Math.cos(a) * s * 0.07;
      ctx.beginPath(); ctx.moveTo(ex * 0.35, -s * 0.14 + (ey + s * 0.14) * 0.35); ctx.lineTo(ex * 0.35 + px, -s * 0.14 + (ey + s * 0.14) * 0.35 + py);
      ctx.lineTo(ex + px, ey + py); ctx.lineTo(ex, ey); ctx.stroke();
    }
  } else if (kind === 'card') { // the Ledger: an open book with a quill
    ctx.beginPath(); ctx.moveTo(0, -s * 0.16); ctx.quadraticCurveTo(-s * 0.2, -s * 0.24, -s * 0.42, -s * 0.18); ctx.lineTo(-s * 0.42, s * 0.2); ctx.quadraticCurveTo(-s * 0.2, s * 0.14, 0, s * 0.22);
    ctx.quadraticCurveTo(s * 0.2, s * 0.14, s * 0.42, s * 0.2); ctx.lineTo(s * 0.42, -s * 0.18); ctx.quadraticCurveTo(s * 0.2, -s * 0.24, 0, -s * 0.16); ctx.closePath();
    wash(ctx, '#ece2c8', 0.12); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(0, -s * 0.16); ctx.lineTo(0, s * 0.22); ctx.stroke();
    for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.moveTo(-s * 0.34, -s * 0.06 + i * s * 0.08); ctx.lineTo(-s * 0.08, -s * 0.04 + i * s * 0.08); ctx.stroke(); }
    ctx.beginPath(); ctx.moveTo(s * 0.12, s * 0.1); ctx.quadraticCurveTo(s * 0.3, -s * 0.2, s * 0.46, -s * 0.46); ctx.quadraticCurveTo(s * 0.3, -s * 0.12, s * 0.12, s * 0.1); ctx.stroke();
  } else if (kind === 'tax' && /Bridge/.test(name)) { // a toll bridge
    ctx.beginPath(); ctx.moveTo(-s * 0.48, -s * 0.04); ctx.lineTo(s * 0.48, -s * 0.04); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(-s * 0.4, s * 0.24); ctx.lineTo(-s * 0.4, s * 0.04); ctx.arc(-s * 0.2, s * 0.04, s * 0.2, Math.PI, 0); ctx.arc(s * 0.2, s * 0.04, s * 0.2, Math.PI, 0); ctx.lineTo(s * 0.4, s * 0.24); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(-s * 0.44, -s * 0.04); ctx.lineTo(-s * 0.44, -s * 0.26); ctx.lineTo(-s * 0.36, -s * 0.34); ctx.lineTo(-s * 0.28, -s * 0.26); ctx.lineTo(-s * 0.28, -s * 0.04); ctx.closePath();
    wash(ctx, '#a33a4e', 0.4); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(-s * 0.26, -s * 0.16); ctx.lineTo(s * 0.12, -s * 0.16); ctx.stroke();
    for (let i = 0; i < 4; i++) { ctx.beginPath(); ctx.moveTo(-s * 0.2 + i * s * 0.09, -s * 0.16); ctx.lineTo(-s * 0.16 + i * s * 0.09, -s * 0.16); ctx.strokeStyle = '#a33a4e'; ctx.stroke(); }
    ctx.strokeStyle = LINE;
    waves(ctx, s, s * 0.34, 3, 0.03);
  } else if (kind === 'tax') { // harbor dues: an anchor
    ctx.beginPath(); ctx.arc(0, -s * 0.34, s * 0.06, 0, Math.PI * 2); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(0, -s * 0.28); ctx.lineTo(0, s * 0.3); ctx.moveTo(-s * 0.16, -s * 0.16); ctx.lineTo(s * 0.16, -s * 0.16); ctx.stroke();
    ctx.beginPath(); ctx.arc(0, s * 0.02, s * 0.3, Math.PI * 0.15, Math.PI * 0.85); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(-s * 0.3, s * 0.1); ctx.lineTo(-s * 0.26, s * 0.2); ctx.moveTo(s * 0.3, s * 0.1); ctx.lineTo(s * 0.26, s * 0.2); ctx.stroke();
  } else if (kind === 'bonus') { // market day: an awning stall
    ctx.beginPath(); ctx.moveTo(-s * 0.4, -s * 0.12); ctx.lineTo(-s * 0.32, -s * 0.34); ctx.lineTo(s * 0.32, -s * 0.34); ctx.lineTo(s * 0.4, -s * 0.12); ctx.closePath();
    wash(ctx, '#c47b8e', 0.4); ctx.stroke();
    for (let i = -2; i <= 2; i++) { ctx.beginPath(); ctx.moveTo(i * s * 0.14, -s * 0.34); ctx.lineTo(i * s * 0.16, -s * 0.12); ctx.stroke(); }
    ctx.beginPath(); ctx.moveTo(-s * 0.36, -s * 0.12); ctx.lineTo(-s * 0.36, g); ctx.moveTo(s * 0.36, -s * 0.12); ctx.lineTo(s * 0.36, g); ctx.moveTo(-s * 0.4, s * 0.12); ctx.lineTo(s * 0.4, s * 0.12); ctx.stroke();
    for (let i = 0; i < 4; i++) { ctx.beginPath(); ctx.arc(-s * 0.21 + i * s * 0.14, s * 0.06, s * 0.05, 0, Math.PI * 2); ctx.fill(); }
  }
  ctx.restore();
}

// ---- the four corners ----
export function corner(ctx, which, s) {
  ctx.save();
  pen(ctx, s, 0.03);
  const g = s * 0.4;
  if (which === 'gate') { // two piers and an arch over a road that leads on
    ctx.beginPath(); ctx.rect(-s * 0.42, -s * 0.12, s * 0.14, g + s * 0.12); ctx.rect(s * 0.28, -s * 0.12, s * 0.14, g + s * 0.12);
    wash(ctx, '#8a5a3c', 0.35); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(-s * 0.28, -s * 0.04); ctx.arc(0, -s * 0.04, s * 0.28, Math.PI, 0); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(-s * 0.42, -s * 0.12); ctx.arc(0, -s * 0.12, s * 0.42, Math.PI, 0); ctx.stroke();
    star(ctx, 0, -s * 0.46, s * 0.07);
    for (const x of [-0.35, 0.35]) { ctx.beginPath(); ctx.arc(s * x, -s * 0.2, s * 0.04, 0, Math.PI * 2); ctx.fill(); }
    ctx.beginPath(); ctx.moveTo(-s * 0.14, g); ctx.lineTo(-s * 0.05, s * 0.06); ctx.moveTo(s * 0.14, g); ctx.lineTo(s * 0.05, s * 0.06); ctx.stroke();
  } else if (which === 'customs') { // a pedimented customs house with a key above the door
    ctx.beginPath(); ctx.moveTo(-s * 0.44, -s * 0.1); ctx.lineTo(0, -s * 0.34); ctx.lineTo(s * 0.44, -s * 0.1); ctx.closePath();
    wash(ctx, '#5d64b8', 0.35); ctx.stroke();
    for (let i = 0; i < 6; i++) { const x = -s * 0.36 + i * s * 0.144; ctx.beginPath(); ctx.moveTo(x, -s * 0.1); ctx.lineTo(x, g); ctx.stroke(); }
    ctx.beginPath(); ctx.moveTo(-s * 0.46, g); ctx.lineTo(s * 0.46, g); ctx.moveTo(-s * 0.42, -s * 0.06); ctx.lineTo(s * 0.42, -s * 0.06); ctx.stroke();
    ctx.beginPath(); ctx.arc(-s * 0.06, -s * 0.2, s * 0.04, 0, Math.PI * 2); ctx.moveTo(-s * 0.02, -s * 0.2); ctx.lineTo(s * 0.1, -s * 0.2); ctx.moveTo(s * 0.07, -s * 0.2); ctx.lineTo(s * 0.07, -s * 0.16); ctx.stroke();
  } else if (which === 'market') { // a string of lanterns over two stalls
    ctx.beginPath(); ctx.moveTo(-s * 0.46, -s * 0.42); ctx.quadraticCurveTo(0, -s * 0.18, s * 0.46, -s * 0.42); ctx.stroke();
    for (let i = 0; i < 5; i++) {
      const u = (i + 0.5) / 5, x = -s * 0.46 + u * s * 0.92;
      const y = (1 - u) * (1 - u) * -s * 0.42 + 2 * (1 - u) * u * -s * 0.18 + u * u * -s * 0.42;
      ctx.save();
      ctx.beginPath(); ctx.ellipse(x, y + s * 0.06, s * 0.035, s * 0.05, 0, 0, Math.PI * 2);
      ctx.fillStyle = ['#d6a032', '#c0493d', '#ffd98a', '#c0493d', '#d6a032'][i]; ctx.fill();
      ctx.restore();
    }
    for (const x of [-0.24, 0.24]) {
      ctx.beginPath(); ctx.moveTo(s * (x - 0.2), -s * 0.02); ctx.lineTo(s * (x - 0.16), -s * 0.14); ctx.lineTo(s * (x + 0.16), -s * 0.14); ctx.lineTo(s * (x + 0.2), -s * 0.02); ctx.closePath();
      wash(ctx, x < 0 ? '#c47b8e' : '#3f8f95', 0.45); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(s * (x - 0.18), -s * 0.02); ctx.lineTo(s * (x - 0.18), g); ctx.moveTo(s * (x + 0.18), -s * 0.02); ctx.lineTo(s * (x + 0.18), g); ctx.moveTo(s * (x - 0.2), s * 0.18); ctx.lineTo(s * (x + 0.2), s * 0.18); ctx.stroke();
    }
  } else if (which === 'patrol') { // a patrol boat with a pennant, a lighthouse's beam behind
    ctx.save(); ctx.globalAlpha = 0.5;
    ctx.beginPath(); ctx.moveTo(s * 0.36, -s * 0.3); ctx.lineTo(-s * 0.46, -s * 0.48); ctx.lineTo(-s * 0.46, -s * 0.3); ctx.closePath(); wash(ctx, '#ffd98a', 0.3);
    ctx.restore();
    ctx.beginPath(); ctx.moveTo(s * 0.32, -s * 0.06); ctx.lineTo(s * 0.34, -s * 0.36); ctx.lineTo(s * 0.4, -s * 0.36); ctx.lineTo(s * 0.42, -s * 0.06); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(-s * 0.44, s * 0.08); ctx.lineTo(s * 0.26, s * 0.08); ctx.lineTo(s * 0.16, s * 0.26); ctx.lineTo(-s * 0.36, s * 0.26); ctx.closePath();
    wash(ctx, '#a33a4e', 0.4); ctx.stroke();
    ctx.beginPath(); ctx.rect(-s * 0.24, -s * 0.06, s * 0.3, s * 0.14); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(-s * 0.1, -s * 0.06); ctx.lineTo(-s * 0.1, -s * 0.34); ctx.lineTo(s * 0.08, -s * 0.28); ctx.lineTo(-s * 0.1, -s * 0.22); ctx.stroke();
    waves(ctx, s, s * 0.36, 4, 0.04);
  }
  ctx.restore();
}
