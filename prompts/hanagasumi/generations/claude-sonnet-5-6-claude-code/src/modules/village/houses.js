// Thatched farmhouses, the white storehouse and the tool shed.
import { CB, WOOD, hex, mul } from './lib.js';
import { thatchRoof } from './thatch.js';
import { lattice } from './joinery.js';

const NOREN = ['#27355e', '#8e3b24', '#b4863a', '#3d5a46', '#6a3553'];

/** A paper window in a timber frame, facing +z of frame F, centred at (x, y). */
export function paperWindow(lib, F, x, y, z, w, h, { bright = false, bars = 0.17, sill = true } = {}) {
  const { mat } = lib;
  F.box(w, h, 0.03, bright ? mat.windowGlow : mat.paper, x, y - h / 2, z - 0.01);
  F.add(lattice(w, h, bars, 0.022, Math.max(3, Math.round(h / 0.22))), mat.wood, { x, y: y - h / 2, z: z + 0.02, color: WOOD.dark, fine: true });
  for (const s of [-1, 1]) F.box(0.07, h + 0.14, 0.09, mat.wood, x + (s * (w + 0.07)) / 2, y - h / 2 - 0.07, z + 0.02, { color: WOOD.old });
  F.box(w + 0.2, 0.07, 0.11, mat.wood, x, y + h / 2, z + 0.03, { color: WOOD.old });
  F.box(w + (sill ? 0.28 : 0.2), 0.07, sill ? 0.17 : 0.11, mat.wood, x, y - h / 2 - 0.07, z + (sill ? 0.06 : 0.03), { color: WOOD.old });
}

/** One bay of a timber wall. W is a frame on the wall plane, outward +z, y = 0 at the floor. */
function bay(lib, r, W, type, x, w, look) {
  const { mat, kit } = lib;
  const iw = w - 0.15;
  const boards = (h, z, colour) => {
    const n = Math.max(3, Math.round(iw / 0.21)), pw = iw / n;
    for (let i = 0; i < n; i++) W.box(pw - 0.012, h, 0.035, mat.wood, x - iw / 2 + pw * (i + 0.5), 0, z + r.float(-0.004, 0.004), { color: mul(colour, r.float(0.82, 1.18)) });
  };
  if (type === 'shoji') {
    W.box(iw, 0.34, 0.04, mat.wood, x, 0.02, -0.01, { color: WOOD.old });
    W.box(iw, 1.6, 0.02, mat.paper, x, 0.36, -0.03);
    W.add(lattice(iw, 1.6, 0.2, 0.017, 7), mat.wood, { x, y: 0.36, z: -0.005, color: WOOD.mid, fine: true });
    W.box(0.065, 1.92, 0.05, mat.wood, x, 0.03, 0.01, { color: WOOD.old });
    W.box(iw, 0.05, 0.05, mat.wood, x, 0.36, 0.0, { color: WOOD.old });
  } else if (type === 'door') {
    W.box(iw, 1.98, 0.02, mat.interior, x, 0, -0.38);
    W.box(iw, 0.06, 0.42, mat.wood, x, -0.02, -0.2, { color: WOOD.light });
    // a low standing screen deeper inside the earth-floored entry
    W.box(iw * 0.46, 0.92, 0.02, mat.paper, x + iw * 0.2, 0.2, -0.36);
    W.add(lattice(iw * 0.46, 0.92, 0.2, 0.018, 3), mat.wood, { x: x + iw * 0.2, y: 0.2, z: -0.34, color: WOOD.old, fine: true });
    // andon floor lamp: a small paper box in a black frame
    W.box(0.14, 0.2, 0.14, mat.lanternWarm, x + iw * 0.22, 0.12, -0.24, { cast: false });
    for (const s of [-1, 1]) W.box(0.016, 0.36, 0.016, mat.lacquerBlack, x + iw * 0.22 + s * 0.075, 0.03, -0.165, { fine: true });
    W.box(0.17, 0.016, 0.17, mat.lacquerBlack, x + iw * 0.22, 0.33, -0.24, { fine: true });
    // half-drawn sliding door
    const dw = iw * 0.46, dx = x - iw / 2 + dw / 2;
    W.box(dw, 0.4, 0.04, mat.wood, dx, 0.03, -0.07, { color: WOOD.old });
    W.box(dw, 1.52, 0.02, mat.paper, dx, 0.43, -0.09);
    W.add(lattice(dw, 1.52, 0.19, 0.02, 6), mat.wood, { x: dx, y: 0.43, z: -0.06, color: WOOD.mid, fine: true });
    W.add(kit.arch.noren({ w: iw, h: 0.56, strips: 3 }), mat.cloth, { x, y: 1.97, z: 0.1, color: hex(look.noren) });
    W.rod([x - w / 2, 1.99, 0.1], [x + w / 2, 1.99, 0.1], 0.018, mat.wood, { color: WOOD.dark });
    W.glow(x, -0.4, 1.4, 1.5);
  } else if (type === 'plank') {
    boards(1.98, -0.02, WOOD.old);
    for (const y of [0.34, 1.5]) W.box(iw, 0.07, 0.035, mat.wood, x, y, 0.012, { color: WOOD.dark });
  } else {
    W.box(iw, 1.98, 0.04, mat.plaster, x, 0, -0.02, { color: look.plaster });
    boards(0.72, 0.012, WOOD.dark);
    W.box(iw + 0.02, 0.07, 0.07, mat.wood, x, 0.72, 0.02, { color: WOOD.old });
    if (type === 'window') {
      paperWindow(lib, W, x, 1.34, 0.02, Math.min(0.78, iw - 0.3), 0.6, { bars: 0.11 });
      W.box(0.95, 0.06, 0.3, mat.wood, x, 1.74, 0.13, { pitch: 0.32, color: WOOD.dark });
    }
  }
  // transom above the head rail
  const transom = type === 'shoji' || type === 'door';
  W.box(iw, 0.3, 0.03, transom ? mat.paper : mat.plaster, x, 2.03, -0.03, transom ? {} : { color: look.plaster });
  if (transom) for (let k = 1; k < 7; k++) W.box(0.022, 0.3, 0.03, mat.wood, x - iw / 2 + (k * iw) / 7, 2.03, -0.005, { color: WOOD.old, fine: true });
}

