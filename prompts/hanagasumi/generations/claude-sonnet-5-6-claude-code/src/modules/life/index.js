// LIFE module: the people and animals of the island. Every pose is a pure function of the world clock.
import * as THREE from 'three';
import { createRig } from './rig.js';
import { createProps } from './props.js';
import { createCast } from './cast.js';
import { buildBody, buildHead, buildHat } from './human.js';
import { buildAnimals, solveBeast } from './animals.js';
import { makePose, resetPose, solveHuman } from './solve.js';
import { ACTS } from './acts.js';
import { createHero } from './hero.js';
import { trs, mul, mat } from './math.js';

const MAX_ACTORS = 1000;
/** Full-detail figures within this distance of the camera (scaled for long lenses). */
const NEAR = 17;
const PROP_RANGE = 460;
/** Inside this the opening-shot fisher is drawn by hero.js. */
const HERO_RANGE = 16;

/** For each probe, the height of the highest surface 0.25 to 1.25 m above it (or null): one pass over the static meshes. */
function surfacesUnder(scene, probes) {
  const best = probes.map(() => null), v = new THREE.Vector3(), box = new THREE.Box3();
  scene.updateMatrixWorld(true);
  scene.traverse((o) => {
    if (!o.isMesh || o.isInstancedMesh || o.geometry.isInstancedBufferGeometry) return;
    const g = o.geometry, pos = g.attributes.position;
    if (!pos) return;
    if (!g.boundingBox) g.computeBoundingBox();
    box.copy(g.boundingBox).applyMatrix4(o.matrixWorld);
    const near = probes.map((_, i) => i).filter((i) => probes[i].x >= box.min.x && probes[i].x <= box.max.x && probes[i].z >= box.min.z && probes[i].z <= box.max.z);
    if (!near.length) return;
    const P = new Float32Array(pos.count * 3);
    for (let i = 0; i < pos.count; i++) v.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld).toArray(P, i * 3);
    const index = g.index ? g.index.array : null, n = index ? index.length : pos.count;
    for (let t = 0; t < n; t += 3) {
      const a = (index ? index[t] : t) * 3, b = (index ? index[t + 1] : t + 1) * 3, c = (index ? index[t + 2] : t + 2) * 3;
      const x0 = Math.min(P[a], P[b], P[c]), x1 = Math.max(P[a], P[b], P[c]), z0 = Math.min(P[a + 2], P[b + 2], P[c + 2]), z1 = Math.max(P[a + 2], P[b + 2], P[c + 2]);
      for (const i of near) {
        const q = probes[i];
        if (q.x < x0 || q.x > x1 || q.z < z0 || q.z > z1) continue;
        const d = (P[b + 2] - P[c + 2]) * (P[a] - P[c]) + (P[c] - P[b]) * (P[a + 2] - P[c + 2]);
        if (Math.abs(d) < 1e-9) continue;
        const u = ((P[b + 2] - P[c + 2]) * (q.x - P[c]) + (P[c] - P[b]) * (q.z - P[c + 2])) / d;
        const w = ((P[c + 2] - P[a + 2]) * (q.x - P[c]) + (P[a] - P[c]) * (q.z - P[c + 2])) / d;
        if (u < 0 || w < 0 || u + w > 1) continue;
        const h = u * P[a + 1] + w * P[b + 1] + (1 - u - w) * P[c + 1] - q.y;
        if (h >= 0.25 && h <= 1.25 && (best[i] === null || h > best[i])) best[i] = h;
      }
    }
  });
  return best;
}

