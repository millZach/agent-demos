// The crystal desk and everything on it, on the same coordinates as every other room.
import * as THREE from 'three';
import { V, col, rng, mesh, roundedBox, tube, instanced, canvasTexture, liquid, steam, bend, PI2, DUR } from '../common.js';
import { SCREEN, DESK, KB, KEYS, MUG, LAMP, MOUSE, screenZ } from '../layout.js';
import { lathe, rod, coil } from '../kit.js';
import { keyLegends } from '../props.js';
import { LineBatch } from '../lines.js';
import { hull, chamferBox, tableCut, prismCut, quartz, brilliant, facetDome, facets, moulding, curve } from './geo.js';
import { crystalMaterial, mirrorMaterial } from './materials.js';

const TINT = { walnut: '#ffab52', ink: '#5b93ff', marble: '#f2ecdf', vine: '#4fe6a2' };

/** Ordinary geometry for the crystal shader: no facet outlines to draw. */
export function smooth(geo) {
  geo.setAttribute('aEdge', new THREE.Float32BufferAttribute(new Float32Array(geo.attributes.position.count * 3).fill(1e4), 3));
  return geo;
}

const group = (parent, x, y, z, ry = 0) => {
  const g = new THREE.Group();
  g.position.set(x, y, z);
  g.rotation.y = ry;
  parent.add(g);
  return g;
};
const flatRail = (parent, a, b, paths, mat, p) => mesh(parent, moulding(a, b, paths), mat, { p, r: [-Math.PI / 2, 0, 0], cast: false });
/** Turns a geometry made along +y so that it runs from a to b. */
const between = (parent, geo, mat, a, b) => {
  const m = mesh(parent, geo, mat, { p: a });
  m.quaternion.setFromUnitVectors(V(0, 1, 0), b.clone().sub(a).normalize());
  return m;
};

export function makeStones(env) {
  const c = (o) => crystalMaterial(env, o);
  return {
    clear: c({ tint: '#d7e6ff', body: 0.30, cell: 3.2, gain: 1.5, edge: 1.1 }),
    bezel: c({ tint: '#cfdcff', body: 0.46, cell: 4.2, gain: 1.5, edge: 1.3, f0: 0.12 }),
    heavy: c({ tint: '#8f9cf0', body: 0.66, cell: 2.4, gain: 1.1, edge: 1.2 }),
    desk: c({ tint: '#454e9c', body: 0.93, cell: 0.55, inner: 0.35, gain: 0.15, edge: 0.4, veil: 0.28, f0: 0.055, fire: 0.5, spread: 0.02 }),
    leg: c({ tint: '#b9caff', body: 0.42, cell: 1.6, gain: 1.5, edge: 1.1 }),
    walnut: c({ tint: TINT.walnut, body: 0.62, cell: 7, gain: 1.35, edge: 1.0, glow: 0.10, fire: 0.55 }),
    ink: c({ tint: TINT.ink, body: 0.66, cell: 7, gain: 1.5, edge: 1.0, glow: 0.12, fire: 0.55 }),
    marble: c({ tint: TINT.marble, body: 0.55, cell: 7, gain: 1.1, edge: 1.0, glow: 0.06, fire: 0.55 }),
    vine: c({ tint: TINT.vine, body: 0.62, cell: 7, gain: 1.35, edge: 1.0, glow: 0.10, fire: 0.55 }),
    glassBack: c({ tint: '#d4e4ff', body: 0.07, cell: 4.5, gain: 2.0, edge: 0.15, side: THREE.BackSide, depthWrite: false, fire: 0.6 }),
    glass: c({ tint: '#e2eeff', body: 0.09, cell: 4.5, gain: 2.0, edge: 0.35, f0: 0.07 }),
    drift: c({ tint: '#bcd0ff', body: 0.34, cell: 1.6, gain: 0.8, edge: 0.7, fire: 0.8 }),
    ball: c({ tint: '#e6f0ff', body: 0.22, cell: 0.001, inner: 0.0, gain: 1.8, edge: 0, f0: 0.05, spread: 0.03 }),
    diamond: c({ tint: '#fff0d8', body: 0.42, cell: 3.4, gain: 2.2, edge: 1.4, f0: 0.14, fire: 1.3, spread: 0.08, glow: 0.12 }),
    gem: c({ tint: '#eef4ff', body: 0.55, cell: 14, gain: 2.0, edge: 1.0, f0: 0.15, fire: 1.2, spread: 0.08 }),
  };
}

// ---- monitor ---------------------------------------------------------------------------------
function monitor(scene, things, M, S) {
  const a = SCREEN.w / 2, b = SCREEN.h / 2, cy = SCREEN.cy;
  const curved = (paths, mat, opts = {}) => {
    const g = moulding(a, b, paths, { seg: 40, deform: (p) => { p.z += screenZ(p.x); }, ...opts });
    return mesh(scene, g, mat, { p: [0, cy, 0], cast: false });
  };
  // cut crystal bezel: every facet its own plane
  curved([[[0, -0.24], [0, 0.045]], [[0, 0.045], [0.07, 0.115]], [[0.07, 0.115], [0.13, 0.115]], [[0.13, 0.115], [0.23, 0.23]],
    [[0.23, 0.23], [0.31, 0.23]], [[0.31, 0.23], [0.43, 0.075]], [[0.43, 0.075], [0.43, -0.24]]], S.bezel);
  curved([curve([0.002, 0.052], [0.03, 0.088], 'bead', 6), curve([0.085, 0.117], [0.118, 0.145], 'bead', 6), curve([0.405, 0.108], [0.445, 0.098], 'bead', 6)], M.gold);
  const hw = a + 0.23, hh = b + 0.23;
  const pearls = [];
  for (const [n, len, horizontal] of [[64, hw, true], [36, hh, false]]) {
    for (let i = 1; i < n; i++) {
      const s = -len + (2 * len * i) / n;
      for (const side of [-1, 1]) {
        const x = horizontal ? s : side * (a + 0.27), y = horizontal ? side * (b + 0.27) : s;
        pearls.push({ p: V(x, cy + y, screenZ(x) + 0.232), s: i % 4 ? 0.014 : 0.026 });
      }
    }
  }
  instanced(scene, new THREE.SphereGeometry(1, 10, 8), M.gold, pearls);
  // set out on the corners: any further in and they would still be in view as the camera takes the glass
  const stone = brilliant(0.145);
  for (const sx of [-1, 1]) {
    for (const sy of [-1, 1]) {
      const x = sx * (a + 0.29), y = cy + sy * (b + 0.29), z = screenZ(x) + 0.21;
      mesh(scene, stone, S.diamond, { p: [x, y, z + 0.02], r: [Math.PI / 2, 0, 0], cast: false });
      mesh(scene, new THREE.TorusGeometry(0.153, 0.021, 10, 40), M.gold, { p: [x, y, z], cast: false });
      for (let i = 0; i < 8; i++) {
        const t = (i / 8) * PI2;
        mesh(scene, new THREE.SphereGeometry(0.024, 8, 6), M.gold, { p: [x + Math.cos(t) * 0.165, y + Math.sin(t) * 0.165, z + 0.012], cast: false });
      }
    }
  }
  // crest: three crystal points over a gilt shell
  const top = cy + b + 0.43;
  for (const [dx, h, lean] of [[0, 0.46, 0], [-0.2, 0.28, 0.35], [0.2, 0.28, -0.35], [-0.38, 0.17, 0.65], [0.38, 0.17, -0.65]]) {
    mesh(scene, quartz(0.095, h, 0.14), S.clear, { p: [dx, top, 0.02], r: [0, 0, lean], cast: false });
  }
  mesh(scene, new THREE.TorusGeometry(0.52, 0.045, 10, 64, Math.PI), M.gold, { p: [0, top - 0.02, 0.1], s: [1, 0.36, 1], cast: false });
  mesh(scene, chamferBox(1.16, 0.075, 0.22, 0.025), M.gold, { p: [0, top - 0.02, 0.07], cast: false });
  for (let i = 1; i < 8; i++) mesh(scene, new THREE.SphereGeometry(0.036, 10, 8), M.gold, { p: [Math.cos((i / 8) * Math.PI) * 0.52, top - 0.02 + Math.sin((i / 8) * Math.PI) * 0.19, 0.12], cast: false });
  const back = roundedBox(SCREEN.w + 0.75, SCREEN.h + 0.75, 0.14, 0.05, 2, 40);
  back.translate(0, cy, -0.34);
  mesh(scene, bend(back), M.obsidian);

  // stand: a hexagonal crystal column on a stepped, cut base
  mesh(things, prismCut(6, 0.40, 0.27, 1.5, 0.05), S.heavy, { p: [0, 0.3, -0.66] });
  for (const [y, r] of [[0.34, 0.41], [0.82, 0.34]]) mesh(things, new THREE.TorusGeometry(r, 0.035, 10, 48), M.gold, { p: [0, y, -0.66], r: [Math.PI / 2, 0, 0] });
  mesh(things, chamferBox(3.25, 0.17, 1.75, 0.07), M.obsidian, { p: [0, 0.088, -0.65] });
  mesh(things, chamferBox(2.3, 0.1, 1.2, 0.035), S.bezel, { p: [0, 0.21, -0.65] });
  flatRail(things, 1.46, 0.71, [curve([0, 0], [0.05, 0.03], 'bead', 6)], M.gold, [0, 0.175, -0.65]);
  flatRail(things, 0.98, 0.43, [curve([0, 0], [0.04, 0.025], 'bead', 6)], M.gold, [0, 0.262, -0.65]);
  for (const x of [-1.46, 1.46]) for (const z of [-1.36, 0.06]) mesh(things, brilliant(0.075), S.diamond, { p: [x, 0.2, z] });
}

