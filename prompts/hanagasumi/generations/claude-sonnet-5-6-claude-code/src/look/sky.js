// Sky dome: gradient, cirrus, sun, baked cumulus, distant mountains, and the cloud sea as its lower half.
import * as THREE from 'three';
import { ATMOSPHERE_GLSL } from './atmosphere.js';
import { bakeNoise3D, bakeSeaHeight, bakeCumulus, createCloudSea } from './clouds.js';

const NOISE_DEF = { size: 1024, tile: 1, bump: 0, glsl: `
  float a=fbm(uv,vec2(5.),7);
  vec3 w1=worley(uv,vec2(7.)), w2=worley(uv,vec2(17.));
  float billow=(1.-w1.x)*.68+(1.-w2.x)*.32;
  col=vec3(a, clamp(billow*1.15-.12,0.,1.), fbm(uv+.37,vec2(12.),6));
  height=a; rough=1.;` };

const FUJI_AZIMUTH = -0.70; // radians from east toward south: north-east

const SKY_VERT = 'varying vec3 vDir; void main(){ vDir=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }';
const skyFragment = (noiseGlsl) => /* glsl */ `
uniform sampler2D uNoise, uClouds, uSea; uniform float uTime, uDisk, uUseSea; uniform vec2 uRes; varying vec3 vDir;
${ATMOSPHERE_GLSL}
${noiseGlsl}
// Fuji: a tall concave cone on the north-east horizon, ribbed, with snow fingering down its gullies.
// The sun stands behind the viewer and to the left, so left faces are lit and right faces fall away.
float fujiRib(float r, float v){ return kitNoise(vec2(r*4.3, v*11.0))*0.66+kitNoise(vec2(r*11.0+3.1, v*30.0))*0.34; }
vec3 fuji(vec3 col, float el, float az, vec3 haze){
  float daz=atan(sin(az-(${FUJI_AZIMUTH.toFixed(3)})), cos(az-(${FUJI_AZIMUTH.toFixed(3)})));
  float x=abs(daz)/0.52;
  if(x>=1.0) return col;
  // concave flanks under a broken crater rim, with one shoulder on the right
  float rim=0.178+0.011*kitNoise(vec2(daz*55.0,3.0))+0.006*kitNoise(vec2(daz*170.0,9.0));
  float shoulder=(daz-0.165)/0.034;
  float prof=min(0.240*pow(1.0-x,1.85)+0.008*exp(-shoulder*shoulder), rim);
  float rough=(kitNoise(vec2(daz*46.0,1.0))-0.5)*0.0065+(kitNoise(vec2(daz*150.0,4.0))-0.5)*0.0025;
  float peak=-0.072+prof+rough*smoothstep(0.004,0.06,prof);
  float soft=0.0009;
  float fm=smoothstep(peak+soft,peak-soft,el);
  if(fm>0.0){
    float v=max(0.116-el,0.0);             // depth below the summit
    float h=clamp((el+0.072)/0.186,0.0,1.0);
    // ribs and gullies fan out from just above the summit
    float r=daz/(v+0.034);
    r+=(kitNoise(vec2(r*5.0, v*38.0))-0.5)*0.13;
    // a rib rising to the right shows its left face to the sun
    float lit=smoothstep(-0.07,0.07,fujiRib(r+0.020,v)-fujiRib(r,v));
    float form=smoothstep(0.13,-0.09, daz+(kitNoise(vec2(r*3.0, v*20.0))-0.5)*0.10);
    float face=clamp(form*0.78+(lit-0.5)*0.66+0.10, 0.0, 1.0);
    // snow: a short solid cap that breaks into pointed tongues down the gullies, a few of them long
    float ta=1.0-abs(kitNoise(vec2(r*5.6, 5.0+v*7.0))*2.0-1.0), tb=1.0-abs(kitNoise(vec2(r*14.0, 2.0+v*16.0))*2.0-1.0);
    float tongue=ta*ta*ta*0.62+tb*tb*0.38;
    float cap=0.010+0.014*kitNoise(vec2(daz*19.0,8.0));
    float t=smoothstep(cap, cap+0.056, v+(kitNoise(vec2(r*34.0, v*80.0))-0.5)*0.007);
    float snowM=smoothstep(-0.030,0.030, tongue-mix(0.02,0.90,t));
    vec3 body=mix(vec3(0.040,0.036,0.180), vec3(0.310,0.098,0.135), face);
    body*=0.82+0.36*kitNoise(vec2(r*26.0, v*60.0));
    vec3 snow=mix(vec3(0.200,0.200,0.580), vec3(1.42,0.60,0.30), clamp(form*0.90+(lit-0.5)*0.46+0.06, 0.0, 1.0));
    vec3 c=mix(body, snow, snowM);
    // the sunward edge of the cone catches the light
    c+=vec3(0.55,0.24,0.09)*exp(-max(peak-el,0.0)/0.0028)*smoothstep(0.02,-0.08,daz);
    // aerial perspective: the summit stands clear, the foot sinks into haze
    c=mix(haze, c, 0.16+0.74*smoothstep(0.08,0.80,h));
    col=mix(col, c, fm);
  }
  // two thin lit clouds drifting across the flanks
  float drift=kitNoise(vec2(az*13.0+uTime*0.004, el*55.0));
  float w=(el-0.040-(drift-0.5)*0.016)/0.0052, w2=(el-0.012-(drift-0.5)*0.022)/0.0085;
  float reach=smoothstep(1.0,0.45,x);
  float band=exp(-w*w)*smoothstep(0.44,0.74,kitNoise(vec2(az*7.5+uTime*0.0016, 13.0+el*30.0)))
            +exp(-w2*w2)*smoothstep(0.36,0.70,kitNoise(vec2(az*9.0-uTime*0.0012, 31.0+el*40.0)));
  float crest=clamp((drift-0.35)*2.2,0.0,1.0);
  col=mix(col, mix(haze*1.05, vec3(1.02,0.54,0.40), 0.35+0.45*crest), clamp(band,0.0,1.0)*reach*0.72);
  return col;
}
// far ranges and a snow cone standing out of the cloud sea
vec3 distant(vec3 d, vec3 col){
  float el=asin(clamp(d.y,-1.0,1.0));
  if(el>0.13 || el<-0.2) return col;
  float az=atan(d.z,d.x);
  vec2 ring=vec2(cos(az),sin(az));
  vec3 haze=hazeColor(d);
  float sunward=clamp(skySide(d)*0.5+0.5,0.0,1.0);
  for(int i=0;i<3;i++){
    float seed=float(i)*31.7+4.0, freq=i==0?5.0:(i==1?7.5:12.0);
    float open=smoothstep(0.34,0.62,kitNoise(ring*2.1+seed));
    float n=kitNoise(ring*freq+seed)*0.60+kitNoise(ring*freq*3.3+seed)*0.27+kitNoise(ring*freq*11.0+seed)*0.10+kitNoise(ring*freq*37.0+seed)*0.035;
    float top=(i==0?-0.030:(i==1?-0.052:-0.070))-0.030*(1.0-open)+n*n*(i==0?0.078:(i==1?0.064:0.046))*open;
    float m=smoothstep(top+0.0011,top-0.0011,el);
    vec3 tint=i==0?vec3(0.270,0.190,0.470):(i==1?vec3(0.180,0.130,0.385):vec3(0.098,0.070,0.255));
    float near_=i==0?0.34:(i==1?0.54:0.74);
    if(i==1) col=fuji(col, el, az, haze);
    // crests stand out, feet melt into the mist; spurs run down from the peaks and one side takes the sun
    float drop=max(top-el,0.0), depth=smoothstep(0.0,0.030,drop);
    float ang=az+drop*(i==1?-2.2:1.7);
    float spur=smoothstep(0.40,0.62,kitNoise(vec2(cos(ang),sin(ang))*freq*5.0+seed+drop*22.0));
    vec3 rock=tint+vec3(0.230,0.072,0.030)*spur*sunward;
    vec3 ridge=mix(haze,rock,near_*(1.0-0.66*depth));
    ridge+=vec3(0.80,0.36,0.11)*exp(-drop/0.0022)*sunward*sunward*(0.25+0.75*spur);
    col=mix(col, ridge, m);
  }
  return col;
}
void main(){
  vec3 d=normalize(vDir);
  float s=skySide(d), toward=clamp(s*0.5+0.5,0.0,1.0);
  float sunCos=dot(d,SUN_DIRECTION);
  vec3 col=skyGradient(d)+skySunGlow(d);
  // opposite the sun: the pink belt above a blue-grey band of dusk
  float anti=smoothstep(0.1,1.0,-s);
  col=mix(col, vec3(0.50,0.195,0.320), anti*exp(-pow((d.y-0.105)/0.060,2.0))*0.62);
  col=mix(col, vec3(0.110,0.125,0.315), anti*(1.0-smoothstep(-0.02,0.055,d.y))*0.66);
  col=mix(col, hazeColor(d), smoothstep(0.0,-0.075,d.y));
  // high cirrus and a few rows of small puffs
  if(d.y>0.012){
    vec2 p=d.xz/(d.y+0.085);
    vec2 drift=vec2(uTime*0.0016,-uTime*0.0005);
    vec2 q=mat2(0.86,-0.51,0.51,0.86)*p;
    float warp=texture2D(uNoise,q*0.080+drift*0.6).b;
    float streak=texture2D(uNoise,vec2(q.x*0.034,q.y*0.175)+drift+warp*0.13).r;
    float fine=texture2D(uNoise,vec2(q.x*0.105,q.y*0.60)+drift*2.0+warp*0.19).b;
    float patches=texture2D(uNoise,p*0.050+0.31).r;
    float c=smoothstep(0.50,0.80,streak*0.64+fine*0.42)*smoothstep(0.36,0.64,patches);
    float puff=texture2D(uNoise,p*0.34+drift*1.4+warp*0.09).g;
    c=max(c, smoothstep(0.60,0.92,puff)*smoothstep(0.55,0.72,texture2D(uNoise,p*0.063+0.77).b)*0.72);
    vec3 lit=mix(vec3(0.54,0.200,0.360), vec3(1.30,0.500,0.155), pow(toward,2.4));
    lit=mix(lit, vec3(2.3,1.20,0.40), pow(max(sunCos,0.0),16.0));
    col=mix(col,lit,c*0.88*smoothstep(0.012,0.10,d.y)*(1.0-smoothstep(0.45,0.95,d.y)*0.6));
  }
  float disk=smoothstep(0.999928,0.999960,sunCos);
  col+=uDisk*vec3(30.0,17.0,6.0)*disk*(0.65+0.35*sqrt(clamp((sunCos-0.999928)/0.000072,0.0,1.0)));
  float el=asin(clamp(d.y,-1.0,1.0));
  if(el>-0.02){
    vec2 uv=vec2(atan(d.z,d.x)/6.2831853+0.5+uTime*0.000035, sqrt(clamp((el+0.02)/1.5908,0.0,1.0)));
    vec4 cloud=textureLod(uClouds,uv,0.0);
    col=mix(col, col*cloud.a+cloud.rgb+skySunGlow(d)*0.22*(1.0-cloud.a), smoothstep(-0.019,0.022,el));
  }
  if(el>-0.012 && el<0.34){
    float a=atan(d.z,d.x)/6.2831853;
    for(int i=0;i<3;i++){
      float k=float(i);
      float centre=i==0?0.030:(i==1?0.100:0.205), thick=i==0?0.020:(i==1?0.026:0.036);
      float bend=textureLod(uNoise,vec2(a*3.0+k*0.31, el*1.3+k*0.57),0.0).b-0.5;
      float y=el+bend*0.014;
      float room=exp(-pow((y-centre)/thick,2.0));
      if(room<0.03) continue;
      vec2 at=vec2(a*(i==0?3.0:2.0)+k*0.37+uTime*0.00006*(k+1.0), y*(i==2?5.0:7.5)+k*0.29);
      float fine=textureLod(uNoise,at*vec2(3.0,2.2),1.0).b;
      float here=textureLod(uNoise,at,1.0).r*0.84+fine*0.16;
      float under=textureLod(uNoise,at-vec2(0.0,0.07),1.0).r*0.84+fine*0.16;
      float body=smoothstep(0.48,0.70,here)*room;
      if(body<=0.0) continue;
      // lit from below: bright where the band thins out underneath
      float lip=clamp((here-under)*3.6+0.34,0.0,1.0);
      vec3 shade=mix(vec3(0.155,0.120,0.350), vec3(0.470,0.165,0.245), toward*toward);
      vec3 glow=mix(vec3(0.66,0.27,0.40), vec3(1.55,0.66,0.17), pow(toward,2.2));
      glow=mix(glow, vec3(2.4,1.30,0.42), pow(max(sunCos,0.0),22.0));
      col=mix(col, mix(shade,glow,lip), body*(i==2?0.62:0.82));
    }
  }
  col=distant(d,col);
  if(uUseSea>0.5){
    // the gaps between the clouds look down into blue-violet depth, not into the bright horizon
    col=mix(col, mix(vec3(0.062,0.058,0.195), vec3(0.165,0.080,0.175), toward*toward), smoothstep(-0.015,-0.20,d.y));
    if(d.y<0.02 || cameraPosition.y<-20.0){
      vec4 sea=textureLod(uSea,gl_FragCoord.xy/uRes,0.0);
      col=col*sea.a+sea.rgb;
    }
  } else {
    col=mix(col, vec3(0.30,0.19,0.27), smoothstep(0.0,-0.10,d.y));
  }
  gl_FragColor=vec4(col,1.0);
}`;

