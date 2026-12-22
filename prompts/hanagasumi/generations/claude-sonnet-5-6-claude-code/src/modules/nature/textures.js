// Every alpha texture the nature module needs, painted with canvas 2D from a seeded RNG.
// One 2048 atlas of 4x4 cells (512 px). Mips are built by hand so that alpha-tested foliage
// keeps the same coverage in the distance instead of thinning out.
import * as THREE from 'three';

const ATLAS = 2048, CELL = 512;
export const CELLS = {
  blossomA: [0, 0], blossomB: [1, 0], blossomC: [2, 0],
  yae: [0, 1], yama: [1, 1], weep: [2, 1], willow: [3, 1],
  pine: [0, 2], maple: [1, 2], broad: [2, 2], bamboo: [3, 2],
  vine: [0, 3], fern: [1, 3], cedar: [2, 3], azalea: [3, 3],
};

/** UV rectangle of a cell. v0 is the TOP of the painted picture (the texture is not flipped). */
export function rectOf(name, inset = 3) {
  const [c, r] = CELLS[name];
  const p = inset / ATLAS;
  return { u0: c / 4 + p, v0: r / 4 + p, u1: (c + 1) / 4 - p, v1: (r + 1) / 4 - p };
}

// ---------- colour helpers (sRGB 0..255) ----------
const rgb = (a, k = 1, alpha = 1) => `rgba(${Math.min(255, a[0] * k) | 0},${Math.min(255, a[1] * k) | 0},${Math.min(255, a[2] * k) | 0},${alpha})`;
const lerp3 = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];

// ---------- blossom ----------
// albedos lean cool pink: the golden-hour sun is very warm and turns neutral pink into salmon
const PAL = {
  yoshino: { core: [196, 62, 110], mid: [251, 198, 217], tip: [255, 239, 244], edge: [222, 128, 164] },
  yoshinoDeep: { core: [186, 54, 108], mid: [245, 160, 196], tip: [254, 214, 230], edge: [192, 76, 122] },
  white: { core: [208, 108, 138], mid: [253, 238, 242], tip: [255, 251, 250], edge: [208, 160, 180] },
  yae: { core: [168, 28, 90], mid: [234, 112, 164], tip: [250, 182, 212], edge: [166, 50, 104] },
};

function petalPath(g, R, w) {
  g.beginPath();
  g.moveTo(0, 0);
  g.bezierCurveTo(-w * 0.34, R * 0.16, -w * 0.66, R * 0.6, -w * 0.46, R * 0.87);
  g.quadraticCurveTo(-w * 0.32, R * 1.04, -w * 0.11, R * 0.99);
  g.lineTo(0, R * 0.86); // the notch every sakura petal has
  g.lineTo(w * 0.11, R * 0.99);
  g.quadraticCurveTo(w * 0.32, R * 1.04, w * 0.46, R * 0.87);
  g.bezierCurveTo(w * 0.66, R * 0.6, w * 0.34, R * 0.16, 0, 0);
  g.closePath();
}

/** One five-petal flower seen at an angle. squash foreshortens it, shade darkens it (depth). */
function flower(g, rng, x, y, R, pal, shade, { squash = 1, orient = 0, double = false } = {}) {
  g.save();
  g.translate(x, y);
  g.rotate(orient);
  g.scale(1, squash);
  g.rotate(rng.float(0, 6.28));
  const layers = double ? [[1, 0, 6], [0.78, 0.5, 6], [0.56, 1.05, 5], [0.36, 0.2, 5]] : [[1, 0, 5]];
  for (const [scale, turn, petals] of layers) {
    const r = R * scale;
    const lift = double ? 1 + (1 - scale) * 0.14 : 1;
    for (let i = 0; i < petals; i++) {
      g.save();
      g.rotate(turn + (i * Math.PI * 2) / petals + rng.float(-0.09, 0.09));
      const grad = g.createRadialGradient(0, 0, r * 0.06, 0, 0, r * 1.02);
      grad.addColorStop(0, rgb(pal.core, shade));
      grad.addColorStop(0.3, rgb(lerp3(pal.core, pal.mid, 0.75), shade * lift));
      grad.addColorStop(0.62, rgb(pal.mid, shade * lift));
      grad.addColorStop(1, rgb(pal.tip, shade * lift));
      g.fillStyle = grad;
      petalPath(g, r * rng.float(0.93, 1.06), r * 1.12 * rng.float(0.9, 1.08));
      g.fill();
      g.lineWidth = Math.max(0.9, r * 0.04);
      g.strokeStyle = rgb(pal.edge, shade, 0.55);
      g.stroke();
      g.lineWidth = Math.max(0.6, r * 0.022);
      g.strokeStyle = rgb(pal.edge, shade, 0.28);
      for (const s of [-1, 0, 1]) {
        g.beginPath();
        g.moveTo(0, r * 0.14);
        g.quadraticCurveTo(s * r * 0.12, r * 0.45, s * r * 0.22, r * rng.float(0.62, 0.74));
        g.stroke();
      }
      g.restore();
    }
  }
  // centre and stamens
  g.fillStyle = rgb(pal.core, shade * 0.86);
  g.beginPath();
  g.arc(0, 0, R * 0.14, 0, 7);
  g.fill();
  const n = double ? 6 : 13;
  for (let i = 0; i < n; i++) {
    const a = (i / n) * 6.283 + rng.float(-0.25, 0.25), l = R * rng.float(0.24, 0.46);
    g.strokeStyle = rgb([246, 214, 196], shade, 0.95);
    g.lineWidth = Math.max(0.7, R * 0.028);
    g.beginPath();
    g.moveTo(0, 0);
    g.lineTo(Math.cos(a) * l, Math.sin(a) * l);
    g.stroke();
    g.fillStyle = rng() < 0.6 ? rgb([255, 214, 96], shade) : rgb([168, 70, 60], shade);
    g.beginPath();
    g.arc(Math.cos(a) * l, Math.sin(a) * l, Math.max(0.9, R * 0.045), 0, 7);
    g.fill();
  }
  g.restore();
}