/** A run of bays between heavy posts on one side of a house. */
export function facade(lib, r, W, width, types, look, wallH = 2.35) {
  const { mat } = lib;
  const w = width / types.length;
  types.forEach((t, i) => bay(lib, r, W, t, -width / 2 + w * (i + 0.5), w, look));
  for (let i = 0; i <= types.length; i++) W.box(0.16, wallH, 0.18, mat.wood, -width / 2 + i * w, 0, 0, { color: WOOD.dark });
  W.box(width + 0.16, 0.13, 0.22, mat.wood, 0, -0.1, 0, { color: WOOD.dark });
  W.box(width, 0.09, 0.19, mat.wood, 0, 1.96, 0.0, { color: WOOD.dark });
  W.box(width + 0.34, 0.19, 0.24, mat.wood, 0, wallH - 0.08, 0.0, { color: WOOD.dark });
}

/** Timber-framed gable wall with rows of paper windows, following the roof's underside. */
function gableWall(lib, r, F, R, sx, x, yFrom, eaveY, look) {
  const { mat } = lib;
  const uAt = (y) => (y - eaveY + R.drop) / R.rise;
  const half = (y) => Math.max(0.05, R.hz(Math.min(1, Math.max(0, uAt(y)))) - 0.3);
  const top = eaveY + R.rise - R.drop - 0.04;
  const b = new CB();
  const rows = [];
  for (let k = 0; k <= 7; k++) {
    const y = yFrom + ((top - yFrom) * k) / 7, h = half(y);
    rows.push([-1, -0.33, 0.33, 1].map((a) => [x, y, -sx * a * h, -sx * a * h, y, look.gable]));
  }
  b.grid(rows);
  F.add(b.build(), mat.plaster);

  const G = F.sub(x, 0, 0, (sx * Math.PI) / 2); // +z of G points out of the gable
  const spanAt = (y) => half(y) * 2;
  G.box(spanAt(yFrom) + 0.24, 0.2, 0.24, mat.wood, 0, yFrom - 0.08, 0.04, { color: WOOD.dark });
  for (const z of [-0.8, 0.8]) G.beam([z * spanAt(yFrom) * 0.42, yFrom - 0.45, 0], [z * spanAt(yFrom) * 0.46, yFrom - 0.05, 0.12], 0.1, 0.1, mat.wood, { color: WOOD.dark, fine: true });
  // studs
  const studs = Math.floor(spanAt(yFrom) / 1.05);
  for (let i = 0; i <= studs; i++) {
    const zz = -spanAt(yFrom) / 2 + 0.1 + (i / studs) * (spanAt(yFrom) - 0.2);
    let y1 = yFrom;
    while (y1 < top - 0.1 && half(y1 + 0.1) > Math.abs(zz)) y1 += 0.1;
    if (y1 - yFrom > 0.25) G.box(0.09, y1 - yFrom, 0.07, mat.wood, zz, yFrom, 0.02, { color: WOOD.old });
  }
  let y = yFrom + 0.3;
  for (let level = 0; level < 3; level++) {
    const h = level === 0 ? 0.82 : level === 1 ? 0.72 : 0.5;
    const room = spanAt(y + h) - 0.35;
    if (room < 0.62) break;
    const n = Math.max(1, Math.floor(room / 1.12));
    const ww = Math.min(0.86, room / n - 0.16);
    for (let i = 0; i < n; i++) paperWindow(lib, G, (i - (n - 1) / 2) * (room / n), y + h / 2, 0.05, ww, h, { bright: r.chance(0.16), bars: 0.14 });
    G.box(spanAt(y + h + 0.2) + 0.1, 0.13, 0.16, mat.wood, 0, y + h + 0.12, 0.04, { color: WOOD.dark });
    y += h + 0.46;
  }
  if (top - y > 0.3) G.box(0.34, 0.34, 0.06, mat.interior, 0, y + 0.02, 0.03, { roll: Math.PI / 4 });
  G.box(0.14, top - yFrom, 0.1, mat.wood, 0, yFrom, -0.012, { color: WOOD.dark });
}

