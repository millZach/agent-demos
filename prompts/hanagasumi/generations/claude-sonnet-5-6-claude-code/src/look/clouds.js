// Clouds: tileable 3D noise, a volumetric cumulus panorama baked once, and the volumetric sea below the island.
import * as THREE from 'three';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { ATMOSPHERE_GLSL } from './atmosphere.js';

const VERT = 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.0,1.0); }';
const make = (frag, uniforms) => new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: `varying vec2 vUv;\n${frag}`, uniforms, depthTest: false, depthWrite: false });

const HASH = /* glsl */ `
uint hash3(ivec3 c){ uvec3 q=uvec3(c); uint h=(q.x*1597334677u)^(q.y*3812015801u)^(q.z*2798796415u); h*=2654435761u; h^=h>>15u; h*=2246822519u; h^=h>>13u; return h; }
vec3 rnd3(ivec3 c){ uint h=hash3(c); return vec3(float(h&1023u), float((h>>10u)&1023u), float((h>>20u)&1023u))/1023.0; }
float ign(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(0.06711056,0.00583715)))); }
`;

const NOISE3 = /* glsl */ `
uniform float uZ;
${HASH}
float worley(vec3 p, int f){
  vec3 x=p*float(f); ivec3 i=ivec3(floor(x)); vec3 fr=fract(x); float best=8.0;
  for(int k=-1;k<=1;k++) for(int j=-1;j<=1;j++) for(int l=-1;l<=1;l++){
    ivec3 o=ivec3(l,j,k); vec3 v=vec3(o)+rnd3((i+o+f)%f)-fr; best=min(best,dot(v,v));
  }
  return clamp(1.0-sqrt(best),0.0,1.0);
}
float perlin(vec3 p, int f){
  vec3 x=p*float(f); ivec3 i=ivec3(floor(x)); vec3 t=fract(x), u=t*t*t*(t*(t*6.0-15.0)+10.0);
  float v[8];
  for(int n=0;n<8;n++){ ivec3 o=ivec3(n&1,(n>>1)&1,(n>>2)&1); v[n]=dot(normalize(rnd3((i+o)%f)*2.0-1.0+1e-4), t-vec3(o)); }
  return mix(mix(mix(v[0],v[1],u.x), mix(v[2],v[3],u.x), u.y), mix(mix(v[4],v[5],u.x), mix(v[6],v[7],u.x), u.y), u.z);
}
void main(){
  vec3 p=vec3(vUv,uZ);
  float pf=clamp(0.5+(perlin(p,4)+0.5*perlin(p,8)+0.25*perlin(p,16))*0.75, 0.0, 1.0);
  float w1=worley(p,4)*0.625+worley(p,8)*0.25+worley(p,16)*0.125;
  float g=worley(p,8)*0.625+worley(p,16)*0.25+worley(p,32)*0.125;
  float b=worley(p,16)*0.625+worley(p,24)*0.25+worley(p,32)*0.125;
  float r=mix(w1,1.0,pf); // perlin-worley
  gl_FragColor=vec4(clamp((r-0.72)*2.2+0.5,0.0,1.0), clamp((g-0.46)*2.0+0.5,0.0,1.0), clamp((b-0.46)*2.0+0.5,0.0,1.0), pf);
}`;

export function bakeNoise3D(renderer, size = 128) {
  const target = new THREE.WebGL3DRenderTarget(size, size, size, { depthBuffer: false });
  const texture = target.texture;
  texture.wrapS = texture.wrapT = texture.wrapR = THREE.RepeatWrapping;
  texture.minFilter = texture.magFilter = THREE.LinearFilter;
  const material = make(NOISE3, { uZ: { value: 0 } });
  const quad = new FullScreenQuad(material);
  for (let z = 0; z < size; z++) {
    material.uniforms.uZ.value = (z + 0.5) / size;
    renderer.setRenderTarget(target, z);
    quad.render(renderer);
  }
  renderer.setRenderTarget(null);
  material.dispose();
  return texture;
}

