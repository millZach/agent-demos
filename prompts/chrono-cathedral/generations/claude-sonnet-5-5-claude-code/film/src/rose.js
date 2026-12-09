// The Rose Window: an ancient supernova shockwave, solidified. Each concentric
// ring is its own body so the chrono-pulse can churn them against each other and
// leave them refrozen in a new mandala.
import * as THREE from 'three';
import { vec, CrystalBuilder, LineBuilder, PaneBuilder, curvePoints, lerpPoints } from './geom.js';
import { C } from './cathedral.js';
import { ROSE_CENTER } from './timeline.js';
import { chronoAt } from './chrono.js';

const PI = Math.PI;
const Z = vec(0, 0, 1);

export function buildRose({ rng, shards, lines }) {
  const centre = vec(...ROSE_CENTER);
  const rings = [];
  const polar = (r, a, z = 0) => vec(Math.cos(a) * r, Math.sin(a) * r, z);
  const circle = (r, z = 0, n = 160, cx = 0, cy = 0) => curvePoints((t) => vec(cx + Math.cos(t * PI * 2) * r, cy + Math.sin(t * PI * 2) * r, z), n);

  const ring = (omega, swell) => {
    const parts = { crystal: new CrystalBuilder(rng), lines: new LineBuilder(), panes: new PaneBuilder(rng), omega, swell };
    parts.strut = (pts, r, color, core = 1, sides = 5) => {
      parts.crystal.sweep(pts, r, color, { sides });
      if (core > 0) parts.lines.add(pts, Math.max(0.06, r * 0.34), color, core);
    };
    rings.push(parts);
    return parts;
  };

  // A pointed petal from r0 to r1: framed outline plus its pane of glass.
  const petal = (part, a, r0, r1, half, color, glass, thick, power = 0.8) => {
    const dir = polar(1, a), perp = polar(1, a + PI / 2);
    const edge = (s) => curvePoints((u) => {
      const w = half * Math.sin(PI * Math.pow(u, power));
      return dir.clone().multiplyScalar(r0 + (r1 - r0) * u).addScaledVector(perp, s * w);
    }, 14);
    const left = edge(1), right = edge(-1);
    part.strut(left, thick, color, 0.9, 4);
    part.strut(right, thick, color, 0.9, 4);
    const outline = left.concat(right.slice(1, -1).reverse()).map((p) => [p.x, p.y]);
    part.panes.add(outline, vec(0, 0, -0.5), vec(1, 0, 0), vec(0, 1, 0), color, glass);
    part.strut(lerpPoints(polar(r0 + 0.6, a), polar(r0 + (r1 - r0) * 0.72, a), 4), thick * 0.45, C.diamond, 0.7, 4);
    part.crystal.gem(polar(r0 + (r1 - r0) * 0.66, a, 0.6), Z, 1.9, 0.75, color, { sides: 6, belly: 0.5 });
  };

  const outer = ring(0.028, 0.01);
  outer.strut(circle(34), 1.15, C.diamond, 1.4, 6);
  outer.strut(circle(36.2), 0.34, C.violet, 1);
  outer.strut(circle(31.6, 0.4), 0.42, C.amber, 1);
  for (let k = 0; k < 48; k++) {
    const a = (k / 48) * PI * 2;
    outer.crystal.gem(polar(32.8, a, 0.4), Z, 1.5, 0.55, k % 2 ? C.amber : C.violet, { sides: 4, belly: 0.5 });
    outer.crystal.gem(polar(38.3, a), polar(1, a), k % 2 ? 3.4 : 5.6, 0.4, C.diamond, { sides: 4, belly: 0.25 });
  }

  const lancets = ring(-0.075, 0.03);
  for (let k = 0; k < 24; k++) {
    const a = (k / 24) * PI * 2;
    petal(lancets, a, 22.6, 31.2, 2.5, k % 2 ? C.violet : C.magenta, 0.62, 0.24);
    lancets.crystal.gem(polar(30.4, a + PI / 24, 0.5), Z, 1.6, 0.6, C.gold, { sides: 6, belly: 0.5 });
  }

  const roundels = ring(0.12, 0.05);
  roundels.strut(circle(21.8), 0.4, C.diamond, 1.1);
  for (let k = 0; k < 12; k++) {
    const a = (k / 12) * PI * 2 + PI / 12;
    const c = polar(18.4, a);
    roundels.strut(circle(2.9, 0, 32, c.x, c.y), 0.22, C.sapphire, 1, 4);
    for (let j = 0; j < 6; j++) {
      const b = (j / 6) * PI * 2 + a;
      roundels.crystal.gem(c.clone().add(polar(1.45, b)), polar(1, b), 2.2, 0.38, j % 2 ? C.sapphire : C.cyan, { sides: 4, belly: 0.4 });
    }
    roundels.crystal.gem(c.clone().add(vec(0, 0, 0.5)), Z, 2.2, 0.8, C.diamond, { sides: 6, belly: 0.5 });
    const disc = circle(2.7, 0, 20, c.x, c.y).slice(0, -1).map((p) => [p.x, p.y]);
    roundels.panes.add(disc, vec(0, 0, -0.5), vec(1, 0, 0), vec(0, 1, 0), C.sapphire, 0.7);
  }

  const middle = ring(-0.14, 0.05);
  for (let k = 0; k < 12; k++) {
    const a = (k / 12) * PI * 2;
    petal(middle, a, 9.6, 21.2, 3.3, k % 2 ? C.sapphire : C.cyan, 0.6, 0.3);
    petal(middle, a, 11.4, 17.2, 1.5, C.diamond, 0.25, 0.14);
  }

  const amber = ring(0.2, 0.08);
  amber.strut(circle(10.2, 0.8), 0.55, C.gold, 1.4);
  amber.strut(circle(12.1, 0.2), 0.2, C.amber, 0.9, 4);
  for (let k = 0; k < 16; k++) {
    const a = (k / 16) * PI * 2;
    petal(amber, a, 4.6, 10, 1.15, C.amber, 0.7, 0.18);
  }

  const heart = ring(-0.3, 0.12);
  heart.strut(circle(4.4, 1.2, 64), 0.35, C.gold, 1.5);
  for (let k = 0; k < 8; k++) {
    const a = (k / 8) * PI * 2;
    heart.crystal.gem(polar(3.0, a, 1.4), polar(1, a), 5.6, 0.75, C.gold, { sides: 4, belly: 0.25 });
    heart.crystal.gem(polar(2.2, a + PI / 8, 1.8), polar(1, a + PI / 8), 3.2, 0.5, C.amber, { sides: 4, belly: 0.3 });
  }
  heart.crystal.gem(vec(0, 0, 2.4), Z, 3.6, 2.0, C.diamond, { sides: 10, belly: 0.5 });

  // The frozen shockwave beyond the window: rays and shards that only ever
  // travel further out.
  for (let k = 0; k < 132; k++) {
    const a = (k / 132) * PI * 2 + rng.range(-0.015, 0.015);
    const long = k % 4 === 0 ? rng.range(56, 72) : rng.range(41, 53);
    const col = k % 3 === 0 ? C.amber : k % 3 === 1 ? C.violet : C.sapphire;
    const at = (r) => centre.clone().add(polar(r, a, -3));
    lines.add(lerpPoints(at(37.5), at(long), 12), (t) => 0.2 * (1 - t) + 0.02, col, 0.45);
    const dir = polar(1, a);
    const r = rng.range(40, long + 6);
    shards.push({ anchor: at(r), axis: dir.clone(), vel: dir.clone().multiplyScalar(rng.range(6, 15)), len: rng.range(1.2, 4.4), rad: rng.range(0.14, 0.34), color: col, mode: 2, seed: rng() });
  }

  const disc = new THREE.PlaneGeometry(108, 108);
  disc.translate(centre.x, centre.y, centre.z - 4.5);
  disc.deleteAttribute('uv');

  return {
    centre,
    disc,
    rings: rings.map((r) => ({
      omega: r.omega,
      swell: r.swell,
      crystal: r.crystal.build(),
      lines: r.lines.build(),
      panes: r.panes.position.length ? r.panes.build() : null,
    })),
  };
}

// Pose every ring from the rose's own motion-time: pure function of film time.
export function poseRose(groups, rose, discMaterial, t) {
  const { live, lam } = chronoAt(rose.centre.x, rose.centre.y, rose.centre.z, t);
  groups.forEach((g, i) => {
    const spec = rose.rings[i];
    g.rotation.z = spec.omega * lam;
    g.position.set(rose.centre.x, rose.centre.y, rose.centre.z + Math.sin(lam * (1.1 + i * 0.23)) * spec.swell * 24);
    const s = 1 + spec.swell * live * Math.sin(lam * 5 + i * 1.7);
    g.scale.set(s, s, 1);
    g.updateMatrixWorld(true);
  });
  discMaterial.uniforms.uChurn.value = lam;
}
