// PROTOTYPE. The circuit: a closed curve with a "which way is up" at every sample, so loops and banks are just track.
// Everything that rides on it uses (s, d, h): distance along, sideways (right is +), height above the surface.
// 1 unit is about 3.5 cm, so a toy car is 2 long. +x runs along the back wall, +z comes out into the room.
import { Vector3, CatmullRomCurve3 } from 'three';

export const WIDTH = 8, HALF = WIDTH / 2, DS = 0.5;
const Y = new Vector3(0, 1, 0);

// tag: names a place. up: hint for loops.
function controlPoints() {
  const pts = [];
  const add = (x, y, z, tag, up) => pts.push({ p: new Vector3(x, y, z), tag, up: up || Y.clone(), loop: !!up });
  // along the desk, towards the jump
  add(-92, 30, -82); add(-72, 30, -82, 'start'); add(-45, 30, -82); add(-15, 30, -82, 'deskBoost'); add(15, 30, -82); add(32, 30.2, -82);
  add(42, 31.6, -82); add(49, 33.4, -82, 'gapStart');
  // over the edge of the desk to the landing ramp
  add(66, 34.2, -82); add(82, 30, -82, 'gapEnd'); add(97, 23.6, -80);
  // down the right wall
  add(113, 18.5, -70); add(121, 14.5, -50); add(123, 10.5, -25); add(122, 6.5, 2); add(121, 3, 28); add(117, 1.2, 50);
  add(106, 0.8, 67); add(88, 0.8, 75); add(72, 0.8, 76); add(58, 0.8, 76, 'loopBoost'); add(46, 0.8, 76);
  // the loop, leaning 10 units to the right on the way round
  const R = 12, cx = 32, n = 20, shift = 10;
  add(39, 0.8, 76, 'loopStart');
  for (let i = 0; i <= n; i++) {
    const a = (i / n) * Math.PI * 2, t = i / n;
    const x = cx - Math.sin(a) * R, y = 0.8 + R * (1 - Math.cos(a)), z = 76 - shift * t;
    add(x, y, z, i === n / 2 ? 'loopTop' : undefined, new Vector3(Math.sin(a), Math.cos(a), 0));
  }
  add(25, 0.8, 66, 'loopEnd'); add(10, 0.8, 66); add(-10, 0.8, 66); add(-32, 0.8, 66, 'shark'); add(-54, 0.8, 65);
  // round the left side and back across the middle
  add(-76, 0.8, 59); add(-91, 0.8, 45); add(-97, 0.8, 26); add(-92, 0.8, 5); add(-77, 0.8, -9); add(-56, 0.8, -14); add(-35, 0.8, -15); add(-15, 0.8, -15);
  add(5, 0.8, -15, 'crossA'); add(25, 0.8, -15); add(48, 0.8, -15, 'midBoost'); add(68, 0.8, -12); add(82, 0.8, 0); add(84, 0.8, 18); add(74, 0.8, 33); add(57, 0.8, 39); add(38, 0.8, 38);
  add(20, 0.8, 32); add(9, 0.8, 19); add(5, 0.8, 3); add(5, 0.8, -15, 'crossB'); add(4, 1, -32);
  // up past the cat
  add(-3, 2.6, -46); add(-18, 5, -54); add(-38, 8.5, -56, 'openStart'); add(-58, 12.5, -56); add(-72, 15.4, -56, 'cat'); add(-90, 19, -54); add(-104, 22, -52, 'openEnd');
  add(-121, 25, -54); add(-133, 27.6, -65); add(-128, 29.4, -78); add(-112, 30, -82.5);
  return pts;
}

