// The room around the walnut desk: slat wall, pinboard, shelf, pegboard, books, window.
import * as THREE from 'three';
import { V, col, rng, mesh, roundedBox, tube, instanced, canvasTexture, procMaterial, clock, DUR } from '../common.js';
import { DESK } from '../layout.js';
import { lathe, rod, coil, slab, roundRect } from '../kit.js';
import { study, sticky, spine, digits, scrawl } from './draw.js';

const WALL = -5.55;
const picture = (map, roughness = 0.6) => new THREE.MeshStandardMaterial({ map, roughness });
const warm = (k) => new THREE.MeshBasicMaterial({ color: col('#ffb461', k) });

function walls(scene, M) {
  const plaster = new THREE.MeshStandardMaterial({ color: col('#232a38'), roughness: 0.93, normalMap: M.sets.plaster.normalMap, map: M.sets.plaster.map });
  mesh(scene, new THREE.PlaneGeometry(220, 120), plaster, { p: [0, 40, WALL], cast: false });
  mesh(scene, roundedBox(220, 0.35, 0.3, 0.05), M.wood, { p: [0, -1.1, WALL + 0.15], cast: false });

  // acoustic slats on dark felt behind the desk
  const X0 = -10.5, X1 = 8.35, felt = new THREE.MeshStandardMaterial({ color: col('#0e0d0f'), roughness: 1, normalMap: M.sets.paper.normalMap });
  mesh(scene, new THREE.PlaneGeometry(X1 - X0, 24), felt, { p: [(X0 + X1) / 2, 4, WALL + 0.04], cast: false });
  const geo = roundedBox(0.2, 24, 0.16, 0.025, 2);
  const p = geo.attributes.position, uv = geo.attributes.uv;
  for (let i = 0; i < p.count; i++) uv.setXY(i, p.getY(i) * 0.11, (p.getX(i) + p.getZ(i)) * 1.1);
  const R = rng(5);
  const slats = [];
  for (let x = X0 + 0.14; x < X1; x += 0.34) slats.push({ p: V(x, 4, WALL + 0.13), c: col('#ffffff', 0.55 + R() * 0.65) });
  instanced(scene, geo, new THREE.MeshStandardMaterial({ map: M.sets.plank.map, normalMap: M.sets.plank.normalMap, roughness: 0.55 }), slats, { cast: true });
  mesh(scene, roundedBox(0.14, 24, 0.3, 0.02), M.brass, { p: [X0, 4, WALL + 0.17] });
}

function stringLights(scene, M) {
  const hooks = [-10.4, -6.1, -2.0, 2.2, 5.3]; // ends beside the wall clock, not across its face
  const bulbs = [], caps = [];
  const R = rng(17);
  for (let h = 0; h < hooks.length - 1; h++) {
    const a = hooks[h], b = hooks[h + 1];
    const point = (t) => V(a + (b - a) * t, 7.15 - 0.55 * 4 * t * (1 - t), WALL + 0.42 + 0.1 * Math.sin(t * Math.PI));
    mesh(scene, tube(Array.from({ length: 9 }, (_, i) => point(i / 8)), 0.014, 32, 5), M.black, { cast: false });
    const n = Math.round((b - a) / 0.55);
    for (let i = 0; i < n; i++) {
      const q = point((i + 0.5) / n);
      caps.push({ p: V(q.x, q.y - 0.045, q.z), s: [0.034, 0.07, 0.034] });
      bulbs.push({ p: V(q.x, q.y - 0.13, q.z), s: [0.046, 0.062, 0.046], c: col('#ffab57', 3.5 + R() * 2.5) });
    }
  }
  instanced(scene, new THREE.CylinderGeometry(1, 1, 1, 10), M.gunmetal, caps);
  instanced(scene, new THREE.SphereGeometry(1, 14, 10), new THREE.MeshBasicMaterial(), bulbs);
}

