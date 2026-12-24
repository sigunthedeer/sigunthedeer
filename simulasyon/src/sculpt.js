// İşaretli uzaklık fonksiyonlarıyla heykel: hiçbir hazır model yok.
import * as THREE from 'three';
import { smooth, noise, cached, clamp, lerp } from './util.js';
const { sqrt, abs, max, min, hypot, sin, cos, atan2 } = Math;
export const smin = (a, b, k) => { const h = max(k - abs(a - b), 0) / k; return min(a, b) - h * h * k * .25; };
export const smax = (a, b, k) => -smin(-a, -b, k);
export const cap = (x, y, z, a, b, ra, rb) => { const bx = b[0] - a[0], by = b[1] - a[1], bz = b[2] - a[2], px = x - a[0], py = y - a[1], pz = z - a[2]; const h = clamp((px * bx + py * by + pz * bz) / (bx * bx + by * by + bz * bz)); return hypot(px - bx * h, py - by * h, pz - bz * h) - lerp(ra, rb, h); };
export const ell = (x, y, z, c, r) => { const X = x - c[0], Y = y - c[1], Z = z - c[2], k0 = hypot(X / r[0], Y / r[1], Z / r[2]), k1 = hypot(X / (r[0] * r[0]), Y / (r[1] * r[1]), Z / (r[2] * r[2])); return k1 < 1e-9 ? -min(...r) : k0 * (k0 - 1) / k1; };
export const rbox = (x, y, z, c, b, r) => { const X = abs(x - c[0]) - b[0] + r, Y = abs(y - c[1]) - b[1] + r, Z = abs(z - c[2]) - b[2] + r; return hypot(max(X, 0), max(Y, 0), max(Z, 0)) + min(max(X, Y, Z), 0) - r; };

// Naive surface nets + SDF gradyanından normal
export function mesh(sdf, lo, hi, s, colorOf) {
  const nx = Math.ceil((hi[0] - lo[0]) / s) + 1, ny = Math.ceil((hi[1] - lo[1]) / s) + 1, nz = Math.ceil((hi[2] - lo[2]) / s) + 1;
  const V = new Float32Array(nx * ny * nz), id = (i, j, k) => i + nx * (j + ny * k);
  // Kaba ızgara ile boş bölgeleri atla
  const B = 6, skip = B * s * 1.9;
  for (let K = 0; K < nz; K += B) for (let J = 0; J < ny; J += B) for (let I = 0; I < nx; I += B) {
    const c = sdf(lo[0] + (I + B / 2) * s, lo[1] + (J + B / 2) * s, lo[2] + (K + B / 2) * s), far = abs(c) > skip;
    for (let k = K; k < min(K + B, nz); k++) for (let j = J; j < min(J + B, ny); j++) for (let i = I; i < min(I + B, nx); i++) V[id(i, j, k)] = far ? c : sdf(lo[0] + i * s, lo[1] + j * s, lo[2] + k * s);
  }
  const vi = new Int32Array(nx * ny * nz).fill(-1), P = [], F = [], O = [[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [0, 0, 1], [1, 0, 1], [0, 1, 1], [1, 1, 1]], E = [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]];
  for (let k = 0; k < nz - 1; k++) for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
    const v = O.map(o => V[id(i + o[0], j + o[1], k + o[2])]); let m = 0; for (let a = 0; a < 8; a++) if (v[a] < 0) m |= 1 << a; if (m === 0 || m === 255) continue;
    let x = 0, y = 0, z = 0, c = 0; for (const [a, b] of E) if ((v[a] < 0) !== (v[b] < 0)) { const t = v[a] / (v[a] - v[b]); x += lerp(O[a][0], O[b][0], t); y += lerp(O[a][1], O[b][1], t); z += lerp(O[a][2], O[b][2], t); c++; }
    vi[id(i, j, k)] = P.length / 3; P.push(lo[0] + (i + x / c) * s, lo[1] + (j + y / c) * s, lo[2] + (k + z / c) * s);
  }
  const quad = (a, b, c, d, f) => { if (min(a, b, c, d) < 0) return; f ? F.push(a, b, c, a, c, d) : F.push(a, c, b, a, d, c); };
  for (let k = 1; k < nz - 1; k++) for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) {
    const a = V[id(i, j, k)] < 0;
    if (a !== V[id(i + 1, j, k)] < 0) quad(vi[id(i, j - 1, k - 1)], vi[id(i, j, k - 1)], vi[id(i, j, k)], vi[id(i, j - 1, k)], a);
    if (a !== V[id(i, j + 1, k)] < 0) quad(vi[id(i - 1, j, k - 1)], vi[id(i - 1, j, k)], vi[id(i, j, k)], vi[id(i, j, k - 1)], a);
    if (a !== V[id(i, j, k + 1)] < 0) quad(vi[id(i - 1, j - 1, k)], vi[id(i, j - 1, k)], vi[id(i, j, k)], vi[id(i - 1, j, k)], a);
  }
  const N = new Float32Array(P.length), C = new Float32Array(P.length), e = s * .6;
  for (let i = 0; i < P.length; i += 3) {
    const x = P[i], y = P[i + 1], z = P[i + 2], X = sdf(x + e, y, z) - sdf(x - e, y, z), Y = sdf(x, y + e, z) - sdf(x, y - e, z), Z = sdf(x, y, z + e) - sdf(x, y, z - e), l = hypot(X, Y, Z) || 1; N[i] = X / l; N[i + 1] = Y / l; N[i + 2] = Z / l;
    const c = colorOf(x, y, z); C[i] = c[0]; C[i + 1] = c[1]; C[i + 2] = c[2];
  }
  return { p: new Float32Array(P), n: N, c: C, f: new Uint32Array(F) };
}
export function toGeometry(m) {
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(m.p, 3)); g.setAttribute('normal', new THREE.BufferAttribute(m.n, 3)); g.setAttribute('color', new THREE.BufferAttribute(m.c, 3)); g.setAttribute('rest', new THREE.BufferAttribute(m.p.slice(), 3)); g.setIndex(new THREE.BufferAttribute(m.f, 1)); return g;
}
const table = (T, y, k) => { if (y <= T[0][0]) return T[0][k]; for (let i = 1; i < T.length; i++) if (y < T[i][0]) { const t = (y - T[i - 1][0]) / (T[i][0] - T[i - 1][0]), u = t * t * (3 - 2 * t); return lerp(T[i - 1][k], T[i][k], u); } return T.at(-1)[k]; };