// ---- the desk itself ---------------------------------------------------------------------------
function desk(scene, M, S) {
  const w = DESK.x1 - DESK.x0, d = DESK.z1 - DESK.z0, mz = (DESK.z0 + DESK.z1) / 2, t = DESK.thick;
  const top = mesh(scene, chamferBox(w, t, d, 0.15), S.desk, { p: [0, -t / 2, mz], cast: false });
  top.renderOrder = -1;
  // gilt stringing let into the glass, and a bright rail round the waist of the slab
  flatRail(scene, w / 2 - 0.42, d / 2 - 0.42, [curve([0, 0], [0.06, 0.014], 'bead', 6)], M.gold, [0, 0.001, mz]);
  flatRail(scene, w / 2 - 0.58, d / 2 - 0.58, [curve([0, 0], [0.022, 0.008], 'bead', 4)], M.gold, [0, 0.001, mz]);
  flatRail(scene, w / 2 - 0.02, d / 2 - 0.02, [[[0, 0], [0.06, 0.05], [0.06, -0.05], [0, 0]]], M.gold, [0, -t / 2, mz]);
  const beads = [];
  for (let x = DESK.x0 + 0.35; x <= DESK.x1 - 0.3; x += 0.2) beads.push({ p: V(x, -t / 2, DESK.z1 + 0.07), s: 0.032 });
  instanced(scene, new THREE.SphereGeometry(1, 10, 8), M.gold, beads);
  const corner = [];
  for (const sx of [-1, 1]) {
    for (const sz of [-1, 1]) {
      const x = sx * (w / 2 - 0.5), z = mz + sz * (d / 2 - 0.5);
      for (let k = 0; k < 3; k++) mesh(scene, new THREE.TorusGeometry(0.09 + k * 0.07, 0.008, 6, 40), M.gold, { p: [x, 0.004, z], r: [Math.PI / 2, 0, 0], cast: false });
      corner.push({ p: V(x, 0.02, z), s: 0.07 });
      mesh(scene, brilliant(0.17), S.diamond, { p: [sx * (w / 2 - 0.02), -t / 2, mz + sz * (d / 2 - 0.02)], r: [sz * Math.PI / 2, 0, 0], cast: false });
    }
  }
  instanced(scene, brilliant(1), S.diamond, corner);

  // legs: long quartz spindles with gold collars
  for (const x of [-8.1, 8.1]) {
    for (const z of [-1.8, 4.5]) {
      mesh(scene, prismCut(6, 0.2, 0.46, 5.9, 0.05), S.leg, { p: [x, -6.5, z] });
      mesh(scene, quartz(0.2, 0.05, 1.25), S.leg, { p: [x, -6.5, z], r: [Math.PI, 0, 0] });
      mesh(scene, prismCut(8, 0.5, 0.6, 0.24, 0.05), M.gold, { p: [x, -t - 0.24, z] });
      for (const [y, r] of [[-1.05, 0.47], [-1.25, 0.45], [-6.45, 0.22], [-4.0, 0.34]]) mesh(scene, new THREE.TorusGeometry(r, 0.04, 10, 40), M.gold, { p: [x, y, z], r: [Math.PI / 2, 0, 0] });
    }
    rod(scene, V(x, -4.0, -1.8), V(x, -4.0, 4.5), 0.07, M.gold);
  }
  rod(scene, V(-8.1, -4.0, 1.35), V(8.1, -4.0, 1.35), 0.07, M.gold);
  // a chandelier of points hanging under the glass
  const R = rng(91);
  const kinds = [S.clear, S.ink, S.walnut, S.marble, S.vine];
  const point = quartz(1, 4.2, 1.8, 0.25);
  const lists = kinds.map(() => []);
  const wires = [];
  for (let i = 0; i < 90; i++) {
    const r = Math.sqrt(R()), a = R() * PI2;
    const x = Math.cos(a) * r * 4.8, z = 1.35 + Math.sin(a) * r * 2.4;
    const drop = (1 - r) * 1.6 + R() * 0.45, s = 0.07 + (1 - r) * 0.11 + R() * 0.04;
    lists[Math.floor(R() * kinds.length)].push({ p: V(x, -t - drop, z), r: [Math.PI, R() * 6, (R() - 0.5) * 0.16], s });
    wires.push({ p: V(x, -t - drop / 2, z), s: [0.008, drop, 0.008] });
  }
  lists.forEach((list, i) => instanced(scene, point, kinds[i], list));
  instanced(scene, new THREE.CylinderGeometry(1, 1, 1, 6), M.gold, wires);
  mesh(scene, new THREE.TorusGeometry(1, 0.025, 8, 100), M.gold, { p: [0, -t - 0.06, 1.35], r: [Math.PI / 2, 0, 0], s: [5.0, 2.55, 1] });
}