function pinboard(scene, M) {
  const x = -7.35, y = 3.75, w = 4.1, h = 4.5, z = WALL + 0.36;
  mesh(scene, slab(roundRect(w + 0.3, h + 0.3, 0.12), 0.16, 0.03), M.wood, { p: [x, y, z - 0.07] });
  const face = M.cork.clone();
  mesh(scene, new THREE.PlaneGeometry(w, h), face, { p: [x, y, z + 0.02], cast: false });
  const R = rng(23);
  const pins = [];
  const pin = (px, py, color) => {
    mesh(scene, new THREE.SphereGeometry(0.07, 20, 14), M.gloss(color, 0.2), { p: [px, py, z + 0.14] });
    mesh(scene, new THREE.CylinderGeometry(0.022, 0.04, 0.07, 12), M.gloss(color, 0.2), { p: [px, py, z + 0.085], r: [Math.PI / 2, 0, 0] });
    pins.push(V(px, py, z + 0.1));
  };
  const card = (map, px, py, cw, ch, rz, lift = 0.045, color) => {
    const g = new THREE.PlaneGeometry(cw, ch, 8, 8);
    const p = g.attributes.position;
    const lx = R() < 0.5 ? -1 : 1;
    for (let i = 0; i < p.count; i++) p.setZ(i, 0.06 * Math.pow(Math.max(0, (p.getX(i) / cw) * lx - p.getY(i) / ch), 3));
    g.computeVertexNormals();
    mesh(scene, g, new THREE.MeshStandardMaterial({ map, roughness: 0.7, side: THREE.DoubleSide }), { p: [px, py, z + lift + R() * 0.008], r: [0, 0, rz] });
    pin(px + (R() - 0.5) * 0.15, py + ch / 2 - 0.14, color ?? ['#b3262b', '#2a63a8', '#d6a52c', '#2f7a4a'][Math.floor(R() * 4)]);
  };
  const cards = canvasTexture(512, 320, (g, cw, ch) => {
    const r = rng(81);
    g.fillStyle = '#ece5d4'; g.fillRect(0, 0, cw, ch);
    g.strokeStyle = '#c4564a'; g.lineWidth = 3; g.beginPath(); g.moveTo(0, 70); g.lineTo(cw, 70); g.stroke();
    g.strokeStyle = '#7c93b8'; g.lineWidth = 2; for (let py = 120; py < ch; py += 48) { g.beginPath(); g.moveTo(0, py); g.lineTo(cw, py); g.stroke(); }
    g.strokeStyle = '#22304f'; g.lineWidth = 4; scrawl(g, r, 30, 54, 330, 34);
    g.lineWidth = 3; for (let py = 114; py < ch; py += 48) scrawl(g, r, 30, py, 250 + r() * 200, 26);
  });
  card(study(3, 0), x - 1.2, y + 1.2, 1.15, 1.34, 0.06);
  card(study(4, 1), x + 0.2, y + 1.38, 1.1, 1.28, -0.05);
  card(study(5, 2), x + 1.38, y + 0.85, 1.0, 1.17, 0.09);
  card(study(6, 3), x - 1.3, y - 0.36, 1.02, 1.19, -0.08);
  card(study(7, 4), x + 1.15, y - 0.75, 1.15, 1.34, 0.04);
  card(cards, x + 0.02, y - 0.02, 1.35, 0.85, 0.03, 0.06);
  card(sticky(12, '#9fd8c4'), x - 0.1, y - 1.02, 0.7, 0.7, 0.12, 0.07);
  card(sticky(15, '#f4d35e'), x - 1.45, y - 1.6, 0.74, 0.74, -0.04);
  card(cards, x - 0.02, y - 1.78, 1.2, 0.76, -0.1, 0.055);
  for (const [a, b] of [[0, 5], [5, 2], [5, 4], [5, 3], [1, 5]]) {
    const from = pins[a], to = pins[b];
    mesh(scene, tube([from, from.clone().lerp(to, 0.5).add(V(0, -0.08, 0.05)), to], 0.008, 20, 5), M.gloss('#a8202a', 0.5), { cast: true });
  }
  // brass picture light over the board
  rod(scene, V(x, y + h / 2 + 0.5, WALL + 0.2), V(x, y + h / 2 + 0.62, WALL + 0.95), 0.035, M.brass);
  mesh(scene, new THREE.CylinderGeometry(0.14, 0.14, 1.9, 32, 1, false, 0, Math.PI), M.brass, { p: [x, y + h / 2 + 0.62, WALL + 1.0], r: [0, 0, Math.PI / 2] });
  mesh(scene, new THREE.BoxGeometry(1.75, 0.03, 0.14), warm(3.2), { p: [x, y + h / 2 + 0.58, WALL + 1.0], cast: false });
}

function succulent(scene, M, at, scale, seed) {
  const R = rng(seed);
  mesh(scene, lathe([[0, 0], [0.2, 0], [0.27, 0.36], [0.29, 0.4], [0.25, 0.42], [0.23, 0.36], [0, 0.34]], 32), M.terracotta, { p: at, s: scale });
  const petal = new THREE.SphereGeometry(1, 10, 6);
  petal.scale(0.055, 0.032, 0.17); petal.translate(0, 0, 0.15);
  const list = [];
  for (let i = 0; i < 34; i++) {
    const k = i / 34, yaw = i * 2.39996;
    const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(-0.25 - k * 1.05, yaw, 0, 'YXZ'));
    list.push({ p: V(at.x, at.y + (0.38 + k * 0.07) * scale, at.z), q, s: scale * (1.05 - k * 0.5), c: col(k > 0.75 ? '#a8566a' : '#5c8a6a', 0.75 + R() * 0.5) });
  }
  instanced(scene, petal, new THREE.MeshPhysicalMaterial({ roughness: 0.45, clearcoat: 0.4 }), list, { cast: true });
}

