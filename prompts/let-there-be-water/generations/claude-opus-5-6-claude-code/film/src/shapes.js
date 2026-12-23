// What the god makes out of water besides itself: a whale, and solids that should not exist.
// Each writes soft primitives into a PrimList; the water does the rest.
import { Vector3 as V3, Quaternion as Q, Matrix4 } from 'three/webgpu';
const v = (x, y, z) => new V3(x, y, z), lerp = (a, b, t) => a + (b - a) * t, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), smooth = (x, a = 0, b = 1) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); }, TAU = Math.PI * 2;
/** A humpback, nose along `dir`. bend curls its spine (radians over the body), beat moves the tail, open spreads the wings. */
export function whale(L, { at, dir, up = v(0, 1, 0), size = 110, bend = 0, beat = 0, roll = 0, open = 1, tip = 0 }) {
  const f = dir.clone().normalize(), r = v().crossVectors(f, up).normalize(), u = v().crossVectors(r, f), q = new Q().setFromAxisAngle(f, roll); r.applyQuaternion(q); u.applyQuaternion(q);
  // spine from nose (0) to tail (1): height follows the bend, the last third beats
  const G = [.020, .060, .090, .108, .112, .102, .082, .058, .038, .026, .021], W = s => { const x = clamp(s) * 10, i = Math.min(9, Math.floor(x)), t = x - i, a = G[Math.max(i - 1, 0)], b = G[i], c = G[i + 1], d = G[Math.min(i + 2, 10)]; return size * (b + .5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a)))); };
  const P = s => { const a = bend * (s - .42), d = bend ? Math.sin(a) / bend * size : (s - .42) * size, h = bend ? -(1 - Math.cos(a)) / bend * size : 0; return at.clone().addScaledVector(f, -d).addScaledVector(u, h + Math.pow(Math.max(0, s - .5) * 2, 2) * beat * size * .10); };
  const D = s => P(s - .02).sub(P(s + .02)).normalize(), blade = (a, b, thin, chord, flat, k) => { const d = b.clone().sub(a), l = d.length(), x = d.multiplyScalar(1 / l), z = v().crossVectors(x, flat).normalize(), y = v().crossVectors(z, x); L.ell(a.clone().lerp(b, .5), v(l * .56, thin, chord), new Q().setFromRotationMatrix(new Matrix4().makeBasis(x, y, z)), k); };
  for (let i = 0; i < 18; i++) L.cone(P(i / 18), W(i / 18), P((i + 1) / 18), W((i + 1) / 18), -size * .03);
  const under = (s, x, k) => { const n = v().crossVectors(r, D(s)); return P(s).addScaledVector(n, -W(s) * k * Math.cos(x)).addScaledVector(r, W(s) * k * Math.sin(x)); };
  L.cone(under(.03, 0, .5), size * .040, under(.24, 0, .42), size * .086, size * .04); for (let i = -3; i <= 3; i++) { const x = i * .30; L.cone(under(.07, x, .95), size * .010, under(.24, x, 1.10), size * .015, size * .006); L.cone(under(.24, x, 1.10), size * .015, under(.46, x * .8, .98), size * .008, size * .006); }
  for (const s of [1, -1]) { const e = Math.sin(open * 1.2) , a = under(.27, s * 1.15, .86), d1 = r.clone().multiplyScalar(s).addScaledVector(f, -.42).addScaledVector(u, lerp(-.75, .10, open)).normalize(), b = a.clone().addScaledVector(d1, size * .17), d2 = r.clone().multiplyScalar(s).addScaledVector(f, -.95).addScaledVector(u, lerp(-.5, .42, open)).normalize(), c = b.clone().addScaledVector(d2, size * .19); blade(a, b, size * .019, size * .040, u, size * .03); blade(b, c, size * .015, size * .030, u, size * .03);
    // a fluke: a swept spar along its front edge and flat blades behind it, thin towards the notch. Its tip trails behind the beat
    const z = P(1), aft = D(.98).negate(), n = v().crossVectors(r, aft).normalize(), at_ = (x, y) => z.clone().addScaledVector(r, s * x * size).addScaledVector(aft, y * size).addScaledVector(n, (tip * x * x * 14 + .10 * x) * size), edge = [[0, -.012, .0200], [.034, -.002, .0180], [.068, .018, .0160], [.102, .044, .0138], [.134, .074, .0115], [.164, .106, .0088], [.190, .140, .0058]];
    for (let i = 1; i < edge.length; i++) { const [a, b, c] = edge[i - 1], [x, y, q] = edge[i]; L.cone(at_(a, b), c * size, at_(x, y), q * size, i > 1 ? -size * .012 : size * .022); }
    for (const [a, b, x, y, thin, chord] of [[-.012, .012, .088, .056, .0155, .040], [.028, .034, .140, .092, .0125, .031], [.080, .062, .176, .128, .0095, .021]]) blade(at_(a, b), at_(x, y), size * thin, size * chord, n, size * .012); }
  const d0 = P(.68).addScaledVector(u, W(.68) * .8); blade(d0, d0.clone().addScaledVector(u, size * .045).addScaledVector(f, -size * .05), size * .012, size * .03, r, size * .02); return { nose: P(0), tail: P(1), mid: P(.42) };
}
/** Run a pipe along closed points. */
export function loop(L, pts, r, k = 0) { for (let i = 0; i < pts.length; i++) L.cone(pts[i], r, pts[(i + 1) % pts.length], r, k); }
/** Points on a (p, q) torus knot. */
export const knot = (at, R, a, q, { p = 2, w = 3, n = 60, spin = 0 } = {}) => Array.from({ length: n }, (_, i) => { const t = i / n * TAU + spin, c = R + a * Math.cos(w * t); return v(c * Math.cos(p * t), c * Math.sin(p * t), a * Math.sin(w * t)).applyQuaternion(q).add(at); });
/** The 16 corners of a four-dimensional cube, turned in two planes and seen in three dimensions. */
export function tesseract(L, { at, size = 40, xw = 0, yz = 0, zw = 0, q = new Q(), r = 3.6, eye = 2.9 }) {
  const rot = (p, i, j, a) => { const c = Math.cos(a), s = Math.sin(a), x = p[i] * c - p[j] * s, y = p[i] * s + p[j] * c; p[i] = x; p[j] = y; }, C = []; for (let i = 0; i < 16; i++) { const p = [i & 1 ? 1 : -1, i & 2 ? 1 : -1, i & 4 ? 1 : -1, i & 8 ? 1 : -1]; rot(p, 0, 3, xw); rot(p, 1, 2, yz); rot(p, 2, 3, zw); const k = 1 / (eye - p[3]) * (eye - .4); C.push([v(p[0], p[1], p[2]).multiplyScalar(size * k).applyQuaternion(q).add(at), r * Math.min(1.7, Math.max(.6, k))]); }
  for (let i = 0; i < 16; i++) for (let b = 0; b < 4; b++) { const j = i ^ (1 << b); if (j > i) L.cone(C[i][0], C[i][1], C[j][0], C[j][1], 1.5); } return C;
}
