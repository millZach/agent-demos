// The fisher the film opens on. When the camera is close she replaces her instanced figure: a kimono in
// a woven textile with full hanging sleeves, a sculpted face and dressed hair, fingers closed on a flexing
// bamboo rod, a fine line and a float. Skeleton from the shared solver, everything else rebuilt each frame
// as a pure function of the world clock.
import * as THREE from 'three';
import { bones } from './solve.js';
import { P, C, H, UR, FR, HR, UL, FL, HL, TL, SL, FtL, TR, SR, FtR } from './human.js';
import { apply, applyDir, clamp, mix, smooth, hash, TAU } from './math.js';

const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const lerp = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const crs = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const len = (a) => Math.hypot(a[0], a[1], a[2]);
const norm = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const at = (m, x, y, z) => apply(m, x, y, z, [0, 0, 0]);
const dirOf = (m, x, y, z) => applyDir(m, x, y, z, [0, 0, 0]);
const posOf = (m) => [m[3], m[7], m[11]];
const gauss = (x, s) => { const q = x / s; return Math.exp(-q * q); };
const pow = (x, e) => Math.sign(x) * Math.abs(x) ** e;
const HEX = new Map();
/** sRGB to linear, once per colour (the figure is rebuilt every frame). */
const hex = (h) => {
  let v = HEX.get(h);
  if (!v) { const c = new THREE.Color(h); HEX.set(h, (v = [c.r, c.g, c.b])); }
  return v;
};
const dim = (c, k) => [c[0] * k, c[1] * k, c[2] * k];
const blend = (a, b, k) => lerp(a, b, clamp(k));
/** Piecewise table lookup [[x, y], ...]. */
function table(rows, x) {
  if (x <= rows[0][0]) return rows[0][1];
  for (let i = 1; i < rows.length; i++) if (x <= rows[i][0]) return mix(rows[i - 1][1], rows[i][1], (x - rows[i - 1][0]) / (rows[i][0] - rows[i - 1][0]));
  return rows[rows.length - 1][1];
}
/** Catmull-Rom through control points, returned as a function of arc length 0..1. */
function spline(ctrl, steps = 48) {
  const p = [add(ctrl[0], sub(ctrl[0], ctrl[1])), ...ctrl, add(ctrl[ctrl.length - 1], sub(ctrl[ctrl.length - 1], ctrl[ctrl.length - 2]))];
  const pts = [], acc = [0];
  const n = ctrl.length - 1;
  for (let k = 0; k <= steps; k++) {
    const x = Math.min(n - 1e-9, (k / steps) * n), i = Math.floor(x), f = x - i;
    const [a, b, c, d] = [p[i], p[i + 1], p[i + 2], p[i + 3]];
    pts.push([0, 1, 2].map((j) => 0.5 * (2 * b[j] + (-a[j] + c[j]) * f + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * f * f + (-a[j] + 3 * b[j] - 3 * c[j] + d[j]) * f * f * f)));
    if (k) acc.push(acc[k - 1] + len(sub(pts[k], pts[k - 1])));
  }
  const total = acc[steps];
  const fn = (s) => {
    const want = clamp(s) * total;
    let i = 1;
    while (i < steps && acc[i] < want) i++;
    return lerp(pts[i - 1], pts[i], (want - acc[i - 1]) / (acc[i] - acc[i - 1] || 1));
  };
  fn.length_ = total;
  return fn;
}

// ---------------------------------------------------------------- growing meshes with a fixed topology
function builder(root, name, material, max, { shadow = true, posed = false } = {}) {
  const attr = (size) => { const a = new THREE.BufferAttribute(new Float32Array(max * size), size); a.setUsage(THREE.DynamicDrawUsage); return a; };
  const position = attr(3), normal = attr(3), color = attr(3), uv = attr(2);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', position); g.setAttribute('normal', normal); g.setAttribute('color', color); g.setAttribute('uv', uv);
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 1, 2), 9);
  const mesh = new THREE.Mesh(g, material);
  mesh.name = `life:hero:${name}`;
  mesh.matrixAutoUpdate = false;
  mesh.castShadow = shadow; mesh.receiveShadow = true;
  mesh.userData.reflect = true;
  root.add(mesh);
  const Pa = position.array, Na = normal.array, Ka = color.array, Ua = uv.array;
  const index = [], blocks = [];
  let n = 0, building = true;
  /** Normals from each grid's own neighbours (much cheaper than summing its triangles). */
  function shade({ base, rows, cols, closed }) {
    for (let i = 0; i < rows; i++) {
      // the first and last rows are often a pole or a cap: borrow the direction round from the next row in
      const iu = rows > 2 ? (i === 0 ? 1 : i === rows - 1 ? rows - 2 : i) : i;
      const up = i ? i - 1 : 0, down = i < rows - 1 ? i + 1 : i;
      for (let j = 0; j < cols; j++) {
        const l = j ? j - 1 : closed ? cols - 2 : 0, r = j < cols - 1 ? j + 1 : closed ? 1 : j;
        const a = (base + iu * cols + l) * 3, b = (base + iu * cols + r) * 3, c = (base + up * cols + j) * 3, d = (base + down * cols + j) * 3;
        const ux = Pa[b] - Pa[a], uy = Pa[b + 1] - Pa[a + 1], uz = Pa[b + 2] - Pa[a + 2];
        const vx = Pa[d] - Pa[c], vy = Pa[d + 1] - Pa[c + 1], vz = Pa[d + 2] - Pa[c + 2];
        const x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx;
        const k = 1 / (Math.sqrt(x * x + y * y + z * z) || 1), q = (base + i * cols + j) * 3;
        Na[q] = x * k; Na[q + 1] = y * k; Na[q + 2] = z * k;
      }
    }
  }
  // a posed mesh: `bind` holds the first build, `weight` how far each vertex follows the chest (-1 = not at all)
  const bind = posed ? new Float32Array(max * 3) : null, weight = posed ? new Float32Array(max) : null;
  const api = {
    mesh,
    /** Set before grid(): whether what follows is in the torso's bind pose. */
    skin: false,
    /** Move the skinned vertices onto the pelvis and chest bones. */
    pose(pel, chest) {
      for (const block of blocks) {
        if (!block.skin) continue;
        for (let v = block.base, end = v + block.rows * block.cols; v < end; v++) {
          const w = weight[v], x = bind[v * 3], y = bind[v * 3 + 1], z = bind[v * 3 + 2], yp = y - 0.92, yc = y - 1.12;
          for (let r = 0; r < 3; r++) {
            const a = pel[r * 4] * x + pel[r * 4 + 1] * yp + pel[r * 4 + 2] * z + pel[r * 4 + 3];
            Pa[v * 3 + r] = a + (chest[r * 4] * x + chest[r * 4 + 1] * yc + chest[r * 4 + 2] * z + chest[r * 4 + 3] - a) * w;
          }
        }
        shade(block);
      }
      position.needsUpdate = normal.needsUpdate = true;
    },
    begin() { n = 0; blocks.length = 0; },
    /** rows x cols vertices from fn(i, j) -> [point, colour, u, v]; `closed` marks first and last column as one seam. */
    grid(rows, cols, fn, closed = false) {
      const base = n;
      blocks.push({ base, rows, cols, closed, skin: api.skin });
      for (let i = 0; i < rows; i++) for (let j = 0; j < cols; j++) {
        const [p, c, s, t] = fn(i, j);
        Pa[n * 3] = p[0]; Pa[n * 3 + 1] = p[1]; Pa[n * 3 + 2] = p[2];
        Ka[n * 3] = c[0]; Ka[n * 3 + 1] = c[1]; Ka[n * 3 + 2] = c[2];
        Ua[n * 2] = s || 0; Ua[n * 2 + 1] = t || 0;
        n++;
      }
      if (!building) return;
      for (let i = 0; i + 1 < rows; i++) for (let j = 0; j + 1 < cols; j++) {
        const a = base + i * cols + j;
        index.push(a, a + 1, a + cols, a + 1, a + cols + 1, a + cols);
      }
    },
    end() {
      if (building) {
        if (n > max) throw new Error(`hero mesh ${name} needs ${n} vertices`);
        g.setIndex(index);
        g.setDrawRange(0, index.length);
        building = false;
      }
      for (const block of blocks) shade(block);
      if (posed) {
        bind.set(Pa.subarray(0, n * 3));
        for (const block of blocks) if (block.skin) for (let v = block.base; v < block.base + block.rows * block.cols; v++) weight[v] = smooth(0.99, 1.19, bind[v * 3 + 1]);
      }
      position.needsUpdate = normal.needsUpdate = color.needsUpdate = uv.needsUpdate = true;
    },
  };
  return api;
}