function shelf(scene, M) {
  const y = 6.28, z = WALL + 0.7;
  mesh(scene, roundedBox(7.0, 0.14, 0.95, 0.035), M.wood, { p: [0, y, z] });
  for (const x of [-3.0, 3.0]) {
    rod(scene, V(x, y - 0.08, z + 0.3), V(x, y - 0.6, WALL + 0.24), 0.035, M.brass);
    rod(scene, V(x, y - 0.6, WALL + 0.24), V(x, y - 0.08, WALL + 0.24), 0.035, M.brass);
  }
  const top = y + 0.07;
  succulent(scene, M, V(-2.9, top, z), 0.85, 4);
  succulent(scene, M, V(2.95, top, z), 0.7, 9);
  const R = rng(33);
  let x = -2.25;
  for (let i = 0; i < 7; i++) {
    const w = 0.13 + R() * 0.13, h = 0.62 + R() * 0.42, map = spine(i * 5 + 1);
    const b = mesh(scene, roundedBox(w, h, 0.6, 0.016, 2), M.plain('#17130f', 0.7), { p: [x + w / 2, top + h / 2, z] });
    mesh(b, new THREE.PlaneGeometry(w * 0.94, h * 0.98), picture(map), { p: [0, 0, 0.3015], cast: false });
    x += w + 0.012;
  }
  // brass armillary sphere
  const a = V(0.35, top + 0.52, z);
  mesh(scene, lathe([[0, 0], [0.2, 0], [0.16, 0.05], [0.05, 0.09], [0.035, 0.2], [0, 0.2]], 32), M.brass, { p: [a.x, top, a.z] });
  for (const [rx, ry] of [[0, 0], [Math.PI / 2, 0], [0.6, 1.1], [1.1, -0.5]]) mesh(scene, new THREE.TorusGeometry(0.34, 0.013, 8, 80), M.brass, { p: a, r: [rx, ry, 0] });
  mesh(scene, new THREE.SphereGeometry(0.09, 32, 20), M.gloss('#14386b', 0.15), { p: a });
  // an old rangefinder
  const cam = V(1.55, top + 0.24, z + 0.05);
  mesh(scene, roundedBox(0.86, 0.46, 0.34, 0.07), M.leather, { p: cam });
  mesh(scene, roundedBox(0.87, 0.13, 0.35, 0.04), M.steel, { p: [cam.x, cam.y + 0.2, cam.z] });
  mesh(scene, lathe([[0, 0], [0.17, 0], [0.17, 0.08], [0.145, 0.09], [0.145, 0.2], [0.12, 0.21], [0, 0.21]], 40), M.gunmetal, { p: [cam.x - 0.05, cam.y - 0.03, cam.z + 0.17], r: [Math.PI / 2, 0, 0] });
  mesh(scene, new THREE.SphereGeometry(0.1, 32, 20), M.gloss('#101c38', 0.02, { metalness: 0.5 }), { p: [cam.x - 0.05, cam.y - 0.03, cam.z + 0.36], s: [1, 1, 0.35] });
  mesh(scene, new THREE.CylinderGeometry(0.055, 0.055, 0.07, 20), M.brass, { p: [cam.x + 0.27, cam.y + 0.3, cam.z] });
  // dried grass in a bottle
  const v = V(2.25, top, z);
  mesh(scene, lathe([[0, 0], [0.15, 0], [0.19, 0.12], [0.19, 0.36], [0.07, 0.52], [0.055, 0.72], [0.075, 0.74]], 40), M.gloss('#25555a', 0.06, { side: THREE.DoubleSide }), { p: v });
  const seeds = [];
  for (let i = 0; i < 13; i++) {
    const a0 = R() * 6.28, reach = 0.12 + R() * 0.42, h = 1.15 + R() * 0.55;
    const tip = V(v.x + Math.cos(a0) * reach, v.y + h, v.z + Math.sin(a0) * reach * 0.5);
    mesh(scene, tube([V(v.x, v.y + 0.5, v.z), V(v.x + Math.cos(a0) * reach * 0.25, v.y + h * 0.75, v.z), tip], 0.006, 16, 4), M.plain('#9a7c4c', 0.8), { cast: false });
    for (let k = 0; k < 9; k++) seeds.push({ p: tip.clone().add(V((R() - 0.5) * 0.09, -k * 0.028, (R() - 0.5) * 0.06)), r: [R(), R(), (R() - 0.5) * 1.4], s: [0.014, 0.04, 0.014] });
  }
  instanced(scene, new THREE.SphereGeometry(1, 6, 4), M.plain('#c8a468', 0.75), seeds);
}

