// Two small moving things: carp streamers over the rice terraces and mandarin ducks on the mill stream.
// Both are pure functions of world time.
import * as THREE from 'three';
import { CB, WOOD } from './lib.js';

const WIND = new THREE.Vector3(0.94, 0, -0.34).normalize();
const SIDE = new THREE.Vector3(-WIND.z, 0, WIND.x);

/** A tall pole flying a family of carp and a five-colour streamer, at (x, z). */
export function carpStreamers(lib, ctx, x, z, height = 11) {
  const y = lib.ground(x, z);
  const { mat, geo } = lib;
  const F = lib.frame(x, y, z, 0);
  F.rod([0, -0.4, 0], [0, height, 0], 0.13, mat.wood, { color: WOOD.light, top: 0.07, sides: 7 });
  F.add(geo.sphere(0.2, 10, 8), mat.gold, { y: height + 0.12 });
  for (const s of [-1, 1]) F.rod([s * 0.5, -0.3, 0.2], [0, 1.6, 0], 0.07, mat.wood, { color: WOOD.old, sides: 5 });
  F.claim(0, 0, 2, 2, 0, 'prop');

  const pos = [], col = [], idx = [];
  const moving = []; // functions that write their vertices for a time t
  const vert = (c) => { pos.push(0, 0, 0); col.push(c[0], c[1], c[2]); return pos.length / 3 - 1; };
  const quad = (a, b, c, d) => idx.push(a, b, c, a, c, d);
  const p = new THREE.Vector3(), c = new THREE.Vector3();
  const set = (i, v) => { pos[i * 3] = v.x; pos[i * 3 + 1] = v.y; pos[i * 3 + 2] = v.z; };
  const RINGS = 15, SIDES = 12;

  function carp(mouthY, len, rad, body, scale, belly, phase) {
    /** centre of the fish a fraction k of the way down its body */
    const spine = (out, k, t) => out.set(0.16 * WIND.x, mouthY - rad, 0.16 * WIND.z)
      .addScaledVector(WIND, k * len)
      .addScaledVector(SIDE, Math.sin(k * 7.4 - t * 4.3 + phase * 1.7) * 0.075 * len * k)
      .setY(mouthY - rad - k * k * len * 0.17 + Math.sin(k * 6.1 - t * 5.2 + phase) * 0.085 * len * k);
    const girth = (k) => rad * (k < 0.16 ? 0.8 + k * 1.3 : 1.008 - Math.pow((k - 0.16) / 0.84, 1.5) * 0.66);
    const around = (out, k, a, t, out2 = 1) => {
      spine(out, k, t);
      const r = girth(k) * out2;
      return out.addScaledVector(SIDE, Math.cos(a) * r * 0.66).setY(out.y + Math.sin(a) * r);
    };
    const base = pos.length / 3;
    for (let i = 0; i < RINGS; i++) {
      for (let s = 0; s <= SIDES; s++) {
        const k = i / (RINGS - 1), a = (s / SIDES) * Math.PI * 2;
        let tone = (i + s) % 2 ? body : scale;
        if (Math.sin(a) < -0.4 && i > 2) tone = belly;
        if (i === 0 || i === 3) tone = [0.92, 0.88, 0.76];
        vert(tone);
      }
    }
    for (let i = 0; i + 1 < RINGS; i++) for (let s = 0; s < SIDES; s++) {
      const q = base + i * (SIDES + 1) + s;
      quad(q, q + SIDES + 1, q + SIDES + 2, q + 1);
    }
    // forked tail
    const tail = [vert(body), vert(body), vert(scale), vert(body), vert(scale)];
    idx.push(tail[0], tail[1], tail[2], tail[0], tail[3], tail[4], tail[0], tail[2], tail[4]);
    // eyes: white discs with black pupils, one each side
    const eyes = [];
    for (const side of [0, Math.PI]) {
      for (const [r, tone, lift] of [[0.27, [0.95, 0.93, 0.86], 1.05], [0.13, [0.01, 0.01, 0.015], 1.1]]) {
        const hub = vert(tone), ring = Array.from({ length: 8 }, () => vert(tone));
        for (let j = 0; j < 8; j++) idx.push(hub, ring[j], ring[(j + 1) % 8]);
        eyes.push({ side, r, lift, hub, ring });
      }
    }
    moving.push((t) => {
      for (let i = 0; i < RINGS; i++) for (let s = 0; s <= SIDES; s++) set(base + i * (SIDES + 1) + s, around(p, i / (RINGS - 1), (s / SIDES) * Math.PI * 2, t));
      set(tail[0], spine(p, 0.985, t));
      for (const [j, up, reach] of [[1, 1.25, 1.2], [2, 0.3, 1.1], [3, -1.25, 1.2], [4, -0.3, 1.1]]) {
        spine(p, reach, t); p.y += up * rad * 0.75; set(tail[j], p);
      }
      for (const e of eyes) {
        const k = 0.13, a = e.side + (e.side ? -0.34 : 0.34);
        around(c, k, a, t, e.lift); set(e.hub, c);
        for (let j = 0; j < 8; j++) {
          const w = (j / 8) * Math.PI * 2;
          p.copy(c).addScaledVector(WIND, Math.cos(w) * rad * e.r).setY(c.y + Math.sin(w) * rad * e.r);
          set(e.ring[j], p);
        }
      }
    });
    // the cord back to the pole
    const cord = [vert([0.05, 0.03, 0.02]), vert([0.05, 0.03, 0.02]), vert([0.05, 0.03, 0.02]), vert([0.05, 0.03, 0.02])];
    quad(...cord);
    moving.push((t) => {
      for (const [j, up, k] of [[0, 0.025, -1], [1, -0.025, -1], [2, -0.025, 0], [3, 0.025, 0]]) {
        if (k < 0) p.set(0, mouthY - rad + up, 0); else { spine(p, 0, t); p.y += up; }
        set(cord[j], p);
      }
    });
  }
  carp(height - 1.25, 4.7, 0.56, [0.012, 0.014, 0.024], [0.07, 0.075, 0.11], [0.72, 0.52, 0.16], 0);
  carp(height - 2.65, 3.9, 0.47, [0.75, 0.035, 0.015], [0.98, 0.2, 0.04], [0.92, 0.84, 0.66], 2.1);
  carp(height - 3.85, 3.1, 0.38, [0.015, 0.1, 0.46], [0.06, 0.32, 0.72], [0.88, 0.86, 0.76], 4.2);

  // fukinagashi: five ribbons from a hoop at the head of the pole
  [[0.8, 0.04, 0.015], [1.0, 0.62, 0.03], [0.92, 0.9, 0.8], [0.03, 0.1, 0.5], [0.05, 0.34, 0.14]].forEach((tone, n) => {
    const N = 12, base = pos.length / 3;
    for (let i = 0; i <= N; i++) { vert(tone); vert(tone); }
    for (let i = 0; i < N; i++) { const q = base + i * 2; quad(q, q + 2, q + 3, q + 1); }
    moving.push((t) => {
      const a = (n / 5) * Math.PI * 2;
      for (let i = 0; i <= N; i++) {
        const k = i / N;
        p.set(0, height - 0.3 + Math.sin(a) * 0.24 - k * k * 0.7, 0)
          .addScaledVector(SIDE, Math.cos(a) * 0.24 * (1 - k * 0.5) + Math.sin(k * 8 - t * 6 + n) * 0.17 * k)
          .addScaledVector(WIND, k * 3.4);
        p.y += Math.sin(k * 7 - t * 5.4 + n * 2) * 0.2 * k;
        const half = 0.085 * (1 - k * 0.45);
        p.y += half; set(base + i * 2, p);
        p.y -= half * 2; set(base + i * 2 + 1, p);
      }
    });
  });

  const g = new THREE.BufferGeometry();
  const position = new THREE.Float32BufferAttribute(new Float32Array(pos.length), 3);
  g.setAttribute('position', position);
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  g.setIndex(idx);
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, height - 2.5, 0).addScaledVector(WIND, 2.5), 8);
  const material = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.62, side: THREE.DoubleSide });
  material.name = 'village-koinobori';
  material.onBeforeCompile = (shader) => {
    // thin dyed cotton with the low sun behind it
    shader.fragmentShader = shader.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += diffuseColor.rgb * 0.24;');
  };
  material.customProgramCacheKey = () => 'village-koinobori';
  const mesh = new THREE.Mesh(g, material);
  mesh.name = 'village-koinobori';
  mesh.position.set(x, y, z);
  mesh.castShadow = true;
  ctx.root.add(mesh);
  const pose = (t) => {
    for (const fn of moving) fn(t);
    position.array.set(pos);
    position.needsUpdate = true;
    g.computeVertexNormals();
  };
  pose(0);
  ctx.onUpdate(pose);
}

