// Adamın dünyası: burun, deniz, gökyüzü, ay, çimen, ağaç, orman, kulübe.
import * as THREE from 'three';
import { NOISE, NTEX, NTEX_BAKE } from './glsl.js';
import { fbm, noise, rng, smooth, clamp, lerp, cached } from './util.js';
import { newSys, patch, SYS_PARS, WIRE } from './sys.js';
import { man, deer, NECK } from './sculpt.js';
import { quadMaterial } from './engine.js';

export const HEAD = 9; // burnun yüksekliği
export function H(x, z) {
  const r = Math.hypot(x, z);
  const s = z + 5.2 + 9 * (fbm(x * .035 + 5, z * .035, 3) - .45) * smooth(4, 40, r) + 2.4 * (noise(x * .3 + 9, z * .3) - .5) - Math.pow(Math.abs(x), 1.25) * .2;
  let h = -7 + (HEAD + 7) * smooth(-5.5, 2.2, s) + 2.6 * (fbm(x * .16, z * .16, 4) - .48) * smooth(-7, -2, s) * smooth(3.5, -1, s) * 1.6;
  if (s > 0) h += smooth(4, 60, s) * 5.5 * fbm(x * .018 + 2, z * .018 + 8, 4) + s * .028 + (fbm(x * .22, z * .22, 3) - .45) * .7 * smooth(1.5, 9, r);
  if (r > 700) { const az = Math.atan2(x, -z), m = smooth(-.1, -.5, az) * smooth(-1.6, -1.1, az) + .5 * smooth(.5, .9, az) * smooth(1.6, 1.2, az), k = m * smooth(3000, 5200, r) * smooth(9400, 6800, r); if (k > 0) { let a = 1, f = 1 / 1500, t = 0, w = 1; for (let i = 0; i < 6; i++) { let n = 1 - Math.abs(2 * noise(x * f + 31.7 + i * 7, z * f + 11.3) - 1); n *= n; t += n * a * w; w = clamp(n * 1.6); a *= .5; f *= 2.03; } h = Math.max(h, -20 + k * 560 * t); } }
  return h;
}

export async function bakeSky(eng) {
  const W = 3072, Hh = 1024;
  const d = await cached('gok-4', () => {
    const t = eng.rt(W, Hh, THREE.FloatType), m = quadMaterial(`${NOISE} uniform vec3 M;
      float den(vec3 p){ vec3 q=p*vec3(.00034,.0011,.00062); float c=fbm(q+vec3(3.,0.,1.7),5); float cov=.505+.05*sin(p.x*.00017+1.); float h=(p.y-2100.)/900.; float sh=smoothstep(0.,.25,h)*smoothstep(1.,.45,h); float d=clamp((c-cov)*4.2,0.,1.)*sh; return d*clamp(.45+fbm(q*7.3,3)*1.1,0.,1.); }
      void main(){ float az=(vUv.x-.5)*2.*PI, el=pow(vUv.y,1./.6)*.5*PI; vec3 d=vec3(sin(az)*cos(el),sin(el),-cos(az)*cos(el)); 
        float T=1., g=0., b=0.; if(d.y>.012){ float t0=2100./d.y,t1=3000./d.y; if(t0<60000.){ const int N=30; float ds=min((t1-t0),9000.)/float(N), mu=dot(d,M); float ph=.25+ 2.6*pow(max(mu,0.),9.)+7.*pow(max(mu,0.),90.);
          for(int i=0;i<N;i++){ vec3 p=d*(t0+(float(i)+.5)*ds); float q=den(p); if(q>.002){ float o=0.; for(int j=1;j<=4;j++) o+=den(p+M*float(j*j)*70.)*float(2*j-1)*70.; float L=exp(-o*.0042)*.8+.2*exp(-o*.001); float a=1.-exp(-q*ds*.0032); g+=T*a*L*ph*.35; b+=T*a*(.45+.55*smoothstep(2100.,3000.,p.y)); T*=1.-a; } } float fd=exp(-t0*.000045); g*=fd; b*=fd; T=mix(1.,T,fd); } }
        o=vec4(T,g,b,1.); }`, { M: { value: new THREE.Vector3(.16, .2, -1).normalize() } });
    eng.pass(m, t); const px = new Float32Array(W * Hh * 4); eng.renderer.readRenderTargetPixels(t, 0, 0, W, Hh, px); t.dispose(); return { px };
  });
  const tx = new THREE.DataTexture(d.px, W, Hh, THREE.RGBAFormat, THREE.FloatType); tx.minFilter = tx.magFilter = THREE.LinearFilter; tx.wrapS = THREE.RepeatWrapping; tx.needsUpdate = true; return tx;
}

export function bakeNoise(eng) { if (eng.noiseTex) return eng.noiseTex; const t = eng.rt(1024, 1024, THREE.HalfFloatType, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping }); eng.pass(quadMaterial(NTEX_BAKE, {}), t); return eng.noiseTex = t.texture; }