function pegboard(scene, M) {
  const x = 6.5, y = 3.55, w = 3.4, h = 4.4, z = WALL + 0.38;
  mesh(scene, slab(roundRect(w, h, 0.18), 0.1, 0.02), M.plain('#2c2f36', 0.55, 0.35), { p: [x, y, z - 0.05] });
  const holes = [];
  for (let i = 0; i < 14; i++) for (let j = 0; j < 18; j++) holes.push({ p: V(x - w / 2 + 0.2 + i * (w - 0.4) / 13, y - h / 2 + 0.2 + j * (h - 0.4) / 17, z + 0.002), s: 0.028 });
  instanced(scene, new THREE.CircleGeometry(1, 12), new THREE.MeshBasicMaterial({ color: col('#030303') }), holes);
  const peg = (px, py, len = 0.32) => { rod(scene, V(px, py, z), V(px, py, z + len), 0.03, M.brass, 10); mesh(scene, new THREE.SphereGeometry(0.045, 10, 8), M.brass, { p: [px, py, z + len] }); };

  // headphones over two pegs
  const hx = x - 0.5, hy = y + 0.45;
  peg(hx - 0.2, hy + 0.7, 0.4); peg(hx + 0.2, hy + 0.7, 0.4);
  const band = new THREE.TorusGeometry(0.72, 0.07, 14, 64, Math.PI);
  mesh(scene, band, M.leather, { p: [hx, hy, z + 0.3] });
  mesh(scene, new THREE.TorusGeometry(0.79, 0.022, 8, 64, Math.PI), M.steel, { p: [hx, hy, z + 0.3] });
  for (const s of [-1, 1]) {
    rod(scene, V(hx + s * 0.75, hy + 0.05, z + 0.3), V(hx + s * 0.74, hy - 0.5, z + 0.3), 0.035, M.steel);
    mesh(scene, lathe([[0, -0.14], [0.24, -0.14], [0.34, -0.08], [0.36, 0.06], [0.3, 0.1], [0, 0.1]], 48), M.gunmetal, { p: [hx + s * 0.74, hy - 0.68, z + 0.3], r: [0, 0, s * Math.PI / 2], s: [1.12, 1, 1] });
    mesh(scene, new THREE.TorusGeometry(0.25, 0.11, 16, 48), M.leather, { p: [hx + s * 0.57, hy - 0.68, z + 0.3], r: [0, Math.PI / 2, 0], s: [1, 1.12, 0.8] });
    mesh(scene, new THREE.TorusGeometry(0.16, 0.014, 8, 40), M.brass, { p: [hx + s * 0.885, hy - 0.68, z + 0.3], r: [0, Math.PI / 2, 0] });
  }
  // steel rule and a roll of tape
  const rule = canvasTexture(64, 1024, (g, cw, ch) => {
    g.fillStyle = '#c9ccd1'; g.fillRect(0, 0, cw, ch); g.fillStyle = '#22252b';
    for (let i = 0; i < 100; i++) g.fillRect(0, 12 + i * 10, i % 10 === 0 ? 34 : i % 5 === 0 ? 24 : 14, 2);
  });
  peg(x + 0.85, y + 1.85, 0.14);
  mesh(scene, new THREE.BoxGeometry(0.22, 2.6, 0.02), new THREE.MeshStandardMaterial({ map: rule, metalness: 0.8, roughness: 0.32 }), { p: [x + 0.85, y + 0.6, z + 0.07], r: [0, 0, 0.02] });
  peg(x + 1.35, y + 0.4);
  mesh(scene, new THREE.TorusGeometry(0.28, 0.095, 12, 40), M.gloss('#c9a23c', 0.35), { p: [x + 1.35, y + 0.08, z + 0.18] });
  // a coil of cable
  peg(x + 1.2, y + 1.5);
  for (let i = 0; i < 4; i++) mesh(scene, new THREE.TorusGeometry(0.36 + (i % 2) * 0.02, 0.028, 8, 56), M.rubber, { p: [x + 1.2 + (i - 1.5) * 0.015, y + 1.13, z + 0.12 + i * 0.045], s: [1, 1.1, 1] });
  // little ledge with a plant and two tins
  mesh(scene, roundedBox(2.4, 0.09, 0.55, 0.025), M.wood, { p: [x - 0.1, y - 1.45, z + 0.28] });
  succulent(scene, M, V(x - 0.9, y - 1.405, z + 0.28), 0.9, 14);
  for (const [dx, color, tall] of [[0.1, '#8d2f22', 0.55], [0.55, '#1f4f66', 0.42]]) {
    mesh(scene, new THREE.CylinderGeometry(0.19, 0.19, tall, 40), M.gloss(color, 0.35, { metalness: 0.5 }), { p: [x + dx, y - 1.405 + tall / 2, z + 0.28] });
    for (const k of [0.02, tall - 0.02]) mesh(scene, new THREE.TorusGeometry(0.19, 0.012, 8, 48), M.steel, { p: [x + dx, y - 1.405 + k, z + 0.28], r: [Math.PI / 2, 0, 0] });
  }
  // the clock says why the coffee: a quarter past two
  const face = canvasTexture(512, 512, (g, s) => {
    const c = s / 2;
    g.fillStyle = '#efe8d8'; g.fillRect(0, 0, s, s);
    g.strokeStyle = '#241c14';
    for (let i = 0; i < 60; i++) { const a = (i / 60) * Math.PI * 2, r0 = i % 5 ? 222 : 196; g.lineWidth = i % 5 ? 3 : 11; g.beginPath(); g.moveTo(c + Math.sin(a) * r0, c - Math.cos(a) * r0); g.lineTo(c + Math.sin(a) * 236, c - Math.cos(a) * 236); g.stroke(); }
    const hand = (a, len, width, color) => { g.strokeStyle = color; g.lineWidth = width; g.lineCap = 'round'; g.beginPath(); g.moveTo(c - Math.sin(a) * 30, c + Math.cos(a) * 30); g.lineTo(c + Math.sin(a) * len, c - Math.cos(a) * len); g.stroke(); };
    hand((2.233 / 12) * Math.PI * 2, 126, 20, '#161210'); hand((14 / 60) * Math.PI * 2, 186, 13, '#161210'); hand(3.9, 200, 5, '#b3262b');
    g.fillStyle = '#b3262b'; g.beginPath(); g.arc(c, c, 14, 0, 7); g.fill();
  });
  const clockAt = V(x - 0.1, y + h / 2 + 1.1, WALL + 0.34);
  mesh(scene, lathe([[0, 0], [0.86, 0], [0.9, 0.08], [0.88, 0.2], [0.78, 0.24], [0.74, 0.14], [0, 0.14]], 80), M.brass, { p: [clockAt.x, clockAt.y, clockAt.z - 0.12], r: [Math.PI / 2, 0, 0] });
  mesh(scene, new THREE.CircleGeometry(0.75, 64), picture(face, 0.14), { p: [clockAt.x, clockAt.y, clockAt.z + 0.03], cast: false });
}