/** A round rod along points; radius(i) and colour(i, j). Ends are closed unless open. */
function tube(b, pts, radius, color, sides = 8, open = false) {
  const n = pts.length;
  const frames = [];
  let prev = null;
  for (let i = 0; i < n; i++) {
    const T = norm(sub(pts[Math.min(n - 1, i + 1)], pts[Math.max(0, i - 1)]));
    let N = prev || (Math.abs(T[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0]);
    N = norm(add(N, T, -dot(N, T)));
    prev = N;
    frames.push([T, N, crs(T, N)]);
  }
  const rows = open ? n : n + 2;
  b.grid(rows, sides + 1, (row, j) => {
    const end = !open && (row === 0 || row === rows - 1);
    const i = open ? row : clamp(row - 1, 0, n - 1);
    const [T, N, B] = frames[i];
    const r = end ? radius(i) * 0.04 : radius(i);
    const a = (j / sides) * TAU;
    let p = add(add(pts[i], N, Math.cos(a) * r), B, Math.sin(a) * r);
    if (end) p = add(p, T, (row === 0 ? -0.7 : 0.7) * radius(i));
    return [p, color(i, j)];
  }, true);
}

/** An ellipsoid (e < 1 squares it off) with half-axis vectors. */
function blob(b, c, ax, ay, az, color, nu = 12, nv = 8, e = 1) {
  b.grid(nv + 1, nu + 1, (i, j) => {
    const lat = -Math.PI / 2 + (i / nv) * Math.PI, lon = (j / nu) * TAU;
    const x = pow(Math.cos(lat), e) * pow(Math.sin(lon), e), y = pow(Math.sin(lat), e), z = pow(Math.cos(lat), e) * pow(Math.cos(lon), e);
    const p = add(add(add(c, ax, x), ay, y), az, z);
    return [p, typeof color === 'function' ? color(x, y, z, p) : color, x * len(ax), y * len(ay)];
  }, true);
}

// ---------------------------------------------------------------- textiles, drawn in code
function canvasTexture(size, draw, metres) {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  draw(c.getContext('2d'), size);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(1 / metres, 1 / metres);
  t.anisotropy = 8;
  return t;
}

/** Cream silk with drifting cherry blossom, flowing water and gold leaf: the tile is 0.7 m square. */
function kimonoCloth(rng) {
  return canvasTexture(1024, (g, S) => {
    const wrap = (fn, x, y) => { for (const dx of [-S, 0, S]) for (const dy of [-S, 0, S]) fn(x + dx, y + dy); };
    g.fillStyle = '#f1e6d6'; g.fillRect(0, 0, S, S);
    for (let i = 0; i < 26; i++) {
      const x = rng() * S, y = rng() * S, r = 60 + rng() * 120;
      wrap((px, py) => {
        const grad = g.createRadialGradient(px, py, 0, px, py, r);
        grad.addColorStop(0, i % 3 ? 'rgba(236,190,176,0.42)' : 'rgba(176,190,206,0.34)');
        grad.addColorStop(1, 'rgba(240,230,214,0)');
        g.fillStyle = grad; g.fillRect(px - r, py - r, r * 2, r * 2);
      }, x, y);
    }
    // flowing water lines
    g.lineCap = 'round';
    for (let i = 0; i < 9; i++) {
      const y = (i + rng() * 0.6) * (S / 9), ph = rng() * 6.28;
      for (let k = 0; k < 4; k++) {
        g.strokeStyle = k === 1 ? 'rgba(196,150,72,0.75)' : 'rgba(126,146,170,0.42)';
        g.lineWidth = k === 1 ? 3.5 : 2.5;
        for (const dy of [-S, 0, S]) {
          g.beginPath();
          for (let x = 0; x <= S; x += 16) { const yy = y + dy + k * 13 + Math.sin((x / S) * TAU * 2 + ph) * 34; if (x) g.lineTo(x, yy); else g.moveTo(x, yy); }
          g.stroke();
        }
      }
    }
    const blossom = (x, y, r, spin, fill, edge, heart) => wrap((px, py) => {
      for (let k = 0; k < 5; k++) {
        const a = spin + (k / 5) * TAU;
        g.save(); g.translate(px, py); g.rotate(a);
        g.beginPath();
        g.moveTo(0, 0);
        g.bezierCurveTo(r * 0.35, -r * 0.62, r * 1.02, -r * 0.55, r, -r * 0.14);
        g.lineTo(r * 0.84, 0);
        g.lineTo(r, r * 0.14);
        g.bezierCurveTo(r * 1.02, r * 0.55, r * 0.35, r * 0.62, 0, 0);
        g.closePath();
        g.fillStyle = fill; g.fill();
        g.lineWidth = Math.max(1.5, r * 0.055); g.strokeStyle = edge; g.stroke();
        g.restore();
      }
      g.strokeStyle = heart; g.lineWidth = Math.max(1.2, r * 0.045);
      for (let k = 0; k < 9; k++) {
        const a = spin + (k / 9) * TAU, rr = r * (0.3 + 0.12 * (k % 2));
        g.beginPath(); g.moveTo(px, py); g.lineTo(px + Math.cos(a) * rr, py + Math.sin(a) * rr); g.stroke();
        g.beginPath(); g.arc(px + Math.cos(a) * rr, py + Math.sin(a) * rr, r * 0.045, 0, TAU); g.fillStyle = heart; g.fill();
      }
    }, x, y);
    const kinds = [['#b3222c', '#7c1420', '#f2cf72'], ['#de6650', '#a63a30', '#f8e2a0'], ['#f4cfd0', '#c4646c', '#b3222c'], ['#eaa0ac', '#b4485c', '#8e1c2c']];
    for (let gy = 0; gy < 5; gy++) for (let gx = 0; gx < 5; gx++) {
      const x = ((gx + (gy % 2) * 0.5) * S) / 5 + rng() * 60, y = (gy * S) / 5 + rng() * 60;
      const k = kinds[Math.floor(rng() * 4)], r = 40 + rng() * 34;
      blossom(x, y, r, rng() * 6.28, k[0], k[1], k[2]);
      for (let i = 0; i < 2; i++) { const s = kinds[Math.floor(rng() * 4)]; blossom(x + (rng() - 0.5) * 190, y + (rng() - 0.5) * 190, 16 + rng() * 17, rng() * 6.28, s[0], s[1], s[2]); }
    }
    for (let i = 0; i < 700; i++) { g.fillStyle = rng() < 0.6 ? 'rgba(202,156,70,0.9)' : 'rgba(255,240,200,0.9)'; const x = rng() * S, y = rng() * S, r = 1.5 + rng() * 3; g.fillRect(x, y, r, r); }
    // weave
    g.globalAlpha = 0.07;
    for (let y = 0; y < S; y += 4) { g.fillStyle = y % 8 ? '#ffffff' : '#6a5040'; g.fillRect(0, y, S, 2); }
    g.globalAlpha = 1;
  }, 0.7);
}

/** Deep green brocade with a gold seven-treasures lattice; the tile is 0.24 m square. */
function obiCloth() {
  return canvasTexture(512, (g, S) => {
    g.fillStyle = '#173f33'; g.fillRect(0, 0, S, S);
    const n = 4, d = S / n;
    g.lineWidth = 7;
    for (let y = 0; y <= n; y++) for (let x = 0; x <= n; x++) {
      g.strokeStyle = '#b98f3e';
      g.beginPath(); g.arc(x * d, y * d, d * 0.5, 0, TAU); g.stroke();
      g.strokeStyle = '#e8c97a';
      g.beginPath(); g.arc((x + 0.5) * d, (y + 0.5) * d, d * 0.5, 0, TAU); g.stroke();
      g.fillStyle = (x + y) % 2 ? '#a8302c' : '#e8c97a';
      const cx = (x + 0.5) * d, cy = (y + 0.5) * d;
      g.beginPath(); g.moveTo(cx, cy - 16); g.lineTo(cx + 16, cy); g.lineTo(cx, cy + 16); g.lineTo(cx - 16, cy); g.fill();
    }
    g.globalAlpha = 0.16;
    for (let y = 0; y < S; y += 5) { g.fillStyle = y % 10 ? '#d8e8c8' : '#000000'; g.fillRect(0, y, S, 2); }
    g.globalAlpha = 1;
  }, 0.24);
}

// ---------------------------------------------------------------- the head, in head-bone space
const HC = [0, 0.141, 0.006], RX = 0.093, RY = 0.116, RZ = 0.101;
const SKIN = hex(0xf2c6a2), LIP = hex(0xbf3b3a), HAIR = hex(0x110a08), HAIR_HI = hex(0x3c251b), GOLD = hex(0xdcae4a), CRIMSON = hex(0x9b1d22);

/** The face: latitude and longitude (0 = front) to a point, with chin, sockets, nose and lips modelled. */
function faceSurf(lat, lon, out = 0) {
  const cl = Math.cos(lat), y = Math.sin(lat), x = cl * Math.sin(lon), z = cl * Math.cos(lon), al = Math.abs(lon);
  const low = Math.max(0, -y);
  const px = x * RX * (1 - 0.36 * low ** 1.7) * (1 + 0.035 * gauss(lat + 0.33, 0.25) * gauss(al - 0.75, 0.4));
  let pz = z * RZ * (z > 0 ? 1 - 0.07 * low * low : 1.03);
  pz += 0.009 * gauss(lat + 0.99, 0.2) * gauss(lon, 0.32);
  pz -= 0.0062 * gauss(lat - 0.01, 0.11) * gauss(al - 0.37, 0.15);
  pz += 0.0022 * gauss(lat - 0.2, 0.09) * gauss(al - 0.3, 0.35);
  const ramp = clamp((0.14 - lat) / 0.375);
  pz += 0.0185 * (lat > -0.235 ? ramp ** 1.4 : gauss(lat + 0.235, 0.042)) * gauss(lon, 0.07 + 0.055 * ramp);
  pz += 0.0042 * gauss(lat + 0.232, 0.045) * gauss(al - 0.105, 0.055);
  pz += 0.0042 * gauss(lat + 0.405, 0.032) * gauss(lon, 0.14);
  pz -= 0.0022 * gauss(lat + 0.452, 0.014) * gauss(lon, 0.17);
  pz += 0.0036 * gauss(lat + 0.51, 0.036) * gauss(lon, 0.12);
  const k = 1 + out / RZ;
  return [HC[0] + px * k, HC[1] + y * RY * k, HC[2] + pz * k];
}

function faceColor(lat, lon) {
  const al = Math.abs(lon);
  let c = SKIN;
  c = blend(c, hex(0xe58a78), 0.55 * gauss(lat + 0.22, 0.17) * gauss(al - 0.6, 0.24));
  c = blend(c, hex(0xe58a78), 0.3 * gauss(lat + 0.22, 0.05) * gauss(lon, 0.09));
  c = blend(c, LIP, gauss(lat + 0.41, 0.03) * smooth(0.23, 0.13, al) * 1.4);
  c = blend(c, LIP, gauss(lat + 0.502, 0.036) * smooth(0.2, 0.09, al) * 1.3);
  c = blend(c, hex(0x6e2622), gauss(lat + 0.453, 0.011) * smooth(0.21, 0.15, al));
  c = dim(c, 1 - 0.3 * gauss(lat + 0.268, 0.018) * gauss(al - 0.075, 0.035));
  c = dim(c, 1 - 0.13 * gauss(lat - 0.085, 0.045) * gauss(al - 0.37, 0.15));
  return dim(c, lat < -1.05 ? 0.86 : 1);
}

function buildHead(soft, gloss) {
  // face and skull
  const rows = 84, cols = 97;
  soft.grid(rows, cols, (i, j) => {
    const a = (i / (rows - 1)) * 2 - 1, b = (j / (cols - 1)) * 2 - 1;
    const lat = (pow(a, 1.3) * Math.PI) / 2, lon = pow(b, 1.55) * Math.PI;
    return [faceSurf(lat, lon), faceColor(lat, lon)];
  }, true);
  // eyes: narrow almonds under a drawn upper lid, a soft brow
  for (const s of [1, -1]) {
    const lon = s * 0.36;
    const e = faceSurf(0.008, lon, 0.0006);
    const n = norm([Math.sin(lon) * 0.8, 0, Math.cos(lon)]), side = [n[2], 0, -n[0]];
    blob(soft, e, mul(side, 0.0112), [0, 0.0043, 0], mul(n, 0.0022), hex(0xeee4dc), 14, 8);
    const iris = add(add(e, n, 0.0019), side, -s * 0.0009);
    blob(soft, iris, mul(side, 0.0047), [0, 0.0045, 0], mul(n, 0.0015), hex(0x2a140c), 12, 8);
    blob(soft, add(add(iris, n, 0.0015), [0, 0.0016, 0]), mul(side, 0.0011), [0, 0.0011, 0], mul(n, 0.0006), hex(0xfff6ea), 8, 6);
    const lid = [[0.045, 0.245], [0.07, 0.3], [0.078, 0.37], [0.063, 0.45], [0.046, 0.5], [0.06, 0.545]].map(([la, lo]) => faceSurf(la, s * lo, 0.0042));
    tube(soft, lid, (i) => [0.0008, 0.0016, 0.0021, 0.0019, 0.0014, 0.0004][i], () => hex(0x21100a), 6);
    const under = [[-0.022, 0.29], [-0.036, 0.37], [-0.022, 0.45]].map(([la, lo]) => faceSurf(la, s * lo, 0.0026));
    tube(soft, under, (i) => [0.0004, 0.0009, 0.0004][i], () => hex(0x9c6452), 5);
    const brow = [[0.19, 0.18], [0.235, 0.29], [0.24, 0.41], [0.2, 0.55]].map(([la, lo]) => faceSurf(la, s * lo, 0.0022));
    tube(soft, brow, (i) => [0.0014, 0.0021, 0.0018, 0.0005][i], () => hex(0x34201a), 6);
    // ear
    const c = faceSurf(-0.07, s * 1.6, 0.003);
    const rim = [];
    for (let i = 0; i <= 14; i++) {
      const a = -2.2 + (i / 14) * 4.9;
      rim.push([c[0] + s * 0.003 * (1 - Math.abs(Math.sin(a))), c[1] + Math.sin(a) * 0.018 * (Math.sin(a) < 0 ? 0.9 : 1), c[2] + Math.cos(a) * 0.0105 * (Math.sin(a) < 0 ? 0.75 : 1) - Math.sin(a) * 0.0035]);
    }
    tube(soft, rim, () => 0.0035, () => blend(SKIN, hex(0xd8907c), 0.2), 7);
    blob(soft, [c[0] - s * 0.001, c[1] - 0.001, c[2]], [s * 0.0032, 0, 0], [0, 0.0135, -0.0025], [0, 0, 0.0075], hex(0xd99a80), 10, 8);
  }

  // hair dressed over the skull: a fine hairline, wide side wings, a full roll at the nape
  const hairline = [[0, 0.66], [0.45, 0.63], [0.85, 0.47], [1.1, 0.15], [1.27, -0.22], [1.42, 0.17], [1.74, 0.2], [1.98, -0.32], [2.4, -0.6], [2.8, -0.72], [3.1416, -0.68]];
  const K = norm([0, Math.sin(1.0), -Math.cos(1.0)]), e1 = [1, 0, 0], e2 = crs(K, e1);
  const hairAt = (lat, lon, rise) => {
    const al = Math.abs(lon);
    const d = [Math.cos(lat) * Math.sin(lon), Math.sin(lat), Math.cos(lat) * Math.cos(lon)];
    const comb = Math.atan2(dot(d, e2), dot(d, e1));
    const puff = 0.21 * gauss(al - 1.8, 0.55) * gauss(lat - 0.1, 0.42) + 0.3 * gauss(al - Math.PI, 0.8) * gauss(lat + 0.24, 0.34) + 0.12 * gauss(lon, 0.85) * gauss(lat - 0.95, 0.3);
    const r = 1 + rise * (0.075 + puff + 0.008 * Math.sin(comb * 54) + 0.006 * Math.sin(comb * 23 + 1.7));
    const streak = (0.5 + 0.5 * Math.sin(comb * 54 + 2.2 * Math.sin(comb * 11))) ** 3;
    return [[HC[0] + d[0] * RX * r, HC[1] + d[1] * RY * r, HC[2] + d[2] * RZ * r], blend(HAIR, HAIR_HI, streak * (0.55 + 0.45 * rise))];
  };
  gloss.grid(30, 121, (i, j) => {
    const lon = -Math.PI + (j / 120) * TAU, low = table(hairline, Math.abs(lon));
    const k = i === 0 ? 0 : (i - 1) / 28;
    const lat = mix(low, Math.PI / 2, k ** 1.15);
    return hairAt(lat, lon, i === 0 ? 0.06 : smooth(-0.02, 0.2, k) * 0.94 + 0.14);
  }, true);

  // the knot: a glossy bow of hair pinched by a red dappled tie, a comb, a gold pin, blossoms
  const B = [HC[0], HC[1] + 0.112, HC[2] - 0.052];
  gloss.grid(25, 41, (i, j) => {
    const u = (i / 24) * 2 - 1, a = (j / 40) * TAU;
    const pinch = 1 - 0.34 * gauss(u, 0.2), end = Math.sqrt(Math.max(0, 1 - Math.abs(u) ** 2.6));
    const groove = 1 + 0.035 * Math.sin(a * 17 + u * 3);
    const r = pinch * end * groove;
    const p = [B[0] + u * 0.078, B[1] + Math.sin(a) * 0.04 * r + 0.008 * u * u, B[2] + Math.cos(a) * 0.046 * r];
    return [p, blend(HAIR, HAIR_HI, (0.5 + 0.5 * Math.sin(a * 17 + u * 3)) ** 3 * 0.85)];
  }, true);
  const tie = [];
  for (let i = 0; i <= 24; i++) { const a = (i / 24) * TAU; tie.push([B[0], B[1] + Math.sin(a) * 0.031, B[2] + Math.cos(a) * 0.036]); }
  tube(soft, tie, () => 0.0105, (i, j) => ((i * 3 + j) % 5 === 0 ? hex(0xf6d8cc) : hex(0xc4262a)), 10);
  const comb = [];
  for (let i = 0; i <= 14; i++) { const x = -0.047 + (i / 14) * 0.094; comb.push([x, HC[1] + 0.127 - x * x * 7.5, HC[2] + 0.012]); }
  tube(gloss, comb, (i) => 0.0045 + 0.0035 * Math.sin((i / 14) * Math.PI), (i, j) => (hash(i * 13 + j * 7) > 0.62 ? hex(0x2c1608) : hex(0xa8661c)), 8);
  tube(gloss, [[B[0] - 0.112, B[1] + 0.004, B[2] + 0.01], [B[0], B[1] + 0.022, B[2] + 0.006], [B[0] + 0.112, B[1] + 0.03, B[2]]], () => 0.0027, () => GOLD, 7);
  blob(gloss, [B[0] + 0.117, B[1] + 0.031, B[2]], [0.0095, 0, 0], [0, 0.0095, 0], [0, 0, 0.0095], hex(0xd23624), 12, 9);
  blob(gloss, [B[0] - 0.117, B[1] + 0.004, B[2] + 0.01], [0.003, 0, 0], [0, 0.015, 0], [0, 0, 0.015], GOLD, 14, 9);
  const flower = (c, n, r, col) => {
    const t = norm(crs([0, 1, 0], n)), u = crs(n, t);
    for (let i = 0; i < 5; i++) {
      const a = (i / 5) * TAU + 0.3, d = add(mul(t, Math.cos(a)), u, Math.sin(a)), w = add(mul(t, -Math.sin(a)), u, Math.cos(a));
      blob(soft, add(add(c, d, r * 0.62), n, 0.002), mul(d, r * 0.62), mul(w, r * 0.46), mul(n, r * 0.16), col, 10, 6);
    }
    blob(soft, add(c, n, 0.006), mul(t, r * 0.24), mul(u, r * 0.24), mul(n, r * 0.2), GOLD, 8, 6);
  };
  flower(hairAt(0.6, -1.75, 1.12)[0], norm([-0.82, 0.45, -0.3]), 0.026, hex(0xf2aebd));
  flower(hairAt(0.88, -1.35, 1.14)[0], norm([-0.6, 0.78, 0.0]), 0.017, hex(0xfaf1e8));
  flower(hairAt(0.32, -2.1, 1.14)[0], norm([-0.75, 0.2, -0.6]), 0.014, hex(0xd9485a));
  return { pin: [B[0] - 0.117, B[1] - 0.006, B[2] + 0.01], temple: faceSurf(0.3, -1.25, 0.008), napeR: hairAt(-0.5, -2.55, 0.7)[0], napeL: hairAt(-0.5, 2.55, 0.7)[0] };
}

// ---------------------------------------------------------------- the cast, in seconds from its start
const CYCLE = 16, CAST_AT = 19.55, RELEASE = 0.8, LAND = 1.74, ROD = 2.55;
const tauOf = (t) => { const u = (((t - CAST_AT) % CYCLE) + CYCLE) % CYCLE; return u > CYCLE - 1.5 ? u - CYCLE : u; };
const EASE = { io: (k) => k * k * (3 - 2 * k), in: (k) => k * k * (1.7 - 0.7 * k), out: (k) => 1 - (1 - k) ** 2 };
/** Keys [time, value, easing of the segment that ends here]. */
function key(rows, x) {
  for (let i = 1; i < rows.length; i++) {
    if (x > rows[i][0]) continue;
    const a = rows[i - 1], b = rows[i], k = EASE[b[2] || 'io'](clamp((x - a[0]) / (b[0] - a[0])));
    return Array.isArray(a[1]) ? lerp(a[1], b[1], k) : mix(a[1], b[1], k);
  }
  return rows[rows.length - 1][1];
}
// rod elevation in degrees (90 = straight up, beyond = behind her)
const PITCH = [[-1.5, 46], [0, 48], [0.46, 122, 'io'], [0.6, 130, 'out'], [0.92, 25, 'in'], [1.15, 32], [1.55, 27], [9.2, 27], [9.62, 30], [10.15, 84, 'out'], [11.6, 76], [13.2, 52], [14.5, 46]];
const YAW = [[-1.5, -0.12], [0, -0.12], [0.5, -0.3], [0.92, -0.05], [1.6, -0.12], [14.5, -0.12]];
// the upper (right) fist
const G0 = [-0.075, 0.435, 0.325];
const GRIP = [[-1.5, G0], [0, [-0.075, 0.445, 0.32]], [0.46, [-0.2, 0.74, 0.1]], [0.6, [-0.205, 0.765, 0.085], 'out'], [0.92, [-0.06, 0.505, 0.455], 'in'],
  [1.25, [-0.065, 0.47, 0.42]], [1.9, [-0.075, 0.44, 0.35]], [9.2, [-0.075, 0.44, 0.35]], [10.15, [-0.085, 0.55, 0.26], 'out'], [11.6, [-0.085, 0.555, 0.27]], [13.2, [-0.075, 0.45, 0.33]], [14.5, G0]];
const rodDir = (pitch, yaw) => [Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch)];
const strikeLoad = (tau) => smooth(9.6, 10.0, tau) * (1 - smooth(12.0, 12.9, tau));

