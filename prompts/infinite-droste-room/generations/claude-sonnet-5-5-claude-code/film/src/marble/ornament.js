// The carver's pattern book: acanthus, egg-and-dart, beads, rosettes, shells, volutes,
// Corinthian columns, urns and candles. Everything here is made once and repeated.
import * as THREE from 'three';
import { V, rng, roundedBox, tube } from '../common.js';
import { PI, TAU, UP, clamp, smooth, xf, basis, euler, merge, surface, turned, paint } from './util.js';

const Z = V(0, 0, 1);
export const ball = paint(new THREE.SphereGeometry(1, 12, 9));
export const smallBall = paint(new THREE.SphereGeometry(1, 8, 5));
export const block = paint(roundedBox(1, 1, 1, 0.06, 2));

// ---- acanthus --------------------------------------------------------------------------------
/** A carved acanthus leaf of height h, growing +y and facing +z, its tip curling out and over. */
export function acanthus({ h = 1, w = 0.8, curl = 1, nu = 20, nv = 12 } = {}) {
  const N = 64, spine = [[0, 0, 0.08]];
  for (let i = 1; i <= N; i++) {
    const u = i / N, th = 0.08 + curl * 2.55 * Math.pow(smooth(0.5, 1, u), 1.5) + 0.1 * u;
    const [y, z] = spine[i - 1];
    spine.push([y + (Math.cos(th) * h * 1.16) / N, z + (Math.sin(th) * h * 1.16) / N, th]);
  }
  const at = (u) => {
    const k = Math.min(N - 1, Math.floor(u * N)), f = u * N - k, a = spine[k], b = spine[k + 1];
    return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f];
  };
  const face = (back) => (s, u) => {
    const v = s * 2 - 1, av = Math.abs(v);
    const [y, z, th] = at(u);
    let half = (w / 2) * (0.6 + 0.4 * Math.sin(PI * Math.min(1, u * 1.08))) * (1 - 0.68 * Math.pow(smooth(0.74, 1, u), 1.4));
    for (const [c, d] of [[0.3, 0.42], [0.54, 0.46], [0.76, 0.34]]) half *= 1 - d * Math.exp(-(((u - c) / 0.03) ** 2));
    half *= 1 - 0.1 * Math.abs(Math.sin(u * PI * 17)) * smooth(0.1, 0.3, u);
    const flute = Math.pow(Math.max(0, Math.cos((av * 2.3 - u * 4.3) * TAU)), 6) * smooth(0.1, 0.26, av) * (1 - smooth(0.85, 1, u));
    const rib = Math.exp(-((v / 0.085) ** 2)) * (1 - 0.8 * u);
    const off = h * (0.07 * rib - 0.11 * v * v - 0.028 * flute + 0.035 * av * av * av * Math.sin(u * PI * 11) - (back ? 0.045 * (1 - 0.7 * u) : 0));
    const shade = back ? 0.5 : (0.5 + 0.5 * smooth(0, 0.32, u)) * (1 - 0.5 * flute) * (1 - 0.18 * Math.exp(-(((av - 0.13) / 0.05) ** 2)));
    return [v * half, y - Math.sin(th) * off, z + Math.cos(th) * off, shade];
  };
  return merge([{ geo: surface(nv, nu, face(false)) }, { geo: surface(nv, nu, face(true), { flip: true }) }]);
}

/** A small plain leaf for garlands, laurel and wreaths: pointed, creased, slightly cupped. */
export function laurelLeaf(nu = 8, nv = 4) {
  const face = (back) => (s, u) => {
    const v = s * 2 - 1;
    const half = 0.2 * Math.pow(Math.sin(PI * Math.pow(u, 0.82)), 0.9) + 0.004;
    const rib = Math.exp(-((v / 0.14) ** 2));
    const y = 0.07 * Math.sin(u * PI * 0.9) - 0.11 * u * u + 0.085 * Math.abs(v) * half * 4 - 0.012 * rib - (back ? 0.012 : 0);
    return [v * half, y, u, back ? 0.62 : 0.72 + 0.28 * Math.min(1, Math.abs(v) * 2.4) - 0.1 * (1 - u)];
  };
  return merge([{ geo: surface(nv, nu, face(false), { flip: true }) }, { geo: surface(nv, nu, face(true)) }]);
}

