// HDR pipeline: MSAA scene, two-radius ambient occlusion, shadow-mapped light shafts, cloud immersion,
// optional depth of field, restrained bloom, screen-space sun rays, lens touches, filmic tone map and grade.
import * as THREE from 'three';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { ATMOSPHERE_GLSL, SUN_DIR } from './atmosphere.js';
import { SEA_HEIGHT_GLSL } from './clouds.js';
import { createDof } from './dof.js';

const VERT = 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.0,1.0); }';
const make = (frag, uniforms, extra = {}) => new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: `varying vec2 vUv;\n${frag}`, uniforms, depthTest: false, depthWrite: false, ...extra });
const u = (value = null) => ({ value });
const IGN = 'float ign(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(0.06711056,0.00583715)))); }';
// is the sun on this point? (the island's shadow cascades; needs tShadow, uShadowMat, uRect and uSplit)
const SUNLIT = `
float sunLit(vec3 p, float viewDepth){
  for(int i = viewDepth<uSplit ? 1 : 2; i<3; i++){
    vec4 c=uShadowMat[i]*vec4(p,1.0); vec4 r=uRect[i];
    if(c.x>r.x && c.y>r.y && c.x<r.z && c.y<r.w && c.z<1.0) return texture(tShadow, vec3(c.xy, c.z-0.0003));
  }
  return 1.0;
}`;

const AO_FRAG = `
uniform sampler2D tDepth; uniform mat4 uProjInv; uniform vec2 uSize; uniform float uProj;
${IGN}
// snap to full-resolution texel centres: sampling on a texel border makes stripes
vec3 viewPos(vec2 uv){ vec2 full=vec2(textureSize(tDepth,0)); ivec2 ij=ivec2(clamp(floor(uv*full),vec2(0.0),full-1.0)); uv=(vec2(ij)+0.5)/full; float d=texelFetch(tDepth,ij,0).x; vec4 p=uProjInv*vec4(uv*2.0-1.0,d*2.0-1.0,1.0); return p.xyz/p.w; }
float ring(vec3 P, vec3 N, float radius, int count, float rot){
  float rpx=clamp(radius*uProj*uSize.y*0.5/(-P.z), 3.0, 110.0), occ=0.0;
  for(int i=0;i<count;i++){
    float k=(float(i)+0.5)/float(count), a=rot+float(i)*2.399963;
    vec3 v=viewPos(vUv+vec2(cos(a),sin(a))*sqrt(k)*rpx/uSize)-P; float vv=dot(v,v);
    float range=max(0.0,1.0-vv/(radius*radius*2.2));
    occ+=max(0.0,dot(v,N)-0.02-(-P.z)*0.0016)*range/(vv+0.04*radius);
  }
  return occ*radius/float(count);
}
void main(){
  float d=textureLod(tDepth,vUv,0.0).x;
  if(d>=0.99999){ gl_FragColor=vec4(1.0,1e4,0.0,1.0); return; }
  vec3 P=viewPos(vUv);
  vec2 px=1.0/uSize;
  vec3 l=viewPos(vUv-vec2(px.x,0.0))-P, r=viewPos(vUv+vec2(px.x,0.0))-P, b=viewPos(vUv-vec2(0.0,px.y))-P, t=viewPos(vUv+vec2(0.0,px.y))-P;
  vec3 ddx=abs(l.z)<abs(r.z)?-l:r, ddy=abs(b.z)<abs(t.z)?-b:t;
  vec3 N=normalize(cross(ddx,ddy));
  float rot=ign(gl_FragCoord.xy)*6.2831853;
  float contact=ring(P,N,1.3,11,rot), broad=ring(P,N,6.5,8,rot+1.7);
  float ao=clamp(1.0-contact*2.7,0.0,1.0)*clamp(1.0-broad*1.25,0.35,1.0);
  gl_FragColor=vec4(ao,min(-P.z,1e4),0.0,1.0);
}`;
const AO_BLUR = `
uniform sampler2D tAo; uniform vec2 uTexel;
void main(){
  vec2 c=textureLod(tAo,vUv,0.0).xy; float sum=0.0, w=0.0;
  for(int y=-2;y<2;y++) for(int x=-2;x<2;x++){
    vec2 s=textureLod(tAo,vUv+(vec2(x,y)+0.5)*uTexel,0.0).xy;
    float k=max(0.0,1.0-abs(s.y-c.y)/(0.04*c.y+0.15));
    sum+=s.x*k; w+=k;
  }
  gl_FragColor=vec4(w>0.0?sum/w:c.x, c.y, 0.0, 1.0);
}`;

