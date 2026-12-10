// Walnut studio surfaces, baked once on the GPU.
import * as THREE from 'three';
import { bake, baked } from '../kit.js';
import { DESK } from '../layout.js';

const W = (DESK.x1 - DESK.x0).toFixed(1), D = (DESK.z1 - DESK.z0).toFixed(1);

// Plain-sawn walnut: growth rings are cylinders around a pith that wanders along the board,
// so a flat cut through them gives straight grain at the edges and arches down the middle.
const WOOD = /* glsl */ `
  void wood(vec2 p, float width, float seed, out vec3 col, out float height, out float rough){
    float u = p.x + seed*37.0, v = p.y;
    float w1 = f2(vec2(u*0.45, v*1.6 + seed*9.0)) - 0.5;
    float w2 = f2(vec2(u*1.7, v*6.0)) - 0.5;
    float pithV = width*(0.25 + 0.5*h21(vec2(seed, 2.0))) + (f2(vec2(u*0.16, seed)) - 0.5)*1.9;
    float pithD = 0.18 + 1.15*smoothstep(0.25, 0.75, f2(vec2(u*0.2 + 11.0, seed*3.0)));
    float ring = length(vec2(v - pithV + w1*0.55, pithD + w1*0.18))*7.5 + w2*0.55;
    float t = fract(ring);
    float late = smoothstep(0.45, 0.93, t)*(1.0 - smoothstep(0.93, 1.0, t));
    float tone = f2(vec2(u*0.28 + 3.0, v*1.9 + seed*5.0));
    float streak = n2(vec2(u*1.3 + w1*3.0, v*34.0 + w2*9.0));
    float fine = n2(vec2(u*7.0, v*190.0 + w2*40.0));
    vec3 deep = vec3(0.016, 0.007, 0.003), body = vec3(0.075, 0.033, 0.013), warm = vec3(0.205, 0.098, 0.036);
    col = mix(body, warm, smoothstep(0.42, 0.76, tone));
    col = mix(col, deep, late*0.8 + smoothstep(0.62, 0.9, streak)*0.35);
    col *= 0.84 + 0.32*fine;
    // open pores: short dark slits along the grain, thicker in the early wood
    vec3 c = worley(vec2(u*13.0, v*92.0 + w1*14.0));
    float pore = smoothstep(0.30, 0.10, c.x)*step(0.42 + 0.3*late, c.z);
    col *= 1.0 - 0.55*pore;
    height = 0.5 + fine*0.05 - pore*0.3 - late*0.04;
    rough = 0.27 + 0.14*streak + 0.3*pore + 0.1*late;
  }`;

const DESKTOP = /* glsl */ `
  vec2 p = uv*vec2(${W}, ${D});
  float edges[7] = float[7](0.0, 1.45, 2.55, 4.3, 5.45, 6.75, ${D});
  int i = 0;
  for (int k = 1; k < 6; k++) if (p.y >= edges[k]) i = k;
  float from = edges[i], to = edges[i+1];
  float hgt, rgh; vec3 c;
  wood(vec2(p.x, p.y - from), to - from, float(i)*1.73 + 0.4, c, hgt, rgh);
  float seam = smoothstep(0.012, 0.002, min(p.y - from, to - p.y));
  c *= 1.0 - 0.6*seam; hgt -= seam*0.25; rgh += seam*0.2;
  // years of use: hairline scratches in a few directions, and the polish gone dull in places
  float scratch = 0.0;
  for (int k = 0; k < 3; k++) {
    float a = 0.35 + float(k)*1.9;
    vec2 q = mat2(cos(a), -sin(a), sin(a), cos(a))*p;
    scratch += smoothstep(0.80, 0.86, n2(vec2(q.x*1.6, q.y*150.0)))*smoothstep(0.55, 0.75, n2(q*vec2(0.9, 2.5) + float(k)*17.0));
  }
  rgh += scratch*0.22; c += scratch*0.012; hgt -= scratch*0.05;
  float scuff = smoothstep(0.52, 0.8, f2(p*0.75));
  rgh += scuff*0.12;
  // the ghost of an earlier coffee cup, beside the coaster
  float r = length(p - vec2(12.55, 5.7));
  float ring = smoothstep(0.032, 0.006, abs(r - 0.55 - 0.012*n2(p*14.0)))*smoothstep(0.25, 0.7, n2(p*3.0 + 4.0));
  c *= 1.0 - 0.28*ring; rgh -= ring*0.16;
  albedo = c; height = hgt; rough = rgh; metal = 0.0;`;