let built = null;
export const buildTrack = () => (built ||= makeTrack());
function makeTrack() {
  const cps = controlPoints(), n = cps.length;
  const curve = new CatmullRomCurve3(cps.map((c) => c.p), true, 'centripetal');
  // dense walk, carrying the control point parameter so hints and tags land in the right place
  const M = n * 60, raw = [], par = [], len = [0];
  for (let i = 0; i <= M; i++) { raw.push(curve.getPoint(i / M)); par.push((i / M) * n); if (i) len.push(len[i - 1] + raw[i].distanceTo(raw[i - 1])); }
  const total = len[M], N = Math.round(total / DS), step = total / N;
  let P = [], U = [];
  const isLoop = new Uint8Array(N), par2 = new Float32Array(N);
  for (let i = 0, j = 0; i < N; i++) {
    const s = i * step; while (len[j + 1] < s) j++;
    const f = (s - len[j]) / (len[j + 1] - len[j] || 1), u = par[j] + (par[j + 1] - par[j]) * f;
    P.push(raw[j].clone().lerp(raw[j + 1], f)); par2[i] = u;
    const a = cps[Math.floor(u) % n], b = cps[(Math.floor(u) + 1) % n], k = u % 1;
    U.push(a.up.clone().lerp(b.up, k).normalize()); isLoop[i] = a.loop || b.loop ? 1 : 0;
  }
  const at = (i) => ((i % N) + N) % N;
  const smooth = (A, r, times) => { for (let t = 0; t < times; t++) A = A.map((_, i) => { const v = new Vector3(); for (let k = -r; k <= r; k++) v.add(A[at(i + k)]); return v.divideScalar(2 * r + 1); }); return A; };
  P = smooth(P, 4, 2);
  const tangents = () => P.map((_, i) => P[at(i + 1)].clone().sub(P[at(i - 1)]).normalize());
  let T = tangents();
  // curvature vector, smoothed
  let K = T.map((_, i) => T[at(i + 3)].clone().sub(T[at(i - 3)]).divideScalar(6 * step)); K = smooth(K, 6, 2);
  // up: hint made square to the track, then leaned into flat bends
  let bank = P.map((_, i) => { if (isLoop[i]) return 0; const r = new Vector3().crossVectors(T[i], Y).normalize(); return Math.max(-0.5, Math.min(0.5, K[i].dot(r) * 13)); });
  for (let t = 0; t < 3; t++) bank = bank.map((_, i) => { let v = 0; for (let k = -10; k <= 10; k++) v += bank[at(i + k)]; return v / 21; });
  // the two ways through the crossing share one flat plate
  const tagS = {}; for (let c = 0; c < n; c++) if (cps[c].tag) { let best = 0, bd = 1e9; for (let i = 0; i < N; i++) { const e = Math.abs(par2[i] - c); if (e < bd) { bd = e; best = i; } } tagS[cps[c].tag] = best * step; }
  const L = N * step;
  for (let i = 0; i < N; i++) for (const c of ['crossA', 'crossB']) { const e = Math.abs(wrapDelta(i * step - tagS[c], L)); bank[i] *= Math.min(1, Math.max(0, (e - 7) / 8)); }
  const R = [];
  U = U.map((h, i) => { const r = new Vector3().crossVectors(T[i], h).normalize(), u = new Vector3().crossVectors(r, T[i]).normalize(); if (bank[i]) u.addScaledVector(r, Math.tan(bank[i])).normalize(); R.push(new Vector3().crossVectors(T[i], u).normalize()); return u; });

  const between = (s, a, b) => { const x = ((s - a) % L + L) % L, w = ((b - a) % L + L) % L; return x <= w; };
  const gap = new Uint8Array(N), open = new Uint8Array(N), cross = new Uint8Array(N), loop = new Uint8Array(N);
  for (let i = 0; i < N; i++) {
    const s = i * step;
    gap[i] = between(s, tagS.gapStart, tagS.gapEnd) ? 1 : 0;
    open[i] = between(s, tagS.openStart, tagS.openEnd) ? 1 : 0;
    cross[i] = Math.abs(wrapDelta(s - tagS.crossA, L)) < HALF + 1.2 || Math.abs(wrapDelta(s - tagS.crossB, L)) < HALF + 1.2 ? 1 : 0;
    loop[i] = between(s, tagS.loopStart, tagS.loopEnd) ? 1 : 0;
  }
  const kUp = P.map((_, i) => K[i].dot(U[i])), kRight = P.map((_, i) => K[i].dot(R[i]));

  // frame at any s, written into o
  const mk = () => ({ p: new Vector3(), t: new Vector3(), u: new Vector3(), r: new Vector3(), kUp: 0, kRight: 0, i: 0 });
  const frame = (s, o = mk()) => {
    const x = (((s % L) + L) % L) / step, i = Math.floor(x) % N, j = (i + 1) % N, f = x - Math.floor(x);
    o.p.copy(P[i]).lerp(P[j], f); o.t.copy(T[i]).lerp(T[j], f).normalize(); o.u.copy(U[i]).lerp(U[j], f).normalize(); o.r.crossVectors(o.t, o.u).normalize();
    o.kUp = kUp[i] + (kUp[j] - kUp[i]) * f; o.kRight = kRight[i] + (kRight[j] - kRight[i]) * f; o.i = i;
    return o;
  };
  const idx = (s) => Math.floor((((s % L) + L) % L) / step) % N;
  return { L, N, step, P, T, U, R, tagS, gap, open, cross, loop, frame, mk, idx, between, delta: (a, b) => wrapDelta(a - b, L), wrap: (s) => ((s % L) + L) % L };
}
export function wrapDelta(x, L) { x = ((x % L) + L) % L; return x > L / 2 ? x - L : x; }