/**
 * A farmhouse on a planned pad. Front (+z) has the veranda and door.
 * Returns the local measurements the yard props need.
 */
export function farmhouse(lib, r, pad, look) {
  const { mat } = lib;
  const { x, y, z, yaw, w, d } = pad;
  const F = lib.frame(x, y, z, yaw);
  const bw = w - 2.3, bd = d - 2.9;
  const floorY = 0.5, wallH = 2.38, top = floorY + wallH, eaveY = 2.72;
  const hip = look.hip || 0;
  const rise = d * (hip ? 0.5 : 0.64);

  const R = thatchRoof(lib, F.sub(0, eaveY, 0), r, { w: w + 0.3, d, rise, hip, thick: 0.64, tint: look.thatch, moss: look.moss, seed: look.seed });

  // plinth and dark core
  F.box(bw + 0.1, 0.52, bd + 0.1, mat.stoneWall, 0, -0.1, 0);
  F.box(bw - 0.85, wallH + 0.7, bd - 0.85, mat.interior, 0, floorY - 0.05, 0);
  const rim = [[bw / 2, bd / 2], [-bw / 2, bd / 2], [-bw / 2, -bd / 2], [bw / 2, -bd / 2]];
  for (let e = 0; e < 4; e++) {
    const a = rim[e], c = rim[(e + 1) % 4];
    const len = Math.hypot(c[0] - a[0], c[1] - a[1]);
    for (let s = 0.2; s < len; s += 0.48) F.put('stone', { x: a[0] + ((c[0] - a[0]) * s) / len, y: 0.09 + r.float(-0.03, 0.05), z: a[1] + ((c[1] - a[1]) * s) / len, scale: [r.float(0.2, 0.3), r.float(0.14, 0.24), r.float(0.2, 0.28)], yaw: r.float(0, 6.3) });
  }

  // walls
  const side = look.engawa;
  const nFront = Math.max(4, Math.round(bw / 1.5));
  const door = look.door ?? r.int(1, nFront - 2);
  const front = Array.from({ length: nFront }, (_, i) => (i === door ? 'door' : i === 0 || i === nFront - 1 ? r.pick(['plaster', 'window', 'shoji']) : 'shoji'));
  const nBack = Math.max(3, Math.round(bw / 1.9));
  const back = Array.from({ length: nBack }, (_, i) => (i % 2 ? 'window' : r.pick(['plank', 'plaster', 'plank'])));
  const nSide = Math.max(2, Math.round(bd / 1.75));
  const gallery = Array.from({ length: nSide }, (_, i) => (i === nSide - 1 || i === 0 ? 'shoji' : 'window'));
  const plain = Array.from({ length: nSide }, (_, i) => (i % 2 ? 'window' : r.pick(['plank', 'plaster'])));
  facade(lib, r, F.sub(0, floorY, bd / 2, 0), bw, front, look, wallH);
  facade(lib, r, F.sub(0, floorY, -bd / 2, Math.PI), bw, back, look, wallH);
  for (const s of [1, -1]) facade(lib, r, F.sub((s * bw) / 2, floorY, 0, (s * Math.PI) / 2), bd, s === side ? gallery : plain, look, wallH);

  // band between wall head and thatch on the long sides
  const under = eaveY + R.rise * Math.max(0, 1 - (bd / 2 + 0.3) / (d / 2)) - R.drop + 0.34;
  for (const s of [1, -1]) {
    const W = F.sub(0, 0, (s * bd) / 2, s > 0 ? 0 : Math.PI);
    W.box(bw, under - top, 0.05, mat.wood, 0, top, -0.06, { color: WOOD.old });
    const n = Math.max(3, Math.round(bw / 1.5));
    for (let i = 0; i <= n; i++) W.box(0.1, under - top, 0.08, mat.wood, -bw / 2 + (i * bw) / n, top, -0.02, { color: WOOD.dark });
    if (under - top > 0.6) for (let i = 1; i < n - 1; i += 2) paperWindow(lib, W, -bw / 2 + ((i + 0.5) * bw) / n, top + 0.38, -0.0, (bw / n) * 0.6, 0.34, { bars: 0.1, sill: false });
  }

  // ends: gable walls with windows
  for (const s of [1, -1]) {
    if (!hip) gableWall(lib, r, F, R, s, s * (bw / 2 + 0.07), top, eaveY, look);
    else {
      const ledge = eaveY + R.rise * hip;
      const u = Math.max(0.02, (w / 2 + 0.15 - bw / 2 - 0.3) / (d * 0.42));
      const high = eaveY + R.rise * Math.min(hip, u) - R.drop + 0.3;
      F.box(0.05, high - top, bd, mat.wood, s * (bw / 2 - 0.05), top, 0, { color: WOOD.old });
      gableWall(lib, r, F, R, s, s * (R.gx - 0.5), ledge - 0.1, eaveY, look);
    }
  }

  // veranda: boards, edge beam, stubby posts on stones
  const deck = (x0, x1, z0, z1, alongX) => {
    const len = alongX ? x1 - x0 : z1 - z0, wide = alongX ? z1 - z0 : x1 - x0;
    const n = Math.round(wide / 0.235), pw = wide / n, m = Math.max(1, Math.round(len / 2.1));
    for (let k = 0; k < n; k++) for (let j = 0; j < m; j++) {
      const a = (j / m) * len, L = len / m - 0.008, colour = mul(WOOD.light, r.float(0.62, 0.95));
      if (alongX) F.box(L, 0.06, pw - 0.014, mat.wood, x0 + a + L / 2, floorY - 0.06, z0 + pw * (k + 0.5), { color: colour });
      else F.box(pw - 0.014, 0.06, L, mat.wood, x0 + pw * (k + 0.5), floorY - 0.06, z0 + a + L / 2, { color: colour });
    }
    const posts = Math.max(2, Math.round(len / 1.7));
    for (let j = 0; j <= posts; j++) {
      const t = j / posts;
      const px = alongX ? x0 + (x1 - x0) * t : side > 0 ? x1 - 0.07 : x0 + 0.07;
      const pz = alongX ? z1 - 0.07 : z0 + (z1 - z0) * t;
      F.box(0.11, floorY - 0.14, 0.11, mat.wood, px, 0.06, pz, { color: WOOD.dark });
      F.put('stone', { x: px, y: 0.04, z: pz, scale: [0.17, 0.11, 0.17], yaw: r.float(0, 6) });
    }
    if (alongX) F.box(len, 0.13, 0.1, mat.wood, (x0 + x1) / 2, floorY - 0.19, z1 - 0.04, { color: WOOD.dark });
    else F.box(0.1, 0.13, len, mat.wood, side > 0 ? x1 - 0.04 : x0 + 0.04, floorY - 0.19, (z0 + z1) / 2, { color: WOOD.dark });
  };
  const ew = 1.0;
  deck(-bw / 2, bw / 2 + (side > 0 ? ew : 0), bd / 2 + 0.1, bd / 2 + ew, true);
  if (side < 0) deck(-bw / 2 - ew, -bw / 2, bd / 2 + 0.1, bd / 2 + ew, true);
  deck(side > 0 ? bw / 2 + 0.1 : -bw / 2 - ew, side > 0 ? bw / 2 + ew : -bw / 2 - 0.1, -bd / 2, bd / 2 + 0.1, false);

  // step stone and sandals at the door
  const doorX = -bw / 2 + ((door + 0.5) * bw) / nFront;
  F.put('stone', { x: doorX, y: 0.1, z: bd / 2 + ew + 0.34, scale: [0.62, 0.17, 0.34], yaw: r.float(-0.1, 0.1) });
  for (const s of [-1, 1]) F.box(0.12, 0.035, 0.27, mat.plain, doorX + s * 0.1 + 0.18, 0.25, bd / 2 + ew + 0.3, { color: [0.45, 0.28, 0.1], yaw: s * 0.12, fine: true });

  F.claim(0, 0.3, w + 1.6, d + 2.2);
  F.glow(doorX, 0, bd / 2 + 2.2, 1.6);
  return { F, bw, bd, w, d, floorY, top, eaveY, doorX, door, nFront, side, R, front: bd / 2 + ew, smoke: F.at(R.L * 0.5 * (look.seed % 2 ? 1 : -1), eaveY + rise + 0.45, 0.1) };
}