// ---------- the sea's height field: one tileable 12 km square of rounded cumulus tops ----------
export const SEA_PERIOD = 12288;
const HEIGHT = /* glsl */ `
${HASH}
float vnoise(vec2 p, int f){
  vec2 x=p*float(f); ivec2 i=ivec2(floor(x)); vec2 t=fract(x); t=t*t*(3.0-2.0*t);
  float a=rnd3(ivec3((i)%f,7)).x, b=rnd3(ivec3((i+ivec2(1,0))%f,7)).x, c=rnd3(ivec3((i+ivec2(0,1))%f,7)).x, d=rnd3(ivec3((i+ivec2(1,1))%f,7)).x;
  return mix(mix(a,b,t.x),mix(c,d,t.x),t.y);
}
float fbm(vec2 p, int f){ return vnoise(p,f)*0.55+vnoise(p+0.17,f*2)*0.28+vnoise(p+0.53,f*4)*0.17; }
float dome(vec2 p, int f){
  vec2 x=p*float(f); ivec2 i=ivec2(floor(x)); vec2 fr=fract(x); float best=8.0;
  for(int j=-1;j<=1;j++) for(int k=-1;k<=1;k++){ ivec2 o=ivec2(k,j); vec2 v=vec2(o)+rnd3(ivec3((i+o+f)%f,f)).xy-fr; best=min(best,dot(v,v)); }
  return clamp(1.0-best*2.3,0.0,1.0);
}
void main(){
  vec2 uv=fract(vUv);
  vec2 w=fract(uv+vec2(fbm(uv,11)-0.5, fbm(fract(uv+0.5),11)-0.5)*0.022+1.0);
  float base=fbm(w,4);
  float cov=smoothstep(0.30,0.68,base);
  // rounded domes on rounded domes: broad towers of 1.7 km down to 130 m cauliflower
  float b0=sqrt(dome(fract(w+0.53),13)), b1=sqrt(dome(w,31)), b2=sqrt(dome(fract(w+0.37),73)), b3=sqrt(dome(fract(w+0.71),167));
  float h=cov*0.20 + b0*0.27*(0.45+cov*0.75) + b1*0.30*(0.40+cov*0.8) + b2*0.165*(0.5+b1*0.6) + b3*0.055;
  float tower=smoothstep(0.62,0.80,fbm(fract(uv+0.11),5));
  float g=tower*(0.16+0.46*sqrt(dome(w,19))+0.38*sqrt(dome(fract(w+0.5),47)));
  gl_FragColor=vec4(clamp(h,0.0,1.0), clamp(g,0.0,1.0), cov, 1.0);
}`;

export function bakeSeaHeight(renderer, size = 1536) {
  // half float: 8 bits would terrace the height in 0.8 m steps, which the light march shows as rings
  const target = new THREE.WebGLRenderTarget(size, size, { type: THREE.HalfFloatType, depthBuffer: false });
  const texture = target.texture;
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  const material = make(HEIGHT, {});
  const quad = new FullScreenQuad(material);
  renderer.setRenderTarget(target);
  quad.render(renderer);
  renderer.setRenderTarget(null);
  material.dispose();
  return texture;
}

/** GLSL seaHeight(xz): top of the cloud sea. Needs uniforms uHeight and uTime. Kept below the island's underside. */
export const SEA_HEIGHT_GLSL = /* glsl */ `
float seaHeight(vec2 xz){
  vec4 s=textureLod(uHeight, (xz+vec2(uTime*2.6,-uTime*0.9))/${SEA_PERIOD.toFixed(1)}, 0.0);
  float r=length(xz);
  float h=-290.0+s.r*205.0 + s.g*220.0*smoothstep(540.0,1200.0,r);
  return min(h, mix(-146.0, 90.0, smoothstep(345.0,700.0,r)));
}
`;

