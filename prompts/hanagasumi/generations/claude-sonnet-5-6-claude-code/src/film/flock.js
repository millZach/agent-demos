// Crane formations: a few Vs timed to the music, drawn with the life module's own crane geometry and
// rig, so they look like the world's birds. For the film and the tour they are flown for the camera
// (a pure function of film seconds); in the explorable world the same formations circle the places
// the film shows them (a pure function of the world clock). Owner: film maker.
import * as THREE from 'three';
import { createRig } from '../modules/life/rig.js';
import { buildAnimals, solveBeast } from '../modules/life/animals.js';
import { trs, mat, hash, TAU } from '../modules/life/math.js';
import { evaluate } from './path.js';

const CRANE = [0xf6f3ec, 0xf6f3ec, 0, 0, 0, 0x2c2a2c, 0x17141a, 0x17141a, 0xd8201a, 0x9a9858];

// Each leader is placed where it should appear on screen: at film second `at`, `ndc` (-1..1) in that
// picture and `depth` metres away. It flies straight at `fly` = [right, up, away] m/s of that camera.
// A `ride` flight keeps station with a moving camera and only drifts across the picture.
const FLOCKS = [
  // gliding over the terraces
  { from: 5.44, to: 6.79, at: 6.1, ndc: [0.3, 0.3], depth: 21, fly: [-7.5, 0.3, 3], n: 3, spread: 1.7, scale: 1.2 },
  // across the sun on the swell
  { from: 10.81, to: 13.5, at: 12.85, ndc: [0.16, 0.3], depth: 34, fly: [-7, 3.5, 0], n: 7, spread: 2.3, scale: 1.35 },
  // flying alongside the sweep round the whole island
  { from: 13.5, to: 20, at: 16.5, ndc: [-0.44, 0.45], depth: 54, fly: [2.4, -0.35, 1.6], n: 9, spread: 2.8, scale: 1.55, ride: true },
];

// The same formations for free exploring, each on a wide circle. `around` is where the circle should
// lean; a circle with no `centre` of its own passes through the point, and at the world time, where
// the tour first shows that formation.
const AMBIENT = [
  { radius: 55, around: [-215, 118], height: 34, speed: 8, filmAt: 6.1 },
  { radius: 60, around: [78, -68], speed: 8.5, filmAt: 12.85 },
  { centre: [0, 0], radius: 265, height: 158, speed: 13, filmAt: 16.5 },
];

/** One set of formations per world, shared by the live page and the tour. */
export const flocksOf = (world) => (world.flocks ??= createFlocks(world));