const rodBuf = [];
/** The rod at time t: points from butt to tip. The upper lengths lag behind the hands, so it whips. */
function rodAt(t, out = rodBuf, n = 44) {
  const tau = tauOf(t);
  const g = key(GRIP, tau);
  let p = add(g, rodDir((key(PITCH, tau) * Math.PI) / 180, key(YAW, tau)), -0.29);
  const ds = ROD / (n - 1);
  for (let i = 0; i < n; i++) {
    out[i] = p;
    const k = Math.max(0, i * ds - 0.36) / (ROD - 0.36);
    const late = tauOf(t - 0.085 * k * k);
    let pitch = (key(PITCH, late) * Math.PI) / 180;
    pitch -= 0.11 * k * k * Math.cos(pitch);
    if (late > 0.92 && late < 3) pitch += 0.17 * Math.exp(-3.4 * (late - 0.92)) * Math.sin(17 * (late - 0.92)) * k * k;
    pitch -= strikeLoad(tau) * (0.85 + 0.08 * Math.sin(t * 13)) * k * k;
    p = add(p, rodDir(pitch, key(YAW, late)), ds);
  }
  out.length = n;
  return out;
}
const tipAt = (t) => rodAt(t, [], 30)[29];

/**
 * Line and float at time t in figure space. `water` is the water's height there and `aim` the spot she casts to.
 * line(m) runs from the tip (0) to the float (1).
 */