function prints(scene, M) {
  const art = (seed, a, b) => canvasTexture(512, 640, (g, w, h) => {
    const r = rng(seed);
    g.fillStyle = '#e8e0cf'; g.fillRect(0, 0, w, h);
    g.fillStyle = a; g.fillRect(44, 44, w - 88, h - 150);
    for (let i = 0; i < 34; i++) {
      g.strokeStyle = b; g.globalAlpha = 0.15 + r() * 0.55; g.lineWidth = 1 + r() * 5;
      g.beginPath(); g.arc(w / 2, h * 0.55, 18 + i * 8, Math.PI * (1 + r() * 0.2), Math.PI * (2 - r() * 0.2)); g.stroke();
    }
    g.globalAlpha = 1; g.fillStyle = '#e8b36a'; g.beginPath(); g.arc(w / 2, h * 0.3, 62, 0, 7); g.fill();
    g.strokeStyle = '#3a3128'; g.lineWidth = 3; scrawl(g, r, 150, h - 56, 240, 30);
  });
  for (const [x, y, w, h, seed, a, b] of [[-5.2, 9.5, 3, 3.8, 5, '#16233b', '#e6d3ac'], [3.6, 9.6, 2.6, 3.2, 9, '#3b1a16', '#f0c98a'], [-0.9, 10.1, 3.4, 2.9, 12, '#10302c', '#d8c79a']]) {
    mesh(scene, slab(roundRect(w + 0.3, h + 0.3, 0.05), 0.22, 0.04), M.brass, { p: [x, y, WALL + 0.33] });
    mesh(scene, new THREE.PlaneGeometry(w, h), picture(art(seed, a, b), 0.45), { p: [x, y, WALL + 0.445], cast: false });
    mesh(scene, roundedBox(1.5, 0.18, 0.4, 0.08), M.brass, { p: [x, y + h / 2 + 0.55, WALL + 0.75], cast: false });
    mesh(scene, new THREE.BoxGeometry(1.35, 0.03, 0.22), warm(2.8), { p: [x, y + h / 2 + 0.44, WALL + 0.77], cast: false });
  }
}

