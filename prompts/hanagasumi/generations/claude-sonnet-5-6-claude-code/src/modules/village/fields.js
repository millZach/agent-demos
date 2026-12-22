// Rice terraces (mirror water, earth and stone banks, young rice) and the dry vegetable plots.
import * as THREE from 'three';
import { GLSL_NOISE, noise2, smoothstep } from '../../kit/noise.js';
import { CB, WOOD, hex, mul } from './lib.js';
import { scarecrow, BAMBOO, STRAW } from './props.js';

// ---------- plant templates ----------
const V = (b, p, col) => b.vert(p[0], p[1], p[2], p[0], p[1], col);
function blade(b, a, h, lean, w, base, tip, ox = 0, oz = 0) {
  const c = Math.cos(a), s = Math.sin(a);
  b.tri(V(b, [ox - s * w, 0, oz + c * w], base), V(b, [ox + s * w, 0, oz - c * w], base), V(b, [ox + c * lean, h, oz + s * lean], tip));
}
/** broad leaf from (ox,oy,oz): cupped along a pale midrib, broadest past the middle, tip nodding over */
function leafShape(b, ox, oy, oz, a, len, width, rise, base, tip) {
  const c = Math.cos(a), s = Math.sin(a);
  const at = (k, side, y) => [ox + c * len * k - s * width * side, oy + y, oz + s * len * k + c * width * side];
  const rib = [base[0] * 1.5 + 0.04, base[1] * 1.4 + 0.07, base[2] * 1.2 + 0.01];
  const root = V(b, at(0, 0, 0), base);
  const l = V(b, at(0.57, 1, rise * 0.95 + width * 0.45), tip);
  const rr = V(b, at(0.57, -1, rise * 0.95 + width * 0.45), tip);
  const mid = V(b, at(0.5, 0, rise * 0.76), rib);
  const end = V(b, at(1, 0, rise * 0.8), tip);
  b.tri(root, mid, l); b.tri(root, rr, mid); b.tri(l, mid, end); b.tri(mid, rr, end);
}
/** an upright paddle leaf, rounder than leafShape, for the leafy greens */
function ovalLeaf(b, a, len, width, rise, base, tip) {
  const c = Math.cos(a), s = Math.sin(a);
  const at = (k, side, y) => [c * len * k - s * width * side, 0.02 + y, s * len * k + c * width * side];
  const rib = [base[0] * 1.5 + 0.04, base[1] * 1.4 + 0.07, base[2] * 1.2 + 0.01];
  const root = V(b, at(0, 0, 0), base), mid = V(b, at(0.52, 0, rise * 0.72), rib), end = V(b, at(1, 0, rise * 0.92), tip);
  const edge = [1, -1].map((q) => [V(b, at(0.42, q * 0.95, rise * 0.7 + width * 0.4), base), V(b, at(0.82, q * 0.82, rise + width * 0.35), tip)]);
  const [[l1, l2], [r1, r2]] = edge;
  b.tri(root, mid, l1); b.tri(root, r1, mid); b.tri(l1, mid, l2); b.tri(mid, r1, r2); b.tri(l2, mid, end); b.tri(mid, r2, end);
}
/** a drift of small open flowers in a little grass */
function posy(b, r, petal) {
  for (let i = 0; i < 4; i++) blade(b, r.float(0, 6.3), r.float(0.14, 0.27), r.float(0.05, 0.14), 0.02, [0.1, 0.2, 0.03], [0.4, 0.56, 0.09], r.float(-0.2, 0.2), r.float(-0.2, 0.2));
  for (let i = 0; i < 11; i++) {
    const x = r.float(-0.36, 0.36), z = r.float(-0.3, 0.3), h = r.float(0.05, 0.2), s = r.float(0.036, 0.056), a = r.float(0, 1.05);
    const k = r.float(0.82, 1.08), col = [petal[0] * k, petal[1] * k, petal[2] * k], heart = [col[0], col[1] * 0.75, col[2] * 0.5];
    // two crossed triangles make a six-petalled star
    for (const [turn, lift] of [[0, 0], [1.047, 0.004]]) {
      const tip = (n) => V(b, [x + Math.cos(a + turn + n * 2.094) * s, h + lift, z + Math.sin(a + turn + n * 2.094) * s], n ? col : heart);
      b.tri(tip(0), tip(1), tip(2));
    }
  }
}
function ball(b, x, y, z, rx, ry, rz, col, low = false) {
  const g = low ? new THREE.OctahedronGeometry(1, 0) : new THREE.IcosahedronGeometry(1, 0);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i += 3) b.tri(...[0, 1, 2].map((k) => V(b, [x + p.getX(i + k) * rx, y + p.getY(i + k) * ry, z + p.getZ(i + k) * rz], col)));
}