const SEA = /* glsl */ `
uniform sampler3D uN; uniform sampler2D uHeight; uniform mat4 uProjInv, uViewInv; uniform vec3 uCam; uniform float uTime;
${ATMOSPHERE_GLSL}
${SEA_HEIGHT_GLSL}
float ign(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(0.06711056,0.00583715)))); }
float seaDensity(vec3 p, float h){
  vec3 q=p+vec3(uTime*2.6,0.0,-uTime*0.9);
  float e=textureLod(uN,q/330.0,0.0).g*0.68+textureLod(uN,q/112.0,0.0).b*0.32;
  return clamp((h-p.y)/19.0+(e-0.53)*1.35, 0.0, 1.0);
}
// the island, its mountain and the air between: a long soft shadow laid across the clouds
float islandShadow(vec3 p){
  vec2 a=p.xz+SUN_DIRECTION.xz*((-30.0-p.y)/SUN_DIRECTION.y);
  vec2 b=p.xz+SUN_DIRECTION.xz*((48.0-p.y)/SUN_DIRECTION.y);
  return min(smoothstep(225.0,350.0,length(a)), smoothstep(40.0,120.0,length(b-vec2(14.0,-222.0))));
}
void main(){
  vec4 v=uProjInv*vec4(vUv*2.0-1.0,0.5,1.0);
  vec3 rd=normalize(mat3(uViewInv)*(v.xyz/v.w)), ro=uCam;
  const float TOP=100.0, BOTTOM=-270.0, FAR=9000.0;
  float t=0.0, end=FAR;
  if(ro.y>TOP){ if(rd.y>-0.0005){ gl_FragColor=vec4(0.0,0.0,0.0,1.0); return; } t=(TOP-ro.y)/rd.y; }
  if(rd.y<-0.0005) end=min(end,(BOTTOM-ro.y)/rd.y);
  else if(rd.y>0.0005) end=min(end,(TOP-ro.y)/rd.y);
  if(t>=end){ gl_FragColor=vec4(0.0,0.0,0.0,1.0); return; }
  float jit=ign(gl_FragCoord.xy);
  t+=jit*(5.0+t*0.006);
  vec3 col=vec3(0.0); float T=1.0, hit=-1.0;
  float steps[6]=float[6](8.0,14.0,24.0,40.0,68.0,120.0);
  float empty=t;
  for(int i=0;i<120;i++){
    float len=max(5.0, t*0.010);
    vec3 p=ro+rd*t;
    float h=seaHeight(p.xz);
    float gap=p.y-h-19.0;
    if(gap>0.0){ empty=t; t+=max(gap*0.62, 5.0+t*0.007); if(t>end) break; continue; }
    float d=seaDensity(p,h);
    if(d>0.004 && hit<0.0){
      // find the cloud's surface first: otherwise the first slice follows the step pattern and reads as rings
      float lo=empty, hi=t;
      for(int j=0;j<5;j++){ float m=(lo+hi)*0.5; vec3 q=ro+rd*m; if(seaDensity(q,seaHeight(q.xz))>0.004) hi=m; else lo=m; }
      t=hi+len*0.35; p=ro+rd*t; h=seaHeight(p.xz); d=seaDensity(p,h);
    }
    if(d>0.004){
      if(hit<0.0) hit=t;
      vec3 q=p+SUN_DIRECTION*6.0;
      float od=seaDensity(q,seaHeight(q.xz))*9.0, s=0.0;
      // each sample's edge is as soft as its step is long, or the shadow repeats as rings
      for(int k=0;k<6;k++){ s+=steps[k]; q=p+SUN_DIRECTION*(s-steps[k]*0.5); od+=clamp((seaHeight(q.xz)-q.y)/(16.0+steps[k]*0.8)+0.20,0.0,1.0)*steps[k]*0.85; }
      float lit=(exp(-od*0.050)+0.17*exp(-od*0.009))/1.17 * mix(0.10,1.0,islandShadow(p));
      float y=clamp((p.y+250.0)/155.0,0.0,1.0);
      vec3 amb=mix(vec3(0.034,0.034,0.130), vec3(0.245,0.185,0.440), smoothstep(0.02,0.95,y));
      vec3 warm=mix(vec3(0.80,0.310,0.215), vec3(1.56,0.800,0.230), smoothstep(0.18,0.84,lit));
      float phase=0.90+1.20*pow(max(dot(rd,SUN_DIRECTION),0.0),7.0);
      vec3 c=amb+warm*lit*phase*(0.45+0.68*y);
      float a=1.0-exp(-d*len*0.115);
      col+=T*a*c; T*=1.0-a;
      if(T<0.03){ col/=1.0-T; T=0.0; break; }
    }
    else empty=t;
    t+=len; if(t>end) break;
  }
  if(hit>0.0){
    float f=1.0-exp(-max(hit-500.0,0.0)/4600.0);
    vec3 haze=skyHorizon(rd)*0.66+skySunGlow(rd)*0.34;
    col=mix(col, haze*(1.0-T), f);
    float out_=smoothstep(6800.0,8900.0,hit); col*=1.0-out_; T=mix(T,1.0,out_);
  }
  gl_FragColor=vec4(col,T);
}`;