// ---- Paltolu adam, ayakta. -Z yönüne bakar, eller cepte.
const COAT = [[.48, .265, .205, .012], [.75, .232, .172, .008], [1.03, .186, .132, 0], [1.24, .214, .142, .004], [1.38, .212, .128, .01], [1.46, .15, .1, .014], [1.52, .075, .072, .012]];
const PAL = { coat: [.040, .044, .056], trouser: [.022, .024, .03], boot: [.02, .014, .011], skin: [.42, .27, .2], scarf: [.62, .085, .035], hair: [.018, .013, .011] };
function manBody(x, y, z) {
  const w = [];
  // palto
  const rx = table(COAT, y, 1), rz = table(COAT, y, 2), cz = table(COAT, y, 3), th = atan2(z - cz, x), hang = smooth(1.08, .5, y);
  let r = hypot(x / rx, (z - cz) / rz), t = (r - 1) * min(rx, rz) * .92;
  t -= hang * (.017 * sin(th * 8 + 1.4 * sin(th * 2 + 1) + y * 2.2) + .008 * sin(th * 15 + y * 5)) + (noise(x * 9, y * 5, z * 9) - .5) * .012;
  t -= .006 * smooth(1.015, 1.03, y) * smooth(1.085, 1.07, y) * smooth(-.02, .05, z);           // sırt kemeri
  if (z > 0) { t += .005 * smooth(.006, 0, abs(x)) * smooth(1.44, 1.3, y); if (y < .86) t = max(t, .003 + .03 * (.86 - y) - abs(x) + .0); } // sırt dikişi + yırtmaç
  t = max(t, y - 1.52, .5 + .012 * sin(th * 8) - y);
  if (z < 0) t += .006 * smooth(.008, 0, abs(x - .028)) * smooth(1.46, 1.4, y);
  if (y < 1) t = max(t, -(t + .026 + max(0, y - .96)));
  let sh = 1e9;
  for (const s of [-1, 1]) {
    const S = [s * .178, 1.405, .008], E = [s * .282, 1.135, .05], W = [s * .205, .955, -.085], fold = .006 * sin(y * 70 + x * 25) * smooth(.13, .02, hypot(x - E[0], y - E[1], z - E[2])) + (noise(x * 14, y * 14, z * 14) - .5) * .008;
    sh = min(sh, smin(cap(x, y, z, S, E, .07, .056), cap(x, y, z, E, W, .056, .05), .03) - fold);
  }
  t = smin(t, sh, .055);
  // yaka
  const cy = y - 1.525 - (z - .01) * .25, cr = hypot(x, (z - .008) * .95); t = smin(t, max(abs(cr - .088 - cy * .16) - .011, abs(cy) - .042), .02);
  w.push([t, 'coat']);
  for (const by of [1.33, 1.18, 1.03, .88]) w.push([ell(x, y, z, [.058, by, table(COAT, by, 3) - table(COAT, by, 2) - .006], [.0135, .0135, .008]), 'boot']);
  // atkı: iki sarım
  const s1 = hypot(cr - .082, (y - 1.553 - z * .16 + .008 * sin(th * 2)) * .92) - .03 + .004 * sin(th * 22 + y * 60), s2 = hypot(cr - .09, (y - 1.522 + z * .1 - .006 * sin(th * 3)) * .9) - .028 + .004 * sin(th * 19 - y * 50);
  w.push([smin(s1, s2, .012), 'scarf']);
  for (const s of [-1, 1]) {
    const H = [s * .088, .92, 0], K = [s * .1, .5, -.022 + s * .012], A = [s * .108, .1, .02 + s * .02];
    let l = smin(cap(x, y, z, H, K, .088, .064), cap(x, y, z, K, A, .064, .056), .03); l -= .007 * sin(y * 58 + z * 30 + s) * smooth(.34, .1, y) + (noise(x * 16, y * 9, z * 16) - .5) * .01; l = max(l, .085 - y); w.push([l, 'trouser']);
    const fz = A[2]; let b = smin(ell(x, y, z, [A[0] + s * .008, .045, fz - .09], [.05, .05, .125]), cap(x, y, z, [A[0], .13, fz], [A[0], .05, fz + .012], .053, .05), .035); b = smax(b, -y + .002, .006); b = min(b, rbox(x, y, z, [A[0] + s * .006, .012, fz - .062], [.05, .012, .148], .01)); w.push([b, 'boot']);
  }
  return w;
}
// Yüzü boş baş. Merkez: boyun dönme noktası
function manHead(x, y, z) {
  let h = ell(x, y, z, [0, .165, -.008], [.0755, .108, .095]); h = smin(h, ell(x, y, z, [0, .095, -.034], [.056, .062, .06]), .05);
  h = smin(h, cap(x, y, z, [0, -.05, .012], [0, .1, .008], .055, .052), .035);
  let e = 1e9; for (const s of [-1, 1]) e = min(e, smax(ell(x, y, z, [s * .078, .138, .008], [.013, .033, .021]), -ell(x, y, z, [s * .09, .14, .0], [.01, .022, .013]), .006)); h = smin(h, e, .012);
  const cut = max(.128 - y + smooth(.02, -.07, z) * .085 - smooth(.0, .07, z) * .075, 0); // saç çizgisi
  let k = ell(x, y, z, [0, .176, .002], [.086, .11, .103]) - .006 * noise(x * 22, y * 14, z * 22) + cut * .55 + smooth(.012, .0, abs(abs(x) - .083)) * smooth(.17, .15, y) * smooth(.035, .01, abs(z - .005)) * .02;
  return [[h, 'skin'], [k, 'hair']];
}
const pick = f => (x, y, z) => { let d = 1e9; for (const [v] of f(x, y, z)) if (v < d) d = v; return d; };
const paint = (f, P = PAL) => (x, y, z) => { let d = 1e9, m; for (const [v, n] of f(x, y, z)) if (v < d) { d = v; m = n; } return P[m]; };
export const NECK = [0, 1.53, .006];
export async function man(res = .0075) {
  const b = await cached(`adam-govde-${res}-9`, () => mesh(pick(manBody), [-.42, -.02, -.32], [.42, 1.64, .3], res, paint(manBody)));
  const h = await cached(`adam-bas-${res}-7`, () => mesh(pick(manHead), [-.12, -.07, -.13], [.12, .31, .13], res * .55, paint(manHead)));
  return { body: toGeometry(b), head: toGeometry(h) };
}