// Dalga eğimleri: kare başına bir kez döşenebilir dokuya hesaplanır (R,G eğim, B eğim karesi, A yükseklik)
const waveMat = () => quadMaterial(`${NOISE} uniform float T, S, L0, L1, seed; void main(){ vec2 x=vUv*S; vec2 g=vec2(0.); float h=0.; const int N=26;
  for(int i=0;i<N;i++){ float fi=float(i)+seed; float L=L0*pow(L1/L0,(float(i)+hash11(fi+.7)*.8)/float(N)); float th=(hash11(fi*1.7+.3)-.5)*2.7; vec2 k=round(vec2(sin(th),cos(th))*S/L); float kl=length(k); if(kl<.5) continue; float q=2.*PI*kl/S; float ph=2.*PI*dot(k,x)/S+sqrt(9.81*q)*T+hash11(fi+4.)*6.28; float s=.074*(.5+.5*hash11(fi*2.3)); g+=k/kl*cos(ph)*s; h+=sin(ph)*s/q; }
  o=vec4(g,dot(g,g),h); }`, { T: { value: 0 }, S: { value: 1 }, L0: { value: 1 }, L1: { value: 1 }, seed: { value: 0 } });

const SKYFRAG = /* glsl */`precision highp float; precision highp sampler2D; ${NOISE} ${SYS_PARS} ${WIRE} in vec3 vD; out vec4 o; uniform float uMoonFlat, uMoonSize; uniform vec3 uVoidCol;
  float crater(vec2 p,vec2 c,float r){ float d=length(p-c)/r; return smoothstep(1.25,1.,d)*smoothstep(.62,1.,d)*.8-smoothstep(1.,.5,d)*.45; }
  void main(){ vec3 d=normalize(vD); vec3 c=skyBase(d);
    vec3 X=normalize(cross(vec3(0,1,0),uMoonDir)),Y=cross(uMoonDir,X); vec2 m=vec2(dot(d,X),dot(d,Y))/uMoonSize; float r=length(m); float tr=skyTex(d).r;
    if(uSkyOn>0.){ vec3 q=d*260.; vec3 id=floor(q); float h=hash13(id); if(h>.9965){ vec3 f=fract(q)-.5-(hash33(id)-.5)*.6; float s=exp(-dot(f,f)*90.); c+=s*(.12+.9*pow(hash13(id+7.),6.))*mix(vec3(1.,.8,.62),vec3(.7,.85,1.),hash13(id+3.))*smoothstep(.12,.5,d.y)*tr*smoothstep(1.2,5.,r)*uSkyOn; } }
    if(r<1.05 && dot(d,uMoonDir)>0.){ float z=sqrt(max(1.-r*r,0.)); vec3 n=vec3(m,z); float a=.82-.42*smoothstep(.42,.62,fbm(n*1.9+vec3(4.2,1.,2.),5))-.1*fbm(n*9.,4); for(int i=0;i<16;i++){ vec2 c0=(hash22(vec2(float(i),3.7))-.5)*1.7; float R=.03+.09*pow(hash11(float(i)*1.7),3.); a+=crater(m,c0,R)*.2; } float ray=smoothstep(.5,0.,length(m-vec2(-.18,-.6)))*.16*vnoise(vec2(atan(m.y+.6,m.x+.18)*7.,1.)); a+=ray;
      vec3 mc=uMoonCol*a*(.55+.45*z)*3.4*mix(.3,1.,tr); vec2 ll=vec2(atan(m.x,z+.0001),asin(clamp(m.y,-1.,1.)))/.3491; float w=max(max(gline(ll.x,.8)*smoothstep(.0,.25,z),gline(ll.y,.8)),smoothstep(.93,.98,r)); mc=mix(mc, uWireCol*w*1.6, uMoonFlat); c=mix(c,mc*uMoonOn, smoothstep(1.02,.98,r)); }
    if(uWire>0.){ float az=atan(d.x,-d.z)*180./PI/5., el=asin(d.y)*180./PI/5.; float l=max(gline(az,.7),gline(el,.7))*.35; c=mix(c,uWireCol*l,uWire); }
    if(uConeOn>.5){ float a=atan(d.x,-d.z)-uConeA; a=mod(a+PI,2.*PI)-PI; c=mix(uVoidCol,c,smoothstep(0.,.01,uConeW-abs(a))*0.); }
    if(uDry>0.) c=mix(c,uVoidCol,smoothstep(.0,-.004,d.y)*min(uDry,1.)); c=mix(c,uVoidCol,uVoid); o=vec4(c,1.); }`;

const SEA_V = /* glsl */`${NOISE} uniform float uTime, uFlat; out vec3 vW; out float vH;
  void main(){ vec3 p=position; vec3 w=p; float r=length(p.xz); float a=smoothstep(900.,60.,r)*(1.-uFlat); float h=0.;
    for(int i=0;i<6;i++){ float fi=float(i); float th=1.1+(hash11(fi+1.3)-.5)*1.9; vec2 k=vec2(sin(th-1.1),cos(th-1.1)); float L=26.*pow(.66,fi); float q=2.*PI/L; float sp=sqrt(9.81*q); float ph=q*dot(k,p.xz)+sp*uTime+hash11(fi+9.)*6.28; float A=.0105*L*(.6+.4*hash11(fi*3.1)); h+=A*sin(ph)*a; w.xz+=k*A*cos(ph)*.75*a; }
    w.y+=h; vH=h; vW=w; gl_Position=projectionMatrix*viewMatrix*vec4(w,1.); }`;
