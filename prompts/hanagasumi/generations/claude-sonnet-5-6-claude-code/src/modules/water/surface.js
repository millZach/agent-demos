// Lake, canals, rivers and koi pond: one water material, a planar mirror at lake level, and the meshes.
import * as THREE from 'three';
import { PREMULTIPLIED_FOG, premultiplied } from './util.js';

export const RIPPLES = 8;
export const WAKES = 10;

const PARS = /* glsl */ `
uniform float uTime, uReflOn, uSunPeak, uReflY;
uniform vec2 uReflSize;
uniform sampler2D uSlope, uFoam, uHeights, uRefl;
uniform mat4 uReflMatrix;
uniform vec4 uRipples[${RIPPLES}];
uniform vec4 uBoats[${WAKES}];
varying vec3 vW; varying vec4 vFlow; varying vec3 vInfo; varying vec2 vRiver; varying vec3 vMix;
float gRag;
vec3 waterSun = vec3(0.0);
vec3 waterSky = vec3(0.0);
vec2 gSlope, gFine; float gVar, gDepth, gFoam, gDist, gRough; vec3 gN;

vec2 waveSlope(vec2 uv, float k){
  vec4 t = texture2D(uSlope, uv);
  gVar += (max(t.b - t.r*t.r, 0.0) + max(t.a - t.g*t.g, 0.0)) * k*k;
  return t.rg * k;
}

void waterSurface(){
  vec2 p = vW.xz;
  float t = uTime;
  gDist = length(cameraPosition - vW);
  gDepth = vW.y - texture2D(uHeights, ((p + 330.0)/1.25 + 0.5)/529.0).r;
  vec2 slope = vec2(0.0);
  gVar = 0.0;
  float foam = 0.0;
  gFine = vec2(0.0);
  float n = texture2D(uFoam, p*0.21 + t*vec2(0.011,0.007)).r;
  float grain = texture2D(uFoam, p*0.83 + t*vec2(0.017,-0.012)).r;
  // 0 = still water as in the lake, 1 = a running stream; a mouth is the blend of the two
  float flow = vFlow.z < 0.001 ? 0.0 : vMix.x;
  if (flow < 0.999) {
    // still water: a slow swell, wind ripples in drifting patches and mirror-calm lanes between them
    float gust = smoothstep(0.40, 0.72, texture2D(uFoam, p/170.0 + t*vec2(0.0031,0.0011)).a);
    mat2 r1 = mat2(0.8,0.6,-0.6,0.8), r2 = mat2(0.36,-0.933,0.933,0.36);
    float calm = mix(0.45, 1.0, smoothstep(0.0, 2.2, gDepth)) * (vFlow.w < -0.5 ? 0.55 : 1.0) * (1.0 - flow);
    slope += waveSlope(p/27.0 + t*vec2(0.0085,0.0033), 0.0085*calm);
    slope += waveSlope((r1*p)/9.4 + t*vec2(-0.017,0.011), (0.0065 + 0.012*gust)*calm) * r1;
    slope += waveSlope((r2*p)/3.1 + t*vec2(0.043,0.019), (0.0042 + 0.026*gust)*calm) * r2;
    vec2 fine = waveSlope(p/1.05 + t*vec2(-0.085,0.062), (0.0022 + 0.017*gust)*calm);
    slope += fine;
    gFine = fine*0.7;
  }
  if (flow > 0.001) {
    vec2 dir = vFlow.xy, perp = vec2(-dir.y, dir.x);
    vec2 f = vec2(vRiver.x, vRiver.y - t*vFlow.z);
    float w = vFlow.w;
    vec2 fs = waveSlope(vec2(vRiver.x, vRiver.y - t*vFlow.z*1.35)/vec2(0.8,1.3), (0.006 + 0.07*w)*flow);
    vec2 s = waveSlope(f/vec2(6.0,9.0), (0.014 + 0.05*w)*flow) + waveSlope(f/vec2(2.1,3.2) + vec2(0.37,0.11), (0.012 + 0.09*w)*flow) + fs;
    slope += perp*s.x + dir*s.y;
    gFine += (perp*fs.x + dir*fs.y)*0.7;
    // the current wanders, so its streaks curl and break instead of ruling straight lines down the channel
    float fx = f.x + (texture2D(uFoam, vec2(f.x*0.06, f.y*0.045)).a - 0.5)*2.4;
    float st2 = texture2D(uFoam, vec2(fx*0.13 + 0.2, f.y*0.03)).b;
    float broken = smoothstep(0.52, 0.80, texture2D(uFoam, vec2(fx*0.07, f.y*0.14)).a);
    foam = max(foam, smoothstep(0.76, 0.98, st2 + grain*0.12) * broken * 0.05 * flow);
    if (w > 0.01) {
      // white water: boiling patches carried down, crossed by short streaks
      float st = texture2D(uFoam, vec2(fx*0.23, f.y*0.09)).b * 0.45 + texture2D(uFoam, vec2(fx*0.5+0.3, f.y*0.21)).r * 0.3
               + texture2D(uFoam, vec2(fx*0.11, f.y*0.075) + 0.61).a * 0.25;
      foam = max(foam, w * smoothstep(0.66 - 0.30*w, 0.84 - 0.18*w, st + (grain - 0.5)*0.22) * flow);
    }
  }
  // rings from fishing floats and fish
  for (int i = 0; i < ${RIPPLES}; i++) {
    vec4 r = uRipples[i];
    if (r.w <= 0.0) continue;
    vec2 d = p - r.xy;
    float d2 = dot(d, d);
    if (d2 > 12.0) continue;
    float dist = sqrt(d2), age = fract((t + r.z)/r.w);
    for (int k = 0; k < 2; k++) {
      float a = fract(age + float(k)*0.5);
      float e = dist - a*2.4 - 0.06;
      float amp = exp(-e*e*26.0) * (1.0-a)*(1.0-a) * smoothstep(0.0, 0.08, a);
      slope += d/max(dist, 0.03) * sin(e*24.0) * amp * 0.11;
    }
  }
  // the wave pattern trailing each moving boat
  for (int i = 0; i < ${WAKES}; i++) {
    vec4 b = uBoats[i];
    if (b.w <= 0.02) continue;
    vec2 d = p - b.xy;
    if (dot(d, d) > 700.0) continue;
    vec2 fw = vec2(sin(b.z), cos(b.z)), rt = vec2(fw.y, -fw.x);
    float back = 2.4 - dot(d, fw), across = dot(d, rt);
    if (back < 0.0) continue;
    float arm = abs(across) - 0.35 - back*0.33;
    float env = exp(-arm*arm*1.3) * exp(-back/13.0) * smoothstep(0.0, 2.0, back) * min(b.w, 1.4);
    slope += rt * sign(across) * cos(arm*5.2) * env * 0.055;
    float churn = exp(-across*across*1.8) * exp(-max(back-4.0, 0.0)/7.0) * smoothstep(3.5, 6.0, back) * min(b.w, 1.0);
    slope += texture2D(uSlope, p*0.45 + t*vec2(0.11,0.07)).rg * churn * 0.035;
  }
  gSlope = slope;
  gN = normalize(vec3(-slope.x, 1.0, -slope.y));
  gRough = clamp(sqrt(sqrt(0.0005 + gVar*1.7)), 0.13, 0.55);
  // foam: a thin ragged line where the water meets land (short dashes, never a net) and a fainter one rolling in
  float dash = smoothstep(0.40, 0.70, grain*0.55 + n*0.45);
  float edge = smoothstep(0.12, 0.025, gDepth + (n-0.5)*0.11);
  float roll = fract(t*0.11 + n*0.9 + texture2D(uFoam, p*0.02).a*2.0);
  float band = smoothstep(0.05, 0.0, abs(gDepth - (0.50 - 0.42*roll) + (grain-0.5)*0.09)) * sin(roll*3.14159) * smoothstep(0.50, 0.74, grain*0.5 + n*0.5);
  foam = max(foam, max(edge*dash*0.75, band*0.32));
  foam = max(foam, smoothstep(0.45, 0.05, vInfo.x + (n-0.5)*0.3) * dash * 0.38);
  // a mountain stream has no ruled edges: its margins are bitten into by the rocks
  gRag = mix(1.0, smoothstep(0.0, 0.8, vInfo.x + (n-0.5)*1.3 + (grain-0.5)*0.5), vMix.z);
  gFoam = clamp(foam, 0.0, 1.0);
}`;

