// Checks the Crosswords board: every run of two or more adjacent tiles, across and down, must
// be an English word. Reads the same GRID the board is drawn from, and also checks the board
// with the word being placed in the still (Ada's draft), as it would be once played.
//
//   node screens/check-words.mjs
//
// Word list: /usr/share/dict/words (Webster's Second, shipped with macOS). Only lowercase
// entries count, so proper names do not pass.

import { readFileSync } from 'node:fs';
import { GRID, COLS, ROWS, DRAFT } from '../web/screens/words.js';

const dict = new Set(readFileSync('/usr/share/dict/words', 'utf8').split('\n').filter((w) => w && w === w.toLowerCase()));

function runs(grid) {
  const out = [];
  const at = (c, r) => grid[`${c},${r}`]?.ch;
  for (let r = 0; r < ROWS; r++) {
    let s = '', start = 0;
    for (let c = 0; c <= COLS; c++) {
      const ch = c < COLS ? at(c, r) : null;
      if (ch) { if (!s) start = c; s += ch; } else { if (s.length > 1) out.push({ word: s, where: `row ${r}, cols ${start}-${c - 1}, across` }); s = ''; }
    }
  }
  for (let c = 0; c < COLS; c++) {
    let s = '', start = 0;
    for (let r = 0; r <= ROWS; r++) {
      const ch = r < ROWS ? at(c, r) : null;
      if (ch) { if (!s) start = r; s += ch; } else { if (s.length > 1) out.push({ word: s, where: `col ${c}, rows ${start}-${r - 1}, down` }); s = ''; }
    }
  }
  return out;
}

const withDraft = { ...GRID };
[...DRAFT.word].forEach((ch, i) => {
  const key = DRAFT.dir === 'a' ? `${DRAFT.col + i},${DRAFT.row}` : `${DRAFT.col},${DRAFT.row + i}`;
  if (withDraft[key] && withDraft[key].ch !== ch) throw new Error(`draft clashes at ${key}`);
  withDraft[key] = { ch };
});

let failed = 0;
for (const [name, grid] of [['board', GRID], [`board with ${DRAFT.word} placed`, withDraft]]) {
  const found = runs(grid);
  console.log(`${name}: ${found.length} runs`);
  for (const { word, where } of found) {
    const ok = dict.has(word.toLowerCase());
    if (!ok) failed++;
    console.log(`  ${ok ? 'ok  ' : 'FAIL'} ${word.padEnd(8)} ${where}`);
  }
}
console.log(failed ? `${failed} run(s) are not words` : 'every run is a word');
process.exit(failed ? 1 : 0);