// ---- Oturan izleyici (kapüşonlu, senin yerin)
const PAL2 = { hood: [.09, .095, .11], trouser: [.05, .06, .085], skin: [.42, .27, .2], hair: [.02, .014, .012], sock: [.2, .2, .2] };
const TOR = [[.42, .165, .12, .01], [.62, .16, .118, .012], [.85, .19, .13, .0], [1.0, .195, .12, .0], [1.08, .13, .09, .0], [1.14, .06, .06, 0]];
function sitBody(x, y, z) {
  const w = [], lean = z + (y - .45) * .1, rx = table(TOR, y, 1), rz = table(TOR, y, 2), th = atan2(lean, x); let t = (hypot(x / rx, lean / rz) - 1) * min(rx, rz) * .9;
  t -= (noise(x * 11, y * 13, z * 11) - .5) * .018 + .005 * sin(y * 55 + 3 * sin(th * 2)) * smooth(.75, .5, y); t = smax(t, y - 1.12, .04); t = smax(t, .4 - y, .04);
  let sh = 1e9; for (const s of [-1, 1]) { const S = [s * .165, 1.02, -.055], E = [s * .235, .79, -.14], W = [s * .13, .765, -.37]; sh = min(sh, smin(cap(x, y, z, S, E, .062, .05), cap(x, y, z, E, W, .05, .04), .03) - .006 * sin(y * 60 + z * 50) * smooth(.12, .03, hypot(x - E[0], y - E[1], z - E[2])) - (noise(x * 14, y * 14, z * 14) - .5) * .01); w.push([ell(x, y, z, [s * .115, .752, -.43], [.04, .02, .065]), 'skin']); }
  t = smin(t, sh, .05); t = smin(t, ell(x, y, z, [0, 1.075, .055], [.105, .062, .06]) + .008 * sin(th * 7), .035); t = smin(t, hypot(hypot(x, z + .05) - .075, y - 1.125 - (z + .05) * .3) - .026, .02); w.push([t, 'hood']);
  for (const s of [-1, 1]) { const H = [s * .09, .48, .02], K = [s * .13, .49, -.42], A = [s * .12, .1, -.36]; w.push([smin(cap(x, y, z, H, K, .092, .066), cap(x, y, z, K, A, .064, .05), .03) - (noise(x * 14, y * 14, z * 14) - .5) * .014, 'trouser'], [smin(ell(x, y, z, [s * .125, .04, -.44], [.045, .04, .11]), cap(x, y, z, A, [s * .12, .04, -.36], .045, .045), .03), 'sock']); }
  return w;
}
export const NECK2 = [0, 1.125, -.055];
export async function sitter(res = .009) {
  const b = await cached(`izleyici-${res}-3`, () => mesh(pick(sitBody), [-.36, -.02, -.62], [.36, 1.24, .24], res, paint(sitBody, PAL2)));
  const h = await cached(`izleyici-bas-${res}-3`, () => mesh(pick(manHead), [-.12, -.07, -.13], [.12, .31, .13], res * .5, paint(manHead, PAL2)));
  return { body: toGeometry(b), head: toGeometry(h) };
}

