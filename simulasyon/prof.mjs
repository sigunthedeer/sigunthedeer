import { start } from './server.mjs';
const id = process.argv[2], t = +process.argv[3] || 0, scale = +process.argv[4] || 1;
const S = await start(async () => {}); const W = 1920 * scale | 0, H = 1080 * scale | 0;
await S.pg.evaluate(([w, h]) => film.init(w, h), [W, H]);
const r = await S.pg.evaluate(async ([id, t]) => { const s = await film.load(id), e = film.eng, g = e.renderer.getContext(), px = new Uint16Array(4), out = {}; e.setScale(s.scale || 1); s.begin?.(t, e); s.update(t, 0, 1);
  const run = () => { const T = performance.now(); s.update(t, 0, 1); e.sub(s, s.camera, 0, 1); const b = new Uint16Array(4); e.renderer.readRenderTargetPixels(e.scene, 0, 0, 1, 1, b); return performance.now() - T; };
  run(); out.all = Math.min(run(), run()); const P = []; s.scene.traverse(o => { if (o.isMesh || o.isPoints || o.isLine) P.push(o); }); const vis = P.map(o => o.visible);
  for (let i = 0; i < P.length; i++) { if (!vis[i]) continue; P.forEach(o => o.visible = false); P[i].visible = true; const n = (P[i].geometry.instanceCount !== Infinity && P[i].geometry.instanceCount) || P[i].count || 1; out[i + ':' + (P[i].name || P[i].geometry.type) + ' x' + n + ' v' + P[i].geometry.attributes.position.count] = Math.min(run(), run()); } P.forEach(o => o.visible = false); out.none = run(); const v = e.renderer.shadowMap.enabled; e.renderer.shadowMap.enabled = false; P.forEach((o, i) => o.visible = vis[i]); return out; }, [id, t]);
for (const k in r) console.log(k.padEnd(60), Math.round(r[k]) + 'ms'); await S.stop();