// ---- keyboard ----------------------------------------------------------------------------------
function keyboard(things, M, S) {
  const w = KB.w + 0.36, d = KB.d + 0.36;
  mesh(things, chamferBox(w, KB.caseTop, d, 0.07), M.obsidian, { p: [KB.cx, KB.caseTop / 2, KB.cz] });
  flatRail(things, w / 2 - 0.11, d / 2 - 0.11, [curve([0, 0], [0.045, 0.045], 'bead', 6)], M.gold, [KB.cx, KB.caseTop - 0.004, KB.cz]);
  flatRail(things, w / 2 - 0.01, d / 2 - 0.01, [curve([0, 0], [0.03, 0], 'bead', 4)], M.gold, [KB.cx, 0.07, KB.cz]);
  // light under the caps, in the four materials from left to right
  const spectrum = canvasTexture(512, 64, (g, cw, ch) => {
    const grad = g.createLinearGradient(0, 0, cw, 0);
    [[0, '#a4561a'], [0.2, '#c97a24'], [0.38, '#1c4ab0'], [0.55, '#8f8f9a'], [0.7, '#9a8f7a'], [0.85, '#158a58'], [1, '#0d6a48']].forEach(([s, c]) => grad.addColorStop(s, c));
    g.fillStyle = grad; g.fillRect(0, 0, cw, ch);
  });
  mesh(things, new THREE.PlaneGeometry(KB.w + 0.08, KB.d + 0.08), new THREE.MeshStandardMaterial({ color: col('#111119'), emissive: col('#ffffff'), emissiveMap: spectrum, emissiveIntensity: 0.55, metalness: 0.7, roughness: 0.3 }),
    { p: [KB.cx, KB.caseTop + 0.003, KB.cz], r: [-Math.PI / 2, 0, 0], cast: false });
  const zone = (k) => (k.x < -1.9 ? 'walnut' : k.x < -0.35 ? 'ink' : k.x < 1.2 ? 'marble' : 'vine');
  const batches = new Map();
  for (const k of KEYS) {
    const id = `${k.w.toFixed(3)}|${zone(k)}`;
    if (!batches.has(id)) batches.set(id, { w: k.w, d: k.d, mat: S[zone(k)], list: [] });
    batches.get(id).list.push({ p: V(k.x, KB.caseTop + 0.03, k.z), s: 1 });
  }
  for (const { w: kw, d: kd, mat, list } of batches.values()) instanced(things, tableCut(kw, 0.19, kd, 0.05, 0.03), mat, list, { cast: true });
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) mesh(things, brilliant(0.055), S.diamond, { p: [KB.cx + sx * (w / 2 - 0.075), KB.caseTop + 0.01, KB.cz + sz * (d / 2 - 0.075)] });
  keyLegends(things, new THREE.MeshBasicMaterial({ color: col('#fff6e4', 1.35) }), KB.caseTop + 0.225);

  const back = KB.cz - d / 2;
  const plug = V(KB.cx - 1.3, 0.12, back - 0.05);
  rod(things, plug, V(plug.x, 0.12, back - 0.3), 0.08, M.gold);
  mesh(things, coil([V(plug.x, 0.12, back - 0.3), V(plug.x - 0.35, 0.1, back - 0.55), V(plug.x - 0.1, 0.1, back - 0.9), V(plug.x + 0.45, 0.09, back - 0.95)], 0.065, 0.02, 24), M.satin);
  mesh(things, tube([V(plug.x + 0.45, 0.09, back - 0.95), V(plug.x + 1.0, 0.04, back - 1.25), V(-0.3, 0.035, -1.55), V(0.9, 0.035, -2.3), V(1.0, -0.2, -2.72)], 0.028, 48, 8), M.obsidian);
}

// ---- mouse -------------------------------------------------------------------------------------
function mouse(things, M, S) {
  const x = MOUSE.x, z = MOUSE.z + 0.3;
  mesh(things, chamferBox(1.75, 0.055, 2.15, 0.022), M.velvet, { p: [x, 0.028, z] });
  flatRail(things, 0.78, 0.98, [curve([0, 0], [0.028, 0.012], 'bead', 4)], M.gold, [x, 0.056, z]);
  flatRail(things, 0.72, 0.92, [curve([0, 0], [0.01, 0.006], 'bead', 3)], M.gold, [x, 0.056, z]);
  mesh(things, facetDome(0.37, 0.27, 0.55, 3, 11, 0), S.ink, { p: [x, 0.09, z] });
  mesh(things, facetDome(0.40, 0.05, 0.59, 2, 14), M.gold, { p: [x, 0.09, z] });
  mesh(things, new THREE.CylinderGeometry(0.075, 0.075, 0.075, 28), M.gold, { p: [x, 0.33, z - 0.22], r: [0, 0, Math.PI / 2] });
  mesh(things, tube([V(x, 0.1, z - 0.57), V(x - 0.2, 0.05, z - 1.2), V(x - 1.0, 0.03, z - 2.3), V(1.9, 0.035, -1.8), V(1.75, -0.2, -2.72)], 0.022, 56, 6), M.obsidian);
}

// ---- the cup of liquid light -------------------------------------------------------------------
function nectar() {
  return canvasTexture(1024, 256, (g, w, h) => {
    const r = rng(19);
    const depth = g.createLinearGradient(0, 0, 0, h);
    [[0, '#4a1c02'], [0.3, '#a04c08'], [0.72, '#f29a1e'], [0.9, '#ffc052'], [1, '#7a3404']].forEach(([s, c]) => depth.addColorStop(s, c));
    g.fillStyle = depth; g.fillRect(0, 0, w, h);
    g.globalCompositeOperation = 'lighter';
    // slow threads of light curling up through it
    for (let i = 0; i < 90; i++) {
      let x = r() * w, y = h * (0.15 + r() * 0.9);
      const lean = (r() - 0.5) * 5;
      g.strokeStyle = `rgba(255,${150 + Math.floor(r() * 90)},60,${0.05 + r() * 0.16})`;
      g.lineWidth = 1 + r() * r() * 11;
      g.beginPath(); g.moveTo(x, y);
      for (let k = 0; k < 6; k++) g.quadraticCurveTo(x + lean * 6 + (r() - 0.5) * 36, y - 12, x += lean * 8, y -= 22);
      g.stroke();
    }
    for (let i = 0; i < 240; i++) { g.fillStyle = `rgba(255,222,150,${0.2 + r() * 0.6})`; g.beginPath(); g.arc(r() * w, r() * h, 0.5 + r() * r() * 3, 0, 7); g.fill(); }
  });
}