// ---- Geyik. -X yönüne bakar.
function deerBody(x, y, z) {
  let b = ell(x, y, z, [.12, 1.0, 0], [.42, .2, .155]); b = smin(b, ell(x, y, z, [-.24, 1.03, 0], [.24, .22, .15]), .12); b = smin(b, ell(x, y, z, [.43, 1.03, 0], [.19, .2, .15]), .1);
  b = smin(b, cap(x, y, z, [-.36, 1.1, 0], [-.66, 1.5, 0], .13, .07), .1); let h = smin(ell(x, y, z, [-.72, 1.56, 0], [.105, .075, .062]), cap(x, y, z, [-.76, 1.55, 0], [-.93, 1.49, 0], .052, .032), .04);
  for (const s of [-1, 1]) h = smin(h, ell(x + (y - 1.62) * .15, y - abs(z) * .45, z, [-.66, 1.58, s * .105], [.026, .028, .075]), .015); b = smin(b, h, .06); b = smin(b, ell(x, y, z, [.63, 1.08, 0], [.05, .09, .035]), .03);
  const leg = (P, r) => { let d = 1e9; for (let i = 1; i < P.length; i++) d = min(d, cap(x, y, z, P[i - 1], P[i], r[i - 1], r[i])); return d; };
  for (const [s, o] of [[-1, .05], [1, -.05]]) { b = smin(b, leg([[-.3 + o * .4, .98, s * .08], [-.3 + o, .55, s * .085], [-.29 + o * 1.4, .08, s * .085]], [.085, .034, .022]), .05); b = smin(b, leg([[.42, 1.0, s * .08], [.4 - o * .6, .68, s * .09], [.53 - o, .46, s * .09], [.47 - o * 1.2, .08, s * .09]], [.13, .062, .032, .022]), .06); b = min(b, cap(x, y, z, [-.29 + o * 1.4, .07, s * .085], [-.31 + o * 1.4, .02, s * .085], .024, .03), cap(x, y, z, [.47 - o * 1.2, .07, s * .09], [.45 - o * 1.2, .02, s * .09], .024, .03)); }
  let a = 1e9; for (const s of [-1, 1]) { const B = [-.69, 1.61, s * .04], C = [-.62, 1.8, s * .15], D = [-.66, 1.98, s * .24], T = [-.78, 2.14, s * .2]; a = min(a, cap(x, y, z, B, C, .016, .014), cap(x, y, z, C, D, .014, .012), cap(x, y, z, D, T, .012, .004), cap(x, y, z, [-.68, 1.67, s * .07], [-.82, 1.79, s * .09], .012, .004), cap(x, y, z, C, [-.8, 1.93, s * .13], .012, .004), cap(x, y, z, D, [-.55, 2.14, s * .27], .011, .004)); }
  return [[b - (noise(x * 30, y * 30, z * 30) - .5) * .004, 'fur'], [a, 'antler']];
}
export const deer = async (res = .011) => toGeometry(await cached(`geyik-${res}-3`, () => mesh(pick(deerBody), [-1, -.02, -.32], [.72, 2.18, .32], res, (x, y, z) => { const c = paint(deerBody, { fur: [.17, .085, .04], antler: [.33, .26, .18] })(x, y, z); return y < .85 && x > -.5 && c[0] < .2 && y > .75 ? [.3, .22, .16] : c; })));

