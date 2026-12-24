import { CUE } from './cue.js';
import { clamp, smooth, easeOut, prog } from './util.js';
export const INK = '#f3efe6', ACC = '#ff5a1f';
const HEAD = { b1: ['ÇÖZÜNÜRLÜK', 'ipucu_1'], c1: ['HIZ SINIRI', 'ipucu_2'], d1: ['GÖZLEMCİ', 'ipucu_3'], e1: ['KAYNAK KOD', 'ipucu_4'] };
const lines = Object.values(CUE);
const font = (px, w = 500, st = 100, fam = 'Archivo') => `${w} ${px}px ${fam}`;
export function type(c, { px = 40, w = 500, st = 'normal', fam = 'Archivo', ls = 0 } = {}) { c.font = `${w} ${px}px ${fam}, "FreeSerif"`; c.fontStretch = st; c.letterSpacing = ls + 'px'; }

// Altyazı: kelimeler söylendikçe gelir
function caption(c, l, t) {
  const out = 1 - smooth(l.end + .35, l.end + .6, t), nx = lines[lines.indexOf(l) + 1]; if (nx && t > nx.start - .05 && nx.shot === l.shot && !HEAD[nx.id]) return; if (out <= 0) return;
  type(c, { px: 43, w: 540 }); c.textBaseline = 'alphabetic'; const W = l.text.split(' '), n = W.join('').length; let k = 0; const at = W.map((w, i) => { const a = l.words?.length === W.length ? l.start + Math.max(0, l.words[i][1]) : l.start + l.dur * k / n * .92; k += w.length; return a; });
  const sp = 12.5, wd = W.map(w => c.measureText(w).width), wid = r => r.reduce((a, i) => a + wd[i] + sp, -sp), all = W.map((_, i) => i); let rows = [all];
  if (wid(all) > 1120) { let b = 1e9; for (let i = 2; i < W.length - 1; i++) { const A = all.slice(0, i), B = all.slice(i), m = Math.max(wid(A), wid(B)) - (/[,.]$/.test(W[i - 1]) ? 140 : 0); if (m < b) { b = m; rows = [A, B]; } } }
  rows.forEach((r, j) => { let q = 960 - r.reduce((a, i) => a + wd[i] + sp, -sp) / 2; const y = 984 - (rows.length - 1 - j) * 56; for (const i of r) { const a = easeOut(prog(at[i] - .06, at[i] + .2, t)) * out; if (a > 0) { c.globalAlpha = a; c.shadowColor = 'rgba(0,0,0,.75)'; c.shadowBlur = 16 * c.getTransform().a; c.fillStyle = INK; c.fillText(W[i], q, y + (1 - a) * 6 * out); c.shadowBlur = 0; } q += wd[i] + sp; } }); c.globalAlpha = 1;
}
// Seçim kutusu: filmdeki "bu bir nesne" işareti
export function selection(c, x, y, w, h, label, p = 1, col = ACC, lw = 3) {
  if (p <= 0) return; c.save(); c.strokeStyle = c.fillStyle = col; c.lineWidth = lw; const P = 2 * (w + h), L = P * easeOut(p, 4); c.setLineDash([L, P]); c.strokeRect(x, y, w, h); c.setLineDash([]);
  const s = Math.min(5.5 + lw * .5, w * .07 + 1.6), k = easeOut(prog(.35, 1, p)); for (const [a, b] of [[0, 0], [.5, 0], [1, 0], [0, .5], [1, .5], [0, 1], [.5, 1], [1, 1]]) { c.fillStyle = '#120703'; c.fillRect(x + a * w - s * k, y + b * h - s * k, 2 * s * k, 2 * s * k); c.strokeRect(x + a * w - s * k, y + b * h - s * k, 2 * s * k, 2 * s * k); }
  if (label && p > .5) { type(c, { px: 25, w: 600, fam: 'Mono' }); const m = c.measureText(label).width; c.globalAlpha *= prog(.5, .7, p); c.fillStyle = col; c.fillRect(x - lw / 2, y - 45, m + 26, 38); c.fillStyle = '#160803'; c.textAlign = 'left'; c.textBaseline = 'middle'; c.fillText(label, x + 12, y - 25); } c.restore();
}
function heading(c, l, t) {
  const [txt, lab] = HEAD[l.id], a = l.start - .1, z = l.end + .55; if (t < a || t > z + .35) return; const out = 1 - smooth(z, z + .3, t);
  type(c, { px: 176, w: 760, st: 'expanded', ls: -2 }); const w = [...txt].reduce((a, ch) => a + c.measureText(ch).width, 0), x = 960 - w / 2, y = 590; c.textBaseline = 'alphabetic'; c.globalAlpha = out; let q = x; c.fillStyle = INK; c.shadowColor = 'rgba(0,0,0,.55)'; c.shadowBlur = 40 * c.getTransform().a;
  [...txt].forEach((ch, i) => { const cw = c.measureText(ch).width, s = a + .12 + i * .035; if (t >= s) { c.globalAlpha = out * clamp((t - s) / .06); c.fillText(ch, q, y); } q += cw; }); c.shadowBlur = 0; c.globalAlpha = out; selection(c, x - 38, y - 172, w + 74, 212, lab, prog(a, a + .75, t)); c.globalAlpha = 1;
}
export function overlay(c, t, shot) {
  c.textAlign = 'left'; c.fontKerning = 'normal'; shot.draw?.(c, t); c.globalAlpha = 1; c.textAlign = 'left'; if (shot.noCaption?.(t)) return;
  for (const l of lines) if (t >= l.start - .15 && t < l.end + 1) HEAD[l.id] ? heading(c, l, t) : caption(c, l, t);
}