function bud(g, rng, x, y, r, shade) {
  const a = rng.float(0, 6.28);
  g.save();
  g.translate(x, y);
  g.rotate(a);
  g.fillStyle = rgb([122, 66, 62], shade);
  g.beginPath();
  g.ellipse(0, -r * 0.75, r * 0.42, r * 0.7, 0, 0, 7);
  g.fill();
  const grad = g.createRadialGradient(-r * 0.25, r * 0.2, 1, 0, 0, r * 1.3);
  grad.addColorStop(0, rgb([252, 170, 214], shade));
  grad.addColorStop(1, rgb([186, 52, 122], shade));
  g.fillStyle = grad;
  g.beginPath();
  g.ellipse(0, r * 0.1, r * 0.72, r, 0, 0, 7);
  g.fill();
  g.restore();
}

function twig(g, pts, w0, w1, color) {
  g.lineCap = 'round';
  for (let i = 0; i + 1 < pts.length; i++) {
    g.strokeStyle = color;
    g.lineWidth = w0 + (w1 - w0) * (i / Math.max(1, pts.length - 2));
    g.beginPath();
    g.moveTo(pts[i][0], pts[i][1]);
    g.lineTo(pts[i + 1][0], pts[i + 1][1]);
    g.stroke();
  }
}

function wander(rng, x, y, a, len, steps, jitter) {
  const pts = [[x, y]];
  for (let i = 0; i < steps; i++) {
    a += rng.float(-jitter, jitter);
    x += Math.cos(a) * (len / steps);
    y += Math.sin(a) * (len / steps);
    pts.push([x, y]);
  }
  return pts;
}

/** Irregular clump of flowers: dark ones at the back, bright ones in front, buds and twigs between. */
function cluster(g, rng, { pal, pal2, clumps, radius, flowerR, perClump, buds, double = false, twigs = 6, leaves = null }) {
  const cx = 256, cy = 256;
  for (let i = 0; i < twigs; i++) {
    const a = (i / twigs) * 6.283 + rng.float(-0.5, 0.5);
    twig(g, wander(rng, cx, cy + 20, a, radius * rng.float(0.7, 1.08), 6, 0.45), 9, 2, rgb([74, 48, 46]));
  }
  const centres = [];
  for (let i = 0; i < clumps; i++) {
    const a = i * 2.39996 + rng.float(-0.4, 0.4), d = radius * Math.sqrt((i + 0.5) / clumps) * rng.float(0.82, 1.06);
    centres.push([cx + Math.cos(a) * d, cy + Math.sin(a) * d * 0.92]);
  }
  for (const [layer, shade] of [[0, 0.7], [1, 0.87], [2, 1.0]]) {
    for (const [x, y] of centres) {
      const n = Math.round(rng.float(perClump[0], perClump[1]));
      for (let k = 0; k < n; k++) {
        const a = rng.float(0, 6.28), d = Math.sqrt(rng()) * flowerR * (layer === 0 ? 2.0 : 1.55);
        const fx = x + Math.cos(a) * d, fy = y + Math.sin(a) * d;
        if (Math.hypot(fx - cx, fy - cy) > 232 - flowerR) continue;
        const p = pal2 && rng() < 0.32 ? pal2 : pal;
        flower(g, rng, fx, fy, flowerR * rng.float(0.82, 1.14) * (layer === 2 ? 1 : 0.94), p, shade * rng.float(0.95, 1.04), { squash: rng.float(0.56, 1), orient: rng.float(0, 6.28), double });
      }
      if (leaves && layer === 1 && rng() < 0.55) leaf(g, rng, x, y, rng.float(36, 52), rng.float(0, 6.28), leaves[rng.int(0, leaves.length - 1)]);
      if (layer === 1) for (let b = 0; b < buds; b++) if (rng() < 0.6) bud(g, rng, x + rng.float(-42, 42), y + rng.float(-42, 42), flowerR * rng.float(0.28, 0.42), rng.float(0.86, 1));
    }
  }
}