// a small tent filter takes the march's jitter pattern out of the soft cloud
const SMOOTH = /* glsl */ `
uniform sampler2D tSrc; uniform vec2 uTexel;
void main(){
  vec4 c=textureLod(tSrc,vUv,0.0)*4.0;
  c+=(textureLod(tSrc,vUv+vec2(uTexel.x,0.0),0.0)+textureLod(tSrc,vUv-vec2(uTexel.x,0.0),0.0)+textureLod(tSrc,vUv+vec2(0.0,uTexel.y),0.0)+textureLod(tSrc,vUv-vec2(0.0,uTexel.y),0.0))*2.0;
  c+=textureLod(tSrc,vUv+uTexel,0.0)+textureLod(tSrc,vUv-uTexel,0.0)+textureLod(tSrc,vUv+vec2(uTexel.x,-uTexel.y),0.0)+textureLod(tSrc,vUv-vec2(uTexel.x,-uTexel.y),0.0);
  gl_FragColor=c/16.0;
}`;

/** The sea as a background layer: rgb premultiplied, a = transmittance. Rendered at part resolution each frame. */
export function createCloudSea(renderer, noise, height) {
  const uniforms = { uN: { value: noise }, uHeight: { value: height }, uProjInv: { value: new THREE.Matrix4() }, uViewInv: { value: new THREE.Matrix4() }, uCam: { value: new THREE.Vector3() }, uTime: { value: 0 } };
  const options = { type: THREE.HalfFloatType, depthBuffer: false };
  const rough = new THREE.WebGLRenderTarget(4, 4, options), target = new THREE.WebGLRenderTarget(4, 4, options);
  const material = make(SEA, uniforms);
  const smooth = make(SMOOTH, { tSrc: { value: rough.texture }, uTexel: { value: new THREE.Vector2() } });
  const quad = new FullScreenQuad(material);
  const sea = {
    target,
    scale: 0.5,
    setSize(w, h) {
      const x = Math.max(4, Math.round(w * sea.scale)), y = Math.max(4, Math.round(h * sea.scale));
      rough.setSize(x, y);
      target.setSize(x, y);
      smooth.uniforms.uTexel.value.set(1 / x, 1 / y);
    },
    render(camera, t) {
      uniforms.uProjInv.value.copy(camera.projectionMatrixInverse);
      uniforms.uViewInv.value.copy(camera.matrixWorld);
      uniforms.uCam.value.setFromMatrixPosition(camera.matrixWorld);
      uniforms.uTime.value = t;
      quad.material = material;
      renderer.setRenderTarget(rough);
      quad.render(renderer);
      quad.material = smooth;
      renderer.setRenderTarget(target);
      quad.render(renderer);
    },
  };
  return sea;
}