/** White earthen storehouse with a tiled roof and a heavy door. */
export function kura(lib, r, x, z, yaw) {
  const { mat, kit, geo } = lib;
  const { lo, hi } = lib.span(x, z, 4.6, 5, yaw);
  const F = lib.frame(x, hi - 0.05, z, yaw);
  const white = hex('#f3ead8');
  F.box(4.75, hi - lo + 0.55, 5.15, mat.stoneWall, 0, lo - hi - 0.1, 0);
  F.box(4.4, 3.5, 4.8, mat.plaster, 0, 0.4, 0, { color: white });
  // tiled skirting with raised white diagonals
  for (const [sx, sz, ry, len] of [[0, 2.43, 0, 4.44], [0, -2.43, Math.PI, 4.44], [2.23, 0, Math.PI / 2, 4.84], [-2.23, 0, -Math.PI / 2, 4.84]]) {
    const W = F.sub(sx, 0.4, sz, ry);
    W.box(len, 1.25, 0.04, mat.roofTile, 0, 0, 0, { color: [0.75, 0.75, 0.8] });
    for (let px = -len / 2; px < len / 2 - 0.2; px += 0.42) for (const s of [1, -1]) {
      W.beam([px, s > 0 ? 0.04 : 1.2, 0.035], [Math.min(len / 2, px + 0.84), s > 0 ? 1.2 : 0.04, 0.035], 0.045, 0.02, mat.plaster, { color: white, fine: true, cast: false });
    }
    W.box(len + 0.08, 0.1, 0.09, mat.plaster, 0, 1.25, 0.01, { color: white });
  }
  // door with stepped plaster surround
  for (const [w, h, dep] of [[1.75, 2.22, 0.1], [1.5, 2.1, 0.18], [1.28, 1.98, 0.24]]) F.box(w, h, dep, mat.plaster, 0, 0.4, 2.4 + dep / 2 - 0.02, { color: white });
  F.box(1.06, 1.86, 0.05, mat.lacquerBlack, 0, 0.4, 2.66);
  for (const y of [0.75, 1.35, 1.95]) F.box(1.08, 0.07, 0.03, mat.bronze, 0, y, 2.7, { fine: true });
  F.add(geo.sphere(0.07, 8, 6), mat.bronze, { x: 0.18, y: 1.45, z: 2.73, fine: true });
  // upper window with open shutters
  F.box(0.75, 0.62, 0.06, mat.interior, 0, 2.85, 2.41);
  F.add(lattice(0.75, 0.62, 0.13, 0.035, 2), mat.wood, { x: 0, y: 2.85, z: 2.45, color: WOOD.black, fine: true });
  for (const s of [-1, 1]) F.box(0.42, 0.74, 0.14, mat.plaster, s * 0.66, 2.8, 2.56, { yaw: s * 0.75, color: white });
  const roof = kit.roof.make({ type: 'gable', w: 6.0, d: 5.8, rise: 1.75, detail: 2, ornament: 'oni', curve: 0.35 });
  F.parts(roof.parts, { y: 3.86, yaw: Math.PI / 2 });
  for (const s of [1, -1]) {
    const tri = new CB();
    const a = tri.vert(-2.2 * s, 3.9, 2.4 * s, 0, 0, white), b = tri.vert(2.2 * s, 3.9, 2.4 * s, 4.4, 0, white), c = tri.vert(0, 5.3, 2.4 * s, 2.2, 1.4, white);
    tri.tri(a, b, c);
    F.add(tri.build(), mat.plaster);
  }
  const s = kit.signs.plane({ text: '米蔵', w: 0.72, h: 0.4, style: 'kanban' });
  F.add(s.geo, s.mat, { x: 0, y: 2.62, z: 2.55 });
  F.claim(0, 0, 6, 6.4);
  return F;
}

