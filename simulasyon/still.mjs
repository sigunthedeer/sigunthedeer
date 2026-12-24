// node still.mjs "0,3.5,7" [--s 8] [--scale .5] [--shot id] [--out önek]
import { start, OUT } from './server.mjs'; import { spawnSync } from 'node:child_process'; import fs from 'node:fs';
const a = process.argv.slice(2), g = (k, d) => { const i = a.indexOf('--' + k); return i < 0 ? d : a[i + 1]; };
const scale = +g('scale', .5), W = Math.round(1920 * scale), H = Math.round(1080 * scale), pre = g('out', OUT + '/deneme'), files = []; const ts = a[0].split(',').map(Number);
const S = await start(async (b, q) => { const f = `${pre}-${ts[q.i].toFixed(2)}.png`; const r = spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${W}x${H}`, '-i', '-', '-vf', 'vflip', '-frames:v', '1', f], { input: b, maxBuffer: 1e9 }); if (r.status) console.log(r.stderr.toString()); files.push(f); console.log(f, q.ms + 'ms'); });
await S.pg.evaluate(([w, h]) => film.init(w, h), [W, H]);
for (let i = 0; i < ts.length; i++) await S.pg.evaluate(([t, o]) => film.frame(t, o), [ts[i], { i, samples: +g('s', 8), shot: g('shot') }]);
if (g('sheet')) { const n = +g('sheet'); spawnSync('ffmpeg', ['-y', '-loglevel', 'error', ...files.flatMap(f => ['-i', f]), '-filter_complex', `${files.map((_, i) => `[${i}]`).join('')}xstack=inputs=${files.length}:layout=${files.map((_, i) => `${Array(i % n).fill('w0').join('+') || 0}_${Array(Math.floor(i / n)).fill('h0').join('+') || 0}`).join('|')}`, `${pre}-sheet.png`]); console.log(`${pre}-sheet.png`); }
await S.stop();
