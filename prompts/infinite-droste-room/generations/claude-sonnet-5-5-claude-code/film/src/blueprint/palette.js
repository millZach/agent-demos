// Colours are chosen as they should appear on screen, then run backwards through the pipeline's
// ACES curve, so cobalt stays cobalt and gold stays gold instead of drifting toward white.
import * as THREE from 'three';

const I = [[0.59719, 0.35458, 0.04823], [0.07600, 0.90834, 0.01566], [0.02840, 0.13383, 0.83777]];
const O = [[1.60475, -0.53108, -0.07367], [-0.10208, 1.10813, -0.00605], [-0.00327, -0.07276, 1.07602]];
const mul = (m, v) => m.map((r) => r[0] * v[0] + r[1] * v[1] + r[2] * v[2]);

function aces(c) {
  const v = mul(I, c.map((x) => x / 0.6));
  const f = v.map((x) => (x * (x + 0.0245786) - 0.000090537) / (x * (0.983729 * x + 0.4329510) + 0.238081));
  return mul(O, f).map((x) => Math.min(1, Math.max(0, x)));
}

const lin = (s) => (s <= 0.04045 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4);

/** The linear scene colour that lands on screen as `hex`; `k` pushes it brighter (and into the bloom). */
export function ink(hex, k = 1) {
  const n = parseInt(hex.slice(1), 16);
  const want = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map((x) => lin(x / 255));
  const c = want.map((x) => x * 0.8);
  for (let it = 0; it < 90; it++) {
    const got = aces(c);
    for (let j = 0; j < 3; j++) c[j] = Math.min(8, Math.max(0, c[j] + (want[j] - got[j]) * 0.55));
  }
  return new THREE.Color(c[0] * k, c[1] * k, c[2] * k);
}

export const C = {
  paper: ink('#050c1f'),
  deep: ink('#1d3f8c'),
  faint: ink('#152f6c'),
  cobalt: ink('#3c78f0'),
  sky: ink('#9cc6ff'),
  white: ink('#dce9ff'),
  gold: ink('#f3b545'),
  amber: ink('#b07c2c'),
  pale: ink('#ffe0a2'),
  hot: ink('#ffd27a', 1.7),
};
