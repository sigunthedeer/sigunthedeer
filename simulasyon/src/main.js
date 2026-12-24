import { Engine } from './engine.js';
import { SHOTS, FPS } from './film.js';
import { overlay } from './overlay.js';
const live = {};
window.film = {
  shots: SHOTS.map(({ id, start, end }) => ({ id, start, end })), fps: FPS,
  async init(w, h) { await Promise.all(['300 20px Archivo', '500 20px Archivo', '700 20px Archivo', '400 20px Mono', '600 20px Mono'].map(f => document.fonts.load(f, 'aşğıİçö'))); this.eng = new Engine(w, h); this.eng.overlay = overlay; },
  at(t) { return SHOTS.find(s => t >= s.start && t < s.end) || SHOTS.at(-1); },
  async load(id) { if (!live[id]) { const s = SHOTS.find(s => s.id === id); const t0 = performance.now(); live[id] = Object.assign(await s.make(this.eng, s), { def: s }); console.log('yüklendi', id, Math.round(performance.now() - t0) + 'ms'); } return live[id]; },
  drop(id) { delete live[id]; },
  // t: film zamanı (sn)
  async frame(t, o = {}) { const s = o.shot ? SHOTS.find(s => s.id === o.shot) : this.at(t), shot = await this.load(s.id); shot.film = t; const t0 = performance.now(); const b = this.eng.frame(shot, t, { samples: 8, fps: FPS, ...o }); const ms = performance.now() - t0; await fetch(`/frame?i=${o.i ?? 0}&ms=${Math.round(ms)}`, { method: 'POST', body: b }); return ms; },
};
window.ready = true;
