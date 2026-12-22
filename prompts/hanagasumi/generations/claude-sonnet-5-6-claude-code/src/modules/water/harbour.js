// The harbour: timber piers, posts and ropes, a ferry landing, water stairs, nets, barrels, baskets and lanterns.
import * as THREE from 'three';
import { folder, mergeByMaterial } from './util.js';

const lerp = (a, b, t) => a + (b - a) * t;

/** A tarred fishing net as an alpha-tested texture. */
function netMaterial() {
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const g = c.getContext('2d');
  g.strokeStyle = '#ffffff';
  g.lineWidth = 3.2;
  for (let i = -256; i <= 512; i += 32) {
    g.beginPath(); g.moveTo(i, 0); g.lineTo(i + 256, 256); g.stroke();
    g.beginPath(); g.moveTo(i, 0); g.lineTo(i - 256, 256); g.stroke();
  }
  g.fillStyle = '#ffffff';
  for (let y = 0; y <= 256; y += 16) for (let x = (y / 16) % 2 ? 16 : 0; x <= 256; x += 32) { g.beginPath(); g.arc(x, y, 3.4, 0, 7); g.fill(); }
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = 8;
  return new THREE.MeshStandardMaterial({ color: 0x8a7a5c, alphaMap: t, alphaTest: 0.32, side: THREE.DoubleSide, roughness: 0.95 });
}

