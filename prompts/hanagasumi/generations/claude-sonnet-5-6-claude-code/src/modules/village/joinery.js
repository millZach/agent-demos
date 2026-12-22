// Cheap joinery: paper-screen lattices built from single-faced slats (a tenth the triangles of boxes).
import { CB } from './lib.js';

const cache = new Map();
/** Lattice of thin slats, base at y = 0, facing +z: a front face and two cheeks per slat. */
export function lattice(w, h, spacing = 0.18, bar = 0.02, rails = 4, depth = 0.025) {
  const key = `${w.toFixed(3)},${h.toFixed(3)},${spacing},${bar},${rails},${depth}`;
  let g = cache.get(key);
  if (g) return g;
  const b = new CB();
  const n = [], quad = (pts, uv) => {
    const ids = pts.map((p, i) => b.vert(p[0], p[1], p[2], uv[i][0], uv[i][1]));
    b.quad(ids[0], ids[1], ids[2], ids[3]);
    const ax = pts[1][0] - pts[0][0], ay = pts[1][1] - pts[0][1], az = pts[1][2] - pts[0][2];
    const bx = pts[3][0] - pts[0][0], by = pts[3][1] - pts[0][1], bz = pts[3][2] - pts[0][2];
    let nx = ay * bz - az * by, ny = az * bx - ax * bz, nz = ax * by - ay * bx;
    const l = Math.hypot(nx, ny, nz) || 1;
    for (let i = 0; i < 4; i++) n.push(nx / l, ny / l, nz / l);
  };
  const front = depth / 2, back = -depth / 2;
  const count = Math.max(1, Math.round(w / spacing));
  for (let i = 0; i <= count; i++) {
    const x = -w / 2 + (i * w) / count, x0 = x - bar / 2, x1 = x + bar / 2;
    quad([[x0, 0, front], [x1, 0, front], [x1, h, front], [x0, h, front]], [[x0, 0], [x1, 0], [x1, h], [x0, h]]);
    quad([[x1, 0, front], [x1, 0, back], [x1, h, back], [x1, h, front]], [[0, 0], [depth, 0], [depth, h], [0, h]]);
    quad([[x0, 0, back], [x0, 0, front], [x0, h, front], [x0, h, back]], [[0, 0], [depth, 0], [depth, h], [0, h]]);
  }
  for (let k = 0; k < rails; k++) {
    const y = (k / Math.max(1, rails - 1)) * (h - bar), y1 = y + bar, z = front - 0.006;
    quad([[-w / 2, y, z], [w / 2, y, z], [w / 2, y1, z], [-w / 2, y1, z]], [[0, y], [w, y], [w, y1], [0, y1]]);
    quad([[-w / 2, y1, z], [w / 2, y1, z], [w / 2, y1, back], [-w / 2, y1, back]], [[0, 0], [w, 0], [w, depth], [0, depth]]);
  }
  g = b.build(n);
  cache.set(key, g);
  return g;
}