// air between the camera and the surface, marched through the sun's shadow cascades
const VOL = `
uniform sampler2D tDepth; uniform highp sampler2DShadow tShadow; uniform mat4 uProjInv, uViewInv, uShadowMat[3]; uniform vec4 uRect[3]; uniform float uSplit, uMax;
${IGN}
${SUNLIT}
void main(){
  float d=textureLod(tDepth,vUv,0.0).x;
  vec4 p=uProjInv*vec4(vUv*2.0-1.0,d*2.0-1.0,1.0); vec3 vp=p.xyz/p.w;
  vec3 ro=uViewInv[3].xyz, rel=mat3(uViewInv)*vp; float dist=length(rel); vec3 rd=rel/dist;
  float cosView=-vp.z/dist;
  float end=d<0.99999 ? min(dist,uMax) : uMax;
  float jit=ign(gl_FragCoord.xy), lit=0.0, total=0.0, dust=0.0;
  // from a rooftop or the air the street dust would only veil the town, so it thins as the eye climbs
  float eyeLevel=exp(-max(ro.y-8.0,0.0)/10.0);
  for(int i=0;i<30;i++){
    float s=(float(i)+jit)/30.0;
    float t=end*s*(0.35+0.65*s), dt=end*(0.35+1.30*s)/30.0;
    vec3 q=ro+rd*t;
    float rho=(0.00105*exp(-clamp(q.y,-10.0,260.0)/42.0)+0.00010)*smoothstep(2.0,24.0,t)*smoothstep(-90.0,-30.0,q.y);
    float vis=sunLit(q, t*cosView);
    lit+=rho*dt*vis; total+=rho*dt;
    // low dust in the streets and under the trees, near the eye only: it is what draws the beams
    float low=0.0038*exp(-max(q.y-1.0,0.0)/8.0)*smoothstep(3.0,22.0,t)*(1.0-smoothstep(55.0,150.0,t))*smoothstep(-20.0,-2.0,q.y);
    dust+=low*eyeLevel*dt*vis;
  }
  gl_FragColor=vec4(lit,total,d<0.99999 ? min(-vp.z,1e4) : 1e4,dust);
}`;
const VOL_BLUR = `
uniform sampler2D tSrc; uniform vec2 uTexel;
void main(){
  vec3 c=textureLod(tSrc,vUv,0.0).xyz; vec3 sum=vec3(0.0); float w=0.0;
  for(int y=-2;y<2;y++) for(int x=-2;x<2;x++){
    vec4 s=textureLod(tSrc,vUv+(vec2(x,y)+0.5)*uTexel,0.0);
    float k=max(0.02,1.0-abs(s.z-c.z)/(0.08*c.z+0.5));
    sum+=s.xyw*k; w+=k;
  }
  gl_FragColor=vec4(sum.xy/w, c.z, sum.z/w);
}`;