function library(scene, M) {
  const R = rng(101);
  const variants = Array.from({ length: 12 }, (_, i) => {
    const map = spine(i);
    return new THREE.MeshStandardMaterial({ map, roughness: 0.6, normalMap: M.sets.paper.normalMap, normalScale: new THREE.Vector2(0.3, 0.3) });
  });
  const unit = roundedBox(1, 1, 1, 0.045, 2);
  const p = unit.attributes.position, n = unit.attributes.normal, uv = unit.attributes.uv;
  for (let i = 0; i < p.count; i++) {
    if (n.getZ(i) > 0.6) uv.setXY(i, p.getX(i) + 0.5, p.getY(i) + 0.5);
    else uv.setXY(i, 0.5, 0.04 + 0.01 * (p.getY(i) + 0.5));
  }
  const lists = variants.map(() => []);
  const pages = [];
  for (const [x0, x1, y] of [[-21, -10.9, -0.6], [-21, -10.9, 3.2], [-21, -10.9, 7.4], [-21, -10.9, 11.6], [19.6, 30, -0.6], [19.6, 30, 3.2], [19.6, 30, 7.4], [19.6, 30, 11.6]]) {
    mesh(scene, roundedBox(x1 - x0, 0.3, 1.8, 0.05), M.wood, { p: [(x0 + x1) / 2, y, -4.6] });
    for (const sx of [x0, x1]) mesh(scene, roundedBox(0.28, 3.9, 1.8, 0.05), M.wood, { p: [sx, y + 1.9, -4.6] });
    let x = x0 + 0.3;
    while (x < x1 - 0.6) {
      if (R() < 0.06) {
        if (R() < 0.6) succulent(scene, M, V(x + 0.55, y + 0.15, -4.4), 1.6, Math.floor(R() * 99));
        else mesh(scene, lathe([[0, 0], [0.3, 0], [0.46, 0.4], [0.4, 0.9], [0.15, 1.15], [0.2, 1.4]], 32), M.gloss('#39606b', 0.15, { side: THREE.DoubleSide }), { p: [x + 0.55, y + 0.15, -4.4] });
        x += 1.15; continue;
      }
      const w = 0.2 + R() * 0.3, h = 1.7 + R() * 1.3, lean = R() < 0.05 ? 0.16 : 0, d = 1.0 + R() * 0.3, z = -4.5 - R() * 0.22;
      lists[Math.floor(R() * variants.length)].push({ p: V(x + w / 2, y + 0.15 + h / 2, z), s: [w, h, d], r: [0, 0, lean] });
      if (!lean) pages.push({ p: V(x + w / 2, y + 0.15 + h + 0.004, z - 0.04), s: [w * 0.8, 0.012, d * 0.84] });
      x += w + 0.014 + (lean ? 0.25 : 0);
    }
  }
  lists.forEach((list, i) => instanced(scene, unit, variants[i], list, { cast: true }));
  instanced(scene, new THREE.BoxGeometry(1, 1, 1), M.plain('#c9bb98', 0.9), pages);
}

const CITY = /* glsl */ `
  varying vec2 vUv; uniform float uTime;
  float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
  float vn(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
  void main(){
    float aspect = 9.0/10.5;
    vec3 c = mix(vec3(0.085,0.05,0.085), vec3(0.004,0.008,0.028), smoothstep(0.15,0.85,vUv.y));
    float cloud = vn(vUv*vec2(4.0,9.0))*0.6 + vn(vUv*vec2(9.0,22.0))*0.4;
    c += vec3(0.05,0.035,0.05)*smoothstep(0.45,0.8,cloud)*smoothstep(0.35,0.7,vUv.y);
    vec2 st = vUv*vec2(90.0, 105.0); c += step(0.99, h(floor(st)))*step(length(fract(st)-0.5), 0.16)*smoothstep(0.6,0.8,vUv.y)*(1.0-smoothstep(0.4,0.75,cloud))*0.7;
    vec2 m = (vUv - vec2(0.72,0.82))*vec2(aspect,1.0);
    float moon = smoothstep(0.052,0.048,length(m));
    c = mix(c, vec3(0.9,0.92,1.0)*(0.75 + 0.35*vn(m*90.0)), moon);
    c += vec3(0.13,0.16,0.26)*exp(-length(m)*8.0);
    for (int l=0; l<4; l++) {
      float fl = float(l);
      float cols = 14.0 - fl*2.2;
      float x = vUv.x*cols + fl*3.7;
      float id = floor(x), fx = fract(x);
      float top = 0.40 - fl*0.075 + (h(vec2(id, fl)) - 0.5)*0.24;
      top += step(0.55, h(vec2(id, fl+9.0)))*step(0.22, fx)*step(fx, 0.78)*0.035;
      float mast = step(0.8, h(vec2(id, fl+4.0)))*step(abs(fx-0.5), 0.015)*step(vUv.y, top+0.1);
      if ((vUv.y < top && fx > 0.04) || mast > 0.5) {
        c = mix(vec3(0.055,0.038,0.07), vec3(0.003,0.004,0.01), fl/3.0);
        vec2 w = vec2(fx*(5.0 + fl), vUv.y*(70.0 - fl*9.0));
        vec2 cell = floor(w), f = fract(w);
        float on = step(0.66 - 0.1*h(vec2(id, 3.0)), h(cell + id*13.0 + fl*31.0))*step(0.2, h(vec2(cell.y, id)));
        float box = smoothstep(0.18,0.26,f.x)*smoothstep(0.86,0.78,f.x)*smoothstep(0.26,0.36,f.y)*smoothstep(0.82,0.72,f.y);
        vec3 lamp = mix(vec3(1.0,0.56,0.2), vec3(0.5,0.72,1.0), step(0.76, h(cell.yx + fl)));
        c += lamp*on*box*(0.55 + 0.6*h(cell + 5.0))*(0.45 + fl*0.18);
        c += vec3(1.0,0.12,0.08)*step(top+0.09, vUv.y)*mast*(1.5 + 1.5*step(0.5, fract(uTime/${DUR.toFixed(1)}*30.0 + id*0.37)));
      }
      c += vec3(0.07,0.035,0.045)*exp(-pow((vUv.y - 0.06 - fl*0.02)*9.0, 2.0))*0.5;
    }
    gl_FragColor = vec4(c, 1.0);
  }`;