// ---------- cumulus panorama: ray marched once with real self shadowing ----------
const CUMULUS = /* glsl */ `
uniform sampler3D uN;
${ATMOSPHERE_GLSL}
float ign(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(0.06711056,0.00583715)))); }
const float RE=45.0, BOT=1.15, THICK=2.2, PI=3.14159265; // kilometres
float remapc(float v,float a){ return clamp((v-a)/(1.0-a),0.0,1.0); }
float altitude(vec3 p){ return length(p+vec3(0.0,RE,0.0))-RE; }
float coverage(vec2 p){
  float a=textureLod(uN,vec3(p*0.047,0.13),0.0).r;
  float b=textureLod(uN,vec3(p*0.121+0.37,0.61),0.0).g;
  return smoothstep(0.60,0.93,a*0.62+b*0.48);
}
float density(vec3 p, float clearing, bool fine){
  float h=(altitude(p)-BOT)/THICK;
  if(h<=0.0||h>=1.0) return 0.0;
  float cov=coverage(p.xz)*clearing;
  if(cov<=0.01) return 0.0;
  // weather: tall towers in one quarter of the sky, long low shelves in the next
  float wx=smoothstep(0.42,0.60,textureLod(uN,vec3(p.xz*0.0163+0.71,0.37),0.0).a);
  float top=mix(0.15+0.20*cov, 0.24+0.76*cov, wx);
  float shape=smoothstep(0.0,0.07,h)*(1.0-smoothstep(top*0.40,top,h));
  // a slow warp bends the tiled noise so no cauliflower comes round twice; wider than tall
  vec3 bend=textureLod(uN,p*0.071+vec3(0.21,0.67,0.43),0.0).rgb-0.5;
  vec3 q=p+bend*vec3(2.6,0.7,2.6);
  vec4 n=textureLod(uN,q*vec3(mix(0.155,0.215,wx),0.31,mix(0.155,0.215,wx))+vec3(0.0,0.3,0.0),0.0);
  float d=remapc((n.r*0.55+n.g*0.45)*shape, 0.60-cov*mix(0.52,0.46,wx));
  if(d<=0.0) return 0.0;
  if(fine){
    vec4 m=textureLod(uN,p*1.02+0.5,0.0);
    float det=m.g*0.62+m.b*0.38;
    det=mix(1.0-det,det,smoothstep(0.06,0.36,h));
    d=remapc(d,(1.0-det)*0.54);
  }
  return d*smoothstep(0.0,0.2,cov);
}
float hg(float c,float g){ return (1.0-g*g)/pow(1.0+g*g-2.0*g*c,1.5); }
void main(){
  float el=vUv.y*vUv.y*(PI*0.5+0.02)-0.02, az=(vUv.x-0.5)*2.0*PI;
  vec3 rd=vec3(cos(el)*cos(az), sin(el), cos(el)*sin(az));
  float b=RE*rd.y;
  float t0=-b+sqrt(b*b+2.0*RE*BOT+BOT*BOT), t1=-b+sqrt(b*b+2.0*RE*(BOT+THICK)+(BOT+THICK)*(BOT+THICK));
  t1=min(t1,t0+16.0);
  float ds=(t1-t0)/80.0, t=t0+ds*ign(gl_FragCoord.xy);
  float cosS=dot(rd,SUN_DIRECTION);
  float clearing=1.0-0.85*smoothstep(0.955,0.997,cosS);
  float phase=mix(hg(cosS,0.56),hg(cosS,-0.22),0.34);
  float side=clamp(skySide(rd)*0.5+0.5,0.0,1.0);
  float steps[6]=float[6](0.05,0.09,0.15,0.25,0.40,0.65);
  vec3 col=vec3(0.0); float T=1.0, hit=-1.0;
  for(int i=0;i<80;i++){
    vec3 p=rd*t;
    float d=density(p,clearing,true);
    if(d>0.002){
      if(hit<0.0) hit=t;
      float od=0.0, s=0.0;
      for(int k=0;k<6;k++){ od+=density(p+SUN_DIRECTION*(s+steps[k]*0.5),clearing,k<3)*steps[k]; s+=steps[k]; }
      float energy=exp(-od*9.5)+0.22*exp(-od*1.9);
      float h=clamp((altitude(p)-BOT)/THICK,0.0,1.0);
      vec3 amb=mix(vec3(0.068,0.052,0.175), vec3(0.145,0.175,0.450), h);
      amb+=vec3(0.31,0.108,0.050)*(1.0-h)*(0.2+0.8*side);
      // painterly: violet shade, rose half tones, gold where the sun strikes
      vec3 lit=mix(vec3(0.78,0.285,0.200), vec3(1.60,0.830,0.235), smoothstep(0.12,0.74,energy));
      vec3 c=amb+lit*energy*(0.34+phase*0.60);
      float a=1.0-exp(-d*ds*13.0);
      col+=T*a*c; T*=1.0-a;
      if(T<0.015){ col/=1.0-T; T=0.0; break; }
    }
    t+=ds;
  }
  if(hit>0.0){
    float f=1.0-exp(-max(hit-4.0,0.0)/20.0);
    col=mix(col, (skyHorizon(rd)*0.86+skySunGlow(rd)*0.5)*(1.0-T), f);
  }
  gl_FragColor=vec4(col,T);
}`;
const SOFTEN = /* glsl */ `
uniform sampler2D tSrc; uniform vec2 uTexel;
void main(){
  vec4 c=texture2D(tSrc,vUv)*4.0;
  c+=(texture2D(tSrc,vUv+vec2(uTexel.x,0.0))+texture2D(tSrc,vUv-vec2(uTexel.x,0.0))+texture2D(tSrc,vUv+vec2(0.0,uTexel.y))+texture2D(tSrc,vUv-vec2(0.0,uTexel.y)))*2.0;
  c+=texture2D(tSrc,vUv+uTexel)+texture2D(tSrc,vUv-uTexel)+texture2D(tSrc,vUv+vec2(uTexel.x,-uTexel.y))+texture2D(tSrc,vUv-vec2(uTexel.x,-uTexel.y));
  gl_FragColor=c/16.0;
}`;

