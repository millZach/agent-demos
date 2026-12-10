// Stone and gilt for the temple, baked once on the GPU into tileable textures.
import * as THREE from 'three';
import { baked } from '../kit.js';
import { bakeAll } from './bake.js';

// every function here repeats exactly over uv 0..1, so the textures tile without a seam
const STONE = /* glsl */ `
  float vnp(vec2 x, vec2 P){ vec2 i=floor(x), f=fract(x); f=f*f*f*(f*(f*6.0-15.0)+10.0);
    vec2 a = mod(i, P) + 17.0, b = mod(i + 1.0, P) + 17.0;
    return mix(mix(h21(vec2(a.x, a.y)), h21(vec2(b.x, a.y)), f.x), mix(h21(vec2(a.x, b.y)), h21(vec2(b.x, b.y)), f.x), f.y); }
  float fbmp(vec2 q, vec2 f, int oct){ float a=0.5, s=0.0, t=0.0; for(int k=0;k<oct;k++){ s+=a*vnp(q*f + float(k)*7.0, f); t+=a; f*=2.0; a*=0.55; } return s/t; }
  // a vein along the middle contour of a noise field; k sets how narrow
  float vein(float n, float k){ return pow(clamp(1.0 - abs(n - 0.5)*k, 0.0, 1.0), 2.2); }
  vec3 cells(vec2 uv, float n){ vec2 p = uv*n, i = floor(p), f = fract(p); float d1=8.0, d2=8.0, id=0.0;
    for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){ vec2 g=vec2(x,y), c = mod(i+g, n) + 3.0; vec2 o=vec2(h21(c), h21(c+19.7)); float d=length(g+o-f);
      if(d<d1){ d2=d1; d1=d; id=h21(c+7.3); } else if(d<d2) d2=d; }
    return vec3(d1, d2, id); }

  vec3 carrara(vec2 uv, out float veins, out float cloud){
    vec2 w = vec2(fbmp(uv, vec2(4.0), 5), fbmp(uv + 0.37, vec2(4.0), 5)) - 0.5;
    vec2 w2 = vec2(fbmp(uv, vec2(18.0), 4), fbmp(uv + 0.71, vec2(18.0), 4)) - 0.5;
    vec2 q = mat2(1.0, 1.0, -1.0, 2.0)*uv + w*0.62 + w2*0.085;
    cloud = smoothstep(0.42, 0.72, fbmp(q + 0.21, vec2(2.0, 4.0), 6));
    float n1 = fbmp(q, vec2(1.0, 3.0), 6);
    float m1 = smoothstep(0.36, 0.62, fbmp(uv + 0.13, vec2(3.0), 4));
    float n2 = fbmp(q + w2*0.35 + 0.5, vec2(3.0, 7.0), 5);
    float m2 = smoothstep(0.44, 0.66, fbmp(uv + 0.51, vec2(5.0), 4));
    float n3 = fbmp(uv + w*0.22 + w2*0.6, vec2(13.0), 4);
    float v1 = vein(n1, 11.0)*m1, v2 = vein(n2, 15.0)*m2;
    float v3 = vein(n3, 15.0)*smoothstep(0.48, 0.7, fbmp(uv + 0.83, vec2(6.0), 3));
    veins = clamp(v1*0.95 + v2*0.62 + v3*0.34, 0.0, 1.0);
    vec3 c = vec3(0.735, 0.715, 0.678)*(0.9 + 0.2*fbmp(uv, vec2(26.0), 4));
    c = mix(c, vec3(0.46, 0.475, 0.5), cloud*0.5);
    c = mix(c, vec3(0.43, 0.44, 0.46), vein(n1, 3.2)*m1*0.55);
    c = mix(c, vec3(0.15, 0.165, 0.195)*(0.7 + 0.9*fbmp(uv, vec2(48.0), 3)), veins*0.93);
    float rust = smoothstep(0.6, 0.78, fbmp(uv + 0.9, vec2(4.0), 5));
    c = mix(c, c*vec3(1.08, 0.88, 0.62), rust*0.65);
    c *= 0.965 + 0.07*h21(floor(uv*1500.0));
    return c;
  }
  vec3 nero(vec2 uv){
    vec2 w = vec2(fbmp(uv, vec2(5.0), 5), fbmp(uv + 0.4, vec2(5.0), 5)) - 0.5;
    vec2 q = mat2(2.0, 1.0, -1.0, 1.0)*uv + w*0.5;
    vec3 c = vec3(0.009, 0.0085, 0.009)*(0.6 + 1.1*fbmp(uv, vec2(9.0), 5));
    float gold = vein(fbmp(q, vec2(1.0, 3.0), 6), 15.0)*smoothstep(0.4, 0.62, fbmp(uv + 0.2, vec2(4.0), 3));
    float pale = vein(fbmp(q*1.0 + w*0.4 + 0.3, vec2(4.0, 6.0), 5), 18.0)*smoothstep(0.5, 0.68, fbmp(uv + 0.6, vec2(6.0), 3));
    c = mix(c, vec3(0.5, 0.27, 0.065)*(0.6 + 0.8*fbmp(uv, vec2(40.0), 3)), gold);
    c = mix(c, vec3(0.42, 0.4, 0.37), pale*0.7);
    return c;
  }
  vec3 rosso(vec2 uv){
    vec2 w = vec2(fbmp(uv, vec2(6.0), 5), fbmp(uv + 0.4, vec2(6.0), 5)) - 0.5;
    vec3 k = cells(uv + w*0.12, 11.0);
    float m = fbmp(uv + w*0.4, vec2(5.0), 6);
    vec3 c = mix(vec3(0.075, 0.012, 0.01), vec3(0.27, 0.052, 0.027), smoothstep(0.35, 0.68, m));
    c *= 0.72 + 0.56*k.z;
    c = mix(c, vec3(0.045, 0.008, 0.008), smoothstep(0.12, 0.0, k.y - k.x)*0.6);
    float white = vein(fbmp(mat2(1.0, 1.0, -1.0, 2.0)*uv + w*0.7, vec2(2.0, 3.0), 6), 16.0)*smoothstep(0.4, 0.62, fbmp(uv + 0.8, vec2(3.0), 3));
    c = mix(c, vec3(0.55, 0.42, 0.37), white*0.85);
    return c*(0.88 + 0.24*fbmp(uv, vec2(60.0), 3));
  }
  vec3 verde(vec2 uv){
    vec2 w = vec2(fbmp(uv, vec2(7.0), 5), fbmp(uv + 0.4, vec2(7.0), 5)) - 0.5;
    vec3 k = cells(uv + w*0.14, 13.0), k2 = cells(uv + w*0.07 + 0.3, 41.0);
    vec3 c = mix(vec3(0.007, 0.028, 0.019), vec3(0.036, 0.13, 0.083), k.z);
    c = mix(c, vec3(0.1, 0.22, 0.15), step(0.78, k2.z)*smoothstep(0.55, 0.2, k2.x));
    c = mix(c, vec3(0.2, 0.34, 0.26), smoothstep(0.09, 0.0, k.y - k.x)*0.75);
    float white = vein(fbmp(mat2(1.0, 1.0, -1.0, 2.0)*uv + w*0.8 + 0.4, vec2(2.0, 4.0), 6), 18.0);
    return mix(c, vec3(0.5, 0.6, 0.52), white*0.7);
  }
  vec3 giallo(vec2 uv){
    vec2 w = vec2(fbmp(uv, vec2(5.0), 5), fbmp(uv + 0.4, vec2(5.0), 5)) - 0.5;
    float m = fbmp(uv + w*0.5, vec2(6.0), 6);
    vec3 c = mix(vec3(0.46, 0.25, 0.062), vec3(0.74, 0.53, 0.23), smoothstep(0.32, 0.68, m));
    float red = vein(fbmp(mat2(1.0, 1.0, -1.0, 2.0)*uv + w*0.8, vec2(3.0, 4.0), 6), 14.0)*smoothstep(0.38, 0.6, fbmp(uv + 0.5, vec2(4.0), 3));
    c = mix(c, vec3(0.2, 0.055, 0.022), red*0.9);
    return c*(0.9 + 0.2*fbmp(uv, vec2(52.0), 3));
  }`;

