import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { persp } from './dunya.js';
import { V, sm } from './ortak.js';
import { gridMesh } from './koni.js';
import sahil from './sahil.js';
import soyma from './soyma.js';
import { hairStrands, headMat } from '../coast.js';
import { newSys, patch } from '../sys.js';
import { NOISE } from '../glsl.js';
import { sitter, NECK2 } from '../sculpt.js';
import { ease, easeIO, easeOut, lerp, prog, rng, smooth, noise, clamp } from '../util.js';
import { SPAN, CUE } from '../cue.js';
import { selection, ACC } from '../overlay.js';
const ZM = -.93, YM = 1.22, SW = .71, SH = .4, YAW = 2.86;
export default { oda: async eng => {
  const S = SPAN.oda, sys = newSys(), scene = new THREE.Scene(), cam = persp(34, .02, 400), R = rng(19); sys.uFogOn.value = 0; sys.uMoonOn.value = 0; sys.uSkyOn.value = 0; sys.uVoid.value = .3;
  // Ekrandaki kareler: filmin kendisi
  const grab = async (mod, id, T) => { const sh = await mod[id](eng), k = eng.overlay; const b = eng.frame(sh, T, { samples: eng.w < 1000 ? 3 : 6 }).slice(); const t = new THREE.DataTexture(b, eng.w, eng.h, THREE.RGBAFormat); t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; return t; };
  const film = await grab(soyma, 'soyma', SPAN.soyma.end - .02), poster = await grab(sahil, 'sahil', 2.6);
  const mk = (col, rough = .85, o = {}, m = {}) => patch(new THREE.MeshStandardMaterial({ color: new THREE.Color(...col), roughness: rough, ...m }), sys, { cell: .1, ...o });
  const box = (w, h, d, r = .006) => { const g = new RoundedBoxGeometry(w, h, d, 3, Math.min(r, w / 2.01, h / 2.01, d / 2.01)); g.setAttribute('rest', g.attributes.position.clone()); return g; };
  const add = (p, g, m, x = 0, y = 0, z = 0, ry = 0, rx = 0, rz = 0) => { if (!g.attributes.rest) g.setAttribute('rest', g.attributes.position.clone()); const q = new THREE.Mesh(g, m); q.position.set(x, y, z); q.rotation.set(rx, ry, rz); q.castShadow = q.receiveShadow = true; p.add(q); return q; };
  const wood = (a, b) => ({ color: `{ vec3 q=vR*vec3(3.,34.,34.); float g=fbm(q,4); float f=fbm(vR*vec3(12.,160.,160.),3); diffuseColor.rgb=mix(vec3(${a}),vec3(${b}),smoothstep(.3,.72,g))*(.75+.5*f); }` });
  // masa, ekran, klavye
  const desk = new THREE.Group(); scene.add(desk); const wd = mk([1, 1, 1], .5, wood('.075,.040,.022', '.20,.115,.062')), blk = mk([.018, .019, .022], .45), dark = mk([.03, .032, .036], .6);
  add(desk, box(1.7, .035, .72, .008), wd, 0, .705, -.86); for (const s of [-1, 1]) for (const z of [-.56, -1.16]) add(desk, box(.045, .69, .045), dark, s * .79, .345, z);
  add(desk, box(SW + .03, SH + .03, .022, .008), blk, 0, YM, ZM - .0125); add(desk, box(.2, .16, .05, .02), blk, 0, YM, ZM - .045); add(desk, box(.055, .36, .025), blk, 0, .9, ZM - .075); add(desk, box(.26, .012, .19), blk, 0, .729, ZM - .02);
  add(desk, box(.44, .016, .145, .006), blk, 0, .731, -.62); { const g = box(.0225, .010, .0225, .004), m = mk([.055, .058, .066], .6), I = new THREE.InstancedMesh(g, m, 70), o = new THREE.Matrix4(); let i = 0; for (let r = 0; r < 5; r++) for (let c = 0; c < 14; c++) I.setMatrixAt(i++, o.makeTranslation((c - 6.5) * .0295, .742, -.62 + (r - 2) * .0265)); I.receiveShadow = true; desk.add(I); }
  add(desk, box(.062, .03, .1, .015), blk, .33, .738, -.6, -.1);
  { const pr = [[0, 0], [.036, 0], [.040, .006], [.041, .09], [.037, .092], [.036, .012], [0, .010]].map(p => new THREE.Vector2(...p)), c = mk([.55, .52, .46], .35), g = new THREE.LatheGeometry(pr, 40); add(desk, g, c, -.46, .723, -.66); add(desk, new THREE.TorusGeometry(.026, .0055, 10, 24), c, -.506, .768, -.66, .5); }
  for (const [i, c] of [[.10, .13, .2], [.32, .09, .05], [.4, .36, .28]].entries()) add(desk, box(.17, .026, .235, .003), mk(c, .8), .62, .737 + i * .027, -.95, .1 - i * .13);
  // ekran yüzeyi
  const rA = eng.rt(960, 540, THREE.HalfFloatType, { depthBuffer: true, samples: 4 }), rB = eng.rt(960, 540, THREE.HalfFloatType, { depthBuffer: true, samples: 4 }), rM = eng.rt(eng.w, eng.h, THREE.HalfFloatType, { depthBuffer: true, samples: 4 });
  const su = { film: { value: film }, rec: { value: rA.texture }, mir: { value: rM.texture }, k: { value: V(1, 0, 0) }, res: { value: new THREE.Vector2(1, 1) }, vp: { value: new THREE.Matrix4() } };
  const screen = add(desk, new THREE.PlaneGeometry(SW, SH), sm({ uniforms: su, vertexShader: 'out vec2 u; out vec4 q; uniform mat4 vp; void main(){ u=uv; vec4 w=modelMatrix*vec4(position,1.); q=vp*w; gl_Position=projectionMatrix*viewMatrix*w; }', fragmentShader: `in vec2 u; in vec4 q; out vec4 o; uniform sampler2D film,rec,mir; uniform vec3 k; void main(){ vec3 c=vec3(.0016,.0018,.0022); if(k.x>0.) { vec3 f=pow(texture(film,u).rgb,vec3(2.)); f=mix(vec3(dot(f,vec3(.3,.5,.2))),f,.82); c+=k.x*f*.8; } if(k.y>0.) c+=k.y*(texture(rec,u).rgb*1.7+vec3(.005,.007,.010)); if(k.z>0.) c+=k.z*texture(mir,q.xy/q.w*.5+.5).rgb*1.5; o=vec4(c,1.); }` }), 0, YM, ZM); screen.castShadow = false;
  // izleyici ve sandalye
  const g = await sitter(), wind = { uWind: { value: .0 }, uWT: { value: 0 } }, headU = { uBlank: { value: 1 }, uScan: { value: 0 } }, fab = mk([1, 1, 1], .95, { bump: .0016, bumpScale: 200 }, { vertexColors: true }), hm = headMat(sys, headU);
  const person = () => { const P = new THREE.Group(), b = add(P, g.body, fab); b.frustumCulled = false; const h = new THREE.Group(); h.position.set(...NECK2); const m = new THREE.Mesh(g.head, hm); m.castShadow = m.receiveShadow = true; h.add(m, hairStrands(sys, wind)); P.add(h); P.userData.head = h; return P; };
  const me = person(), seat = new THREE.Group(); seat.add(me); scene.add(seat);
  const chair = new THREE.Group(); seat.add(chair); add(chair, box(.48, .07, .46, .03), dark, 0, .385, .02); add(chair, box(.44, .5, .05, .024), dark, 0, .74, .205, 0, -.1); add(chair, box(.05, .3, .02), blk, 0, .5, .235, 0, -.1); add(chair, new THREE.CylinderGeometry(.025, .025, .3, 16), blk, 0, .22, .02); for (let i = 0; i < 5; i++) { const a = i / 5 * 6.283; add(chair, box(.3, .025, .04, .01), blk, Math.cos(a) * .15, .075, .02 - Math.sin(a) * .15, a); add(chair, new THREE.SphereGeometry(.028, 16, 12), blk, Math.cos(a) * .29, .03, .02 - Math.sin(a) * .29); }
  // boşluk
  const grid = gridMesh(); grid.position.y = -.02; grid.material.uniforms.R.value = 13; grid.scale.setScalar(1); scene.add(grid);
  // Oda parçaları: bakış oraya ulaşmadan hemen önce yerine oturur
  const T0 = CUE.h5.start + .75, T1 = CUE.h6.start - .55, turn = T => easeIO(prog(T0, T1, T), 2.1), when = (x, z) => { let a = Math.atan2(x, -z); if (a < -.6) a += 6.283; const k = clamp((a - .55) / 4.3); let t = T0; while (turn(t) < k * .97 && t < T1) t += .02; return t + .05 + .1 * k; };
  const P = []; const piece = (o, t, from = V(0, .25, 0)) => { const ms = new Set(); o.traverse(q => { if (q.isMesh && q.material.isMeshStandardMaterial) { q.material = q.material.clone(); const src = q.userData.src; ms.add(q.material); } }); P.push({ o, t, from, p: o.position.clone(), ms: [...ms] }); scene.add(o); return o; };
  const clip = new Set(); const tiles = (nx, ny, s, th, place, mat, tm) => { const G = new THREE.BoxGeometry(s, s, th); G.setAttribute('rest', G.attributes.position.clone()); const I = new THREE.InstancedMesh(G, mat, nx * ny); I.castShadow = false; I.receiveShadow = true; I.frustumCulled = false; const D = []; let i = 0; for (let y = 0; y < ny; y++) for (let x = 0; x < nx; x++) { const o = place(x, y); I.setColorAt(i++, new THREE.Color(1, 1, 1)); D.push({ ...o, t: tm(o.p) + (R() - .5) * .22 }); } scene.add(I); return { I, D }; };
  const plaster = mk([1, 1, 1], .95, { color: `{ float n=fbm(vW*1.3,4); diffuseColor.rgb*=mix(vec3(.17,.165,.155),vec3(.235,.225,.205),n)*(.94+.12*fbm(vW*38.,2)); float b=smoothstep(.1,.094,vW.y); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.33,.32,.30),b); }` });
  const floorM = mk([1, 1, 1], .5, { color: `{ vec2 q=vec2(vW.x/.145,vW.z); float r=floor(q.x); q.y+=hash11(r+3.)*1.9; float s=floor(q.y/1.25); float h=hash12(vec2(r,s)); vec3 p=vec3(vW.x*30.,h*9.,q.y*2.6); float gr=fbm(p,4); vec3 c=mix(vec3(.095,.052,.028),vec3(.215,.125,.068),gr)*(.65+.6*h); vec2 e=abs(fract(vec2(q.x,q.y/1.25))-.5); float sm_=max(smoothstep(.488,.498,e.x),smoothstep(.4985,.4996,e.y)); diffuseColor.rgb*=c*(1.-.75*sm_); }` });
  const q = (x, y, z) => V(x, y, z), rotX = new THREE.Quaternion().setFromAxisAngle(V(1, 0, 0), -Math.PI / 2), rotY = new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), Math.PI / 2), idq = new THREE.Quaternion(), s0 = .5;
  const near = p => Math.hypot(p.x, (p.z + .5) * 1.0) < 1.25 + .5 * noise(p.x * 3 + 5, p.z * 3) || p.z < -.6 ? -99 : when(p.x, p.z);
  const TS = [
    tiles(10, 10, s0, .04, (x, y) => ({ p: q((x - 4.5) * s0, -.02, -1.35 + (y + .5) * s0), r: rotX, f: V(0, -.6, 0) }), floorM, near),
    tiles(10, 6, s0, .05, (x, y) => ({ p: q((x - 4.5) * s0, (y + .5) * s0, -1.375), r: idq, f: V(0, 0, -.4) }), plaster, () => -99),
    tiles(10, 6, s0, .05, (x, y) => ({ p: q(2.525, (y + .5) * s0, -1.35 + (x + .5) * s0), r: rotY, f: V(.7, 0, 0) }), plaster, p => p.z < -.7 ? -99 : when(p.x, p.z)),
    tiles(10, 6, s0, .05, (x, y) => ({ p: q((x - 4.5) * s0, (y + .5) * s0, 3.675), r: idq, f: V(0, 0, .8) }), plaster, p => when(p.x, p.z)),
    tiles(10, 6, s0, .05, (x, y) => ({ p: q(-2.525, (y + .5) * s0, -1.35 + (x + .5) * s0), r: rotY, f: V(-.7, 0, 0) }), plaster, p => p.z < -.7 ? -99 : when(p.x, p.z)),
  ];
  // yatak
  { const G = new THREE.Group(); add(G, box(1.05, .22, 2.0, .02), wd, 0, .17, 0); add(G, box(1.0, .2, 1.94, .07), mk([.42, .40, .37], .95), 0, .38, 0); const bl = box(1.1, .1, 1.35, .045), a = bl.attributes.position; const b2 = new THREE.PlaneGeometry(1.14, 1.4, 90, 110).rotateX(-Math.PI / 2), p = b2.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), e = Math.max(0, Math.abs(x) - .5); p.setY(i, .505 + .05 * (noise(x * 5, z * 4) - .5) + .025 * Math.sin(x * 9 + z * 6 + 3 * noise(x * 3, z * 3)) * smooth(-.7, .2, z) - e * 2.4); p.setX(i, x - Math.sign(x) * e * .75); } b2.computeVertexNormals(); add(G, b2, mk([.055, .085, .15], .95, { bump: .003, bumpScale: 60 }, { side: THREE.DoubleSide }), 0, 0, .28); const pi = new THREE.SphereGeometry(1, 48, 32), pp = pi.attributes.position; for (let i = 0; i < pp.count; i++) { const f = v => Math.sign(v) * Math.pow(Math.abs(v), .55); pp.setXYZ(i, f(pp.getX(i)) * .33, pp.getY(i) * .075 * (1 + .3 * noise(pp.getX(i) * 3, pp.getZ(i) * 3)), f(pp.getZ(i)) * .2); } pi.computeVertexNormals(); add(G, pi, mk([.55, .53, .49], .95), 0, .53, -.7, .08); G.position.set(1.93, 0, 2.55); G.rotation.y = Math.PI; piece(G, when(1.8, 1.7), V(0, .6, 0)); }
  // kitaplık
  { const G = new THREE.Group(), m = wd; for (const s of [-1, 1]) add(G, box(.03, 1.9, .28), m, s * .5, .95, 0); for (let i = 0; i < 6; i++) { add(G, box(.98, .025, .28), m, 0, .02 + i * .372, 0); } add(G, box(1, 1.88, .012), dark, 0, .95, .135); const pal = [[.30, .05, .03], [.04, .09, .16], [.34, .28, .18], [.05, .12, .09], [.12, .06, .12], [.42, .20, .05], [.03, .03, .035], [.36, .34, .31]]; for (let i = 0; i < 5; i++) { let x = -.47; while (x < .3 + R() * .16) { const w = .018 + R() * .034, h = .2 + R() * .11; add(G, box(w, h, .17 + R() * .05, .002), mk(pal[Math.floor(R() * 8)], .8), x + w / 2, .034 + i * .372 + h / 2, -.01, 0, 0, R() < .1 ? .1 : 0); x += w + .002 + (R() < .1 ? .03 : 0); } } G.position.set(-1.25, 0, 3.49); piece(G, when(-1.25, 3.4), V(0, 0, .8)); }
  // kapı
  const door = new THREE.Group(); { const wh = mk([.30, .285, .26], .6); add(door, box(.86, 2.04, .045, .004), wh, 0, 1.02, 0); for (const y of [.56, 1.46]) add(door, box(.6, .74, .02, .008), wh, 0, y, -.024); for (const s of [-1, 1]) add(door, box(.08, 2.14, .07), wh, s * .475, 1.07, -.005); add(door, box(1.03, .09, .07), wh, 0, 2.1, -.005); const br = mk([.5, .34, .14], .3, {}, { metalness: 1 }); add(door, new THREE.CylinderGeometry(.011, .011, .05, 16), br, -.36, 1.0, -.045, 0, Math.PI / 2); add(door, box(.11, .018, .018), br, -.315, 1.0, -.07); door.position.set(.55, 0, 3.61); piece(door, when(.55, 3.6), V(0, 0, .8)); }
  // resim
  { const G = new THREE.Group(); add(G, box(.92, .56, .03), blk, 0, 0, 0); const m = mk([1, 1, 1], .7, {}, { map: poster }); add(G, new THREE.PlaneGeometry(.84, .4725), m, 0, 0, -.017, Math.PI); G.position.set(2.47, 1.62, 1.75); G.rotation.y = Math.PI / 2; piece(G, when(2.4, 1.7) + .5, V(.4, 0, 0)); }
  // ayaklı lamba
  const bulb = new THREE.PointLight(0xffb46a, 0, 9, 1.8); { const G = new THREE.Group(); add(G, new THREE.CylinderGeometry(.13, .14, .025, 40), blk, 0, .0125, 0); add(G, new THREE.CylinderGeometry(.011, .011, 1.5, 16), blk, 0, .76, 0); const sh = add(G, new THREE.CylinderGeometry(.13, .2, .27, 48, 1, true), mk([.5, .4, .28], .9, {}, { side: THREE.DoubleSide, emissive: new THREE.Color(1, .52, .2), emissiveIntensity: 0 }), 0, 1.6, 0); sh.castShadow = false; bulb.position.set(0, 1.58, 0); G.add(bulb); G.position.set(-.3, 0, 3.25); piece(G, when(-.2, 3.3) + .12, V(0, .4, 0)); G.userData.shade = P.at(-1).o.children[2]; scene.userData.lamp = G; }
  const tLamp = P.at(-1).t + .1;
  // halı
  { const G = new THREE.Group(); add(G, new THREE.CylinderGeometry(.95, .95, .012, 90), mk([.045, .085, .095], 1, { color: `{ float r=length(vR.xz); diffuseColor.rgb*=.75+.5*step(.5,fract(r*5.2))*step(r,.93); diffuseColor.rgb*=.8+.4*vnoise(vR.xz*160.); }` }), 0, .008, 0); G.position.set(.1, 0, 2.05); piece(G, when(.4, 1.9), V(0, -.3, 0)); }
  // geç kalan saksı
  const tLate = CUE.h6.end + .38; { const G = new THREE.Group(), pot = [[0, 0], [.10, 0], [.135, .22], [.15, .22], [.15, .25], [.125, .25], [.12, .2], [0, .2]].map(p => new THREE.Vector2(...p)); add(G, new THREE.LatheGeometry(pot, 40), mk([.40, .16, .08], .8), 0, 0, 0); const lf = mk([.035, .085, .03], .55, {}, { side: THREE.DoubleSide }); for (let i = 0; i < 17; i++) { const L = .45 + R() * .5, g = new THREE.PlaneGeometry(1, 1, 4, 14), p = g.attributes.position, lean = .15 + R() * .75; for (let j = 0; j < p.count; j++) { const s = p.getY(j) + .5, w = .045 * Math.sin(Math.min(1, s * 1.08) * 3.0) + .003, x = p.getX(j) * 2; p.setXYZ(j, x * w, .2 + L * (s - .32 * s * s * lean), L * lean * s * s * .85 + Math.abs(x) * w * .35); } g.computeVertexNormals(); add(G, g, lf, 0, 0, 0, i * 2.4 + R() * .5); } G.position.set(-.92, 0, 2.15); G.scale.setScalar(1.15); piece(G, tLate, V(0, .35, 0)); }
  P.at(-1).late = 1;
  // ışıklar
  const mon = new THREE.SpotLight(0xa9c6ff, 0, 9, 1.32, .8, 1.7); mon.castShadow = true; mon.shadow.mapSize.set(1024, 1024); mon.shadow.camera.near = .12; mon.shadow.camera.far = 7; mon.shadow.bias = -.0012; mon.shadow.normalBias = .012; scene.add(mon, mon.target);
  const back = new THREE.PointLight(0x86a8ff, 0, 5, 2); back.position.set(0, YM + .1, ZM - .22); scene.add(back); const rim = new THREE.DirectionalLight(0x9db8e8, 0), hemi = new THREE.HemisphereLight(0x5b6f96, 0x221a14, .1); scene.add(rim, rim.target, hemi);
  // yansıma sahnesi: aynalanmış izleyici
  const ms = new THREE.Scene(), mg = new THREE.Group(), mp = person(); mg.add(mp); mg.scale.z = -1; mg.position.z = 2 * ZM; ms.add(mg); const ml = new THREE.PointLight(0xbfd2ff, .55, 6, 2); ml.position.set(-.55, 1.75, 2 * ZM + .95); const ml2 = new THREE.PointLight(0xffa36a, .25, 6, 2); ml2.position.set(.8, 1.5, 2 * ZM - .2); ms.add(ml, ml2, new THREE.HemisphereLight(0x8090b0, 0x101010, .08));
  const cut = CUE.h3.end + .5, tRec = CUE.h1.start + .42, off = CUE.h3.start - .12, tErr = CUE.h3.start + 1.45, dead = CUE.h6.end + .95, M = new THREE.Matrix4(), O = new THREE.Object3D(), C = new THREE.Color(), prev = persp(34, .02, 400);
  const pop = (t, T, late) => { const p = prog(t, t + (late ? .2 : .26), T); return p <= 0 ? 0 : 1 + 2.2 * Math.pow(p - 1, 3) + 1.2 * Math.pow(p - 1, 2); };
  const shot = { scene, camera: cam, scale: 1, dof: { aperture: .006, focus: 1.5 }, clear: 0x010102,
    post: t => ({ exposure: 1.45, bloom: .1, vignette: .4, fade: t >= dead ? 1 : 0, glitch: t > tErr - .02 && t < tErr + .12 ? .25 : 0 }),
    noCaption: t => t >= dead,
    begin(t, e) { shot.update(t, 0, 1); const r = e.renderer; if (su.k.value.y > 0) { su.vp.value.identity(); for (let i = 0; i < 3; i++) { const [a, b] = i % 2 ? [rB, rA] : [rA, rB]; su.rec.value = a.texture; r.setRenderTarget(b); r.setClearColor(0x010102, 1); r.clear(); cam.updateMatrixWorld(true); r.render(scene, cam); su.rec.value = b.texture; } }
      if (su.k.value.z > 0) { cam.updateMatrixWorld(true); cam.updateProjectionMatrix(); su.vp.value.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); r.setRenderTarget(rM); r.setClearColor(0x000000, 1); r.clear(); r.render(ms, cam); } r.setRenderTarget(null); },
    update(T, i = 0, n = 1) {
      const A = T < cut, br = Math.sin(T * 1.35) * .004; wind.uWT.value = T; me.position.y = br * .6; mp.position.y = br * .6;
      const pv = A ? pop(tRec - .06, T) : 1, pf = A && T > tRec - .06 ? Math.exp(-(T - tRec + .06) * 6) : 0; seat.visible = pv > 0; seat.scale.setScalar(Math.max(.001, lerp(.9, 1, pv))); for (const m of [fab, hm]) { m.emissive.setRGB(1, .16, .02); m.emissiveIntensity = pf * .3; } const on = T < off || !A; su.k.value.set(T < tRec ? 1 : 0, T >= tRec && T < off || !A ? 1 : 0, A ? smooth(off + .1, off + .9, T) : 0);
      const j = i * 2.4, jr = .13 * Math.sqrt((i + .5) / n); mon.position.set(Math.cos(j) * jr, YM + Math.sin(j) * jr * .6, ZM + .02); mon.target.position.set(0, 1.1, 1); mon.target.updateMatrixWorld(); const fl = 1 + .05 * Math.sin(T * 9.1) + .04 * Math.sin(T * 23); mon.intensity = on ? (A ? 2.2 : 3.7) * fl : 0; back.intensity = on ? .5 : 0; rim.intensity = A ? 1.5 : .3; rim.position.set(-1.6, 2.6, 1.2); rim.target.position.set(0, 1, 0); hemi.intensity = A ? .3 : .15;
      // dönüş
      const k = turn(T), kh = easeIO(prog(T0 - .22, T1 - .35, T), 2.1), sw = Math.sin(T * .55) * .02; seat.rotation.y = -YAW * k + sw * (A ? 1 : 0); me.userData.head.rotation.set(-.02 + .015 * Math.sin(T * .8), -YAW * (kh - k) * .75 + .03 * Math.sin(T * .43), 0); mp.rotation.y = seat.rotation.y; mp.userData.head.rotation.copy(me.userData.head.rotation);
      // parçalar
      for (const p of P) { const s = pop(p.t, T, p.late), f = T > p.t ? Math.exp(-(T - p.t) * 7) : 0; p.o.visible = s > 0; if (s > 0) { p.o.position.copy(p.p).addScaledVector(p.from, 1 - Math.min(1, s)); p.o.scale.setScalar(Math.max(.001, lerp(.55, 1, s))); } for (const m of p.ms) { if (m === lampMat) continue; m.emissive.setRGB(1, .16, .02); m.emissiveIntensity = f * .2; } }
      const lk = T > tLamp ? (1 + .3 * Math.exp(-(T - tLamp) * 10)) * (T < tLamp + .1 && Math.floor(T * 48) % 2 ? .3 : 1) : 0; bulb.intensity = 6.5 * lk; lampMat.emissiveIntensity = 1.6 * lk; sys.uVoid.value = lerp(.22, .5, Math.min(1, lk));
      for (const { I, D } of TS) { D.forEach((d, a) => { const s = pop(d.t, T), f = d.t > 0 && T > d.t ? Math.exp(-(T - d.t) * 7) : 0; O.position.copy(d.p).addScaledVector(d.f, 1 - Math.min(1, s)); O.quaternion.copy(d.r); O.scale.setScalar(Math.max(1e-4, s)); O.updateMatrix(); I.setMatrixAt(a, O.matrix); I.setColorAt(a, C.setRGB(1 + f * 6, 1 + f * .9, 1 - f * .3)); }); I.instanceMatrix.needsUpdate = true; I.instanceColor.needsUpdate = true; }
      grid.material.uniforms.a.value = A ? 1.5 : 2.2; grid.material.uniforms.C.value.set(0, 0, A ? 0 : .5);
      // kamera
      if (A) { const p = ease(prog(S.start, CUE.h1.end + .9, T)), q2 = ease(prog(CUE.h2.start + .6, CUE.h3.start + 1.6, T)), dr = (T - S.start) * .006; cam.fov = 34; cam.position.set(lerp(lerp(.0, .62, p), .275, q2) + dr * .3, lerp(lerp(YM, 1.56, p), 1.335, q2), lerp(lerp(ZM + .655, 1.85, p), .30, q2) - dr); cam.lookAt(lerp(lerp(0, .02, p), .055, q2), lerp(lerp(YM, 1.13, p), 1.235, q2), ZM); this.dof.focus = cam.position.distanceTo(V(0, lerp(YM, 1.2, p), ZM * lerp(lerp(1, .1, p), 1.0, q2))); this.dof.aperture = lerp(.001, .009, p) * lerp(1, .55, q2); }
      else { const t = T - cut, p = ease(prog(CUE.h5.start, CUE.h6.start, T)); cam.fov = 44; cam.position.set(lerp(-.80, -.95, p) + t * .004, lerp(1.36, 1.5, p), lerp(-.86, -1.02, p) - t * .012); cam.lookAt(lerp(.10, .22, p), lerp(1.12, 1.05, p), lerp(.7, 1.6, p)); this.dof.focus = lerp(1.15, 1.6, p); this.dof.aperture = .007; }
    },
    draw(c, t) { const PJ = (x, y, z) => { const v = V(x, y, z).project(cam); return [(v.x * .5 + .5) * 1920, (.5 - v.y * .5) * 1080]; };
      const a = CUE.h1.start + .5, z = CUE.h2.start + .9; if (t > a && t < z) { const [x0, y0] = PJ(-.33, 1.5, .1), [x1, y1] = PJ(.33, .62, .1); c.globalAlpha = 1 - smooth(z - .25, z, t); selection(c, x0, y0, x1 - x0, y1 - y0, 'gözlemci_02', prog(a, a + .6, t)); }
      if (t > tErr && t < cut) { const zz = 2 * ZM - NECK2[2], [x0, y0] = PJ(-.115, NECK2[1] + .30, zz), [x1, y1] = PJ(.115, NECK2[1] + .02, zz); selection(c, x0, y0, x1 - x0, y1 - y0, 'HATA: yuz.png bulunamadı', prog(tErr, tErr + .5, t)); }
    } };
  const lampMat = scene.userData.lamp.children.find(o => o.material?.side === THREE.DoubleSide).material; shot.cues = { tLamp, tLate, dead, tErr, off, pieces: P.map(p => p.t), tiles: TS.flatMap(x => x.D.map(d => d.t)).filter(t => t > 0) };
  return shot;
} };
