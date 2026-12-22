// What floats and sits on the water: petal rafts, lily pads and lilies, the koi pond's stones,
// stepping stones, floating lanterns, fishing floats and the places people fish from along the banks.
import * as THREE from 'three';
import { RIPPLES } from './surface.js';
import { mergeByMaterial } from './util.js';

const TAU = Math.PI * 2;
const lerp = (a, b, t) => a + (b - a) * t;

// ---------- petals ----------
function petalGeometry() {
  // stem end, left, left tip, notch, right tip, right: cupped, notched like a cherry petal
  const pos = [0, 0.01, -0.5, -0.38, 0.11, 0.08, -0.16, 0.13, 0.5, 0, 0.04, 0.32, 0.16, 0.13, 0.5, 0.38, 0.11, 0.08];
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex([0, 1, 3, 1, 2, 3, 0, 3, 5, 3, 4, 5]);
  g.computeVertexNormals();
  return g;
}

function petalMesh(ctx, list, name) {
  const base = petalGeometry();
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', base.attributes.position);
  g.setAttribute('normal', base.attributes.normal);
  g.setIndex(base.index);
  const at = new Float32Array(list.length * 4), move = new Float32Array(list.length * 4), size = new Float32Array(list.length), color = new Float32Array(list.length * 3);
  const box = new THREE.Box3();
  const v = new THREE.Vector3();
  list.forEach((p, i) => {
    at.set([p.x, p.y, p.z, p.yaw], i * 4);
    move.set([p.dx || 0, p.dz || 0, p.rate || 0, p.phase], i * 4);
    size[i] = p.size;
    color.set(p.color, i * 3);
    box.expandByPoint(v.set(p.x, p.y, p.z));
    box.expandByPoint(v.set(p.x + (p.dx || 0), p.y, p.z + (p.dz || 0)));
  });
  g.setAttribute('aAt', new THREE.InstancedBufferAttribute(at, 4));
  g.setAttribute('aMove', new THREE.InstancedBufferAttribute(move, 4));
  g.setAttribute('aSize', new THREE.InstancedBufferAttribute(size, 1));
  g.setAttribute('color', new THREE.InstancedBufferAttribute(color, 3));
  g.instanceCount = list.length;
  g.boundingSphere = box.getBoundingSphere(new THREE.Sphere());
  g.boundingSphere.radius += 2;
  const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.62, side: THREE.DoubleSide, envMapIntensity: 1.6 });
  m.name = 'petal';
  m.onBeforeCompile = (shader) => {
    shader.uniforms.uTime = ctx.uniforms.uTime;
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nattribute vec4 aAt; attribute vec4 aMove; attribute float aSize; uniform float uTime;')
      .replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n{ float c=cos(aAt.w), s=sin(aAt.w); objectNormal = vec3(c*objectNormal.x + s*objectNormal.z, objectNormal.y, -s*objectNormal.x + c*objectNormal.z); }')
      .replace('#include <begin_vertex>', `vec3 transformed;
{ float c=cos(aAt.w), s=sin(aAt.w); vec3 lp=position*aSize;
  float f = aMove.z > 0.0 ? fract(aMove.w + uTime*aMove.z) : 0.0;
  float grow = aMove.z > 0.0 ? smoothstep(0.0,0.04,f)*(1.0-smoothstep(0.96,1.0,f)) : 1.0;
  float far = smoothstep(35.0, 160.0, distance(cameraPosition, vec3(aAt.x, aAt.y, aAt.z)));
  grow *= mix(1.0, step(aMove.w, 0.55)*1.9, far);
  vec2 drift = aMove.xy*f + vec2(sin(uTime*0.23 + aMove.w*40.0), cos(uTime*0.19 + aMove.w*71.0))*0.11 + vec2(sin(uTime*0.071 + aAt.x*0.13 + aAt.z*0.21), cos(uTime*0.063 + aAt.x*0.17))*0.32*step(aMove.z, 0.0);
  transformed = vec3(c*lp.x + s*lp.z, lp.y, -s*lp.x + c*lp.z)*grow + vec3(aAt.x + drift.x, aAt.y, aAt.z + drift.y);
}`);
  };
  m.customProgramCacheKey = () => 'sakura-water-petal';
  ctx.kit.translucent(m, 0.5);
  const mesh = new THREE.Mesh(g, m);
  mesh.name = name;
  mesh.receiveShadow = true;
  mesh.userData.farShadow = false;
  mesh.userData.reflect = true;
  ctx.root.add(mesh);
  return mesh;
}

