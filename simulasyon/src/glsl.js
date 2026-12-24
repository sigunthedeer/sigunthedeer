export const NOISE = /* glsl */`
#ifndef PI
#define PI 3.14159265359
#endif
float hash11(float p){ p=fract(p*.1031); p*=p+33.33; p*=p+p; return fract(p); }
float hash12(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash13(vec3 p){ p=fract(p*.1031); p+=dot(p,p.zyx+31.32); return fract((p.x+p.y)*p.z); }
vec2 hash22(vec2 p){ vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973)); q+=dot(q,q.yzx+33.33); return fract((q.xx+q.yz)*q.zy); }
vec3 hash33(vec3 p){ p=fract(p*vec3(.1031,.1030,.0973)); p+=dot(p,p.yxz+33.33); return fract((p.xxy+p.yxx)*p.zyx); }
float vnoise(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*f*(f*(f*6.-15.)+10.); return mix(mix(hash12(i),hash12(i+vec2(1,0)),f.x),mix(hash12(i+vec2(0,1)),hash12(i+vec2(1,1)),f.x),f.y); }
float vnoise(vec3 p){ vec3 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(mix(hash13(i),hash13(i+vec3(1,0,0)),f.x),mix(hash13(i+vec3(0,1,0)),hash13(i+vec3(1,1,0)),f.x),f.y),mix(mix(hash13(i+vec3(0,0,1)),hash13(i+vec3(1,0,1)),f.x),mix(hash13(i+vec3(0,1,1)),hash13(i+vec3(1,1,1)),f.x),f.y),f.z); }
float fbm(vec2 p,int o){ float a=.5,s=0.; mat2 m=mat2(1.6,1.2,-1.2,1.6); for(int i=0;i<o;i++){ s+=a*vnoise(p); p=m*p+17.3; a*=.5; } return s; }
float fbm(vec3 p,int o){ float a=.5,s=0.; for(int i=0;i<o;i++){ s+=a*vnoise(p); p=p*2.03+vec3(7.1,3.3,5.7); p.xz=mat2(.8,.6,-.6,.8)*p.xz; a*=.5; } return s; }
`;

// Önceden pişmiş, döşenebilir fbm dokusu: R,G iki bağımsız fbm, B düz gürültü, A sırtlı
export const NTEX = /* glsl */`uniform sampler2D uNoise; float nt(vec2 p){ return texture(uNoise,p/16.).r; } float nt2(vec2 p){ return texture(uNoise,p/16.).g; } float nv(vec2 p){ return texture(uNoise,p/16.).b; }`;
export const NTEX_BAKE = /* glsl */`${NOISE}
float pv(vec2 p,float P){ vec2 i=floor(p),f=fract(p); f=f*f*f*(f*(f*6.-15.)+10.); vec2 a=mod(i,P),b=mod(i+1.,P); return mix(mix(hash12(a),hash12(vec2(b.x,a.y)),f.x),mix(hash12(vec2(a.x,b.y)),hash12(b),f.x),f.y); }
void main(){ vec2 u=vUv*16.; float a=.5,r=0.,g=0.,P=16.,d=0.; for(int i=0;i<6;i++){ float n=pv(u+.37,P); r+=a*n; g+=a*pv(u+vec2(3.1,7.7)*1.,P); d+=a*(1.-abs(2.*n-1.)); u*=2.; P*=2.; a*=.5; } o=vec4(r,g,pv(vUv*16.,16.),d); }`;
