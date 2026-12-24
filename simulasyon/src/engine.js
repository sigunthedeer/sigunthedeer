// Çevrimdışı film motoru: her kareyi N alt örnekle biriktirir.
// Alt örnekler aynı anda kenar yumuşatma, hareket bulanıklığı, alan derinliği ve yumuşak gölge sağlar.
import * as THREE from 'three';
import { NOISE } from './glsl.js';

const FSQ = /* glsl */`out vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }`;
const mat = (frag, uniforms, extra = {}) => new THREE.ShaderMaterial({
  glslVersion: THREE.GLSL3, vertexShader: FSQ, uniforms, depthTest: false, depthWrite: false, ...extra,
  fragmentShader: `precision highp float; precision highp sampler2D; in vec2 vUv; out vec4 o;\n${frag}`,
});
const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };

export class Engine {
  constructor(w, h) {
    this.w = w; this.h = h;
    const r = this.renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
    r.setPixelRatio(1); r.setSize(w, h, false); r.outputColorSpace = THREE.LinearSRGBColorSpace; r.toneMapping = THREE.NoToneMapping;
    r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; r.info.autoReset = true;
    const rt = (W, H, type = THREE.HalfFloatType, o = {}) => new THREE.WebGLRenderTarget(W, H, { type, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false, ...o });
    this.rt = rt;
    this.sets = {}; this.setScale(1);
    this.bloom = []; let bw = w, bh = h;
    for (let i = 0; i < 7; i++) { bw = Math.max(2, bw >> 1); bh = Math.max(2, bh >> 1); this.bloom.push([rt(bw, bh), rt(bw, bh)]); }
    this.out = rt(w, h, THREE.UnsignedByteType);
    this.cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); this.quad.frustumCulled = false;
    this.qs = new THREE.Scene(); this.qs.add(this.quad);
    this.mAdd = mat(`uniform sampler2D t; uniform float w, clampV; void main(){ vec4 c = texture(t, vUv); c.rgb = min(max(c.rgb, 0.), vec3(clampV)); if(any(isnan(c))) c = vec4(0.); o = vec4(c.rgb*w, w); }`,
      { t: { value: null }, w: { value: 1 }, clampV: { value: 60 } }, { transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendEquation: THREE.AddEquation, premultipliedAlpha: true });
    this.mDown = mat(`uniform sampler2D t; uniform vec2 px; void main(){ vec3 s = vec3(0.);
      vec3 a=texture(t,vUv+px*vec2(-1,-1)).rgb,b=texture(t,vUv+px*vec2(1,-1)).rgb,c=texture(t,vUv+px*vec2(-1,1)).rgb,d=texture(t,vUv+px*vec2(1,1)).rgb;
      s=(a+b+c+d)*.125; s+=(texture(t,vUv+px*vec2(-2,-2)).rgb+texture(t,vUv+px*vec2(2,-2)).rgb+texture(t,vUv+px*vec2(-2,2)).rgb+texture(t,vUv+px*vec2(2,2)).rgb)*.03125;
      s+=(texture(t,vUv+px*vec2(0,-2)).rgb+texture(t,vUv+px*vec2(0,2)).rgb+texture(t,vUv+px*vec2(-2,0)).rgb+texture(t,vUv+px*vec2(2,0)).rgb)*.0625; s+=texture(t,vUv).rgb*.125; o=vec4(s,1.); }`,
      { t: { value: null }, px: { value: new THREE.Vector2() } });
    this.mUp = mat(`uniform sampler2D t, base; uniform vec2 px; uniform float k; void main(){ vec3 s=vec3(0.);
      for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){ float w=(x==0?2.:1.)*(y==0?2.:1.)/16.; s+=texture(t,vUv+px*vec2(x,y)).rgb*w; } o=vec4(mix(texture(base,vUv).rgb, s, k),1.); }`,
      { t: { value: null }, base: { value: null }, px: { value: new THREE.Vector2() }, k: { value: .7 } });
    this.ov = document.createElement('canvas'); this.ov.width = w; this.ov.height = h; this.ctx = this.ov.getContext('2d');
    this.ovTex = new THREE.CanvasTexture(this.ov); this.ovTex.colorSpace = THREE.NoColorSpace; this.ovTex.premultiplyAlpha = true; this.ovTex.generateMipmaps = false; this.ovTex.minFilter = THREE.LinearFilter;
    this.defaults = { exposure: 1.3, bloom: .07, halation: .035, vignette: .35, grain: .028, ca: .00018, sat: 1.06, contrast: 1.08, lift: [0, 0, 0], gain: [1, 1, 1], fade: 0, fadeColor: [0, 0, 0], bars: 0, glitch: 0, pixel: 0, overlayMix: 1, sharpen: .25, agx: 1 };
    const pu = {}; for (const [k, v] of Object.entries(this.defaults)) pu[k] = { value: Array.isArray(v) ? new THREE.Vector3(...v) : v };
    this.mFinal = mat(`${NOISE}
      uniform sampler2D t, b0, b1, ov; uniform vec2 res; uniform float time, exposure, bloom, halation, vignette, grain, ca, sat, contrast, fade, bars, glitch, pixel, overlayMix, sharpen, agx; uniform vec3 lift, gain, fadeColor;
      vec3 agxT(vec3 v){ const mat3 a=mat3(.842479062253094,.0423282422610123,.0423756549057051,.0784335999999992,.878468636469772,.0784336,.0792237451477643,.0791661274605434,.879142973793104);
        v=a*max(v,1e-10); v=clamp((log2(v)+12.47393)/(4.026069+12.47393),0.,1.); vec3 x2=v*v,x4=x2*x2; v=15.5*x4*x2-40.14*x4*v+31.96*x4-6.868*x2*v+.4298*x2+.1191*v-.00232;
        v=mix(vec3(dot(v,vec3(.2126,.7152,.0722))), pow(max(v,0.),vec3(1.28)), 1.28);
        const mat3 i=mat3(1.19687900512017,-.0528968517574562,-.0529716355144438,-.0980208811401368,1.15190312990417,-.0980434501171241,-.0990297440797205,-.0989611768448433,1.15107367264116); return i*v; }
      uniform vec2 sres; uniform float cubic;
      vec3 tex(vec2 u){ if(cubic<.5) return texture(t,u).rgb; vec2 p=u*sres-.5,f=fract(p); p=floor(p); vec2 w0=f*(-.5+f*(1.-.5*f)),w1=1.+f*f*(-2.5+1.5*f),w2=f*(.5+f*(2.-1.5*f)),w3=f*f*(-.5+.5*f); vec2 w12=w1+w2; vec2 t0=(p-.5)/sres,t3=(p+2.5)/sres,t12=(p+.5+w2/w12)/sres;
        vec3 c=texture(t,vec2(t12.x,t0.y)).rgb*w12.x*w0.y+texture(t,vec2(t0.x,t12.y)).rgb*w0.x*w12.y+texture(t,t12).rgb*w12.x*w12.y+texture(t,vec2(t3.x,t12.y)).rgb*w3.x*w12.y+texture(t,vec2(t12.x,t3.y)).rgb*w12.x*w3.y; return max(c/(1.-w0.x*w0.y-w3.x*w0.y-w0.x*w3.y-w3.x*w3.y),0.); }
      void main(){ vec2 uv=vUv; 
        if(glitch>0.){ float ln=floor(uv.y*res.y/ (6.+20.*hash11(floor(time*24.)))); float r=hash12(vec2(ln,floor(time*24.))); if(r>1.-glitch*.6) uv.x=fract(uv.x+(hash12(vec2(ln*7.1,floor(time*24.)))-.5)*.25*glitch); }
        if(pixel>1.){ vec2 g=res/pixel; uv=(floor(uv*g)+.5)/g; }
        vec2 d=uv-.5; float r2=dot(d,d); vec2 off=d*ca*(1.+4.*r2)*4.;
        vec3 c=vec3(tex(uv+off).r, tex(uv).g, tex(uv-off).b);
        if(sharpen>0. && pixel<=1.){ vec2 p=1./sres; vec3 n=(tex(uv+vec2(p.x,0))+tex(uv-vec2(p.x,0))+tex(uv+vec2(0,p.y))+tex(uv-vec2(0,p.y)))*.25; vec3 k=c-n; c=max(c+clamp(k*sharpen,-c*.25,c*.25+.002),0.); }
        c=mix(c,texture(b0,uv).rgb,bloom); c+=texture(b1,uv).rgb*halation*vec3(1.,.28,.1);
        c*=exposure; c*=mix(1.,smoothstep(1.15,.15,length(d*vec2(1.,.82))*1.25),vignette);
        c=agx>=1.?agxT(c):mix(pow(max(c,0.),vec3(1./2.2)),agxT(c),agx); c=max(c,0.); c=c*gain+lift*(1.-c); c=mix(vec3(dot(c,vec3(.2126,.7152,.0722))),c,sat); c=mix(vec3(.18),c,contrast);
        c=mix(c,fadeColor,fade);
        float g=(hash12(gl_FragCoord.xy+fract(time*7.13)*913.)+hash12(gl_FragCoord.xy*1.37+fract(time*3.77)*577.)-1.); float l=dot(c,vec3(.33)); c+=g*grain*(.25+1.1*sqrt(max(l,0.))*(1.-l*.6));
        if(bars>0.){ float b=bars; if(vUv.y<b||vUv.y>1.-b) c=vec3(0.); }
        vec4 v=texture(ov,vUv)*overlayMix; c=c*(1.-v.a)+v.rgb;
        c+=(hash12(gl_FragCoord.xy*.73+time)-.5)/255.; o=vec4(clamp(c,0.,1.),1.); }`,
      { t: { value: null }, b0: { value: null }, b1: { value: null }, ov: { value: this.ovTex }, res: { value: new THREE.Vector2(w, h) }, sres: { value: new THREE.Vector2(w, h) }, cubic: { value: 0 }, time: { value: 0 }, ...pu });
    this.buf = new Uint8Array(w * h * 4);
  }
  // Metin her zaman tam çözünürlükte; ağır sahneler daha küçük tamponda birikir
  setScale(k) { const w = Math.round(this.w * k / 2) * 2, h = Math.round(this.h * k / 2) * 2, s = this.sets[k] ||= { scene: this.rt(w, h, THREE.HalfFloatType, { depthBuffer: true }), acc: this.rt(w, h, THREE.FloatType) }; this.scene = s.scene; this.acc = s.acc; this.sw = w; this.sh = h; }
  pass(m, target) { this.quad.material = m; this.renderer.setRenderTarget(target); this.renderer.render(this.qs, this.cam); }
  // Sahnenin tek alt örneği
  sub(shot, cam, i, n) {
    const r = this.renderer; cam.updateMatrixWorld(true); cam.updateProjectionMatrix();
    const jx = halton(i + 1, 2) - .5, jy = halton(i + 1, 3) - .5, P = cam.projectionMatrix.elements;
    const ap = shot.dof?.aperture || 0;
    if (ap > 0) {
      const a = halton(i + 1, 5) * Math.PI * 2, q = Math.sqrt(halton(i + 1, 7)) * ap, lx = Math.cos(a) * q, ly = Math.sin(a) * q, d = shot.dof.focus;
      const e = cam.matrixWorld.elements; e[12] += e[0] * lx + e[4] * ly; e[13] += e[1] * lx + e[5] * ly; e[14] += e[2] * lx + e[6] * ly;
      cam.matrixWorldInverse.copy(cam.matrixWorld).invert(); P[8] -= P[0] * lx / d; P[9] -= P[5] * ly / d;
    }
    P[8] += jx * 2 * 1.1 / this.sw; P[9] += jy * 2 * 1.1 / this.sh; cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
    cam.matrixAutoUpdate = false; cam.matrixWorldAutoUpdate = false;
    r.setRenderTarget(this.scene); r.setClearColor(shot.clear ?? 0x000000, 1); r.clear(); r.render(shot.scene, cam);
    cam.matrixAutoUpdate = true; cam.matrixWorldAutoUpdate = true;
  }
  frame(shot, t, { samples = 8, shutter = .5, fps = 24 } = {}) {
    const r = this.renderer, n = Math.max(1, Math.round(samples * (typeof shot.sampleScale === 'function' ? shot.sampleScale(t) : shot.sampleScale || 1))); this.setScale(shot.scale || 1); shot.begin?.(t, this);
    r.setRenderTarget(this.acc); r.setClearColor(0, 0); r.clear(); r.autoClear = false;
    for (let i = 0; i < n; i++) {
      const s = (i + .5) / n - .5; shot.update(t + s * shutter / fps, i, n); this.sub(shot, shot.camera, i, n);
      this.mAdd.uniforms.t.value = this.scene.texture; this.mAdd.uniforms.w.value = 1 / n; this.pass(this.mAdd, this.acc);
    }
    shot.update(t, 0, n);
    let src = this.acc; this.bloom.forEach(([a], i) => { this.mDown.uniforms.t.value = src.texture; this.mDown.uniforms.px.value.set(1 / src.width, 1 / src.height); this.pass(this.mDown, a); src = a; });
    let up = this.bloom[6][0]; for (let i = 5; i >= 0; i--) { const [a, b] = this.bloom[i], u = this.mUp.uniforms; u.t.value = up.texture; u.base.value = a.texture; u.px.value.set(1 / up.width, 1 / up.height); u.k.value = .72; this.pass(this.mUp, b); up = b; }
    const u = this.mFinal.uniforms, post = { ...this.defaults, ...(typeof shot.post === 'function' ? shot.post(t) : shot.post) };
    for (const k in this.defaults) Array.isArray(post[k]) ? u[k].value.set(...post[k]) : u[k].value = post[k];
    const c = this.ctx; c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = 1; c.clearRect(0, 0, this.w, this.h); c.scale(this.w / 1920, this.h / 1080);
    this.overlay?.(c, t, shot); this.ovTex.needsUpdate = true;
    u.t.value = this.acc.texture; u.sres.value.set(this.sw, this.sh); u.cubic.value = this.sw === this.w ? 0 : 1; u.b0.value = this.bloom[0][1].texture; u.b1.value = this.bloom[2][1].texture; u.time.value = t;
    this.pass(this.mFinal, this.out); r.autoClear = true;
    r.readRenderTargetPixels(this.out, 0, 0, this.w, this.h, this.buf); r.setRenderTarget(null); return this.buf;
  }
}
export { mat as quadMaterial, halton };
