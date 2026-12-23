// The face, in units where the head stands from -1.1 (chin) to 1.27 (crown) and looks down +z. One unit is about ten centimetres.
// One table, read twice: by the shader that pulls the water into this shape, and here, to run a tear along the skin of the cheek.
// Each row: add or cut, how softly, both sides or the middle only, then an ellipsoid (centre, radii) or a rod (ends, radii at the ends).
const FACE = [
  // skull, face, jaw, chin, cheekbones
  ['add', 0, 'mid', [0, .42, -.20], [.78, .85, .98]], ['add', .42, 'mid', [0, -.18, .17], [.595, .92, .71]], ['add', .46, 'both', [.34, -.50, .08], [.09, -.94, .55], .19, .145], ['add', .34, 'mid', [0, -.965, .695], [.125, .125, .125]], ['add', .46, 'both', [.405, -.08, .475], [.205, .15, .22]],
  // hollows: cheeks, eye sockets
  ['cut', .62, 'both', [.90, -.54, .95], [.23, .23, .23]], ['cut', .24, 'both', [.305, .055, .950], [.235, .145, .25]],
  // brow: a soft arch that runs into the nose; the temples are hollowed out behind it
  ['add', .27, 'both', [.10, .232, .820], [.31, .300, .762], .030, .029], ['add', .27, 'both', [.31, .300, .762], [.53, .225, .585], .029, .012], ['cut', .50, 'both', [1.13, .30, .60], [.36, .36, .36]],
  // lids: full and closed; the crease follows the skin
  ['add', .06, 'both', [.305, .045, .597], [.195, .128, .176]], ['cut', .036, 'both', [.125, .012, .764], [.300, -.036, .752], .010, .013, 'lid'], ['cut', .036, 'both', [.300, -.036, .752], [.478, .020, .712], .013, .006, 'lid'],
  // nose: bridge, tip, wings, nostrils
  ['add', .20, 'mid', [0, .25, .790], [0, -.15, .925], .044, .056], ['add', .13, 'mid', [0, -.15, .925], [0, -.268, .962], .056, .066], ['add', .20, 'both', [.076, -.292, .876], [.052, .044, .066]], ['cut', .05, 'both', [.043, -.352, .925], [.016, .016, .016]],
  // mouth: the swell under the lips, upper lip, lower lip, the line between them, the hollow under it, the groove under the nose
  ['add', .28, 'mid', [0, -.56, .690], [.29, .24, .185]],
  ['add', .07, 'both', [0, -.553, .880], [.105, -.555, .863], .034, .030], ['add', .07, 'both', [.105, -.555, .863], [.216, -.592, .815], .030, .010], ['add', .07, 'both', [0, -.658, .870], [.100, -.652, .853], .044, .038], ['add', .07, 'both', [.100, -.652, .853], [.202, -.606, .815], .038, .012],
  ['cut', .034, 'both', [0, -.603, .918], [.105, -.604, .905], .013, .012, 'lip'], ['cut', .034, 'both', [.105, -.604, .905], [.228, -.597, .846], .012, .005, 'lip'],
  ['cut', .19, 'mid', [0, -.810, .945], [.100, .100, .100]], ['cut', .06, 'mid', [0, -.415, .962], [0, -.500, .940], .022, .027],
];
const f = x => { const s = x.toFixed(4).replace(/0+$/, ''); return s; }, v3 = a => `vec3f(${a.map(f).join(', ')})`;
const rows = FACE.map(([how, k, side, a, b, ra, rb]) => { const p = side === 'mid' ? 'q' : 'p', s = ra !== undefined ? `sCone(${p}, ${v3(a)}, ${v3(b)}, ${f(ra)}, ${f(rb)})` : b[0] === b[1] && b[1] === b[2] ? `length(${p} - ${v3(a)}) - ${f(b[0])}` : `sEll(${p} - ${v3(a)}, ${v3(b)})`; return !k ? `var d = ${s};` : `d = ${how === 'add' ? 'fu' : 'fs'}(d, ${s}, ${f(k)});`; });
export const HEAD = /* wgsl */`
fn fu(a: f32, b: f32, k: f32) -> f32 { let h = max(k - abs(a - b), 0.) / k; return min(a, b) - h * h * h * k / 6.; }
fn fs(a: f32, b: f32, k: f32) -> f32 { let h = max(k - abs(a + b), 0.) / k; return max(a, -b) + h * h * h * k / 6.; }
fn sHead(q: vec3f) -> f32 {
  let bound = length(q - vec3f(0., .05, 0.)) - 1.55; if (bound > .9) { return bound; } let p = vec3f(abs(q.x), q.y, q.z);
  ${rows.join('\n  ')}
  return d; }`;
