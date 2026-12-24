import * as THREE from 'three';
import { coast } from '../coast.js';
let world; export const getWorld = eng => world ||= coast(eng);
export const persp = (fov, near = .05, far = 40000) => new THREE.PerspectiveCamera(fov, 16 / 9, near, far);
// Paylaşılan dünyayı bilinen bir başlangıç durumuna getirir
export function reset(W) {
  const s = W.sys; s.uMoonOn.value = 1; s.uSkyOn.value = 1; s.uFogOn.value = 1; s.uWire.value = 0; s.uVoid.value = 0; s.uConeOn.value = 0; s.uCell.value = .5; s.uDry.value = 0; s.uDip.value = 1;
  W.seaU.uFlat.value = 0; W.seaU.uSeaOn.value = 1; W.seaU.uWire.value = 0; W.skyU.uMoonFlat.value = 0; W.windU.uWind.value = 1; W.moon.intensity = 2.6; W.scene.environmentIntensity = 1;
  for (const k in W.parts) W.parts[k].visible = true; W.tree.visible = true; W.man.group.visible = true; W.man.group.rotation.y = 0; W.man.head.rotation.set(0, 0, 0); W.man.headU.uBlank.value = 0; W.behind && (W.behind.visible = false); W.fill && (W.fill.intensity = 0); W.extra?.forEach(o => o.visible = false);
}