/** ribbed squash with a sunken stalk, sitting on the ground at (x, z) */
function gourd(b, x, z, rad, h, col, seg = 14) {
  const lat = [-1.3, -0.75, -0.05, 0.62, 1.12, 1.5], cy = h * 0.85;
  b.grid(lat.map((p, j) => Array.from({ length: seg + 1 }, (_, i) => {
    // (dark underneath: the foliage material lights every face from above)
    const a = (i / seg) * 6.283, rr = rad * Math.cos(p) * (i % 2 ? 1 : 0.86), k = (i % 2 ? 1 : 0.66) * [0.3, 0.5, 0.8, 0.95, 1.02, 0.9][j];
    const y = cy + Math.sin(j === 5 ? 0.85 : p) * h * (i % 2 ? 1 : 0.93);
    return [x + Math.cos(a) * rr, y, z + Math.sin(a) * rr, i / seg, j / 5, [col[0] * k, col[1] * k, col[2] * k]];
  })), true);
  const top = cy + h * 0.72, stalk = [0.2, 0.22, 0.06];
  b.tri(V(b, [x - 0.028, top, z], stalk), V(b, [x + 0.028, top, z], stalk), V(b, [x + 0.055, top + h * 0.85, z + 0.012], stalk));
}
/** a broad round leaf, cupped, notched where the stalk joins */
function padLeaf(b, x, y, z, a, rad, base, tip) {
  const hub = V(b, [x, y - rad * 0.16, z], [base[0] * 1.5 + 0.05, base[1] * 1.4 + 0.08, base[2] + 0.02]);
  const rim = [0.34, 1.06, 1.9, 2.7, 3.58, 4.38, 5.22, 5.94].map((q, i) => {
    const rr = rad * (i === 0 || i === 7 ? 0.72 : i % 2 ? 1.08 : 0.92);
    return V(b, [x + Math.cos(a + q) * rr, y + rad * (i % 2 ? 0.1 : -0.04), z + Math.sin(a + q) * rr], i % 2 ? tip : base);
  });
  for (let i = 0; i < 7; i++) b.tri(hub, rim[i + 1], rim[i]);
}

export function plantTemplates(r) {
  // double sided foliage keeps its authored normal, so tilt every normal up towards the sky
  const make = (fn) => {
    const b = new CB(); fn(b);
    const g = b.build(), n = g.attributes.normal, v = new THREE.Vector3();
    for (let i = 0; i < n.count; i++) {
      v.fromBufferAttribute(n, i);
      if (v.y < 0) v.negate();
      v.y += 0.9;
      v.normalize();
      n.setXYZ(i, v.x, v.y, v.z);
    }
    return g;
  };
  return {
    rice: make((b) => { for (let i = 0; i < 3; i++) blade(b, (i / 3) * 6.283 + r.float(-0.4, 0.4), r.float(0.23, 0.37), r.float(0.05, 0.14), 0.023, [0.15, 0.3, 0.035], [0.4, 0.7, 0.09], r.float(-0.02, 0.02), r.float(-0.02, 0.02)); }),
    seedling: make((b) => {
      for (let i = 0; i < 22; i++) blade(b, r.float(0, 6.3), r.float(0.14, 0.24), r.float(0.02, 0.07), 0.009, [0.16, 0.28, 0.04], [0.5, 0.72, 0.14], r.float(-0.09, 0.09), r.float(-0.09, 0.09));
      ball(b, 0, 0.0, 0, 0.085, 0.028, 0.08, [0.1, 0.07, 0.03]);
    }),
    tuft: make((b) => { for (let i = 0; i < 5; i++) blade(b, r.float(0, 6.3), r.float(0.11, 0.28), r.float(0.03, 0.14), 0.017, [0.11, 0.2, 0.03], [0.42, 0.56, 0.1], r.float(-0.08, 0.08), r.float(-0.08, 0.08)); }),
    cabbage: make((b) => {
      for (let i = 0; i < 7; i++) leafShape(b, 0, 0.03, 0, (i / 7) * 6.283 + r.float(-0.2, 0.2), r.float(0.24, 0.3), 0.13, r.float(0.07, 0.15), [0.12, 0.24, 0.09], [0.3, 0.47, 0.22]);
      ball(b, 0, 0.12, 0, 0.12, 0.11, 0.12, [0.4, 0.58, 0.24]);
    }),
    negi: make((b) => {
      for (let i = 0; i < 6; i++) blade(b, r.float(0, 6.3), r.float(0.34, 0.52), r.float(0.03, 0.12), 0.022, [0.55, 0.62, 0.4], [0.07, 0.22, 0.12], r.float(-0.02, 0.02), r.float(-0.02, 0.02));
    }),
    greens: make((b) => { for (let i = 0; i < 6; i++) ovalLeaf(b, i * 2.4, r.float(0.15, 0.25), 0.075, r.float(0.07, 0.2), [0.07, 0.15, 0.02], [0.24, 0.45, 0.07]); }),
    eggplant: make((b) => {
      for (let i = 0; i < 16; i++) leafShape(b, 0, 0.1 + i * 0.028, 0, i * 2.4, r.float(0.14, 0.24), 0.08, r.float(-0.02, 0.1), [0.06, 0.13, 0.03], [0.17, 0.3, 0.08]);
      for (let i = 0; i < 3; i++) ball(b, Math.cos(i * 2.1) * 0.12, 0.22 + i * 0.07, Math.sin(i * 2.1) * 0.12, 0.035, 0.08, 0.035, [0.07, 0.018, 0.09]);
    }),
    nanohana: make((b) => {
      for (let i = 0; i < 4; i++) {
        const x = r.float(-0.15, 0.15), z = r.float(-0.15, 0.15), h = r.float(0.42, 0.7);
        blade(b, r.float(0, 6.3), h, 0.02, 0.018, [0.1, 0.2, 0.03], [0.3, 0.46, 0.06], x, z);
        ball(b, x, h + 0.02, z, 0.085, 0.055, 0.085, [0.9, 0.56, 0.004], true);
      }
      for (let i = 0; i < 2; i++) leafShape(b, 0, 0.03, 0, i * 3.4, 0.24, 0.085, 0.12, [0.07, 0.15, 0.03], [0.22, 0.38, 0.07]);
    }),
    pumpkin: make((b) => {
      for (let i = 0; i < 7; i++) {
        const x = Math.cos(i * 2.4) * r.float(0.08, 0.34), z = Math.sin(i * 2.4) * r.float(0.08, 0.34), y = r.float(0.08, 0.2);
        for (let k = 0; k < 2; k++) padLeaf(b, x + Math.cos(i + k * 3.1) * 0.07, y + k * 0.035, z + Math.sin(i + k * 3.1) * 0.07, i * 1.7 + k * 2.6, r.float(0.095, 0.135), [0.05, 0.12, 0.025], [0.13, 0.27, 0.05]);
      }
      gourd(b, 0.14, -0.08, 0.17, 0.11, [0.82, 0.3, 0.02]);
      gourd(b, -0.2, 0.16, 0.11, 0.075, [0.17, 0.28, 0.035], 10);
    }),
    posyGold: make((b) => posy(b, r, [1.15, 0.72, 0.012])),
    posyPink: make((b) => posy(b, r, [1.0, 0.3, 0.52])),
    posyWhite: make((b) => posy(b, r, [0.92, 0.86, 0.66])),
    petal: make((b) => { const col = [1.0, 0.56, 0.68]; b.quad(V(b, [-0.048, 0, 0], col), V(b, [0.014, 0, 0.024], col), V(b, [0.036, 0.008, 0], col), V(b, [0.014, 0, -0.024], col)); }),
    iris: make((b) => {
      for (let i = 0; i < 7; i++) blade(b, r.float(0, 6.3), r.float(0.4, 0.64), r.float(0.05, 0.18), 0.026, [0.06, 0.15, 0.04], [0.32, 0.55, 0.13], r.float(-0.07, 0.07), r.float(-0.07, 0.07));
      const deep = [0.16, 0.05, 0.55], pale = [0.46, 0.28, 0.95], throat = [1.1, 0.7, 0.02];
      for (let i = 0; i < 3; i++) {
        const x = r.float(-0.11, 0.11), z = r.float(-0.11, 0.11), h = r.float(0.48, 0.7);
        blade(b, r.float(0, 6.3), h, 0, 0.009, [0.08, 0.18, 0.04], [0.2, 0.36, 0.08], x, z);
        for (let k = 0; k < 3; k++) {
          const a = i * 1.3 + k * 2.094, c = Math.cos(a), s = Math.sin(a);
          const root = V(b, [x, h, z], throat), tip = V(b, [x + c * 0.115, h - 0.045, z + s * 0.115], deep);
          b.tri(root, V(b, [x + c * 0.065 - s * 0.042, h + 0.004, z + s * 0.065 + c * 0.042], deep), tip);
          b.tri(root, tip, V(b, [x + c * 0.065 + s * 0.042, h + 0.004, z + s * 0.065 - c * 0.042], deep));
          const u = a + 1.047, cu = Math.cos(u), su = Math.sin(u);
          b.tri(V(b, [x - su * 0.024, h, z + cu * 0.024], deep), V(b, [x + su * 0.024, h, z - cu * 0.024], deep), V(b, [x + cu * 0.04, h + 0.1, z + su * 0.04], pale));
        }
      }
    }),
    teabush: make((b) => {
      const g = new THREE.IcosahedronGeometry(1, 1);
      const p = g.attributes.position;
      const h = (x, y, z) => { const s = Math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5; return s - Math.floor(s); };
      const seen = new Map();
      for (let i = 0; i < p.count; i += 3) {
        const ids = [0, 1, 2].map((k) => {
          const x = p.getX(i + k), y = p.getY(i + k), z = p.getZ(i + k), key = `${x.toFixed(3)},${y.toFixed(3)},${z.toFixed(3)}`;
          if (!seen.has(key)) {
            const n = 0.82 + h(x, y, z) * 0.36, up = Math.max(0, y);
            seen.set(key, V(b, [x * 0.36 * n, 0.26 + y * 0.3 * n, z * 0.4 * n], [0.045 + up * 0.11, 0.12 + up * 0.22, 0.025 + up * 0.03]));
          }
          return seen.get(key);
        });
        if (ids.length === 3) b.tri(...ids);
      }
    }),
  };
}