const SEA_F = /* glsl */`precision highp float; precision highp sampler2D; ${NOISE} ${NTEX} ${SYS_PARS} ${WIRE} in vec3 vW; in float vH; out vec4 o; uniform float uFlat, uSeaOn; uniform sampler2D uLand, uWA, uWB;
  void main(){ if(uSeaOn<=0.) discard; float ce=coneCut(vW,.6); vec3 V=cameraPosition-vW; float dist=length(V); V/=dist; if(uSeaOn<1.){ if(hash12(floor(vW.xz/1.2))>uSeaOn) discard; }
    vec2 x=vW.xz; mat2 R1=mat2(.81,.587,-.587,.81), R2=mat2(.62,-.785,.785,.62); vec4 w0=texture(uWA,x/61.), w1=texture(uWA,R1*x/23.7+.31), w2=texture(uWB,x/7.3), w3=texture(uWB,R2*x/3.1+.17);
    vec2 g=w0.xy+(w1.xy*R1)*.7+w2.xy*.8+(w3.xy*R2)*.55; float gust=.5+1.0*nt(x*.011+uTime*.02); float lost=(max(w0.z-dot(w0.xy,w0.xy),0.)+max(w1.z-dot(w1.xy,w1.xy),0.)*.5+max(w2.z-dot(w2.xy,w2.xy),0.)*.64+max(w3.z-dot(w3.xy,w3.xy),0.)*.3)*.5;
    g*=gust*(1.-uFlat); lost*=gust*gust*(1.-uFlat); vec3 N=normalize(vec3(-g.x,1.,-g.y)); if(dot(N,V)<.02) N=normalize(N+V*(.02-dot(N,V)));
    float ndv=max(dot(N,V),.001), F=.02+.98*pow(1.-ndv,5.)*(1./(1.+22.*lost)); vec3 R=reflect(-V,N); R.y=abs(R.y)+.015; vec3 refl=skyBase(normalize(R));
    vec3 deep=vec3(.0018,.0065,.0105)*(.4+.6*uMoonOn); deep+=vec3(.004,.022,.024)*uMoonOn*smoothstep(-.1,.7,vH)*pow(max(dot(-V,uMoonDir),0.),2.)*2.5; vec3 c=mix(deep,refl,F);
    vec3 Hh=normalize(V+uMoonDir); float a2=.0011+lost*1.5; float nh=max(dot(N,Hh),0.); float D=a2/(PI*pow(nh*nh*(a2-1.)+1.,2.)); float fr=.02+.98*pow(1.-max(dot(V,Hh),0.),5.); c+=uMoonCol*uMoonOn*min(D*fr*.25/max(ndv,.12),60.)*.34*max(uMoonDir.y,0.)*3.;
    vec2 lu=vW.xz/160.+.5; if(all(greaterThan(lu,vec2(0.)))&&all(lessThan(lu,vec2(1.)))){ float dep=-texture(uLand,lu).r; float sw=sin(dep*2.1-uTime*1.1+nt(vW.xz*.4)*5.); float fo=smoothstep(3.4,.2,dep+sw*.8)*smoothstep(.38,.72,nt(vW.xz*1.3+vec2(uTime*.12,sin(uTime*.3)))+.25*smoothstep(1.4,.1,dep)); c=mix(c,vec3(.075,.095,.12)*(.35+.65*uMoonOn)+uMoonCol*.05*uMoonOn,fo*(1.-uFlat)*.85*uSkyOn); }
    float f=1.-exp(-pow(dist*uFog*1.1,1.1)); c=mix(c,hazeCol(-V),f*uFogOn*uSkyOn);
    if(uWire>0.){ float cl=uCell*exp2(clamp(floor(log2(dist/30.)),0.,6.)); float l=wire2(vW.xz,cl); c=mix(c,vec3(.0012,.002,.003)+uWireCol*l*exp(-dist*.0022)*1.1,uWire); }
    o=vec4(c+uConeCol*ce*1.4,1.); }`;