/** A straw rice bale with rope bands, lying along x. */
export function ricebale(lib, F, x, y, z, ry = 0) {
  const { mat, geo } = lib;
  const B = F.sub(x, y, z, ry);
  B.add(geo.lathe([[0.001, -0.42], [0.2, -0.41], [0.27, -0.27], [0.285, 0], [0.27, 0.27], [0.2, 0.41], [0.001, 0.42]], 10), mat.thatch, { y: 0.27, roll: Math.PI / 2, color: [1.35, 1.15, 0.85] });
  for (const px of [-0.24, 0, 0.24]) B.add(geo.cylinder(0.29, 0.29, 0.035, 10, { open: true }), mat.plain, { x: px + 0.017, y: 0.27, roll: Math.PI / 2, color: [0.26, 0.17, 0.07], fine: true });
}

/** Open tool shed under a small thatch roof. */
export function shed(lib, r, x, z, yaw) {
  const { mat, geo } = lib;
  const { hi } = lib.span(x, z, 6, 3.6, yaw);
  const F = lib.frame(x, hi - 0.08, z, yaw);
  thatchRoof(lib, F.sub(0, 2.35, 0), r, { w: 6.6, d: 4.6, rise: 1.9, thick: 0.4, tint: [0.82, 0.78, 0.72], moss: 0.9, seed: 7, chigi: false });
  for (const px of [-2.6, -0.85, 0.85, 2.6]) for (const pz of [-1.3, 1.3]) {
    F.box(0.15, 3.0, 0.15, mat.wood, px, -0.3, pz, { color: WOOD.dark });
    F.put('stone', { x: px, y: 0.05, z: pz, scale: [0.2, 0.13, 0.2] });
  }
  for (let px = -2.55; px < 2.6; px += 0.215) F.box(0.2, 2.2, 0.035, mat.wood, px, 0, -1.34, { color: mul(WOOD.old, r.float(0.8, 1.2)) });
  F.beam([-2.8, 2.28, 1.3], [2.8, 2.28, 1.3], 0.13, 0.16, mat.wood, { color: WOOD.dark });
  for (const [px, py] of [[-1.75, 0], [-1.75, 0.5], [-0.85, 0], [-1.3, 0.98], [-0.85, 0.5]]) ricebale(lib, F, px, py, -0.85);
  // hoes, rakes and a spare cart wheel
  for (let i = 0; i < 3; i++) {
    const px = 0.5 + i * 0.34;
    F.rod([px, 0, -0.7], [px, 1.55, -1.25], 0.024, mat.wood, { color: WOOD.light });
    if (i < 2) F.box(0.22, 0.2, 0.035, mat.plain, px, 0.01, -0.69, { color: [0.05, 0.05, 0.055], pitch: -0.35 });
    else {
      F.box(0.5, 0.05, 0.05, mat.wood, px, 0.1, -0.73, { color: WOOD.mid });
      for (let k = -3; k <= 3; k++) F.box(0.025, 0.13, 0.025, mat.wood, px + k * 0.07, -0.02, -0.73, { color: WOOD.mid, fine: true });
    }
  }
  const W = F.sub(2.05, 0.62, -1.15, 0);
  const ring = Array.from({ length: 21 }, (_, i) => [Math.cos((i / 20) * 6.2832) * 0.58, Math.sin((i / 20) * 6.2832) * 0.58, 0]);
  W.add(geo.tube(ring, 0.055, 0.055, 5, { caps: false }), mat.wood, { color: WOOD.old });
  for (let k = 0; k < 6; k++) W.rod([0, 0, 0], [Math.cos((k / 6) * 6.2832) * 0.56, Math.sin((k / 6) * 6.2832) * 0.56, 0], 0.028, mat.wood, { color: WOOD.old });
  W.add(geo.cylinder(0.09, 0.09, 0.16, 8), mat.wood, { pitch: Math.PI / 2, z: -0.08, color: WOOD.dark });
  F.claim(0, 0, 7, 5);
  return F;
}