const COMPOSITE = /* glsl */ `
  {
    vec3 V = normalize(cameraPosition - vW);
    float NdV = clamp(dot(gN, V), 0.0, 1.0);
    float fres = 0.02 + 0.98*pow(1.0 - NdV, 5.0);
    fres = clamp(fres*1.1 + 0.085, 0.0, 1.0);
    float sunVis = clamp(waterSun.r / uSunPeak, 0.0, 1.0);

    vec3 sky = waterSky * mix(0.75, 1.0, sunVis);
    vec3 refl = sky;
    float pondW = step(vFlow.w, -0.5);
    vec4 rc = uReflMatrix * vec4(vW.x, uReflY, vW.z, 1.0);
    vec2 ruv = rc.xy / rc.w;
    vec2 camR = normalize(vec2(viewMatrix[0][0], viewMatrix[2][0]) + vec2(1e-5, 0.0));
    vec2 camF = normalize(-vec2(viewMatrix[0][2], viewMatrix[2][2]) + vec2(0.0, 1e-5));
    // close to the eye the mirror stays nearly whole, so hulls and lanterns reflect as shapes rather than blots
    float k = smoothstep(0.0, 0.7, gDepth) * (1.0/(1.0 + gDist*0.004)) * mix(0.5, 1.0, smoothstep(4.0, 34.0, gDist));
    vec2 soft = gSlope - gFine;
    ruv += vec2(dot(soft, camR)*0.55, dot(soft, camF)*1.25) * k;
    // where the ripples squeeze the image together, read a softer level of it instead of letting it break up
    float foot = max(length(dFdx(ruv)*uReflSize), length(dFdy(ruv)*uReflSize));
    float mirrorW = vInfo.z * uReflOn * (1.0 - smoothstep(2.2, 2.7, abs(vW.y - uReflY)));
    if (mirrorW < 0.999) {
      // no mirror here (streams above lake level): darken toward the banks as if they stood over it, with blossom flecks
      vec2 w = vW.xz + gSlope*9.0;
      float nb = textureLod(uFoam, w*0.07, 1.0).a;
      float bank = smoothstep(0.30, 0.78, nb*0.7 + (1.0 - smoothstep(0.2, 2.8, vInfo.x))*0.65) * step(vInfo.x, 20.0);
      vec3 bankCol = mix(vec3(0.016,0.028,0.012), vec3(0.19,0.07,0.09), smoothstep(0.66, 0.86, textureLod(uFoam, w*0.27, 0.0).r)) * (0.45 + 0.9*sunVis);
      refl = mix(sky*mix(0.72, 0.5, pondW), bankCol, bank*0.82);
    }
    if (mirrorW > 0.001) {
      float lod = clamp(max(gRough*8.0 - 1.1, log2(max(foot, 1.0))*0.8), 0.0, 5.0);
      float sm = 0.0025 + gRough*gRough*0.075;
      vec3 m = textureLod(uRefl, ruv, lod).rgb * 0.44
             + textureLod(uRefl, ruv + vec2(0.0, sm), lod + 0.6).rgb * 0.28
             + textureLod(uRefl, ruv - vec2(0.0, sm), lod + 0.6).rgb * 0.28;
      refl = mix(refl, m, mirrorW);
    }

    float d = max(gDepth, 0.0);
    vec3 scatter = mix(vec3(0.004, 0.030, 0.048), vec3(0.040, 0.125, 0.092), exp(-d*0.85));
    scatter *= vec3(0.62, 0.72, 0.98) + vec3(1.25, 0.82, 0.42) * sunVis * 0.9;
    // warm light carried through the ripples when looking toward the low sun
    float toSun = pow(max(dot(-V.xz, normalize(uSunDirW.xz)) / max(length(V.xz), 0.05), 0.0), 3.0);
    scatter += vec3(0.075, 0.042, 0.010) * toSun * sunVis * (0.4 + 6.0*max(dot(gSlope, gSlope), 0.0));
    float body = 1.0 - exp(-d * (0.45 + 0.65/max(NdV, 0.28)) * 0.75);
    // the koi pond stays clear enough to watch the fish
    body *= mix(1.0, 0.55, pondW);
    scatter *= mix(1.0, 0.55, pondW);

    // caustic light dancing on the shallow bed, warped so that no honeycomb shows through
    vec2 warp = vec2(texture2D(uFoam, vW.xz*0.12).r, texture2D(uFoam, vW.xz*0.12 + 0.43).r) * 0.34;
    float c1 = texture2D(uFoam, vW.xz*0.23 + warp + uTime*vec2(0.017, 0.011)).g;
    float c2 = texture2D(uFoam, vW.xz*0.31 - warp - uTime*vec2(0.013, 0.019)).g;
    vec3 caustic = vec3(0.55, 0.36, 0.15) * c1 * c2 * 0.55 * sunVis * smoothstep(1.2, 0.15, d) * smoothstep(0.05, 0.3, d) * (1.0 - fres);

    vec3 spec = min(reflectedLight.directSpecular, vec3(14.0));
    // small glints that twinkle on the near ripples
    vec3 Rr = reflect(-V, normalize(vec3(-gSlope.x*2.1, 1.0, -gSlope.y*2.1)));
    spec += waterSun * pow(max(dot(Rr, uSunDirW), 0.0), 420.0) * 1.2 * exp(-gDist/170.0);

    float a = fres + (1.0 - fres)*body;
    vec3 col = refl * vec3(0.93, 0.96, 1.0) * fres + scatter * body * (1.0 - fres) + spec + caustic;
    // foam is matte and takes the colour of the light
    vec3 foamCol = vec3(0.24, 0.25, 0.40) + waterSun * 0.058;
    col = mix(col, foamCol, gFoam*0.9);
    a = mix(a, 1.0, gFoam*0.9);
    float edgeFade = smoothstep(-0.015, 0.07, gDepth) * vInfo.y * gRag;
    gl_FragColor = vec4(col*edgeFade, a*edgeFade);
  }
`;