const stoneBody = (name, rough) => `albedo = ${name}(uv); height = 0.0; rough = ${rough} + 0.06*fbmp(uv, vec2(12.0), 4); metal = 0.0;`;

const WHITE = /* glsl */ `
  float v, cl; albedo = carrara(uv, v, cl);
  height = -v*0.06 + h21(floor(uv*700.0))*0.012;
  rough = 0.17 + 0.09*cl + 0.12*v + 0.09*smoothstep(0.45, 0.75, fbmp(uv + 0.33, vec2(9.0), 5));
  metal = 0.0;`;

// water gilding: overlapping squares of leaf, burnished unevenly and tarnished in places
const GOLD = /* glsl */ `
  vec2 g = uv*9.0;
  g.y += mod(floor(g.x), 2.0)*0.5;
  vec2 id = mod(floor(g), 9.0), f = fract(g);
  float t = h21(id + 3.0);
  float edge = min(min(f.x, 1.0 - f.x), min(f.y, 1.0 - f.y));
  float seam = 1.0 - smoothstep(0.0, 0.03, edge + (fbmp(uv, vec2(90.0), 3) - 0.5)*0.05);
  float crinkle = fbmp(uv, vec2(54.0), 4);
  float fold = vein(fbmp(mat2(1.0, 1.0, -1.0, 1.0)*uv, vec2(22.0, 9.0), 4), 9.0);
  float tarn = smoothstep(0.5, 0.78, fbmp(uv + 0.2, vec2(5.0), 6));
  vec3 c = vec3(1.0, 0.7, 0.285)*(0.84 + 0.22*t)*(0.9 + 0.2*crinkle);
  c = mix(c, vec3(0.55, 0.3, 0.085), tarn*0.6);
  c = mix(c, c*1.16, seam*0.55);
  c *= 1.0 - 0.3*smoothstep(0.76, 0.9, fbmp(uv, vec2(130.0), 3));
  albedo = c;
  height = crinkle*0.26 + fold*0.1 + seam*0.08 + t*0.012;
  rough = 0.22 + 0.12*t + 0.24*tarn + 0.16*(crinkle - 0.5);
  metal = 1.0;`;