export async function coast(eng, opt = {}) {
  let T0 = performance.now(); const lap = n => { const x = performance.now(); if (x - T0 > 400) console.log('  ', n, Math.round(x - T0)); T0 = x; };
  const sys = newSys(), scene = new THREE.Scene(), W = { sys, scene, parts: {} };
  sys.uSky.value = await bakeSky(eng); W.noise = bakeNoise(eng);
  { const wt = () => eng.rt(512, 512, THREE.HalfFloatType, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, anisotropy: 4 }), A = wt(), B = wt(), wm = waveMat(), u = wm.uniforms;
    W.waves = t => { u.T.value = t; u.S.value = 61; u.L0.value = 21; u.L1.value = 2.2; u.seed.value = 0; eng.pass(wm, A); u.S.value = 7.3; u.L0.value = 2.4; u.L1.value = .16; u.seed.value = 40; eng.pass(wm, B); W.seaU.uWA.value = A.texture; W.seaU.uWB.value = B.texture; }; }
  lap('gök');
  // gök kubbe
  const skyU = { ...sys, uMoonFlat: { value: 0 }, uMoonSize: { value: .024 }, uVoidCol: { value: new THREE.Color(.0022, .0026, .0036) } }; W.skyU = skyU;
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, side: THREE.BackSide, depthWrite: false, uniforms: skyU, vertexShader: `out vec3 vD; void main(){ vD=position; vec4 p=projectionMatrix*mat4(mat3(viewMatrix))*vec4(position,1.); gl_Position=p.xyww; }`, fragmentShader: SKYFRAG }));
  dome.frustumCulled = false; dome.renderOrder = 10; scene.add(dome); W.parts.dome = dome;
  // çevre ışığı
  { const es = new THREE.Scene(), g2 = new THREE.SphereGeometry(50, 32, 24); es.add(new THREE.Mesh(g2, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, side: THREE.BackSide, uniforms: skyU, vertexShader: `out vec3 vD; void main(){ vD=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`, fragmentShader: `precision highp float; precision highp sampler2D; ${NOISE} ${SYS_PARS} in vec3 vD; out vec4 o; void main(){ vec3 d=normalize(vD); vec3 c=d.y>0.?skyBase(d):vec3(.004,.006,.008); o=vec4(c,1.); }` }))); const pm = new THREE.PMREMGenerator(eng.renderer); W.env = pm.fromScene(es, 0, .1, 100, { size: 128 }).texture; scene.environment = W.env; scene.environmentIntensity = 1.0; }
  const moon = W.moon = new THREE.DirectionalLight(0xffffff, 2.6); moon.color.copy(sys.uMoonCol.value); moon.castShadow = true; const sc = moon.shadow; sc.mapSize.set(2048, 2048); sc.bias = -.0006; sc.normalBias = .02; Object.assign(sc.camera, { left: -13, right: 13, top: 13, bottom: -13, near: 1, far: 120 }); scene.add(moon, moon.target);
  W.shadow = (center, i = 0, n = 1, soft = .018) => { const a = i * 2.39996, q = Math.sqrt((i + .5) / n) * soft, d = sys.uMoonDir.value; moon.target.position.copy(center); moon.position.set(center.x + d.x * 60 + Math.cos(a) * q * 60, center.y + d.y * 60 + Math.sin(a) * q * 60, center.z + d.z * 60); moon.target.updateMatrixWorld(); moon.updateMatrixWorld(); };

  lap('ışık');
  // arazi: adam merkezli kutupsal ızgara
  const NA = opt.na || 512, NR = opt.nr || 270;
  const td = await cached(`arazi-${NA}-${NR}-8`, () => {
    const P = [], C = [], F = []; for (let j = 0; j <= NR; j++) { const r = j === 0 ? 0 : .12 * Math.pow(9500 / .12, (j - 1) / (NR - 1)); for (let i = 0; i < NA; i++) { const a = i / NA * Math.PI * 2, x = Math.sin(a) * r, z = Math.cos(a) * r; P.push(x, H(x, z), z); C.push(0, 0, 0); } }
    for (let j = 0; j < NR; j++) for (let i = 0; i < NA; i++) { const a = j * NA + i, b = j * NA + (i + 1) % NA, c = a + NA, d = b + NA; F.push(a, c, b, b, c, d); }
    return { p: new Float32Array(P), c: new Float32Array(C), f: new Uint32Array(F) };
  });
  const tg = new THREE.BufferGeometry(); tg.setAttribute('position', new THREE.BufferAttribute(td.p, 3)); tg.setAttribute('rest', new THREE.BufferAttribute(td.p, 3)); tg.setIndex(new THREE.BufferAttribute(td.f, 1)); tg.computeVertexNormals();
  const tm = patch(new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: .95 }), sys, { planar: true, coneCell: .6, uniforms: { uNoise: { value: W.noise } }, fragPars: NTEX, color: `
      if(uDry>0.&&(vW.y<.15||(uDry>1.&&length(vW.xz)>260.))) discard;
      vec3 wn_=normalize(vWN); float far_=smoothstep(600.,1500.,length(vW.xz)); vec2 px_=vW.xz+vW.y*vec2(.37,.21); float sl=smoothstep(.72,.9,wn_.y+(nt(px_*mix(1.7,.02,far_))-.5)*.35); float st_=nt(vec2(vW.y*3.1+nt(px_*.5)*2.,(vW.x+vW.z)*.8)); vec3 rock=mix(vec3(.022,.023,.026),vec3(.07,.066,.062),st_); rock*=.55+.8*nt2(px_*5.); vec3 gr=mix(vec3(.010,.017,.011),vec3(.032,.036,.018),nt2(vW.xz*.7)); gr=mix(gr,vec3(.03,.036,.045),far_); diffuseColor.rgb=mix(rock,gr,sl); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.42,.45,.52)*.6,far_*smoothstep(260.,420.,vW.y+90.*(nt(vW.xz*.004)-.5))*smoothstep(.55,.8,wn_.y)); float wet=smoothstep(1.6,.2,vW.y); diffuseColor.rgb*=1.-.6*wet;`, frag: `if(uDip>0.) outgoingLight*=mix(vec3(1.),vec3(.17,.27,.15),uDip*sl*smoothstep(4.6,5.6,vW.y)*smoothstep(26.,9.,distance(vW,cameraPosition)));` });   // uDip: ot diplerinin gölgesi
  tm.customProgramCacheKey = () => 'terrain'; const terrain = new THREE.Mesh(tg, tm); terrain.receiveShadow = true; terrain.frustumCulled = false; terrain.renderOrder = 5; scene.add(terrain); W.parts.terrain = terrain;
  lap('arazi');
  // kıyı derinliği dokusu
  { const n = 512, a = new Float32Array(n * n); for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) a[j * n + i] = H((i / n - .5) * 160, (j / n - .5) * 160); const t = new THREE.DataTexture(a, n, n, THREE.RedFormat, THREE.FloatType); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; W.land = t; }
  lap('kıyı');
  // deniz
  { const P = [], F = [], na = 300, nr = 190; for (let j = 0; j <= nr; j++) { const r = 2.5 * Math.pow(26000 / 2.5, j / nr); for (let i = 0; i < na; i++) { const a = i / na * Math.PI * 2; P.push(Math.sin(a) * r, 0, Math.cos(a) * r); } } for (let j = 0; j < nr; j++) for (let i = 0; i < na; i++) { const a = j * na + i, b = j * na + (i + 1) % na; F.push(a, a + na, b, b, a + na, b + na); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(F); W.seaU = { ...sys, uFlat: { value: 0 }, uSeaOn: { value: 1 }, uLand: { value: W.land }, uNoise: { value: W.noise }, uWA: { value: null }, uWB: { value: null } }; const sea = new THREE.Mesh(g, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: W.seaU, vertexShader: SEA_V, fragmentShader: SEA_F })); sea.frustumCulled = false; sea.renderOrder = 6; scene.add(sea); W.parts.sea = sea; }
  lap('deniz');
  // çimen
  W.windU = { uWind: { value: 1 }, uWT: { value: 0 } };
  { const n = opt.grass ?? 90000, R = rng(5), M = new Float32Array(n * 4), C = new Float32Array(n * 3); let c = 0; const cx = opt.gx ?? 0, cz = opt.gz ?? 3; while (c < n) { const a = R() * Math.PI * 2, r = Math.pow(R(), .72) * (opt.gr ?? 34), x = cx + Math.cos(a) * r, z = cz + Math.sin(a) * r, h = H(x, z), e = .25, sl = Math.hypot(H(x + e, z) - h, H(x, z + e) - h) / e; if (h < 5 || sl > 1.1 || R() < sl * .7) continue; const clump = noise(x * 1.1, z * 1.1) * .6 + noise(x * .25 + 7, z * .25) * .7; if (R() > .25 + clump) continue; M.set([x, h - .02, z, R() * 6.283], c * 4); C.set([(.55 + .75 * R()) * (.35 + .9 * clump), R(), R()], c * 3); c++; }
    const g = new THREE.InstancedBufferGeometry(), P = [], S = 3; for (let i = 0; i <= S; i++) { const t = i / S; P.push(-1, t, 0, 1, t, 0); } const F = []; for (let i = 0; i < S; i++) F.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(F); g.setAttribute('aP', new THREE.InstancedBufferAttribute(M, 4)); g.setAttribute('aC', new THREE.InstancedBufferAttribute(C, 3)); g.instanceCount = n;
    const gm = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, side: THREE.DoubleSide, uniforms: { ...sys, ...W.windU, uNoise: { value: W.noise } }, vertexShader: `precision highp sampler2D; uniform sampler2D uNoise; in vec4 aP; in vec3 aC; uniform float uWT, uWind; out vec3 vW, vN; out float vT; out vec3 vC; void main(){ float t=position.y, hh=.34*aC.x*smoothstep(1.1,3.2,distance(aP.xyz,cameraPosition)); float w=.0055*(1.-t*t)*(.8+aC.y*.7); vec2 f=vec2(cos(aP.w),sin(aP.w)); float gu=textureLod(uNoise,(aP.xz*.16+vec2(-uWT*1.1,-uWT*.35))/16.,3.).r*.8; float bend=.25+.35*aC.y+uWind*(gu*1.2-.15)+.12*uWind*sin(uWT*(5.+aC.z*4.)+aC.y*40.); vec2 wd=normalize(vec2(1.,.28)); vec2 bd=normalize(f*.6+wd*(.4+gu)); float b=bend*t*t; vec3 p=aP.xyz+vec3(f.y*position.x*w,0.,-f.x*position.x*w)+vec3(bd.x*b*hh,(t-.28*b*b)*hh,bd.y*b*hh); vN=normalize(vec3(f.x*.9-bd.x*b*.2,.45,f.y*.9)); vW=p; vT=t; vC=aC; gl_Position=projectionMatrix*viewMatrix*vec4(p,1.); }`,
      fragmentShader: `precision highp float; precision highp sampler2D; ${NOISE} ${SYS_PARS} ${WIRE} in vec3 vW,vN,vC; in float vT; out vec4 o; void main(){ float ce=coneCut(vW,.35); vec3 V=normalize(cameraPosition-vW),N=normalize(vN); vec3 a=.62*mix(vec3(.010,.017,.013),mix(vec3(.024,.040,.030),vec3(.046,.044,.027),step(.76,vC.z)),vT*vT); float ndl=abs(dot(N,uMoonDir)); float back=pow(max(dot(-V,uMoonDir),0.),3.); vec3 c=a*uMoonCol*uMoonOn*(ndl*.8+back*2.6*vT)*1.25; c+=a*skyGrad(.3)*(.35+.65*uMoonOn)*1.9*(.3+.7*vT)*uSkyOn; float s=pow(max(dot(N,normalize(V+uMoonDir)),0.),26.); c+=uMoonCol*uMoonOn*s*.05*vT; c=mix(c,uWireCol*(.10+.5*vT)*.7,uWire*.9); o=vec4(c+uConeCol*ce*.7,1.); }` });
    const grass = new THREE.Mesh(g, gm); grass.frustumCulled = false; scene.add(grass); W.parts.grass = grass; }
  lap('çimen');
  // kıyı kayaları
  { const R = rng(11), geo = new THREE.IcosahedronGeometry(1, 5), p = geo.attributes.position; for (let i = 0; i < p.count; i++) { const v = new THREE.Vector3().fromBufferAttribute(p, i); const k = .72 + .55 * fbm(v.x * 1.4 + 3, v.y * 1.4 + 2, 4, v.z * 1.4 + 9); v.multiplyScalar(k); const f = 7; v.x = lerp(v.x, Math.round(v.x * f) / f, .3); p.setXYZ(i, v.x, v.y, v.z); } geo.computeVertexNormals(); geo.setAttribute('rest', p.clone());
    const m = patch(new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: .8 }), sys, { cell: .3, bump: .05, bumpScale: 5, color: `diffuseColor.rgb=mix(vec3(.016,.017,.02),vec3(.06,.058,.056),fbm(vW*2.2,4)); diffuseColor.rgb*=1.-.55*smoothstep(1.4,.2,vW.y);`, frag: '' }); const I = new THREE.InstancedMesh(geo, m, 170), o = new THREE.Object3D(); let c = 0, tr = 0; while (c < 170 && tr++ < 60000) { const a = (R() - .5) * 3.6, r = 6 + R() * 48, x = Math.sin(a) * r, z = -Math.cos(a) * r, h = H(x, z); if (h < -2.2 || h > 2.6) continue; const s = .5 + 2.3 * Math.pow(R(), 3); o.position.set(x, h - s * .1, z); o.rotation.set(R() * 6, R() * 6, R() * 6); o.scale.set(s * (.8 + R() * .7), s * (.6 + R() * .5), s * (.8 + R() * .6)); o.updateMatrix(); I.setMatrixAt(c++, o.matrix); } I.count = c; I.castShadow = I.receiveShadow = true; I.frustumCulled = false; scene.add(I); W.parts.rocks = I; }
  lap('kaya');
  W.ground = H;
  if (!opt.noMan) { const m = await buildMan(sys, W.windU); m.group.position.set(0, H(0, 0) - .012, 0); scene.add(m.group); W.man = m; }
  lap('adam');
  W.tree = tree(sys, W.windU); W.tree.position.set(4.7, H(4.7, -.4) - .05, -.4); scene.add(W.tree);
  lap('ağaç');
  W.begin = t => W.waves(t);
  W.setTime = t => { sys.uTime.value = t; W.windU.uWT.value = t; };
  return W;
}

