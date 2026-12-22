// Things people hold and sit beside, drawn as instanced pools that are refilled every frame.
import * as THREE from 'three';
import { mat, mul, trs } from './math.js';

export function createProps(ctx) {
  const { kit, root } = ctx;
  const { geo } = kit;
  const pools = {};
  const huge = new THREE.Sphere(new THREE.Vector3(), 1e5);
  const m4 = new THREE.Matrix4(), col = new THREE.Color();

  const prep = (g, color, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) => {
    geo.ensure(g);
    if (color !== null) geo.paint(g, color);
    if (rx) g.rotateX(rx);
    if (ry) g.rotateY(ry);
    if (rz) g.rotateZ(rz);
    if (x || y || z) g.translate(x, y, z);
    return g;
  };
  const merge = (list) => kit.arch.merge(list);
  const basic = (g) => geo.ensure(g);

  function pool(name, geometry, material, capacity, { cast = true, receive = true } = {}) {
    const mesh = new THREE.InstancedMesh(geo.ensure(geometry), material, capacity);
    mesh.name = `life:${name}`;
    mesh.castShadow = cast;
    mesh.receiveShadow = receive;
    mesh.userData.farShadow = false;
    // refilled every frame and spread over the whole island: never cull by bounds (each pool keeps its own sphere)
    mesh.boundingSphere = huge.clone();
    mesh.frustumCulled = false;
    mesh.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(capacity * 3).fill(1), 3);
    mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    mesh.count = 0;
    mesh.visible = false;
    root.add(mesh);
    pools[name] = { mesh, n: 0, cap: capacity };
  }

  // ---------- geometry ----------
  const wagasaMat = new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide, roughness: 0.62 });
  kit.translucent(wagasaMat, 0.85);

  const stick = geo.cylinder(1, 1, 1, 6, { open: false });
  const ball = geo.sphere(1, 10, 7);
  const slab = geo.box(1, 1, 1, { centered: true });
  pool('stick', stick, kit.mat.plain, 5200);
  pool('ball', ball, kit.mat.plain, 1500);
  pool('slab', slab, kit.mat.plain, 500);

  // wagasa: ribbed paper canopy (tinted), a white snake-eye ring, bamboo ribs underneath
  const rib = 24;
  const canopyPart = (r0, r1, y0, y1, shade) => {
    const b = new geo.Builder();
    const rows = [];
    const yAt = (r, t) => y0 + (y1 - y0) * ((r - r0) / (r1 - r0)) - t;
    for (let j = 0; j <= 3; j++) {
      const r = r0 + ((r1 - r0) * j) / 3, row = [];
      for (let i = 0; i <= rib * 2; i++) {
        const a = (i / (rib * 2)) * Math.PI * 2;
        const sag = i % 2 ? 0.014 * (r / 0.64) : 0;
        row.push([Math.sin(a) * r, yAt(r, sag), Math.cos(a) * r, a, r]);
      }
      rows.push(row);
    }
    b.grid(rows);
    const g = b.build();
    const p = g.attributes.position, c = g.attributes.color;
    for (let i = 0; i < p.count; i++) {
      const a = Math.atan2(p.getX(i), p.getZ(i));
      const k = shade * (0.93 + 0.07 * Math.cos(a * rib));
      c.setXYZ(i, k, k, k);
    }
    return g;
  };
  const cy = (r) => 0.25 * (1 - Math.pow(r / 0.64, 1.6));
  const canopy = [], ring = [], frame = [];
  for (const [a, b, k] of [[0.0, 0.14, 0.7], [0.14, 0.3, 1.0], [0.43, 0.56, 1.0], [0.56, 0.64, 0.78]]) canopy.push(canopyPart(b, a, cy(b), cy(a), k));
  ring.push(canopyPart(0.43, 0.3, cy(0.43), cy(0.3), 1));
  for (let i = 0; i < rib; i++) {
    const a = (i / rib) * Math.PI * 2;
    frame.push(basic(geo.tube([[0.02 * Math.sin(a), cy(0.02) - 0.02, 0.02 * Math.cos(a)], [0.34 * Math.sin(a), cy(0.34) - 0.022, 0.34 * Math.cos(a)], [0.63 * Math.sin(a), cy(0.63) - 0.02, 0.63 * Math.cos(a)]], 0.0055, 0.0055, 4, { caps: false })));
    if (i % 2 === 0) frame.push(basic(geo.tube([[0, -0.16, 0], [0.3 * Math.sin(a), cy(0.3) - 0.035, 0.3 * Math.cos(a)]], 0.004, 0.004, 3, { caps: false })));
  }
  frame.push(prep(geo.cylinder(0.022, 0.03, 0.06, 8), null, 0, cy(0) - 0.02, 0));
  frame.push(prep(geo.cylinder(0.02, 0.02, 0.05, 8), null, 0, -0.185, 0));
  pool('parasol', merge(canopy), wagasaMat, 90);
  pool('parasolRing', merge(ring), wagasaMat, 90);
  pool('parasolFrame', geo.paint(merge(frame), 0x8a6438), kit.mat.plain, 90);

  // basket of woven bamboo with produce
  const weave = [];
  weave.push(prep(geo.lathe([[0.001, 0.012], [0.13, 0.012], [0.172, 0.09], [0.195, 0.2]], 10), 0xb18a52));
  weave.push(prep(geo.lathe([[0.183, 0.2], [0.16, 0.08], [0.001, 0.03]], 10), 0x6e5230));
  for (const [y, r] of [[0.02, 0.135], [0.08, 0.17], [0.14, 0.188], [0.2, 0.197]]) weave.push(prep(new THREE.TorusGeometry(r, 0.008, 3, 12), 0x8a6a3a, 0, y, 0, Math.PI / 2));
  pool('creel', merge(weave.slice()), kit.mat.plain, 90);
  const produce = [[0, 0.17, 0, 0x6d9a3a], [0.07, 0.16, 0.03, 0xd9702c], [-0.06, 0.165, 0.05, 0xc23b2a], [-0.03, 0.17, -0.07, 0xe8e0c8], [0.05, 0.175, -0.06, 0x5c8a34], [-0.09, 0.155, -0.01, 0xd9902c], [0.0, 0.2, 0.01, 0xd04530]];
  for (const [x, y, z, c] of produce) weave.push(prep(geo.sphere(0.048, 6, 4), c, x, y, z));
  pool('basket', merge(weave), kit.mat.plain, 120);

  // wooden bucket with iron hoops and water
  const bucket = [prep(geo.lathe([[0.001, 0.01], [0.13, 0.01], [0.16, 0.27]], 14), 0x9a6c3e), prep(geo.lathe([[0.15, 0.27], [0.122, 0.04]], 14), 0x6a472a)];
  for (const [y, r] of [[0.045, 0.137], [0.22, 0.156]]) bucket.push(prep(new THREE.TorusGeometry(r, 0.007, 5, 18), 0x2b2b30, 0, y, 0, Math.PI / 2));
  bucket.push(prep(new THREE.CircleGeometry(0.146, 16), 0x3b5a72, 0, 0.235, 0, -Math.PI / 2));
  pool('bucket', merge(bucket), kit.mat.plain, 60);

  // broom head, hanging from its binding
  const broom = [prep(geo.cylinder(0.03, 0.032, 0.07, 8), 0x5a3a22, 0, -0.06, 0)];
  for (let i = 0; i < 46; i++) {
    const a = i * 2.39996, r = Math.sqrt((i + 0.5) / 46);
    broom.push(prep(geo.tube([[Math.cos(a) * r * 0.02, -0.05, Math.sin(a) * r * 0.02], [Math.cos(a) * r * 0.07, -0.19, Math.sin(a) * r * 0.05], [Math.cos(a) * r * 0.13, -0.34 - (i % 5) * 0.012, Math.sin(a) * r * 0.08]], 0.0058, 0.0058, 3, { caps: false }), i % 3 ? 0xb8934f : 0x96743a));
  }
  pool('broom', merge(broom), kit.mat.plain, 80);

  // taiko: barrel (wood), skins and tacks, crossed stand
  const barrel = [prep(geo.lathe([[0.001, -0.3], [0.31, -0.3], [0.37, -0.17], [0.395, 0], [0.37, 0.17], [0.31, 0.3], [0.001, 0.3]], 22), 0xb5723f)];
  const skin = [];
  for (const s of [1, -1]) {
    skin.push(prep(new THREE.CircleGeometry(0.318, 24), 0xe6d6b4, 0, s * 0.306, 0, -s * Math.PI / 2));
    skin.push(prep(new THREE.RingGeometry(0.2, 0.215, 28), 0x7a2a20, 0, s * 0.308, 0, -s * Math.PI / 2));
    skin.push(prep(new THREE.CircleGeometry(0.07, 18), 0x241a16, 0, s * 0.309, 0, -s * Math.PI / 2));
    skin.push(prep(new THREE.TorusGeometry(0.315, 0.016, 6, 30), 0xcdb890, 0, s * 0.295, 0, Math.PI / 2));
    for (let i = 0; i < 26; i++) {
      const a = (i / 26) * Math.PI * 2;
      skin.push(prep(geo.sphere(0.017, 6, 4), 0x231f20, Math.sin(a) * 0.342, s * 0.25, Math.cos(a) * 0.342));
    }
  }
  const stand = [];
  for (const s of [1, -1]) {
    stand.push(prep(geo.box(0.08, 0.98, 0.09, { centered: true }), 0x6a4630, s * 0.31, -0.4, 0, 0, 0, s * 0.32));
    stand.push(prep(geo.box(0.08, 0.98, 0.09, { centered: true }), 0x6a4630, s * 0.31, -0.4, 0.1, 0, 0, -s * 0.32));
  }
  stand.push(prep(geo.box(0.95, 0.09, 0.3, { centered: true }), 0x4a2f20, 0, -0.84, 0.05));
  stand.push(prep(geo.box(0.66, 0.06, 0.12, { centered: true }), 0x4a2f20, 0, -0.36, 0.05));
  pool('drumBody', merge(barrel), kit.mat.wood, 16);
  pool('drumSkin', merge(skin), kit.mat.plain, 16);
  pool('drumStand', merge(stand), kit.mat.wood, 16);

  // tea things
  pool('cup', merge([prep(geo.lathe([[0.001, 0], [0.028, 0], [0.047, 0.03], [0.05, 0.065], [0.044, 0.066], [0.04, 0.035], [0.001, 0.02]], 14), 0xffffff)]), kit.mat.plain, 160);
  const kettle = [prep(geo.lathe([[0.001, 0], [0.09, 0], [0.13, 0.05], [0.135, 0.1], [0.1, 0.16], [0.055, 0.175], [0.001, 0.18]], 18), 0x3a3636)];
  kettle.push(prep(geo.sphere(0.022, 8, 6), 0x55483a, 0, 0.19, 0));
  kettle.push(prep(geo.tube([[0.11, 0.08, 0], [0.18, 0.11, 0], [0.21, 0.16, 0]], 0.018, 0.018, 6), 0x3a3636));
  kettle.push(prep(new THREE.TorusGeometry(0.1, 0.008, 5, 16, Math.PI), 0x55483a, 0, 0.16, 0));
  kettle.push(prep(geo.cylinder(0.17, 0.19, 0.05, 16), 0x5c4030, 0, -0.05, 0));
  pool('kettle', merge(kettle), kit.mat.plain, 24);
  const bento = [prep(geo.box(0.34, 0.09, 0.26), 0x1a1210), prep(geo.box(0.36, 0.014, 0.28), 0xa8231a, 0, 0.082, 0), prep(geo.box(0.31, 0.006, 0.23), 0x231512, 0, 0.096, 0)];
  const food = [0xf2ece0, 0xf29aa0, 0x6fa83e, 0xf0c040, 0xf2ece0, 0xd05030, 0x6fa83e, 0xf29aa0, 0xf2ece0, 0x8a5a30, 0xf0c040, 0x6fa83e];
  food.forEach((c, i) => bento.push(prep(geo.sphere(0.033, 8, 5), c, -0.105 + (i % 4) * 0.07, 0.108, -0.07 + Math.floor(i / 4) * 0.07)));
  pool('bento', merge(bento), kit.mat.plain, 90);
  pool('bottle', prep(geo.lathe([[0.001, 0], [0.05, 0], [0.065, 0.06], [0.05, 0.12], [0.022, 0.16], [0.022, 0.19], [0.03, 0.2], [0.001, 0.2]], 14), 0xe8e4da), kit.mat.plain, 90);

  // picnic mat: red felt with a gently uneven edge
  const rug = geo.plane(1, 1, 10, 10);
  {
    const p = rug.attributes.position, c = rug.attributes.color;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), z = p.getZ(i);
      const edge = Math.max(Math.abs(x), Math.abs(z)) > 0.45;
      p.setY(i, 0.015 + (edge ? -0.008 : 0.004 * Math.sin(x * 19 + z * 7)));
      const k = edge ? 0.55 : 1;
      c.setXYZ(i, k, k, k);
    }
    rug.computeVertexNormals();
  }
  pool('rug', rug, kit.mat.cloth, 60, { cast: false });

  // folding fan: pale paper, a red sun, dark ribs
  const fanParts = [];
  {
    const b = new geo.Builder();
    const rows = [[], []];
    for (let i = 0; i <= 14; i++) {
      const a = -1.15 + (i / 14) * 2.3, z = i % 2 ? 0.003 : -0.003;
      rows[0].push([Math.sin(a) * 0.085, Math.cos(a) * 0.085, z, i, 0]);
      rows[1].push([Math.sin(a) * 0.21, Math.cos(a) * 0.21, z, i, 1]);
    }
    b.grid(rows);
    fanParts.push(prep(b.build(), 0xffffff));
    for (const s of [1, -1]) fanParts.push(prep(new THREE.CircleGeometry(0.038, 14), 0xc4281e, 0, 0.15, s * 0.006, 0, s < 0 ? Math.PI : 0));
    for (let i = 0; i <= 7; i++) {
      const a = -1.15 + (i / 7) * 2.3;
      fanParts.push(prep(geo.tube([[0, 0, 0], [Math.sin(a) * 0.212, Math.cos(a) * 0.212, 0]], 0.0035, 0.0025, 3, { caps: false }), 0x6a4a2a));
    }
  }
  pool('fan', merge(fanParts), wagasaMat, 60);

  // a fish (snout toward +x)
  const fish = [prep(geo.sphere(1, 16, 10), 0xffffff)];
  {
    const p = fish[0].attributes.position, c = fish[0].attributes.color;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), y = p.getY(i);
      const taper = 1 - 0.55 * Math.max(0, -x) * Math.max(0, -x);
      p.setY(i, y * taper);
      const k = y > 0.35 ? 0.28 : y > 0 ? 0.55 : 1.15;
      c.setXYZ(i, k * 0.9, k, k * (y > 0 ? 1.1 : 1));
    }
  }
  fish[0].scale(0.165, 0.068, 0.036);
  fish[0].computeVertexNormals();
  {
    const b = new geo.Builder();
    const a = b.vert(-0.14, 0, 0), c = b.vert(-0.255, 0.075, 0), d = b.vert(-0.215, 0, 0), e = b.vert(-0.255, -0.075, 0);
    b.quad(a, c, d, e);
    const f = b.vert(-0.01, 0.052, 0), g = b.vert(-0.09, 0.105, 0), h = b.vert(-0.11, 0.035, 0);
    b.tri(f, g, h);
    fish.push(prep(b.build(), 0x8a7a6a));
    for (const s of [1, -1]) fish.push(prep(geo.sphere(0.011, 6, 4), 0x101010, 0.11, 0.016, s * 0.029));
  }
  const fishMat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.32, metalness: 0.35, side: THREE.DoubleSide });
  pool('fish', merge(fish), fishMat, 90);

  // ripple rings on water (additive, faded by instance colour)
  const ringGeo = new THREE.RingGeometry(0.86, 1.0, 36);
  ringGeo.rotateX(-Math.PI / 2);
  geo.ensure(ringGeo);
  pool('ripple', ringGeo, new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide }), 220, { cast: false, receive: false });

  // kite: washi stretched on bamboo, painted with a red sun and waves
  {
    const b = new geo.Builder();
    const rows = [];
    const n = 24;
    for (let j = 0; j <= n; j++) {
      const row = [];
      const v = j / n;                                       // 0 bottom .. 1 top
      const y = -0.55 + v * 1.1;
      const half = 0.42 * (v < 0.62 ? v / 0.62 : (1 - v) / 0.38);
      for (let i = 0; i <= n; i++) {
        const x = -half + (i / n) * half * 2;
        row.push([x, y, 0.07 * (1 - (x / 0.42) ** 2), x, y]);
      }
      rows.push(row);
    }
    b.grid(rows);
    const g = b.build();
    const p = g.attributes.position, c = g.attributes.color;
    const paper = new THREE.Color(0xf3e8d0), red = new THREE.Color(0xc0241a), blue = new THREE.Color(0x1d3a6e), black = new THREE.Color(0x181210);
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), y = p.getY(i);
      let k = paper;
      if (Math.hypot(x, y - 0.12) < 0.17) k = red;
      else if (y < -0.12 + 0.05 * Math.sin(x * 26)) k = y < -0.25 + 0.04 * Math.sin(x * 30 + 2) ? blue : paper;
      if (Math.abs(x) > 0.42 * ((y + 0.55) / 1.1 < 0.62 ? (y + 0.55) / 1.1 / 0.62 : (1 - (y + 0.55) / 1.1) / 0.38) - 0.03) k = black;
      c.setXYZ(i, k.r, k.g, k.b);
    }
    const bits = [g, prep(geo.cylinder(0.008, 0.008, 1.1, 5), 0x6a4a2a, 0, -0.55, 0.075), prep(geo.cylinder(0.007, 0.007, 0.84, 5), 0x6a4a2a, 0.42, 0.132, 0.05, 0, 0, Math.PI / 2)];
    pool('kite', merge(bits), wagasaMat, 40);
  }
  pool('tail', geo.plane(1, 1, 1, 4), wagasaMat, 500, { cast: false });  // already flat in XZ: length runs along Z

  // rice seedlings: a small tuft of blades
  const tuft = [];
  for (let i = 0; i < 9; i++) {
    const a = i * 2.39996, r = 0.02 + (i % 3) * 0.012;
    tuft.push(prep(geo.tube([[Math.cos(a) * r, 0, Math.sin(a) * r], [Math.cos(a) * r * 1.8, 0.1, Math.sin(a) * r * 1.8], [Math.cos(a) * r * 3.4, 0.17 + (i % 4) * 0.02, Math.sin(a) * r * 3.4]], (k) => 0.007 * (1 - k * 0.8), (k) => 0.003, 3, { caps: false }), i % 2 ? 0x79b044 : 0x5d9438));
  }
  pool('tuft', merge(tuft), kit.mat.plain, 500);

  // sawhorses and the plank on them (top of plank at y = 0.62)
  const bench = [prep(geo.box(1.7, 0.07, 0.34), 0xc89058, 0, 0.55, 0)];
  for (let i = 0; i < 5; i++) bench.push(prep(geo.box(1.66 - (i % 3) * 0.22, 0.003, 0.012), 0xa87444, (i % 2) * 0.1 - 0.05, 0.62, -0.13 + i * 0.064));
  for (const s of [-0.62, 0.62]) {
    for (const k of [1, -1]) bench.push(prep(geo.box(0.06, 0.6, 0.06), 0x9a7248, s, -0.01, k * 0.14, -k * 0.22));
    bench.push(prep(geo.box(0.1, 0.07, 0.42), 0x9a7248, s, 0.48, 0));
  }
  for (let i = 0; i < 26; i++) bench.push(prep(geo.box(0.05 + (i % 3) * 0.015, 0.006, 0.028), 0xf0d4a0, Math.sin(i * 7.3) * 0.55 + 0.2, 0.004, Math.cos(i * 4.1) * 0.35, 0, i));
  pool('bench', merge(bench), kit.mat.plain, 30);
  const saw = [];
  {
    const b = new geo.Builder();
    const a = b.vert(0, 0, 0), c = b.vert(0, -0.1, 0), d = b.vert(0.48, -0.045, 0), e = b.vert(0.48, 0, 0);
    b.quad(a, c, d, e);
    saw.push(prep(b.build(), 0x9aa2ac));
    saw.push(prep(geo.box(0.16, 0.035, 0.03), 0x7a5230, -0.075, -0.035, 0));
  }
  const steel = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.35, metalness: 0.6, side: THREE.DoubleSide });
  pool('saw', merge(saw), steel, 30);

  // a warm paper lantern carried on a short rod
  pool('lantern', prep(geo.lathe([[0.001, -0.14], [0.055, -0.14], [0.095, -0.08], [0.105, 0], [0.095, 0.08], [0.055, 0.14], [0.001, 0.14]], 14), 0xffffff), kit.mat.lanternWarm, 60, { cast: false });
  pool('lanternCap', merge([prep(geo.cylinder(0.062, 0.062, 0.025, 12), 0x14100e, 0, 0.13, 0), prep(geo.cylinder(0.062, 0.062, 0.025, 12), 0x14100e, 0, -0.155, 0)]), kit.mat.plain, 60, { cast: false });

  // ---------- per frame ----------
  const M = mat(), N = mat();
  function write(name, e, color) {
    const p = pools[name];
    if (p.n >= p.cap) return;
    m4.set(e[0], e[1], e[2], e[3], e[4], e[5], e[6], e[7], e[8], e[9], e[10], e[11], 0, 0, 0, 1);
    p.mesh.setMatrixAt(p.n, m4);
    const c = p.mesh.instanceColor.array, i = p.n * 3;
    if (color === undefined) c[i] = c[i + 1] = c[i + 2] = 1;
    else if (Array.isArray(color)) { c[i] = color[0]; c[i + 1] = color[1]; c[i + 2] = color[2]; }
    else { col.set(color); c[i] = col.r; c[i + 1] = col.g; c[i + 2] = col.b; }
    p.n++;
  }

  return {
    begin() { for (const p of Object.values(pools)) p.n = 0; },
    end() {
      for (const p of Object.values(pools)) {
        p.mesh.count = p.n;
        p.mesh.visible = p.n > 0;
        for (const a of [p.mesh.instanceMatrix, p.mesh.instanceColor]) {
          a.clearUpdateRanges();
          if (p.n) a.addUpdateRange(0, p.n * a.itemSize);
          a.needsUpdate = true;
        }
      }
    },
    mat: write,
    /** World placement. */
    at(name, x, y, z, yaw = 0, pitch = 0, roll = 0, sx = 1, sy = sx, sz = sx, color) { write(name, trs(M, x, y, z, yaw, pitch, roll, sx, sy, sz), color); },
    /** Placement in a figure's local space (R is its root matrix). */
    local(name, R, x, y, z, yaw = 0, pitch = 0, roll = 0, sx = 1, sy = sx, sz = sx, color) {
      trs(M, x, y, z, yaw, pitch, roll, sx, sy, sz);
      write(name, mul(R, M, N), color);
    },
    /** A round stick from a to b. */
    stick(a, b, r, color, r2 = r) {
      let dx = b[0] - a[0], dy = b[1] - a[1], dz = b[2] - a[2];
      const l = Math.hypot(dx, dy, dz);
      if (l < 1e-5) return;
      dx /= l; dy /= l; dz /= l;
      // two axes across the stick
      let ax = Math.abs(dy) < 0.99 ? dz : 0, ay = Math.abs(dy) < 0.99 ? 0 : -dz, az = Math.abs(dy) < 0.99 ? -dx : dy;
      const al = Math.hypot(ax, ay, az) || 1; ax /= al; ay /= al; az /= al;
      const bx = ay * dz - az * dy, by = az * dx - ax * dz, bz = ax * dy - ay * dx;
      M[0] = ax * r; M[1] = dx * l; M[2] = bx * r; M[3] = a[0];
      M[4] = ay * r; M[5] = dy * l; M[6] = by * r; M[7] = a[1];
      M[8] = az * r; M[9] = dz * l; M[10] = bz * r; M[11] = a[2];
      write('stick', M, color);
    },
  };
}