function mug(things, scene, M, S) {
  const N = 14, ys = [0.02, 0.1, 0.34, 0.6, 0.86, 1.12, 1.36], rs = [0.50, 0.57, 0.60, 0.585, 0.63, 0.625, 0.655];
  const ring = (j, i) => {
    const a = ((i + (j % 2) * 0.5) / N) * PI2;
    return V(Math.cos(a) * rs[j], ys[j], Math.sin(a) * rs[j]);
  };
  const tris = [];
  for (let j = 0; j < ys.length - 1; j++) {
    for (let i = 0; i < N; i++) {
      if (j % 2 === 0) tris.push([ring(j, i), ring(j + 1, i), ring(j, i + 1)], [ring(j + 1, i), ring(j + 1, i + 1), ring(j, i + 1)]);
      else tris.push([ring(j, i), ring(j + 1, i), ring(j + 1, i + 1)], [ring(j, i), ring(j + 1, i + 1), ring(j, i + 1)]);
    }
  }
  const outer = facets(tris);
  const at = [MUG.x, 0.09, MUG.z];
  mesh(things, outer, S.glassBack, { p: at, cast: false });
  const front = mesh(things, outer, S.glass, { p: at });
  front.renderOrder = 3;
  mesh(things, smooth(lathe([[0.545, 1.36], [0.535, 0.9], [0.515, 0.24], [0.46, 0.2], [0, 0.2]], 56)), S.glassBack, { p: at, cast: false });
  mesh(things, smooth(lathe([[0.665, 1.35], [0.66, 1.375], [0.6, 1.395], [0.545, 1.375]], 56)), S.bezel, { p: at, cast: false }).renderOrder = 4;
  for (const [r, y, t] of [[0.668, 1.35, 0.016], [0.52, 0.035, 0.022]]) mesh(things, new THREE.TorusGeometry(r, t, 10, 72), M.gold, { p: [MUG.x, 0.09 + y, MUG.z], r: [Math.PI / 2, 0, 0] });
  // thick foot and the light inside
  mesh(things, prismCut(14, 0.46, 0.5, 0.16, 0.05), S.diamond, { p: [MUG.x, 0.11, MUG.z] });
  mesh(things, new THREE.CylinderGeometry(0.515, 0.49, 0.94, 56, 1, true), new THREE.MeshStandardMaterial({ color: col('#000000'), emissive: col('#ffffff'), emissiveMap: nectar(), emissiveIntensity: 1.1, roughness: 0.15 }), { p: [MUG.x, 0.74, MUG.z], cast: false });
  liquid(things, { x: MUG.x, y: 1.21, z: MUG.z, r: 0.532, a: '#2e0e02', b: '#ffa830', glow: 0.8 });
  const R = rng(77);
  const bubbles = [];
  for (let i = 0; i < 120; i++) {
    const a = i < 80 ? 2.2 + (R() - 0.5) * 1.8 : R() * PI2, r = 0.52 - Math.pow(R(), 2.2) * (i < 80 ? 0.16 : 0.05);
    bubbles.push({ p: V(MUG.x + Math.cos(a) * r, 1.212, MUG.z + Math.sin(a) * r), s: 0.004 + Math.pow(R(), 3) * 0.018 });
  }
  instanced(things, new THREE.SphereGeometry(1, 10, 6, 0, PI2, 0, Math.PI / 2), M.amber, bubbles);
  // a hexagonal crystal handle, gold where it meets the glass
  const path = [[0.6, 1.2], [0.93, 1.19], [1.09, 0.93], [1.06, 0.6], [0.87, 0.36], [0.57, 0.33]].map(([x, y]) => V(MUG.x + x, 0.09 + y, MUG.z));
  const grip = tube(path, 0.098, 28, 6).toNonIndexed();
  grip.computeVertexNormals();
  mesh(things, smooth(grip), S.diamond);
  // a bead of gold laid down the back of it, so the handle reads against the dark
  mesh(things, tube(path.map((p, i) => p.clone().add(V(...[[0, 0.105, 0], [0.04, 0.1, 0], [0.095, 0.045, 0], [0.095, -0.045, 0], [0.05, -0.095, 0], [0, -0.105, 0]][i]))), 0.022, 40, 8), M.gold);
  for (const [p, q] of [[path[0], path[1]], [path[5], path[4]]]) {
    const collar = mesh(things, new THREE.CylinderGeometry(0.11, 0.11, 0.12, 24), M.gold, { p: p.clone().lerp(q, 0.2) });
    collar.quaternion.setFromUnitVectors(V(0, 1, 0), q.clone().sub(p).normalize());
  }
  // coaster: a marble roundel in a gold band
  mesh(things, new THREE.CylinderGeometry(0.94, 0.92, 0.08, 72), M.marble, { p: [MUG.x, 0.04, MUG.z] });
  for (const [r, t, y] of [[0.935, 0.022, 0.072], [0.78, 0.009, 0.081], [0.7, 0.006, 0.081]]) mesh(things, new THREE.TorusGeometry(r, t, 8, 96), M.gold, { p: [MUG.x, y, MUG.z], r: [Math.PI / 2, 0, 0], cast: false });
  steam(scene, { x: MUG.x, y: 1.42, z: MUG.z, color: '#ffe3b8', k: 1.1, height: 2.4, width: 0.8, opacity: 0.36, count: 5, seed: 55 });
}

// ---- lamp: a great brilliant that breaks one warm light into colour ----------------------------
function knob(parent, M, S, at, r, axis) {
  const g = group(parent, at.x, at.y, at.z);
  g.quaternion.setFromUnitVectors(V(0, 1, 0), axis);
  mesh(g, lathe([[0, -0.07], [r * 0.9, -0.07], [r, -0.03], [r, 0.03], [r * 0.9, 0.07], [r * 0.62, 0.07], [r * 0.55, 0.095], [0, 0.095]], 40), M.gold);
  mesh(g, brilliant(r * 0.45), S.diamond, { p: [0, 0.09, 0] });
  const teeth = [];
  const n = Math.round(r * 200);
  for (let i = 0; i < n; i++) {
    const a = (i / n) * PI2;
    teeth.push({ p: V(Math.sin(a) * r, 0, Math.cos(a) * r), r: [0, a, 0], s: [r * 0.07, 0.07, 0.016] });
  }
  instanced(g, new THREE.BoxGeometry(1, 1, 1), M.gold, teeth);
}

function lamp(things, M, S) {
  const { base, elbow, head, aim } = LAMP;
  const x = base.x, z = base.z;
  mesh(things, prismCut(8, 1.02, 0.94, 0.17, 0.045), S.heavy, { p: [x, 0, z] });
  mesh(things, prismCut(8, 0.8, 0.68, 0.12, 0.035), M.satin, { p: [x, 0.17, z] });
  mesh(things, prismCut(8, 0.52, 0.3, 0.2, 0.04), S.bezel, { p: [x, 0.29, z] });
  for (const [r, y] of [[0.97, 0.17], [0.7, 0.29], [0.3, 0.5]]) mesh(things, new THREE.TorusGeometry(r, 0.025, 8, 80), M.gold, { p: [x, y, z], r: [Math.PI / 2, 0, 0] });
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * PI2;
    mesh(things, brilliant(0.075), S.diamond, { p: [x + Math.cos(a) * 0.74, 0.31, z + Math.sin(a) * 0.74] });
  }
  const root = V(x, 0.46, z), side = V(0, 0, 1);
  for (const [a, b] of [[root, elbow], [elbow, head]]) {
    const len = a.distanceTo(b);
    between(things, prismCut(6, 0.13, 0.13, len, 0.05), S.bezel, a, b);
    for (const dz of [-0.21, 0.21]) rod(things, a.clone().addScaledVector(side, dz), b.clone().addScaledVector(side, dz), 0.028, M.gold, 12);
    for (const k of [0.12, 0.31, 0.5, 0.69, 0.88]) {
      const p = a.clone().lerp(b, k);
      rod(things, p.clone().addScaledVector(side, -0.23), p.clone().addScaledVector(side, 0.23), 0.026, M.satin, 8);
      const ringMesh = mesh(things, new THREE.TorusGeometry(0.15, 0.02, 8, 32), M.gold, { p });
      ringMesh.quaternion.setFromUnitVectors(V(0, 0, 1), b.clone().sub(a).normalize());
    }
  }
  for (const p of [root, elbow, head]) {
    rod(things, p.clone().addScaledVector(side, -0.3), p.clone().addScaledVector(side, 0.3), 0.07, M.satin);
    knob(things, M, S, p.clone().addScaledVector(side, 0.34), 0.17, V(0, 0, 1));
    knob(things, M, S, p.clone().addScaledVector(side, -0.34), 0.13, V(0, 0, -1));
  }
  const dir = aim.clone().sub(head).normalize();
  const g = group(things, head.x, head.y, head.z);
  g.quaternion.setFromUnitVectors(V(0, -1, 0), dir);
  // gilt crown, then the stone itself with its fire inside
  mesh(g, lathe([[0.86, -0.34], [0.8, -0.2], [0.6, 0.02], [0.42, 0.16], [0.3, 0.2], [0.26, 0.34], [0.15, 0.4], [0.1, 0.56], [0, 0.58]], 12), new THREE.MeshStandardMaterial({ color: col('#d9a850'), metalness: 1, roughness: 0.2, flatShading: true, side: THREE.DoubleSide }), { cast: false });
  for (const [r, y, t] of [[0.87, -0.34, 0.035], [0.6, 0.03, 0.02], [0.27, 0.34, 0.025]]) mesh(g, new THREE.TorusGeometry(r, t, 10, 72), M.gold, { p: [0, y, 0], r: [Math.PI / 2, 0, 0], cast: false });
  mesh(g, brilliant(0.74), S.diamond, { p: [0, -0.62, 0], r: [Math.PI, 0, 0], cast: false });
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * PI2, c = Math.cos(a), s = Math.sin(a);
    mesh(g, tube([V(c * 0.86, -0.34, s * 0.86), V(c * 0.86, -0.6, s * 0.86), V(c * 0.74, -0.74, s * 0.74)], 0.028, 12, 6), M.gold, { cast: false });
    mesh(g, new THREE.SphereGeometry(0.045, 10, 8), M.gold, { p: [c * 0.74, -0.74, s * 0.74], cast: false });
  }
  mesh(g, new THREE.SphereGeometry(0.17, 24, 16), new THREE.MeshBasicMaterial({ color: col('#ffe0ac', 7) }), { p: [0, -0.4, 0], cast: false });
  return dir;
}