function leaf(g, rng, x, y, len, angle, color, { wide = 0.42, mid = true } = {}) {
  g.save();
  g.translate(x, y);
  g.rotate(angle);
  const grad = g.createLinearGradient(0, -len * wide * 0.5, 0, len * wide * 0.5);
  grad.addColorStop(0, rgb(color, 1.14));
  grad.addColorStop(0.5, rgb(color, 0.94));
  grad.addColorStop(1, rgb(color, 0.78));
  g.fillStyle = grad;
  g.beginPath();
  g.moveTo(0, 0);
  g.bezierCurveTo(len * 0.25, -len * wide * 0.72, len * 0.68, -len * wide * 0.55, len, 0);
  g.bezierCurveTo(len * 0.68, len * wide * 0.55, len * 0.25, len * wide * 0.72, 0, 0);
  g.fill();
  if (mid) {
    g.strokeStyle = rgb(color, 0.6, 0.7);
    g.lineWidth = Math.max(1, len * 0.022);
    g.beginPath();
    g.moveTo(0, 0);
    g.quadraticCurveTo(len * 0.5, len * 0.03, len * 0.94, 0);
    g.stroke();
  }
  g.restore();
}

/** Vertical tiling: draw the same thing shifted up and down so the strip repeats seamlessly. */
function tiled(g, fn) {
  // strands repeat the cell inside its 3 px inset (see rectOf), so that is the period to paint
  for (const dy of [-CELL, 0, CELL]) {
    g.save();
    g.translate(0, 3);
    g.scale(1, (CELL - 6) / CELL);
    g.translate(0, dy);
    fn();
    g.restore();
  }
}

function weepCell(g, rng) {
  const spine = (y) => 256 + Math.sin((y / CELL) * 6.283 * 2) * 14 + Math.sin((y / CELL) * 6.283 * 3 + 1) * 8;
  tiled(g, () => {
    const pts = [];
    for (let y = -8; y <= CELL + 8; y += 16) pts.push([spine(y), y]);
    twig(g, pts, 6, 6, rgb([96, 66, 54]));
  });
  // same random sequence for each tile copy so that the strip matches at the seam
  const seeds = [];
  for (let i = 0; i < 44; i++) seeds.push({ y: (i / 44) * CELL + rng.float(-8, 8), dx: rng.gauss(0, 36), r: rng.float(20, 31), k: rng.int(1, 9999), shade: rng.float(0.78, 1.04), sq: rng.float(0.6, 1), o: rng.float(0, 6.28), deep: rng() < 0.3 });
  seeds.sort((a, b) => a.shade - b.shade);
  for (const s of seeds) {
    const base = rng.fork(`w${s.k}`);
    tiled(g, () => {
      const r = base.fork('a');
      const x = spine(s.y) + s.dx;
      twig(g, [[spine(s.y - 14), s.y - 14], [x, s.y]], 3, 2, rgb([128, 98, 60]));
      flower(g, r, x, s.y, s.r, s.deep ? PAL.yoshinoDeep : PAL.yoshino, s.shade, { squash: s.sq, orient: s.o });
      if (r() < 0.45) bud(g, r, x + r.float(-24, 24), s.y + r.float(8, 30), 9, 1);
    });
  }
}

function willowCell(g, rng) {
  const spine = (y) => 256 + Math.sin((y / CELL) * 6.283) * 18 + Math.sin((y / CELL) * 6.283 * 3) * 6;
  const leaves = [];
  for (let i = 0; i < 78; i++) leaves.push({ y: (i / 78) * CELL + rng.float(-6, 6), side: i % 2 ? 1 : -1, len: rng.float(52, 92), a: rng.float(0.28, 0.75), c: lerp3([116, 148, 46], [196, 206, 92], rng()), k: rng() });
  leaves.sort((a, b) => a.k - b.k);
  tiled(g, () => {
    const pts = [];
    for (let y = -8; y <= CELL + 8; y += 16) pts.push([spine(y), y]);
    twig(g, pts, 5, 5, rgb([132, 126, 62]));
    for (const l of leaves) leaf(g, rng, spine(l.y), l.y, l.len, 1.5708 - l.side * l.a, l.c, { wide: 0.17 });
  });
}