function petals(ctx) {
  const { layout } = ctx;
  const r = ctx.rng('petals');
  const colour = () => {
    const k = r();
    return k < 0.45 ? [0.86, 0.5, 0.58] : k < 0.8 ? [0.94, 0.66, 0.7] : k < 0.93 ? [0.9, 0.79, 0.8] : [0.72, 0.27, 0.42];
  };
  const petal = (x, y, z, extra = {}) => ({ x, y: y + r.float(0, 0.004), z, yaw: r.float(0, TAU), size: r.float(0.065, 0.11), color: colour(), phase: r(), ...extra });

  const lake = [];
  const inLake = (x, z) => layout.pointInPolygon(x, z, layout.lake.polygon) && x < 5.6;
  // rafts: long wind-drawn drifts made of clumps
  const rafts = [
    [-68.5, 95.6, 5.5, 1.4, 0.5, 620], [-71.5, 89.5, 3.2, 1.0, 1.2, 260], [-61, 83, 7, 1.8, 0.2, 520], [-75, 80, 10, 2.2, 0.9, 500], [-55, 101, 9, 2.0, -0.4, 420],
    [-3, 79, 3, 7, 0.1, 650], [-2, 113, 3.5, 6, -0.2, 420], [-7, 57, 4, 5, 0.5, 420], [-138, 80, 5, 12, 0.3, 700], [-132, 121, 9, 4, -0.7, 560],
    [-144, 52, 4, 9, -0.2, 500], [-101, 19, 13, 3, -0.2, 520], [-58, 21, 11, 3, 0.2, 480], [-66, 138, 14, 3, -0.1, 560], [-101, 134, 9, 3, 0.35, 420], [-31, 44, 7, 3, 0.8, 380], [-92, 63, 12, 2.4, 0.7, 380],
  ];
  for (const [cx, cz, rx, rz, a, count] of rafts) {
    const c = Math.cos(a), s = Math.sin(a);
    const clumps = Array.from({ length: 14 }, () => [r.gauss() * 0.5 * rx, r.gauss() * 0.5 * rz, r.float(0.2, 0.9)]);
    for (let i = 0; i < count * 0.62; i++) {
      const loose = r.chance(0.22);
      const k = r.pick(clumps);
      const lx = loose ? r.gauss() * rx * 0.75 : k[0] + r.gauss() * k[2] * 0.45;
      const lz = loose ? r.gauss() * rz * 0.9 : k[1] + r.gauss() * k[2] * 0.28;
      const x = cx + lx * c - lz * s, z = cz + lx * s + lz * c;
      if (inLake(x, z)) lake.push(petal(x, 0.014, z));
    }
  }
  for (let i = 0; i < 1000; i++) {
    const x = r.float(-158, 5), z = r.float(9, 149);
    if (inLake(x, z)) lake.push(petal(x, 0.014, z));
  }
  petalMesh(ctx, lake, 'water:petals-lake');

  // canals and streams carry them along
  const streams = [];
  const along = (pts, levelOf, widthOf, per, speed, lift) => {
    for (let i = 0; i + 1 < pts.length; i++) {
      const a = pts[i], b = pts[i + 1];
      const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (len < 0.5 || layout.rimDistance(a[0], a[1]) < 1.5 || layout.rimDistance(b[0], b[1]) < 1.5 || inLake(a[0], a[1])) continue;
      const tx = (b[0] - a[0]) / len, tz = (b[1] - a[1]) / len;
      const half = widthOf(i) / 2 - 0.15;
      const reach = Math.max(len * 2.4, 6);
      for (let k = 0; k < per * len; k++) {
        const s = r.float(0, 1), side = r.sign();
        const o = r.chance(0.6) ? side * half * (1 - Math.abs(r.gauss()) * 0.16) : r.float(-half, half);
        // travel one segment and a bit, fading out so the hand-over never shows
        streams.push(petal(a[0] + tx * len * s - tz * o - tx * reach * 0.3, levelOf(i) + lift, a[1] + tz * len * s + tx * o - tz * reach * 0.3, { dx: tx * reach * 0.6, dz: tz * reach * 0.6, rate: speed / (reach * 0.6) }));
      }
    }
  };
  for (const c of layout.canals) along(c.pts, () => c.level, () => c.width, 3.8, 0.45, 0.014);
  for (const rv of layout.rivers) {
    for (let i = 0; i + 1 < rv.pts.length; i++) {
      const a = rv.pts[i], b = rv.pts[i + 1];
      const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (Math.abs(a[2] - b[2]) / len > 0.06 || a[2] > 10) continue;
      along([a, b], () => Math.min(a[2], b[2]), () => a[3], 1.8, 0.9, 0.03);
    }
  }
  for (const p of layout.ponds) for (let i = 0; i < 340; i++) {
    const edge = r.chance(0.55), rr = edge ? p.r * r.float(0.7, 0.93) : p.r * Math.sqrt(r()) * 0.9, a = edge ? r.float(2.2, 4.4) + r.gauss() * 0.3 : r.float(0, TAU);
    streams.push({ ...petal(p.x + Math.cos(a) * rr, p.level + 0.01, p.z + Math.sin(a) * rr), size: r.float(0.045, 0.07) });
  }
  petalMesh(ctx, streams, 'water:petals-streams');
}

