import * as THREE from 'three';
import { getWorld, persp, reset } from './dunya.js';
import { ease, lerp, prog, smooth, easeOut } from '../util.js';
import { SPAN, CUE } from '../cue.js';
const c0 = new THREE.Vector3(0, 9.6, 0);
export function titlePlane() {
  const c = document.createElement('canvas'); c.width = 4096; c.height = 1024; const x = c.getContext('2d'); x.font = '800 900px Archivo'; x.fontStretch = 'expanded'; x.letterSpacing = '60px'; x.fillStyle = '#fff'; x.textBaseline = 'alphabetic'; x.textAlign = 'center'; const m = x.measureText('KANIT'); const k = Math.min(1, 4000 / m.width); x.setTransform(k, 0, 0, k, 2048, 900); x.fillText('KANIT', 30, 0);
  const t = new THREE.CanvasTexture(c); t.anisotropy = 8; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter;
  const u = { t: { value: t }, a: { value: 0 }, T: { value: 0 } };
  const mk = refl => new THREE.Mesh(new THREE.PlaneGeometry(4, 1, 1, 1), new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: u, transparent: true, depthWrite: false, vertexShader: 'out vec2 v; void main(){ v=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: `precision highp float; in vec2 v; out vec4 o; uniform sampler2D t; uniform float a,T; void main(){ vec2 q=v; ${refl ? 'q.y=1.-q.y; float d=1.-v.y; q.x+=.004*sin(v.y*230.-T*3.)*(.3+d)+.003*sin(v.y*97.+T*2.); ' : ''} float m=texture(t,q).a; float s=${refl ? '.16*(1.-d)*(.5+.5*sin(v.y*190.-T*2.6+v.x*9.))' : 'mix(.82,1.08,v.y)'}; o=vec4(vec3(1.02,.95,.86)*s*1.05, m*a); ${refl ? 'o=vec4(vec3(1.,.9,.8)*.5,m*a*s*2.2);' : ''} }` }));
  const g = new THREE.Group(), A = mk(false), B = mk(true); A.scale.setScalar(1); B.position.y = -1 + .245; A.renderOrder = 20; B.renderOrder = 20; g.add(A, B); return { g, u };
}
export default {
  sahil: async eng => { const W = await getWorld(eng), cam = persp(32), S = SPAN.sahil; return { begin: W.begin, scale: .75, scene: W.scene, camera: cam, dof: { aperture: .005, focus: 7.6 }, post: t => ({ fade: 1 - smooth(0, 2.6, t) }),
    update(T, i = 0, n = 1) { const t = T - S.start; reset(W); W.setTime(T + 10); W.shadow(c0, i, n); const y = W.ground(0, 0), k = t / (S.end - S.start); cam.fov = 32; cam.position.set(lerp(1.35, .62, k), y + lerp(.72, 1.22, ease(k)), lerp(10.2, 7.4, k)); cam.lookAt(lerp(2.2, 1.35, k), y + lerp(2.35, 2.1, k), -4); W.man.head.rotation.y = -.12 + .1 * Math.sin(t * .5); W.man.head.rotation.x = .03 * Math.sin(t * .8); } }; },
  baslik: async eng => { const W = await getWorld(eng), cam = persp(30), S = SPAN.baslik, ti = titlePlane(); ti.g.visible = false; W.scene.add(ti.g); (W.extra ||= []).push(ti.g); const t0 = CUE.a5.end + .25;
    return { begin: W.begin, scale: .75, scene: W.scene, camera: cam, dof: { aperture: .004, focus: 5 }, post: t => ({ fade: smooth(S.end - .5, S.end - .05, t) }),
      update(T, i = 0, n = 1) { const t = T - S.start; reset(W); W.setTime(T + 10); W.shadow(c0, i, n); const y = W.ground(0, 0), k = t / (S.end - S.start); cam.position.set(lerp(.55, .8, k), y + lerp(1.12, 1.05, k), lerp(4.3, 5.2, k)); cam.lookAt(lerp(2.0, 1.95, k), y + 1.62, -4);
        ti.g.visible = T > t0; const a = easeOut(prog(t0, t0 + .9, T)); ti.u.a.value = a; ti.u.T.value = T; const D = 900, w = 134; ti.g.scale.set(w, w, 1); ti.g.position.set(238, w * .379, -D); ti.g.rotation.y = -.26; } }; },
};