const COMBINE = `
uniform sampler2D tColor, tDepth, tAo, tVol, uHeight; uniform mat4 uProjInv, uViewInv; uniform float uAo, uShafts, uTime;
uniform highp sampler2DShadow tShadow; uniform mat4 uShadowMat[3], uView, uProj; uniform vec4 uRect[3]; uniform float uSplit, uRim, uFan;
uniform vec2 uPx;
${ATMOSPHERE_GLSL}
${SEA_HEIGHT_GLSL}
${SUNLIT}
// 1 / view depth, 0 for the sky: linear across a flat surface on screen, so only real edges bend it
float invZ(vec2 uv){
  ivec2 size=textureSize(tDepth,0);
  float d=texelFetch(tDepth, ivec2(clamp(uv,0.0,0.99999)*vec2(size)), 0).x;
  if(d>=0.99999) return 0.0;
  vec4 p=uProjInv*vec4(0.0,0.0,d*2.0-1.0,1.0);
  return -p.w/p.z;
}
// A golden edge on the side of a shape that faces the sun, wherever something farther shows behind it.
// Normals cannot do this for flat-shaded heads, roof lips and bowls on a counter; depth can.
float rimEdge(vec3 vp){
  float z=-vp.z;
  vec3 L=mat3(uView)*SUN_DIRECTION;
  vec4 a=uProj*vec4(vp,1.0), b=uProj*vec4(vp+L*z*0.03,1.0);
  vec2 dir=(b.xy/b.w-a.xy/a.w)/uPx;
  dir=normalize(dir/max(length(dir),1e-4)+vec2(0.0,0.6));
  // pixel limits are those of a 1080p frame, so a supersampled or 4K capture draws the same edge
  float res=1.0/(uPx.y*1080.0);
  float w=clamp(uProj[1][1]*0.5/uPx.y*0.028/z, 1.3*res, 5.0*res);
  float iz=1.0/z, thr=0.07+0.018*z;
  float o=invZ(vUv-dir*w*uPx), edge=0.0;
  for(int i=0;i<2;i++){
    float s=invZ(vUv+dir*w*(i==0?1.0:0.45)*uPx);
    float jump=min(iz-s, 2.0*iz-s-o)*z*z;
    edge+=0.5*smoothstep(thr, thr*2.4, jump);
  }
  return edge;
}
void main(){
  vec2 q=vUv-0.5;
  vec2 ca=q*dot(q,q)*0.0016; // lens: a breath of colour fringing at the far corners
  vec3 c=vec3(texture2D(tColor,vUv-ca).r, texture2D(tColor,vUv).g, texture2D(tColor,vUv+ca).b);
  float d=texelFetch(tDepth,ivec2(gl_FragCoord.xy),0).x;
  vec4 p=uProjInv*vec4(vUv*2.0-1.0,d*2.0-1.0,1.0); vec3 vp=p.xyz/p.w;
  bool solid=d<0.99999;
  if(solid){
    if(uAo>0.0){
      float lum=dot(c,vec3(0.2126,0.7152,0.0722));
      float ao=texture2D(tAo,vUv).r;
      // occlusion keeps some colour: deep violet rather than grey
      // ... and never crushes what is already dark
      c*=mix(vec3(1.0), mix(vec3(ao*ao*0.35+ao*0.65), vec3(ao), vec3(0.0,0.3,0.0))*vec3(1.0,0.97,1.08), uAo*(1.0-smoothstep(0.7,2.6,lum))*mix(0.55,1.0,smoothstep(0.0,0.09,lum)));
    }
    vec3 w=(uViewInv*vec4(vp,1.0)).xyz;
    float z=-vp.z;
    if(uRim>0.0 && z<240.0){
      float edge=rimEdge(vp);
      if(edge>0.0){
        float mu=dot(normalize(w-uViewInv[3].xyz), SUN_DIRECTION);
        // strongest against the light and where the sun itself lands; a soft edge of sky gold elsewhere
        float k=mix(0.34,1.0,smoothstep(-0.35,0.85,mu))*mix(0.55,1.0,sunLit(w+SUN_DIRECTION*0.8, z))*(1.0-smoothstep(80.0,240.0,z))*uRim;
        float lum=dot(c,vec3(0.2126,0.7152,0.0722));
        c+=vec3(1.0,0.55,0.18)*edge*k*(lum*0.95+0.18)*(1.0-smoothstep(0.55,1.7,lum));
      }
    }
    // whatever hangs below the cloud tops sinks into them
    if(w.y<-70.0){
      float below=seaHeight(w.xz)-w.y;
      vec3 mist=mix(vec3(0.66,0.33,0.36), vec3(0.135,0.115,0.290), smoothstep(0.0,45.0,below));
      c=mix(c, mist, smoothstep(-10.0,28.0,below)*0.96);
    }
  }
  if(uShafts>0.0){
    ivec2 size=textureSize(tVol,0);
    vec2 base=vUv*vec2(size)-0.5, f=fract(base); ivec2 ij=ivec2(floor(base));
    float z=solid ? min(-vp.z,1e4) : 1e4;
    vec3 sum=vec3(0.0); float w=0.0;
    for(int y=0;y<2;y++) for(int x=0;x<2;x++){
      vec4 s=texelFetch(tVol, clamp(ij+ivec2(x,y), ivec2(0), size-1), 0);
      float k=(x==0?1.0-f.x:f.x)*(y==0?1.0-f.y:f.y)/(0.02+abs(s.z-z)/(z+1.0));
      sum+=s.xyw*k; w+=k;
    }
    vec3 v=sum/max(w,1e-5);
    vec3 rd=normalize(mat3(uViewInv)*vp);
    float mu=dot(rd,SUN_DIRECTION);
    float phase=(1.0-0.30)/pow(1.30-1.095*mu,1.5)*0.105+0.19;
    // toward the sun the lit air separates further from the shadowed air, which is what makes a shaft
    float cut=mix(0.36,0.95,smoothstep(0.72,0.99,mu));
    c=max(c+vec3(1.0,0.52,0.19)*phase*((0.64+cut)*v.x-cut*v.y)*uShafts*(solid?1.0:0.6), c*0.68);
    c=max(c,vec3(0.0));
    c+=vec3(1.0,0.52,0.17)*min(phase,0.66)*v.z*1.45*uShafts;
  }
  // crepuscular rays fanning from the sun: they live in the far air, so near things are left alone
  vec3 ray=normalize(mat3(uViewInv)*vp);
  float muS=dot(ray,SUN_DIRECTION);
  if(uFan>0.0 && muS>0.15){
    vec3 sx=normalize(cross(vec3(0.0,1.0,0.0),SUN_DIRECTION)), sy=cross(SUN_DIRECTION,sx);
    float az=atan(dot(ray,sy), dot(ray,sx)), th=acos(min(muS,1.0));
    float fan=0.5+0.30*sin(az*5.0+1.3)+0.20*sin(az*11.0+2.2+uTime*0.045)+0.12*sin(az*17.0+0.7-uTime*0.028);
    fan=smoothstep(0.30,1.08,fan);
    float fall=exp(-th*2.3)*smoothstep(0.035,0.20,th)*smoothstep(0.15,0.5,muS);
    float far=solid ? (1.0-exp(-max(-vp.z-110.0,0.0)/380.0)) : 0.85;
    c*=1.0-0.25*fall*far*(1.0-fan)*uFan;
    c+=vec3(1.0,0.56,0.20)*fan*fall*far*0.32*uFan;
  }
  gl_FragColor=vec4(c,1.0);
}`;