/** One duck, about 45 cm, facing +z with its waterline at y = 0. */
function duckGeometry(drake) {
  const b = new CB();
  const blob = (cx, cy, cz, rx, ry, rz, tone) => {
    const lat = [-1.57, -0.8, -0.15, 0.55, 1.1, 1.57], seg = 9;
    b.grid(lat.map((q) => Array.from({ length: seg + 1 }, (_, i) => {
      const a = (i / seg) * Math.PI * 2;
      const col = tone(q, a);
      return [cx + Math.cos(a) * Math.cos(q) * rx, cy + Math.sin(q) * ry, cz + Math.sin(a) * Math.cos(q) * rz, i / seg, q, col];
    })), true);
  };
  const back = drake ? [0.14, 0.07, 0.035] : [0.17, 0.11, 0.065];
  const flank = drake ? [0.9, 0.36, 0.035] : [0.3, 0.21, 0.13];
  const chest = drake ? [0.09, 0.02, 0.16] : [0.34, 0.26, 0.18];
  blob(0, 0.04, -0.02, 0.12, 0.1, 0.21, (q, a) => (q > 0.4 ? back : Math.sin(a) > 0.55 ? chest : q < -0.5 ? [0.7, 0.66, 0.58] : flank));
  blob(0, 0.17, 0.15, 0.066, 0.064, 0.078, (q) => (drake ? (q > 0.5 ? [0.04, 0.16, 0.11] : q > -0.2 ? [0.88, 0.82, 0.68] : [0.75, 0.3, 0.03]) : q > 0.4 ? [0.14, 0.11, 0.09] : [0.3, 0.24, 0.18]));
  blob(0, 0.155, 0.238, 0.022, 0.016, 0.042, () => (drake ? [0.75, 0.05, 0.02] : [0.3, 0.2, 0.1]));
  for (const s of [-1, 1]) {
    blob(s * 0.052, 0.185, 0.19, 0.011, 0.011, 0.011, () => [0.005, 0.005, 0.005]);
    // the drake's orange sail feathers
    if (drake) {
      const a = b.vert(s * 0.07, 0.09, -0.04, 0, 0, [0.55, 0.16, 0.01]), c = b.vert(s * 0.072, 0.19, -0.13, 0, 1, [0.62, 0.24, 0.02]), d = b.vert(s * 0.065, 0.09, -0.16, 1, 0, [0.3, 0.09, 0.01]);
      b.tri(a, c, d); b.tri(a, d, c);
    }
  }
  const a = b.vert(-0.04, 0.09, -0.2, 0, 0, back), c = b.vert(0.04, 0.09, -0.2, 1, 0, back), d = b.vert(0, 0.15, -0.3, 0.5, 1, back);
  b.tri(a, c, d); b.tri(a, d, c);
  return b.build();
}