// ---- books, pages and instruments ---------------------------------------------------------------
function giltPages() {
  return canvasTexture(256, 128, (g, w, h) => {
    const r = rng(8);
    g.fillStyle = '#c89a48'; g.fillRect(0, 0, w, h);
    for (let y = 0; y < h; y += 2) { g.fillStyle = r() < 0.5 ? `rgba(60,34,8,${0.25 + r() * 0.35})` : `rgba(255,232,170,${0.2 + r() * 0.35})`; g.fillRect(0, y, w, 1); }
  });
}

function books(things, M, S) {
  const gilt = new THREE.MeshStandardMaterial({ map: giltPages(), metalness: 0.75, roughness: 0.34 });
  const covers = [M.walnut, M.ink, M.marble, M.bark];
  let y = 0;
  [[2.5, 0.44, 1.8, 0.12], [2.3, 0.3, 1.7, -0.1], [2.05, 0.38, 1.55, 0.04], [1.65, 0.26, 1.25, -0.28]].forEach(([w, h, d, rot], i) => {
    const g = group(things, -7.35, y, 3.0, rot);
    for (const dy of [0.028, h - 0.028]) mesh(g, roundedBox(w, 0.056, d, 0.022), covers[i], { p: [0, dy, 0] });
    mesh(g, roundedBox(w - 0.13, h - 0.11, d - 0.1, 0.014), gilt, { p: [0, h / 2, -0.04] });
    const spine = new THREE.CylinderGeometry(h / 2, h / 2, w, 28, 1, false, -Math.PI / 2, Math.PI);
    spine.rotateZ(Math.PI / 2); spine.scale(1, 1, 0.36);
    mesh(g, spine, covers[i], { p: [0, h / 2, d / 2 - 0.03] });
    const band = new THREE.TorusGeometry(h / 2, 0.016, 8, 32, Math.PI).applyMatrix4(new THREE.Matrix4().makeBasis(V(0, 1, 0), V(0, 0, 1), V(1, 0, 0)));
    for (const f of [-0.4, -0.3, 0.3, 0.4]) mesh(g, band, M.gold, { p: [w * f, h / 2, d / 2 - 0.03], s: [1, 1, 0.37] });
    mesh(g, brilliant(h * 0.2), S[['walnut', 'ink', 'marble', 'vine'][i]], { p: [0, h / 2, d / 2 + h * 0.17], r: [Math.PI / 2, 0, 0] });
    for (const sx of [-1, 1]) {
      for (const sz of [-1, 1]) mesh(g, chamferBox(0.22, 0.075, 0.22, 0.02), M.gold, { p: [sx * (w / 2 - 0.09), h - 0.03, sz * (d / 2 - 0.09)] });
    }
    flatRail(g, w / 2 - 0.28, d / 2 - 0.28, [curve([0, 0], [0.028, 0.012], 'bead', 4)], M.gold, [0, h + 0.001, 0]);
    y += h;
  });
  const top = group(things, -7.35, y, 3.02, 0.2);
  mesh(top, prismCut(8, 0.34, 0.28, 0.1, 0.03), M.satin);
  mesh(top, quartz(0.2, 0.55, 0.32), S.diamond, { p: [0, 0.08, 0] });
  for (const [dx, dz, lean] of [[0.2, 0.08, -0.5], [-0.19, 0.1, 0.55], [0.03, -0.2, 0.2]]) mesh(top, quartz(0.09, 0.28, 0.16), S.ink, { p: [dx, 0.08, dz], r: [dz * 2, 0, lean] });
}

function chartPage(seed, plate) {
  return canvasTexture(512, 768, (g, w, h) => {
    const r = rng(seed);
    const paper = g.createRadialGradient(w / 2, h / 2, 40, w / 2, h / 2, h * 0.7);
    paper.addColorStop(0, '#e9e2cf'); paper.addColorStop(1, '#bfae88');
    g.fillStyle = paper; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 1600; i++) { g.fillStyle = `rgba(90,66,30,${r() * 0.12})`; g.fillRect(r() * w, r() * h, 1 + r() * 2, 1 + r() * 2); }
    g.strokeStyle = g.fillStyle = '#25305a';
    g.lineWidth = 2; g.strokeRect(34, 40, w - 68, h - 80);
    g.lineWidth = 1; g.strokeRect(42, 48, w - 84, h - 96);
    g.font = '600 26px Georgia, "Times New Roman", serif'; g.textAlign = 'center';
    g.fillText(plate ? 'TABVLA  SPECVLI' : 'DE LVMINE', w / 2, 92);
    if (plate) {
      const cx = w / 2, cy = 330;
      for (const rad of [170, 150, 112, 70, 28]) { g.beginPath(); g.arc(cx, cy, rad, 0, 7); g.stroke(); }
      for (let i = 0; i < 36; i++) { const a = (i / 36) * Math.PI * 2; g.beginPath(); g.moveTo(cx + Math.cos(a) * 150, cy + Math.sin(a) * 150); g.lineTo(cx + Math.cos(a) * (i % 3 ? 162 : 170), cy + Math.sin(a) * (i % 3 ? 162 : 170)); g.stroke(); }
      for (let k = 0; k < 5; k++) { const s = 150 / (1 + k * 0.55); g.strokeRect(cx - s * 0.7, cy - s * 0.42, s * 1.4, s * 0.84); }
      for (let i = 0; i < 46; i++) { const a = r() * 7, d = 30 + r() * 135; g.beginPath(); g.arc(cx + Math.cos(a) * d, cy + Math.sin(a) * d, 1 + r() * 3.4, 0, 7); g.fill(); }
    } else {
      // a ray through a prism, opening into its colours
      g.lineWidth = 2.4;
      g.beginPath(); g.moveTo(256, 190); g.lineTo(370, 390); g.lineTo(142, 390); g.closePath(); g.stroke();
      g.beginPath(); g.moveTo(50, 340); g.lineTo(200, 290); g.lineTo(312, 290); g.stroke();
      ['#8a2f24', '#a8641c', '#98861c', '#2f6a3a', '#27588a', '#3a2f7a'].forEach((c, i) => { g.strokeStyle = c; g.beginPath(); g.moveTo(312, 290); g.lineTo(462, 300 + i * 26); g.stroke(); });
      g.strokeStyle = '#25305a';
      for (let i = 0; i < 4; i++) { g.beginPath(); g.arc(256, 335, 130 + i * 9, 0.2, 1.2); g.stroke(); }
    }
    g.lineWidth = 2;
    for (let line = 0; line < 11; line++) {
      let px = 70;
      const py = 540 + line * 17;
      while (px < w - 90) {
        const word = 14 + r() * 48;
        g.beginPath(); g.moveTo(px, py);
        for (let x = px; x < Math.min(px + word, w - 70); x += 4) g.lineTo(x, py - r() * 8);
        g.stroke(); px += word + 9;
      }
    }
  });
}

