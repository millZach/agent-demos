// The prism room's surfaces: walnut, marble, bark and drafting-blue baked or drawn once, and one
// cut-crystal shader that fakes refraction, dispersion and facet fire from a studio cube.
import * as THREE from 'three';
import { clock, col, rng, canvasTexture, NOISE, resolution } from '../common.js';
import { DESK } from '../layout.js';
import { bake, baked } from '../kit.js';
import { goldMat } from '../levels/marble.js';

export const FOG = { color: col('#070818'), density: 0.009 };

// copied from the walnut room (its module does not export it): plain-sawn walnut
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
    vec3 deep = vec3(0.022, 0.009, 0.004), body = vec3(0.11, 0.047, 0.018), warm = vec3(0.31, 0.15, 0.055);
    col = mix(body, warm, smoothstep(0.42, 0.76, tone));
    col = mix(col, deep, late*0.8 + smoothstep(0.62, 0.9, streak)*0.35);
    col *= 0.84 + 0.32*fine;
    vec3 c = worley(vec2(u*13.0, v*92.0 + w1*14.0));
    float pore = smoothstep(0.30, 0.10, c.x)*step(0.42 + 0.3*late, c.z);
    col *= 1.0 - 0.55*pore;
    height = 0.5 + fine*0.05 - pore*0.3 - late*0.04;
    rough = 0.24 + 0.14*streak + 0.3*pore + 0.1*late;
  }`;

const WALNUT = /* glsl */ `
  float hg, rg; vec3 c;
  wood(uv*vec2(9.0, 2.2), 2.2, 3.1, c, hg, rg);
  albedo = c; height = hg; rough = rg; metal = 0.0;`;

const MARBLE = /* glsl */ `
  vec2 p = uv*vec2(8.0, 2.0);
  vec2 w = vec2(f2(p*0.8), f2(p*0.8 + vec2(5.2, 1.3))) - 0.5;
  vec2 q = p + w*1.9;
  float big = pow(1.0 - abs(sin(q.x*1.3 + q.y*2.6 + f2(q*1.7)*5.0)), 9.0)*smoothstep(0.28, 0.6, f2(p*1.1 + 9.0));
  float thin = pow(1.0 - abs(sin(q.x*3.7 - q.y*4.3 + f2(q*3.0)*7.0)), 34.0);
  float hair = pow(1.0 - abs(sin(q.x*7.1 + q.y*5.9 + f2(q*5.0)*9.0)), 50.0)*smoothstep(0.4, 0.7, f2(p*2.0));
  float cloud = f2(q*2.2);
  vec3 c = mix(vec3(0.76, 0.73, 0.68), vec3(0.50, 0.50, 0.52), smoothstep(0.42, 0.78, cloud));
  c = mix(c, vec3(0.10, 0.12, 0.17), clamp(big*1.1, 0.0, 0.9));
  c = mix(c, vec3(0.24, 0.23, 0.24), thin*0.7 + hair*0.45);
  float au = pow(1.0 - abs(sin(q.x*0.9 + q.y*3.4 + f2(q*1.2 + 3.0)*8.0)), 60.0)*smoothstep(0.42, 0.62, f2(p*0.9 + 2.0));
  au = clamp(au*1.6, 0.0, 1.0);
  c *= 0.95 + 0.1*n2(uv*vec2(900.0, 230.0));
  albedo = mix(c, vec3(1.0, 0.66, 0.24), au); metal = au;
  rough = mix(0.13 + 0.12*cloud, 0.26, au); height = 0.5 - big*0.03 - au*0.05;`;

const BARK = /* glsl */ `
  vec2 p = uv*vec2(18.0, 5.0);
  vec2 w = vec2(f2(p*0.5), f2(p*0.5 + 7.0)) - 0.5;
  float ridge = 1.0 - abs(f2(vec2(p.x*0.55, p.y*2.6) + w*2.4)*2.0 - 1.0);
  vec3 cell = worley(vec2(p.x*1.3, p.y*3.4) + w*1.5);
  float crack = smoothstep(0.0, 0.16, cell.y - cell.x);
  float moss = smoothstep(0.52, 0.7, f2(uv*vec2(14.0, 3.0) + 4.0));
  float tuft = n2(uv*vec2(520.0, 130.0))*0.6 + n2(uv*vec2(260.0, 70.0))*0.4;
  vec3 c = mix(vec3(0.018, 0.012, 0.007), vec3(0.13, 0.082, 0.042), pow(ridge, 2.0))*(0.55 + 0.45*crack);
  c = mix(c, mix(vec3(0.012, 0.055, 0.016), vec3(0.11, 0.27, 0.045), tuft*tuft*1.5), moss);
  albedo = c; height = ridge*0.6*crack + moss*tuft*0.5; rough = mix(0.55 + 0.2*cell.z, 0.95, moss); metal = 0.0;`;

// cyanotype plates ruled with a draughtsman's constructions; drawn to wrap along the rail
function draftTextures() {
  const W = 2048, H = 256;
  const draw = (g, ink, faint) => {
    const r = rng(1913);
    g.strokeStyle = ink; g.fillStyle = ink; g.lineCap = 'round';
    const line = (x0, y0, x1, y1, w = 1.6, dash = []) => { g.setLineDash(dash); g.lineWidth = w; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke(); g.setLineDash([]); };
    const ring = (x, y, rad, w = 1.6, a0 = 0, a1 = Math.PI * 2, dash = []) => { g.setLineDash(dash); g.lineWidth = w; g.beginPath(); g.arc(x, y, rad, a0, a1); g.stroke(); g.setLineDash([]); };
    const text = (s, x, y, px = 15) => { g.font = `600 ${px}px "Consolas", "DejaVu Sans Mono", monospace`; g.fillText(s, x, y); };
    g.globalAlpha = faint;
    for (let x = 0; x < W; x += 16) line(x + 0.5, 0, x + 0.5, H, x % 128 ? 0.8 : 1.8);
    for (let y = 8; y < H; y += 16) line(0, y + 0.5, W, y + 0.5, (y - 8) % 64 ? 0.8 : 1.6);
    g.globalAlpha = 1;
    for (const y of [9, 17, H - 17, H - 9]) line(0, y, W, y, y === 17 || y === H - 17 ? 1.4 : 3);
    for (let x = 0; x < W; x += 8) line(x, 17, x, x % 64 ? (x % 32 ? 22 : 27) : 33, 1.4);
    for (let n = 0; n < 4; n++) {
      const x = n * 512;
      // compass rose with centre lines
      for (const rad of [66, 52, 20]) ring(x + 96, 130, rad, rad === 52 ? 3 : 1.5);
      line(x + 14, 130, x + 178, 130, 1.2, [14, 4, 3, 4]); line(x + 96, 50, x + 96, 212, 1.2, [14, 4, 3, 4]);
      for (let k = 0; k < 24; k++) { const a = (k / 24) * Math.PI * 2; line(x + 96 + Math.cos(a) * 52, 130 + Math.sin(a) * 52, x + 96 + Math.cos(a) * (k % 3 ? 58 : 66), 130 + Math.sin(a) * (k % 3 ? 58 : 66), 1.2); }
      line(x + 96, 130, x + 96 + Math.cos(-0.7) * 66, 130 + Math.sin(-0.7) * 66, 2);
      text(`R ${(40 + n * 8).toFixed(1)}`, x + 142, 74);
      // dimensioned elevation with arrowheads
      g.lineWidth = 2.5; g.strokeRect(x + 210, 78, 120, 92); g.lineWidth = 1.4; g.strokeRect(x + 228, 94, 84, 60);
      line(x + 210, 78, x + 330, 170, 0.9); line(x + 330, 78, x + 210, 170, 0.9);
      for (const [ax, dir] of [[x + 210, 1], [x + 330, -1]]) { line(ax, 174, ax, 214, 1); g.beginPath(); g.moveTo(ax, 204); g.lineTo(ax + dir * 13, 199); g.lineTo(ax + dir * 13, 209); g.fill(); }
      line(x + 210, 204, x + 330, 204, 1.4); text(['800', '1800', '450', '16:9'][n], x + 252, 198);
      // isometric block
      const ix = x + 392, iy = 132, s = 34;
      const P = [[0, -s * 1.2], [s, -s * 0.62], [s, s * 0.55], [0, s * 1.15], [-s, s * 0.55], [-s, -s * 0.62], [0, -0.04 * s]];
      for (const [a, b] of [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 0], [6, 1], [6, 3], [6, 5]]) line(ix + P[a][0], iy + P[a][1], ix + P[b][0], iy + P[b][1], 2.2);
      for (let k = 1; k < 7; k++) line(ix - s + k * 4.6, iy - s * 0.62 + k * 2.7, ix - s + k * 4.6, iy + s * 0.55 + k * 2.7, 0.9);
      // arcs and a note
      ring(x + 478, 170, 74, 1.6, Math.PI, Math.PI * 1.5); ring(x + 478, 170, 52, 1, Math.PI, Math.PI * 1.5, [6, 5]);
      line(x + 404, 170, x + 478, 170, 1.4); line(x + 478, 96, x + 478, 170, 1.4); line(x + 478, 170, x + 426, 118, 1);
      text('45°', x + 438, 158);
      text(['SECTION A-A', 'DETAIL B', 'PLAN VIEW', 'ELEVATION'][n], x + 206, 58, 17);
      text(`SCALE 1:${5 ** (1 + (n % 2))}  DWG ${100 + n * 7}`, x + 206, 232, 13);
      for (let k = 0; k < 6; k++) { const yy = 198 + k * 6; line(x + 352, yy, x + 352 + 30 + r() * 70, yy, 1); }
    }
  };
  const map = canvasTexture(W, H, (g) => {
    const r = rng(77);
    g.fillStyle = '#0a2a66'; g.fillRect(0, 0, W, H);
    for (let i = 0; i < 900; i++) {
      const x = r() * W, y = r() * H, rad = 8 + r() * 60;
      for (const dx of [-W, 0, W]) {
        const shade = g.createRadialGradient(x + dx, y, 0, x + dx, y, rad);
        shade.addColorStop(0, i % 2 ? 'rgba(2,10,40,0.20)' : 'rgba(40,104,190,0.17)');
        shade.addColorStop(1, 'rgba(10,40,100,0)');
        g.fillStyle = shade; g.fillRect(x + dx - rad, y - rad, rad * 2, rad * 2);
      }
    }
    draw(g, 'rgba(226,240,255,0.95)', 0.2);
  });
  const glow = canvasTexture(W, H, (g) => { g.fillStyle = '#000'; g.fillRect(0, 0, W, H); draw(g, '#cfe6ff', 0.12); });
  for (const t of [map, glow]) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 16; }
  return { map, glow };
}

function leafTextures() {
  const W = 512, H = 256;
  const veins = (g, color, width) => {
    g.strokeStyle = color; g.lineCap = 'round';
    g.lineWidth = width * 2.4; g.beginPath(); g.moveTo(0, H / 2); g.quadraticCurveTo(W * 0.5, H * 0.47, W, H / 2); g.stroke();
    for (let i = 1; i < 10; i++) {
      const x = (i / 10.5) * W;
      for (const s of [-1, 1]) {
        g.lineWidth = width * (1.3 - i * 0.07);
        g.beginPath(); g.moveTo(x, H / 2); g.quadraticCurveTo(x + 38, H / 2 + s * 40, x + 92, H / 2 + s * (112 - i * 3)); g.stroke();
      }
    }
  };
  const map = canvasTexture(W, H, (g) => {
    const grad = g.createLinearGradient(0, 0, W, 0);
    grad.addColorStop(0, '#0c3b22'); grad.addColorStop(0.55, '#1f6b35'); grad.addColorStop(1, '#6f9a3a');
    g.fillStyle = grad; g.fillRect(0, 0, W, H);
    const r = rng(12);
    for (let i = 0; i < 2600; i++) { g.fillStyle = r() < 0.5 ? 'rgba(0,18,8,0.16)' : 'rgba(150,220,110,0.11)'; g.beginPath(); g.arc(r() * W, r() * H, 1 + r() * 4, 0, 7); g.fill(); }
    veins(g, 'rgba(196,226,130,0.75)', 3);
  });
  const glow = canvasTexture(W, H, (g) => { g.fillStyle = '#000'; g.fillRect(0, 0, W, H); veins(g, '#7dffd0', 1.6); });
  return { map, glow };
}

// ---- cut crystal -----------------------------------------------------------------------------
const CRYSTAL_VERT = /* glsl */ `
  attribute vec3 aEdge;
  varying vec3 vW, vN, vO, vE;
  void main(){
    vec4 p = vec4(position, 1.0); vec3 n = normal; vO = position;
    #ifdef USE_INSTANCING
      p = instanceMatrix * p;
      mat3 im = mat3(instanceMatrix);
      n = im * (n / vec3(dot(im[0], im[0]), dot(im[1], im[1]), dot(im[2], im[2])));
      vO += instanceMatrix[3].xyz * 0.731;
    #endif
    vec4 w = modelMatrix * p; vW = w.xyz;
    mat3 mm = mat3(modelMatrix);
    vN = mm * (n / vec3(dot(mm[0], mm[0]), dot(mm[1], mm[1]), dot(mm[2], mm[2])));
    vE = aEdge;
    gl_Position = projectionMatrix * viewMatrix * w;
  }`;

const CRYSTAL_FRAG = /* glsl */ `
  uniform samplerCube uEnv; uniform vec3 uTint, uFog;
  uniform float uBody, uF0, uCell, uInner, uEdge, uVeil, uGlow, uFire, uGain, uSpread, uTime, uDensity, uMirror; uniform vec2 uRes;
  varying vec3 vW, vN, vO, vE;
  ${NOISE}
  vec3 h3(vec3 p){ p = fract(p*vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.xxy + p.yxx)*p.zyx); }
  const mat3 LATTICE = mat3(0.80, 0.36, -0.48, -0.60, 0.48, -0.64, 0.0, 0.80, 0.60);
  vec3 env(vec3 d, float lod){ return textureLod(uEnv, d, lod).rgb; }
  void main(){
    float mirrorFade = 1.0;
    if (uMirror > 0.5) {
      // a reflection in the desk top: only where the sight line passes through the glass
      if (vW.y > -0.004) discard;
      vec3 hit = cameraPosition + (vW - cameraPosition)*(cameraPosition.y/(cameraPosition.y - vW.y));
      if (hit.x < ${DESK.x0.toFixed(2)} || hit.x > ${DESK.x1.toFixed(2)} || hit.z < ${DESK.z0.toFixed(2)} || hit.z > ${DESK.z1.toFixed(2)}) discard;
      mirrorFade = exp(vW.y*0.55);
    }
    vec3 toEye = cameraPosition - vW;
    vec3 V = normalize(toEye);
    vec3 N = normalize(vN);
    if (dot(N, V) < 0.0) N = -N; // far walls too: three turns gl_FrontFacing round for BackSide
    float nv = clamp(dot(N, V), 0.0, 1.0);
    float F = uF0 + (1.0 - uF0)*pow(1.0 - nv, 5.0);
    vec3 R = reflect(-V, N);
    vec3 refl = env(R, 0.0);
    refl /= 1.0 + 0.14*dot(refl, vec3(0.333)); // a flat facet full of softbox must not burn out
    // refraction: each colour bends by its own amount and meets its own virtual back facet
    vec3 inside = vec3(0.0);
    for (int i = 0; i < 3; i++) {
      float k = float(i) - 1.0;
      vec3 T = refract(-V, N, 1.0/(1.52 + k*uSpread));
      vec3 cell = floor(LATTICE*(vO + T*0.45)*uCell + 0.5);
      vec3 back = normalize(h3(cell + 3.0)*2.0 - 1.0);
      if (dot(back, T) > 0.0) back = -back;
      vec3 X = reflect(T, normalize(mix(N, back, uInner)));
      vec3 s = env(X, 0.4);
      s = min(s/(1.0 + 0.45*s), vec3(0.95)); // or a whole virtual facet that finds a softbox burns out white
      inside[i] = s[i]*(0.35 + 1.5*h3(cell + 11.0).x*h3(cell + 11.0).x);
    }
    vec3 body = inside*uTint*uGain + uTint*uGlow*(0.55 + 0.45*(1.0 - nv));
    if (uVeil > 0.0) {
      // clouds and inclusions caught inside the block, seen along the refracted ray
      vec3 T = refract(-V, N, 0.66);
      vec3 veil = vec3(0.0);
      for (int i = 0; i < 2; i++) {
        vec3 q = vO + T*(0.12 + float(i)*0.9);
        float a = fbm(q*vec3(0.42, 0.9, 0.55) + float(i)*7.3);
        float wisp = pow(1.0 - abs(fbm(q*1.25 + a*2.4) - 0.5)*2.0, 9.0);
        vec3 hue = i == 0 ? vec3(0.12, 0.28, 0.58) : vec3(0.52, 0.18, 0.28);
        veil += hue*(wisp*smoothstep(0.38, 0.68, a))*(0.62 - float(i)*0.14);
        veil += vec3(0.8, 0.9, 1.0)*pow(vnoise(q*14.0), 22.0)*1.6;
      }
      body += veil*uVeil;
    }
    // three studio lamps, each colour a hair apart, make the sparks of fire
    vec3 spark = vec3(0.0);
    for (int i = 0; i < 3; i++) {
      float k = float(i) - 1.0;
      spark[i] = pow(max(0.0, dot(R, normalize(vec3(-0.42 + k*0.02, 0.62, 0.66)))), 520.0)*22.0
        + pow(max(0.0, dot(R, normalize(vec3(0.78, 0.30 + k*0.025, 0.54)))), 360.0)*11.0
        + pow(max(0.0, dot(R, normalize(vec3(-0.12 + k*0.03, -0.28, 0.95)))), 800.0)*8.0;
    }
    spark *= uFire*3.0*pow(vnoise(vW*7.0), 4.0); // a flat facet flashes in a patch, not as one white slab
    // the arrises between facets are polished round and catch light from many directions
    float e = min(vE.x, min(vE.y, vE.z));
    float px = max(fwidth(e)*max(uRes.y/1080.0, 1.0), 1e-5);
    float line = (1.0 - smoothstep(0.0, max(0.011, px*1.4), e))*min(1.0, 0.016/px + 0.25);
    float turn = dot(R, vec3(1.9, 2.3, 1.3)) + dot(vW, vec3(0.31, 0.47, 0.23));
    vec3 iris = 0.55 + 0.45*cos(6.2831853*(turn + vec3(0.0, 0.33, 0.67)));
    vec3 rim = (env(normalize(R + N*0.7), 2.5)*0.9 + 0.06)*mix(vec3(1.0), iris*1.7, 0.45)*line*uEdge;
    vec3 c = body*uBody + refl*F*(1.0 + 0.4*uFire) + rim + spark;
    float a = clamp(uBody + (1.0 - uBody)*F + line*0.35*uEdge + dot(spark, vec3(0.1)), 0.0, 1.0);
    float haze = 1.0 - exp(-pow(uDensity*length(toEye), 2.0));
    c = mix(c, uFog*a, haze);
    gl_FragColor = vec4(c*mirrorFade, a*mirrorFade);
  }`;

/**
 * Premultiplied "over" that leaves the portal's alpha flag alone. body is how much of what lies
 * behind is replaced by the stone's own refracted light.
 */
export function crystalMaterial(env, {
  tint = '#cfe0ff', body = 0.4, f0 = 0.09, cell = 2.6, inner = 0.8, edge = 1, veil = 0, glow = 0, fire = 1, gain = 1.4,
  spread = 0.045, side = THREE.FrontSide, depthWrite = true, mirror = false,
} = {}) {
  return new THREE.ShaderMaterial({
    uniforms: {
      uEnv: { value: env }, uTint: { value: col(tint) }, uBody: { value: body }, uF0: { value: f0 }, uCell: { value: cell },
      uInner: { value: inner }, uEdge: { value: edge }, uVeil: { value: veil }, uGlow: { value: glow }, uFire: { value: fire },
      uGain: { value: gain }, uSpread: { value: spread }, uTime: clock, uFog: { value: FOG.color }, uDensity: { value: FOG.density },
      uMirror: { value: mirror ? 1 : 0 }, uRes: resolution,
    },
    vertexShader: CRYSTAL_VERT,
    fragmentShader: CRYSTAL_FRAG,
    side, depthWrite, transparent: true,
    blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
  });
}

/** The same surface as seen reflected in the desk top: clipped to the glass and dimmed. */
export function mirrorMaterial(mat) {
  if (mat.isShaderMaterial) {
    // built afresh: cloning would try to copy the render-target maps
    const { side, depthWrite, transparent, blending, blendSrc, blendDst, blendSrcAlpha, blendDstAlpha, vertexShader, fragmentShader } = mat;
    return new THREE.ShaderMaterial({
      uniforms: { ...mat.uniforms, uMirror: { value: 1 } },
      side, depthWrite, transparent, blending, blendSrc, blendDst, blendSrcAlpha, blendDstAlpha, vertexShader, fragmentShader,
    });
  }
  const m = mat.clone();
  const before = mat.onBeforeCompile;
  const key = mat.customProgramCacheKey.bind(mat);
  m.onBeforeCompile = (sh, renderer) => {
    before.call(m, sh, renderer);
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vMir;')
      .replace('#include <fog_vertex>', `#include <fog_vertex>
      { vec4 q = vec4(transformed, 1.0);
      #ifdef USE_INSTANCING
        q = instanceMatrix * q;
      #endif
        vMir = (modelMatrix * q).xyz; }`);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vMir;')
      .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
      if (vMir.y > -0.004) discard;
      { vec3 hit = cameraPosition + (vMir - cameraPosition)*(cameraPosition.y/(cameraPosition.y - vMir.y));
        if (hit.x < ${DESK.x0.toFixed(2)} || hit.x > ${DESK.x1.toFixed(2)} || hit.z < ${DESK.z0.toFixed(2)} || hit.z > ${DESK.z1.toFixed(2)}) discard; }`)
      .replace('#include <dithering_fragment>', '#include <dithering_fragment>\ngl_FragColor.rgb *= 0.8*exp(vMir.y*0.55);');
  };
  m.customProgramCacheKey = () => `mirror-${key()}`;
  return m;
}