function tackle(t, water, aim) {
  const tau = tauOf(t);
  const tip = tipAt(t);
  const floor = (p) => (p[1] < water + 0.006 ? [p[0], water + 0.006, p[2]] : p);
  // held: the float hangs under the tip, and trails the tip's path when the rod moves
  const held = (when) => {
    const q = tauOf(when), moving = smooth(0, 0.3, q) * (1 - smooth(13.5, 14.5, q));
    const hang = mix(0.8, 0.3, moving), lag = 0.2 * moving;
    const sway = [0.035 * Math.sin(when * 2.1), 0, 0.055 * Math.sin(when * 1.7)];
    // where the tip has just been, sampled a few times (the rod is costly to work out per point of line)
    const tips = [];
    const tipBack = (m) => {
      const x = lag > 0.001 ? m * 6 : 0, i = Math.min(5, Math.floor(x));
      tips[i] ||= tipAt(when - (lag * i) / 6);
      if (x === i) return tips[i];
      tips[i + 1] ||= tipAt(when - (lag * (i + 1)) / 6);
      return lerp(tips[i], tips[i + 1], x - i);
    };
    const line = (m) => { const a = tipBack(m); return floor([a[0] + sway[0] * m * m, a[1] - hang * mix(m, m * m, moving), a[2] + sway[2] * m * m]); };
    return { line, float: line(1) };
  };
  if (tau < RELEASE || tau >= 14.3) return { ...held(t), air: 1 };
  if (tau < LAND) {
    const s = (tau - RELEASE) / (LAND - RELEASE);
    const from = held(t - (tau - RELEASE));
    const F = lerp(from.float, aim, 1 - (1 - s) ** 1.7);
    F[1] = mix(from.float[1], aim[1] + 0.02, s ** 1.35) + 0.22 * Math.sin(Math.PI * Math.min(1, s * 1.02)) * (1 - 0.35 * s);
    const arch = mix(0.2, -0.2, smooth(0.25, 1, s));
    const fly = (m) => {
      const q = lerp(tip, F, m);
      q[1] += arch * Math.sin(Math.PI * m);
      q[0] += 0.09 * Math.sin(m * 10 - tau * 19) * Math.sin(Math.PI * m) * (1 - s);
      return floor(q);
    };
    const k = smooth(0, 0.18, s);
    return { line: (m) => (k < 1 ? lerp(from.line(m), fly(m), k) : fly(m)), float: F, air: 1 - s, flying: true };
  }
  // on the water
  const bite = smooth(9.0, 9.1, tau) * (1 - smooth(9.5, 9.62, tau));
  const rest = [aim[0] + 0.025 * Math.sin(t * 0.7), water + 0.022 + 0.008 * Math.sin(t * 2.3) - bite * 0.07 * Math.abs(Math.sin(t * 17)), aim[2] + 0.02 * Math.cos(t * 0.53)];
  const slack = smooth(LAND - 0.1, LAND + 0.8, tau);
  const lay = (F, droop) => (m) => {
    const q = lerp(tip, F, m);
    q[1] += -0.22 * (1 - slack) * Math.sin(Math.PI * m) - droop * Math.sin(Math.PI * m ** 0.8);
    return floor(q);
  };
  if (tau < 9.6) return { line: lay(rest, 0.62 * slack), float: rest, on: true };
  const lift = smooth(10.0, 10.9, tau), stow = smooth(12.0, 12.9, tau), back = smooth(13.0, 14.3, tau);
  let F = lerp(rest, [tip[0] + 0.13 * Math.sin(t * 3.1), tip[1] - 0.95, tip[2] + 0.1 * Math.cos(t * 2.6)], lift);
  F[1] += 0.5 * Math.sin(Math.PI * lift);
  F = lerp(F, [0.3, 0.1, 0.3], stow);
  if (back > 0) F = lerp(F, held(t).float, back);
  const taut = 1 - back;
  return { line: lay(F, 0.62 * (1 - smooth(9.6, 10, tau)) + (1 - taut) * 0.05), float: F, on: lift < 0.05, fish: lift > 0.05 && tau < 13, splash: tau };
}

// ---------------------------------------------------------------- the figure
// y, half width, half depth, z offset (bind pose, as the shared kit)
const TORSO = [[0.93, 0.154, 0.114, 0], [1.02, 0.146, 0.108, 0], [1.12, 0.147, 0.109, 0.003], [1.23, 0.16, 0.119, 0.012], [1.31, 0.17, 0.112, 0.006], [1.37, 0.169, 0.096, -0.002], [1.41, 0.146, 0.084, -0.006], [1.438, 0.09, 0.066, -0.008], [1.458, 0.052, 0.052, -0.008]];
const NECKLINE = [[0, 1.232], [0.3, 1.305], [0.65, 1.405], [1.15, 1.443], [1.9, 1.449], [2.6, 1.432], [3.1416, 1.419]];
function torsoSize(y) {
  let i = 1;
  while (i < TORSO.length - 1 && y > TORSO[i][0]) i++;
  const a = TORSO[i - 1], b = TORSO[i], k = clamp((y - a[0]) / (b[0] - a[0]));
  return [mix(a[1], b[1], k), mix(a[2], b[2], k), mix(a[3], b[3], k)];
}
const surf = (th, y, off = 0) => { const [rx, rz, zc] = torsoSize(y); return [Math.sin(th) * (rx + off), y, Math.cos(th) * (rz + off) + zc]; };
/** Shade k, and how far the cloth is dipped into the deep rose dye of hems and sleeve ends. */
const dye = (k, d) => [k * (1 - 0.26 * d), k * (1 - 0.76 * d), k * (1 - 0.68 * d)];

