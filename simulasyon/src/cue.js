// Zaman çizelgesi: her çekim, seslendirme satırları ve aralarındaki boşluklardan (sn) kurulur.
import SURE from '../ses/sureler.json' with { type: 'json' };
export const PLAN = [
  ['sahil', [3.4, 'a1', .8, 'a2a', .35, 'a2b', .35, 'a2c', .8, 'a3', .9]],
  ['baslik', [.5, 'a4', .6, 'a5', 4.2]],
  ['piksel', [.7, 'b1', .7, 'b2', 2.2]],
  ['planck', [.5, 'b3', 8.2, 'b4', .45, 'b5', 1.5]],
  ['gunes', [.6, 'c1', .7, 'c2', .9, 'c3', 1.6, 'c4', 2.4]],
  ['koni', [.5, 'd1', .6, 'd2', 1.0, 'd3', .8, 'd4', 3.2]],
  ['yarik', [.4, 'd5', .7, 'd6', 1.9, 'd7', .8, 'd8', 1.3, 'd9', 1.5]],
  ['dag', [.5, 'e1', .7, 'e2', 3.2]],
  ['tisort', [.4, 'e3', .5, 'e4', 2.8]],
  ['kup', [.5, 'f1', .6, 'f2', .3, 'f3', 1.3, 'f4', .8, 'f5', 1.0, 'f6', 2.0]],
  ['soyma', [.9, 'g1', 1.2, 'g2', 1.9, 'g3', 1.9, 'g4', 1.9, 'g5', 1.3, 'g6', 2.0, 'g7', .8, 'g8', 2.2]],
  ['oda', [1.0, 'h1', 1.0, 'h2', .4, 'h3', 1.1, 'h4', .8, 'h5', 3.6, 'h6', 1.9]],
  ['son', [8.5]],
];
export const CUE = {}, SPAN = {};
let t = 0; for (const [id, seq] of PLAN) { const s = t; for (const x of seq) if (typeof x === 'number') t += x; else { CUE[x] = { id: x, ...SURE[x], start: t, end: t + SURE[x].dur, shot: id }; t = CUE[x].end; } t = Math.round(t * 24) / 24; SPAN[id] = { start: s, end: t }; }
export const TOTAL = t;
export const at = id => CUE[id].start, fin = id => CUE[id].end;