// ---------- lily pads and water lilies ----------
function padGeometry() {
  const SEG = 12, pos = [0, 0, 0], col = [0.19, 0.34, 0.085], idx = [];
  for (const [ring, rr, y] of [[1, 0.78, 0.004], [2, 1, 0.045]]) for (let i = 0; i <= SEG; i++) {
    const a = 0.22 + (i / SEG) * (TAU - 0.44);
    pos.push(Math.cos(a) * rr, ring === 2 ? y + Math.sin(a * 3) * 0.02 : y, Math.sin(a) * rr);
    const vein = i % 2 ? 0.05 : 0;
    if (ring === 1) col.push(0.11 + vein, 0.23 + vein, 0.05 + vein * 0.4); else col.push(0.24, 0.27, 0.07);
  }
  for (let i = 0; i < SEG; i++) {
    const a = 1 + i, b = a + 1, c = a + SEG + 2, d = a + SEG + 1;
    idx.push(0, b, a, a, c, d, a, b, c);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

function lilyGeometry() {
  const pos = [], col = [], idx = [];
  const petal = (a, len, lift, w, tip, root) => {
    const c = Math.cos(a), s = Math.sin(a), base = pos.length / 3;
    const pt = (l, side, y, k) => { pos.push(c * l - s * side, y, s * l + c * side); col.push(lerp(root[0], tip[0], k), lerp(root[1], tip[1], k), lerp(root[2], tip[2], k)); };
    pt(0.08, 0, 0.02, 0); pt(len * 0.55, -w, lift * 0.45, 0.45); pt(len, 0, lift, 1); pt(len * 0.55, w, lift * 0.45, 0.45); pt(len * 0.55, 0, lift * 0.3, 0.4);
    idx.push(base, base + 4, base + 1, base, base + 3, base + 4, base + 1, base + 4, base + 2, base + 4, base + 3, base + 2);
  };
  for (let i = 0; i < 9; i++) petal((i / 9) * TAU, 1, 0.3, 0.24, [0.98, 0.94, 0.92], [0.93, 0.62, 0.7]);
  for (let i = 0; i < 7; i++) petal((i / 7) * TAU + 0.3, 0.72, 0.55, 0.19, [0.99, 0.88, 0.9], [0.9, 0.5, 0.62]);
  for (let i = 0; i < 6; i++) petal((i / 6) * TAU, 0.34, 0.42, 0.07, [1.0, 0.72, 0.12], [0.9, 0.55, 0.05]);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

function lilies(ctx) {
  const { kit, layout, root } = ctx;
  const r = ctx.rng('lilies');
  const pads = [], blooms = [];
  const cluster = (cx, cz, rad, count, y, inside, flowers) => {
    for (let i = 0, made = 0; i < count * 3 && made < count; i++) {
      const x = cx + r.gauss() * rad * 0.5, z = cz + r.gauss() * rad * 0.5, s = r.float(0.13, 0.4);
      if (!inside(x, z) || pads.some((p) => Math.hypot(p.x - x, p.z - z) < (p.scale + s) * 0.82)) continue;
      const k = r.float(0.75, 1.25);
      pads.push({ x, y: y + r.float(0, 0.006), z, yaw: r.float(0, TAU), scale: s, color: r.chance(0.08) ? [1.9, 1.15, 0.55] : [k, k, k * 0.95] });
      made++;
      if (made <= flowers) blooms.push({ x: x + s * 0.5, y: y + 0.02, z: z + s * 0.4, yaw: r.float(0, TAU), scale: r.float(0.11, 0.17) });
    }
  };
  const inLake = (x, z) => layout.pointInPolygon(x, z, layout.lake.polygon) && layout.heightAt(x, z) < -0.25;
  for (const [x, z, rad, n, f] of [[-137, 29, 8, 110, 12], [-150, 76, 6, 70, 7], [-139, 110, 7, 90, 10], [-25, 132, 7, 70, 8], [-48, 23, 7, 60, 6], [-105, 139, 7, 60, 6], [-70.8, 99.4, 1.7, 17, 3], [-63.2, 87.2, 1.3, 9, 2], [-13, 38, 5, 40, 4]]) cluster(x, z, rad, Math.round(n * 0.75), 0.022, inLake, f);
  for (const p of layout.ponds) {
    const inside = (x, z) => Math.hypot(x - p.x, z - p.z) < p.r - 0.7;
    cluster(p.x - 4.5, p.z + 3, 3, 26, p.level + 0.018, inside, 5);
    cluster(p.x + 5, p.z - 3.5, 2.4, 16, p.level + 0.018, inside, 3);
  }
  const padMat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.4, side: THREE.DoubleSide, envMapIntensity: 1.3 });
  padMat.name = 'lilypad';
  Object.assign(padMat, { polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -4 });
  const bloomMat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.6, side: THREE.DoubleSide, emissive: 0x2a1418 });
  bloomMat.name = 'lily';
  kit.translucent(bloomMat, 0.6);
  const place = (geometry, material, list, name) => {
    const mesh = new THREE.InstancedMesh(geometry, material, list.length);
    const d = new THREE.Object3D(), c = new THREE.Color();
    list.forEach((p, i) => {
      d.position.set(p.x, p.y, p.z);
      d.rotation.set(0, p.yaw, 0);
      d.scale.setScalar(p.scale);
      d.updateMatrix();
      mesh.setMatrixAt(i, d.matrix);
      if (p.color) mesh.setColorAt(i, c.setRGB(...p.color));
    });
    mesh.name = name;
    mesh.receiveShadow = true;
    mesh.userData.farShadow = false;
    mesh.computeBoundingSphere();
    root.add(mesh);
  };
  place(padGeometry(), padMat, pads, 'water:lilypads');
  place(lilyGeometry(), bloomMat, blooms, 'water:lilies');
}

