// "Sistem" katmanı: dünyadaki her malzemeye tel kafes, bakış konisi, doku kaybı gibi hata ayıklama görünümleri ekler.
import * as THREE from 'three';
import { NOISE } from './glsl.js';
export const ACCENT = new THREE.Color(1.0, .16, .02);

export const newSys = () => ({
  uSky: { value: null }, uTime: { value: 0 }, uMoonDir: { value: new THREE.Vector3(.16, .2, -1).normalize() }, uMoonCol: { value: new THREE.Color(1.0, .8, .6) }, uMoonOn: { value: 1 }, uSkyOn: { value: 1 }, uFog: { value: .00042 }, uFogOn: { value: 1 },
  uDry: { value: 0 }, uDip: { value: 0 }, uWire: { value: 0 }, uWireCol: { value: new THREE.Color(.55, .75, .9) }, uCell: { value: .5 }, uVoid: { value: 0 },
  uConeOn: { value: 0 }, uConeO: { value: new THREE.Vector3() }, uConeA: { value: 0 }, uConeW: { value: .55 }, uConeR: { value: 400 }, uConeCol: { value: ACCENT.clone() },
});
export const SYS_PARS = /* glsl */`
uniform sampler2D uSky; uniform float uTime, uMoonOn, uSkyOn, uFog, uFogOn, uVoid, uDry, uDip; uniform vec3 uMoonDir, uMoonCol;
uniform float uConeOn, uConeA, uConeW, uConeR; uniform vec3 uConeO, uConeCol;
vec4 skyTex(vec3 d){ float u=atan(d.x,-d.z)/(2.*PI)+.5, v=clamp(asin(clamp(d.y,0.,1.))/(.5*PI),0.,1.); return textureLod(uSky, vec2(u,pow(v,.6)),0.); }
vec3 skyGrad(float y){ y=max(y,0.); vec3 c=mix(vec3(.024,.038,.066),vec3(.098,.058,.068),smoothstep(.0,.085,y)); c=mix(c,vec3(.040,.066,.118),smoothstep(.07,.26,y)); c=mix(c,vec3(.006,.013,.036),smoothstep(.2,.85,y)); return c; }
vec3 moonGlow(vec3 d){ float m=max(dot(d,uMoonDir),0.); return uMoonCol*uMoonOn*(.5*pow(m,420.)+.11*pow(m,40.)+.035*pow(m,7.)); }
vec3 skyBase(vec3 d){ vec3 c=skyGrad(d.y)*(.35+.65*uMoonOn)+moonGlow(d); vec4 k=skyTex(d); vec3 cl=skyGrad(d.y*.5+.05)*.9*k.b*(.3+.7*uMoonOn)+uMoonCol*uMoonOn*k.g*.62; return (c*k.r+cl)*uSkyOn; }
vec3 hazeCol(vec3 d){ return (skyGrad(.03+max(d.y,0.)*.4)*(.35+.65*uMoonOn)+moonGlow(normalize(vec3(d.x,max(d.y,.02),d.z)))*.55)*uSkyOn; }
float coneEdge(vec3 p){ vec2 q=p.xz-uConeO.xz; float a=atan(q.x,-q.y)-uConeA; a=mod(a+PI,2.*PI)-PI; float r=length(q); return max(min((uConeW-abs(a))*r, uConeR-r), p.y>2.?4.6-r:-1.); }
float coneCut(vec3 p, float g){ if(uConeOn<.5) return 0.; float e=coneEdge(p); vec3 c=floor(p/g); float n=hash13(c+3.); float edge=e/(g*3.)-n*1.6; if(edge<0.) discard; return smoothstep(.5,.0,edge); }
`;
export const WIRE = /* glsl */`
uniform float uWire, uCell; uniform vec3 uWireCol;
float gline(float x,float w){ float f=fwidth(x)+1e-6; float d=abs(fract(x-.5)-.5)/f; return (1.-smoothstep(w-.5,w+.5,d))*clamp(1.3-f*1.6,0.,1.); }
float wire3(vec3 p, vec3 n, float cell){ vec3 q=p/cell; n=abs(n); float a=0.; if(n.x<.95) a=max(a,gline(q.x,.9)); if(n.y<.95) a=max(a,gline(q.y,.9)); if(n.z<.95) a=max(a,gline(q.z,.9)); return a; }
float wire2(vec2 p, float cell){ vec2 q=p/cell; return max(max(gline(q.x,.8),gline(q.y,.8)),gline(q.x+q.y,.7)*.55); }
`;
// MeshStandardMaterial'a sistem katmanı ekle
export function patch(mat, sys, { cell = .05, planar = false, bump = 0, bumpScale = 60, vertPars = '', vert = '', fragPars = '', frag = '', color = '', coneCell = .35, uniforms = {}, rough = '' } = {}) {
  mat.onBeforeCompile = s => {
    Object.assign(s.uniforms, sys, uniforms);
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${NOISE}\nuniform float uTime; attribute vec3 rest; varying vec3 vW; varying vec3 vR; varying vec3 vWN; ${vertPars}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n vR = ${mat.userData.noRest ? 'position' : 'rest'}; ${vert}`)
      .replace('#include <project_vertex>', `#include <project_vertex>\n vec4 wp_ = vec4(transformed,1.);
        #ifdef USE_INSTANCING\n wp_ = instanceMatrix*wp_;\n #endif\n wp_ = modelMatrix*wp_; vW = wp_.xyz; vWN = normalize(mat3(modelMatrix)*objectNormal);`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${NOISE}\n${SYS_PARS}\n${WIRE}\n varying vec3 vW; varying vec3 vR; varying vec3 vWN; ${fragPars}`)
      .replace('#include <color_fragment>', `#include <color_fragment>\n float coneE_=coneCut(vW, ${coneCell.toFixed(3)}); ${color}`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>\n ${rough}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n ${bump ? `{ vec3 bp=vR*${bumpScale.toFixed(1)}; float b0=fbm(bp,3); vec3 dx=dFdx(vW), dy=dFdy(vW); float bx=dFdx(b0), by=dFdy(b0); vec3 nn=inverseTransformDirection(normal,viewMatrix); vec3 r1=cross(dy,nn), r2=cross(nn,dx); float dt=dot(dx,r1); vec3 g=sign(dt)*(bx*r1+by*r2); nn=normalize(abs(dt)*nn-g*${bump.toFixed(5)}); normal=normalize((viewMatrix*vec4(nn,0.)).xyz); }` : ''}`)
      .replace('#include <opaque_fragment>', `${frag}
        { float dist_=length(vW-cameraPosition); vec3 dir_=(vW-cameraPosition)/dist_; float f_=1.-exp(-pow(dist_*uFog,1.15)); outgoingLight=mix(outgoingLight,hazeCol(dir_),f_*uFogOn); }
        if(uWire>0.){ float l_=${planar ? 'wire2(vW.xz,uCell)' : `wire3(vR,normalize(vWN),${cell.toFixed(4)})`}; vec3 w_=vec3(.0015,.002,.003)+uWireCol*l_*1.1; outgoingLight=mix(outgoingLight,w_,uWire); }
        outgoingLight+=uConeCol*coneE_*1.6;
        #include <opaque_fragment>`);
  };
  mat.customProgramCacheKey = () => [cell, planar, bump, bumpScale, vertPars, vert, frag, color, coneCell, rough].join('|');
  return mat;
}