// how far each row reaches, so that the processor can pass over those that are out of reach
for (const r of FACE) { const [, , , a, b, ra, rb] = r; r.c = ra !== undefined ? a.map((v, i) => (v + b[i]) / 2) : a; r.R = ra !== undefined ? Math.hypot(...a.map((v, i) => v - b[i])) / 2 + Math.max(ra, rb) : Math.max(...b); }
const { min, max, abs, hypot } = Math, ell = (x, y, z, r) => { const [a, b, c] = r; if (a === b && b === c) return hypot(x, y, z) - a; const k0 = hypot(x / a, y / b, z / c), k1 = hypot(x / (a * a), y / (b * b), z / (c * c)); return k0 * (k0 - 1) / max(k1, 1e-5); };
const rod = (x, y, z, a, b, ra, rb) => { const dx = b[0] - a[0], dy = b[1] - a[1], dz = b[2] - a[2], px = x - a[0], py = y - a[1], pz = z - a[2], h = min(1, max(0, (px * dx + py * dy + pz * dz) / (dx * dx + dy * dy + dz * dz))); return hypot(px - dx * h, py - dy * h, pz - dz * h) - (ra + (rb - ra) * h); };
/** Distance to the skin. without: creases to leave out, so that something can run over them. */
export function skull(x0, y, z, without = null) { const xa = abs(x0); let d = 0; for (const row of FACE) { const [how, k, side, a, b, ra, rb, name] = row; if (name && without === name) continue; const x = side === 'mid' ? x0 : xa, c = row.c; if (k && (hypot(x - c[0], y - c[1], z - c[2]) - row.R) * .55 > k + (how === 'add' ? d : -d)) continue; const s = ra !== undefined ? rod(x, y, z, a, b, ra, rb) : ell(x - a[0], y - a[1], z - a[2], b); if (!k) { d = s; continue; } if (how === 'add') { const h = max(k - abs(d - s), 0) / k; d = min(d, s) - h * h * h * k / 6; } else { const h = max(k - abs(d + s), 0) / k; d = max(d, -s) + h * h * h * k / 6; } } return d; }
/** The way water takes down the skin from (x, y) when the head is tilted forward by `pitch`: places p, the way the skin faces n, the distance run s. It ends where a drop can only hang. */
export function runoff(x, y, pitch, step = .012) { const g = [0, -Math.cos(pitch), Math.sin(pitch)], e = .006, face = p => { const G = [0, 1, 2].map(i => { const a = [...p], b = [...p]; a[i] += e; b[i] -= e; return skull(...a) - skull(...b); }), l = hypot(...G) || 1; return G.map(v => v / l); }, out = []; let { at: p, n } = skin(x, y), s = 0, v = [0, 0, 0];
  for (let i = 0; i < 400; i++) { out.push({ p, n, s }); const k = g[0] * n[0] + g[1] * n[1] + g[2] * n[2], t = g.map((a, j) => a - n[j] * k), l = hypot(...t); if (l < .12) break; const h = i ? .8 : 0; v = v.map((a, j) => a * h + t[j] / l * (1 - h)); const m = hypot(...v) || 1; let q = p.map((a, j) => a + v[j] / m * step); for (let j = 0; j < 4; j++) { const d = skull(...q), G = face(q); q = q.map((a, c) => a - G[c] * d); } s += hypot(...q.map((a, j) => a - p[j])); p = q; n = face(p); } return out; }
/** The point of the face's skin in front of (x, y), and the way it faces there. */
export function skin(x, y) { let z = 1.4; for (let i = 0; i < 40; i++) { const d = skull(x, y, z); if (d < .002) break; z -= d * .7; if (z < -.4) break; } const e = .01, g = [skull(x + e, y, z) - skull(x - e, y, z), skull(x, y + e, z) - skull(x, y - e, z), skull(x, y, z + e) - skull(x, y, z - e)], l = hypot(...g) || 1; return { at: [x, y, z], n: g.map(v => v / l) }; }