const PLANK = /* glsl */ `
  float hgt, rgh; vec3 c;
  wood(uv*vec2(4.0, 2.0), 2.0, 4.2, c, hgt, rgh);
  albedo = c*0.78; height = hgt; rough = rgh + 0.08; metal = 0.0;`;

const LEATHER = /* glsl */ `
  vec2 p = uv*30.0;
  vec3 c = worley(p + (vec2(f2(p*0.6), f2(p*0.6 + 9.0)) - 0.5)*1.6);
  float cell = smoothstep(0.0, 0.22, c.y - c.x);
  float fine = n2(uv*420.0);
  albedo = vec3(0.021, 0.017, 0.016)*(0.8 + 0.35*cell + 0.2*fine + 0.25*f2(uv*5.0));
  height = cell*0.5 + fine*0.08;
  rough = 0.52 - 0.12*cell + 0.2*f2(uv*3.0);
  metal = 0.0;`;

const CORK = /* glsl */ `
  vec2 p = uv*55.0;
  vec3 a = worley(p), b = worley(p*2.7 + 5.0);
  vec3 c = mix(vec3(0.16, 0.075, 0.028), vec3(0.42, 0.24, 0.10), a.z);
  c = mix(c, vec3(0.07, 0.03, 0.012), step(0.8, b.z)*smoothstep(0.5, 0.2, b.x));
  albedo = c*(0.8 + 0.3*f2(uv*7.0));
  height = (1.0 - a.x)*0.5 + (1.0 - b.x)*0.2;
  rough = 0.92; metal = 0.0;`;

// Cream stoneware: iron speckle under a clear glaze, pooled a little darker toward the foot.
const GLAZE = /* glsl */ `
  vec2 p = uv*vec2(150.0, 55.0);
  vec3 a = worley(p), b = worley(p*0.42 + 3.0);
  float speck = smoothstep(0.26, 0.10, a.x)*step(0.72, a.z) + smoothstep(0.30, 0.12, b.x)*step(0.84, b.z);
  vec3 c = mix(vec3(0.66, 0.56, 0.42), vec3(0.48, 0.36, 0.23), smoothstep(0.45, 0.05, uv.y)*0.8);
  c *= 0.9 + 0.18*f2(uv*vec2(9.0, 4.0));
  c = mix(c, vec3(0.07, 0.035, 0.018), clamp(speck, 0.0, 1.0)*0.85);
  float foot = smoothstep(0.075, 0.062, uv.y);
  albedo = mix(c, vec3(0.30, 0.17, 0.09)*(0.7 + 0.6*n2(p*4.0)), foot);
  height = f2(uv*vec2(26.0, 11.0))*0.35 - speck*0.05 + foot*n2(p*4.0)*0.3;
  rough = mix(0.11 + 0.08*f2(uv*14.0), 0.85, foot);
  metal = 0.0;`;

// Drawn metal: fine streaks around the part, a few handling marks.
const BRUSHED = /* glsl */ `
  float s = n2(vec2(uv.x*6.0, uv.y*700.0))*0.6 + n2(vec2(uv.x*17.0, uv.y*1500.0))*0.4;
  float smudge = smoothstep(0.45, 0.8, f2(uv*vec2(5.0, 3.0)));
  albedo = vec3(0.92) - 0.16*s - 0.12*smudge;
  height = s*0.25;
  rough = 0.17 + 0.2*s + 0.22*smudge;
  metal = 1.0;`;

const PAPER = /* glsl */ `
  float fibre = f2(uv*vec2(190.0, 190.0));
  float tooth = n2(uv*620.0);
  albedo = vec3(0.96) - 0.07*fibre - 0.03*f2(uv*9.0);
  height = fibre*0.5 + tooth*0.2;
  rough = 0.9; metal = 0.0;`;