export async function buildMan(sys, windU, res) {
  const g = await man(res), group = new THREE.Group(), wind = `{ float k=smoothstep(1.0,.5,rest.y)*step(.44,rest.y)*step(color.r+color.g,.09)*step(.0318,color.r); transformed.x+=k*uWind*(.028+.03*sin(uWT*3.1+rest.y*7.+rest.z*6.)+.012*sin(uWT*6.7+rest.x*16.)); transformed.z+=k*uWind*(.012*sin(uWT*3.7+rest.x*9.)+.01*smoothstep(0.,.2,rest.z)); }`;
  const fab = patch(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .95, envMapIntensity: 1.9 }), sys, { cell: .06, bump: .0016, bumpScale: 230, vertPars: 'uniform float uWT, uWind;', vert: wind, uniforms: windU, coneCell: .05,
    frag: `{ float rim=pow(1.-abs(dot(normalize(cameraPosition-vW),normalize(inverseTransformDirection(normal,viewMatrix)))),3.); outgoingLight+=vColor.rgb*rim*2.2*uMoonCol*uMoonOn*(.25+.75*max(dot(normalize(vW-cameraPosition),uMoonDir),0.)); }` });
  const body = new THREE.Mesh(g.body, fab); body.castShadow = body.receiveShadow = true; body.frustumCulled = false; group.add(body);
  const headU = { uBlank: { value: 0 }, uScan: { value: 0 } }, hm = headMat(sys, headU);
  const head = new THREE.Group(); head.position.set(...NECK); const hmesh = new THREE.Mesh(g.head, hm); hmesh.castShadow = hmesh.receiveShadow = true; head.add(hmesh); head.add(hairStrands(sys, windU)); group.add(head);
  const sc = scarf(sys, windU); group.add(sc);
  return { group, body, head, hmesh, headU, scarf: sc, mats: [fab, hm] };
}
export const headMat = (sys, headU) => patch(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .55 }), sys, { cell: .02, bump: .0004, bumpScale: 420, uniforms: headU, rough: 'roughnessFactor=mix(1.,roughnessFactor,step(.12,vColor.r));', fragPars: 'uniform float uBlank, uScan;', coneCell: .03,
    color: `if(vColor.r<.12) diffuseColor.rgb*=.12; if(uBlank>0.){ vec2 q=floor(vec2(vR.x,vR.y)*46.); float ck=mod(q.x+q.y,2.); float face=smoothstep(-.012,-.03,vR.z)*step(.12,vColor.r); diffuseColor.rgb=mix(diffuseColor.rgb, mix(vec3(.05),vec3(.55),ck), face*uBlank); }` });