function pineCell(g, rng) {
  const tufts = [[256, 290, 1], [150, 250, 0.85], [362, 252, 0.85], [200, 170, 0.8], [318, 166, 0.8], [256, 112, 0.7], [130, 340, 0.66], [386, 340, 0.66], [256, 380, 0.7]];
  for (const [x, y] of tufts) twig(g, [[256, 430], [(256 + x) / 2, (430 + y) / 2 + 16], [x, y]], 13, 6, rgb([66, 48, 34]));
  for (const [layer, shade] of [[0, 0.62], [1, 0.84], [2, 1.05]]) {
    for (const [x, y, s] of tufts) {
      for (let i = 0; i < 46; i++) {
        const a = -1.5708 + rng.float(-1.75, 1.75) * (layer === 0 ? 1.25 : 1);
        const len = rng.float(62, 112) * s;
        const c = lerp3([22, 58, 36], [88, 132, 62], rng() * (layer / 2));
        g.strokeStyle = rgb(c, shade);
        g.lineWidth = rng.float(2.4, 4.2);
        g.lineCap = 'round';
        g.beginPath();
        g.moveTo(x + rng.float(-9, 9), y + rng.float(-9, 9));
        g.quadraticCurveTo(x + Math.cos(a) * len * 0.55, y + Math.sin(a) * len * 0.5, x + Math.cos(a) * len, y + Math.sin(a) * len * 0.82);
        g.stroke();
      }
    }
  }
}

/** Seven-lobed momiji leaf, painted light so the vertex colour decides red or green. */
function mapleLeaf(g, rng, x, y, R, angle, shade) {
  g.save();
  g.translate(x, y);
  g.rotate(angle);
  const lobes = [[-2.5, 0.42], [-1.7, 0.68], [-0.85, 0.92], [0, 1], [0.85, 0.92], [1.7, 0.68], [2.5, 0.42]];
  g.fillStyle = rgb([236, 232, 222], shade);
  g.beginPath();
  g.moveTo(0, 0);
  for (let i = 0; i < lobes.length; i++) {
    const [a, l] = lobes[i];
    const at = (da, k) => [Math.sin(a + da) * R * l * k, -Math.cos(a + da) * R * l * k];
    g.lineTo(...at(-0.4, 0.42));
    g.lineTo(...at(-0.13, 0.66));
    g.lineTo(...at(0, 1));
    g.lineTo(...at(0.13, 0.66));
    g.lineTo(...at(0.4, 0.42));
  }
  g.closePath();
  g.fill();
  g.strokeStyle = rgb([150, 140, 128], shade, 0.8);
  g.lineWidth = 1.6;
  for (const [a, l] of lobes) {
    g.beginPath();
    g.moveTo(0, 0);
    g.lineTo(Math.sin(a) * R * l * 0.82, -Math.cos(a) * R * l * 0.82);
    g.stroke();
  }
  g.beginPath();
  g.moveTo(0, 0);
  g.lineTo(0, R * 0.55);
  g.stroke();
  g.restore();
}

function scatter(rng, n, radius = 196) {
  const out = [];
  for (let i = 0; i < n; i++) {
    const a = i * 2.39996 + rng.float(-0.4, 0.4), d = radius * Math.sqrt((i + 0.5) / n) * rng.float(0.8, 1.08);
    out.push([256 + Math.cos(a) * d, 256 + Math.sin(a) * d * 0.94]);
  }
  return out;
}

function mapleCell(g, rng) {
  for (let i = 0; i < 6; i++) twig(g, wander(rng, 256, 280, (i / 6) * 6.283, 190, 5, 0.5), 7, 2, rgb([110, 80, 62]));
  for (const shade of [0.66, 0.84, 1.0]) for (const [x, y] of scatter(rng, 24)) mapleLeaf(g, rng, x + rng.float(-22, 22), y + rng.float(-22, 22), rng.float(30, 48), rng.float(0, 6.28), shade * rng.float(0.94, 1.05));
}

function broadCell(g, rng) {
  for (let i = 0; i < 7; i++) twig(g, wander(rng, 256, 290, (i / 7) * 6.283, 185, 5, 0.5), 7, 2, rgb([96, 78, 56]));
  for (const shade of [0.6, 0.82, 1.0]) for (const [x, y] of scatter(rng, 42)) leaf(g, rng, x + rng.float(-18, 18), y + rng.float(-18, 18), rng.float(46, 74), rng.float(0, 6.28), lerp3([188, 196, 160], [250, 252, 214], rng()).map((v) => v * shade), { wide: 0.54 });
}

function bambooCell(g, rng) {
  const nodes = [[256, 430], [240, 330], [276, 240], [250, 150]];
  twig(g, [[256, 500], ...nodes], 8, 4, rgb([142, 156, 72]));
  for (const shade of [0.66, 0.85, 1.02]) {
    for (const [x, y] of nodes) {
      for (const side of [-1, 1]) {
        const tx = x + side * rng.float(30, 80), ty = y - rng.float(5, 55);
        twig(g, [[x, y], [tx, ty]], 4, 2, rgb([134, 150, 66], shade));
        for (let i = 0; i < 3; i++) {
          const a = side > 0 ? rng.float(-0.5, 1.25) : rng.float(1.9, 3.65);
          leaf(g, rng, tx, ty, rng.float(96, 168), a, lerp3([96, 142, 46], [190, 204, 86], rng()).map((v) => v * shade), { wide: 0.15 });
        }
      }
    }
  }
}