// ---- egg-and-dart, beads, dentils ------------------------------------------------------------
const egg = paint(new THREE.SphereGeometry(1, 9, 7)).scale(0.27, 0.4, 0.26);
const husk = paint(new THREE.TorusGeometry(0.37, 0.065, 4, 12, PI * 1.12)).rotateZ(PI * 0.94).scale(1, 1.26, 1.1);
const dart = paint(new THREE.ConeGeometry(0.085, 0.86, 4)).rotateX(PI).scale(1, 1, 0.7);
const bead = paint(new THREE.SphereGeometry(1, 8, 6)).scale(0.34, 0.22, 0.22);
const reel = paint(new THREE.CylinderGeometry(0.2, 0.2, 0.09, 7)).rotateZ(PI / 2);

function frame(a, b, normal) {
  const right = b.clone().sub(a);
  const length = right.length();
  right.normalize();
  const n = normal.clone().addScaledVector(right, -normal.dot(right)).normalize();
  const up = new THREE.Vector3().crossVectors(n, right);
  return { right, up, n, length, q: basis(right, up, n) };
}

/** Egg-and-dart from a to b, standing proud along `normal`; size is the unit's width. */
export function eggRow(I, mat, a, b, normal, size, cast = false) {
  const f = frame(a, b, normal), n = Math.max(1, Math.round(f.length / size)), step = f.length / n;
  for (let i = 0; i < n; i++) {
    const p = a.clone().addScaledVector(f.right, (i + 0.5) * step).addScaledVector(f.n, size * 0.04);
    I.add(egg, mat, p, f.q, size, null, cast);
    I.add(husk, mat, p, f.q, size, null, cast);
  }
  for (let i = 0; i <= n; i++) I.add(dart, mat, a.clone().addScaledVector(f.right, i * step).addScaledVector(f.n, size * 0.08), f.q, size, null, cast);
}

export function beadRow(I, mat, a, b, size) {
  const f = frame(a, b, Math.abs(b.x - a.x) > Math.abs(b.z - a.z) ? Z : V(1, 0, 0));
  const n = Math.max(1, Math.round(f.length / size)), step = f.length / n;
  for (let i = 0; i < n; i++) {
    const p = a.clone().addScaledVector(f.right, (i + 0.3) * step);
    I.add(bead, mat, p, f.q, size, null, false);
    for (const k of [0.74, 0.9]) I.add(reel, mat, a.clone().addScaledVector(f.right, (i + k) * step), f.q, size, null, false);
  }
}

export function dentilRow(I, mat, a, b, normal, size, depth) {
  const f = frame(a, b, normal), n = Math.max(1, Math.floor(f.length / (size * 1.65))), step = f.length / n;
  for (let i = 0; i < n; i++) {
    I.add(block, mat, a.clone().addScaledVector(f.right, (i + 0.5) * step).addScaledVector(f.n, depth / 2), f.q, [size, size * 1.5, depth], null, true);
  }
}

// ---- rosettes, shells, scrolls ----------------------------------------------------------------
const petal = (back) => (s, u) => {
  const v = s * 2 - 1;
  const half = 0.3 * Math.pow(Math.sin(PI * Math.pow(u, 0.9) * 0.93 + 0.1), 0.8) * (1 - 0.12 * Math.abs(Math.sin(u * 22)) * u);
  const z = 0.2 * Math.sin(u * PI) + 0.12 * u * u + 0.09 * v * v - 0.03 * Math.exp(-((v / 0.2) ** 2)) - (back ? 0.03 : 0);
  return [v * half, u, z, 0.55 + 0.45 * smooth(0, 0.6, u) - 0.15 * Math.exp(-((v / 0.15) ** 2))];
};
function rosetteOf(rings, nu, nv, pips) {
  const petalGeo = merge([{ geo: surface(nu, nv, petal(false)) }, { geo: surface(nu, nv, petal(true), { flip: true }) }]);
  const parts = [];
  for (const [count, s, lift, turn] of rings) {
    for (let i = 0; i < count; i++) {
      const m = new THREE.Matrix4().makeRotationZ((i / count) * TAU + turn).multiply(xf({ p: [0, 0.06, lift], s }));
      parts.push({ geo: petalGeo, m });
    }
  }
  parts.push({ geo: ball, m: xf({ p: [0, 0, 0.27], s: [0.17, 0.17, 0.12] }) });
  for (let i = 0; i < pips; i++) { const a = (i / pips) * TAU; parts.push({ geo: smallBall, m: xf({ p: [Math.cos(a) * 0.17, Math.sin(a) * 0.17, 0.26], s: 0.05 }) }); }
  return merge(parts);
}