export default async function build(ctx) {
  const { onUpdate } = ctx;
  const { actors, statics, walkPaths } = createCast(ctx);
  if (actors.length > MAX_ACTORS) { console.warn(`[life] ${actors.length} actors, keeping ${MAX_ACTORS}`); actors.length = MAX_ACTORS; }
  actors.forEach((A, i) => { A.id = i; A.R = mat(); });

  const rig = createRig(ctx, MAX_ACTORS);
  const props = createProps(ctx);

  // one instanced draw per geometry that somebody actually wears
  const sets = new Map();
  const count = new Map();
  const need = (key) => count.set(key, (count.get(key) || 0) + 1);
  for (const A of actors) {
    if (A.kind === 'human') { need(`body:${A.body}`); need(`head:${A.head}`); if (A.hat) need(`hat:${A.hat}`); }
    else need(`beast:${A.geo}`);
  }
  const animals = buildAnimals();
  for (const [key, n] of count) {
    const [kind, name] = key.split(':');
    const lods = [0, 1].map((lod) => {
      const geometry = kind === 'body' ? buildBody(name, lod) : kind === 'head' ? buildHead(name, lod) : kind === 'hat' ? buildHat(name, lod) : animals[name][lod].geo;
      const shadows = !(kind === 'beast' && ['butterfly', 'koi', 'sparrow', 'gull'].includes(name));
      return rig.set(geometry, `${key}:${lod}`, n, { cast: shadows });
    });
    if (name === 'butterfly') lods[1] = lods[0];
    sets.set(key, lods);
  }
  for (const A of actors) {
    rig.setPalette(A.id, A.colors, A.meta);
    if (A.kind === 'human') {
      A.bodySet = sets.get(`body:${A.body}`);
      A.headSet = sets.get(`head:${A.head}`);
      A.hatSet = A.hat ? sets.get(`hat:${A.hat}`) : null;
      A.actFn = ACTS[A.act];
    } else {
      A.bodySet = sets.get(`beast:${A.geo}`);
      A.J = animals[A.geo][0].J;
    }
  }
  const heroActor = actors.find((A) => A.hero);
  const hero = heroActor ? createHero(ctx, heroActor) : null;
  const unique = [...new Set([...sets.values()].flat())];
  const parents = [...new Set(actors.map((A) => A.parent).filter(Boolean))];
  const parentM = new Map(parents.map((p) => [p, mat()]));

  // boats with a sculling oar built by the water module: rowers hold that one
  let oarMesh = null;
  ctx.scene.traverse((o) => { if (!oarMesh && o.isInstancedMesh && o.name.startsWith('water:oar')) oarMesh = o; });
  const oarM = new THREE.Matrix4(), grip = new THREE.Vector3(), inv = new THREE.Matrix4(), rowers = actors.filter((A) => A.act === 'row' && A.parent && !A.seated);
  /** Stand each rower at the handle of the oar nearest to the spot (once, at the first frame). */
  function takeOars(t) {
    for (const A of rowers) {
      A.parent.updateWorldMatrix(true, false);
      const at = new THREE.Vector3(A.local.x, A.local.y, A.local.z).applyMatrix4(A.parent.matrixWorld);
      let best = 3, index = -1;
      for (let i = 0; i < oarMesh.count; i++) {
        oarMesh.getMatrixAt(i, oarM);
        const d = Math.hypot(oarM.elements[12] - at.x, oarM.elements[14] - at.z);
        if (d < best) { best = d; index = i; }
      }
      if (index < 0) continue;
      oarMesh.getMatrixAt(index, oarM);
      grip.set(0.13, 0.54, 1.035).applyMatrix4(oarM).applyMatrix4(inv.copy(A.parent.matrixWorld).invert());
      A.local = { x: grip.x, y: A.local.y, z: grip.z + 0.4, yaw: Math.PI };
      A.oarIndex = index; A.oarL = [0, 0, 0]; A.oarR = [0, 0, 0];
    }
  }
  /** The two grips on the oar handle, in the rower's own space. */
  function holdOar(A) {
    oarMesh.getMatrixAt(A.oarIndex, oarM);
    const R = A.R, s2 = R[0] * R[0] + R[4] * R[4] + R[8] * R[8];
    for (const [out, x] of [[A.oarR, 0.2], [A.oarL, 0.06]]) {
      grip.set(x, 0.54, 1.035).applyMatrix4(oarM);
      const vx = grip.x - R[3], vy = grip.y - R[7], vz = grip.z - R[11];
      out[0] = (R[0] * vx + R[4] * vy + R[8] * vz) / s2;
      out[1] = (R[1] * vx + R[5] * vy + R[9] * vz) / s2;
      out[2] = (R[2] * vx + R[6] * vy + R[10] * vz) / s2;
    }
    // facing the stern, the figure's left is the far end of the handle
    if (A.oarL[0] < A.oarR[0]) for (let i = 0; i < 3; i++) { const v = A.oarL[i]; A.oarL[i] = A.oarR[i]; A.oarR[i] = v; }
  }
  let oarsTaken = !oarMesh;

  // district yards often come with a beam or chopping block: work at its height instead of bringing a bench
  const yards = actors.filter((A) => A.act === 'woodwork' && !A.parent);
  const tops = surfacesUnder(ctx.scene, yards.map((A) => ({ x: A.x + Math.sin(A.yaw) * 0.6, y: A.y, z: A.z + Math.cos(A.yaw) * 0.6 })));
  yards.forEach((A, i) => {
    if (tops[i] === null) return;
    A.hasBench = true;
    A.lift = Math.max(-0.22, Math.min(0.22, tops[i] - (A.hammer ? 0.67 : 0.62)));
  });

  const pose = makePose();
  const frustum = new THREE.Frustum(), pv = new THREE.Matrix4(), sphere = new THREE.Sphere(), local = mat();
  const stats = { actors: actors.length, people: actors.filter((A) => A.kind === 'human').length, walkPaths, drawn: 0, near: 0, acts: {} };
  for (const A of actors) { const k = A.kind === 'human' ? A.act : A.geo; stats.acts[k] = (stats.acts[k] || 0) + 1; }
  console.log(`[life] ${stats.people} people, ${stats.actors - stats.people} animals, ${walkPaths} walking paths ${JSON.stringify(stats.acts)}`);

  onUpdate((t, camera) => {
    pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    frustum.setFromProjectionMatrix(pv);
    const lens = Math.tan((camera.fov * Math.PI) / 360) / Math.tan(Math.PI / 8);
    const nearLimit = NEAR * (ctx.quality === 'ultra' ? 1.5 : ctx.quality === 'medium' ? 0.7 : 1);
    const cam = camera.position;

    for (const p of parents) {
      p.updateWorldMatrix(true, false);
      const e = p.matrixWorld.elements, m = parentM.get(p);
      m[0] = e[0]; m[1] = e[4]; m[2] = e[8]; m[3] = e[12];
      m[4] = e[1]; m[5] = e[5]; m[6] = e[9]; m[7] = e[13];
      m[8] = e[2]; m[9] = e[6]; m[10] = e[10]; m[11] = e[14];
    }
    if (!oarsTaken) { takeOars(t); oarsTaken = true; }
    for (const s of unique) s.begin();
    props.begin();
    let drawn = 0, near = 0, closeUp = false;

    for (const s of statics) {
      sphere.center.set(s.x, s.y + 0.3, s.z); sphere.radius = s.radius;
      if (cam.distanceTo(sphere.center) * lens > 260 || !frustum.intersectsSphere(sphere)) continue;
      props.at(s.name, s.x, s.y, s.z, s.yaw, s.pitch || 0, s.roll || 0, s.sx ?? 1, s.sy ?? 1, s.sz ?? 1, s.color);
    }

    for (const A of actors) {
      if (A.mover) A.mover(A, t);
      if (A.parent) {
        trs(local, A.local.x, A.local.y, A.local.z, A.local.yaw, 0, 0, A.scale);
        mul(parentM.get(A.parent), local, A.R);
        A.x = A.R[3]; A.y = A.R[7]; A.z = A.R[11];
        A.yaw = Math.atan2(A.R[2], A.R[10]);
      }
      sphere.center.set(A.x, A.y + 1, A.z); sphere.radius = A.radius + 2.5;   // margin keeps long shadows
      if (!frustum.intersectsSphere(sphere)) continue;
      const d = cam.distanceTo(sphere.center) * lens;
      if (A.small && d > 70) continue;
      if (!A.parent) trs(A.R, A.x, A.y, A.z, A.yaw, A.pitch || 0, A.roll || 0, A.scale);
      drawn++;
      const lod = d < nearLimit * (A.detail || 1) ? 0 : 1;
      if (!lod) near++;
      if (A === heroActor && d < HERO_RANGE) {
        resetPose(pose);
        hero.pose(A, t, pose);
        solveHuman(A, pose, rig);
        hero.build(t, camera, props);
        closeUp = true;
      } else if (A.kind === 'human') {
        if (A.oarL) holdOar(A);
        resetPose(pose);
        A.actFn.pose(A, t, pose);
        const S = solveHuman(A, pose, rig);
        if (A.actFn.props && d < PROP_RANGE) A.actFn.props(A, t, S, props);
        A.bodySet[lod].add(A.id);
        A.headSet[lod].add(A.id);
        if (A.hatSet) A.hatSet[lod].add(A.id);
      } else {
        solveBeast(A, t, A.J, rig);
        A.bodySet[lod].add(A.id);
      }
    }
    hero?.show(closeUp);
    for (const s of unique) s.end();
    props.end();
    rig.commit();
    stats.drawn = drawn; stats.near = near;
  });

  window.__life = { stats, actors };
}