function vineCell(g, rng) {
  const paths = [0, 1, 2].map((i) => ({ x: 170 + i * 86, amp: rng.float(18, 42), ph: rng.float(0, 6.28), f: i === 1 ? 2 : 1 }));
  const spine = (p, y) => p.x + Math.sin((y / CELL) * 6.283 * p.f + p.ph) * p.amp;
  const leaves = [];
  for (const p of paths) for (let i = 0; i < 26; i++) {
    const y = (i / 26) * CELL + rng.float(-8, 8);
    leaves.push({ p, y, side: rng.sign(), len: rng.float(30, 62), a: rng.float(0.2, 1.2), c: lerp3([58, 108, 40], [154, 178, 66], rng()), k: rng() });
  }
  leaves.sort((a, b) => a.k - b.k);
  tiled(g, () => {
    for (const p of paths) {
      const pts = [];
      for (let y = -8; y <= CELL + 8; y += 16) pts.push([spine(p, y), y]);
      twig(g, pts, 7, 7, rgb([86, 70, 40]));
    }
    for (const l of leaves) leaf(g, rng, spine(l.p, l.y), l.y, l.len, 1.5708 - l.side * l.a, l.c, { wide: 0.68 });
  });
}

function fernCell(g, rng) {
  for (let f = 0; f < 11; f++) {
    const a = -1.5708 + rng.float(-1.45, 1.45);
    const len = rng.float(200, 390) * (1 - Math.abs(a + 1.5708) * 0.18);
    const pts = [];
    let x = 256, y = 492, d = a;
    for (let i = 0; i <= 12; i++) {
      pts.push([x, y, d]);
      d += (a + 1.5708) * 0.09;
      x += Math.cos(d) * (len / 12);
      y += Math.sin(d) * (len / 12) + i * 0.9;
    }
    const c = lerp3([56, 110, 36], [146, 186, 66], rng());
    twig(g, pts, 5, 2, rgb(c, 0.7));
    for (let i = 1; i < 12; i++) {
      const [px, py, pd] = pts[i];
      const s = (1 - i / 13) * 62 + 8;
      leaf(g, rng, px, py, s, pd + 1.15, c, { wide: 0.3, mid: false });
      leaf(g, rng, px, py, s, pd - 1.15, c.map((v) => v * 0.84), { wide: 0.3, mid: false });
    }
  }
}

function cedarCell(g, rng) {
  for (const shade of [0.6, 0.82, 1.02]) {
    for (let b = 0; b < 9; b++) {
      const x0 = 256 + rng.float(-70, 70), y0 = 130 + rng.float(-40, 120);
      const a = 1.5708 + rng.float(-1.35, 1.35);
      const pts = wander(rng, x0, y0, a, rng.float(130, 220), 9, 0.22);
      twig(g, pts, 6, 2, rgb([108, 90, 66], shade));
      g.lineCap = 'round';
      for (let i = 1; i < pts.length; i++) {
        for (let k = 0; k < 9; k++) {
          const na = a + rng.float(-1.2, 1.2), l = rng.float(16, 34);
          g.strokeStyle = rgb(lerp3([180, 196, 172], [244, 250, 224], rng()), shade);
          g.lineWidth = 4.6;
          g.beginPath();
          g.moveTo(pts[i][0], pts[i][1]);
          g.lineTo(pts[i][0] + Math.cos(na) * l, pts[i][1] + Math.sin(na) * l);
          g.stroke();
        }
      }
    }
  }
}

function azaleaCell(g, rng) {
  for (const [x, y] of scatter(rng, 70, 205)) leaf(g, rng, x, y, rng.float(34, 56), rng.float(0, 6.28), lerp3([44, 78, 34], [108, 138, 52], rng()), { wide: 0.5 });
  const pal = { core: [140, 10, 84], mid: [226, 56, 140], tip: [248, 130, 196], edge: [150, 20, 96] };
  for (const [x, y] of scatter(rng, 36, 190)) flower(g, rng, x + rng.float(-14, 14), y + rng.float(-14, 14), rng.float(26, 38), pal, rng.float(0.8, 1.05), { squash: rng.float(0.65, 1), orient: rng.float(0, 6.28) });
}