function waterMaterial(ctx, uniforms) {
  const material = new THREE.MeshStandardMaterial({ color: 0x000000, roughness: 0.15, metalness: 0, ...premultiplied });
  material.name = 'water';
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniforms);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nattribute vec4 aFlow; attribute vec3 aInfo, aMix; attribute vec2 aUv;\nvarying vec3 vW; varying vec4 vFlow; varying vec3 vInfo; varying vec2 vRiver; varying vec3 vMix;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvW = (modelMatrix*vec4(transformed,1.0)).xyz; vFlow = aFlow; vInfo = aInfo; vRiver = aUv; vMix = aMix;');
    let begin = THREE.ShaderChunk.lights_fragment_begin;
    const start = begin.indexOf('getSunLightInfo( sunLight, directLight );');
    const at = start < 0 ? -1 : begin.indexOf('RE_Direct( directLight,', start);
    if (at >= 0) begin = `${begin.slice(0, at)}waterSun = directLight.color;\n${begin.slice(at)}`;
    else begin += '\nwaterSun = vec3(uSunPeak, uSunPeak*0.56, uSunPeak*0.25);';
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\nuniform vec3 uSunDirW;\n${PARS}`)
      .replace('#include <normal_fragment_maps>', 'waterSurface(); normal = normalize((viewMatrix*vec4(gN,0.0)).xyz);')
      .replace('#include <lights_physical_fragment>', 'roughnessFactor = gRough;\n#include <lights_physical_fragment>')
      .replace('#include <lights_fragment_begin>', begin)
      .replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>
  #ifdef USE_ENVMAP
    waterSky = radiance / max(envMapIntensity, 0.02);
  #else
    waterSky = vec3(0.45, 0.36, 0.5);
  #endif
  radiance = vec3(0.0);`)
      .replace('#include <opaque_fragment>', COMPOSITE)
      .replace('#include <fog_fragment>', PREMULTIPLIED_FOG);
  };
  material.customProgramCacheKey = () => 'sakura-water';
  return material;
}