/** A rosette of radius 1 facing +z, and a lighter one for the ranks of them far off. */
export const rosette = rosetteOf([[8, 1, 0, 0], [8, 0.66, 0.1, PI / 8], [6, 0.38, 0.2, 0]], 3, 6, 8);
export const rosetteFar = rosetteOf([[8, 1, 0, 0], [6, 0.52, 0.16, 0]], 3, 4, 0);

/** A scallop shell of radius 1, fanning up from the origin and facing +z. */
export function scallop(ribs = 11, spread = 1.45, bulge = 0.28) {
  const face = (back) => (u, v) => {
    const a = (u - 0.5) * 2 * spread;
    const wave = Math.abs(Math.sin(u * PI * ribs));
    const len = (1 + 0.085 * wave) * (1 - 0.1 * Math.abs(u - 0.5) * 2);
    const t = 0.06 + 0.94 * v;
    const z = bulge * Math.sin(PI * t * 0.82) + 0.09 * Math.pow(wave, 0.6) * t + 0.012 * Math.sin(v * 38) - (back ? 0.07 : 0);
    return [Math.sin(a) * t * len, Math.cos(a) * t * len, z, (0.45 + 0.55 * Math.pow(wave, 0.5)) * (0.65 + 0.35 * v)];
  };
  return merge([{ geo: surface(ribs * 8, 22, face(false)) }, { geo: surface(ribs * 8, 22, face(true), { flip: true }) }]);
}

/** A scroll in the XY plane: the stem winds in from radius r, with an eye at its heart. */
export function volute(r, thick, turns = 2, dir = 1, a0 = -PI / 2) {
  const pts = [];
  const n = Math.round(turns * 22);
  for (let i = 0; i <= n; i++) {
    const t = i / n, a = a0 + dir * t * TAU * turns, k = r * (1 - 0.82 * t);
    pts.push(V(Math.cos(a) * k, Math.sin(a) * k, 0));
  }
  const parts = [{ geo: paint(tube(pts, (u) => thick * (1 - 0.6 * u), n, 7)) }];
  parts.push({ geo: smallBall, m: xf({ p: pts[n], s: thick * 0.95 }) });
  return merge(parts);
}

// ---- columns --------------------------------------------------------------------------------------
const FLUTES = 24;