// ---------- mips that keep alpha coverage ----------
/** data: level 0 RGBA of a size x size picture made of cells x cells independent cells. */
function buildMips(data, size, cells) {
  const cell = size / cells;
  const coverage = new Float32Array(cells * cells);
  const mean = [];
  for (let cy = 0; cy < cells; cy++) for (let cx = 0; cx < cells; cx++) {
    let n = 0, r = 0, gg = 0, b = 0, w = 0;
    for (let y = cy * cell; y < (cy + 1) * cell; y++) for (let x = cx * cell; x < (cx + 1) * cell; x++) {
      const i = (y * size + x) * 4;
      const a = data[i + 3];
      if (a >= 128) n++;
      if (a > 40) { r += data[i] * a; gg += data[i + 1] * a; b += data[i + 2] * a; w += a; }
    }
    coverage[cy * cells + cx] = n / (cell * cell);
    mean.push(w ? [r / w, gg / w, b / w] : [128, 128, 128]);
  }
  // bleed the average colour into empty pixels so mip and bilinear fringes never turn black
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const i = (y * size + x) * 4;
    if (data[i + 3] < 6) {
      const m = mean[Math.floor(y / cell) * cells + Math.floor(x / cell)];
      data[i] = m[0]; data[i + 1] = m[1]; data[i + 2] = m[2];
    }
  }
  const mips = [{ data: new Uint8Array(data.buffer.slice(0)), width: size, height: size }];
  let prev = data, w = size;
  while (w > 1) {
    const h = w >> 1;
    const next = new Uint8ClampedArray(h * h * 4);
    for (let y = 0; y < h; y++) for (let x = 0; x < h; x++) {
      let r = 0, gg = 0, b = 0, a = 0, ws = 0;
      for (let k = 0; k < 4; k++) {
        const i = (((y * 2 + (k >> 1)) * w) + x * 2 + (k & 1)) * 4;
        const al = prev[i + 3] + 1;
        r += prev[i] * al; gg += prev[i + 1] * al; b += prev[i + 2] * al; ws += al; a += prev[i + 3];
      }
      const o = (y * h + x) * 4;
      next[o] = r / ws; next[o + 1] = gg / ws; next[o + 2] = b / ws; next[o + 3] = a / 4;
    }
    const out = new Uint8Array(next.length);
    out.set(next);
    const mc = h / cells;
    if (mc >= 4) {
      // scale alpha per cell until the share of pixels above the cut matches level 0
      const hist = new Uint32Array(256);
      for (let cy = 0; cy < cells; cy++) for (let cx = 0; cx < cells; cx++) {
        const target = coverage[cy * cells + cx];
        if (target <= 0) continue;
        hist.fill(0);
        for (let y = cy * mc; y < (cy + 1) * mc; y++) for (let x = cx * mc; x < (cx + 1) * mc; x++) hist[next[(y * h + x) * 4 + 3]]++;
        let acc = 0, t = 255;
        const want = target * mc * mc;
        while (t > 1 && acc + hist[t] < want) acc += hist[t--];
        const s = Math.min(4, 128 / Math.max(1, t));
        for (let y = cy * mc; y < (cy + 1) * mc; y++) for (let x = cx * mc; x < (cx + 1) * mc; x++) {
          const i = (y * h + x) * 4 + 3;
          out[i] = Math.min(255, next[i] * s);
        }
      }
    }
    mips.push({ data: out, width: h, height: h });
    prev = next;
    w = h;
  }
  return mips;
}

function toTexture(canvas, cells, anisotropy) {
  const size = canvas.width;
  const data = canvas.getContext('2d', { willReadFrequently: true }).getImageData(0, 0, size, size).data;
  const mips = buildMips(data, size, cells);
  const t = new THREE.DataTexture(mips[0].data, size, size, THREE.RGBAFormat, THREE.UnsignedByteType);
  t.mipmaps = mips;
  t.generateMipmaps = false;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.magFilter = THREE.LinearFilter;
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = anisotropy;
  t.needsUpdate = true;
  return t;
}

export function createAtlas(rng, renderer) {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = ATLAS;
  const g = canvas.getContext('2d', { willReadFrequently: true });
  const cell = (name, fn) => {
    const [c, r] = CELLS[name];
    g.save();
    g.translate(c * CELL, r * CELL);
    g.beginPath();
    g.rect(0, 0, CELL, CELL);
    g.clip();
    fn(rng.fork(name));
    g.restore();
  };
  cell('blossomA', (r) => cluster(g, r, { pal: PAL.yoshino, pal2: PAL.white, clumps: 17, radius: 180, flowerR: 33, perClump: [2, 4], buds: 1 }));
  cell('blossomB', (r) => cluster(g, r, { pal: PAL.yoshino, pal2: PAL.yoshinoDeep, clumps: 15, radius: 182, flowerR: 34, perClump: [2, 4], buds: 3 }));
  cell('blossomC', (r) => cluster(g, r, { pal: PAL.yoshino, pal2: PAL.white, clumps: 8, radius: 186, flowerR: 36, perClump: [1, 3], buds: 2, twigs: 8 }));
  cell('yae', (r) => cluster(g, r, { pal: PAL.yae, pal2: PAL.yoshinoDeep, clumps: 14, radius: 172, flowerR: 38, perClump: [1, 3], buds: 2, double: true }));
  cell('yama', (r) => cluster(g, r, { pal: PAL.white, pal2: PAL.white, clumps: 13, radius: 182, flowerR: 31, perClump: [1, 3], buds: 1, twigs: 8, leaves: [[178, 96, 62], [150, 74, 52], [190, 132, 66]] }));
  cell('weep', (r) => weepCell(g, r));
  cell('willow', (r) => willowCell(g, r));
  cell('pine', (r) => pineCell(g, r));
  cell('maple', (r) => mapleCell(g, r));
  cell('broad', (r) => broadCell(g, r));
  cell('bamboo', (r) => bambooCell(g, r));
  cell('vine', (r) => vineCell(g, r));
  cell('fern', (r) => fernCell(g, r));
  cell('cedar', (r) => cedarCell(g, r));
  cell('azalea', (r) => azaleaCell(g, r));
  return toTexture(canvas, 4, Math.min(8, renderer.capabilities.getMaxAnisotropy()));
}