/** u = azimuth, v = sqrt(elevation): rgb premultiplied cloud light, a = sky that shows through. Tiled so no draw runs long. */
export function bakeCumulus(renderer, noise, width = 4096, height = 1280) {
  const options = { type: THREE.HalfFloatType, depthBuffer: false, wrapS: THREE.RepeatWrapping };
  const rough = new THREE.WebGLRenderTarget(width, height, options), out = new THREE.WebGLRenderTarget(width, height, options);
  const material = make(CUMULUS, { uN: { value: noise } });
  const soften = make(SOFTEN, { tSrc: { value: rough.texture }, uTexel: { value: new THREE.Vector2(1 / width, 1 / height) } });
  const quad = new FullScreenQuad(material);
  const autoClear = renderer.autoClear;
  renderer.autoClear = false;
  rough.scissorTest = true;
  const tile = 256;
  for (let y = 0; y < height; y += tile) for (let x = 0; x < width; x += tile) {
    rough.scissor.set(x, y, Math.min(tile, width - x), Math.min(tile, height - y));
    renderer.setRenderTarget(rough);
    quad.render(renderer);
    renderer.getContext().flush();
  }
  quad.material = soften;
  renderer.setRenderTarget(out);
  quad.render(renderer);
  renderer.setRenderTarget(null);
  renderer.autoClear = autoClear;
  rough.dispose();
  material.dispose();
  soften.dispose();
  return out.texture;
}