// Beads and runs of rain on the pane: each catches a little of the light below it.
const RAIN = /* glsl */ `
  varying vec2 vUv; uniform float uTime;
  float h(vec2 p){ return fract(sin(dot(p, vec2(269.5,183.3)))*43758.5453); }
  void main(){
    float a = 0.0, glint = 0.0;
    for (int l=0; l<2; l++) {
      vec2 grid = l == 0 ? vec2(34.0, 40.0) : vec2(70.0, 82.0);
      vec2 w = vUv*grid; vec2 id = floor(w), f = fract(w) - 0.5;
      float r = h(id + float(l)*17.0);
      if (r > 0.62) {
        vec2 o = (vec2(h(id+3.0), h(id+7.0)) - 0.5)*0.5;
        float rad = 0.08 + 0.2*fract(r*13.0);
        float d = length((f - o)*vec2(1.0, 0.85));
        float drop = smoothstep(rad, rad*0.7, d);
        a = max(a, drop*0.55);
        glint = max(glint, smoothstep(rad*0.5, 0.0, length(f - o + vec2(0.0, rad*0.45))));
      }
    }
    // a few drops running, a whole number of times per loop
    float cx = floor(vUv.x*16.0), s = h(vec2(cx, 5.0));
    float head = fract(s - uTime/${DUR.toFixed(1)}*(2.0 + floor(s*4.0)));
    float dx = abs(fract(vUv.x*16.0) - 0.5 - sin(vUv.y*40.0 + s*30.0)*0.06);
    float trail = smoothstep(0.09, 0.02, dx)*smoothstep(0.0, 0.01, vUv.y - head)*smoothstep(0.22, 0.0, vUv.y - head)*step(0.55, h(vec2(cx, 9.0)));
    a = max(a, trail*0.35);
    vec3 c = vec3(0.16,0.2,0.3) + glint*vec3(1.0,0.8,0.55)*0.9;
    gl_FragColor = vec4(c, max(a, glint*0.8));
  }`;

function windowAndCurtain(scene, M) {
  const x = 13.7, y = 7.2, w = 8.6, h = 10.5;
  const shader = (fragmentShader, extra = {}) => new THREE.ShaderMaterial({ uniforms: { uTime: clock }, vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }', fragmentShader, ...extra });
  mesh(scene, new THREE.PlaneGeometry(w, h), shader(CITY), { p: [x, y, WALL + 0.06], cast: false, receive: false });
  mesh(scene, new THREE.PlaneGeometry(w, h), shader(RAIN, { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }),
    { p: [x, y, WALL + 0.1], cast: false, receive: false });
  for (const [px, py, pw, ph, d] of [[x, y + h / 2 + 0.17, w + 0.7, 0.34, 0.45], [x, y - h / 2 - 0.2, w + 1.0, 0.4, 0.9], [x - w / 2 - 0.17, y, 0.34, h + 0.1, 0.45], [x + w / 2 + 0.17, y, 0.34, h + 0.1, 0.45], [x, y, 0.16, h, 0.24], [x, y + 1.6, w, 0.14, 0.24]]) {
    mesh(scene, roundedBox(pw, ph, d, 0.045), M.wood, { p: [px, py, WALL + d / 2], cast: false });
  }
  mesh(scene, roundedBox(0.09, 0.5, 0.12, 0.04), M.brass, { p: [x - 0.35, y - 1.0, WALL + 0.3] });
  // a heavy curtain gathered to the right
  const cloth = new THREE.PlaneGeometry(3.4, 15.5, 90, 40);
  const p = cloth.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const u = p.getX(i) / 3.4 + 0.5, v = p.getY(i) / 15.5 + 0.5;
    const tie = 1 - 0.38 * Math.exp(-Math.pow((v - 0.36) * 9, 2));
    p.setX(i, (u - 0.5) * 3.4 * tie + 1.7 * (1 - tie));
    p.setZ(i, Math.sin(u * 38 + Math.sin(v * 3) * 0.8) * 0.24 * (0.7 + 0.3 * tie));
  }
  cloth.computeVertexNormals();
  mesh(scene, cloth, new THREE.MeshPhysicalMaterial({ color: col('#3a1820'), roughness: 0.9, sheen: 1, sheenColor: col('#b04a55'), sheenRoughness: 0.5, side: THREE.DoubleSide, normalMap: M.sets.paper.normalMap }),
    { p: [x + w / 2 + 0.7, y - 1.3, WALL + 0.75] });
  rod(scene, V(x - w / 2 - 0.8, y + h / 2 + 0.65, WALL + 0.8), V(x + w / 2 + 3, y + h / 2 + 0.65, WALL + 0.8), 0.09, M.brass);
  mesh(scene, new THREE.TorusGeometry(0.62, 0.07, 10, 40), M.brass, { p: [x + w / 2 + 1.3, y - 3.4, WALL + 0.9], r: [Math.PI / 2, 0, 0], s: [1.3, 0.7, 1] });
}