// ---------- close-up sprays: the blossom the camera can almost touch ----------
/** A loose spray of a dozen large flowers with buds and twigs, ragged at the edge. */
function sprayCell(g, rng, { pal, pal2, double = false, leaves = null }) {
  const C = 256;
  for (let i = 0; i < 5; i++) {
    const a = (i / 5) * 6.283 + rng.float(-0.4, 0.4);
    twig(g, wander(rng, C + rng.float(-18, 18), C + rng.float(-10, 40), a, rng.float(120, 180), 5, 0.4), 8, 2.5, rgb([92, 62, 56]));
  }
  // buds peep out from behind the flowers on short stalks
  for (let i = 0; i < 7; i++) {
    const a = rng.float(0, 6.283), d = rng.float(170, 218);
    const x = C + Math.cos(a) * d, y = C + Math.sin(a) * d * 0.94;
    twig(g, [[C + Math.cos(a) * d * 0.6, C + Math.sin(a) * d * 0.57], [x, y]], 4, 3, rgb([104, 70, 62]));
    bud(g, rng, x, y, rng.float(10, 15), rng.float(0.86, 1));
  }
  const spots = [];
  const place = (n, spread, gap) => {
    for (let tries = 0, made = 0; tries < 200 && made < n; tries++) {
      const a = rng.float(0, 6.283), d = Math.sqrt(rng()) * spread;
      const x = C + Math.cos(a) * d, y = C + Math.sin(a) * d * 0.94;
      if (spots.some(([sx, sy]) => Math.hypot(x - sx, y - sy) < gap)) continue;
      spots.push([x, y]);
      made++;
    }
  };
  // back layer in shade, front layer lit: the card has depth of its own
  place(7, 170, 80);
  const back = spots.splice(0);
  for (const [x, y] of back) flower(g, rng, x, y, rng.float(54, 64), pal2 || pal, rng.float(0.8, 0.88), { squash: rng.float(0.6, 1), orient: rng.float(0, 6.28), double });
  if (leaves) for (let i = 0; i < 9; i++) leaf(g, rng, C + rng.float(-110, 110), C + rng.float(-110, 110), rng.float(64, 108), rng.float(0, 6.28), leaves[rng.int(0, leaves.length - 1)]);
  place(9, 172, 76);
  for (const [x, y] of spots) flower(g, rng, x, y, rng.float(58, 74), pal, rng.float(0.95, 1.05), { squash: rng.float(0.62, 1), orient: rng.float(0, 6.28), double });
}

/** UV rectangle in the 2x2 spray atlas. 0 pink, 1 pale, 2 double, 3 white with young leaves. */
export function sprayRect(k) {
  const p = 3 / 1024, c = k % 2, r = k >> 1;
  return { u0: c / 2 + p, v0: r / 2 + p, u1: (c + 1) / 2 - p, v1: (r + 1) / 2 - p };
}

export function createSprayAtlas(rng, renderer) {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 1024;
  const g = canvas.getContext('2d', { willReadFrequently: true });
  const styles = [
    { pal: PAL.yoshino, pal2: PAL.yoshinoDeep },
    { pal: PAL.white, pal2: PAL.yoshino },
    { pal: PAL.yae, pal2: PAL.yae, double: true },
    { pal: PAL.white, pal2: PAL.yoshino, leaves: [[178, 96, 62], [150, 74, 52], [190, 132, 66]] },
  ];
  styles.forEach((style, k) => {
    g.save();
    g.translate((k % 2) * CELL, (k >> 1) * CELL);
    g.beginPath();
    g.rect(0, 0, CELL, CELL);
    g.clip();
    sprayCell(g, rng.fork(`spray${k}`), style);
    g.restore();
  });
  return toTexture(canvas, 2, Math.min(8, renderer.capabilities.getMaxAnisotropy()));
}