// opus sectile, 12 units to the tile: nero bands, brass fillets, a rosso lozenge and a verde star
// the slabs as already baked; `k` is how many times each repeats across the floor tile
const SLABS = () => STONE + /* glsl */ `
  #define WHITE(p, k) textureLod(tWhite, p, log2(max(1.0, k))).rgb
  #define NERO(p, k) textureLod(tNero, p, log2(max(1.0, k*0.5))).rgb
  #define ROSSO(p, k) textureLod(tRosso, p, log2(max(1.0, k*0.5))).rgb
  #define VERDE(p, k) textureLod(tVerde, p, log2(max(1.0, k*0.5))).rgb
  #define GIALLO(p, k) textureLod(tGiallo, p, log2(max(1.0, k*0.5))).rgb`;

const FLOOR = /* glsl */ `
  vec2 p = uv*12.0;
  vec2 e = min(p, 12.0 - p);
  vec2 q = (p - 6.0)/5.45;
  float brass = 0.0, grout = 0.0;
  vec3 c;
  #define LINE(d, w) brass = max(brass, 1.0 - smoothstep(w, w + 0.006, abs(d))); grout = max(grout, 1.0 - smoothstep(w + 0.018, w + 0.03, abs(d)));
  if (min(e.x, e.y) < 0.55) {
    if (max(e.x, e.y) < 0.55) {
      float r = length(e);
      c = r < 0.36 ? VERDE(uv*3.0, 3.0) : GIALLO(uv*3.0 + 0.3, 3.0);
      LINE(r - 0.36, 0.035)
      LINE(max(e.x, e.y) - 0.55, 0.035)
    } else {
      c = NERO(uv*2.0 + 0.1, 2.0)*1.5;
      float along = e.x < 0.55 ? p.y : p.x, across = e.x < 0.55 ? e.x : e.y;
      float lozenge = abs(fract(along/1.36) - 0.5)*1.36/0.5 + across/0.24;
      if (lozenge < 1.0) c = GIALLO(uv*4.0, 4.0);
      LINE((lozenge - 1.0)*0.2, 0.025)
    }
    LINE(min(e.x, e.y) - 0.55, 0.04)
  } else {
    float d = abs(q.x) + abs(q.y), r = length(q), a = atan(q.y, q.x);
    float corner = length(abs(q) - 0.69);
    if (d > 1.0) {
      c = WHITE(uv*2.0 + 0.4, 2.0)*0.88;
      if (corner < 0.19) c = ROSSO(uv*4.0 + 0.2, 4.0);
      if (corner < 0.09) c = VERDE(uv*5.0, 5.0);
      LINE((corner - 0.19)*5.45, 0.03)
      LINE((corner - 0.09)*5.45, 0.022)
    } else {
      c = ROSSO(uv*2.0, 2.0);
      if (r < 0.64) c = WHITE(uv*3.0 + 0.15, 3.0)*0.92;
      if (r < 0.52) c = NERO(uv*3.0 + 0.7, 3.0)*1.5;
      if (r < 0.44) c = VERDE(uv*3.0 + 0.5, 3.0);
      float star = 0.42*(0.34 + 0.66*pow(abs(cos(a*4.0)), 5.0));
      if (r < star) c = GIALLO(uv*5.0 + 0.1, 5.0);
      if (r < 0.11) c = ROSSO(uv*6.0, 6.0);
      LINE((r - 0.64)*5.45, 0.035) LINE((r - 0.52)*5.45, 0.03) LINE((r - 0.44)*5.45, 0.03) LINE((r - 0.11)*5.45, 0.025)
      LINE((r - star)*3.0, 0.014)
    }
    LINE((d - 1.0)*3.85, 0.04)
  }
  c = mix(c, c*0.35, grout*(1.0 - brass));
  float wear = fbmp(uv, vec2(7.0), 5);
  albedo = mix(c, vec3(0.8, 0.52, 0.2)*(0.7 + 0.5*fbmp(uv, vec2(90.0), 3)), brass);
  height = brass*0.12 - grout*(1.0 - brass)*0.22;
  rough = mix(0.075 + 0.16*smoothstep(0.4, 0.75, wear) + 0.2*grout, 0.3, brass);
  metal = brass;`;

