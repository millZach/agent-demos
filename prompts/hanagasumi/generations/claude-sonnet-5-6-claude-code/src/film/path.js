// The film's camera: one list of shots and a pure function from film seconds to a picture.
// The capture (render.js) reads it, and so will the live tour. Owner: film maker.
//
// A shot has control points for the camera (`cam`) and what it looks at (`look`). The camera
// runs through them on a centripetal Catmull-Rom curve at an even pace, shaped by `pace`
// (speed at the start and at the end, as multiples of the average). Instead of `cam`, a shot
// may `orbit` a vertical axis: `from` and `to` are [degrees from east toward south, radius, height].
export const DURATION = 20;

// Cuts sit on take B's beat grid: bars at 2.77, 5.44, 8.12, 10.81, the fuller phrase at 6.79,
// the swell at 12.83, the lift (whole island) at 13.50 and the last chord at 17.51.
export const SHOTS = [
  // the hero boat: an arc from the fisher's profile round to the cast into the sun's path
  { name: 'fisher', from: 0, to: 2.77, t0: 19.33,
    orbit: { centre: [-67.05, 91.84], from: [-96, 2.55, 1.56], to: [-44, 2.95, 1.6] }, look: [[-67.66, 1.36, 91.52], [-68.2, 1.28, 91.22], [-68.65, 1.1, 90.98]], fov: [47, 43], pace: [1.8, 0.45],
    focus: { at: [[-67.05, 1.05, 91.84]], aperture: 0.4, maxBlur: 16 }, exposure: [0.84, 0.66], bloom: 0.65, flare: 0.5, shafts: 0.7 },
  // under the blossom avenue and into the festival
  { name: 'festival', from: 2.77, to: 5.44, t0: 4,
    cam: [[94, 4.15, 74.8], [99.8, 4.5, 74.4], [105.4, 4.45, 68.4], [111, 4.85, 63], [115.4, 5.3, 59.9]], look: [[124, 4.1, 68], [128, 4.6, 59], [129.2, 5.3, 55.5], [129.2, 5.6, 55.5]], fov: [50, 47], pace: [1.3, 0.6],
    exposure: 1.0 },
  // swooping down on the rice terraces, planters at work in the mirrored sky
  { name: 'paddies', from: 5.44, to: 6.79, t0: 7,
    cam: [[-167, 16.5, 134], [-175.5, 12.6, 124], [-183.5, 10.0, 117.5]], look: [[-225, 6, 92], [-214, 5, 98]], fov: [47, 41], pace: [1.2, 0.8], exposure: 0.86 },
  // past the water wheel with the sun behind the mill roof
  { name: 'wheel', from: 6.79, to: 8.12, t0: 9,
    cam: [[-180.6, 7.9, -41.5], [-178.2, 8.5, -37.5], [-176.8, 9.0, -32.5]], look: [[-189.3, 8.4, -30.5], [-189.8, 8.2, -31.5]], fov: [47, 44], exposure: 1.02,
    focus: { at: [[-188, 8, -31]], aperture: 0.3, maxBlur: 16 } },
  // in under the ancient cherry, lanterns and hanami below
  { name: 'ancient', from: 8.12, to: 10.81, t0: 11,
    cam: [[-62, 15, 246], [-69, 11.4, 231], [-77, 10.4, 224.5]], look: [[-95, 20, 207], [-96, 21, 207], [-97, 23, 206]], fov: [50, 52], pace: [1.3, 0.8], exposure: 0.82 },
  // up past the great pagoda and into the sun on the swell
  { name: 'pagoda', from: 10.81, to: 13.5, t0: 24.2,
    cam: [[110, 13.5, -44], [121, 26, -68], [128, 47, -86], [128, 67, -95]], look: [[78, 29, -68], [76, 37, -68], [70, 54, -64], [73, 80, -75]], fov: [50, 46], pace: [0.8, 1.2],
    exposure: [0.86, 0.72], flashOut: [0.65, 0.4] },
  // the whole island on the lift: one long sweep round its south side, pulling back and rising
  { name: 'reveal', from: 13.5, to: 20, t0: 141,
    orbit: { from: [108, 530, 72], to: [50, 585, 176] }, look: [[0, -28, 0], [0, -36, 0]], fov: [50, 40], pace: [1.8, 0.7],
    // (stay 232 m or more from the ancient cherry: nearer, its blossom swaps to the close set mid-shot)
    exposure: 0.8, flashIn: [0.5, 0.5], vignette: 0.34 },
];

const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];
const mix = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
const len = (a) => Math.hypot(a[0], a[1], a[2]);
const lerp = (a, b, k) => a + (b - a) * k;