/** Single open blooms, one to a cell, for the few inches round the lens. Same order as the sprays. */
export function createFlowerAtlas(rng, renderer) {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 1024;
  const g = canvas.getContext('2d', { willReadFrequently: true });
  [[PAL.yoshino], [PAL.white], [PAL.yae, true], [PAL.white]].forEach(([pal, double], k) => {
    flower(g, rng.fork(`bloom${k}`), (k % 2) * CELL + 256, (k >> 1) * CELL + 256, 226, pal, 1, { double: !!double });
  });
  return toTexture(canvas, 2, Math.min(8, renderer.capabilities.getMaxAnisotropy()));
}

/** Fallen petals seen from above, denser in the middle: two round patches and two long drifts. */
/**
 * Fallen petals as data, tiling every 1.6 m: r = how pale, g = the petal's rank (which ones are
 * present where the carpet is thin), a = cover. The colour is made in the shader.
 */
export function createCarpet(rng, renderer) {
  const size = 1024;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const g = canvas.getContext('2d', { willReadFrequently: true });
  const tones = [140, 204, 64, 242, 14];
  for (let i = 0; i < 2100; i++) {
    const x = rng.float(0, size), y = rng.float(0, size), r = rng.float(22, 34), a = rng.float(0, 6.28), squash = rng.float(0.5, 1);
    g.fillStyle = `rgb(${tones[rng.int(0, tones.length - 1)]},${Math.floor(rng.float(0, 255))},0)`;
    // wrap round the edges so the tile has no seam
    for (const ox of [-size, 0, size]) for (const oy of [-size, 0, size]) {
      if (x + ox < -r || x + ox > size + r || y + oy < -r || y + oy > size + r) continue;
      g.save();
      g.translate(x + ox, y + oy);
      g.rotate(a);
      g.scale(1, squash);
      g.translate(0, -r * 0.5);
      petalPath(g, r, r * 1.05);
      g.fill();
      g.restore();
    }
  }
  const data = new Uint8Array(g.getImageData(0, 0, size, size).data.buffer.slice(0));
  for (let i = 0; i < data.length; i += 4) if (data[i + 3] < 8) { data[i] = 128; data[i + 1] = 128; data[i + 2] = 0; }
  const tex = new THREE.DataTexture(data, size, size, THREE.RGBAFormat, THREE.UnsignedByteType);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.magFilter = THREE.LinearFilter;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.generateMipmaps = true;
  tex.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  tex.needsUpdate = true;
  return tex;
}

/** Bark surfaces baked with the kit's GPU baker (albedo, normal, roughness). uv.x runs round the trunk. */
export const BARK = {
  // cherry: dark red-brown satin with horizontal lenticels, moss and pale lichen
  sakura: { size: 1024, tile: 1.6, bump: 0.035, glsl: `
    float warp=fbm(uv,vec2(5.,4.),5);
    vec3 w=worley(uv+vec2(warp*.11,warp*.03),vec2(9.,3.));
    float ridge=smoothstep(.0,.3,w.y-w.x);
    float n=fbm(uv,vec2(36.,18.),4);
    vec3 base=mix(vec3(.060,.030,.027),vec3(.158,.086,.064),fbm(uv+.2,vec2(6.,9.),4));
    col=base*(.62+.75*n);
    col=mix(col*.42,col,ridge);
    float band=vn(vec2(uv.x+warp*.02,uv.y+fbm(uv,vec2(8.,3.),3)*.012),vec2(9.,74.));
    float dash=smoothstep(.66,.8,band)*smoothstep(.35,.7,vn(uv+.37,vec2(22.,11.)));
    col=mix(col,vec3(.36,.24,.17)*(.7+.5*n),dash*.8);
    float lichen=smoothstep(.64,.76,fbm(uv+.71,vec2(7.,8.),5));
    col=mix(col,vec3(.27,.29,.22)*(.6+.8*n),lichen*.62);
    float moss=smoothstep(.6,.74,fbm(uv+.13,vec2(4.,3.),5));
    col=mix(col,vec3(.050,.085,.012)*(.5+1.2*vn(uv,vec2(130.,130.))),moss*.85);
    height=ridge*.55+dash*.2+n*.2+moss*.12; rough=.74+.2*moss+.1*(1.-ridge); ao=.55+.45*ridge;` },
  // black pine: thick dark plates split by deep furrows
  pine: { size: 512, tile: 1.3, bump: 0.09, glsl: `
    float warp=fbm(uv,vec2(4.,4.),4);
    vec3 w=worley(uv+vec2(warp*.12,warp*.06),vec2(8.,5.));
    float plate=smoothstep(.02,.22,w.y-w.x), n=fbm(uv,vec2(34.),4);
    col=mix(vec3(.010,.008,.008),mix(vec3(.060,.048,.042),vec3(.140,.092,.066),w.z)*(.6+.8*n),plate);
    col=mix(col,vec3(.11,.13,.09),smoothstep(.66,.8,fbm(uv+.4,vec2(6.),5))*.5);
    height=plate*.8+n*.2; rough=.94; ao=.35+.65*plate;` },
};