/** Every surface the room wears. */
export async function makeSurfaces(renderer, large) {
  const s = large ? 1 : 0.5;
  const set = (width, height, body, relief) => bake(renderer, { width: width * s, height: height * s, body, relief, pars: WOOD, repeat: [1, 1] });
  const [walnut, marble, bark] = await Promise.all([set(2048, 512, WALNUT, 1.8), set(2048, 512, MARBLE, 1.2), set(2048, 512, BARK, 5.5)]);
  for (const t of [...Object.values(walnut), ...Object.values(marble)]) t.wrapS = t.wrapT = THREE.MirroredRepeatWrapping;
  const ink = draftTextures();
  const leaf = leafTextures();
  const std = (o) => new THREE.MeshStandardMaterial(o);
  return {
    walnut: baked(walnut, { clearcoat: 0.6, clearcoatRoughness: 0.22 }, true),
    marble: baked(marble, { clearcoat: 0.55, clearcoatRoughness: 0.16 }, true),
    bark: baked(bark, { color: col('#ffffff', 1.35) }),
    ink: std({ map: ink.map, emissiveMap: ink.glow, emissive: col('#7fb8ff'), emissiveIntensity: 0.38, roughness: 0.24, metalness: 0.35 }),
    leaf: std({ map: leaf.map, emissiveMap: leaf.glow, emissive: col('#7ac8a0'), emissiveIntensity: 0.07, roughness: 0.42, side: THREE.DoubleSide }),
    gold: goldMat('prism-gold', 0.22),
    satin: std({ color: col('#b9893f'), roughness: 0.42, metalness: 1 }),
    silver: std({ color: col('#d9e2ee'), roughness: 0.16, metalness: 1 }),
    obsidian: new THREE.MeshPhysicalMaterial({ color: col('#05060c'), roughness: 0.09, metalness: 0.2, clearcoat: 1, clearcoatRoughness: 0.05 }),
    velvet: new THREE.MeshPhysicalMaterial({ color: col('#0c0a1e'), roughness: 0.95, sheen: 1, sheenColor: col('#4a3a9a'), sheenRoughness: 0.4 }),
    petal: std({ color: col('#f4d8ee'), emissive: col('#a8668a'), emissiveIntensity: 0.18, roughness: 0.4, side: THREE.DoubleSide }),
    amber: std({ color: col('#ffcf7a'), emissive: col('#ff9a2a'), emissiveIntensity: 1.1, roughness: 0.3 }),
    sap: std({ color: col('#245c3c'), emissive: col('#4ac88c'), emissiveIntensity: 0.14, roughness: 0.4 }),
    inkLine: std({ color: col('#9fc8ff'), emissive: col('#6fb0ff'), emissiveIntensity: 0.5, roughness: 0.3, metalness: 0.4 }),
  };
}