export function createSky(kit, renderer) {
  const wisps = kit.baker.bake(NOISE_DEF).map;
  const noise = bakeNoise3D(renderer);
  const height = bakeSeaHeight(renderer);
  const clouds = bakeCumulus(renderer, noise);
  const sea = createCloudSea(renderer, noise, height);
  const fragmentShader = skyFragment(kit.noise.GLSL_NOISE);
  const uniformsFor = (disk) => ({ uNoise: { value: wisps }, uClouds: { value: clouds }, uSea: { value: sea.target.texture }, uTime: { value: 0 }, uDisk: { value: disk }, uUseSea: { value: 0 }, uRes: { value: new THREE.Vector2(1, 1) } });
  const materialFor = (uniforms) => new THREE.ShaderMaterial({ uniforms, vertexShader: SKY_VERT, fragmentShader, side: THREE.BackSide, depthWrite: false, fog: false });

  const uniforms = uniformsFor(1);
  const material = materialFor(uniforms);
  const dome = new THREE.Mesh(new THREE.SphereGeometry(5600, 48, 32), material);
  dome.name = 'sky';
  dome.renderOrder = 20;
  dome.frustumCulled = false;
  let main = null;
  // the sea layer lines up with the screen only for the main camera (not for mirrors or probes)
  dome.onBeforeRender = (r, s, camera) => {
    uniforms.uUseSea.value = camera === main ? 1 : 0;
    material.uniformsNeedUpdate = true;
  };

  return {
    dome, sea, uniforms, noise, height, puffs: wisps,
    setSize(w, h) { uniforms.uRes.value.set(w, h); sea.setSize(w, h); },
    update(t, camera) {
      main = camera;
      uniforms.uTime.value = t;
      dome.position.copy(camera.position);
      dome.updateMatrixWorld();
    },
    /** Scene used to prefilter the environment map: same sky, no sun disk. */
    environmentScene() {
      const s = new THREE.Scene();
      s.add(new THREE.Mesh(dome.geometry, materialFor(uniformsFor(0))));
      return s;
    },
  };
}
