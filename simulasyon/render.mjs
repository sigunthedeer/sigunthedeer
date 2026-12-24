// Film render'ı: çekimleri parçalara böler, birkaç Chromium işçisiyle çizer, kaldığı yerden devam eder.
// node render.mjs --dir final --w 1920 --samples 9 --workers 4 [--step 1] [--shots a,b]
import { start, OUT } from './server.mjs'; import { spawn, fork } from 'node:child_process'; import fs from 'node:fs'; import path from 'node:path';
const a = process.argv.slice(2), g = (k, d) => { const i = a.indexOf('--' + k); return i < 0 ? d : a[i + 1]; };
const dir = path.join(OUT, g('dir', 'onizleme')), W = +g('w', 480), H = Math.round(W * 9 / 16 / 2) * 2, N = +g('samples', 2), step = +g('step', 1), CH = +g('chunk', 48), id = g('worker'), only = g('shots')?.split(','), FPS = 24; fs.mkdirSync(dir, { recursive: true });
const jobs = shots => shots.flatMap(s => { const f0 = Math.round(s.start * FPS), f1 = Math.round(s.end * FPS), r = []; for (let f = f0; f < f1; f += CH) r.push({ shot: s.id, a: f, b: Math.min(f + CH, f1), file: path.join(dir, `p-${String(f).padStart(5, '0')}.mp4`) }); return r; }).filter(j => !only || only.includes(j.shot));
if (id === undefined) {
  for (const f of fs.readdirSync(dir)) if (/\.(lock|yarim\.mp4)$/.test(f)) fs.rmSync(path.join(dir, f), { recursive: true });
  const n = +g('workers', 4), t0 = Date.now(); await Promise.all(Array.from({ length: n }, (_, i) => new Promise(r => { let tries = 0; const go = () => { const c = fork(process.argv[1], [...a, '--worker', i]); c.on('exit', k => { if (k === 75) go(); else if (k && tries++ < 6) { console.log(`işçi ${i} düştü (${k}), yeniden`); setTimeout(go, 2000); } else r(); }); }; setTimeout(go, i * 1500); })));
  console.log('bitti', ((Date.now() - t0) / 60000).toFixed(1) + ' dk');
} else {
  let sink; const S = await start(async b => { if (!sink.stdin.write(b)) await new Promise(r => sink.stdin.once('drain', r)); }); const shots = await S.pg.evaluate(([w, h]) => film.init(w, h).then(() => film.shots), [W, H]);
  for (const f of fs.readdirSync(dir)) if (f.endsWith('.lock') && fs.existsSync(path.join(dir, f, id))) fs.rmSync(path.join(dir, f), { recursive: true });   // çöken işçinin yarım işi
  const J = jobs(shots); let cur = null; const free = j => !fs.existsSync(j.file) && !fs.existsSync(j.file + '.lock');
  const T0 = Date.now(); let taze = 0;
  for (;;) { const F = J.filter(free); if (!F.length) break; if (Date.now() - T0 > 20 * 60000) { taze = 75; break; }   // tarayıcı gönderilen kareleri bellekte tutuyor: ara sıra yenile
    const same = F.filter(j => j.shot === cur), left = {}; for (const j of F) left[j.shot] = (left[j.shot] || 0) + 1; const busy = {}; for (const j of J) if (fs.existsSync(j.file + '.lock')) busy[j.shot] = (busy[j.shot] || 0) + 1;
    const best = Object.keys(left).sort((x, y) => left[y] / (1 + (busy[y] || 0)) - left[x] / (1 + (busy[x] || 0)))[0], j = same[0] || F.find(j => j.shot === best); try { fs.mkdirSync(j.file + '.lock'); fs.writeFileSync(j.file + '.lock/' + id, ''); } catch { continue; } if (cur && cur !== j.shot) await S.pg.evaluate(id => film.drop(id), cur); cur = j.shot;
    const tmp = j.file.replace('.mp4', '.yarim.mp4'), t0 = Date.now(); sink = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${W}x${H}`, '-r', String(FPS / step), '-i', '-', '-vf', 'vflip,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', W > 1000 ? '9' : '18', '-threads', '1', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', tmp], { stdio: ['pipe', 'inherit', 'inherit'] }); const done = new Promise((r, x) => sink.on('exit', c => c ? x(new Error('ffmpeg ' + c)) : r()));
    let ms = 0, n = 0; for (let f = j.a; f < j.b; f++) if (f % step === 0) { ms += await S.pg.evaluate(([t, o]) => film.frame(t, o), [(f + .5) / FPS, { i: f, samples: N, shot: j.shot }]); n++; } sink.stdin.end(); await done; fs.renameSync(tmp, j.file); fs.rmSync(j.file + '.lock', { recursive: true });
    console.log(`${new Date().toISOString().slice(11, 19)} [${id}] ${j.shot} ${j.a}-${j.b} ${n} kare ${((Date.now() - t0) / 1000 / n).toFixed(2)} sn/kare, kalan ${J.filter(j => !fs.existsSync(j.file)).length}`); if (S.errs.length) { console.log('HATA', S.errs.slice(0, 2)); S.errs.length = 0; } }
  await S.stop(); process.exit(taze);
}