// ---------- geometry ----------
class Surface {
  constructor() { this.pos = []; this.flow = []; this.info = []; this.mix = []; this.uv = []; this.idx = []; }
  /** mix: [how much it runs like a stream, is it a river (cut away where the lake mesh lies), ragged margins] */
  vert(x, y, z, flow, info, u, v, mix = [0, 0, 0]) {
    this.pos.push(x, y, z); this.flow.push(...flow); this.info.push(...info); this.uv.push(u, v); this.mix.push(...mix);
    return this.pos.length / 3 - 1;
  }
  build() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3));
    const n = new Float32Array(this.pos.length);
    for (let i = 1; i < n.length; i += 3) n[i] = 1;
    g.setAttribute('normal', new THREE.BufferAttribute(n, 3));
    g.setAttribute('aFlow', new THREE.Float32BufferAttribute(this.flow, 4));
    g.setAttribute('aInfo', new THREE.Float32BufferAttribute(this.info, 3));
    g.setAttribute('aUv', new THREE.Float32BufferAttribute(this.uv, 2));
    g.setAttribute('aMix', new THREE.Float32BufferAttribute(this.mix, 3));
    g.setIndex(this.idx);
    g.computeBoundingSphere();
    return g;
  }
}

/** A grid aligned with the terrain grid, so the shoreline is crisp and exact. */
function lakeGeometry(layout) {
  const { lake } = layout;
  const s = new Surface();
  const STEP = 2.5, ids = new Map();
  const near = (x, z) => {
    if (layout.pointInPolygon(x, z, lake.polygon)) return true;
    const p = lake.polygon;
    for (let i = 0, j = p.length - 1; i < p.length; j = i++) if (layout.segDist(x, z, p[j][0], p[j][1], p[i][0], p[i][1]).d < 3.8) return true;
    return false;
  };
  const xs = lake.polygon.map((p) => p[0]), zs = lake.polygon.map((p) => p[1]);
  const i0 = Math.floor((Math.min(...xs) - 3 + 330) / STEP), i1 = Math.ceil((Math.max(...xs) + 3 + 330) / STEP);
  const j0 = Math.floor((Math.min(...zs) - 3 + 330) / STEP), j1 = Math.ceil((Math.max(...zs) + 3 + 330) / STEP);
  const inside = new Map(), mask = new Uint8Array(264 * 264);
  const test = (i, j) => {
    const k = j * 1000 + i;
    let v = inside.get(k);
    if (v === undefined) inside.set(k, (v = near(-330 + i * STEP, -330 + j * STEP)));
    return v;
  };
  const vert = (i, j) => {
    const k = j * 1000 + i;
    let v = ids.get(k);
    if (v === undefined) {
      const x = -330 + i * STEP, z = -330 + j * STEP;
      ids.set(k, (v = s.vert(x, lake.level, z, [0, 0, 0, 0], [50, 1, 1], x, z)));
    }
    return v;
  };
  for (let j = j0; j < j1; j++) for (let i = i0; i < i1; i++) {
    if (!test(i, j) && !test(i + 1, j) && !test(i, j + 1) && !test(i + 1, j + 1)) continue;
    // stop at the harbour quay wall
    if (-330 + i * STEP > 4.9) continue;
    const a = vert(i, j), b = vert(i + 1, j), c = vert(i + 1, j + 1), d = vert(i, j + 1);
    s.idx.push(a, d, c, a, c, b);
    mask[j * 264 + i] = 255;
  }
  return { geometry: s.build(), mask };
}

/** Cut away whatever a channel has over the lake's grid cells, so the two surfaces meet edge to edge:
    no doubled water at a mouth and no line across it. */