/** A fluted shaft with entasis from y = 0 to h, bottom radius r. */
export function shaft(r, h, { taper = 0.15 } = {}) {
  const radius = (t) => r * (1 - taper * Math.pow(t, 1.7) + 0.014 * Math.sin(PI * t));
  const end = r * 0.16;
  const ys = [0, r * 0.12, r * 0.3, r * 0.34, r * 0.39, r * 0.47, r * 0.6, h * 0.12, h * 0.2, h * 0.28, h * 0.36, h * 0.45, h * 0.54, h * 0.63, h * 0.72, h * 0.81, h * 0.88,
    h - r * 0.6, h - r * 0.47, h - r * 0.39, h - r * 0.34, h - r * 0.3, h - r * 0.12, h];
  const depth = (y) => {
    const d = Math.min(y - r * 0.3, h - r * 0.3 - y);
    return d <= 0 ? 0 : d >= end ? 1 : Math.sqrt(1 - (1 - d / end) ** 2);
  };
  const strips = [[0, 0.1], [0.1, 0.18, 0.28, 0.39, 0.5, 0.61, 0.72, 0.82, 0.9], [0.9, 1]];
  const pos = [], uv = [], col = [], idx = [];
  for (let f = 0; f < FLUTES; f++) {
    for (const strip of strips) {
      const base = pos.length / 3, w = strip.length;
      for (const y of ys) {
        for (const s of strip) {
          const th = ((f + s) / FLUTES) * TAU + PI, k = (s - 0.5) / 0.4;
          const cut = Math.abs(k) < 1 ? Math.sqrt(1 - k * k) * depth(y) : 0;
          const rr = radius(y / h) * (1 - 0.085 * cut);
          pos.push(rr * Math.sin(th), y, rr * Math.cos(th));
          uv.push(th * r, y);
          const shade = 1 - 0.16 * cut;
          col.push(shade, shade, shade);
        }
      }
      for (let j = 0; j < ys.length - 1; j++) {
        for (let i = 0; i < w - 1; i++) {
          const a = base + j * w + i, b = a + 1, c = a + w, d = c + 1;
          idx.push(a, b, c, b, d, c);
        }
      }
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

const lowLeaf = acanthus({ h: 1, w: 0.95, curl: 1.0 });
const highLeaf = acanthus({ h: 1, w: 0.68, curl: 0.92 });
const capVolute = volute(0.3, 0.075, 1.9, -1, PI * 0.95);
const innerVolute = volute(0.17, 0.045, 1.6, 1, 0.2);

// the abacus: a square with hollowed sides and clipped horns
const abacus = (() => {
  const s = new THREE.Shape();
  const c = 1.5, k = 0.14, mid = 1.12;
  const corners = [[1, 1], [-1, 1], [-1, -1], [1, -1]];
  s.moveTo(c, c - k);
  corners.forEach(([x, y], i) => {
    const [nx, ny] = corners[(i + 1) % 4];
    if (i % 2 === 0) { s.lineTo(x * (c - k), y * c); s.quadraticCurveTo(0, y * mid - y * 0.12, nx * (c - k), ny * c); s.lineTo(nx * c, ny * (c - k)); }
    else { s.lineTo(x * c, y * (c - k)); s.quadraticCurveTo(x * mid - x * 0.12, 0, nx * c, ny * (c - k)); s.lineTo(nx * (c - k), ny * c); }
  });
  const g = new THREE.ExtrudeGeometry(s, { depth: 0.18, bevelEnabled: true, bevelThickness: 0.05, bevelSize: 0.06, bevelOffset: -0.06, bevelSegments: 2, curveSegments: 16 });
  g.rotateX(-PI / 2);
  return paint(g);
})();

/** Gilded Corinthian capital of height 2.5r on a marble bell, its necking at y. */
export function capital(B, I, M, x, y, z, r) {
  const H = 2.5 * r, neck = r * 0.85;
  B.add(turned([[neck * 0.94, 0], [neck * 0.94, H * 0.5], [neck * 1.04, H * 0.68], [neck * 1.24, H * 0.81], [neck * 1.4, H * 0.84], [neck * 1.4, H * 0.86], [0.001, H * 0.86]], 40), M.white, { p: [x, y, z], uv: 'keep' });
  B.add(turned([[neck * 0.96, -r * 0.2], [neck * 1.1, -r * 0.17], [neck * 1.16, -r * 0.09], [neck * 1.1, -r * 0.01], [neck * 0.96, r * 0.03]], 40), M.burnished, { p: [x, y, z] });
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * TAU, b = a + PI / 8;
    I.add(lowLeaf, M.gold, V(x + Math.sin(a) * neck * 1.0, y, z + Math.cos(a) * neck * 1.0), euler(0.04, a, 0, 'YXZ'), H * 0.34);
    I.add(highLeaf, M.gold, V(x + Math.sin(b) * neck * 0.95, y + H * 0.03, z + Math.cos(b) * neck * 0.95), euler(0.07, b, 0, 'YXZ'), H * 0.6);
  }
  for (let i = 0; i < 4; i++) {
    const a = PI / 4 + (i * PI) / 2, face = (i * PI) / 2;
    // the corner volute and the stalk and leaf that carry it out under the horn of the abacus
    const out = V(Math.sin(a), 0, Math.cos(a));
    const eye = V(x, y + H * 0.7, z).addScaledVector(out, r * 1.5);
    I.add(capVolute, M.burnished, eye, basis(out, UP, new THREE.Vector3().crossVectors(out, UP)), r);
    I.add(highLeaf, M.gilt, V(x, y + H * 0.33, z).addScaledVector(out, neck * 1.02), euler(0.36, a, 0, 'YXZ'), H * 0.44);
    for (const s of [-1, 1]) {
      const side = V(Math.cos(face), 0, -Math.sin(face)).multiplyScalar(s * r * 0.19);
      const p = V(x + Math.sin(face) * neck * 1.24, y + H * 0.72, z + Math.cos(face) * neck * 1.24).add(side);
      I.add(innerVolute, M.burnished, p, euler(0, face + (s < 0 ? 0 : PI), 0), r * 1.05);
    }
    I.add(rosette, M.burnished, V(x + Math.sin(face) * r * 1.14, y + H * 0.9, z + Math.cos(face) * r * 1.14), euler(0, face, 0), r * 0.22);
  }
  B.add(abacus, M.white, { p: [x, y + H * 0.86, z], s: [r * 0.93, H * 0.14 / 0.18 * 0.78, r * 0.93] });
  B.add(roundedBox(r * 2.55, H * 0.045, r * 2.55, 0.02), M.burnished, { p: [x, y + H * 0.99, z] });
}

/** A whole column from y0 to y1: Attic base, fluted shaft with gilt reeding, Corinthian capital. */
export function column(B, I, M, x, z, y0, y1, r, { stone = M.white, reed = true } = {}) {
  const base = r * 1.3, cap = 2.5 * r, h = y1 - y0 - base - cap;
  B.add(roundedBox(r * 2.9, r * 0.4, r * 2.9, r * 0.05), stone, { p: [x, y0 + r * 0.2, z] });
  const k = (a, b) => [a * r, r * 0.4 + b * r];
  B.add(turned([k(1.3, 0), k(1.42, 0.07), k(1.44, 0.17), k(1.38, 0.27), k(1.27, 0.32), k(1.27, 0.36)], 48), M.gold, { p: [x, y0, z] });
  B.add(turned([k(1.27, 0.36), k(1.17, 0.38), k(1.1, 0.45), k(1.11, 0.52), k(1.19, 0.57), k(1.19, 0.6)], 48), stone, { p: [x, y0, z], uv: 'keep' });
  B.add(turned([k(1.19, 0.6), k(1.26, 0.64), k(1.27, 0.7), k(1.2, 0.76), k(1.11, 0.77), k(1.11, 0.82), k(1.0, 0.92)], 48), M.burnished, { p: [x, y0, z] });
  B.add(shaft(r, h), stone, { p: [x, y0 + base, z], uv: 'keep' });
  if (reed) {
    const len = h * 0.31;
    const rod = paint(new THREE.CapsuleGeometry(r * 0.052, len, 4, 8));
    for (let i = 0; i < FLUTES; i++) {
      const a = ((i + 0.5) / FLUTES) * TAU, rr = r * 0.94;
      I.add(rod, M.gold, V(x + Math.sin(a) * rr, y0 + base + r * 0.45 + len / 2, z + Math.cos(a) * rr), euler(-0.004, a, 0, 'YXZ'));
    }
    B.add(turned([[r * 0.99, 0], [r * 1.05, 0.05 * r], [r * 1.05, 0.13 * r], [r * 0.98, 0.18 * r]], 48), M.burnished, { p: [x, y0 + base + len + r * 0.66, z] });
  }
  capital(B, I, M, x, y1 - cap, z, r);
}

// ---- turned vessels, balusters, candles --------------------------------------------------------------
export const baluster = paint(turned([[0.22, 0], [0.22, 0.12], [0.13, 0.15], [0.1, 0.22], [0.17, 0.34], [0.27, 0.58], [0.27, 0.76], [0.17, 1.02], [0.09, 1.42], [0.1, 1.68], [0.17, 1.78], [0.12, 1.84], [0.2, 1.89], [0.2, 2.0]], 20));

/**
 * A gilt covered urn, about 2.3 tall at s = 1: gadrooned belly, acanthus calyx, scroll handles.
 */
export function urn(B, I, M, x, y, z, s, { body = M.gold, trim = M.burnished, lid = true } = {}) {
  const S = { p: [x, y, z], s };
  B.add(turned([[0.5, 0], [0.5, 0.1], [0.44, 0.13], [0.3, 0.17], [0.16, 0.3], [0.14, 0.42], [0.2, 0.46], [0.14, 0.5], [0.18, 0.56]], 40), trim, S);
  B.add(turned([[0.18, 0.55], [0.42, 0.62], [0.62, 0.8], [0.7, 1.02], [0.68, 1.18]], 96, { radial: (t, r) => r * (1 + 0.085 * (Math.abs(Math.sin(t * 9)) - 0.5) * smooth(0.18, 0.45, r)), shade: (t) => 0.55 + 0.45 * Math.sqrt(Math.abs(Math.sin(t * 9))) }), body, S);
  B.add(turned([[0.68, 1.18], [0.74, 1.2], [0.74, 1.25], [0.66, 1.28], [0.62, 1.32], [0.46, 1.5], [0.38, 1.66], [0.42, 1.74], [0.54, 1.78], [0.55, 1.83], [0.46, 1.85], [0.34, 1.8]], 48), body, S);
  if (lid) B.add(turned([[0.44, 1.84], [0.4, 1.9], [0.22, 2.0], [0.09, 2.03], [0.07, 2.08], [0.15, 2.17], [0.12, 2.26], [0.001, 2.34]], 40), trim, S);
  for (let i = 0; i < 18; i++) {
    const a = (i / 18) * TAU;
    I.add(smallBall, trim, V(x + Math.sin(a) * 0.73 * s, y + 1.225 * s, z + Math.cos(a) * 0.73 * s), null, 0.04 * s);
  }
  for (let i = 0; i < 10; i++) {
    const a = (i / 10) * TAU;
    I.add(lowLeaf, trim, V(x + Math.sin(a) * 0.19 * s, y + 0.56 * s, z + Math.cos(a) * 0.19 * s), euler(0.9, a, 0, 'YXZ'), 0.46 * s);
  }
  for (const side of [-1, 1]) {
    const pts = [V(0.6, 1.05, 0), V(0.92, 1.12, 0), V(1.02, 1.45, 0), V(0.86, 1.72, 0), V(0.56, 1.7, 0)].map((p) => V(x + side * p.x * s, y + p.y * s, z));
    B.add(paint(tube(pts, (u) => (0.075 - 0.035 * Math.sin(u * PI)) * s, 36, 10)), trim, {});
    I.add(innerVolute, trim, V(x + side * 0.86 * s, y + 1.1 * s, z), euler(0, side < 0 ? PI : 0, 0), 0.72 * s);
  }
}

const drip = paint(new THREE.SphereGeometry(1, 8, 8));

/** A wax candle standing at (x, y, z); its flame position is pushed onto `flames`. */
export function candle(B, I, M, flames, x, y, z, h, r, seed) {
  const R = rng(seed);
  B.add(turned([[r * 1.02, 0], [r, h * 0.5], [r * 0.97, h * 0.97], [r * 0.9, h], [r * 0.55, h * 0.985], [0.001, h * 0.97]], 18, { radial: (t, rr, yy) => rr * (1 + 0.035 * Math.sin(t * 5 + yy * 9)) }), M.wax, { p: [x, y, z] });
  for (let i = 0; i < 6; i++) {
    const a = R() * TAU, len = 0.08 + R() * 0.28;
    const yy = y + h - len * 0.5 - R() * 0.05;
    I.add(drip, M.wax, V(x + Math.sin(a) * r * 0.96, yy, z + Math.cos(a) * r * 0.96), null, [r * 0.2, len * 0.55, r * 0.2]);
    I.add(drip, M.wax, V(x + Math.sin(a) * r * 0.98, yy - len * 0.45, z + Math.cos(a) * r * 0.98), null, r * 0.24);
  }
  B.add(paint(new THREE.CylinderGeometry(0.008, 0.012, r * 0.9, 5)), M.leather, { p: [x, y + h + r * 0.25, z], c: new THREE.Color('#150b05'), cast: false });
  flames.push({ x, y: y + h + r * 0.85, z, s: r * 3.4, seed: R() });
}

export { lowLeaf, highLeaf, capVolute, innerVolute };