const PLASTER = /* glsl */ `
  float a = f2(uv*14.0), b = f2(uv*60.0);
  albedo = vec3(0.9) + 0.2*(a - 0.5) + 0.08*(b - 0.5);
  height = a*0.5 + b*0.35;
  rough = 0.93; metal = 0.0;`;

const TERRACOTTA = /* glsl */ `
  vec3 a = worley(uv*vec2(90.0, 40.0));
  vec3 c = vec3(0.34, 0.12, 0.055)*(0.75 + 0.5*f2(uv*vec2(8.0, 5.0)));
  c = mix(c, vec3(0.55, 0.42, 0.32), smoothstep(0.55, 0.8, f2(uv*vec2(5.0, 9.0) + 2.0))*0.45);
  albedo = c*(1.0 - 0.3*step(0.8, a.z)*smoothstep(0.4, 0.15, a.x));
  height = n2(uv*vec2(160.0, 70.0))*0.3 + f2(uv*vec2(20.0, 10.0))*0.3;
  rough = 0.86; metal = 0.0;`;

export async function makeSets(renderer, large) {
  const s = large ? 1 : 0.5;
  const set = (width, height, body, relief, extra = {}) => bake(renderer, { width: Math.round(width * s), height: Math.round(height * s), body, relief, pars: WOOD, ...extra });
  const jobs = {
    desk: set(4096, 1824, DESKTOP, 2.2),
    plank: set(1024, 512, PLANK, 1.8, { repeat: [1, 1] }),
    leather: set(1024, 1024, LEATHER, 2.4, { repeat: [1, 1] }),
    cork: set(1024, 1024, CORK, 2.4),
    glaze: set(2048, 768, GLAZE, 1.6),
    brushed: set(512, 1024, BRUSHED, 0.7, { repeat: [1, 1] }),
    paper: set(1024, 1024, PAPER, 1.2, { repeat: [1, 1] }),
    plaster: set(1024, 1024, PLASTER, 2.5, { repeat: [24, 14] }),
    terracotta: set(1024, 512, TERRACOTTA, 2.0),
  };
  // every surface compiles at once
  const names = Object.keys(jobs);
  const done = await Promise.all(names.map((n) => jobs[n]));
  const sets = Object.fromEntries(names.map((n, i) => [n, done[i]]));
  for (const t of Object.values(sets.plank)) t.wrapS = t.wrapT = THREE.MirroredRepeatWrapping;
  return sets;
}

/** The finished materials the props are built from. */
export async function makeMaterials(renderer, large) {
  const sets = await makeSets(renderer, large);
  const metal = (color, roughness = 1, extra = {}) => baked(sets.brushed, { color: new THREE.Color(color), roughness, ...extra });
  const plain = (color, roughness, metalness = 0, extra = {}) => new THREE.MeshStandardMaterial({ color: new THREE.Color(color), roughness, metalness, ...extra });
  const gloss = (color, roughness, extra = {}) => new THREE.MeshPhysicalMaterial({ color: new THREE.Color(color), roughness, clearcoat: 1, clearcoatRoughness: 0.12, ...extra });
  return {
    sets, metal, plain, gloss,
    desktop: baked(sets.desk, { clearcoat: 0.42, clearcoatRoughness: 0.22, envMapIntensity: 0.9 }, true),
    wood: baked(sets.plank, { clearcoat: 0.25, clearcoatRoughness: 0.35 }, true),
    leather: baked(sets.leather, {}),
    cork: baked(sets.cork, {}),
    glaze: baked(sets.glaze, { clearcoat: 1, clearcoatRoughness: 0.06 }, true),
    brass: metal('#d6a24c'),
    brassShell: metal('#cf9a46', 1.15, { side: THREE.DoubleSide }),
    steel: metal('#b9bcc2', 0.9),
    alu: metal('#4a4d55', 1.35),
    gunmetal: plain('#1a1b20', 0.34, 0.8),
    black: plain('#0b0b0d', 0.42),
    rubber: plain('#101012', 0.72),
    terracotta: baked(sets.terracotta, { side: THREE.DoubleSide }),
  };
}