export function hairStrands(sys, windU, n = 12000) {
  const R = rng(3), A = [], B = []; let c = 0; while (c < n) { const u = R() * 2 - 1, a = R() * Math.PI * 2, s = Math.sqrt(1 - u * u), x = s * Math.cos(a), y = u, z = s * Math.sin(a), py = .176 + y * .107; const line = .118 - smooth(.02, -.07, z * .1) * -.085 - smooth(0, .07, z * .1) * .07; if (py < line + .004) continue; A.push(x * .0865, .176 + y * .111, z * .1035 + .002, R()); B.push(x, y, z, .018 + .03 * R() * (y > .2 ? 1.35 : .75)); c++; }
  const g = new THREE.InstancedBufferGeometry(), P = [], F = [], S = 4; for (let i = 0; i <= S; i++) P.push(-1, i / S, 0, 1, i / S, 0); for (let i = 0; i < S; i++) F.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(F); g.setAttribute('aA', new THREE.InstancedBufferAttribute(new Float32Array(A), 4)); g.setAttribute('aB', new THREE.InstancedBufferAttribute(new Float32Array(B), 4)); g.instanceCount = c;
  const m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, side: THREE.DoubleSide, uniforms: { ...sys, ...windU }, vertexShader: `in vec4 aA,aB; uniform float uWT,uWind; out vec3 vW,vT; out float vS; void main(){ float t=position.y; vec3 n=normalize(aB.xyz); vec3 dn=normalize(vec3(n.x*.35,-.75+.35*n.y,.35+.4*n.z)); dn=normalize(dn-n*dot(dn,n)*.75); vec3 w=vec3(1.,.15,.25)*uWind*(.35+.3*sin(uWT*5.+aA.w*20.)+.2*sin(uWT*9.+n.y*9.))*smoothstep(-.1,.8,n.y); float L=aB.w; vec3 p=aA.xyz+n*L*(.42*t-.3*t*t)+(dn+w*t)*L*t; vec4 mp=modelMatrix*vec4(p,1.); vec3 T=normalize(mat3(modelMatrix)*(n*(.42-.6*t)+dn+2.*w*t)); vec3 side=normalize(cross(T,cameraPosition-mp.xyz)); mp.xyz+=side*position.x*.0018*(1.-t*.75); vW=mp.xyz; vT=T; vS=t; gl_Position=projectionMatrix*viewMatrix*mp; }`,
    fragmentShader: `precision highp float; precision highp sampler2D; ${NOISE} ${SYS_PARS} ${WIRE} in vec3 vW,vT; in float vS; out vec4 o; void main(){ float ce=coneCut(vW,.05); vec3 V=normalize(cameraPosition-vW); vec3 H=normalize(V+uMoonDir); float th=dot(normalize(vT),H); float s=pow(sqrt(max(1.-th*th,0.)),60.); float back=pow(max(dot(-V,uMoonDir),0.),4.); vec3 c=vec3(.018,.013,.011)*(skyGrad(.4)*3.*uSkyOn+uMoonCol*uMoonOn*.25)+uMoonCol*uMoonOn*(s*.0035+back*.03*vS*vS); { vec3 T_=normalize(vT); float a_=dot(T_,normalize(V+vec3(-.45,.75,-.25))), b_=dot(T_,normalize(V+vec3(.5,.6,.5))); c+=uVoid*(vec3(.013,.010,.009)+vec3(.075,.062,.052)*(pow(max(1.-a_*a_,0.),14.)*.5+pow(max(1.-b_*b_,0.),30.)*.35)*(.4+.6*vS)); } c=mix(c,uWireCol*.12,uWire); o=vec4(c+uConeCol*ce,1.); }` });
  const h = new THREE.Mesh(g, m); h.frustumCulled = false; return h;
}
function scarf(sys, windU) {
  const G = new THREE.Group(); for (const [k, L, wd] of [[0, .92, .1], [1, .7, .09]]) { const g = new THREE.PlaneGeometry(1, 1, 90, 14); g.setAttribute('rest', g.attributes.position.clone());
    const m = patch(new THREE.MeshStandardMaterial({ color: new THREE.Color(.40, .030, .012), roughness: .95, side: THREE.DoubleSide }), sys, { cell: .05, coneCell: .05, uniforms: windU, vertPars: `uniform float uWT, uWind; vec3 sc(vec2 q){ float s=q.x+.5, v=q.y; float T=uWT*${(4.6 + k).toFixed(1)}+${(k * 2.1).toFixed(1)}; float a=s*s*.5+.03; vec3 c=vec3(.05,${(1.535 - k * .02).toFixed(3)},.085); vec3 d=normalize(vec3(1.,-.10-.1*float(${k}),.34)); float dr=s*${L.toFixed(2)}; c+=d*dr; c.y+=-.10*s*s*(1.6-uWind)+a*(.20*sin(s*7.5-T)+.07*sin(s*15.-T*1.7+1.)); c.z+=a*(.30*sin(s*8.2-T*.87+1.3)+.09*cos(s*15.-T*1.9)); vec3 up=normalize(vec3(.12*sin(s*5.-T),1.,.95*sin(s*5.4-T*.7+v*1.6)*smoothstep(0.,.3,s))); float w=${wd.toFixed(3)}*mix(.55,1.,smoothstep(0.,.25,s))*(1.+.05*sin(s*40.)); return c+up*v*w+vec3(0.,0.,.012*sin(v*16.+s*3.)*(1.-s*.4)); }`,
      vert: `transformed=sc(position.xy); vR=vec3(position.x*${L.toFixed(2)},position.y*.1,0.); { float e=.004; vec3 a=sc(position.xy+vec2(e,0.))-transformed, b=sc(position.xy+vec2(0.,e*4.))-transformed; vec3 nn=normalize(cross(a,b)); vNormal=normalize(normalMatrix*nn); }`,
      color: `{ float kn=sin(vR.x*520.)*sin(vR.y*900.); diffuseColor.rgb*=.78+.22*kn; float st=step(.86,fract(vR.x*9.)); diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*.45,st*.6); }`,
      frag: `{ float th=pow(max(dot(normalize(vW-cameraPosition),uMoonDir),0.),2.); vec3 wn=inverseTransformDirection(normal,viewMatrix); float bk=pow(abs(dot(wn,uMoonDir)),1.5); outgoingLight=outgoingLight*1.5+diffuseColor.rgb*uMoonCol*uMoonOn*th*(.10+.75*bk); }` });
    const me = new THREE.Mesh(g, m); me.frustumCulled = false; G.add(me); } return G;
}