/** Pairs of mandarin ducks dabbling where the stream runs past the mill. spots: [[x, z, yaw]]. */
export function ducks(lib, ctx, spots, level) {
  const material = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.7 });
  material.name = 'village-duck';
  const flocks = [true, false].map((drake) => {
    const list = spots.filter((_, i) => (i % 2 === 0) === drake);
    const mesh = new THREE.InstancedMesh(duckGeometry(drake), material, list.length);
    mesh.name = 'village-ducks';
    mesh.castShadow = true;
    mesh.frustumCulled = false;
    ctx.root.add(mesh);
    return { mesh, list };
  });
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), p = new THREE.Vector3(), s = new THREE.Vector3(1.15, 1.15, 1.15);
  const pose = (t) => {
    for (const { mesh, list } of flocks) {
      list.forEach(([x, z, yaw], i) => {
        const ph = x * 3.1 + z * 1.7;
        const px = x + Math.sin(t * 0.33 + ph) * 0.22, pz = z + Math.sin(t * 0.21 + ph * 2) * 0.55;
        // nose down now and then to feed
        const dip = Math.max(0, Math.sin(t * 0.47 + ph * 1.3) - 0.82) * 4.5;
        e.set(dip + Math.sin(t * 2.3 + ph) * 0.03, yaw + Math.sin(t * 0.27 + ph) * 0.6, Math.sin(t * 1.9 + ph) * 0.04, 'YXZ');
        mesh.setMatrixAt(i, m.compose(p.set(px, level(pz) + 0.005 + Math.sin(t * 2.1 + ph) * 0.012, pz), q.setFromEuler(e), s));
      });
      mesh.instanceMatrix.needsUpdate = true;
    }
  };
  pose(0);
  ctx.onUpdate(pose);
}