const BRIGHT = `
uniform sampler2D tSrc; uniform vec2 uTexel; uniform float uThreshold;
void main(){
  vec3 c=vec3(0.0); float w=0.0;
  for(int y=0;y<2;y++) for(int x=0;x<2;x++){
    vec3 s=min(texture2D(tSrc,vUv+(vec2(x,y)-0.5)*uTexel).rgb, vec3(22.0));
    float k=1.0/(1.0+max(s.r,max(s.g,s.b))); c+=s*k; w+=k;
  }
  c/=w;
  float m=max(c.r,max(c.g,c.b));
  float soft=clamp(m-uThreshold+0.5,0.0,1.0); soft=soft*soft*0.5;
  c*=max(soft,m-uThreshold)/max(m,1e-4);
  gl_FragColor=vec4(c,1.0);
}`;
const DOWN = `
uniform sampler2D tSrc; uniform vec2 uTexel;
void main(){
  vec3 c=texture2D(tSrc,vUv).rgb*4.0;
  c+=texture2D(tSrc,vUv+uTexel).rgb + texture2D(tSrc,vUv-uTexel).rgb + texture2D(tSrc,vUv+vec2(uTexel.x,-uTexel.y)).rgb + texture2D(tSrc,vUv-vec2(uTexel.x,-uTexel.y)).rgb;
  gl_FragColor=vec4(c/8.0,1.0);
}`;
const UP = `
uniform sampler2D tSrc; uniform vec2 uTexel; uniform float uWeight;
void main(){
  vec3 c=vec3(0.0);
  for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++) c+=texture2D(tSrc,vUv+vec2(x,y)*uTexel).rgb*(x==0?2.0:1.0)*(y==0?2.0:1.0);
  gl_FragColor=vec4(c/16.0*uWeight,1.0);
}`;
const MASK = `
uniform sampler2D tDepth, uClouds; uniform mat4 uProjInv, uViewInv; uniform vec3 uSun; uniform float uTime;
void main(){
  float d=textureLod(tDepth,vUv,0.0).x; float v=0.0;
  if(d>=0.99999){
    vec4 p=uProjInv*vec4(vUv*2.0-1.0,0.5,1.0); vec3 dir=normalize(mat3(uViewInv)*(p.xyz/p.w));
    float c=max(dot(dir,uSun),0.0);
    // the same lookup as the sky: a cloud in front of the light casts its own shadow down the rays
    float el=asin(clamp(dir.y,-1.0,1.0));
    vec2 uv=vec2(atan(dir.z,dir.x)/6.2831853+0.5+uTime*0.000035, sqrt(clamp((el+0.02)/1.5908,0.0,1.0)));
    float clear=el>-0.02 ? textureLod(uClouds,uv,0.0).a : 1.0;
    v=pow(c,700.0)*1.0+(pow(c,200.0)*0.46+pow(c,36.0)*0.062)*(0.10+0.90*clear*clear);
  }
  gl_FragColor=vec4(v,v,v,1.0);
}`;
const RADIAL = `
uniform sampler2D tSrc; uniform vec2 uCentre; uniform float uLength;
${IGN}
void main(){
  vec2 delta=(uCentre-vUv)*uLength/28.0; vec2 p=vUv; float s=0.0, w=1.0, total=0.0;
  p+=delta*ign(gl_FragCoord.xy);
  for(int i=0;i<28;i++){ s+=texture2D(tSrc,clamp(p,0.001,0.999)).r*w; total+=w; w*=0.965; p+=delta; }
  gl_FragColor=vec4(vec3(s/total),1.0);
}`;

// Exposure metering: the geometric mean of this frame's light, weighted to the middle and the ground. No history.
const METER = `
uniform sampler2D tSrc; uniform vec2 uCell;
void main(){
  float sum=0.0;
  for(int y=0;y<4;y++) for(int x=0;x<4;x++){
    vec3 c=textureLod(tSrc, vUv+(vec2(x,y)-1.5)*uCell*0.25, 0.0).rgb;
    sum+=log(clamp(dot(c,vec3(0.2126,0.7152,0.0722)),0.004,1.6));
  }
  gl_FragColor=vec4(sum/16.0);
}`;