export function buildHarbour(ctx) {
  const { kit, layout, root, spots, footprints } = ctx;
  const { geo, mat, arch } = kit;
  const r = ctx.rng('harbour');
  const H = layout.HARBOUR;
  const DECK = H.deckY, QUAY = 2.62;
  const batch = new kit.Batch({ name: 'harbour', cellSize: 600 });
  const pools = [];
  const nets = [];
  const landing = [];

  const fold = folder(kit);
  const add = (g, color, m = mat.wood, t = {}) => { const [fg, fm] = fold(g, m, color); batch.add(fg, fm, t); };
  const put = (g, m, t = {}) => { const [fg, fm] = fold(g, m); batch.add(fg, fm, t); };
  const planks = (x0, x1, z, width, tintBase = 1) => {
    for (let x = x1; x < x0 - 0.1; x += 0.36) {
      const w = width + r.float(-0.08, 0.16), k = r.float(0.72, 1.18) * tintBase;
      add(geo.box(0.33, 0.075, w), [1.25 * k, 1.1 * k, 0.92 * k], mat.wood, { x: x + 0.165, y: DECK - 0.075 + r.float(-0.008, 0.006), z: z + r.float(-0.05, 0.05), yaw: r.float(-0.018, 0.018) });
    }
  };
  const post = (x, z, topY = DECK + 0.46, radius = 0.16) => {
    add(geo.cylinder(radius * 0.92, radius * 1.08, topY + 4.7, 8), [0.95, 0.9, 0.85], mat.woodDark, { x, y: -4.7, z });
    add(geo.cylinder(radius * 0.72, radius * 0.98, 0.07, 8), [1.1, 1.0, 0.85], mat.wood, { x, y: topY, z });
    // weed and wet band at the water line
    add(geo.cylinder(radius * 1.1, radius * 1.13, 0.3, 8, { open: true }), [0.35, 0.55, 0.3], mat.woodDark, { x, y: -0.24, z, fine: true });
  };
  const ropeWrap = (x, y, z, radius = 0.165) => {
    for (let i = 0; i < 3; i++) add(new THREE.TorusGeometry(radius, 0.026, 3, 11).rotateX(Math.PI / 2), 0xc9aa72, mat.woodLight, { x, y: y + i * 0.05, z, fine: true });
  };
  const rope = (a, b, sag = 0.2, radius = 0.022) => {
    const pts = Array.from({ length: 7 }, (_, i) => { const k = i / 6; return [lerp(a[0], b[0], k), lerp(a[1], b[1], k) - Math.sin(Math.PI * k) * sag, lerp(a[2], b[2], k)]; });
    add(geo.tube(pts, radius, radius, 4), 0xbf9f68, mat.woodLight, { fine: true });
  };
  const chochin = (x, y, z, o = {}) => {
    for (const p of arch.chochin({ r: o.r ?? 0.17, h: o.h ?? 0.38, body: o.body ?? mat.lanternWarm })) put(p.geo, p.mat, { x, y: y - (o.h ?? 0.38) * 1.35, z, cast: false });
  };
  /** A post with a short arm and a hanging lantern. */
  const lampPost = (x, z, dx, dz, baseY = DECK) => {
    add(geo.box(0.11, 2.3, 0.11), [0.9, 0.85, 0.8], mat.woodDark, { x, y: baseY, z });
    add(geo.tube([[x, baseY + 2.2, z], [x + dx * 0.5, baseY + 2.26, z + dz * 0.5]], 0.035, 0.035, 5), [1, 1, 1], mat.woodDark);
    add(geo.box(0.34, 0.05, 0.34), [1, 1, 1], mat.lacquerBlack, { x: x + dx * 0.5, y: baseY + 2.21, z: z + dz * 0.5 });
    chochin(x + dx * 0.5, baseY + 2.22, z + dz * 0.5);
    pools.push({ x: x + dx * 0.4, y: baseY, z: z + dz * 0.4, r: 1.7 });
  };

  // ---------- cargo ----------
  const barrel = (x, y, z, s = 1) => {
    add(geo.lathe([[0.001, 0], [0.27, 0], [0.34, 0.18], [0.36, 0.38], [0.34, 0.6], [0.29, 0.76], [0.001, 0.76]], 12), [1.5, 1.25, 0.95], mat.wood, { x, y, z, scale: s });
    for (const h of [0.06, 0.2, 0.56, 0.7]) add(new THREE.TorusGeometry(h > 0.1 && h < 0.65 ? 0.343 : 0.3, 0.018, 3, 12).rotateX(Math.PI / 2), 0x8a6a3a, mat.woodDark, { x, y: y + h * s, z, scale: s, fine: true });
  };
  const crate = (x, y, z, s = 1, yaw = 0) => {
    const c = Math.cos(yaw), n = Math.sin(yaw);
    add(geo.box(0.66 * s, 0.46 * s, 0.52 * s), [1.35, 1.15, 0.85], mat.wood, { x, y, z, yaw });
    for (const [lx, lz] of [[-0.31, -0.24], [0.31, -0.24], [-0.31, 0.24], [0.31, 0.24]]) add(geo.box(0.07 * s, 0.49 * s, 0.07 * s), [0.8, 0.7, 0.6], mat.woodDark, { x: x + (lx * c + lz * n) * s, y, z: z + (-lx * n + lz * c) * s, yaw, fine: true });
    for (const h of [0.02, 0.4]) add(geo.box(0.69 * s, 0.05 * s, 0.55 * s), [0.95, 0.85, 0.7], mat.woodDark, { x, y: y + h * s, z, yaw, fine: true });
  };
  const fishBasket = (x, y, z, rad = 0.3, fish = true) => {
    add(geo.lathe([[0.001, 0], [rad * 0.72, 0.004], [rad * 0.98, rad * 0.45], [rad, rad * 0.85], [rad * 1.07, rad * 0.92], [rad * 0.92, rad * 0.9], [rad * 0.9, rad * 0.5]], 11), [1.25, 1.05, 0.7], mat.woodLight, { x, y, z });
    for (let i = 1; i < 4; i += 2) add(new THREE.TorusGeometry(rad * (0.86 + i * 0.04), 0.012, 3, 11).rotateX(Math.PI / 2), 0x8a6a40, mat.woodLight, { x, y: y + rad * (0.18 + i * 0.22), z, fine: true });
    if (fish) for (let i = 0; i < 7; i++) {
      const g = new THREE.SphereGeometry(1, 6, 4).scale(rad * 0.55, rad * 0.12, rad * 0.15).rotateZ(r.float(-0.35, 0.35)).rotateY(r.float(0, 6.3));
      add(g, r.chance(0.25) ? 0xd89a72 : 0xb6c6cc, mat.roofRidge, { x: x + r.float(-0.45, 0.45) * rad, y: y + rad * r.float(0.66, 0.92), z: z + r.float(-0.45, 0.45) * rad, fine: true });
    }
  };
  const sack = (x, y, z, s = 1) => {
    add(new THREE.SphereGeometry(0.28, 9, 7).scale(1, 0.85, 0.9), [1.3, 1.1, 0.75], mat.woodLight, { x, y: y + 0.21 * s, z, scale: s, yaw: r.float(0, 3) });
    add(new THREE.TorusGeometry(0.09, 0.022, 3, 8).rotateX(Math.PI / 2), 0x8a6a40, mat.woodDark, { x, y: y + 0.43 * s, z, scale: s, fine: true });
  };
  const coil = (x, y, z, rad = 0.26) => {
    for (let i = 0; i < 4; i++) add(new THREE.TorusGeometry(rad - i * 0.036, 0.027, 3, 14).rotateX(Math.PI / 2), 0xbf9f68, mat.woodLight, { x, y: y + 0.024 + i * 0.016, z, fine: true });
  };
  const floats = (x, y, z) => {
    for (let i = 0; i < 6; i++) add(new THREE.SphereGeometry(0.1, 8, 6), i % 3 ? 0x3f7c74 : 0xd8722c, mat.plain, { x: x + r.float(-0.22, 0.22), y: y + 0.09 + (i > 3 ? 0.15 : 0), z: z + r.float(-0.2, 0.2), fine: true });
  };

  // ---------- piers ----------
  H.piers.forEach((p, i) => {
    const len = p.x0 - p.x1, half = p.width / 2;
    planks(p.x0 - 0.2, p.x1, p.z, p.width);
    for (const s of [-1, 0, 1]) add(geo.box(len, 0.2, 0.14), [0.9, 0.8, 0.7], mat.woodDark, { x: (p.x0 + p.x1) / 2, y: DECK - 0.27, z: p.z + s * half * 0.72 });
    const xs = [];
    for (let x = p.x1 + 0.35; x < p.x0 - 1; x += 3.4) xs.push(x);
    xs.forEach((x, k) => {
      for (const s of [-1, 1]) {
        const tall = k % 3 === 0;
        post(x, p.z + s * (half + 0.04), DECK + (tall ? 0.72 : 0.4), tall ? 0.18 : 0.15);
        if (tall) ropeWrap(x, DECK + 0.34, p.z + s * (half + 0.04), 0.19);
      }
      add(geo.box(0.16, 0.16, p.width + 0.2), [0.85, 0.75, 0.65], mat.woodDark, { x, y: DECK - 0.44, z: p.z });
      for (const s of [-1, 1]) add(geo.tube([[x, -0.35, p.z - s * half], [x, DECK - 0.4, p.z + s * half]], 0.06, 0.06, 5), [0.8, 0.7, 0.6], mat.woodDark, { fine: true });
    });
    // swags of rope along the far side from the viewer
    for (let k = 0; k + 1 < xs.length; k++) if ((k + i) % 2 === 0) {
      const z = p.z + (i === 1 ? -1 : 1) * (half + 0.04);
      rope([xs[k], DECK + 0.38, z], [xs[k + 1], DECK + 0.38, z], 0.2);
    }
    // lanterns
    lampPost(p.x1 + 0.45, p.z - half + 0.2, 0, -1);
    if (i !== 1) lampPost(p.x1 + 0.45, p.z + half - 0.2, 0, 1);
    lampPost(lerp(p.x1, p.x0, 0.52), p.z + (i === 1 ? half - 0.16 : -half + 0.16), 0, i === 1 ? 1 : -1);
    // water stairs up to the quay
    for (const q of arch.stairs([2.7, DECK, p.z], [6.1, QUAY, p.z], p.width - 0.7, { material: mat.wood, riser: 0.22 })) put(q.geo, q.mat, { color: q.color, fine: q.fine, cast: q.cast });
    for (const s of [-1, 1]) {
      const z = p.z + s * (p.width / 2 - 0.3);
      for (const [x, y] of [[2.8, DECK], [4.4, DECK + 0.81], [6.0, QUAY]]) add(geo.box(0.1, 0.95, 0.1), 0xb8321d, mat.lacquer, { x, y, z });
      add(geo.tube([[2.8, DECK + 0.95, z], [6.0, QUAY + 0.95, z]], 0.05, 0.045, 6), 0xb8321d, mat.lacquer);
    }
    // cargo left on the deck
    const cx = lerp(p.x1, p.x0, 0.7);
    crate(cx, DECK, p.z - half + 0.45, 0.95, 0.25);
    crate(cx + 0.72, DECK, p.z - half + 0.42, 0.8, -0.15);
    crate(cx + 0.22, DECK + 0.44, p.z - half + 0.44, 0.7, 0.5);
    fishBasket(lerp(p.x1, p.x0, 0.33), DECK, p.z + half - 0.5, 0.3);
    fishBasket(lerp(p.x1, p.x0, 0.33) + 0.66, DECK, p.z + half - 0.44, 0.24, i !== 2);
    coil(lerp(p.x1, p.x0, 0.14), DECK, p.z + half - 0.45);
    barrel(p.x0 - 3.2, DECK, p.z + half - 0.45, 0.9);

    // places to fish from
    if (i !== 1) spots.add({ type: 'fish', position: [p.x1 + 0.55, DECK, p.z + 0.2], yaw: -Math.PI / 2, land: [p.x1 - 3.4, 0, p.z + 0.5] });
    const side = i === 0 ? -1 : 1;
    spots.add({ type: 'fish', position: [lerp(p.x1, p.x0, 0.24), DECK + 0.02, p.z + side * (half - 0.08)], yaw: side > 0 ? 0 : Math.PI, pose: 'sit', land: [lerp(p.x1, p.x0, 0.24) + 0.4, 0, p.z + side * (half + 2.9)] });
    spots.add({ type: 'sit', position: [p.x0 - 2.4, DECK + 0.02, p.z - side * (half - 0.08)], yaw: side > 0 ? Math.PI : 0, pose: 'sit' });
  });

  // ---------- the ferry landing at the end of the long pier ----------
  {
    const p = H.piers[1];
    const x0 = p.x1 + 0.3, x1 = p.x1 - 6.4, cx = (x0 + x1) / 2, z = p.z, W = 6.6;
    planks(x0, x1, z, W, 0.95);
    for (const s of [-1, 0, 1]) add(geo.box(x0 - x1, 0.22, 0.2), [0.9, 0.8, 0.7], mat.woodDark, { x: cx, y: DECK - 0.3, z: z + s * 2.9 });
    for (const x of [x1 + 0.3, cx, x0 - 0.3]) for (const s of [-1, 1]) { post(x, z + s * (W / 2 + 0.02), DECK + 0.5, 0.18); ropeWrap(x, DECK + 0.18, z + s * (W / 2 + 0.02), 0.19); }
    // shelter
    const px = 2.2, pz = 2.3, roofY = DECK + 2.75;
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
      add(geo.cylinder(0.11, 0.12, 2.75, 10), 0xb8321d, mat.lacquer, { x: cx + sx * px, y: DECK, z: z + sz * pz });
      add(geo.cylinder(0.17, 0.2, 0.18, 10), [1, 1, 1], mat.stone, { x: cx + sx * px, y: DECK, z: z + sz * pz });
    }
    for (const s of [-1, 1]) {
      add(geo.box(px * 2 + 0.6, 0.18, 0.14), 0xb8321d, mat.lacquer, { x: cx, y: roofY - 0.3, z: z + s * pz });
      add(geo.box(0.14, 0.18, pz * 2 + 0.6), 0xb8321d, mat.lacquer, { x: cx + s * px, y: roofY - 0.3, z });
    }
    const roof = kit.roof.make({ type: 'irimoya', w: 6.6, d: 6.4, rise: 1.7, lift: 0.55, curve: 0.6, detail: 2, ornament: 'oni' });
    for (const q of roof.parts) put(q.geo, q.mat, { x: cx, y: roofY, z, color: q.color, fine: q.fine, cast: q.cast });
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) chochin(cx + sx * (px + 0.55), roofY - 0.02, z + sz * (pz + 0.5), { r: 0.2, h: 0.46, body: mat.lanternRed });
    chochin(cx, roofY - 0.25, z, { r: 0.3, h: 0.62 });
    pools.push({ x: cx, y: DECK, z, r: 4.2 });
    // benches with red felt
    for (const s of [-1, 1]) {
      add(geo.box(3.0, 0.08, 0.6), 0xd9bc96, mat.wood, { x: cx, y: DECK + 0.42, z: z + s * 1.75 });
      add(geo.box(2.7, 0.03, 0.62), [1.3, 0.3, 0.2], mat.woodLight, { x: cx, y: DECK + 0.5, z: z + s * 1.75 });
      for (const bx of [-1.35, 1.35]) add(geo.box(0.1, 0.42, 0.5), [0.8, 0.7, 0.6], mat.woodDark, { x: cx + bx, y: DECK, z: z + s * 1.75 });
      for (const bx of [-0.7, 0.75]) spots.add({ type: 'sit', position: [cx + bx, DECK + 0.53, z + s * 1.75], yaw: s > 0 ? Math.PI : 0, pose: 'sit' });
    }
    // sign boards
    for (const s of [-1, 1]) {
      const sign = kit.signs.plane({ text: '渡し舟', style: 'kanban', w: 1.5, h: 0.5 });
      add(geo.box(1.6, 0.6, 0.06), [1, 1, 1], mat.woodDark, { x: cx, y: roofY - 0.86, z: z + s * (pz + 0.02) });
      put(sign.geo, sign.mat, { x: cx, y: roofY - 0.56, z: z + s * (pz + 0.065), yaw: s > 0 ? 0 : Math.PI });
    }
    spots.add({ type: 'fish', position: [x1 + 0.45, DECK, z - 1.6], yaw: -Math.PI / 2, land: [x1 - 3.6, 0, z - 2.2] });
    spots.add({ type: 'fish', position: [x1 + 0.45, DECK + 0.02, z + 1.9], yaw: -Math.PI / 2, pose: 'sit', land: [x1 - 3.0, 0, z + 2.6] });
    landing.push(cx, z);
  }

  // ---------- stone water stairs between the piers ----------
  for (const z of [75.0, 95.3]) {
    for (let i = 0; i < 13; i++) add(geo.box(0.36, 0.5, 5.4 - i * 0.02), [1, 1, 1], mat.stone, { x: 5.75 - i * 0.34, y: QUAY - (i + 1) * 0.225 - 0.28, z });
    for (const s of [-1, 1]) add(geo.box(4.6, 0.5, 0.45), [1, 1, 1], mat.stoneWall, { x: 3.6, y: -0.35, z: z + s * 2.9 });
    fishBasket(3.9, 1.3, z + 1.6, 0.26);
    add(geo.lathe([[0.001, 0], [0.16, 0], [0.2, 0.22], [0.17, 0.22], [0.14, 0.04], [0.001, 0.04]], 12), [1.5, 1.25, 0.9], mat.wood, { x: 2.9, y: 0.86, z: z - 1.7 });
  }

  // ---------- quay: cargo, net racks, banners, railing stones ----------
  const busy = (z) => H.piers.some((p) => Math.abs(z - p.z) < 3.2) || Math.abs(z - 75) < 3.6 || Math.abs(z - 95.3) < 3.6 || Math.abs(z - 112.5) < 6.5;
  for (let z = 52.6; z < 130; z += 1.9) {
    if (busy(z)) continue;
    const x = 7.45 + r.float(-0.12, 0.2), pick = r.int(0, 6);
    if (pick === 0) { barrel(x, QUAY, z); barrel(x + 0.1, QUAY, z + 0.74, 0.86); barrel(x + 0.05, QUAY + 0.74, z + 0.36, 0.82); }
    else if (pick === 1) { crate(x, QUAY, z, 1.1, r.float(-0.3, 0.3)); crate(x, QUAY + 0.5, z + 0.05, 0.85, r.float(-0.6, 0.6)); crate(x + 0.1, QUAY, z + 0.8, 0.9, r.float(-0.3, 0.3)); }
    else if (pick === 2) { fishBasket(x, QUAY, z, 0.36); fishBasket(x + 0.15, QUAY, z + 0.72, 0.3); coil(x - 0.1, QUAY, z + 1.3, 0.24); }
    else if (pick === 3) { sack(x, QUAY, z); sack(x + 0.05, QUAY, z + 0.5, 1.1); sack(x + 0.02, QUAY + 0.36, z + 0.25, 0.9); }
    else if (pick === 4) { coil(x, QUAY, z, 0.34); floats(x + 0.1, QUAY, z + 0.75); }
    else if (pick === 5) { barrel(x, QUAY, z); fishBasket(x, QUAY, z + 0.75, 0.3); }
    footprints.add({ x: 7.5, z, r: 0.9 }, 'prop');
  }
  // net drying racks
  for (const [z0, z1] of [[55.2, 60.4], [78.9, 82.6], [119.6, 125.4]]) {
    const x = 7.3, top = QUAY + 2.25;
    for (const z of [z0, (z0 + z1) / 2, z1]) {
      for (const s of [-1, 1]) add(geo.tube([[x + s * 0.34, QUAY, z], [x - s * 0.04, top + 0.12, z]], 0.04, 0.035, 6), [1.3, 1.15, 0.75], mat.woodLight);
      ropeWrap(x, top - 0.06, z, 0.07);
    }
    add(geo.tube([[x, top, z0 - 0.25], [x, top, z1 + 0.25]], 0.045, 0.045, 6), [1.3, 1.15, 0.75], mat.woodLight);
    // the net hangs in folds down both sides of the pole
    for (const s of [-1, 1]) {
      const b = new geo.Builder(), rows = [];
      for (let j = 0; j <= 8; j++) {
        const v = j / 8, row = [];
        for (let i = 0; i <= 24; i++) {
          const u = i / 24, zz = lerp(z0 + 0.15, z1 - 0.15, u);
          const fold = Math.sin(u * 27 + s) * 0.09 * v;
          const drop = (1.55 + Math.sin(u * 11 + s * 2) * 0.28) * v;
          row.push([x + s * (0.06 + v * 0.22) + fold, top + 0.04 - drop, zz, u * (z1 - z0) * 1.1, v * 2.1]);
        }
        rows.push(row);
      }
      b.grid(rows);
      nets.push(b.build());
    }
    for (let i = 0; i < 9; i++) add(new THREE.SphereGeometry(0.07, 6, 4), 0x9c6a38, mat.woodLight, { x: x + (i % 2 ? 0.28 : -0.28), y: QUAY + 0.72 + r.float(-0.1, 0.2), z: lerp(z0 + 0.3, z1 - 0.3, i / 8), fine: true });
    footprints.add({ x, z: (z0 + z1) / 2, w: 1.2, d: z1 - z0 }, 'prop');
  }
  // fish drying on a frame
  {
    const x = 7.5, z0 = 107, z1 = 109.2;
    for (const z of [z0, z1]) add(geo.cylinder(0.05, 0.06, 1.9, 8), [1.3, 1.15, 0.75], mat.woodLight, { x, y: QUAY, z });
    for (const y of [1.25, 1.8]) {
      add(geo.tube([[x, QUAY + y, z0], [x, QUAY + y, z1]], 0.03, 0.03, 5), [1.3, 1.15, 0.75], mat.woodLight);
      for (let z = z0 + 0.18; z < z1 - 0.1; z += 0.2) add(new THREE.SphereGeometry(1, 6, 4).scale(0.025, 0.17, 0.065), 0xd9a070, mat.roofRidge, { x, y: QUAY + y - 0.19, z, yaw: r.float(-0.3, 0.3) });
    }
  }
  // mooring stones, lamp posts and market banners along the edge
  for (let z = 54; z < 131; z += 6.4) {
    if (Math.abs(z - 112.5) < 6.5) continue;
    if (!H.piers.some((p) => Math.abs(z - p.z) < 1.8)) {
      add(geo.lathe([[0.001, 0], [0.19, 0], [0.16, 0.34], [0.21, 0.4], [0.12, 0.5], [0.001, 0.5]], 10), [1, 1, 1], mat.stone, { x: 6.55, y: QUAY + 0.14, z });
      ropeWrap(6.55, QUAY + 0.3, z, 0.175);
    }
  }
  for (const z of [58.5, 80, 98.5, 126]) lampPost(6.9, z, -1, 0, QUAY);
  [['魚市', 'banner', 68.2], ['舟宿', 'bannerRed', 90.6], ['茶屋', 'banner', 100.4]].forEach(([text, style, z]) => {
    add(geo.cylinder(0.045, 0.055, 3.6, 8), [1.3, 1.15, 0.75], mat.woodLight, { x: 7.0, y: QUAY, z });
    add(geo.box(0.04, 0.04, 0.74), [1.3, 1.15, 0.75], mat.woodLight, { x: 7.0, y: QUAY + 3.48, z: z + 0.34 });
    const s = kit.signs.plane({ text, style, w: 0.62, h: 2.0 });
    for (const yaw of [Math.PI / 2, -Math.PI / 2]) put(s.geo, s.mat, { x: 7.0 + Math.sin(yaw) * 0.012, y: QUAY + 2.45, z: z + 0.38, yaw });
  });

  // moorings: ropes from posts to the boats tied alongside
  for (const [bx, bz, px, pz] of [[-6.0, 66.2, -5.5, 65.55], [-12, 66.3, -12.4, 65.55], [-16, 61.8, -15.7, 62.46], [-22, 61.7, -22.5, 62.46], [-8, 88.8, -8.4, 87.74], [-23, 83.2, -22.4, 84.26], [-6, 101.8, -5.6, 102.46], [-11, 106.3, -11.6, 105.54]]) {
    rope([px, DECK + 0.3, pz], [bx, 0.46, bz], 0.14, 0.018);
  }

  mergeByMaterial(ctx, batch.build(root), root);
  const netGeo = kit.arch.merge(nets);
  const netMesh = new THREE.Mesh(netGeo, netMaterial());
  netMesh.name = 'water:nets';
  netMesh.castShadow = netMesh.receiveShadow = true;
  netMesh.userData.farShadow = false;
  root.add(netMesh);
  kit.lod.register(netMesh, 260);
  kit.lightPools(pools, root);
  return { landing };
}