function cutUnderLake(s, mask) {
  const STEP = 2.5, cell = (v) => Math.floor((v + 330) / STEP);
  const source = s.idx;
  s.idx = [];
  const attrs = [['pos', 3], ['flow', 4], ['info', 3], ['uv', 2], ['mix', 3]];
  /** A new vertex inside triangle tri with barycentric weights w. */
  const blend = (tri, w) => {
    for (const [name, n] of attrs) {
      const a = s[name];
      for (let k = 0; k < n; k++) a.push(w[0] * a[tri[0] * n + k] + w[1] * a[tri[1] * n + k] + w[2] * a[tri[2] * n + k]);
    }
    return s.pos.length / 3 - 1;
  };
  const clip = (poly, axis, limit, sign) => {
    const out = [];
    for (let i = 0; i < poly.length; i++) {
      const a = poly[i], b = poly[(i + 1) % poly.length], da = (a[axis] - limit) * sign, db = (b[axis] - limit) * sign;
      if (da >= 0) out.push(a);
      if (da >= 0 !== db >= 0) out.push(a.map((v, k) => v + (b[k] - v) * (da / (da - db))));
    }
    return out;
  };
  for (let t = 0; t < source.length; t += 3) {
    const tri = [source[t], source[t + 1], source[t + 2]];
    const xs = tri.map((i) => s.pos[i * 3]), zs = tri.map((i) => s.pos[i * 3 + 2]);
    const i0 = cell(Math.min(...xs)), i1 = cell(Math.max(...xs)), j0 = cell(Math.min(...zs)), j1 = cell(Math.max(...zs));
    const open = [];
    let covered = 0;
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) (mask[j * 264 + i] ? covered++ : open.push([i, j]));
    if (!covered || !s.mix[tri[0] * 3 + 1]) { s.idx.push(...tri); continue; }
    for (const [i, j] of open) {
      // polygon corners carry [x, z, barycentric weights]
      let poly = [0, 1, 2].map((k) => [xs[k], zs[k], +(k === 0), +(k === 1), +(k === 2)]);
      poly = clip(poly, 0, -330 + i * STEP, 1);
      poly = clip(poly, 0, -330 + (i + 1) * STEP, -1);
      poly = clip(poly, 1, -330 + j * STEP, 1);
      poly = clip(poly, 1, -330 + (j + 1) * STEP, -1);
      if (poly.length < 3) continue;
      const ids = poly.map((p) => blend(tri, p.slice(2)));
      for (let k = 1; k + 1 < ids.length; k++) s.idx.push(ids[0], ids[k], ids[k + 1]);
    }
  }
}

/** Resample [x, z, y, width] points to an even spacing. */
function resample(pts, spacing) {
  const out = [];
  for (let i = 0; i + 1 < pts.length; i++) {
    const a = pts[i], b = pts[i + 1], len = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const n = Math.max(1, Math.ceil(len / spacing));
    for (let k = 0; k < n; k++) out.push(a.map((v, j) => v + (b[j] - v) * (k / n)));
  }
  out.push(pts[pts.length - 1].slice());
  return out;
}

/** Keep the stretch of a channel that is outside the lake (plus a fading overlap) and on the island. */
function trimChannel(layout, pts) {
  const inLake = pts.map((p) => layout.pointInPolygon(p[0], p[1], layout.lake.polygon));
  let a = 0, b = pts.length - 1;
  while (a < b && inLake[a]) a++;
  while (b > a && inLake[b]) b--;
  const fadeStart = a > 0, fadeEnd = b < pts.length - 1;
  a = Math.max(0, a - 4); b = Math.min(pts.length - 1, b + 4);
  let cut = false;
  for (let i = a; i <= b; i++) if (layout.rimDistance(pts[i][0], pts[i][1]) < 0.2) { b = i; cut = true; break; }
  return { pts: pts.slice(a, b + 1), fadeStart, fadeEnd: fadeEnd && !cut, cut };
}

/** End a channel exactly on the lip it pours over ({x, y, z, dx, dz}: the lip and the way the water leaves). */
function toLip(pts, lip) {
  const along = (p) => (p[0] - lip.x) * lip.dx + (p[1] - lip.z) * lip.dz;
  const near = (p) => Math.hypot(p[0] - lip.x, p[1] - lip.z) < 14;
  const out = pts.filter((p) => !(near(p) && along(p) > -0.6));
  const last = out[out.length - 1];
  // just under the falling sheet, which would otherwise be hidden behind the faded surface
  if (last) out.push([lip.x, lip.z, lip.y - 0.05, last[3]]);
  return out;
}

function channelInto(s, pts, { across = 6, widen = 0, lift = 0, speed = () => 0.5, steep = () => 0, refl = () => 1, fadeStart = false, fadeEnd = false, lip = null, mouth = () => 1, level = null, rough = () => 0, noise = null }) {
  const rows = [];
  let len = 0;
  for (let i = 0; i < pts.length; i++) {
    const p = pts[i], a = pts[Math.max(0, i - 1)], c = pts[Math.min(pts.length - 1, i + 1)];
    if (i) len += Math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]);
    const dx = c[0] - a[0], dz = c[1] - a[1], l = Math.hypot(dx, dz) || 1;
    const m = mouth(p), g = rough(p);
    // a mountain stream pinches and spreads, and its surface heaves over the stones
    const w = (p[3] + widen) * (1 + g * noise3(noise, len * 0.31, p[0] * 0.07) * 0.6);
    let fade = 1;
    if (fadeStart) fade *= Math.min(1, i / 6);
    if (fadeEnd) fade *= Math.min(1, (pts.length - 1 - i) / 6);
    // the surface hands over to the falling sheet at the lip
    if (lip && Math.hypot(p[0] - lip.x, p[1] - lip.z) < 14) fade *= THREE.MathUtils.clamp(((lip.x - p[0]) * lip.dx + (lip.z - p[1]) * lip.dz) / 1.8, 0, 1);
    const flow = [dx / l, dz / l, speed(i, p), steep(i, p)];
    const row = [];
    for (let k = 0; k <= across; k++) {
      const o = (k / across - 0.5) * w;
      // at a lake mouth the channel lies exactly in the lake's plane, or the edge between them shows as a line
      const h = level ? level(p) : 1, y = (p[2] + lift) * h + g * noise3(noise, len * 0.8, o * 0.9) * 0.34;
      const bank = Math.max(0, w / 2 - widen / 2 - Math.abs(o));
      row.push(s.vert(p[0] - (dz / l) * o, y, p[1] + (dx / l) * o, flow, [50 + (bank - 50) * m, fade, 1 + (refl(p) - 1) * m], o, len, [m, level ? 1 : 0, g]));
    }
    rows.push(row);
  }
  for (let j = 0; j + 1 < rows.length; j++) for (let k = 0; k < across; k++) {
    const a = rows[j][k], b = rows[j][k + 1], c = rows[j + 1][k + 1], d = rows[j + 1][k];
    s.idx.push(a, b, c, a, c, d);
  }
}