const METER_MEAN = `
uniform sampler2D tSrc;
void main(){
  float sum=0.0, w=0.0;
  for(int y=0;y<18;y++) for(int x=0;x<32;x++){
    vec2 q=(vec2(x,y)+0.5)/vec2(32.0,18.0)-0.5;
    float k=(1.0-0.6*smoothstep(0.1,0.65,length(q)))*(1.0-0.55*smoothstep(0.0,0.4,q.y));
    sum+=texelFetch(tSrc,ivec2(x,y),0).r*k; w+=k;
  }
  gl_FragColor=vec4(sum/w);
}`;

const KEY = 0.13; // the mean light a frame is exposed for
const FINAL = `
#define KEY ${KEY.toFixed(3)}
uniform sampler2D tColor, tBloom, tRays, tDepth, tMeter; uniform float uMeter; uniform vec3 uRayColor; uniform vec2 uSunUv;
uniform float uExposure, uBloom, uRays, uFlare, uVignette, uAspect, uFacing;
${IGN}
vec3 rrt(vec3 v){ vec3 a=v*(v+0.0245786)-0.000090537; vec3 b=v*(0.983729*v+0.4329510)+0.238081; return a/b; }
vec3 aces(vec3 c){
  const mat3 inM=mat3(0.59719,0.07600,0.02840, 0.35458,0.90834,0.13383, 0.04823,0.01566,0.83777);
  const mat3 outM=mat3(1.60475,-0.10208,-0.00327, -0.53108,1.10813,-0.07276, -0.07367,-0.00605,1.07602);
  return clamp(outM*rrt(inM*(c/0.6)),0.0,1.0);
}
// soft ghosts and a thin streak, only as strong as the part of the sun that is actually in view
vec3 flare(){
  float seen=0.0;
  for(int i=0;i<9;i++){
    float a=float(i)*2.399963, r=sqrt(float(i)/9.0)*0.011;
    vec2 s=uSunUv+vec2(cos(a)/uAspect,sin(a))*r;
    if(s.x>0.0 && s.x<1.0 && s.y>0.0 && s.y<1.0) seen+=step(0.99999,textureLod(tDepth,s,0.0).x);
  }
  seen/=9.0;
  if(seen<=0.0) return vec3(0.0);
  vec2 asp=vec2(uAspect,1.0), axis=vec2(0.5)-uSunUv;
  vec3 f=vec3(0.0);
  vec4 ghosts[4]=vec4[4](vec4(0.62,0.030,0.9,0.5), vec4(1.18,0.062,0.45,0.6), vec4(1.52,0.022,0.4,0.9), vec4(1.95,0.105,0.25,0.35));
  vec3 tints[4]=vec3[4](vec3(1.0,0.55,0.25), vec3(0.55,0.45,1.0), vec3(0.45,0.9,0.75), vec3(1.0,0.45,0.5));
  for(int i=0;i<4;i++){
    float r=length((vUv-(uSunUv+axis*ghosts[i].x))*asp), size=ghosts[i].y;
    f+=tints[i]*smoothstep(size,size*0.82,r)*(0.45+0.55*smoothstep(size*0.45,size,r))*ghosts[i].z*0.022;
  }
  vec2 d=(vUv-uSunUv)*asp;
  f+=vec3(1.0,0.62,0.32)*exp(-abs(d.y)*330.0)*exp(-abs(d.x)*3.2)*0.11;
  f+=vec3(1.0,0.50,0.18)*exp(-length(d)*4.2)*0.035; // veiling glow in the glass
  return f*seen;
}
void main(){
  vec3 c=texture2D(tColor,vUv).rgb;
  c+=texture2D(tBloom,vUv).rgb*uBloom*vec3(1.07,0.99,0.90);
  // sun rays read over whatever stands against the light; on open sky they would only wash it out
  float ray=texture2D(tRays,vUv).r, behind=step(0.99999,textureLod(tDepth,vUv,0.0).x);
  // keep the beams and drop the thin wash around them, which would only veil the shade into the light
  ray*=ray/(ray+0.055);
  float deep=mix(0.40,1.0,smoothstep(0.0,0.12,dot(c,vec3(0.2126,0.7152,0.0722))));
  // over land the glow only holds close to the sun: further down it is haze, not a beam
  float nearSun=exp(-length((vUv-uSunUv)*vec2(uAspect,1.0))*2.2);
  c+=ray*uRayColor*uRays*(1.0-0.62*behind)*mix(deep*mix(0.35,1.0,nearSun),1.0,behind);
  // like a camera: open up in shaded places, close down a little in very bright ones
  float mean=exp(texelFetch(tMeter,ivec2(0),0).r);
  c*=uExposure*mix(1.0, clamp(pow(KEY/mean,0.5),0.86,1.75), uMeter);
  // open the toe: shade stays readable while black stays black and lit surfaces are untouched
  float dim=dot(c,vec3(0.2126,0.7152,0.0722));
  // how deep in the shade this whole frame is (from the meter): an alley opens its toe, a wide view keeps rich blacks
  float dusk=(1.0-smoothstep(0.055,0.15,mean))*uMeter+0.35*(1.0-uMeter);
  c*=1.0+mix(0.45,1.25,dusk)*exp(-dim*12.0);
  // the deepest shade keeps a breath of violet sky instead of closing to black
  c+=vec3(0.0022,0.0018,0.0062)*exp(-dim*26.0)*(0.25+0.75*dusk);
  c=aces(c);
  if(uFlare>0.0) c+=flare()*uFlare*(1.0-c);
  // grade: blue-violet shade, warm cream light (multiplied, so blacks stay rich), a touch more colour
  const vec3 LUMA=vec3(0.2126,0.7152,0.0722);
  float l=dot(c,LUMA);
  c*=mix(vec3(0.93,0.95,1.12), vec3(1.0), smoothstep(0.0,0.28,l));
  c*=mix(vec3(1.0), vec3(1.045,0.998,0.915), smoothstep(0.20,0.80,l));
  l=dot(c,LUMA);
  float chroma=max(c.r,max(c.g,c.b))-min(c.r,min(c.g,c.b));
  c=max(mix(vec3(l),c,1.0+0.16*(1.0-clamp(chroma*1.6,0.0,1.0))),0.0);
  c=min(c,vec3(1.0));
  c=mix(c, c*c*(3.0-2.0*c), mix(0.25,0.14,dusk)+0.04*uFacing);
  // against the light the shade keeps a warm bounce off the water and streets, so it never closes to a hole
  c+=vec3(0.0036,0.0022,0.0040)*uFacing*exp(-dot(c,LUMA)*40.0);
  float black=(1.0-dusk)*(1.0-0.6*uFacing);
  c=max(c-vec3(0.0100,0.0094,0.0078)*black,0.0)/(1.0-0.010*black);
  vec2 q=vUv-0.5; c*=1.0-smoothstep(0.30,0.95,length(q*vec2(1.0,0.85))*1.28)*uVignette;
  c=mix(c*12.92, 1.055*pow(c,vec3(1.0/2.4))-0.055, step(vec3(0.0031308),c));
  c+=(ign(gl_FragCoord.xy+17.0)-0.5)/255.0; // dither: fixed pattern, no moving grain
  gl_FragColor=vec4(c,1.0);
}`;