// ---------- koi pond stonework and stepping stones ----------
function stones(ctx, falls) {
  const { kit, layout, root } = ctx;
  const { geo, mat } = kit;
  const r = ctx.rng('stones');
  const rocks = [];
  const batch = new kit.Batch({ name: 'water:stonework', cellSize: 600 });
  /** A flat, rounded, irregular stepping stone with its top at y. */
  const step = (x, y, z, rad) => {
    const n = 11, pts = Array.from({ length: n }, (_, i) => { const a = (i / n) * TAU, k = rad * r.float(0.84, 1.14); return [x + Math.cos(a) * k, z + Math.sin(a) * k]; });
    batch.add(geo.prism(pts, y - 0.62, y - 0.035), mat.stone, { color: [0.82, 0.8, 0.78] });
    batch.add(geo.prism(pts.map((p) => [lerp(x, p[0], 0.9), lerp(z, p[1], 0.9)]), y - 0.04, y), mat.stone, { color: [1.12, 1.08, 1.0] });
  };
  for (const p of layout.ponds) {
    for (let a = 0; a < TAU; a += r.float(0.085, 0.15)) {
      const beach = a > 0.9 && a < 1.7;
      const s = beach ? r.float(0.12, 0.28) : r.float(0.42, 0.95);
      const rr = p.r + r.float(0.05, 0.55) + (beach ? -0.3 : 0);
      rocks.push({ x: p.x + Math.cos(a) * rr, y: p.level - 0.18 + s * 0.12, z: p.z + Math.sin(a) * rr, yaw: r.float(0, TAU), scale: s, color: [0.95, 0.93, 0.9] });
      if (r.chance(0.3)) rocks.push({ x: p.x + Math.cos(a) * (rr + s * 0.9), y: p.level + 0.02, z: p.z + Math.sin(a) * (rr + s * 0.9), yaw: r.float(0, TAU), scale: s * 0.55, color: [0.8, 0.85, 0.75] });
    }
    // stepping stones across the pond
    for (let i = 0; i <= 11; i++) {
      const k = i / 11;
      step(p.x + lerp(-9.3, 9.0, k), p.level + 0.13, p.z + lerp(2.2, 4.4, k) + Math.sin(k * 7) * 1.15, r.float(0.5, 0.68));
    }
    // a little rock island with a snow-viewing lantern
    const ix = p.x + 1.2, iz = p.z - 2.6, y = p.level;
    for (const [dx, dz, s, dy] of [[0, 0, 1.25, -0.25], [1.05, 0.35, 0.7, -0.15], [-0.9, -0.45, 0.6, -0.12], [0.2, -1.0, 0.45, -0.05]]) rocks.push({ x: ix + dx, y: y + dy, z: iz + dz, yaw: r.float(0, TAU), scale: s, color: [0.85, 0.86, 0.8] });
    const base = y + 0.66;
    for (let i = 0; i < 4; i++) { const a = (i / 4) * TAU + 0.6; batch.add(geo.tube([[ix + Math.cos(a) * 0.34, base, iz + Math.sin(a) * 0.34], [ix + Math.cos(a) * 0.16, base + 0.34, iz + Math.sin(a) * 0.16]], 0.055, 0.055, 5), mat.stone); }
    batch.add(geo.cylinder(0.3, 0.24, 0.09, 6), mat.stone, { x: ix, y: base + 0.34, z: iz });
    batch.add(geo.cylinder(0.19, 0.19, 0.25, 6), mat.lanternWarm, { x: ix, y: base + 0.43, z: iz, cast: false });
    for (let i = 0; i < 6; i++) { const a = (i / 6) * TAU; batch.add(geo.box(0.045, 0.26, 0.045), mat.stone, { x: ix + Math.sin(a) * 0.2, y: base + 0.43, z: iz + Math.cos(a) * 0.2 }); }
    batch.add(geo.lathe([[0.001, 0], [0.56, 0], [0.54, 0.05], [0.3, 0.17], [0.1, 0.23], [0.001, 0.24]], 6), mat.stone, { x: ix, y: base + 0.69, z: iz });
    batch.add(geo.lathe([[0.001, 0], [0.09, 0.02], [0.11, 0.09], [0.04, 0.17], [0.001, 0.19]], 8), mat.stone, { x: ix, y: base + 0.91, z: iz });
  }
  // stepping stones over the village stream and the temple stream
  for (const [x0, z0, x1, z1, y] of [[-186.9, -45.6, -180.4, -44.0, 6.33], [29.4, -87.6, 39.6, -89.4, 6.95]]) {
    const n = Math.round(Math.hypot(x1 - x0, z1 - z0) / 1.05);
    for (let i = 0; i <= n; i++) step(lerp(x0, x1, i / n) + r.float(-0.1, 0.1), y + r.float(-0.02, 0.05), lerp(z0, z1, i / n) + r.float(-0.22, 0.22), r.float(0.38, 0.52));
  }
  mergeByMaterial(ctx, batch.build(root), root);
  falls.placeRocks(falls.rockGeo, rocks.map((k) => ({ x: k.x, y: k.y, z: k.z, s: k.scale, wet: k.color[0] })), 'water:pond-rocks');
}

