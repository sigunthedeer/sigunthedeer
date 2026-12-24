import * as THREE from 'three';
import { NOISE } from '../glsl.js';
import { rng } from '../util.js';
export const V = (x, y, z) => new THREE.Vector3(x, y, z);
export const sm = (o) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, ...o, vertexShader: `${o.noise ? NOISE : ''}\n${o.vertexShader}`, fragmentShader: `precision highp float; precision highp sampler2D;\n${o.noise ? NOISE : ''}\n${o.fragmentShader}` });
export const ADD = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending };
// Yıldızlar: gerçek dağılıma benzer parlaklık yasası + samanyolu bandı
export function stars(n = 5000, R = 5000, seed = 2, gain = 1) {
  const r = rng(seed), P = [], C = []; for (let i = 0; i < n; i++) { let v; do { v = V(r() * 2 - 1, r() * 2 - 1, r() * 2 - 1); } while (v.length() > 1 || v.length() < .1); v.normalize(); if (i % 5 < 2) { v.y *= .18; v.applyAxisAngle(V(.3, 0, 1).normalize(), .6).normalize(); } v.multiplyScalar(R); P.push(v.x, v.y, v.z); const m = gain * .22 * Math.pow(r() + .02, -.75), t = r(); C.push(m * (.75 + .5 * t), m * .92, m * (1.25 - .5 * t)); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('aC', new THREE.Float32BufferAttribute(C, 3));
  const p = new THREE.Points(g, sm({ ...ADD, vertexShader: 'in vec3 aC; out vec3 c; void main(){ c=aC; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); gl_PointSize=2.6; }', fragmentShader: 'in vec3 c; out vec4 o; void main(){ vec2 q=gl_PointCoord*2.-1.; o=vec4(c*exp(-dot(q,q)*2.6),1.); }' })); p.frustumCulled = false; return p;
}
export function points(P, attrs, o) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(P), 3)); for (const k in attrs) g.setAttribute(k, new THREE.BufferAttribute(new Float32Array(attrs[k][0]), attrs[k][1])); const p = new THREE.Points(g, sm({ ...ADD, ...o })); p.frustumCulled = false; return p; }
export const keyed = (K, t) => { if (t <= K[0][0]) return K[0][1]; for (let i = 1; i < K.length; i++) if (t < K[i][0]) { const [a, va] = K[i - 1], [b, vb] = K[i], h = b - a, sl = (vb - va) / h, m = j => { if (j <= 0 || j >= K.length - 1) return 0; const s0 = (K[j][1] - K[j - 1][1]) / (K[j][0] - K[j - 1][0]), s1 = (K[j + 1][1] - K[j][1]) / (K[j + 1][0] - K[j][0]); return s0 * s1 <= 0 ? 0 : 2 * s0 * s1 / (s0 + s1); }, u = (t - a) / h, m0 = m(i - 1), m1 = m(i); return va * (1 + 2 * u) * (1 - u) ** 2 + m0 * h * u * (1 - u) ** 2 + vb * u * u * (3 - 2 * u) + m1 * h * u * u * (u - 1); } return K.at(-1)[1]; };
export const sup = n => String(n).replace(/[-0-9]/g, c => ({ '-': '⁻', 0: '⁰', 1: '¹', 2: '²', 3: '³', 4: '⁴', 5: '⁵', 6: '⁶', 7: '⁷', 8: '⁸', 9: '⁹' })[c]);