// ---- Tişört (ince dolgun levha, askıda)
export const shirt = async (res = .011) => toGeometry(await cached(`tisort-${res}-6`, () => {
  const f = (x, y, z) => { const ax = abs(x), side = .25 + .012 * smooth(-.2, -.4, y); let body = max(ax - side, abs(y) - .37); const sx = ax - .2, sy = y - .285, c = .8, s = .6, u = sx * c - sy * s, v = sx * s + sy * c; body = smin(body, max(abs(u - .07) - .14, abs(v - .005) - .085), .03); body = smax(body, y - .372 + max(0, ax - .08) * .32, .02); body = smax(body, .098 - hypot(x, (y - .41) * 1.05), .01);
    const fold = .017 * sin(x * 21 + 2.6 * sin(y * 5 + x * 3)) * smooth(.25, -.35, y) + .006 * sin((x * .8 + y) * 31 + 2 * sin(x * 9)) * smooth(-.35, .1, y) + .01 * (noise(x * 7, y * 5, 3) - .5) * 2 + .007 * sin((ax * 1.3 + y) * 38) * smooth(.12, .3, y) * smooth(.05, .22, ax); const sd = max(body, -.2) === body && y < -.2 ? max(ax - side, -.2) : body, th = .036 * smooth(.004, -.11, y < -.12 ? ax - side : body) + .004; return max(body, abs(z - fold) - th) * .8; };
  return mesh(f, [-.46, -.4, -.09], [.46, .42, .09], res * .62, () => [1, 1, 1]);
}));