const ALABASTER = /* glsl */ `
  float w = fbmp(uv, vec2(3.0), 5) - 0.5, w2 = fbmp(uv + 0.5, vec2(11.0), 5) - 0.5;
  float band = fbmp(vec2(uv.x + w*0.12, uv.y + w*0.34 + w2*0.07), vec2(2.0, 13.0), 5);
  vec3 c = mix(vec3(0.52, 0.27, 0.095), vec3(0.84, 0.68, 0.45), smoothstep(0.3, 0.52, band));
  c = mix(c, vec3(0.93, 0.88, 0.77), smoothstep(0.52, 0.7, band));
  c = mix(c, vec3(0.36, 0.15, 0.05), vein(band, 24.0)*0.55);
  c = mix(c, vec3(0.97, 0.94, 0.86), smoothstep(0.6, 0.85, fbmp(uv + w, vec2(7.0), 5))*0.6);
  albedo = c; height = 0.0; rough = 0.14 + 0.07*band; metal = 0.0;`;

/** Alabaster passes light: warm from within, brightest where the wall is seen edge on. */
function translucent(set) {
  const m = baked(set, { vertexColors: true, clearcoat: 0.7, clearcoatRoughness: 0.09 }, true);
  m.onBeforeCompile = (sh) => {
    sh.fragmentShader = sh.fragmentShader.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
      float rim = pow(1.0 - clamp(abs(dot(normal, normalize(vViewPosition))), 0.0, 1.0), 1.6);
      totalEmissiveRadiance += diffuseColor.rgb*diffuseColor.rgb*vec3(1.0, 0.62, 0.34)*(0.07 + 0.34*rim);`);
  };
  m.customProgramCacheKey = () => 'temple-alabaster';
  return m;
}

// the sun and the lamps give this room its shape, so the sky's flat fill on stone is held back
function shaded(m, k = 0.42, cap = 0) {
  const before = m.onBeforeCompile, key = m.customProgramCacheKey();
  m.onBeforeCompile = (sh, renderer) => {
    before.call(m, sh, renderer);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <lights_fragment_maps>', THREE.ShaderChunk.lights_fragment_maps.replace('getIBLIrradiance( geometryNormal )', `getIBLIrradiance( geometryNormal )*${k.toFixed(2)}`))
      // the temple is mostly in its own shade, so its soft shadows are taken with fewer taps
      .replace('#include <shadowmap_pars_fragment>', THREE.ShaderChunk.shadowmap_pars_fragment
        .replace('i < 10', 'i < 6').replace('/ 10.0), a', '/ 6.0), a').replace('i < 20', 'i < 12').replace('/ 20.0), a', '/ 12.0), a').replace('shadow /= 20.0', 'shadow /= 12.0'));
    // long straight mouldings throw a lamp back as one unbroken bar of light, so their glints roll off
    if (cap) sh.fragmentShader = sh.fragmentShader.replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
      vec3 glint = reflectedLight.directSpecular;
      reflectedLight.directSpecular = glint/(1.0 + max(glint.r, max(glint.g, glint.b))/${cap.toFixed(2)});`);
  };
  m.customProgramCacheKey = () => `${key}|temple${k}|${cap}`;
  return m;
}