function floorAndLamps(scene, M) {
  const floor = procMaterial({ color: col('#ffffff'), roughness: 0.5 }, {
    key: 'floorboards',
    body: `float plank = floor(vW.x/2.2);
      float off = h31(vec3(plank, 3.0, 1.0))*17.0;
      float seg = floor((vW.z+off)/14.0);
      float tone = h31(vec3(plank, seg, 5.0));
      float g = fbm(vec3(vW.x*2.4, vW.z*0.18 + tone*20.0, 1.0));
      vec3 w = mix(vec3(0.022,0.012,0.007), vec3(0.075,0.036,0.017), g*1.2*(0.55+tone*0.8));
      float gap = smoothstep(0.012, 0.0, abs(fract(vW.x/2.2)-0.0)) + smoothstep(0.003,0.0,abs(fract((vW.z+off)/14.0)));
      diffuseColor.rgb = w*(1.0 - clamp(gap,0.0,1.0)*0.8);
      pRough = 0.38 + 0.25*g;`,
  });
  mesh(scene, new THREE.PlaneGeometry(220, 220), floor, { p: [0, DESK.floor, 40], r: [-Math.PI / 2, 0, 0], cast: false });
  const rug = procMaterial({ color: col('#ffffff'), roughness: 0.95 }, {
    key: 'rug',
    body: `vec2 q = vW.xz - vec2(0.0, 5.0);
      float b = max(abs(q.x)/13.0, abs(q.y)/9.0);
      vec3 base = vec3(0.06,0.012,0.012);
      float orn = step(0.5, fract(q.x*0.5 + abs(fract(q.y*0.5)-0.5)*2.0));
      if (b > 0.82) base = mix(vec3(0.16,0.09,0.035), vec3(0.025,0.03,0.07), orn);
      if (b > 0.93 || (b > 0.78 && b < 0.82)) base = vec3(0.2,0.13,0.06);
      float med = abs(fract(length(q*vec2(1.0,1.4))*0.45)-0.5);
      if (b < 0.78 && med < 0.08) base = vec3(0.12,0.06,0.025);
      float pile = vnoise(vec3(q*22.0, 0.0));
      diffuseColor.rgb = base * (0.75 + 0.5*mix(0.5, pile, aa(q.x*22.0)));
      pHeight = pile*0.02*aa(q.x*22.0);`,
  });
  mesh(scene, new THREE.PlaneGeometry(26, 18), rug, { p: [0, DESK.floor + 0.04, 5], r: [-Math.PI / 2, 0, 0], cast: false });

  const shade = new THREE.MeshBasicMaterial({ color: col('#ffb461', 2.4), side: THREE.DoubleSide });
  for (const [x, z] of [[-24.5, -2.5], [24, -1.5]]) {
    mesh(scene, new THREE.CylinderGeometry(0.11, 0.11, 14, 10), M.brass, { p: [x, -1, z], cast: false });
    mesh(scene, new THREE.CylinderGeometry(1.0, 1.7, 2.1, 40, 1, true), shade, { p: [x, 6.6, z], cast: false });
  }
}

export function buildRoom(scene, M) {
  walls(scene, M);
  stringLights(scene, M);
  pinboard(scene, M);
  shelf(scene, M);
  pegboard(scene, M);
  prints(scene, M);
  library(scene, M);
  windowAndCurtain(scene, M);
  floorAndLamps(scene, M);
}