// Rüzgârın eğdiği çıplak ağaç
export function tree(sys, windU, seed = 21) {
  const R = rng(seed), P = [], N = [], K = [], F = []; const up = new THREE.Vector3(0, 1, 0);
  const tube = (pts, rad, flex) => { const S = rad[0] > .05 ? 12 : rad[0] > .015 ? 7 : 4, b0 = P.length / 3; for (let i = 0; i < pts.length; i++) { const d = new THREE.Vector3().subVectors(pts[Math.min(i + 1, pts.length - 1)], pts[Math.max(i - 1, 0)]).normalize(), a = Math.abs(d.y) < .9 ? up : new THREE.Vector3(1, 0, 0), x = new THREE.Vector3().crossVectors(d, a).normalize(), y = new THREE.Vector3().crossVectors(d, x); for (let k = 0; k < S; k++) { const t = k / S * Math.PI * 2, n = x.clone().multiplyScalar(Math.cos(t)).addScaledVector(y, Math.sin(t)), rr = rad[i] * (1 + (rad[i] > .04 ? .16 * Math.sin(t * 3 + i * .7) + .1 * Math.sin(t * 7 + i) : 0)); P.push(pts[i].x + n.x * rr, pts[i].y + n.y * rr, pts[i].z + n.z * rr); N.push(n.x, n.y, n.z); K.push(flex[i]); } } for (let i = 0; i < pts.length - 1; i++) for (let k = 0; k < S; k++) { const a = b0 + i * S + k, b = b0 + i * S + (k + 1) % S; F.push(a, b, a + S, b, b + S, a + S); } };
  const grow = (p, d, r, len, lv, fl) => { const n = lv === 0 ? 34 : lv < 3 ? 12 : 5, J = lv === 0 ? .42 : lv < 3 ? .75 : 1, pts = [p.clone()], rad = [r], fx = [fl]; let q = p.clone(), v = d.clone(); for (let i = 1; i <= n; i++) { v.x += ((R() - .5) * .34 + .05 * (lv ? 1.3 : .75)) * J; v.y += ((R() - .5) * .22 + .03) * J; v.z += (R() - .5) * .34 * J; v.normalize(); q = q.clone().addScaledVector(v, len / n); pts.push(q); rad.push(r * (1 - (lv === 0 ? .72 : .8) * i / n)); fx.push(fl + (lv + 1) * .035 * i / n * len); }
    if (lv === 0) for (let i = 0; i < 9; i++) rad[i] *= 1 + .8 * Math.pow(1 - i / 9, 2.4); tube(pts, rad, fx); if (lv >= 6 || r < .0028) return; const kids = lv === 0 ? 7 : lv < 3 ? 5 : 3 + (R() > .5 ? 1 : 0); for (let k = 0; k < kids; k++) { const f = lv === 0 ? .42 + .58 * (k + R() * .5) / kids : .25 + .75 * (k + R() * .6) / kids, i = Math.min(n - 1, Math.floor(f * n)), a = R() * Math.PI * 2, sp = .5 + R() * .5, dv = new THREE.Vector3().subVectors(pts[i + 1], pts[i]).normalize(), x = new THREE.Vector3(Math.cos(a), .25, Math.sin(a)), nd = dv.multiplyScalar(1 - sp * .55).addScaledVector(x, sp).normalize(); grow(pts[i], nd, Math.max(rad[i] * (.55 + R() * .2), r * .3), len * (.5 + R() * .24), lv + 1, fx[i]); } };
  grow(new THREE.Vector3(0, -.15, 0), new THREE.Vector3(-.22, 1, .06).normalize(), .17, 4.3, 0, 0);
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('rest', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('aK', new THREE.Float32BufferAttribute(K, 1)); g.setIndex(F);
  const m = patch(new THREE.MeshStandardMaterial({ color: new THREE.Color(.035, .03, .027), roughness: .92 }), sys, { cell: .12, bump: .012, bumpScale: 22, uniforms: windU, vertPars: 'attribute float aK; uniform float uWT, uWind;', vert: `{ float w=aK*uWind*(.35+.4*sin(uWT*1.7+rest.y*.6)+.22*sin(uWT*4.3+rest.x*2.+rest.z*3.)); transformed.x+=w*.5; transformed.z+=w*.18; }`, coneCell: .15 });
  const t = new THREE.Mesh(g, m); t.castShadow = true; t.receiveShadow = true; t.frustumCulled = false; return t;
}