function openBook(things, M) {
  const g = group(things, -4.95, 0, 3.55, 0.2);
  mesh(g, chamferBox(2.7, 0.07, 2.14, 0.028), M.obsidian, { p: [0, 0.036, 0] });
  const edge = new THREE.MeshStandardMaterial({ map: giltPages(), metalness: 0.75, roughness: 0.34, side: THREE.DoubleSide });
  for (const side of [-1, 1]) {
    const lift = (x) => 0.088 + 0.1 * Math.sin(Math.min(1, x / 1.25) * Math.PI * 0.62) * (1 - 0.35 * (x / 1.25));
    const leaf = new THREE.PlaneGeometry(1.25, 1.98, 28, 1);
    leaf.rotateX(-Math.PI / 2);
    const p = leaf.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i) + side * 0.625;
      p.setXYZ(i, x, lift(Math.abs(x)), p.getZ(i));
    }
    leaf.computeVertexNormals();
    mesh(g, leaf, new THREE.MeshStandardMaterial({ color: col('#9a958a'), map: chartPage(side > 0 ? 41 : 7, side > 0), roughness: 0.8 }), { cast: false });
    const profile = [[0, 0.06]];
    for (let i = 0; i <= 14; i++) { const x = (1.25 * i) / 14; profile.push([side * x, lift(x) - 0.002]); }
    profile.push([side * 1.25, 0.06]);
    if (side < 0) profile.reverse();
    const block = new THREE.ShapeGeometry(new THREE.Shape(profile.map(([x, y]) => new THREE.Vector2(x, y))));
    mesh(g, block, edge, { p: [0, 0, 0.99], cast: false });
  }
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) mesh(g, chamferBox(0.2, 0.09, 0.2, 0.025), M.gold, { p: [sx * 1.28, 0.045, sz * 1.0] });
  mesh(g, tube([V(0.03, 0.1, -0.99), V(0.07, 0.11, 0.5), V(0.14, 0.1, 1.04), V(0.32, 0.02, 1.34)], 0.022, 24, 6), new THREE.MeshStandardMaterial({ color: col('#7a1830'), roughness: 0.55 }));
  const pen = group(things, -4.3, 0.26, 3.9);
  pen.rotation.set(Math.PI / 2, 0, -0.5);
  const lacquer = new THREE.MeshPhysicalMaterial({ color: col('#0a1234'), roughness: 0.18, clearcoat: 1 });
  mesh(pen, lathe([[0, -0.82], [0.045, -0.8], [0.065, -0.7], [0.07, 0.12], [0.064, 0.14]], 32), lacquer);
  mesh(pen, lathe([[0.075, 0.14], [0.078, 0.62], [0.062, 0.76], [0, 0.78]], 32), lacquer);
  for (const y of [0.15, 0.19, 0.64, -0.66]) mesh(pen, new THREE.TorusGeometry(0.072, 0.01, 8, 32), M.gold, { p: [0, y, 0], r: [Math.PI / 2, 0, 0] });
  mesh(pen, roundedBox(0.028, 0.46, 0.016, 0.007), M.gold, { p: [0, 0.4, -0.09] });
  mesh(pen, lathe([[0.045, -0.82], [0.012, -0.98], [0, -0.99]], 20), M.gold);
}

function quartzBowl(things, M, S) {
  const R = rng(55);
  const x = 6.75, z = 3.4;
  mesh(things, lathe([[0, 0], [0.36, 0], [0.42, 0.04], [0.3, 0.12], [0.34, 0.2], [0.58, 0.42], [0.63, 0.5], [0.58, 0.53], [0.52, 0.46], [0, 0.34]], 64), M.gold, { p: [x, 0, z] });
  const beads = [];
  for (let i = 0; i < 44; i++) { const a = (i / 44) * PI2; beads.push({ p: V(x + Math.cos(a) * 0.62, 0.5, z + Math.sin(a) * 0.62), s: 0.032 }); }
  instanced(things, new THREE.SphereGeometry(1, 10, 8), M.gold, beads);
  const kinds = [S.diamond, S.walnut, S.ink, S.vine, S.clear];
  mesh(things, quartz(0.17, 1.05, 0.36, 0.2), S.clear, { p: [x, 0.3, z] });
  for (let i = 0; i < 16; i++) {
    const a = i * 2.4, reach = 0.14 + (i / 16) * 0.28, lean = 0.2 + (i / 16) * 0.75;
    const m = mesh(things, quartz(0.055 + R() * 0.07, 0.35 + R() * 0.55 * (1 - i / 22), 0.14 + R() * 0.12, 0.3), kinds[i % kinds.length], { p: [x + Math.cos(a) * reach, 0.34, z + Math.sin(a) * reach] });
    m.rotation.set(Math.sin(a) * lean, R() * 2, -Math.cos(a) * lean);
  }
  const rubble = [];
  for (let i = 0; i < 70; i++) { const a = R() * PI2, r = Math.sqrt(R()) * 0.5; rubble.push({ p: V(x + Math.cos(a) * r, 0.42 + R() * 0.07, z + Math.sin(a) * r), r: [R() * 6, R() * 6, 0], s: 0.03 + R() * 0.05 }); }
  instanced(things, brilliant(1), S.gem, rubble);
}

function crystalTree(things, M, S, leafGeometry) {
  const R = rng(61);
  const x = 6.6, z = -0.9;
  mesh(things, lathe([[0, 0], [0.62, 0], [0.66, 0.08], [0.44, 0.2], [0.4, 0.34], [0.56, 0.52], [0.8, 0.85], [0.84, 1.12], [0.9, 1.18], [0.86, 1.26], [0.74, 1.24], [0.7, 1.1], [0, 1.1]], 72), M.marble, { p: [x, 0, z] });
  for (const [r, y, t] of [[0.66, 0.08, 0.03], [0.43, 0.3, 0.035], [0.83, 1.02, 0.025], [0.88, 1.2, 0.04]]) mesh(things, new THREE.TorusGeometry(r, t, 10, 80), M.gold, { p: [x, y, z], r: [Math.PI / 2, 0, 0] });
  mesh(things, quartz(0.2, 2.4, 0.6, 0.15), S.vine, { p: [x, 1.05, z] });
  for (let i = 0; i < 7; i++) {
    const a = i * 0.9, lean = 0.28 + (i % 3) * 0.12;
    mesh(things, quartz(0.09 + (i % 2) * 0.04, 0.8 + (i % 4) * 0.25, 0.28), [S.clear, S.ink, S.diamond][i % 3], { p: [x + Math.cos(a) * 0.3, 1.08, z + Math.sin(a) * 0.3], r: [Math.sin(a) * lean, i, -Math.cos(a) * lean] });
  }
  const leaves = [], flowers = [];
  for (let v = 0; v < 4; v++) {
    const pts = [];
    for (let i = 0; i <= 28; i++) {
      const u = i / 28, a = u * 7.5 + (v / 4) * PI2, r = 0.62 - 0.38 * u + 0.1 * Math.sin(u * 14 + v);
      pts.push(V(x + Math.cos(a) * r, 1.1 + u * (2.1 + v * 0.3), z + Math.sin(a) * r));
    }
    mesh(things, tube(pts, (u) => 0.045 * (1 - u * 0.75), 120, 7), M.bark);
    for (let i = 4; i < 28; i++) {
      for (let k = 0; k < 2; k++) {
        const a = R() * PI2;
        const dir = V(Math.cos(a), 0.25 + R() * 0.7, Math.sin(a)).normalize();
        const q = new THREE.Quaternion().setFromUnitVectors(V(0, 0, 1), dir);
        leaves.push({ p: pts[i].clone(), q, s: 0.2 + R() * 0.22 });
      }
      if (i % 9 === 0) flowers.push({ p: pts[i].clone().add(V(0, 0.07, 0.05)), s: 0.045 + R() * 0.03 });
    }
  }
  instanced(things, leafGeometry, M.leaf, leaves, { cast: true });
  instanced(things, new THREE.SphereGeometry(1, 12, 8), M.amber, flowers);
}