const noise3 = (noise, a, b) => (noise ? noise.noise3(a, b, 0.5) : 0);

export function buildSurfaces(ctx, tex, look) {
  const { layout, root, env } = ctx;
  const ripples = Array.from({ length: RIPPLES }, () => new THREE.Vector4(0, 0, 0, 0));
  const boats = Array.from({ length: WAKES }, () => new THREE.Vector4(0, 0, 0, 0));
  const reflection = createReflection(ctx, look);
  const lake = lakeGeometry(layout);
  const offLake = (p) => {
    const poly = layout.lake.polygon;
    if (layout.pointInPolygon(p[0], p[1], poly)) return 0;
    let d = 1e9;
    for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) d = Math.min(d, layout.segDist(p[0], p[1], poly[j][0], poly[j][1], poly[i][0], poly[i][1]).d);
    return d;
  };
  /** 0 at a lake mouth, 1 once the channel is well clear of the lake: how much it looks like a stream. */
  const mouth = (p) => THREE.MathUtils.smoothstep(offLake(p), 4.5, 15);
  /** The same for its height, which must stay at the lake's (zero) as far as the lake mesh reaches. */
  const level = (p) => THREE.MathUtils.smoothstep(offLake(p), 7.6, 19);
  const uniforms = {
    uTime: ctx.uniforms.uTime,
    uSlope: { value: tex.slope }, uFoam: { value: tex.foam }, uHeights: { value: tex.heights },
    uRefl: { value: reflection.target.texture }, uReflMatrix: { value: reflection.matrix }, uReflOn: reflection.on,
    uReflY: reflection.level, uReflSize: { value: reflection.size },
    uSunDirW: { value: env.sunDirection }, uSunPeak: { value: env.sunColor.r * env.sunIntensity },
    uRipples: { value: ripples }, uBoats: { value: boats },
  };
  const material = waterMaterial(ctx, uniforms);
  const meshes = [];
  const add = (geometry, name, order) => {
    const m = new THREE.Mesh(geometry, material);
    m.name = name;
    m.renderOrder = order;
    m.receiveShadow = true;
    root.add(m);
    meshes.push(m);
    reflection.hidden.push(m);
    return m;
  };

  add(lake.geometry, 'water:lake', 1);
  const lx = layout.lake.polygon.map((p) => p[0]), lz = layout.lake.polygon.map((p) => p[1]);
  reflection.boxes.push(new THREE.Box3(new THREE.Vector3(Math.min(...lx), -0.1, Math.min(...lz)), new THREE.Vector3(Math.max(...lx), 0.1, Math.max(...lz))));

  // canals, rivers and ponds share one mesh
  const lipNear = (p) => {
    const f = layout.falls.find((q) => Math.hypot(q.x - p[0], q.z - p[1]) < 9);
    return f ? { x: f.x, y: f.y, z: f.z, dx: f.dir[0], dz: f.dir[1] } : null;
  };
  const inland = new Surface();
  const weirs = [];
  /** How far (x,z) is outside the nearest river's bank (negative: in the river), and the water level there. */
  const riverAt = (x, z) => {
    let best = { d: 1e9, level: 0 };
    for (const r of layout.rivers) for (let i = 0; i + 1 < r.pts.length; i++) {
      const a = r.pts[i], b = r.pts[i + 1];
      const q = layout.segDist(x, z, a[0], a[1], b[0], b[1]);
      const d = q.d - (a[3] + (b[3] - a[3]) * q.t) / 2;
      if (d < best.d) best = { d, level: a[2] + (b[2] - a[2]) * q.t };
    }
    return best;
  };
  for (const c of layout.canals) {
    const dense = resample(layout.smoothPath(c.pts, 2).map((p) => [p[0], p[1], c.level + (c.name === 'canal-south' ? 0.004 : 0), c.width]), 2);
    const t = trimChannel(layout, dense);
    // a canal stops at the river's edge; where it stands higher than the river it spills in over a small weir
    const into = (p) => riverAt(p[0], p[1]).d < -0.3;
    let a = 0, b = t.pts.length - 1;
    while (a < b && into(t.pts[a])) a++;
    while (b > a && into(t.pts[b])) b--;
    let pts = t.pts.slice(a, b + 1);
    let lip = t.cut ? lipNear(pts[pts.length - 1]) : null;
    if (lip) pts = toLip(pts, lip);
    for (const [end, prev, cut] of [[pts[pts.length - 1], pts[pts.length - 3], b < t.pts.length - 1], [pts[0], pts[2], a > 0]]) {
      if (!cut || !prev) continue;
      const rv = riverAt(end[0], end[1]);
      const l = Math.hypot(end[0] - prev[0], end[1] - prev[1]) || 1;
      if (c.level - rv.level > 0.25) {
        const dir = [(end[0] - prev[0]) / l, (end[1] - prev[1]) / l];
        weirs.push({ x: end[0], z: end[1], top: end[2], bottom: rv.level, dir, width: c.width });
        lip = { x: end[0], z: end[1], dx: dir[0], dz: dir[1] };
      }
    }
    channelInto(inland, pts, { lip, mouth, across: 4, widen: 0.1, speed: () => 0.45, fadeStart: a === 0 && (t.fadeStart || c.name !== 'canal-harbour'), fadeEnd: b === t.pts.length - 1 && t.fadeEnd });
    for (let i = 0; i < pts.length; i += 20) reflection.boxes.push(new THREE.Box3().setFromCenterAndSize(new THREE.Vector3(pts[i][0], c.level, pts[i][1]), new THREE.Vector3(48, 1, 48)));
  }

  // rivers: foaming where they run steep, calm in the pools
  const plunge = layout.cascades.map((c) => [c.x + c.dir[0] * 2.5, c.z + c.dir[1] * 2.5, c.bottom]);
  for (const r of layout.rivers) {
    const dense = resample(r.pts, 1.3);
    const t = trimChannel(layout, dense);
    const lip = t.cut ? lipNear(t.pts[t.pts.length - 1]) : null;
    if (lip) t.pts = toLip(t.pts, lip);
    const slopeOf = (i) => {
      const a = t.pts[Math.max(0, i - 2)], b = t.pts[Math.min(t.pts.length - 1, i + 2)];
      return Math.max(0, (a[2] - b[2]) / (Math.hypot(b[0] - a[0], b[1] - a[1]) || 1));
    };
    const steep = (i, p) => {
      let w = THREE.MathUtils.smoothstep(slopeOf(i), 0.07, 0.55);
      for (const q of plunge) if (Math.abs(p[2] - q[2]) < 1.5) w = Math.max(w, 1 - Math.hypot(p[0] - q[0], p[1] - q[1]) / 7);
      // water quickens and whitens as it reaches the lip of the island
      if (t.cut) w = Math.max(w, 0.75 * THREE.MathUtils.smoothstep(i, t.pts.length - 14, t.pts.length - 1));
      return THREE.MathUtils.clamp(w, 0, 1);
    };
    channelInto(inland, t.pts, {
      lip, mouth, level, across: 4, widen: 1.0, lift: 0.012, noise: ctx.kit.noise,
      rough: (p) => (r.name === 'river' ? THREE.MathUtils.smoothstep(p[2], 1.2, 4) : 0),
      speed: (i, p) => 0.55 + Math.min(1.6, slopeOf(i) * 2.5) * 2.2 + steep(i, p) * 1.2,
      steep, refl: (p) => 1 - THREE.MathUtils.smoothstep(p[2], 0.9, 2.2),
    });
  }

  // koi pond: mirrored by the same pass when the camera is beside it
  for (const p of layout.ponds) {
    const SEG = 48, RINGS = 6, ids = [];
    for (let j = 0; j <= RINGS; j++) {
      const rr = ((p.r + 0.2) * j) / RINGS, row = [];
      for (let i = 0; i <= SEG; i++) {
        const a = (i / SEG) * Math.PI * 2, x = p.x + Math.cos(a) * rr, z = p.z + Math.sin(a) * rr;
        row.push(inland.vert(x, p.level, z, [0, 0, 0, -1], [p.r - rr + 0.25, 1, 1], x, z));
      }
      ids.push(row);
    }
    for (let j = 0; j < RINGS; j++) for (let i = 0; i < SEG; i++) inland.idx.push(ids[j][i], ids[j + 1][i + 1], ids[j + 1][i], ids[j][i], ids[j][i + 1], ids[j + 1][i + 1]);
    reflection.ponds.push({ x: p.x, z: p.z, r: p.r, level: p.level, box: new THREE.Box3(new THREE.Vector3(p.x - p.r, p.level - 0.1, p.z - p.r), new THREE.Vector3(p.x + p.r, p.level + 0.1, p.z + p.r)) });
  }
  cutUnderLake(inland, lake.mask);
  add(inland.build(), 'water:inland', 1.2);

  return { material, uniforms, ripples, boats, meshes, reflection, weirs };
}

