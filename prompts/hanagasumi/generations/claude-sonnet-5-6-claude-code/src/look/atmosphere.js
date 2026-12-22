// Golden-hour palette, the aerial haze shared by sky, clouds and every fogged material, and the lighting patches.
import * as THREE from 'three';

// Sun: about 11 degrees up, west-south-west.
const az = (20 * Math.PI) / 180, el = (11.2 * Math.PI) / 180;
export const SUN_DIR = new THREE.Vector3(-Math.cos(el) * Math.cos(az), Math.sin(el), Math.cos(el) * Math.sin(az)).normalize();

export const LIGHT = {
  sunColor: new THREE.Color().setRGB(1.0, 0.505, 0.175),
  sunIntensity: 13.5,
  hemiSky: new THREE.Color().setRGB(0.38, 0.45, 0.88),
  hemiGround: new THREE.Color().setRGB(0.62, 0.34, 0.17),
  hemiIntensity: 1.5,
  fillColor: new THREE.Color().setRGB(0.44, 0.46, 0.86),
  fillIntensity: 0.72,
  environmentIntensity: 0.34,
  exposure: 0.8,
};

const v3 = (v) => `vec3(${v.x.toFixed(5)},${v.y.toFixed(5)},${v.z.toFixed(5)})`;

/** GLSL: skyHorizon(dir), skyGradient(dir), skySunGlow(dir), hazeAmount(ray from camera, camera height), hazeColor(dir). */
export const ATMOSPHERE_GLSL = /* glsl */ `
#ifndef SAKURA_ATMOSPHERE
#define SAKURA_ATMOSPHERE
const vec3 SUN_DIRECTION = ${v3(SUN_DIR)};
// cosine of the angle from the sun measured around the horizon
float skySide(vec3 d){ return dot(normalize(d.xz+vec2(1e-5)), normalize(SUN_DIRECTION.xz)); }
// linear HDR: values near 1 are already very bright after the tone map, keep them for the sun side only
vec3 skyHorizon(vec3 d){
  float s = skySide(d);
  float t = clamp(s*0.5+0.5, 0.0, 1.0);
  vec3 c = mix(vec3(0.215,0.170,0.385), vec3(0.62,0.270,0.310), smoothstep(0.0,0.62,t));
  c = mix(c, vec3(0.98,0.385,0.150), smoothstep(0.55,0.90,t));
  return mix(c, vec3(1.18,0.530,0.135), pow(max(s,0.0),6.0));
}
vec3 skyGradient(vec3 d){
  float t = clamp(skySide(d)*0.5+0.5, 0.0, 1.0);
  float h = max(d.y, 0.0);
  vec3 low = mix(vec3(0.235,0.225,0.520), vec3(0.80,0.325,0.270), smoothstep(0.35,0.95,t));
  vec3 mid = mix(vec3(0.105,0.165,0.450), vec3(0.265,0.205,0.415), smoothstep(0.45,1.0,t));
  vec3 zenith = vec3(0.022,0.060,0.245);
  vec3 c = mix(skyHorizon(d), low, smoothstep(0.0,0.11,h));
  c = mix(c, mid, smoothstep(0.06,0.32,h));
  c = mix(c, zenith, smoothstep(0.22,0.95,h));
  return c;
}
vec3 skySunGlow(vec3 d){
  float c = max(dot(d,SUN_DIRECTION),0.0);
  return vec3(0.34,0.125,0.022)*pow(c,7.0) + vec3(0.55,0.255,0.055)*pow(c,48.0) + vec3(1.5,0.82,0.28)*pow(c,420.0);
}
float hazeDensity(float y){ return 0.00019*exp(-clamp(y,-45.0,900.0)*0.017); }
float hazeAmount(vec3 ray, float camY){
  float dist = length(ray);
  float y1 = camY + ray.y;
  float rho = (hazeDensity(camY) + 4.0*hazeDensity(0.5*(camY+y1)) + hazeDensity(y1))/6.0;
  float od = dist*(rho + 0.000045) + max(dist-700.0,0.0)*0.00021;
  od *= smoothstep(20.0, 190.0, dist);
  return 1.0-exp(-od);
}
vec3 hazeColor(vec3 d){
  vec3 c = skyHorizon(d)*0.74;
  c = mix(c, vec3(0.20,0.24,0.52), clamp(d.y*1.5+0.02,0.0,0.6));
  // the underside melts into a dim violet mist rather than a bright one
  c = mix(c, c*vec3(0.62,0.62,0.86), smoothstep(-0.05,-0.45,d.y));
  return c + skySunGlow(d)*0.30;
}
#endif
`;

