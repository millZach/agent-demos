// Ready-made Japanese architectural pieces. Each returns parts [{geo, mat, fine?}] (or one geometry) for kit.Batch.
import * as THREE from 'three';
import { Builder, box, cylinder, lathe, tube, ribbon, place, ensure, paint } from './geo.js';

const lerp = (a, b, t) => a + (b - a) * t;

export function createArch(mat) {
  /** Paper lantern, base at y=0. */
  function chochin({ r = 0.22, h = 0.5, body = mat.lanternRed } = {}) {
    const profile = [[r * 0.5, 0], [r * 0.82, h * 0.09], [r * 0.98, h * 0.3], [r, h * 0.52], [r * 0.96, h * 0.74], [r * 0.8, h * 0.92], [r * 0.5, h]];
    return [
      { geo: lathe(profile, 10), mat: body, cast: false },
      { geo: cylinder(r * 0.54, r * 0.54, h * 0.09, 10), mat: mat.lacquerBlack, cast: false },
      { geo: place(cylinder(r * 0.54, r * 0.54, h * 0.09, 10), 0, h * 0.93, 0), mat: mat.lacquerBlack, cast: false },
      { geo: place(cylinder(0.008, 0.008, h * 0.35, 4), 0, h, 0), mat: mat.lacquerBlack, cast: false, fine: true },
    ];
  }

  /** Split curtain hung from y=0 downward, facing +z. Has aSway so it stirs in the wind. Use with kit.mat.cloth. */
  function noren({ w = 1.8, h = 0.75, strips = 4 } = {}) {
    const b = new Builder();
    const sway = [];
    const sw = w / strips;
    for (let s = 0; s < strips; s++) {
      const x0 = -w / 2 + s * sw + 0.018, x1 = x0 + sw - 0.036;
      const top = s === 0 ? 0 : 0;
      const rows = [];
      for (let j = 3; j >= 0; j--) {
        const k = j / 3, y = top - k * h;
        rows.push([[x0, y, Math.sin(s * 2.1 + k * 2) * 0.025 * k, x0, y], [(x0 + x1) / 2, y, Math.sin(s * 2.1 + 1 + k * 2) * 0.03 * k, (x0 + x1) / 2, y], [x1, y, Math.sin(s * 2.1 + 2 + k * 2) * 0.025 * k, x1, y]]);
        for (let i = 0; i < 3; i++) sway.push(0.09 * k * k);
      }
      b.grid(rows);
    }
    const g = b.build();
    g.setAttribute('aSway', new THREE.Float32BufferAttribute(sway, 1));
    return g;
  }

  /** Wooden slat lattice (koshi), base at y=0, facing +z. */
  function lattice({ w = 2, h = 1.8, spacing = 0.15, bar = 0.04, depth = 0.05, rails = 3 } = {}) {
    const geos = [];
    const n = Math.max(1, Math.round(w / spacing));
    for (let i = 0; i <= n; i++) geos.push(place(box(bar, h, depth), -w / 2 + (i * w) / n, 0, 0));
    for (let r = 0; r < rails; r++) geos.push(place(box(w, bar * 1.2, depth * 0.6), 0, (r / Math.max(1, rails - 1)) * (h - bar), -depth * 0.3));
    return merge(geos);
  }
  function merge(geos) {
    let nv = 0, ni = 0;
    for (const g of geos) { nv += g.attributes.position.count; ni += g.index.count; }
    const pos = new Float32Array(nv * 3), nor = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), col = new Float32Array(nv * 3), idx = new Uint32Array(ni);
    let v = 0, i = 0;
    for (const g of geos) {
      pos.set(g.attributes.position.array, v * 3); nor.set(g.attributes.normal.array, v * 3);
      uv.set(g.attributes.uv.array, v * 2); col.set(g.attributes.color.array, v * 3);
      const a = g.index.array;
      for (let k = 0; k < a.length; k++) idx[i++] = a[k] + v;
      v += g.attributes.position.count;
    }
    const out = new THREE.BufferGeometry();
    out.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    out.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
    out.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    out.setAttribute('color', new THREE.BufferAttribute(col, 3));
    out.setIndex(new THREE.BufferAttribute(idx, 1));
    return out;
  }

  /** Posts and two rails along [[x,y,z]] (the y of each point is the floor height). */
  function railing(points, { height = 0.95, spacing = 1.6, rail = 0.055, post = 0.12, material = mat.lacquer, caps = true } = {}) {
    const parts = [];
    const pts = [];
    for (let i = 0; i + 1 < points.length; i++) {
      const a = points[i], b = points[i + 1], len = Math.hypot(b[0] - a[0], b[2] - a[2]);
      const n = Math.max(1, Math.round(len / spacing));
      for (let k = 0; k < n; k++) pts.push([lerp(a[0], b[0], k / n), lerp(a[1], b[1], k / n), lerp(a[2], b[2], k / n)]);
    }
    pts.push(points[points.length - 1]);
    pts.forEach((p, i) => {
      const yaw = Math.atan2((pts[Math.min(i + 1, pts.length - 1)][0] - pts[Math.max(i - 1, 0)][0]), (pts[Math.min(i + 1, pts.length - 1)][2] - pts[Math.max(i - 1, 0)][2]));
      parts.push({ geo: place(box(post, height + 0.08, post), p[0], p[1], p[2], yaw), mat: material });
      if (caps && (i === 0 || i === pts.length - 1 || i % 4 === 0)) {
        parts.push({ geo: place(lathe([[0.07, 0], [0.1, 0.05], [0.06, 0.1], [0.085, 0.17], [0.05, 0.25], [0.001, 0.3]], 8), p[0], p[1] + height + 0.08, p[2]), mat: mat.bronze, fine: true });
      }
    });
    for (const h of [height, height * 0.55]) parts.push({ geo: tube(pts.map((p) => [p[0], p[1] + h, p[2]]), rail, rail * 0.85, 6), mat: material });
    return parts;
  }

  /** Arched wooden bridge from a to b ([x,y,z]). waterY adds piles down into the water. */
  function archedBridge(a, b, { width = 4, rise, waterY = null, rail = mat.lacquer, deck = mat.wood } = {}) {
    const len = Math.hypot(b[0] - a[0], b[2] - a[2]);
    rise ??= Math.max(0.6, len * 0.09);
    const dx = (b[0] - a[0]) / len, dz = (b[2] - a[2]) / len;
    const n = Math.max(10, Math.round(len / 0.9));
    const at = (k, off = 0, lift = 0) => [lerp(a[0], b[0], k) - dz * off, lerp(a[1], b[1], k) + Math.sin(Math.PI * k) * rise + lift, lerp(a[2], b[2], k) + dx * off];
    const line = (off, lift) => Array.from({ length: n + 1 }, (_, i) => at(i / n, off, lift));
    const parts = [];
    const top = ribbon(line(0, 0.12), width, { segmentsAcross: 2 });
    const under = ribbon(line(0, -0.14), width);
    under.index.array.reverse();
    under.computeVertexNormals();
    parts.push({ geo: top, mat: deck }, { geo: under, mat: deck });
    for (const s of [1, -1]) {
      parts.push({ geo: tube(line((s * width) / 2, -0.02), 0.09, 0.19, 4), mat: rail });
      parts.push(...railing(line(s * (width / 2 - 0.1), 0.12).filter((_, i) => i % 2 === 0 || i === n), { material: rail, spacing: 1.7 }));
      parts.push({ geo: tube(line(s * (width / 2 - 0.45), -0.32), 0.11, 0.15, 6), mat: mat.woodDark });
    }
    if (waterY !== null) {
      const count = Math.max(0, Math.floor(len / 5.5) - 1);
      for (let i = 1; i <= count; i++) {
        const k = i / (count + 1);
        for (const s of [1, -1]) {
          const p = at(k, s * (width / 2 - 0.45), -0.3);
          parts.push({ geo: place(cylinder(0.14, 0.16, Math.max(0.2, p[1] - waterY + 1.4), 8), p[0], waterY - 1.4, p[2]), mat: mat.woodDark });
        }
      }
    }
    return parts;
  }

  /** Sagging plank-and-rope bridge from a to b. */
  function ropeBridge(a, b, { width = 2.2, sag } = {}) {
    const len = Math.hypot(b[0] - a[0], b[2] - a[2]);
    sag ??= len * 0.07;
    const dx = (b[0] - a[0]) / len, dz = (b[2] - a[2]) / len;
    const yaw = Math.atan2(dx, dz);
    const at = (k, off = 0, lift = 0) => [lerp(a[0], b[0], k) - dz * off, lerp(a[1], b[1], k) - 4 * sag * k * (1 - k) + lift, lerp(a[2], b[2], k) + dx * off];
    const parts = [];
    const n = Math.round(len / 0.42);
    for (let i = 0; i <= n; i++) {
      const p = at(i / n);
      parts.push({ geo: place(paint(box(width, 0.07, 0.32), i % 3 === 0 ? 0x9c8468 : 0xffffff), p[0], p[1], p[2], yaw), mat: mat.wood });
    }
    const m = 24;
    for (const s of [1, -1]) {
      const rope = (off, lift, r) => tube(Array.from({ length: m + 1 }, (_, i) => at(i / m, off, lift)), r, r, 5);
      parts.push({ geo: rope((s * width) / 2, 1.05, 0.045), mat: mat.woodDark });
      parts.push({ geo: rope((s * width) / 2, 0.05, 0.05), mat: mat.woodDark });
      for (let i = 1; i < n; i += 3) {
        const p = at(i / n, (s * width) / 2);
        parts.push({ geo: place(cylinder(0.018, 0.018, 1.04, 4), p[0], p[1], p[2]), mat: mat.woodDark, fine: true });
      }
      for (const k of [0, 1]) {
        const p = at(k, (s * width) / 2);
        parts.push({ geo: place(cylinder(0.13, 0.16, 1.7, 8), p[0], p[1] - 0.3, p[2]), mat: mat.woodDark });
      }
    }
    return parts;
  }

  /** Torii gate standing at y=0, passage along z. */
  function torii({ width = 3, height = 3.4, color = mat.lacquer } = {}) {
    const r = width * 0.055;
    const parts = [];
    for (const s of [1, -1]) {
      parts.push({ geo: place(cylinder(r * 0.86, r, height, 10), (s * width) / 2, 0, 0), mat: color });
      parts.push({ geo: place(cylinder(r * 1.25, r * 1.4, height * 0.09, 10), (s * width) / 2, 0, 0), mat: mat.lacquerBlack });
    }
    parts.push({ geo: place(box(width * 1.18, height * 0.07, r * 1.1), 0, height * 0.74, 0), mat: color });
    parts.push({ geo: place(box(r * 1.3, height * 0.16, r * 0.8), 0, height * 0.81, 0), mat: color });
    const curve = (y, half) => Array.from({ length: 9 }, (_, i) => { const k = i / 4 - 1; return [k * half, y + Math.pow(Math.abs(k), 3) * height * 0.07, 0]; });
    parts.push({ geo: tube(curve(height * 0.985, width * 0.74), r * 1.05, height * 0.035, 4), mat: color });
    parts.push({ geo: tube(curve(height * 1.05, width * 0.8), r * 1.45, height * 0.035, 4), mat: mat.lacquerBlack });
    return parts;
  }

  /** Stone lantern (toro), base at y=0, about h metres tall. */
  function stoneLantern({ h = 1.6 } = {}) {
    const k = h / 1.6;
    const s = (g) => g.scale(k, k, k);
    return [
      { geo: s(lathe([[0.001, 0], [0.36, 0], [0.34, 0.12], [0.2, 0.2], [0.13, 0.3], [0.11, 0.78], [0.14, 0.86], [0.32, 0.92], [0.3, 1.0], [0.001, 1.01]], 8)), mat: mat.stone },
      { geo: s(place(box(0.3, 0.26, 0.3), 0, 1.0, 0)), mat: mat.lanternWarm, cast: false },
      ...[[1, 1], [1, -1], [-1, 1], [-1, -1]].map(([x, z]) => ({ geo: s(place(box(0.07, 0.27, 0.07), x * 0.15, 1.0, z * 0.15)), mat: mat.stone, fine: true })),
      { geo: s(lathe([[0.001, 1.26], [0.24, 1.26], [0.5, 1.29], [0.46, 1.34], [0.18, 1.46], [0.07, 1.5], [0.1, 1.55], [0.05, 1.62], [0.001, 1.66]], 6)), mat: mat.stone },
    ];
  }

  /** Pagoda spire (sorin), base at y=0. */
  function sorin({ h = 7, material = mat.bronze } = {}) {
    const k = h / 7;
    const parts = [
      { geo: cylinder(0.55 * k, 0.75 * k, 0.6 * k, 8), mat: material },
      { geo: place(lathe([[0.001, 0], [0.55 * k, 0], [0.42 * k, 0.28 * k], [0.14 * k, 0.48 * k], [0.001, 0.5 * k]], 10), 0, 0.6 * k, 0), mat: material },
      { geo: place(cylinder(0.09 * k, 0.11 * k, 5.4 * k, 6), 0, 0.9 * k, 0), mat: material },
    ];
    for (let i = 0; i < 9; i++) {
      const g = new THREE.TorusGeometry((0.52 - i * 0.022) * k, 0.07 * k, 5, 14);
      g.rotateX(Math.PI / 2);
      parts.push({ geo: place(ensure(g), 0, (1.45 + i * 0.44) * k, 0), mat: material });
    }
    parts.push({ geo: place(lathe([[0.001, 0], [0.34 * k, 0.12 * k], [0.12 * k, 0.45 * k], [0.26 * k, 0.6 * k], [0.001, 0.95 * k]], 8), 0, 5.5 * k, 0), mat: mat.gold });
    parts.push({ geo: place(ensure(new THREE.SphereGeometry(0.2 * k, 10, 8)), 0, 6.65 * k, 0), mat: mat.gold });
    return parts;
  }

  /** Solid steps from a (bottom, [x,y,z]) to b (top). */
  function stairs(a, b, width, { material = mat.stone, riser = 0.24 } = {}) {
    const rise = b[1] - a[1];
    const n = Math.max(1, Math.round(rise / riser));
    const dx = b[0] - a[0], dz = b[2] - a[2], run = Math.hypot(dx, dz), yaw = Math.atan2(dx, dz);
    const parts = [];
    for (let i = 0; i < n; i++) {
      const k = (i + 0.5) / n, h = rise / n;
      parts.push({ geo: place(box(width, h + 0.5, run / n + 0.04), a[0] + dx * k, a[1] + (i + 1) * h - h - 0.5, a[2] + dz * k, yaw), mat: material });
    }
    return parts;
  }

  return { chochin, noren, lattice, railing, archedBridge, ropeBridge, torii, stoneLantern, sorin, stairs, merge };
}