/** Centripetal Catmull-Rom through `p`; u in 0..1 walks the segments evenly. */
function curve(p) {
  if (p.length === 1) return () => p[0];
  const pts = [add(p[0], sub(p[0], p[1])), ...p, add(p[p.length - 1], sub(p[p.length - 1], p[p.length - 2]))];
  const n = p.length - 1;
  return (u) => {
    const x = Math.min(n - 1e-9, Math.max(0, u * n));
    const i = Math.floor(x), f = x - i;
    const [p0, p1, p2, p3] = pts.slice(i, i + 4);
    const knot = (a, b) => Math.max(1e-4, Math.sqrt(len(sub(b, a))));
    const t1 = knot(p0, p1), t2 = t1 + knot(p1, p2), t3 = t2 + knot(p2, p3);
    const t = t1 + (t2 - t1) * f;
    const w = (a, b, ta, tb) => mix(a, b, (t - ta) / (tb - ta));
    const a1 = w(p0, p1, 0, t1), a2 = w(p1, p2, t1, t2), a3 = w(p2, p3, t2, t3);
    return w(w(a1, a2, 0, t2), w(a2, a3, t1, t3), t1, t2);
  };
}

/** The same curve walked by distance, with straight-line extension past both ends. */
function byDistance(points) {
  const c = curve(points);
  const STEPS = 240;
  const table = [0];
  let previous = c(0);
  for (let i = 1; i <= STEPS; i++) {
    const q = c(i / STEPS);
    table.push(table[i - 1] + len(sub(q, previous)));
    previous = q;
  }
  const total = table[STEPS];
  return (s) => {
    if (total < 1e-6) return points[0];
    if (s <= 0) return add(c(0), sub(c(1 / STEPS), c(0)), s * STEPS);
    if (s >= 1) return add(c(1), sub(c(1), c(1 - 1 / STEPS)), (s - 1) * STEPS);
    const want = s * total;
    let lo = 0, hi = STEPS;
    while (hi - lo > 1) {
      const m = (lo + hi) >> 1;
      if (table[m] <= want) lo = m; else hi = m;
    }
    return c((lo + (want - table[lo]) / Math.max(1e-9, table[hi] - table[lo])) / STEPS);
  };
}

/** Progress along a move: a Hermite ease with chosen speeds at both ends (0..3 keeps it monotonic). */
function paced(u, m0, m1) {
  if (u < 0) return m0 * u;
  if (u > 1) return 1 + m1 * (u - 1);
  const u2 = u * u, u3 = u2 * u;
  return m0 * (u3 - 2 * u2 + u) + (-2 * u3 + 3 * u2) + m1 * (u3 - u2);
}

/** A circle round a vertical axis, with radius and height changing along the way. */
function orbiting({ centre = [0, 0], from, to }) {
  return (s) => {
    const a = (lerp(from[0], to[0], s) * Math.PI) / 180, r = lerp(from[1], to[1], s);
    return [centre[0] + r * Math.cos(a), lerp(from[2], to[2], s), centre[1] + r * Math.sin(a)];
  };
}

const built = new Map();
function prepare(shot) {
  let b = built.get(shot);
  if (!b) built.set(shot, (b = { cam: shot.orbit ? orbiting(shot.orbit) : byDistance(shot.cam), look: curve(shot.look) }));
  return b;
}

export const shotAt = (film) => SHOTS.find((s) => film >= s.from && film < s.to) || SHOTS[SHOTS.length - 1];

const pair = (v, k, fallback) => (v === undefined ? fallback : Array.isArray(v) ? lerp(v[0], v[1], k) : v);

/** The picture at `film` seconds. Pass `shot` to stay inside one shot (motion blur near a cut). */
export function evaluate(film, shot = shotAt(film)) {
  const u = (film - shot.from) / (shot.to - shot.from);
  const [m0, m1] = shot.pace || [1, 1];
  const s = paced(u, m0, m1);
  const b = prepare(shot);
  const k = Math.min(1, Math.max(0, s));
  const pos = b.cam(s), target = b.look(k);
  const t = shot.t0 + (film - shot.from) * (shot.rate || 1);
  let focus = null;
  if (shot.focus) {
    const f = shot.focus;
    const at = f.at ? curve(f.at)(Math.min(1, Math.max(0, (u - (f.rack?.[0] ?? 0)) / ((f.rack?.[1] ?? 1) - (f.rack?.[0] ?? 0))))) : target;
    focus = { target: at, aperture: pair(f.aperture, k, 0.5), maxBlur: f.maxBlur ?? 22 };
  }
  let exposure = pair(shot.exposure, k, 1);
  if (shot.flashIn) exposure *= 1 + shot.flashIn[0] * Math.max(0, 1 - (film - shot.from) / shot.flashIn[1]) ** 2;
  if (shot.flashOut) exposure *= 1 + shot.flashOut[0] * Math.max(0, 1 - (shot.to - film) / shot.flashOut[1]) ** 2;
  return { film, shot, pos, target, fov: pair(shot.fov, k, 45), t, focus, exposure, shadowFocus: shot.shadowFocus, bloom: pair(shot.bloom, k, 1), shafts: pair(shot.shafts, k, 1), flare: pair(shot.flare, k, 1), vignette: shot.vignette };
}