export function createFlocks(world) {
  const root = new THREE.Group();
  root.name = 'film-flocks';
  world.scene.add(root);
  const total = FLOCKS.reduce((sum, f) => sum + f.n, 0);
  const rig = createRig({ kit: world.kit, root }, total);
  const { geo, J } = buildAnimals().crane[0];
  const set = rig.set(geo, 'film-crane', total, { cast: false });

  const up = new THREE.Vector3(0, 1, 0);
  /** The camera's eye and axes for a view. */
  const axes = (view) => {
    const eye = new THREE.Vector3(...view.pos);
    const ahead = new THREE.Vector3(...view.target).sub(eye).normalize();
    const right = ahead.clone().cross(up).normalize();
    return { eye, ahead, right, above: right.clone().cross(ahead), fov: view.fov };
  };
  /** Where the leader of `flock` sits on the picture of camera `c`, `k` seconds from its `at`. */
  const leader = (flock, c, k) => {
    const half = Math.tan((c.fov * Math.PI) / 360) * flock.depth;
    return c.eye.clone()
      .addScaledVector(c.ahead, flock.depth + flock.fly[2] * k)
      .addScaledVector(c.right, flock.ndc[0] * half * (16 / 9) + flock.fly[0] * k)
      .addScaledVector(c.above, flock.ndc[1] * half + flock.fly[1] * k);
  };
  const birds = [];
  for (const flock of FLOCKS) {
    const c = axes(evaluate(flock.at));
    const lead = leader(flock, c, 0);
    const velocity = new THREE.Vector3().addScaledVector(c.right, flock.fly[0]).addScaledVector(c.above, flock.fly[1]).addScaledVector(c.ahead, flock.fly[2]);
    const heading = new THREE.Vector3(velocity.x, 0, velocity.z).normalize();
    const side = new THREE.Vector3(heading.z, 0, -heading.x);
    for (let i = 0; i < flock.n; i++) {
      const id = birds.length, rank = Math.ceil(i / 2), wing = i % 2 ? 1 : -1;
      const jitter = (k) => hash(id * 31 + k) - 0.5;
      const back = rank * flock.spread * 1.35 + jitter(1) * flock.spread * 0.5;
      const out = wing * rank * flock.spread + jitter(2) * flock.spread * 0.5;
      const lift = jitter(3) * flock.spread * 0.7;
      // a riding flight is laid out on the picture, so the V reads from the side
      const start = lead.clone().addScaledVector(heading, -back).addScaledVector(side, out);
      start.y += lift;
      birds.push({
        id, flock, start, velocity, offset: [-back, wing * rank * flock.spread * 0.42 + lift, out], yaw: Math.atan2(velocity.x, velocity.z), pitch: -0.04,
        beast: 'flyer', R: mat(), scale: flock.scale * (1 + jitter(4) * 0.14),
        phase: hash(id * 17 + 5), flapRate: 6.2 + jitter(5), flapAmp: 1 + jitter(6) * 0.25, glides: 0.9,
      });
      rig.setPalette(id, CRANE);
    }
  }

  /** This instant's camera for a riding flight, and the way its birds are really travelling. */
  const riding = (flock, film) => {
    const view = evaluate(film), c = axes(view), k = film - flock.at;
    const before = leader(flock, axes(evaluate(film - 0.02, view.shot)), k - 0.02);
    const after = leader(flock, axes(evaluate(film + 0.02, view.shot)), k + 0.02);
    return { c, lead: leader(flock, c, k), yaw: Math.atan2(after.x - before.x, after.z - before.z) };
  };
  const place = new THREE.Vector3();

  // circles for the explorable world, laid out from where the film puts each formation
  const routes = FLOCKS.map((flock, n) => {
    const a = AMBIENT[n], view = evaluate(a.filmAt), c = axes(view);
    const p = leader(flock, c, a.filmAt - flock.at);
    let centre = a.centre, radius = a.radius, turn = 1;
    if (!centre) {
      const v = new THREE.Vector3().addScaledVector(c.right, flock.fly[0]).addScaledVector(c.ahead, flock.fly[2]);
      const h = Math.hypot(v.x, v.z), side = [-v.z / h, v.x / h];
      const towards = (s) => Math.hypot(p.x + s * side[0] * radius - a.around[0], p.z + s * side[1] * radius - a.around[1]);
      turn = towards(1) < towards(-1) ? 1 : -1;
      centre = [p.x + turn * side[0] * radius, p.z + turn * side[1] * radius];
    }
    return { centre, radius, turn, height: a.height ?? p.y, rate: (turn * a.speed) / radius, angle: Math.atan2(p.z - centre[1], p.x - centre[0]), t: view.t };
  });

  return {
    routes,
    /** Put the formations where they circle at world time `t` (the explorable world). */
    ambient(t) {
      set.begin();
      for (const b of birds) {
        const route = routes[FLOCKS.indexOf(b.flock)];
        const [back, out, lift] = b.offset;
        // each bird trails its leader round the same arc, a little inside or outside it
        const angle = route.angle + route.rate * (t - route.t) + (back / route.radius) * Math.sign(route.rate);
        const radius = route.radius + out * route.turn;
        const x = route.centre[0] + radius * Math.cos(angle), z = route.centre[1] + radius * Math.sin(angle);
        const s = Math.sign(route.rate), yaw = Math.atan2(-Math.sin(angle) * s, Math.cos(angle) * s);
        trs(b.R, x, route.height + lift + Math.sin(t * 0.23 + route.radius) * 3 + Math.sin(t * 2.1 + b.id) * 0.18, z, yaw, b.pitch, 0, b.scale);
        solveBeast(b, t + TAU * b.phase, J, rig);
        set.add(b.id);
      }
      set.end();
      rig.commit();
    },
    /** Put the birds where they are at `film` seconds; hide them all when `film` is undefined. */
    update(film) {
      set.begin();
      const rides = new Map();
      for (const b of birds) {
        const f = b.flock;
        if (film === undefined || film < f.from - 0.02 || film >= f.to + 0.02) continue;
        let yaw = b.yaw;
        if (f.ride) {
          if (!rides.has(f)) rides.set(f, riding(f, Math.max(f.from, Math.min(f.to - 1e-3, film))));
          const r = rides.get(f);
          place.copy(r.lead).addScaledVector(r.c.right, b.offset[0]).addScaledVector(r.c.above, b.offset[1]).addScaledVector(r.c.ahead, b.offset[2]);
          yaw = r.yaw;
        } else place.copy(b.start).addScaledVector(b.velocity, film - f.at);
        trs(b.R, place.x, place.y + Math.sin(film * 2.1 + b.id) * 0.18, place.z, yaw, b.pitch, 0, b.scale);
        solveBeast(b, film + TAU * b.phase, J, rig);
        set.add(b.id);
      }
      set.end();
      rig.commit();
    },
  };
}