// ---------- paddy water ----------
function waterMaterial(ctx) {
  const m = new THREE.MeshStandardMaterial({ color: new THREE.Color(0.82, 0.8, 0.76), metalness: 1, roughness: 0.07, envMap: ctx.scene.environment || null, envMapIntensity: 1.15 });
  m.name = 'village-paddy-water';
  m.onBeforeCompile = (shader) => {
    shader.uniforms.uTime = ctx.uniforms.uTime;
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nattribute vec3 aBank; varying vec3 vBank; varying vec3 vPaddyP;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvBank = aBank; vPaddyP = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', /* glsl */ `#include <common>
uniform float uTime; varying vec3 vBank; varying vec3 vPaddyP;
${GLSL_NOISE}
vec3 paddyN;
float paddyRipple(vec2 q) { return kitNoise(q * 1.5 + vec2(uTime * 0.22, uTime * 0.09)) + 0.45 * kitNoise(q * 4.1 - vec2(uTime * 0.31, uTime * 0.17)); }`)
      .replace('#include <normal_fragment_maps>', /* glsl */ `#include <normal_fragment_maps>
{
  vec2 q = vPaddyP.xz; const float e = 0.1;
  float h0 = paddyRipple(q), hx = paddyRipple(q + vec2(e, 0.0)), hz = paddyRipple(q + vec2(0.0, e));
  float calm = 0.35 + 0.9 * smoothstep(0.35, 0.75, kitNoise(q * 0.17 + uTime * 0.02));
  paddyN = normalize(vec3(-(hx - h0) / e * 0.012 * calm, 1.0, -(hz - h0) / e * 0.012 * calm));
  normal = normalize((viewMatrix * vec4(paddyN, 0.0)).xyz);
}`)
      .replace('#include <opaque_fragment>', /* glsl */ `{
  vec3 toP = normalize(vPaddyP - cameraPosition);
  vec3 R = reflect(toP, paddyN);
  float wobble = kitNoise(vPaddyP.xz * vec2(0.5, 1.3));
  float streak = kitNoise(vPaddyP.xz * vec2(1.1, 3.4) + vec2(0.0, uTime * 0.18)) - 0.5;
  float bank = 0.0; vec3 bankCol = vec3(0.0);
  if (R.x < -0.001) {
    float hit = R.y * vBank.x / -R.x, wall = vBank.z * (0.94 + 0.12 * wobble);
    bank = 0.86 * (1.0 - smoothstep(wall - 0.24, wall + 0.24, hit + streak * 0.22));
    bankCol = mix(vec3(0.028, 0.026, 0.02), vec3(0.075, 0.085, 0.022), smoothstep(0.4, 1.0, hit / max(wall, 0.01)));
  } else if (R.x > 0.001) {
    float hit = R.y * vBank.y / R.x;
    bank = 1.0 - smoothstep(0.22, 0.34 + 0.16 * wobble, hit);
    bankCol = vec3(0.12, 0.11, 0.03);
  }
  float facing = clamp(dot(-toP, paddyN), 0.0, 1.0);
  float fres = mix(0.42, 1.0, pow(1.0 - facing, 2.5));
  vec3 mud = mix(vec3(0.05, 0.036, 0.016), vec3(0.085, 0.072, 0.024), kitNoise(vPaddyP.xz * 0.8));
  outgoingLight = mix(mud, mix(outgoingLight * vec3(1.12, 1.0, 0.88), bankCol, bank), fres);
}
#include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => 'village-paddy-water';
  return m;
}

export function terraces(lib, r, ctx, drip) {
  const { layout, kit } = ctx;
  const { mat, geo } = lib;
  const P = layout.PADDY_REGION;
  const wiggle = (z) => 5 * Math.sin(z / 21) + 2.4 * Math.sin(z / 8.5 + 1.3);
  const bx = (b, z) => P.x0 + (b + 1) * P.band - wiggle(z); // boundary east of band b
  const level = (k) => P.top - k * P.drop;
  const paddies = layout.paddies.map((p) => {
    const n = p.polygon.length / 2;
    return { ...p, za: p.polygon[0][1], zb: p.polygon[n - 1][1], xl: (z) => bx(p.band - 1, z) + 1.2, xr: (z) => bx(p.band, z) - 1.2 };
  });
  if (!paddies.length) return;
  const maxBand = Math.max(...paddies.map((p) => p.band));
  const W = lib.frame(0, 0, 0, 0);

  // ----- water -----
  {
    const pos = [], bank = [], idx = [];
    for (const p of paddies) {
      const rows = Math.ceil((p.zb - p.za) / 2) + 1, start = pos.length / 3;
      for (let j = 0; j < rows; j++) {
        const z = p.za + ((p.zb - p.za) * j) / (rows - 1) + (j === 0 ? -0.75 : j === rows - 1 ? 0.75 : 0);
        for (const x of [p.xl(z) - 0.85, p.xr(z) + 0.85]) {
          pos.push(x, p.level - 0.02, z);
          bank.push(Math.max(0, x - p.xl(z) - 0.55), Math.max(0, p.xr(z) - 0.3 - x), p.band === 0 ? 0.35 : 1.86);
        }
      }
      for (let j = 0; j + 1 < rows; j++) { const a = start + j * 2; idx.push(a, a + 3, a + 1, a, a + 2, a + 3); }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute('aBank', new THREE.Float32BufferAttribute(bank, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(new Float32Array(pos.length).map((_, i) => (i % 3 === 1 ? 1 : 0)), 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(pos.filter((_, i) => i % 3 !== 1), 2));
    g.setIndex(idx);
    const water = new THREE.Mesh(g, waterMaterial(ctx));
    water.name = 'village-paddy-water';
    water.receiveShadow = true;
    ctx.root.add(water);
  }

  // ----- banks -----
  const strip = (samples, material, colour, flip, tile = 1) => {
    // samples: [[ [x,y,z], ... profile points ], ... ] swept into one surface
    const b = new CB();
    let u = 0;
    const rows = samples.map((prof, j) => {
      u = prof[0][0] + prof[0][2];
      let v = 0;
      return prof.map((q, i) => {
        if (i) v += Math.hypot(q[0] - prof[i - 1][0], q[1] - prof[i - 1][1], q[2] - prof[i - 1][2]);
        return [q[0], q[1], q[2], u * tile, v * tile, typeof colour === 'function' ? colour(q, i, prof.length) : colour];
      });
    });
    b.grid(rows, flip);
    lib.batch.add(b.build(), material, { cast: false });
  };
  // banks are patched with fresh spring growth, straw gold and deep green, and their crests catch the light
  const sward = (base, top = 1.1, foot = 1.1) => (q, i, n) => {
    const a = noise2(q[0] * 0.21 + 3.1, q[2] * 0.21), fine = noise2(q[0] * 0.83, q[2] * 0.83 + 7.7);
    const fresh = smoothstep(0.02, 0.34, a), dry = smoothstep(0.08, 0.4, -a);
    const clover = smoothstep(0.1, 0.36, noise2(q[0] * 0.47 + q[1] * 1.7 + 11.0, q[2] * 0.47));
    const k = (top + ((foot - top) * i) / Math.max(1, n - 1)) * (1 + 0.65 * fine);
    return [base[0] * (1 + 0.6 * fresh + 0.55 * dry + 0.75 * clover) * k, base[1] * (1 + 0.45 * fresh + 0.08 * dry + 0.4 * clover) * k, base[2] * (1 - 0.25 * fresh - 0.3 * dry - 0.2 * clover) * k];
  };
  const MOSS = sward([1.3, 1.34, 0.72]), MOSS2 = sward([0.98, 1.08, 0.58]);
  const FACE = sward([1.08, 1.18, 0.6], 1.75, 0.58);
  const EARTH = (q) => {
    const k = smoothstep(-0.12, 0.34, noise2(q[0] * 0.45, q[2] * 0.45 + 2.3));
    return [0.6 - 0.12 * k, 0.45 + 0.08 * k, 0.27 - 0.06 * k];
  };
  // dry stone: mossed along the top, damp and dark where it stands in the water
  const WALL = (q, i) => {
    const m = smoothstep(-0.2, 0.22, noise2(q[0] * 0.5 + q[2] * 0.4, q[1] * 1.3)), k = [1.0, 1.12, 0.98, 0.58][i] * (1 + 0.3 * noise2(q[2] * 0.3, i * 3.1) + 0.32 * noise2(q[2] * 1.1 + 4.0, i * 1.7));
    const moss = [1, 0.95, 0.45, 0.1][i] * m;
    return [(1.18 - 0.55 * moss) * k, (1.04 + 0.08 * moss) * k, (0.78 - 0.42 * moss) * k];
  };
  const spin = new THREE.Quaternion(), lean = new THREE.Quaternion(), turn = new THREE.Euler();
  const Y = new THREE.Vector3(0, 1, 0), Z = new THREE.Vector3(0, 0, 1);
  /** an instance that leans with a face falling towards +x */
  const onSlope = (kind, x, y, z, slope, scale) => {
    lean.setFromAxisAngle(Z, -slope).multiply(spin.setFromAxisAngle(Y, r.float(0, 6.3)));
    turn.setFromQuaternion(lean, 'YXZ');
    W.put(kind, { x, y, z, pitch: turn.x, yaw: turn.y, roll: turn.z, scale });
  };
  /** height of a bank profile u metres east of its line */
  const profileY = (prof, x) => {
    for (let k = 0; k + 1 < prof.length; k++) if (x <= prof[k + 1][0]) return prof[k][1] + ((prof[k + 1][1] - prof[k][1]) * (x - prof[k][0])) / Math.max(1e-4, prof[k + 1][0] - prof[k][0]);
    return prof[prof.length - 1][1];
  };
  const bloomKind = (z, b) => { const n = noise2(z * 0.07 + b * 3.7, 9.2); return n > 0.1 ? 'posyPink' : n < -0.16 ? 'posyWhite' : 'posyGold'; };
  const tuftAt = (x, y, z, n = 1) => {
    for (let i = 0; i < n; i++) W.put('tuft', { x: x + r.float(-0.14, 0.14), y: y - 0.02, z: z + r.float(-0.14, 0.14), yaw: r.float(0, 6.3), scale: r.float(0.7, 1.25) });
    if (r.chance(0.14)) for (let k = 0; k < 4; k++) W.put('bloom', { x: x + r.float(-0.25, 0.25), y: y + r.float(0.04, 0.1), z: z + r.float(-0.25, 0.25), scale: r.float(0.6, 0.95), color: r.pick([[1, 0.68, 0.02], [1, 0.68, 0.02], [0.85, 0.85, 0.8], [0.32, 0.2, 0.62], [0.95, 0.4, 0.52]]) });
  };
  for (let b = -1; b <= maxBand; b++) {
    const near = paddies.filter((p) => p.band === b || p.band === b + 1);
    if (!near.length) continue;
    const z0 = Math.min(...near.map((p) => p.za)) - 4.6, z1 = Math.max(...near.map((p) => p.zb)) + 4.6;
    const outer = b < 0 ? 'west' : b === maxBand ? 'east' : null;
    const L = level(Math.max(0, b)), Ln = level(b + 1);
    const n = Math.ceil((z1 - z0) / 0.85);
    const top = [], path = [], inner = [], faceStone = [], faceGrass = [];
    let prev = null;
    for (let j = 0; j <= n; j++) {
      const z = z0 + ((z1 - z0) * j) / n;
      const x = bx(b, z) + r.float(-0.07, 0.07), lift = r.float(-0.035, 0.045);
      const stony = !outer && (Math.floor((z - P.z0 + ((b * 17) % 30)) / 30) + b) % 2 === 0;
      // past the last paddy the bank sinks into the hillside instead of ending as a cut block
      const f = THREE.MathUtils.smoothstep(z - z0, 0, 3.4) * THREE.MathUtils.smoothstep(z1 - z, 0, 3.4);
      const at = (u, y, conform = true) => {
        const g = lib.ground(x + u, z);
        const top = y > g ? g - 0.08 + (y - g + 0.08) * f : y;
        return [x + u, conform ? Math.max(top, g + 0.035 * f - 0.08 * (1 - f)) : top, z];
      };
      let prof;
      if (outer === 'west') {
        prof = [at(-0.9, L - 0.3), at(-0.2, L + 0.22 + lift), at(0.45, L + 0.26 + lift), at(1.2, L + 0.22), at(1.9, L - 0.18, false)];
        inner.push([prof[0], prof[1]]); path.push([prof[1], prof[2]]); top.push([prof[2], prof[3], prof[4]]);
      } else if (outer === 'east') {
        prof = [at(-1.9, L - 0.18, false), at(-1.2, L + 0.23), at(-0.25, L + 0.28 + lift), at(0.35, L + 0.27 + lift), at(1.0, L - 0.05), at(1.7, L - 0.55)];
        inner.push([prof[0], prof[1], prof[2]]); path.push([prof[2], prof[3]]); top.push([prof[3], prof[4], prof[5]]);
      } else {
        prof = [at(-1.9, L - 0.18, false), at(-1.2, L + 0.23 + lift), at(-0.28, L + 0.3 + lift), at(0.32, L + 0.3 + lift), at(0.85, L + 0.15 + lift)];
        inner.push([prof[0], prof[1], prof[2]]); path.push([prof[2], prof[3]]); top.push([prof[3], prof[4]]);
        const stone = [prof[4], at(1.2, L - 0.08), at(1.6, Ln + 0.5, false), at(1.82, Ln - 0.25, false)];
        const grass = [prof[4], at(1.4, L - 0.4), at(1.95, L - 1.05, false), at(2.2, Ln - 0.25, false)];
        const cur = { stony, face: stony ? stone : grass };
        if (prev) (prev.stony ? faceStone : faceGrass).push([prev.face, cur.face]);
        prev = cur;
        // drifts of flowers: down the grass faces, or along the crest above a stone wall
        if (f > 0.9 && noise2(z * 0.13 + b * 7.3, b * 2.9 + 0.5) > 0.02) {
          for (let k = r.int(0, 2); k > 0; k--) {
            const u = stony ? r.float(0.4, 0.86) : r.float(0.95, 1.9), pz = z + r.float(-0.4, 0.4);
            const py = stony ? profileY(prof, x + u) : profileY(grass, x + u);
            onSlope(bloomKind(z, b), x + u, py - 0.02, pz, stony ? 0.18 : 0.8, r.float(0.8, 1.35));
          }
        }
        // grass sprouting from the joints of the walls
        if (stony && f > 0.9 && r.chance(0.3)) { const u = r.float(1.0, 1.5); onSlope('tuft', x + u, profileY(stone, x + u), z + r.float(-0.4, 0.4), 1.15, r.float(0.8, 1.3)); }
      }
      const yTop = L + 0.28 + lift;
      const ux = outer === 'west' ? -0.05 : -0.6;
      if (f > 0.9) {
        tuftAt(x + ux, Math.max(yTop - 0.06, lib.ground(x + ux, z) + 0.02), z, 1);
        tuftAt(x + 0.66, Math.max(yTop - 0.09, lib.ground(x + 0.66, z) + 0.02), z, 2);
      }
      if (!outer && !stony && f > 0.9) {
        // grass hanging over the crest and sprouting down the face
        for (const [u0, u1, p] of [[0.8, 1.05, 0.75], [1.1, 1.85, 0.85]]) {
          if (!r.chance(p)) continue;
          const u = r.float(u0, u1);
          onSlope('tuft', x + u, profileY(prev.face, x + u) - 0.02, z + r.float(-0.4, 0.4), 0.62, r.float(1.0, 1.65));
        }
      }
    }
    strip(inner, mat.moss, MOSS2, true);
    strip(path, mat.sand, EARTH, true);
    strip(top, mat.moss, MOSS, true);
    for (const rows of faceStone) strip(rows, mat.stoneWall, WALL, true, 1.7);
    for (const rows of faceGrass) strip(rows, mat.moss, FACE, true);
  }
  // cross levees close the ends of every paddy
  const done = new Set();
  for (const p of paddies) for (const [end, dir] of [[p.za, -1], [p.zb, 1]]) {
    const zc = end + dir * 1.0, key = `${p.band}:${Math.round(zc)}`;
    if (done.has(key)) continue;
    done.add(key);
    const L = p.level, x0 = p.xl(zc) - 0.95, x1 = p.xr(zc) + 0.95;
    const n = Math.ceil((x1 - x0) / 0.9);
    const rows = [];
    for (let i = 0; i <= n; i++) {
      const x = x0 + ((x1 - x0) * i) / n, lift = r.float(-0.03, 0.035);
      const at = (u, y) => [x, Math.max(y, lib.ground(x, zc + u) + 0.03), zc + u];
      rows.push([at(1.85, L - 0.18), at(1.1, L + 0.23), at(0.26, L + 0.27 + lift), at(-0.26, L + 0.27 + lift), at(-1.1, L + 0.23), at(-1.85, L - 0.18)]);
      tuftAt(x, L + 0.21, zc + 0.62, 1); tuftAt(x, L + 0.21, zc - 0.62, 1);
      if (noise2(x * 0.3, zc * 0.3) > 0.08) W.put(bloomKind(zc, p.band), { x, y: L + 0.17, z: zc + r.sign() * r.float(0.55, 0.95), yaw: r.float(0, 6.3), scale: r.float(0.7, 1.1) });
    }
    strip(rows.map((q) => q.slice(0, 3)), mat.moss, MOSS, true);
    strip(rows.map((q) => q.slice(2, 4)), mat.sand, EARTH, true);
    strip(rows.map((q) => q.slice(3)), mat.moss, MOSS, true);
  }
  // bamboo spouts that spill from one terrace into the next
  for (let b = 0; b < maxBand; b++) {
    for (const p of paddies.filter((q) => q.band === b)) {
      const z = p.za + (p.zb - p.za) * r.float(0.25, 0.75), x = bx(b, z), L = level(b), Ln = level(b + 1);
      if (!paddies.some((q) => q.band === b + 1 && z > q.za && z < q.zb) || !r.chance(0.7)) continue;
      // a short bamboo pipe bedded in the levee: only its lip reaches past the crest
      W.rod([x - 0.35, L + 0.34, z], [x + 1.3, L + 0.24, z], 0.065, mat.plain, { color: BAMBOO });
      // a stone each side holds it where it leaves the paddy
      for (const s of [-1, 1]) W.put('stone', { x: x + 0.1, y: L + 0.2, z: z + s * 0.15, scale: [0.19, 0.12, 0.11], yaw: s });
      drip(2, x + 1.34, L + 0.22, z, 90, { size: 0.055, life: Math.sqrt((2 * (L + 0.22 - Ln)) / 9.8), vel: [0.9, 0.0, 0.0], spread: [0.04, 0.03, 0.04] });
      drip(2, x + 2.05, Ln + 0.04, z, 22, { size: 0.045, life: 0.35, vel: [0.2, 0.9, 0.0], spread: [0.5, 0.1, 0.5] });
    }
  }

  // ----- young rice -----
  const half = new Set();
  for (const band of [5, 3, 1]) {
    const p = paddies.find((q) => q.band === band && q.zb - q.za > 20 && q.za > 84) || paddies.find((q) => q.band === band && q.zb - q.za > 15);
    if (p) half.add(p);
  }
  let pi = 0;
  for (const p of paddies) {
    const planting = half.has(p), line = planting ? p.za + (p.zb - p.za) * 0.55 : p.zb + 1;
    for (let u = 0.8; u < P.band - 2.9; u += 0.61) {
      for (let z = p.za + 0.7; z < Math.min(p.zb - 0.65, line); z += 0.49) {
        W.put('rice', { x: p.xl(z) + u + r.float(-0.045, 0.045), y: p.level - 0.07, z: z + r.float(-0.06, 0.06), yaw: r.float(0, 6.3), scale: r.float(0.8, 1.18) });
      }
    }
    const xm = (z) => (p.xl(z) + p.xr(z)) / 2;
    if (planting) {
      for (const off of [-3.0, -0.6, 1.9, 3.6]) {
        const z = line + r.float(0.25, 0.8);
        W.spot('farm', xm(z) + off, p.level - 0.24, z, Math.PI + r.float(-0.2, 0.2), { pose: 'plant', inWater: true });
        for (let k = 0; k < 2; k++) W.put('seedling', { x: xm(z) + off + r.float(-0.7, 0.7), y: p.level - 0.02, z: z + r.float(0.8, 2.6), yaw: r.float(0, 6), scale: r.float(0.9, 1.2) });
      }
      for (let k = 0; k < 9; k++) {
        const z = r.float(line + 1.5, p.zb - 0.6);
        W.put('seedling', { x: xm(z) + r.float(-3.8, 3.8), y: p.level - 0.02, z, yaw: r.float(0, 6), scale: r.float(0.9, 1.25) });
      }
    } else if (pi % 4 === 1) {
      const z = p.za + (p.zb - p.za) * r.float(0.3, 0.7);
      W.spot('farm', xm(z) + r.float(-2, 2), p.level - 0.24, z, r.float(0, 6.3), { pose: 'weed', inWater: true });
    }
    if (pi % 4 === 2) {
      const z = p.za + (p.zb - p.za) * r.float(0.2, 0.8);
      W.spot('crane', p.xl(z) + r.float(1.5, 3), p.level - 0.2, z, r.float(0, 6.3));
    }
    pi++;
  }
  // petals blown onto the mirrors, gathered along the lee banks
  for (const p of paddies) {
    const fleck = (x, z) => W.put('petal', { x: Math.min(x, p.xr(z) - 0.1), y: p.level - 0.006, z, yaw: r.float(0, 6.3), scale: r.float(0.7, 1.25) });
    for (let c = 0; c < 3; c++) {
      const cz = r.float(p.za + 1, p.zb - 1), cx = p.xr(cz) - r.float(0.4, 1.8);
      for (let k = 0; k < 14; k++) fleck(cx + r.float(-0.7, 0.7) * r(), cz + r.float(-1.6, 1.6) * r());
    }
    for (let k = 0; k < 16; k++) { const z = r.float(p.za, p.zb); fleck(r.float(p.xl(z), p.xr(z)), z); }
  }
  // scarecrows and farm paths on the banks
  [[1, 0.35], [4, 0.7], [9, 0.45], [14, 0.6], [18, 0.4]].forEach(([i, t], n) => {
    const p = paddies[i % paddies.length];
    const z = p.za + (p.zb - p.za) * t, x = p.xr(z) - 2.0 - (n % 2) * 2.5;
    scarecrow(lib, r, x, p.level - 0.05, z, Math.PI / 2 + r.float(-0.5, 0.5), hex(['#2c4470', '#8c3a2a', '#5d6b45', '#2c4470', '#8a6d3b'][n]));
  });
  for (const b of [1, 3]) {
    const near = paddies.filter((p) => p.band === b || p.band === b + 1);
    if (!near.length) continue;
    const z0 = Math.min(...near.map((p) => p.za)), z1 = Math.max(...near.map((p) => p.zb));
    const pts = Array.from({ length: 16 }, (_, i) => { const z = z0 + ((z1 - z0) * i) / 15; return [bx(b, z), level(b) + 0.31, z]; });
    W.spot('walk', 0, 0, 0, 0, { position: undefined, path: pts.map((q) => new THREE.Vector3(...q)), terrace: true });
    W.spot('carry', pts[4][0], pts[4][1], pts[4][2], 0);
    W.spot('sit', pts[11][0] + 0.45, pts[11][1] - 0.05, pts[11][2], Math.PI / 2, { pose: 'sit' });
  }
}

// ---------- vegetable plots on the dry fields ----------
export function plots(lib, r, fields) {
  const { mat } = lib;
  const kinds = [
    ['cabbage', 'cabbage', 'negi', 'negi', 'greens'],
    ['nanohana'],
    ['eggplant', 'eggplant', 'beans', 'greens', 'negi'],
    ['pumpkin', 'greens', 'cabbage', 'negi'],
    ['teabush'],
  ];
  const spacing = { cabbage: [0.95, 0.56], negi: [0.8, 0.26], greens: [0.85, 0.36], eggplant: [1.05, 0.66], beans: [1.15, 0.75], nanohana: [0.76, 0.5], pumpkin: [1.3, 0.95], teabush: [1.35, 0.55] };
  fields.forEach((f, fi) => {
    const F = lib.frame(f.x, f.y, f.z, f.yaw || 0);
    const set = kinds[fi % kinds.length];
    const hw = f.w / 2 - 0.45, hd = f.d / 2 - 0.45;
    const gy = (x, z) => { const p = F.at(x, 0, z); return lib.ground(p.x, p.z) - f.y; };
    let z = -hd + 0.3, row = 0;
    while (z < hd - 0.2) {
      const kind = set[Math.floor(row / 2) % set.length];
      const [gap, step] = spacing[kind];
      // the ridge
      if (kind !== 'nanohana') {
        const rows = [];
        const n = Math.ceil((hw * 2) / 1.1);
        for (let i = 0; i <= n; i++) {
          const x = -hw + (hw * 2 * i) / n;
          rows.push([[-0.34, 0], [-0.19, 0.14], [0, 0.17], [0.19, 0.14], [0.34, 0]].map(([dz, h]) => [x, gy(x, z + dz) + (h ? h : -0.03), z + dz, dz * 0.6, x, [0.9, 0.72, 0.56]]));
        }
        const b = new CB();
        b.grid(rows, false);
        F.add(b.build(), mat.soil, { cast: false });
      }
      for (let x = -hw + 0.2; x < hw - 0.1; x += step) {
        const px = x + r.float(-0.05, 0.05), pz = z + r.float(-0.05, 0.05), y = gy(px, pz) + (kind === 'nanohana' ? 0 : 0.14);
        if (kind === 'beans') {
          for (const s of [-1, 1]) F.rod([px, y - 0.1, pz + s * 0.3], [px + 0.03, y + 1.45, pz - s * 0.06], 0.016, mat.plain, { color: BAMBOO, fine: true, sides: 4 });
          for (let k = 0; k < 6; k++) F.put('greens', { x: px + r.float(-0.08, 0.08), y: y + 0.1 + k * 0.2, z: pz + (k % 2 ? 0.22 : -0.22) * (1 - k / 8), yaw: r.float(0, 6), scale: r.float(0.55, 0.85) });
        } else F.put(kind, { x: px, y, z: pz, yaw: kind === 'teabush' ? 0 : r.float(0, 6.3), scale: kind === 'teabush' ? [r.float(0.92, 1.1), r.float(0.9, 1.15), r.float(0.92, 1.1)] : r.float(0.78, 1.2) });
      }
      if (kind === 'beans') F.rod([-hw, gy(-hw, z) + 1.55, z], [hw, gy(hw, z) + 1.55, z], 0.018, mat.plain, { color: BAMBOO });
      z += gap;
      row++;
    }
    // workers between the rows, tools and a basket at the edge
    for (let i = 0; i < 2 + (fi % 2); i++) {
      const x = r.float(-hw * 0.8, hw * 0.8), wz = -hd + 0.75 + r.int(0, Math.max(0, Math.floor(hd * 2 - 1.6))) * 0.95;
      F.spot('farm', x, gy(x, wz) + 0.02, Math.min(hd, wz), r.float(-0.3, 0.3) + (i % 2 ? Math.PI / 2 : -Math.PI / 2), { pose: fi === 4 ? 'pick' : 'weed' });
    }
    for (let i = 0; i < (f.w + f.d) * 4; i++) {
      const along = r.chance(f.w / (f.w + f.d)), side = r.sign();
      const x = along ? r.float(-f.w / 2, f.w / 2) : side * (f.w / 2 + r.float(-0.1, 0.45));
      const zz = along ? side * (f.d / 2 + r.float(-0.1, 0.45)) : r.float(-f.d / 2, f.d / 2);
      F.put('tuft', { x, y: gy(x, zz), z: zz, yaw: r.float(0, 6.3), scale: r.float(0.6, 1.15) });
      if (r.chance(0.05)) for (let k = 0; k < 4; k++) F.put('bloom', { x: x + r.float(-0.25, 0.25), y: gy(x, zz) + r.float(0.08, 0.18), z: zz + r.float(-0.25, 0.25), scale: r.float(0.7, 1.1), color: r.pick([[1, 0.68, 0.02], [0.85, 0.85, 0.8], [0.32, 0.2, 0.62]]) });
    }
    F.spot('carry', hw + 0.9, gy(hw + 0.9, 0), 0, -Math.PI / 2);
    F.rod([hw + 0.55, gy(hw + 0.55, hd * 0.5), hd * 0.5], [hw + 0.75, gy(hw + 0.55, hd * 0.5) + 1.25, hd * 0.5 - 0.2], 0.022, mat.wood, { color: WOOD.old });
    F.box(0.28, 0.03, 0.14, mat.lacquerBlack, hw + 0.55, gy(hw + 0.55, hd * 0.5) + 0.02, hd * 0.5 + 0.06, { pitch: 0.5 });
  });
  // one scarecrow watching the biggest plots
  for (const i of [1, 3, 0]) {
    const f = fields[i];
    if (!f) continue;
    const c = Math.cos(f.yaw || 0), s = Math.sin(f.yaw || 0), lx = f.w * 0.18, lz = f.d * 0.12;
    const x = f.x + lx * c + lz * s, z = f.z - lx * s + lz * c;
    scarecrow(lib, r, x, lib.ground(x, z), z, r.float(0, 6.3), hex(i === 1 ? '#8c3a2a' : '#2c4470'));
  }
}