export async function makeMaterials(renderer, large) {
  const s = large ? 1 : 0.5;
  const set = (n, body, relief, extra = {}) => ({ size: n * s, body, relief, pars: STONE, ...extra });
  const { white, black, red, green, yellow, gold, floor, alab } = await bakeAll(renderer, {
    white: set(2048, WHITE, 0.5),
    black: set(1024, stoneBody('nero', '0.09'), 0.3),
    red: set(1024, stoneBody('rosso', '0.13'), 0.3),
    green: set(1024, stoneBody('verde', '0.12'), 0.3),
    yellow: set(1024, stoneBody('giallo', '0.15'), 0.3),
    gold: set(1024, GOLD, 1.7),
    floor: set(2048, FLOOR, 1.4, { pars: SLABS(), inputs: { tWhite: 'white', tNero: 'black', tRosso: 'red', tVerde: 'green', tGiallo: 'yellow' } }),
    alab: set(1024, ALABASTER, 0.3),
  });
  const tiled = (m, tile) => { m.userData.tile = tile; return m; };
  const stone = (b, tile, extra = {}) => tiled(baked(b, { vertexColors: true, ...extra }), tile);
  const plain = (color, roughness, metalness = 0, extra = {}) => new THREE.MeshStandardMaterial({ color: new THREE.Color(color), roughness, metalness, vertexColors: true, ...extra });
  const glow = (color, k) => new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(k), vertexColors: true });
  const all = {
    white: stone(white, 7),
    matte: stone(white, 9, { roughness: 2.1, color: new THREE.Color(0.8, 0.76, 0.7) }), // honed stone for walls and drums
    polished: tiled(baked(white, { vertexColors: true, clearcoat: 0.6, clearcoatRoughness: 0.05 }, true), 8),
    nero: stone(black, 6),
    rosso: stone(red, 5),
    verde: stone(green, 5),
    giallo: stone(yellow, 5),
    gold: stone(gold, 3),
    burnished: stone(gold, 2, { roughness: 0.62 }),
    gilt: stone(gold, 3, { roughness: 1.55, color: new THREE.Color(0.86, 0.82, 0.76) }), // matte leaf, for contrast
    trim: stone(gold, 2, { roughness: 0.9, color: new THREE.Color(0.9, 0.87, 0.82) }),
    floor: tiled(baked(floor, { vertexColors: true }), 12),
    alabaster: tiled(translucent(alab), 3),
    velvet: tiled(new THREE.MeshPhysicalMaterial({ color: new THREE.Color('#4a070c'), roughness: 0.92, sheen: 1, sheenColor: new THREE.Color('#d2434a'), sheenRoughness: 0.42, vertexColors: true, side: THREE.DoubleSide }), 2),
    leather: plain('#ffffff', 0.55, 0),
    paper: plain('#e9dcc0', 0.88, 0),
    wax: plain('#e7d3ab', 0.42, 0, { emissive: new THREE.Color('#7a3d10'), emissiveIntensity: 0.22 }),
    lapis: tiled(new THREE.MeshPhysicalMaterial({ color: new THREE.Color('#071d7a'), roughness: 0.16, clearcoat: 1, clearcoatRoughness: 0.05, vertexColors: true }), 1),
    ruby: new THREE.MeshPhysicalMaterial({ color: new THREE.Color('#7a0410'), roughness: 0.05, metalness: 0.35, clearcoat: 1, vertexColors: true }),
    pearl: new THREE.MeshPhysicalMaterial({ color: new THREE.Color('#e9dfce'), roughness: 0.22, clearcoat: 1, clearcoatRoughness: 0.08, iridescence: 0.5, vertexColors: true }),
    sunGold: glow('#ffb24a', 3.4),
    ember: glow('#ff9a2c', 1.5),
    glass: new THREE.MeshPhysicalMaterial({
      color: new THREE.Color('#dff2ff'), roughness: 0.02, metalness: 0, clearcoat: 1, transparent: true, opacity: 0.16, depthWrite: false, vertexColors: true,
      blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
    }),
  };
  // metals take no diffuse light, so the held-back fill only touches stone, cloth and wax
  for (const name of ['white', 'matte', 'polished', 'nero', 'rosso', 'verde', 'giallo', 'floor', 'alabaster', 'velvet', 'leather', 'paper', 'wax', 'gold', 'burnished', 'gilt']) shaded(all[name]);
  shaded(all.trim, 0.42, 0.7);
  return all;
}
