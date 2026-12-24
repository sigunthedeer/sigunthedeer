import * as THREE from 'three';
import { getWorld, persp, reset } from './dunya.js';
import { V } from './ortak.js';
import { fillLight, voidGrid } from './koni.js';
import { ease, easeIO, easeOut, lerp, prog, smooth } from '../util.js';
import { SPAN, CUE } from '../cue.js';
import { type, INK, ACC, selection } from '../overlay.js';
import WAVE from '../../ses/dalga.json' with { type: 'json' };
export default { soyma: async eng => {
  const W = await getWorld(eng), S = SPAN.soyma, cam = persp(32, .05), grid = voidGrid(W), fill = fillLight(W), key = W.key ||= (() => { const l = new THREE.DirectionalLight(0xffe2c4, 0); W.scene.add(l, l.target); return l; })(); const c0 = V(0, 9.4, 0), s = W.sys;
  const tSea = CUE.g2.start + .34, tMoon = CUE.g3.start + .26, tWind = CUE.g4.start + .44, tFace = CUE.g7.start - .1, cut = (T, a) => T >= a ? 1 : 0;
  const seaWire = { value: 0 }; W.seaU.uWire = seaWire; const treeW = W.tree.material, oth = [W.parts.terrain, W.parts.rocks];
  return { begin: W.begin, scale: .85, scene: W.scene, camera: cam, dof: { aperture: .0035, focus: 3.6 }, post: t => ({ exposure: 1.3, bloom: .08, glitch: [tSea, tMoon, tWind].reduce((a, x) => a + (t >= x - .04 && t < x + .13 ? .5 : 0), 0) }),
    update(T, i = 0, n = 1) { reset(W); const tf = Math.min(T, tWind); W.setTime(tf + 10); W.shadow(c0, i, n); const y = W.ground(0, 0);
      const sea = prog(tSea, tSea + .45, T), sw = smooth(CUE.g2.start - .25, CUE.g2.start + .1, T); seaWire.value = sw; W.seaU.uSeaOn.value = 1 - sea; W.seaU.uFlat.value = smooth(tSea - .1, tSea + .15, T) * .7; W.parts.sea.visible = sea < 1; s.uDry.value = T >= tMoon ? 2 : T >= tSea ? 1 : 0;
      const mw = smooth(CUE.g3.start - .3, CUE.g3.start, T), mo = 1 - smooth(tMoon, tMoon + .12, T); W.skyU.uMoonFlat.value = mw; s.uMoonOn.value = mo; s.uSkyOn.value = mo; s.uVoid.value = 1 - mo; W.moon.intensity = 2.6 * mo;
      grid.visible = sea > 0; const gu = grid.material.uniforms; const down = T < tWind + .5; grid.position.y = down ? -7.2 : y; gu.a.value = down ? 1.7 * sea : 1.9 * easeOut(prog(tWind + .5, tWind + 1.2, T)); gu.R.value = down ? 190 : 34;
      const w4 = smooth(CUE.g4.start - .35, CUE.g4.start, T); s.uWire.value = 0; W.windU.uWind.value = 1; const gone = T > tWind + .42; for (const o of oth) o.visible = !gone; W.parts.grass.visible = T < tWind + .12; W.tree.visible = T < tWind + .26;
      const lit = smooth(tMoon + .05, tMoon + .5, T); W.scene.environmentIntensity = lerp(1, 1.5, lit);
      // yüzüne dolan kamera
      const orb = easeIO(prog(CUE.g6.start - .5, CUE.g7.start + .25, T), 2.2), a = lerp(.30, -Math.PI * .985, orb) , pre = ease(prog(S.start, CUE.g5.end, T)), push = ease(prog(CUE.g7.start, S.end, T)), d = lerp(lerp(3.7, 3.15, pre), lerp(1.75, 1.22, push), orb), hy = lerp(1.62, 1.665, orb); cam.position.set(Math.sin(a) * d, y + lerp(1.42, 1.66, orb), Math.cos(a) * d); cam.lookAt(lerp(.62, 0, orb), y + lerp(1.6, 1.655, orb), lerp(-.6, 0, orb)); this.dof.focus = d - .06 * orb; this.dof.aperture = lerp(.0035, .006, orb); this.dof.focus = Math.max(.5, d - .1 * orb);
      const right = V(Math.cos(a), 0, -Math.sin(a)); fill.intensity = 1.7 * lit; fill.position.copy(cam.position).addScaledVector(right, 1.6).add(V(0, 1.4, 0)); fill.target.position.set(0, y + 1.4, 0); key.intensity = 5.5 * lit; key.position.set(-2.6, y + 3.4, lerp(-3.0, -2.2, orb)); key.target.position.set(0, y + 1.4, 0); fill.target.updateMatrixWorld(); key.target.updateMatrixWorld();
      W.man.head.rotation.y = -.10 * (1 - orb); W.man.headU.uBlank.value = T < tFace ? 0 : (T < tFace + .3 ? (Math.sin((T - tFace) * 90) > 0 ? 1 : 0) : 1); },
    draw(c, t) { const g = CUE.g5, a = smooth(g.start - .5, g.start - .15, t) * (1 - smooth(g.end + .3, g.end + .7, t)); if (a > 0) { const w = WAVE.g5, x0 = 1130, W1 = 640, y = 640, p = prog(g.start, g.end, t), n = w.length / 2; c.globalAlpha = a; c.lineWidth = 3.2; for (let i = 0; i < n; i++) { const X = x0 + i / n * W1; c.strokeStyle = i / n < p ? ACC : 'rgba(243,239,230,.5)'; c.beginPath(); c.moveTo(X, y - Math.max(1.5, w[i * 2 + 1] * 150)); c.lineTo(X, y - Math.min(-1.5, w[i * 2] * 150)); c.stroke(); } type(c, { px: 28, w: 520, fam: 'Mono' }); c.fillStyle = INK; c.textBaseline = 'alphabetic'; c.fillText('anlatıcı = seslendir(metin)', x0, y + 158); }
      const f = tFace + .35, y = W.ground(0, 0); if (t > f) { const v = V(0, y + 1.685, -.09).project(cam), q = V(0, y + 1.685 + .165, -.09).project(cam), X = (v.x * .5 + .5) * 1920, Y = (.5 - v.y * .5) * 1080, h = (q.y - v.y) * 540; selection(c, X - h * .72, Y - h * .92, h * 1.44, h * 1.92, 'HATA: yuz.png bulunamadı', prog(f, f + .6, t)); } } };
} };