// ---------- floating lanterns ----------
function floatingLanterns(ctx) {
  const { kit, root } = ctx;
  const { geo, mat } = kit;
  const r = ctx.rng('toro');
  const wood = kit.arch.merge([
    geo.place(geo.box(0.42, 0.06, 0.42), 0, -0.02, 0),
    ...[[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([x, z]) => geo.place(geo.box(0.022, 0.32, 0.022), x * 0.13, 0.03, z * 0.13)),
    geo.place(geo.box(0.29, 0.018, 0.022), 0, 0.33, 0.13), geo.place(geo.box(0.29, 0.018, 0.022), 0, 0.33, -0.13),
    geo.place(geo.box(0.022, 0.018, 0.29), 0.13, 0.33, 0), geo.place(geo.box(0.022, 0.018, 0.29), -0.13, 0.33, 0),
  ]);
  const paper = geo.paint(geo.place(geo.box(0.245, 0.28, 0.245), 0, 0.045, 0), 0xffe6c4);
  const items = [];
  const group = (cx, cz, rad, n) => { for (let i = 0; i < n; i++) items.push({ x: cx + r.gauss() * rad, z: cz + r.gauss() * rad, p: r.float(0, TAU), s: r.float(0.85, 1.2) }); };
  group(-29, 74, 4, 9); group(-41, 97, 5, 8); group(-52, 66, 4, 5); group(-17, 121, 4, 6); group(-61.5, 74, 3.5, 5); group(-90, 62, 6, 6); group(-33, 52, 4, 5); group(-108, 120, 6, 4);
  const meshes = [[wood, mat.wood, 'water:lantern-frames'], [paper, mat.lanternWarm, 'water:lantern-paper']].map(([g, m, name]) => {
    const mesh = new THREE.InstancedMesh(g, m, items.length);
    mesh.name = name;
    mesh.boundingSphere = new THREE.Sphere(new THREE.Vector3(-55, 0, 85), 110);
    mesh.castShadow = false;
    mesh.userData.farShadow = false;
    mesh.userData.reflect = true;
    root.add(mesh);
    return mesh;
  });
  const d = new THREE.Object3D();
  const update = (t) => {
    items.forEach((it, i) => {
      d.position.set(it.x + Math.sin(t * 0.09 + it.p) * 0.7, Math.sin(t * 1.5 + it.p * 3) * 0.014, it.z + Math.cos(t * 0.07 + it.p * 1.7) * 0.7);
      d.rotation.set(Math.sin(t * 1.1 + it.p) * 0.03, it.p + t * 0.04 * Math.sin(it.p), Math.cos(t * 0.9 + it.p) * 0.03);
      d.scale.setScalar(it.s);
      d.updateMatrix();
      for (const m of meshes) m.setMatrixAt(i, d.matrix);
    });
    for (const m of meshes) m.instanceMatrix.needsUpdate = true;
  };
  ctx.onUpdate(update);
  update(ctx.uniforms.uTime.value);
}

// ---------- fishing from the banks ----------
function bankSpots(ctx) {
  const { layout, spots, footprints } = ctx;
  const poly = layout.lake.polygon;
  [[-152, 62], [-154, 92], [-133, 132], [-76, 148], [-38, 140], [-118, 13], [-62, 17], [-18, 30]].forEach(([tx, tz], i) => {
    let q = poly[0], best = 1e9;
    for (const p of poly) { const d = Math.hypot(p[0] - tx, p[1] - tz); if (d < best) { best = d; q = p; } }
    const dx = -78 - q[0], dz = 80 - q[1], l = Math.hypot(dx, dz);
    const inx = dx / l, inz = dz / l;
    let s = 0;
    while (s < 8 && layout.heightAt(q[0] - inx * s, q[1] - inz * s) < 0.22) s += 0.2;
    const x = q[0] - inx * s, z = q[1] - inz * s;
    spots.add({ type: 'fish', position: [x, layout.heightAt(x, z), z], yaw: Math.atan2(inx, inz), pose: i % 3 === 0 ? 'stand' : 'sit', land: [q[0] + inx * 2.8, 0, q[1] + inz * 2.8] });
    footprints.add({ x, z, r: 1.6 }, 'prop');
  });
}

// ---------- fish rising ----------
// (each fisher's line, float and rings are drawn by the life module)
function rises(water) {
  const list = [[-77, 87, 2.3, 9.1], [-52, 104, 0.7, 7.3], [-112, 56, 4.4, 11.3], [-58.5, 88.5, 5.2, 8.2], [-72, 112, 1.9, 10.4], [-30, 58, 3.1, 9.7], [-95, 128, 0.2, 8.8], [-133, 66, 6.1, 12.2]];
  list.forEach((p, i) => water.ripples[i % RIPPLES].set(p[0], p[1], p[2], p[3]));
}

export function buildDecor(ctx, water, falls) {
  petals(ctx);
  lilies(ctx);
  stones(ctx, falls);
  floatingLanterns(ctx);
  bankSpots(ctx);
  rises(water);
}