function dial() {
  return canvasTexture(512, 512, (g, s) => {
    const c = s / 2;
    g.fillStyle = '#f0e9d6'; g.beginPath(); g.arc(c, c, c, 0, 7); g.fill();
    g.strokeStyle = g.fillStyle = '#1c1a2a';
    g.lineWidth = 4; for (const r of [236, 190, 82]) { g.beginPath(); g.arc(c, c, r, 0, 7); g.stroke(); }
    g.font = '600 38px Georgia, "Times New Roman", serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    ['XII', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI'].forEach((n, i) => { const a = (i / 12) * Math.PI * 2; g.fillText(n, c + Math.sin(a) * 160, c - Math.cos(a) * 160); });
    for (let i = 0; i < 60; i++) { const a = (i / 60) * Math.PI * 2; g.lineWidth = i % 5 ? 2 : 8; g.beginPath(); g.moveTo(c + Math.sin(a) * 214, c - Math.cos(a) * 214); g.lineTo(c + Math.sin(a) * 234, c - Math.cos(a) * 234); g.stroke(); }
    const hand = (a, len, w, color) => { g.strokeStyle = color; g.lineWidth = w; g.lineCap = 'round'; g.beginPath(); g.moveTo(c - Math.sin(a) * 28, c + Math.cos(a) * 28); g.lineTo(c + Math.sin(a) * len, c - Math.cos(a) * len); g.stroke(); };
    hand((2.233 / 12) * Math.PI * 2, 112, 14, '#16142a'); hand((14 / 60) * Math.PI * 2, 168, 9, '#16142a'); hand(3.9, 176, 4, '#a8202a');
  });
}

function starChart() {
  return canvasTexture(384, 768, (g, w, h) => {
    const r = rng(33);
    g.fillStyle = '#040a1c'; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 380; i++) { g.fillStyle = `rgba(${180 + r() * 75},${200 + r() * 55},255,${0.3 + r() * 0.7})`; g.beginPath(); g.arc(r() * w, r() * h, 0.5 + Math.pow(r(), 5) * 4.5, 0, 7); g.fill(); }
    g.strokeStyle = 'rgba(130,180,255,0.65)'; g.lineWidth = 2;
    for (let k = 0; k < 5; k++) {
      let x = 40 + r() * (w - 80), y = 90 + r() * (h - 180);
      g.beginPath(); g.moveTo(x, y);
      for (let i = 0; i < 5; i++) { x += (r() - 0.5) * 120; y += (r() - 0.5) * 120; g.lineTo(x, y); g.moveTo(x, y); }
      g.stroke();
    }
    for (const rad of [150, 100]) { g.beginPath(); g.arc(w / 2, h * 0.52, rad, 0, 7); g.stroke(); }
    g.fillStyle = '#cfe0ff'; g.font = '300 64px "Segoe UI", Arial, sans-serif'; g.textAlign = 'center'; g.fillText('02:14', w / 2, 90);
  });
}

function instruments(things, M, S) {
  // a dispersing prism standing on one face behind the keyboard
  const prism = group(things, -3.05, 0, 1.0, 0.5);
  const k = 0.5;
  mesh(prism, hull([[0, -1, 0, 0], [0.866, 0.5, 0, k * 0.866 * 0.5], [-0.866, 0.5, 0, k * 0.866 * 0.5], [0, 0, 1, 0.34], [0, 0, -1, 0.34],
    [0.866, 0.5, 1, k * 0.433 + 0.29], [-0.866, 0.5, 1, k * 0.433 + 0.29], [0.866, 0.5, -1, k * 0.433 + 0.29], [-0.866, 0.5, -1, k * 0.433 + 0.29]]), S.clear);
  // pocket watch and chain
  const w = group(things, -2.55, 0, 0.42, 0.3);
  mesh(w, lathe([[0, 0], [0.34, 0], [0.4, 0.04], [0.4, 0.1], [0.36, 0.14], [0.33, 0.12], [0, 0.12]], 72), M.gold);
  mesh(w, new THREE.CircleGeometry(0.325, 72), new THREE.MeshStandardMaterial({ map: dial(), roughness: 0.3 }), { p: [0, 0.123, 0], r: [-Math.PI / 2, 0, 0], cast: false });
  mesh(w, smooth(new THREE.SphereGeometry(0.5, 56, 16, 0, PI2, 0, 0.71)), S.glass, { p: [0, -0.255, 0], cast: false });
  mesh(w, new THREE.TorusGeometry(0.075, 0.018, 10, 24), M.gold, { p: [0, 0.07, -0.47], r: [Math.PI / 2, 0, 0] });
  mesh(w, new THREE.CylinderGeometry(0.035, 0.035, 0.09, 16), M.gold, { p: [0, 0.07, -0.41], r: [Math.PI / 2, 0, 0] });
  const chain = new THREE.CatmullRomCurve3([V(0, 0.035, -0.53), V(-0.3, 0.03, -0.72), V(-0.72, 0.03, -0.62), V(-0.95, 0.03, -0.35), V(-0.8, 0.03, -0.12)]);
  const link = new THREE.TorusGeometry(0.042, 0.012, 6, 16);
  for (let i = 0; i < 30; i++) {
    const p = chain.getPointAt(i / 29), e = chain.getTangentAt(i / 29);
    const m = mesh(w, link, M.gold, { p, cast: false });
    m.rotation.set(i % 2 ? Math.PI / 2 : 0.35, -Math.atan2(e.z, e.x), 0, 'YXZ');
    m.scale.x = 1.35;
  }
  // a dark glass slate showing the sky
  const slate = group(things, -1.75, 0, 0.62, -0.18);
  mesh(slate, chamferBox(0.66, 0.07, 1.2, 0.025), M.obsidian, { p: [0, 0.036, 0] });
  flatRail(slate, 0.29, 0.56, [curve([0, 0], [0.02, 0.012], 'bead', 3)], M.gold, [0, 0.072, 0]);
  mesh(slate, new THREE.PlaneGeometry(0.56, 1.1), new THREE.MeshStandardMaterial({ color: col('#000000'), emissive: col('#ffffff', 0.8), emissiveMap: starChart(), roughness: 0.08 }), { p: [0, 0.0725, 0], r: [-Math.PI / 2, 0, 0], cast: false });

  // crystal sphere cradled by gilt claws, an armillary turning inside
  const orb = group(things, 2.45, 0, 0.75);
  mesh(orb, lathe([[0, 0], [0.42, 0], [0.44, 0.05], [0.3, 0.09], [0.14, 0.16], [0.12, 0.26], [0.2, 0.3], [0, 0.3]], 64), M.gold);
  for (let i = 0; i < 3; i++) {
    const a = (i / 3) * PI2 + 0.5, c = Math.cos(a), s = Math.sin(a);
    mesh(orb, tube([V(c * 0.12, 0.27, s * 0.12), V(c * 0.36, 0.38, s * 0.36), V(c * 0.45, 0.6, s * 0.45)], (u) => 0.036 - 0.022 * u, 20, 8), M.gold);
  }
  for (const [rx, ry] of [[0, 0], [Math.PI / 2, 0], [0.7, 1.0]]) mesh(orb, new THREE.TorusGeometry(0.24, 0.008, 6, 64), M.gold, { p: [0, 0.74, 0], r: [rx, ry, 0], cast: false });
  mesh(orb, brilliant(0.075), S.walnut, { p: [0, 0.74, 0], cast: false });
  mesh(orb, smooth(new THREE.SphereGeometry(0.46, 64, 48)), S.ball, { p: [0, 0.74, 0] }).renderOrder = 2;
}