/** Replace three's fog chunks so that every material with fog gets height haze lit by the sun. */
export function patchFog() {
  THREE.ShaderChunk.fog_pars_vertex = /* glsl */ `
#ifdef USE_FOG
  varying float vFogDepth; varying vec3 vFogRay;
#endif`;
  THREE.ShaderChunk.fog_vertex = /* glsl */ `
#ifdef USE_FOG
  vFogDepth = -mvPosition.z;
  vFogRay = transpose(mat3(viewMatrix)) * mvPosition.xyz;
#endif`;
  THREE.ShaderChunk.fog_pars_fragment = /* glsl */ `
#ifdef USE_FOG
  uniform vec3 fogColor; varying float vFogDepth; varying vec3 vFogRay;
  #ifdef FOG_EXP2
    uniform float fogDensity;
  #else
    uniform float fogNear; uniform float fogFar;
  #endif
  ${ATMOSPHERE_GLSL}
#endif`;
  THREE.ShaderChunk.fog_fragment = /* glsl */ `
#ifdef USE_FOG
  {
    vec3 fogDir = normalize(vFogRay);
    float fogF = hazeAmount(vFogRay, cameraPosition.y);
    #ifdef FOG_EXP2
      fogF = 1.0 - pow(max(1.0-fogF,0.0), fogDensity);
    #endif
    gl_FragColor.rgb = mix(gl_FragColor.rgb, hazeColor(fogDir), fogF);
  }
#endif`;
}

/**
 * Lighting additions to every lit material:
 *  - shadow-aware backlight for materials that define TRANSLUCENCY
 *  - a golden rim on silhouettes that face the sun from behind (roof edges, blossom crowns, people)
 *  - warm bounce off the sunlit ground and walls, so shaded streets glow instead of turning flat blue
 */
export function patchLighting() {
  let chunk = THREE.ShaderChunk.lights_fragment_begin;
  if (chunk.includes('SAKURA_RIM')) return;
  const start = chunk.indexOf('getSunLightInfo( sunLight, directLight );');
  const call = 'RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );';
  const at = chunk.indexOf(call, start);
  if (start < 0 || at < 0) throw new Error('lighting patch: sun light loop not found');
  const sunCode = /* glsl */ `
    { // SAKURA_RIM
      float rimNoV = saturate(dot(geometryNormal, geometryViewDir));
      float rimBack = saturate(dot(geometryViewDir, -directLight.direction)*0.7+0.3);
      float rimUp = dot(geometryNormal, viewMatrix[1].xyz);
      float rim = pow(1.0-rimNoV, 3.0) * rimBack*rimBack * (1.0-smoothstep(0.72,0.98,rimUp)) * saturate(dot(geometryNormal, directLight.direction)*1.5+0.65);
      reflectedLight.directSpecular += directLight.color * vec3(1.0,1.08,0.95) * (material.diffuseColor*0.6+0.05) * rim * 1.05;
    }
    #ifdef TRANSLUCENCY
    {
      float back = pow(saturate(dot(geometryViewDir, -directLight.direction)), 3.0);
      float through = saturate(dot(-geometryNormal, directLight.direction)*0.6+0.4);
      reflectedLight.directDiffuse += directLight.color * material.diffuseColor * float(TRANSLUCENCY) * (0.34*through + 0.85*back) * RECIPROCAL_PI;
    }
    #endif
`;
  chunk = chunk.slice(0, at + call.length) + sunCode + chunk.slice(at + call.length);

  const hemi = 'irradiance += getHemisphereLightIrradiance( hemisphereLights[ i ], geometryNormal );';
  const hemiAt = chunk.indexOf(hemi);
  const end = chunk.indexOf('#endif', hemiAt);
  if (hemiAt < 0 || end < 0) throw new Error('lighting patch: hemisphere loop not found');
  const bounce = /* glsl */ `
  {
    vec3 bounceN = (vec4(geometryNormal, 0.0) * viewMatrix).xyz;
    float away = saturate(-dot(bounceN.xz, normalize(vec2(${SUN_DIR.x.toFixed(4)}, ${SUN_DIR.z.toFixed(4)}))));
    irradiance += vec3(1.0, 0.57, 0.24) * (0.70 - 0.36*bounceN.y + 0.34*away);
  }`;
  chunk = chunk.slice(0, end + 6) + bounce + chunk.slice(end + 6);
  THREE.ShaderChunk.lights_fragment_begin = chunk;
}
