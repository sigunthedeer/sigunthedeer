import * as THREE from 'three';
import { persp } from './dunya.js';
import { easeOut, prog, smooth } from '../util.js';
import { SPAN, TOTAL } from '../cue.js';
import { type, INK, ACC, selection } from '../overlay.js';
import SAYI from '../sayilar.json' with { type: 'json' };
export default { son: async () => {
  const S = SPAN.son, scene = new THREE.Scene(), cam = persp(30), R = [['kamera', '0'], ['oyuncu', '0'], ['ses kaydı', '0'], ['hazır 3B model', '0'], ['satır kod', SAYI.satir.toLocaleString('tr-TR')], ['kare', Math.round(TOTAL * 24).toLocaleString('tr-TR')]];
  return { scene, camera: cam, sampleScale: .1, post: t => ({ exposure: 1, bloom: 0, halation: 0, vignette: 0, grain: .02, fade: 0, overlayMix: 1 - smooth(S.end - .9, S.end - .15, t) }), update() {},
    draw(c, t) { const s = t - S.start; c.textBaseline = 'alphabetic';
      const A = 1 - smooth(4.0, 4.4, s); if (A > 0) R.forEach(([k, v], i) => { const a = .45 + i * .2, p = prog(a, a + .12, s); if (!p) return; const y = 322 + i * 88; c.globalAlpha = A * p; type(c, { px: 58, w: 420, st: 'normal' }); c.fillStyle = 'rgba(243,239,230,.62)'; c.fillText(k, 560, y); type(c, { px: 58, w: 640, st: 'semi-expanded' }); c.fillStyle = INK; const w = c.measureText(v).width; c.fillText(v, 1360 - w, y); });
      const B = easeOut(prog(4.5, 4.9, s)); if (B > 0) { c.globalAlpha = B; type(c, { px: 58, w: 560 }); c.fillStyle = INK; c.fillText('Bu videoda kanıtlanan tek simülasyon,', 420, 500); c.fillText('videonun kendisi.', 420, 574); }
      const D = easeOut(prog(6.1, 6.5, s)); if (D > 0) { c.globalAlpha = D; type(c, { px: 58, w: 560 }); c.fillStyle = ACC; c.fillText('Gerisi sana kalmış.', 420, 682); } } };
} };