function hourglass(things, scene, M, S) {
  const x = -3.85, z = 0.75, k = 0.74; // low enough to stay out of the glass as the camera takes it
  const g = group(things, x, 0, z);
  g.scale.setScalar(k);
  for (const y of [0.06, 1.44]) {
    mesh(g, prismCut(10, 0.44, 0.44, 0.12, 0.035), M.gold, { p: [0, y - 0.06, 0] });
    mesh(g, new THREE.TorusGeometry(0.34, 0.015, 8, 48), M.satin, { p: [0, y + (y < 1 ? 0.065 : -0.065), 0], r: [Math.PI / 2, 0, 0] });
  }
  for (let i = 0; i < 3; i++) {
    const a = (i / 3) * PI2 + 0.35;
    const post = [0.12, 0.3, 0.5, 0.75, 1.0, 1.2, 1.38].map((y) => V(Math.cos(a) * (0.36 - 0.03 * Math.sin((y - 0.12) * 2.5)), y, Math.sin(a) * (0.36 - 0.03 * Math.sin((y - 0.12) * 2.5))));
    mesh(g, coil(post, 0.014, 0.012, 22), M.gold);
  }
  const profile = [[0.24, 0.12], [0.3, 0.24], [0.29, 0.44], [0.18, 0.62], [0.035, 0.74], [0.035, 0.78], [0.18, 0.9], [0.29, 1.08], [0.3, 1.26], [0.24, 1.38]];
  mesh(g, lathe([[0, 0.121], [0.285, 0.125], [0.24, 0.24], [0.12, 0.33], [0, 0.36]], 40), M.satin);
  mesh(g, lathe([[0, 0.78], [0.03, 0.79], [0.17, 0.92], [0.255, 1.05], [0, 1.0]], 40), M.satin);
  mesh(g, smooth(lathe(profile, 48)), S.glassBack, { cast: false });
  mesh(g, smooth(lathe(profile, 48)), S.glass, { cast: false }).renderOrder = 3;
  // the falling thread of sand, a whole number of grains' journeys per loop
  const grains = instanced(scene, new THREE.SphereGeometry(1, 6, 4), M.amber, Array.from({ length: 34 }, () => ({ p: V(x, 0.5, z), s: 0.009 })));
  const o = new THREE.Object3D();
  return (t) => {
    for (let i = 0; i < 34; i++) {
      const u = (i / 34 + (t * 90) / DUR) % 1;
      o.position.set(x + 0.004 * Math.sin(i * 7.1), k * (0.76 - u * u * 0.42), z + 0.004 * Math.cos(i * 5.3));
      o.scale.setScalar(0.007);
      o.updateMatrix();
      grains.setMatrixAt(i, o.matrix);
    }
    grains.instanceMatrix.needsUpdate = true;
  };
}

function strewnStones(things, M, S) {
  const R = rng(404);
  const kinds = [S.gem, S.walnut, S.ink, S.vine, S.marble];
  const lists = kinds.map(() => []);
  const taken = (x, z) => (Math.abs(x - KB.cx) < KB.w / 2 + 0.35 && Math.abs(z - KB.cz) < KB.d / 2 + 0.35)
    || Math.hypot(x - MUG.x, z - MUG.z) < 1.1 || (Math.abs(x - MOUSE.x) < 1.0 && Math.abs(z - MOUSE.z - 0.3) < 1.2)
    || (Math.abs(x) < 1.9 && z < 0.45) || Math.hypot(x - LAMP.base.x, z - LAMP.base.z) < 1.2 || (x < -6 && z > 1.8) || (Math.abs(x + 4.9) < 1.6 && z > 2.3)
    || Math.hypot(x - 6.75, z - 3.4) < 0.85 || Math.hypot(x - 6.6, z + 0.9) < 1.1 || (x < -1.3 && x > -4.4 && z < 1.9 && z > 0.1) || Math.hypot(x - 2.45, z - 0.75) < 0.6;
  let n = 0;
  while (n < 95) {
    const cluster = n < 60;
    const cx = [-2.9, 2.4, 5.6, -6.0, 7.6, -1.0][n % 6], cz = [4.7, 4.6, 1.2, 4.7, 4.7, 4.9][n % 6];
    const x = cluster ? cx + (R() - 0.5) * 1.5 * R() * 2 : -8.2 + R() * 16.4;
    const z = cluster ? cz + (R() - 0.5) * 0.8 : -1.8 + R() * 6.6;
    if (taken(x, z) || Math.abs(x) > 8.3 || z > 5.0 || z < -2.2) { if (R() < 0.02) n++; continue; }
    const s = 0.022 + Math.pow(R(), 3) * 0.085;
    lists[n % 5 === 0 ? 1 + Math.floor(R() * 4) : 0].push({ p: V(x, s * 0.55, z), r: [(R() - 0.5) * 1.4, R() * 6, (R() - 0.5) * 1.4], s });
    n++;
  }
  const stone = brilliant(1);
  lists.forEach((list, i) => instanced(things, stone, kinds[i], list, { cast: true }));
}

/** Fine lines scratched into the desk, the draughtsman's marks catching the light. */
function etching(scene) {
  const L = new LineBatch();
  const gold = col('#c99a4a', 0.34), blue = col('#4a7ad8', 0.4), y = 0.006;
  for (const [x, z, r] of [[-0.35, 2.75, 3.9], [-0.35, 2.75, 4.05], [-6.3, 0.5, 1.35], [4.65, 2.35, 1.2], [4.65, 2.35, 1.32]]) {
    const pts = [];
    for (let i = 0; i <= 160; i++) {
      const a = (i / 160) * PI2, p = V(x + Math.cos(a) * r, y, z + Math.sin(a) * r * 0.62);
      pts.push(p);
    }
    for (let i = 0; i < 160; i++) if (pts[i].z < DESK.z1 - 0.5 && pts[i + 1].z < DESK.z1 - 0.5 && pts[i].z > DESK.z0 + 0.5) L.seg(pts[i], pts[i + 1], i % 2 ? gold : blue, 0.008);
  }
  for (let i = -40; i <= 40; i++) L.seg(V(i * 0.2, y, DESK.z1 - 0.28), V(i * 0.2, y, DESK.z1 - (i % 5 ? 0.2 : 0.12)), gold, 0.009);
  L.build(scene, { wave: 0.8, cycles: 12, minPx: 0.7, maxPx: 2 });
}

export function buildDesk(scene, M, S, leafGeometry) {
  const things = new THREE.Group(); // everything the desk top can mirror
  scene.add(things);
  monitor(scene, things, M, S);
  desk(scene, M, S);
  keyboard(things, M, S);
  mouse(things, M, S);
  mug(things, scene, M, S);
  const aimDir = lamp(things, M, S);
  books(things, M, S);
  openBook(things, M);
  quartzBowl(things, M, S);
  crystalTree(things, M, S, leafGeometry);
  instruments(things, M, S);
  const sand = hourglass(things, scene, M, S);
  strewnStones(things, M, S);
  etching(scene);

  // the polished top mirrors what stands on it
  const mirrored = things.clone(true);
  const cache = new Map();
  mirrored.traverse((o) => {
    if (!o.isMesh) return;
    if (!cache.has(o.material)) cache.set(o.material, mirrorMaterial(o.material));
    o.material = cache.get(o.material);
    o.castShadow = o.receiveShadow = false;
    o.renderOrder = -2;
  });
  mirrored.scale.y = -1;
  scene.add(mirrored);
  return { aimDir, update: sand };
}
