// Yerel sunucu + sayfa açıcı. Kareler HTTP ile ham RGBA olarak gelir.
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os'; import { fileURLToPath } from 'node:url'; import { createRequire } from 'node:module'; import { execSync } from 'node:child_process';
import * as esbuild from 'esbuild';
export const ROOT = path.dirname(fileURLToPath(import.meta.url)), OUT = process.env.KANIT_OUT || path.join(ROOT, 'cikti'), CACHE = path.join(OUT, 'onbellek');
fs.mkdirSync(CACHE, { recursive: true });
let pw; try { pw = createRequire(import.meta.url)('playwright'); } catch { pw = createRequire(path.join(execSync('npm root -g').toString().trim(), 'x.js'))('playwright'); }
export async function start(onFrame) {
  const js = (await esbuild.build({ entryPoints: [path.join(ROOT, 'src/main.js')], bundle: true, format: 'esm', write: false, minify: false, loader: { '.json': 'json' } })).outputFiles[0].text;
  const f = n => path.join(ROOT, 'node_modules', n);
  const font = (fam, file, r, w, extra = '') => `@font-face{font-family:'${fam}';src:url(/nm/${file}) format('woff2');font-weight:${w};${extra}unicode-range:${r}}`;
  const LAT = 'U+0000-00FF,U+0131,U+2000-206F,U+2190-21FF,U+2212,U+2215', EXT = 'U+0100-0130,U+0132-02FF,U+1E00-1EFF,U+20A0-20CF';
  const A = '@fontsource-variable/archivo/files/archivo-', J = '@fontsource-variable/jetbrains-mono/files/jetbrains-mono-';
  const html = `<!doctype html><meta charset=utf8><style>${font('Archivo', A + 'latin-standard-normal.woff2', LAT, '100 900', 'font-stretch:62% 125%;')}${font('Archivo', A + 'latin-ext-standard-normal.woff2', EXT, '100 900', 'font-stretch:62% 125%;')}${font('Mono', J + 'latin-wght-normal.woff2', LAT, '100 800')}${font('Mono', J + 'latin-ext-wght-normal.woff2', EXT, '100 800')}</style><script type=module src=/main.js></script>`;
  const srv = http.createServer(async (q, s) => {
    const u = decodeURIComponent(q.url.split('?')[0]); const body = async () => { const b = []; for await (const c of q) b.push(c); return Buffer.concat(b); };
    if (u === '/') return s.setHeader('content-type', 'text/html'), s.end(html);
    if (u === '/main.js') return s.setHeader('content-type', 'text/javascript'), s.end(js);
    if (u.startsWith('/nm/')) return fs.createReadStream(f(path.normalize(u.slice(4)).replace(/^(\.\.[/\\])+/, ''))).on('error', () => { s.statusCode = 404; s.end(); }).pipe(s);
    if (u.startsWith('/cache/')) { const p = path.join(CACHE, path.basename(u)); if (q.method === 'POST') { const t = p + '.' + process.pid; fs.writeFileSync(t, await body()); fs.renameSync(t, p); return s.end('ok'); } if (!fs.existsSync(p)) { s.statusCode = 404; return s.end(); } return fs.createReadStream(p).pipe(s); }
    if (u === '/frame') { await onFrame(await body(), Object.fromEntries(new URL(q.url, 'http://x').searchParams)); return s.end('ok'); }
    s.statusCode = 404; s.end();
  }); await new Promise(r => srv.listen(0, '127.0.0.1', r)); const port = srv.address().port;
  const br = await pw.chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-gpu-watchdog', '--js-flags=--max-old-space-size=6000'] });
  const pg = await br.newPage(); pg.setDefaultTimeout(0); const errs = []; const seen = new Set(); pg.on('console', m => { let t = m.text(); if (t.includes('Shader Error')) { const L = t.split('\n'), e = L.filter(x => /ERROR:/.test(x)), n = e.map(x => +(/ERROR: \d+:(\d+)/.exec(x)?.[1] || 0)); t = 'SHADER ' + (/Material Name: *(.*)/.exec(t)?.[1] || '') + (/Material Type: *(.*)/.exec(t)?.[1] || '') + '\n' + e.join('\n') + '\n' + L.filter(x => n.some(k => new RegExp('^>? *' + k + ':').test(x))).map(x => x.slice(0, 900)).join('\n'); } if (seen.has(t)) return; seen.add(t); if (m.type() === 'error' || m.type() === 'warning' ? !/404|GPU stall|CONTEXT_LOST/.test(t) : true) { console.log('[sayfa]', t.slice(0, 1800)); if (m.type() === 'error') errs.push(t); } }); pg.on('pageerror', e => { console.log('[hata]', e.stack || e.message); errs.push(e.message); });
  await pg.goto(`http://127.0.0.1:${port}/`); await pg.waitForFunction('window.ready || window.failed');
  return { pg, errs, stop: async () => { await br.close(); srv.close(); } };
}