// ---------- the mirror at lake level ----------
function createReflection(ctx, look) {
  const { root } = ctx;
  const target = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, depthBuffer: true, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter });
  const virtual = new THREE.PerspectiveCamera();
  const matrix = new THREE.Matrix4();
  const on = { value: 0 };
  const boxes = [], hidden = [], ponds = [];
  const level = { value: 0 };
  const mirrorSize = new THREE.Vector2(1, 1);

  const trigger = new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute([0, -400, 0, 0, -400, 0, 0, -400, 0], 3)), new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false, depthTest: false }));
  trigger.name = 'water:mirror';
  trigger.frustumCulled = false;
  trigger.renderOrder = -1000;
  root.add(trigger);

  const size = new THREE.Vector2(), frustum = new THREE.Frustum(), vp = new THREE.Matrix4();
  const camPos = new THREE.Vector3(), forward = new THREE.Vector3(), up = new THREE.Vector3(), look_ = new THREE.Vector3();
  const plane = new THREE.Plane(), clip = new THREE.Vector4(), q = new THREE.Vector4(), saved = new THREE.Vector3(), centre = new THREE.Vector3();
  let busy = false, small = null, unseen = null;

  trigger.onBeforeRender = (renderer, scene, camera) => {
    if (busy || camera !== ctx.camera) return;
    camPos.setFromMatrixPosition(camera.matrixWorld);
    vp.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    frustum.setFromProjectionMatrix(vp);
    // beside a pond the mirror stands at the pond's level; otherwise at the lake's
    const pond = ponds.find((p) => camPos.y > p.level + 0.05 && Math.hypot(camPos.x - p.x, camPos.z - p.z) < p.r + 40 && frustum.intersectsBox(p.box));
    const PLANE = pond ? pond.level : 0;
    if (!pond && (camPos.y <= PLANE + 0.05 || !boxes.some((b) => frustum.intersectsBox(b)))) { on.value = 0; return; }
    level.value = PLANE;
    busy = true;

    renderer.getDrawingBufferSize(size);
    const w = Math.max(64, Math.round(size.x * 0.55)), h = Math.max(64, Math.round(size.y * 0.55));
    if (target.width !== w || target.height !== h) target.setSize(w, h);
    mirrorSize.set(w, h);

    forward.set(0, 0, -1).transformDirection(camera.matrixWorld);
    up.set(0, 1, 0).transformDirection(camera.matrixWorld);
    virtual.position.set(camPos.x, 2 * PLANE - camPos.y, camPos.z);
    virtual.up.set(up.x, -up.y, up.z);
    look_.set(camPos.x + forward.x, 2 * PLANE - (camPos.y + forward.y), camPos.z + forward.z);
    virtual.lookAt(look_);
    virtual.near = camera.near; virtual.far = camera.far;
    virtual.updateMatrixWorld();
    virtual.projectionMatrix.copy(camera.projectionMatrix);
    virtual.projectionMatrix.elements[8] *= -1;

    matrix.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1);
    matrix.multiply(virtual.projectionMatrix).multiply(virtual.matrixWorldInverse);

    // oblique near plane: nothing below the water gets into the mirror
    plane.set(new THREE.Vector3(0, 1, 0), -PLANE).applyMatrix4(virtual.matrixWorldInverse);
    clip.set(plane.normal.x, plane.normal.y, plane.normal.z, plane.constant);
    const e = virtual.projectionMatrix.elements;
    q.x = (Math.sign(clip.x) + e[8]) / e[0];
    q.y = (Math.sign(clip.y) + e[9]) / e[5];
    q.z = -1;
    q.w = (1 + e[10]) / e[14];
    clip.multiplyScalar(2 / clip.dot(q));
    e[2] = clip.x; e[6] = clip.y; e[10] = clip.z + 1 - 0.002; e[14] = clip.w;
    virtual.projectionMatrixInverse.copy(virtual.projectionMatrix).invert();

    // small far-off detail is not worth drawing twice
    if (!small) {
      small = [];
      scene.traverse((o) => {
        if (!o.isMesh || o.userData.farShadow !== false || o.userData.reflect) return;
        // only where missing: overwriting a sphere its owner set made held props vanish across the island
        if (o.isInstancedMesh) { if (!o.boundingSphere) o.computeBoundingSphere(); } else if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere();
        const s = o.isInstancedMesh ? o.boundingSphere : o.geometry.boundingSphere;
        if (s) small.push({ o, s });
      });
    }
    const off = [];
    const hide = (o) => { if (o && o.visible) { o.visible = false; off.push(o); } };
    for (const m of hidden) hide(m);
    // what hangs under the island is clipped from the mirror anyway, and grass blades and fine joinery are too
    // small to read in rippled water: do not even submit them
    if (!unseen) {
      unseen = [];
      scene.traverse((o) => { if (o.isMesh && /^(underside|spire|grass-)|:fine$/.test(o.name)) unseen.push(o); });
    }
    for (const m of unseen) hide(m);
    for (const { o, s } of small) if (centre.copy(s.center).applyMatrix4(o.matrixWorld).distanceTo(camPos) - s.radius > 45) hide(o);
    const sky = look?.sky;
    hide(sky?.sea);
    let disk = null;
    if (sky?.dome) {
      saved.copy(sky.dome.position);
      sky.dome.position.copy(virtual.position);
      sky.dome.updateMatrixWorld();
      if (sky.uniforms?.uDisk) { disk = sky.uniforms.uDisk.value; sky.uniforms.uDisk.value = 0; }
    }

    const previous = renderer.getRenderTarget();
    const auto = renderer.shadowMap.autoUpdate, matrices = scene.matrixWorldAutoUpdate;
    renderer.shadowMap.autoUpdate = false;
    scene.matrixWorldAutoUpdate = false;
    renderer.setRenderTarget(target);
    renderer.state.buffers.depth.setMask(true);
    renderer.clear();
    renderer.render(scene, virtual);
    renderer.setRenderTarget(previous);
    renderer.shadowMap.autoUpdate = auto;
    scene.matrixWorldAutoUpdate = matrices;

    if (sky?.dome) {
      sky.dome.position.copy(saved);
      sky.dome.updateMatrixWorld();
      if (disk !== null) sky.uniforms.uDisk.value = disk;
    }
    for (const o of off) o.visible = true;
    on.value = 1;
    busy = false;
  };

  return { target, matrix, on, boxes, hidden, trigger, ponds, level, size: mirrorSize };
}