export function createHero(ctx, A) {
  const root = new THREE.Group();
  root.name = 'life:hero';
  ctx.root.add(root);
  const rng = ctx.rng('hero');
  const std = (o) => new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide, metalness: 0, ...o });
  const clothMat = std({ map: kimonoCloth(rng), roughness: 0.74 });
  const obiMat = std({ map: obiCloth(), roughness: 0.52, metalness: 0.15 });
  const softMat = std({ roughness: 0.66 });
  const glossMat = std({ roughness: 0.34 });
  const lineMat = std({ roughness: 0.3, emissive: new THREE.Color(0x8a7450) });
  // she is backlit for most of the opening: a soft warm bounce off the water, from the side the film sees,
  // so her face and kimono read without flattening the golden hour
  const fill = { cloth: { value: 0.8 }, skin: { value: 1.45 } };
  const bounce = { value: new THREE.Vector3(0.35, 0.22, -0.91).normalize() };
  root.userData.fill = fill;
  for (const [m, amount] of [[clothMat, fill.cloth], [obiMat, fill.cloth], [glossMat, fill.cloth], [softMat, fill.skin]]) {
    m.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, { uFill: amount, uBounce: bounce });
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', '#include <common>\nuniform float uFill; uniform vec3 uBounce;')
        .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
          {
            float toward = clamp(dot(inverseTransformDirection(normal, viewMatrix), uBounce) * 0.6 + 0.45, 0.0, 1.0);
            reflectedLight.indirectDiffuse += diffuseColor.rgb * vec3(1.0, 0.74, 0.58) * uFill * toward;
          }`);
    };
    m.customProgramCacheKey = () => 'life-hero-fill';
  }

  const cloth = builder(root, 'sleeves', clothMat, 2200);
  const obi = builder(root, 'obi', obiMat, 1600, { posed: true });
  const soft = builder(root, 'hands', softMat, 4000);
  const gloss = builder(root, 'gloss', glossMat, 3000);
  const string = builder(root, 'line', lineMat, 420, { shadow: false });
  // bodice, obi and skirt are built once and afterwards only moved
  const vest = builder(root, 'bodice', clothMat, 4000, { posed: true });
  const trimA = builder(root, 'trim', softMat, 4000, { posed: true });
  const headSoft = builder(root, 'face', softMat, 12000);
  const headGloss = builder(root, 'hair', glossMat, 6000);
  headSoft.begin(); headGloss.begin();
  const trim = buildHead(headSoft, headGloss);
  headSoft.end(); headGloss.end();
  const all = [vest, trimA, obi, cloth, soft, gloss, string, headSoft, headGloss];
  let lap = null;
  const show = (on) => { root.visible = on; };
  show(false);

  const M4 = new THREE.Matrix4(), HM = new THREE.Matrix4();
  const toFigure = (w) => {
    // inverse of the root matrix (rotation and uniform scale)
    const R = A.R, s2 = R[0] * R[0] + R[4] * R[4] + R[8] * R[8];
    const x = w[0] - R[3], y = w[1] - R[7], z = w[2] - R[11];
    return [(R[0] * x + R[4] * y + R[8] * z) / s2, (R[1] * x + R[5] * y + R[9] * z) / s2, (R[2] * x + R[6] * y + R[10] * z) / s2];
  };
  const toWorld = (p) => at(A.R, p[0], p[1], p[2]);
  // the spot she casts to: the water module names it in the boat's own space
  const aimAt = () => {
    let w = toWorld([0.35, 0, 5.1]);
    if (A.land && A.parent) {
      const e = A.parent.matrixWorld.elements, [x, , z] = A.land;
      w = [e[0] * x + e[8] * z + e[12], 0, e[2] * x + e[10] * z + e[14]];
    }
    return toFigure([w[0], A.waterY, w[2]]);
  };

  function pose(a, t, p) {
    const tau = tauOf(t);
    const back = smooth(0, 0.46, tau) * (1 - smooth(0.6, 0.92, tau));
    const fore = smooth(0.62, 0.95, tau) * (1 - smooth(1.2, 2.2, tau));
    const strike = smooth(9.6, 10.15, tau) * (1 - smooth(11.6, 13, tau));
    const breath = Math.sin(t * 1.7);
    p.hip[0] = 0; p.hip[1] = 0.098; p.hip[2] = -0.03;
    const drop = A.drop ?? 0.36;
    p.fl[0] = 0.085; p.fl[1] = 0.08 - drop; p.fl[2] = 0.4;
    p.fr[0] = -0.1; p.fr[1] = 0.08 - drop; p.fr[2] = 0.34;
    p.kpl[0] = 0.08; p.kpl[1] = 0.45; p.kpl[2] = 1;
    p.kpr[0] = -0.08; p.kpr[1] = 0.45; p.kpr[2] = 1;
    p.hipYaw = 0;                       // the legs stay put: the skirt is built once
    p.chestYaw = -0.34 * back + 0.13 * fore + 0.02 * Math.sin(t * 0.61);
    p.chestPitch = 0.085 + 0.012 * breath - 0.19 * back + 0.19 * fore - 0.17 * strike;
    p.chestRoll = 0.015 * Math.sin(t * 0.47) + 0.05 * back;

    const g = key(GRIP, tau), a1 = rodDir((key(PITCH, tau) * Math.PI) / 180, key(YAW, tau));
    const grips = [add(g, a1, -0.2), g];           // left (butt), right
    for (let i = 0; i < 2; i++) {
      const side = i ? -1 : 1, sh = [side * 0.19, 0.55, 0.0];
      const w = add(grips[i], norm(sub(grips[i], sh)), -0.062);
      const t3 = i ? p.hr : p.hl;
      t3[0] = w[0]; t3[1] = w[1] - 0.012; t3[2] = w[2];
    }
    p.hlc = p.hrc = false;
    p.epl[0] = 0.8; p.epl[1] = -0.6; p.epl[2] = -0.05;
    p.epr[0] = -0.95; p.epr[1] = mix(-0.6, -0.1, back); p.epr[2] = -0.22;

    // watch where the float is going, then where it sits
    const aim = aimAt();
    const fl = tackle(t, aim[1], aim).float;
    const follow = smooth(RELEASE - 0.1, RELEASE + 0.45, tau) * (1 - smooth(13, 14.2, tau));
    const look = lerp(aim, fl, follow);
    const d = sub(look, [0, 0.77, 0.02]);
    p.headYaw = clamp(Math.atan2(d[0], d[2]) * 0.6, -0.45, 0.45) - p.chestYaw * 0.8 + 0.03 * Math.sin(t * 0.43);
    p.headPitch = clamp(Math.atan2(-d[1], Math.hypot(d[0], d[2])) * 0.75, -0.22, 0.36) - p.chestPitch * 0.6 + 0.06;
    p.headRoll = -0.06 + 0.03 * Math.sin(t * 0.37);
  }

  // ------------------------------------------------ cloth over the skeleton
  function torso() {
    const rows = 22, cols = 57;
    vest.grid(rows, cols, (i, j) => {
      const th = -Math.PI + (j / (cols - 1)) * TAU, al = Math.abs(th);
      const y = mix(0.93, table(NECKLINE, al), i / (rows - 1));
      const off = 0.0042 * Math.sin(th * 13 + y * 60) * gauss(y - 1.0, 0.06) + 0.0035 * Math.sin(th * 6 - y * 46) * gauss(al - 1.35, 0.5) * gauss(y - 1.24, 0.09) + 0.0022 * Math.sin(y * 80 + th * 3) * gauss(al - 2.6, 0.5);
      const shade = (1 - 0.18 * gauss(al - 1.55, 0.35) * gauss(y - 1.22, 0.12)) * (1 - 0.3 * gauss(al - Math.PI, 0.028)) * (1 - 0.14 * gauss(y - 1.14, 0.02));
      return [surf(th, y, off), [shade, shade, shade], th * 0.155, y];
    }, true);
    // the white under-kimono inside the open front
    trimA.grid(9, 25, (i, j) => {
      const th = -1.2 + (j / 24) * 2.4;
      const y = mix(1.17, table(NECKLINE, Math.abs(th)) + 0.008, i / 8);
      return [surf(th, y, -0.006), hex(0xeee8df)];
    });
    // collars: the crimson band over a sliver of white, left crossing over right, drawn back from the nape
    for (const s of [-1, 1]) {
      const path = [];
      for (let k = 0; k <= 26; k++) {
        const q = k / 26;
        if (q < 0.62) { const th = s * mix(Math.PI, 0.46, q / 0.62); path.push([th, table(NECKLINE, Math.abs(th)) + 0.006]); }
        else { const e = (q - 0.62) / 0.38; path.push([s * mix(0.46, -0.3, e), mix(table(NECKLINE, 0.46) + 0.006, 1.135, e)]); }
      }
      const lift = s > 0 ? 0.013 : 0.008;
      const base = path.map(([th, y]) => surf(th, y, lift));
      let flip = 0;
      const across = base.map((p, k) => {
        const tg = norm(sub(base[Math.min(26, k + 1)], base[Math.max(0, k - 1)]));
        const nr = norm([Math.sin(path[k][0]), 0.25, Math.cos(path[k][0])]);
        const w = norm(crs(nr, tg));
        if (!flip) flip = w[1] < 0 ? 1 : -1;
        return mul(w, flip);
      });
      const band = (from, width, rise, color) => trimA.grid(27, 4, (k, j) => {
        const f = j / 3;
        const p = add(base[k], across[k], from + width * f);
        const out = norm([Math.sin(path[k][0]), 0.2, Math.cos(path[k][0])]);
        return [add(p, out, rise * Math.sin(Math.PI * f) + (k < 5 ? 0.002 : 0)), dim(color, 0.9 + 0.1 * Math.sin(Math.PI * f))];
      });
      band(-0.016, 0.018, 0.001, hex(0xf4efe6));
      band(0.0, 0.043, 0.007, CRIMSON);
    }

    // obi, its soft tie and braided cord
    obi.grid(10, 57, (i, j) => {
      const th = -Math.PI + (j / 56) * TAU, k = i / 9, y = mix(0.962, 1.138, k);
      const off = 0.008 + 0.012 * smooth(0, 0.12, k) * smooth(1, 0.88, k) + 0.0015 * Math.sin(y * 190 + th * 2);
      const c = 0.85 + 0.15 * smooth(0, 0.2, k);
      return [surf(th, y, off), [c, c, c], th * 0.165, y];
    }, true);
    trimA.grid(5, 57, (i, j) => {
      const th = -Math.PI + (j / 56) * TAU, k = i / 4;
      const y = 1.128 + k * 0.038 + 0.003 * Math.sin(th * 9);
      return [surf(th, y, 0.008 + 0.014 * Math.sin(Math.PI * k) * (1 + 0.25 * Math.sin(th * 23))), dim(hex(0xe69a86), 0.9 + 0.16 * Math.sin(th * 17 + k * 3))];
    }, true);
    const cord = [];
    for (let i = 0; i <= 48; i++) cord.push(surf(-Math.PI + (i / 48) * TAU, 1.052, 0.027));
    tube(trimA, cord, () => 0.0058, (i, j) => ((i + j) % 2 ? GOLD : hex(0xb8322c)), 6);
    for (const s of [-1, 1]) {
      const k = surf(0.04 * s, 1.052, 0.03);
      blob(trimA, add(k, [s * 0.012, 0, 0]), [0.013, 0, 0], [0, 0.009, 0], [0, 0, 0.007], GOLD, 8, 6);
    }
    // the drum knot on her back, its sash over the top and its tail below
    const back = surf(Math.PI, 1.07, 0.016)[2];
    const knot = (x, y, z) => [x, y, back + z];
    obi.grid(13, 25, (i, j) => {
      const lat = -Math.PI / 2 + (i / 12) * Math.PI, lon = (j / 24) * TAU;
      const x = pow(Math.cos(lat), 0.42) * pow(Math.sin(lon), 0.42), y = pow(Math.sin(lat), 0.42), z = pow(Math.cos(lat), 0.42) * pow(Math.cos(lon), 0.42);
      const puff = -0.03 + z * 0.038 * (1 + 0.12 * Math.sin(y * 2.6)) - 0.006 * (1 - x * x) * (z < 0 ? 1 : 0);
      const c = 0.86 + 0.14 * clamp(y + 0.6);
      return [knot(x * 0.122 * (1 + 0.05 * y), 1.083 + y * 0.088, puff), [c, c, c], x * 0.122 + 0.06, 1.083 + y * 0.088];
    }, true);
    obi.grid(6, 13, (i, j) => {
      const u = (j / 12) * 2 - 1, k = i / 5;
      return [knot(u * (0.104 - 0.012 * k), 1.005 - k * 0.075, -0.05 - 0.012 * Math.sin(Math.PI * k * 0.7) + 0.012 * u * u), [0.9, 0.9, 0.9], u * 0.104, 1.005 - k * 0.075];
    });
    const sash = [];
    for (let i = 0; i <= 12; i++) { const u = (i / 12) * 2 - 1; sash.push(knot(u * 0.134, 1.166 - 0.02 * u * u, -0.032 - 0.014 * (1 - u * u))); }
    tube(trimA, sash, (i) => 0.0105 + 0.003 * Math.sin((i / 12) * Math.PI), (i, j) => dim(hex(0xd4685c), 0.88 + 0.2 * Math.sin(i * 2.4 + j * 0.8)), 10);
    tube(trimA, [-1, -0.5, 0, 0.5, 1].map((u) => knot(u * 0.126, 1.06, -0.074 - 0.006 * (1 - u * u))), () => 0.0055, (i, j) => (j % 2 ? GOLD : hex(0xb8322c)), 6);
  }

  /** The long lower kimono over thighs and shins; returns the height of the lap along z. */
  function skirt() {
    const hip = lerp(posOf(bones[TL]), posOf(bones[TR]), 0.5), knee = lerp(posOf(bones[SL]), posOf(bones[SR]), 0.5), ankle = lerp(posOf(bones[FtL]), posOf(bones[FtR]), 0.5);
    const path = spline([add(hip, [0, 0.012, -0.085]), add(hip, [0, 0.006, 0.01]), lerp(hip, knee, 0.55), add(knee, [0, 0.008, 0]), add(lerp(knee, ankle, 0.34), [0, 0, 0.022]), lerp(knee, ankle, 0.72), add(ankle, [0, 0.04, 0])]);
    const W = [[0, 0.156], [0.13, 0.172], [0.32, 0.156], [0.5, 0.148], [0.66, 0.13], [0.84, 0.116], [1, 0.11]];
    const Hh = [[0, 0.078], [0.13, 0.108], [0.32, 0.09], [0.5, 0.077], [0.66, 0.066], [0.84, 0.056], [1, 0.05]];
    const L = path.length_, rows = 36, cols = 45;
    const lap = [], rim = [], fold = [];
    const ring = (s, a, extra = 0) => {
      const c = path(s);
      const T = norm(sub(path(s + 0.03), path(s - 0.03)));
      const X = norm(add([1, 0, 0], T, -T[0])), Y = crs(T, X);
      const cx = Math.cos(a), sy = Math.sin(a), w = table(W, s) + extra, h = table(Hh, s) + extra;
      let y = h * pow(sy, 0.82);
      if (sy > 0) y -= h * 0.22 * gauss(cx, 0.2) * smooth(0.14, 0.28, s) * smooth(1, 0.82, s);
      const off = 0.0055 * Math.sin(s * 58 + cx * 6) * gauss(s - 0.52, 0.11) + 0.0042 * Math.sin(a * 9 + s * 21) * smooth(0.3, 1, s) + 0.003 * Math.sin(s * 90 - a * 4) * gauss(s - 0.16, 0.07);
      const p = add(add(c, X, w * pow(cx, 0.82) * (1 + off * 4)), Y, y + off * Math.sign(sy));
      if (p[2] < 0.14 && p[1] < -0.018) p[1] = -0.018;
      return p;
    };
    vest.grid(rows, cols, (i, j) => {
      const s = i / (rows - 1), a = (j / (cols - 1)) * TAU;
      const p = ring(s, a);
      const k = 1 - 0.2 * gauss(Math.sin(a) + 1, 0.5) - 0.1 * gauss(s, 0.1);
      return [p, dye(k, smooth(0.34, 0.86, s)), a * 0.135, s * L + 0.31];
    }, true);
    for (let i = 0; i <= 10; i++) { const s = 0.08 + i * 0.047; const top = ring(s, Math.PI / 2 + 0.55); lap.push([top[2], top[1] + 0.006]); }
    for (let i = 0; i <= 40; i++) rim.push(ring(1, (i / 40) * TAU, 0.003));
    tube(trimA, rim, () => 0.0065, () => CRIMSON, 6);
    for (let i = 0; i <= 20; i++) fold.push(ring(0.1 + (i / 20) * 0.9, 2.05 - (i / 20) * 0.35, 0.005));
    tube(trimA, fold, (i) => 0.0026 + 0.0012 * (i / 20), () => dim(CRIMSON, 0.7), 6);
    // feet in white tabi on straw sandals
    for (const b of [FtL, FtR]) {
      const m = bones[b], f = dirOf(m, 0, 0, 1), u = dirOf(m, 0, 1, 0), r = dirOf(m, 1, 0, 0), o = posOf(m);
      const c = add(add(o, f, 0.045), u, -0.035);
      blob(trimA, c, mul(r, 0.043), mul(u, 0.032), mul(f, 0.088), hex(0xf0ece2), 14, 8);
      blob(trimA, add(c, u, -0.03), mul(r, 0.052), mul(u, 0.011), mul(f, 0.108), hex(0xb89a5c), 14, 6, 0.7);
      for (const s of [-1, 1]) tube(trimA, [add(add(c, f, 0.05), u, 0.028), add(add(add(c, f, -0.008), r, s * 0.038), u, 0.018)], () => 0.006, () => CRIMSON, 6);
    }
    return lap.sort((a, b) => a[0] - b[0]);
  }

  /** One sleeve: a bag of cloth that wraps the arm and hangs below it, open at the wrist onto the linings. */
  function sleeve(t, side, lap) {
    const S = posOf(bones[side > 0 ? UL : UR]), E = posOf(bones[side > 0 ? FL : FR]), W = posOf(bones[side > 0 ? HL : HR]);
    const chest = bones[C];
    const neck = at(chest, 0, 0.27, -0.012);
    const S0 = add(lerp(S, neck, 0.45), [0, -0.028, 0]);
    const mouth = lerp(E, W, 0.82);
    const path = spline([S0, S, E, mouth]);
    const L = path.length_, rows = 26, half = 13, cols = half * 2 + 1;
    // the cloth lags behind the hand
    const was = key(GRIP, tauOf(t - 0.11)), now = key(GRIP, tauOf(t));
    let trail = sub(was, now);
    if (len(trail) > 0.14) trail = mul(norm(trail), 0.14);
    const stations = [];
    let prevD = null;
    for (let i = 0; i < rows; i++) {
      const s = i / (rows - 1);
      const c = path(s), T = norm(sub(path(s + 0.04), path(s - 0.04)));
      let D = add([0, -1, 0], T, T[1]);
      const flat = len(D);
      if (flat < 0.6) D = add(D, dirOf(chest, 0, 0, -1), (0.6 - flat) * 1.6);
      D = norm(D);
      if (prevD) D = norm(add(mul(D, 0.6), prevD, 0.4));
      prevD = D;
      let N = norm(crs(T, D));
      const ra = s < 0.22 ? mix(0.046, 0.067, s / 0.22) : mix(0.067, 0.047, smooth(0.22, 1, s));
      let drop = (side > 0 ? 0.21 : 0.235) * smooth(0.19, 0.64, s);
      const end = (1 - s) * L, Rc = 0.11;
      if (end < Rc) drop -= Rc - Math.sqrt(Rc * Rc - (Rc - end) ** 2);
      stations.push({ s, c, T, D, N, ra, drop: Math.max(0, drop) });
    }
    const settle = (p, yf, s) => {
      // keep out of the body, rest on the lap and on the boat
      if (yf > 0.08 && s > 0.16) {
        const dx = p[0] - chest[3], dy = p[1] - chest[7], dz = p[2] - chest[11];
        const q = [chest[0] * dx + chest[4] * dy + chest[8] * dz, chest[1] * dx + chest[5] * dy + chest[9] * dz, chest[2] * dx + chest[6] * dy + chest[10] * dz];
        if (q[1] > -0.34 && q[1] < 0.27) {
          const zz = q[2] - 0.004, e = (q[0] / 0.178) ** 2 + (zz / 0.14) ** 2;
          if (e < 1) { const k = 1 / Math.sqrt(e + 1e-6); p = at(chest, q[0] * k, q[1], zz * k + 0.004); }
        }
      }
      if (Math.abs(p[0]) < 0.19 && p[2] > lap[0][0] - 0.02 && p[2] < lap[lap.length - 1][0] + 0.02) {
        const y = table(lap, p[2]) - 0.02 * (p[0] / 0.19) ** 2;
        if (p[1] < y) p = [p[0], y + 0.005 * Math.sin(p[0] * 95 + p[2] * 60), p[2]];
      }
      if (p[1] < -0.01) p = [p[0], -0.01, p[2]];
      return p;
    };
    const point = (st, j) => {
      const { s, c, D, N, ra, drop } = st;
      const k = j <= half ? j / half : (cols - 1 - j) / half;          // 0 above the arm .. 1 the bottom edge
      const sx = j <= half ? 1 : -1;
      const depth = ra + drop, rc = Math.min(0.045, drop * 0.34 + 0.004), wb = mix(ra * 0.92, 0.034, smooth(0.18, 0.62, s));
      let x, y;
      if (k < 0.3) { const a = ((k / 0.3) * Math.PI) / 2; x = ra * Math.sin(a); y = -ra * Math.cos(a); }
      else if (k < 0.84) { const q = (k - 0.3) / 0.54; x = mix(ra, wb, q) + 0.014 * Math.sin(Math.PI * q) * smooth(0.2, 0.6, s); y = mix(0, depth - rc, q); }
      else { const a = (((k - 0.84) / 0.16) * Math.PI) / 2; x = wb * Math.cos(a); y = depth - rc + rc * Math.sin(a); }
      const yf = clamp(y / depth);
      const crease = Math.sin((s * L) / 0.105 * TAU + yf * 2.6 + side * 1.7 + sx * 0.8 + 0.25 * Math.sin(t * 1.3));
      const small = Math.sin(s * L * 120 + k * 7) * gauss(s - 0.56, 0.08);    // gathers in the crook of the elbow
      let p = add(add(c, N, x * sx + sx * (0.019 * crease * yf * smooth(0.15, 0.4, s) + 0.005 * small)), D, y + 0.008 * crease * yf * yf);
      p = add(p, trail, yf * yf * 0.75);
      p = add(p, [0.006 * Math.sin(t * 1.9 + s * 5), 0, 0.006 * Math.sin(t * 1.5 + s * 4)], yf);
      return [settle(p, yf, s), yf, crease, k];
    };
    const loops = stations.map((st) => Array.from({ length: cols }, (_, j) => point(st, j)));
    // with the forearm raised the cuff slides down and the cloth drapes from the elbow
    const raised = clamp((W[1] - E[1]) / 0.2);
    if (raised > 0) for (let i = 0; i < rows; i++) for (const q of loops[i]) {
      const k = raised * q[1] * q[1] * smooth(0.2, 0.55, stations[i].s);
      q[0] = [q[0][0], q[0][1] - 0.11 * k, q[0][2] - 0.02 * k];
    }
    // two passes of smoothing take the kinks out where the cloth met the body or the lap
    for (let pass = 0; pass < 2; pass++) {
      const before = loops.map((l) => l.map((q) => q[0]));
      for (let i = 1; i < rows - 1; i++) for (let j = 0; j < cols; j++) {
        const l = j ? j - 1 : cols - 2, n = j < cols - 1 ? j + 1 : 1;
        loops[i][j][0] = [0, 1, 2].map((c) => 0.4 * before[i][j][c] + 0.15 * (before[i - 1][j][c] + before[i + 1][j][c] + before[i][l][c] + before[i][n][c]));
      }
    }
    cloth.grid(rows, cols, (i, j) => {
      const [p, yf, crease, k] = loops[i][j];
      const shade = (0.93 + 0.07 * crease * yf) * (1 - 0.2 * gauss(i / rows, 0.14) * yf) * (k > 0.93 ? 0.9 : 1);
      return [p, dye(shade, smooth(0.5, 0.96, yf) * smooth(0.2, 0.5, stations[i].s)), stations[i].s * L + side * 0.29, (j <= half ? 1 : -1) * k * (stations[i].ra + stations[i].drop) + 0.17];
    }, true);
    // the mouth of the sleeve: folded back to the red lining
    const last = loops[rows - 1], T = stations[rows - 1].T;
    const centre = mul(last.reduce((m, q) => add(m, q[0]), [0, 0, 0]), 1 / cols);
    const rings = [[1, 0, [1, 1, 1]], [0.88, 0.008, [0.95, 0.92, 0.9]], [0.66, -0.012, hex(0xa82a26)], [0.14, -0.035, hex(0x6a1614)]];
    cloth.grid(4, cols, (i, j) => {
      const [sh, fwd, col] = rings[i];
      const p = add(lerp(centre, last[j][0], sh), T, fwd);
      return [p, col, p[0] * 1.0 + p[2] * 0.3, p[1]];
    }, true);
    tube(soft, last.map((q) => q[0]), () => 0.0066, () => CRIMSON, 7);
    tube(soft, loops.slice(6).map((l) => l[half][0]), () => 0.0036, () => CRIMSON, 6);
    // under-sleeve cuff and the bare wrist
    const dir = norm(sub(W, E));
    tube(soft, [add(mouth, dir, -0.07), add(mouth, dir, -0.012), add(mouth, dir, 0.022)], (i) => [0.034, 0.031, 0.029][i], (i) => (i === 2 ? CRIMSON : hex(0xf2ede4)), 14, true);
    tube(soft, [lerp(E, W, 0.3), lerp(E, W, 0.6), lerp(E, W, 0.86), W], (i) => [0.029, 0.026, 0.0205, 0.019][i], (i) => dim(SKIN, i < 2 ? 0.9 : 1), 14);
    return W;
  }

  /** A fist closed round the rod at g (rod direction a). */
  function hand(side, W, g, a, rr) {
    const f = norm(sub(g, W));
    const w = norm(add(a, f, -dot(a, f)));                    // across the knuckles, toward the rod tip
    let n = norm(crs(f, w));                                  // from the palm toward the rod (toward the body)
    if (side < 0 ? n[0] < 0 : n[0] > 0) n = mul(n, -1);
    const R = rr + 0.0092;
    const Cp = add(lerp(W, g, 0.62), n, -R);
    tube(soft, [W, lerp(W, Cp, 0.55), Cp], (i) => [0.019, 0.023, 0.022][i], () => SKIN, 12);
    blob(soft, Cp, mul(w, 0.036), mul(f, 0.032), mul(n, 0.0135), (x, y, z) => blend(SKIN, hex(0xe29a80), z < 0 ? 0.12 * clamp(y * 2) : 0.25), 16, 10, 0.72);
    for (let i = 0; i < 4; i++) {
      const off = (i - 1.5) * 0.0172, max = 3.75 - (i === 3 ? 0.35 : 0);
      const pts = [add(add(Cp, w, off), f, 0.012)];
      for (let k = 0; k <= 9; k++) {
        const q = (k / 9) * max + 0.12, r = R * (1 - 0.07 * (q / max));
        pts.push(add(add(add(g, w, off), n, -Math.cos(q) * r), f, Math.sin(q) * r));
      }
      tube(soft, pts, (j) => { const k = j / 10; return mix(0.0093, 0.0068, k) * (1 + 0.1 * gauss(k - 0.36, 0.06) + 0.08 * gauss(k - 0.68, 0.06)); }, (j) => blend(SKIN, hex(0xe0907a), 0.35 * gauss(j / 10 - 0.36, 0.08) + 0.4 * smooth(0.8, 1, j / 10)), 9);
    }
    const base = add(add(lerp(W, Cp, 0.5), w, 0.022), n, 0.004);
    const mid = add(add(add(g, w, 0.033), f, -R * 0.82), n, -R * 0.5);
    const tip = add(add(add(g, w, 0.047), f, -R * 0.1), n, R * 0.82);
    const thumb = [];
    for (let k = 0; k <= 8; k++) { const q = k / 8; thumb.push(add(add(mul(base, (1 - q) * (1 - q)), mid, 2 * q * (1 - q)), tip, q * q)); }
    tube(soft, thumb, (j) => mix(0.0128, 0.0075, j / 8) * (1 + 0.1 * gauss(j / 8 - 0.62, 0.08)), (j) => blend(SKIN, hex(0xe0907a), 0.35 * smooth(0.75, 1, j / 8)), 10);
  }

  function neckAndTrim(t) {
    const headM = bones[H];
    const lo = at(bones[C], 0, 0.232, -0.016), hi = at(headM, 0, 0.082, -0.004);
    tube(soft, [lo, lerp(lo, hi, 0.4), lerp(lo, hi, 0.72), hi], (i) => [0.051, 0.042, 0.039, 0.041][i], (i) => dim(SKIN, i === 3 ? 0.9 : 0.97), 18, true);
    // dangles on the hair pin and loose wisps that stir
    const pin = at(headM, ...trim.pin);
    for (let i = 0; i < 3; i++) {
      const top = add(pin, dirOf(headM, 0, -0.004, (i - 1) * 0.009));
      const sway = 0.008 * Math.sin(t * 4.3 + i * 1.9) + 0.004 * Math.sin(t * 9 + i);
      const low = [top[0] + sway, top[1] - 0.05 - 0.006 * (i % 2), top[2] + sway * 0.6];
      tube(gloss, [top, lerp(top, low, 0.5), low], () => 0.0011, () => GOLD, 5);
      blob(gloss, low, [0.0036, 0, 0], [0, 0.006, 0], [0, 0, 0.0036], i === 1 ? hex(0xd23624) : GOLD, 8, 6);
    }
    for (const [from, out, drop, k] of [[trim.temple, [-0.012, 0, 0.012], 0.095, 0], [trim.napeR, [-0.006, 0, -0.012], 0.062, 1], [trim.napeL, [0.006, 0, -0.012], 0.06, 2]]) {
      const p0 = at(headM, ...from), o = dirOf(headM, ...out);
      const sway = 0.009 * Math.sin(t * 2.2 + k * 2);
      const pts = [];
      for (let i = 0; i <= 8; i++) { const q = i / 8; pts.push([p0[0] + o[0] * Math.sin(q * 2.6) + sway * q * q, p0[1] - drop * q, p0[2] + o[2] * Math.sin(q * 2.6) + 0.006 * Math.sin(q * 6) + sway * 0.5 * q * q]); }
      tube(gloss, pts, (i) => 0.0016 * (1 - (i / 8) * 0.8), () => HAIR_HI, 4);
    }
  }

  /** Rod, line and float; returns the float and where it is in the world. */
  function fishingGear(t, camera, props) {
    const rod = rodAt(t);
    const n = rod.length;
    const along = (i) => (i / (n - 1)) * ROD;
    const node = (s) => (s > 0.45 && Math.abs(((s - 0.12) % 0.4) - 0.2) < 0.03 ? 1 : 0);
    tube(gloss, rod,
      (i) => { const s = along(i); return (s < 0.42 ? 0.0152 : mix(0.0118, 0.0026, ((s - 0.42) / (ROD - 0.42)) ** 0.85)) + 0.0014 * node(s); },
      (i, j) => {
        const s = along(i);
        if (s < 0.42) return (Math.floor(s / 0.029) + j) % 3 === 0 ? hex(0x8a2420) : hex(0x1d1a2e);
        if (node(s)) return hex(0x4a2e14);
        if (s > ROD - 0.2 && Math.floor(s / 0.058) % 2) return hex(0xb8261e);
        return blend(hex(0xb98a3c), hex(0x8e6428), (s - 0.4) / ROD + 0.25 * hash(i * 3));
      }, 8);
    const aim = aimAt();
    const tk = tackle(t, aim[1], aim);
    const scale = A.scale || 1;
    const eye = toFigure([camera.position.x, camera.position.y, camera.position.z]);
    const pts = [];
    for (let i = 0; i <= 44; i++) pts.push(tk.line(i / 44));
    tube(string, pts, (i) => Math.max(0.0012, len(sub(pts[i], eye)) * 0.00046 / scale), () => hex(0xf6ecd8), 5, true);
    // the float: red over white on its quill
    const F = tk.float;
    const up = tk.on ? [0, 1, 0] : norm(sub(pts[39], F));
    const u = len(up) > 0.5 ? up : [0, 1, 0];
    const ex = norm(crs(u, [0, 0, 1])), ez = crs(ex, u);
    const size = clamp((len(sub(F, eye)) * scale) / 4.6, 0.72, 1.5);
    const body = add(F, u, 0.01 * size);
    blob(gloss, body, mul(ex, 0.0135 * size), mul(u, 0.04 * size), mul(ez, 0.0135 * size), (x, y) => (y > 0.1 ? hex(0xdc2a1c) : y > -0.08 ? hex(0x14100e) : hex(0xf6f0e4)), 14, 12);
    tube(gloss, [add(body, u, 0.034 * size), add(body, u, 0.11 * size)], () => 0.0026 * size, (i) => (i ? hex(0xff4a20) : hex(0xf2ead8)), 6);
    return { tk, world: toWorld(F), aim: toWorld(aim) };
  }

  /** Splashes, rings and the catch use the shared prop pools. */
  function water(t, camera, { tk, world, aim }, props) {
    const tau = tauOf(t), Y = A.waterY;
    if (tk.on && tau >= LAND) {
      for (let i = 0; i < 2; i++) {
        const k = ((t / 2.4 + i * 0.5) % 1 + 1) % 1;
        const s = 0.08 + k * 0.8, fade = (1 - k) * (1 - k) * 0.24;
        props.at('ripple', world[0], Y + 0.012, world[2], 0, 0, 0, s, 1, s, [fade, fade * 0.85, fade * 0.7]);
      }
    }
    const since = tau - LAND;
    if (since > 0 && since < 0.85) {
      const k = since / 0.85;
      for (let i = 0; i < 3; i++) {
        const s = 0.08 + Math.max(0, k - i * 0.12) * (1.1 - i * 0.2), fade = (1 - k) ** 1.5 * 0.9 / (i * 0.6 + 1);
        props.at('ripple', aim[0], Y + 0.014 + i * 0.002, aim[2], 0, 0, 0, s, 1, s, [fade, fade * 0.92, fade * 0.82]);
      }
      if (k < 0.65) for (let i = 0; i < 26; i++) {
        const an = (i / 26) * TAU * 1.9, rr = k * (0.14 + 0.36 * hash(i)), h = Math.sin((Math.PI * k) / 0.65) * (0.1 + 0.36 * hash(i + 9) ** 2);
        const r = (0.012 + 0.016 * hash(i + 3)) * (1 - k);
        props.at('ball', aim[0] + Math.cos(an) * rr, Y + h, aim[2] + Math.sin(an) * rr, 0, 0, 0, r, r * 1.5, r, 0xfff0dc);
      }
    }
    if (tk.fish) {
      const thrash = Math.sin(t * 17) * (1 - smooth(11.6, 12.8, tau)) * 0.5 + Math.sin(t * 6) * 0.1;
      // broad side to the viewer: seen edge on a flat fish reads as a paddle
      const seen = Math.atan2(camera.position.x - world[0], camera.position.z - world[2]);
      props.at('fish', world[0], world[1] - 0.17, world[2], seen + thrash + 0.55 * Math.sin(t * 2.3), 0, Math.PI / 2 + thrash * 0.7, 1.25, 1.25, 1.25, A.fishColor);
      if (tau < 11) for (let i = 0; i < 5; i++) {
        const k = ((t * 2.2 + i / 5) % 1 + 1) % 1, r = 0.012 * (1 - k);
        props.at('ball', world[0] + Math.sin(i * 7) * 0.13 * k, world[1] - 0.25 - k * k * 0.9, world[2] + Math.cos(i * 5) * 0.13 * k, 0, 0, 0, r, r * 1.5, r, 0xbfe0f4);
      }
    }
  }

  /** Call right after solveHuman(A, ...): the shared bone matrices are hers. */
  function build(t, camera, props) {
    const R = A.R;
    M4.set(R[0], R[1], R[2], R[3], R[4], R[5], R[6], R[7], R[8], R[9], R[10], R[11], 0, 0, 0, 1);
    const h = bones[H];
    HM.set(h[0], h[1], h[2], h[3], h[4], h[5], h[6], h[7], h[8], h[9], h[10], h[11], 0, 0, 0, 1).premultiply(M4);
    for (const b of all) {
      const head = b === headSoft || b === headGloss;
      b.mesh.matrix.copy(head ? HM : M4);
      b.mesh.matrixWorldNeedsUpdate = true;
      b.mesh.updateMatrixWorld();
    }
    if (!lap) {
      for (const b of [vest, trimA, obi]) { b.begin(); b.skin = true; }
      torso();
      vest.skin = trimA.skin = false;
      lap = skirt();
      for (const b of [vest, trimA, obi]) b.end();
    }
    for (const b of [vest, trimA, obi]) b.pose(bones[P], bones[C]);
    for (const b of [cloth, soft, gloss, string]) b.begin();
    const rodPts = rodAt(t, []);
    const a = norm(sub(rodPts[6], rodPts[0]));
    const g = key(GRIP, tauOf(t)), grips = [add(g, a, -0.2), g];
    for (const [i, side] of [[0, 1], [1, -1]]) {
      const W = sleeve(t, side, lap);
      hand(side, W, grips[i], a, 0.0152);
    }
    neckAndTrim(t);
    const gear = fishingGear(t, camera, props);
    for (const b of [cloth, soft, gloss, string]) b.end();
    water(t, camera, gear, props);
  }

  return { show, pose, build };
}