export function createPost(renderer, { sun, sky }) {
  const quad = new FullScreenQuad();
  const matrices = () => ({ tDepth: u(), uProjInv: u(new THREE.Matrix4()), uViewInv: u(new THREE.Matrix4()) });
  const mats = {
    ao: make(AO_FRAG, { tDepth: u(), uProjInv: u(new THREE.Matrix4()), uSize: u(new THREE.Vector2()), uProj: u(1) }),
    aoBlur: make(AO_BLUR, { tAo: u(), uTexel: u(new THREE.Vector2()) }),
    vol: make(VOL, { ...matrices(), tShadow: u(), uShadowMat: u([new THREE.Matrix4(), new THREE.Matrix4(), new THREE.Matrix4()]), uRect: u([new THREE.Vector4(), new THREE.Vector4(), new THREE.Vector4()]), uSplit: u(100), uMax: u(560) }),
    volBlur: make(VOL_BLUR, { tSrc: u(), uTexel: u(new THREE.Vector2()) }),
    combine: make(COMBINE, { ...matrices(), tColor: u(), tAo: u(), tVol: u(), uHeight: u(sky.height), uAo: u(0.9), uShafts: u(1), uTime: u(0), tShadow: u(), uShadowMat: u([new THREE.Matrix4(), new THREE.Matrix4(), new THREE.Matrix4()]), uRect: u([new THREE.Vector4(), new THREE.Vector4(), new THREE.Vector4()]), uSplit: u(100), uView: u(new THREE.Matrix4()), uProj: u(new THREE.Matrix4()), uRim: u(1), uFan: u(1), uPx: u(new THREE.Vector2()) }),
    bright: make(BRIGHT, { tSrc: u(), uTexel: u(new THREE.Vector2()), uThreshold: u(1.25) }),
    down: make(DOWN, { tSrc: u(), uTexel: u(new THREE.Vector2()) }),
    up: make(UP, { tSrc: u(), uTexel: u(new THREE.Vector2()), uWeight: u(1) }, { blending: THREE.AdditiveBlending, transparent: true }),
    mask: make(MASK, { ...matrices(), uSun: u(SUN_DIR), uClouds: u(sky.uniforms.uClouds.value), uTime: u(0) }),
    radial: make(RADIAL, { tSrc: u(), uCentre: u(new THREE.Vector2()), uLength: u(1) }),
    final: make(FINAL, { tColor: u(), tBloom: u(), tRays: u(), tDepth: u(), uRayColor: u(new THREE.Color().setRGB(1.0, 0.50, 0.17)), uSunUv: u(new THREE.Vector2()), uExposure: u(1), uBloom: u(0.085), uRays: u(0), uFlare: u(1), uVignette: u(0.30), uAspect: u(1), tMeter: u(), uMeter: u(1), uFacing: u(0) }),
  };
  mats.meter = make(METER, { tSrc: u(), uCell: u(new THREE.Vector2(1 / 32, 1 / 18)) });
  mats.meterMean = make(METER_MEAN, { tSrc: u() });
  const meter = new THREE.WebGLRenderTarget(32, 18, { type: THREE.HalfFloatType, depthBuffer: false });
  const mean = new THREE.WebGLRenderTarget(1, 1, { type: THREE.FloatType, depthBuffer: false });
  const dof = createDof();
  const settings = { ao: true, rays: true, levels: 6, samples: 4, exposure: 1, bloom: 1, shafts: 1, flare: 1, vignette: 0.3, baseExposure: 1, meter: 1, rim: 1, fan: 1, focus: null };
  let hdr = null, lit = null, ao = [], vol = [], mips = [], rays = [], width = 0, height = 0;
  const rt = (w, h) => new THREE.WebGLRenderTarget(Math.max(1, w), Math.max(1, h), { type: THREE.HalfFloatType, depthBuffer: false });
  const sunPoint = new THREE.Vector3(), sunView = new THREE.Vector3(), forward = new THREE.Vector3(), target = new THREE.Vector3();

  function setSize(w, h) {
    sky.setSize(w, h);
    if (w === width && h === height && hdr && hdr.samples === settings.samples && mips.length === settings.levels) return;
    width = w; height = h;
    for (const t of [hdr, lit, ...ao, ...vol, ...mips, ...rays]) t?.dispose();
    hdr = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: settings.samples });
    hdr.depthTexture = new THREE.DepthTexture(w, h, THREE.UnsignedIntType);
    lit = rt(w, h);
    ao = [rt(w >> 1, h >> 1), rt(w >> 1, h >> 1)];
    vol = [rt(w >> 1, h >> 1), rt(w >> 1, h >> 1)];
    mips = Array.from({ length: settings.levels }, (_, i) => rt(w >> (i + 1), h >> (i + 1)));
    rays = [rt(w >> 2, h >> 2), rt(w >> 2, h >> 2)];
  }

  const pass = (material, out) => {
    quad.material = material;
    renderer.setRenderTarget(out);
    quad.render(renderer);
  };
  const setCamera = (material, depth, camera) => {
    material.uniforms.tDepth.value = depth;
    material.uniforms.uProjInv.value.copy(camera.projectionMatrixInverse);
    material.uniforms.uViewInv?.value.copy(camera.matrixWorld);
  };

  /** Where the focus plane sits for this camera: a distance, or the depth of a target point. */
  function focusFor(camera) {
    const f = settings.focus;
    if (!f) return null;
    let distance = f.distance;
    if (f.target) distance = Math.max(0.5, target.copy(f.target).sub(camera.position).dot(forward));
    return { distance, aperture: f.aperture, maxBlur: f.maxBlur };
  }

  function render(scene, camera, t) {
    const autoClear = renderer.autoClear;
    renderer.autoClear = true;
    sky.sea.render(camera, t);
    renderer.setRenderTarget(hdr);
    renderer.clear();
    renderer.render(scene, camera);
    const depth = hdr.depthTexture;
    renderer.autoClear = false;
    camera.getWorldDirection(forward);

    if (settings.ao) {
      setCamera(mats.ao, depth, camera);
      mats.ao.uniforms.uSize.value.set(ao[0].width, ao[0].height);
      mats.ao.uniforms.uProj.value = camera.projectionMatrix.elements[5];
      pass(mats.ao, ao[0]);
      mats.aoBlur.uniforms.tAo.value = ao[0].texture;
      mats.aoBlur.uniforms.uTexel.value.set(1 / ao[0].width, 1 / ao[0].height);
      pass(mats.aoBlur, ao[1]);
    }

    // light shafts through the shadow cascades
    const shadow = sun.shadow;
    const shadowed = !!shadow.map?.depthTexture;
    const shafts = settings.shafts > 0 && shadowed ? settings.shafts : 0;
    const shareShadow = (v) => {
      v.tShadow.value = shadow.map.depthTexture;
      for (let i = 0; i < 3; i++) {
        v.uShadowMat.value[i].copy(shadow.getMatrix(i));
        const r = shadow.getViewport(i);
        v.uRect.value[i].set(r.x / 2, r.y / 2, (r.x + r.z) / 2, (r.y + r.w) / 2);
      }
      v.uSplit.value = shadow._cascadeData[1].y;
    };
    if (shafts) {
      setCamera(mats.vol, depth, camera);
      shareShadow(mats.vol.uniforms);
      pass(mats.vol, vol[0]);
      mats.volBlur.uniforms.tSrc.value = vol[0].texture;
      mats.volBlur.uniforms.uTexel.value.set(1 / vol[0].width, 1 / vol[0].height);
      pass(mats.volBlur, vol[1]);
    }

    const k = mats.combine.uniforms;
    setCamera(mats.combine, depth, camera);
    k.tColor.value = hdr.texture;
    k.tAo.value = ao[1].texture;
    k.uAo.value = settings.ao ? 0.92 : 0;
    k.tVol.value = vol[1].texture;
    k.uShafts.value = shafts;
    k.uTime.value = t;
    if (shadowed) shareShadow(k);
    k.uRim.value = shadowed ? settings.rim : 0;
    k.uFan.value = settings.fan * Math.min(1.5, settings.shafts);
    k.uView.value.copy(camera.matrixWorldInverse);
    k.uProj.value.copy(camera.projectionMatrix);
    k.uPx.value.set(1 / width, 1 / height);
    pass(mats.combine, lit);

    const focus = focusFor(camera);
    const source = focus ? dof.render(pass, lit.texture, depth, camera, focus, width, height) : lit.texture;

    // bloom
    mats.bright.uniforms.tSrc.value = source;
    mats.bright.uniforms.uTexel.value.set(1 / width, 1 / height);
    pass(mats.bright, mips[0]);
    for (let i = 1; i < mips.length; i++) {
      mats.down.uniforms.tSrc.value = mips[i - 1].texture;
      mats.down.uniforms.uTexel.value.set(1 / mips[i - 1].width, 1 / mips[i - 1].height);
      pass(mats.down, mips[i]);
    }
    for (let i = mips.length - 1; i > 0; i--) {
      mats.up.uniforms.tSrc.value = mips[i].texture;
      mats.up.uniforms.uTexel.value.set(1 / mips[i].width, 1 / mips[i].height);
      mats.up.uniforms.uWeight.value = 0.82;
      pass(mats.up, mips[i - 1]);
    }

    // crisp rays around the sun disc
    sunView.copy(SUN_DIR).transformDirection(camera.matrixWorldInverse);
    sunPoint.copy(camera.position).addScaledVector(SUN_DIR, 1000).project(camera);
    const off = Math.max(Math.abs(sunPoint.x), Math.abs(sunPoint.y));
    const strength = settings.rays && sunView.z < -0.05 ? THREE.MathUtils.clamp((2.2 - off) / 1.2, 0, 1) : 0;
    if (strength > 0) {
      setCamera(mats.mask, depth, camera);
      mats.mask.uniforms.uTime.value = t;
      pass(mats.mask, rays[0]);
      mats.radial.uniforms.uCentre.value.set(sunPoint.x * 0.5 + 0.5, sunPoint.y * 0.5 + 0.5);
      mats.radial.uniforms.tSrc.value = rays[0].texture;
      mats.radial.uniforms.uLength.value = 0.96;
      pass(mats.radial, rays[1]);
      mats.radial.uniforms.tSrc.value = rays[1].texture;
      mats.radial.uniforms.uLength.value = 0.32;
      pass(mats.radial, rays[0]);
    }

    mats.meter.uniforms.tSrc.value = source;
    pass(mats.meter, meter);
    mats.meterMean.uniforms.tSrc.value = meter.texture;
    pass(mats.meterMean, mean);

    const c = mats.final.uniforms;
    c.tMeter.value = mean.texture;
    c.uMeter.value = settings.meter;
    // exposure eases down as the lens turns into the sun (a function of the camera only, so frames stay repeatable)
    const facing = THREE.MathUtils.smoothstep(forward.dot(SUN_DIR), 0.45, 0.98);
    c.tColor.value = source;
    c.tBloom.value = mips[0].texture;
    c.tRays.value = rays[0].texture;
    c.tDepth.value = depth;
    c.uRays.value = strength * 1.25 * Math.min(1, settings.shafts);
    c.uFacing.value = facing;
    c.uExposure.value = settings.baseExposure * settings.exposure * (1 - 0.17 * facing);
    c.uBloom.value = 0.085 * settings.bloom * (1 - 0.3 * facing);
    c.uFlare.value = sunView.z < -0.3 && off < 1.25 ? settings.flare : 0;
    c.uSunUv.value.set(sunPoint.x * 0.5 + 0.5, sunPoint.y * 0.5 + 0.5);
    c.uAspect.value = camera.aspect;
    c.uVignette.value = settings.vignette;
    pass(mats.final, null);
    renderer.autoClear = autoClear;
  }

  return { setSize, render, settings, materials: mats, mean };
}
