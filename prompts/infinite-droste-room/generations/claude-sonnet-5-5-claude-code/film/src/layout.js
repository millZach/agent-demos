// Shared geometric DNA. Every reality is built on these exact coordinates.
import * as THREE from 'three';

export const SCREEN = { cx: 0, cy: 3.4, w: 8, h: 4.5, sag: 0.22 };
// Each reality sits inside the previous monitor: world_next = F + S * (world - F).
export const S = 0.2;
export const F = new THREE.Vector3(0, 3.4, -0.35);

export const DESK = { x0: -9, x1: 9, z0: -2.6, z1: 5.4, thick: 0.55, floor: -8 };
export const KB = { cx: -0.35, cz: 2.75, u: 0.4, w: 6.25, d: 2.25, caseTop: 0.22 };
export const MUG = { x: 4.65, z: 2.35, r: 0.62, h: 1.35 };
export const LAMP = {
  base: new THREE.Vector3(-6.3, 0, 0.5),
  elbow: new THREE.Vector3(-6.85, 3.5, 0.15),
  head: new THREE.Vector3(-5.15, 5.35, 0.95),
  aim: new THREE.Vector3(-1.8, 0, 2.6),
};
export const MOUSE = { x: 3.65, z: 3.35 };

export const screenZ = (x) => SCREEN.sag * (x / (SCREEN.w / 2)) ** 2;

const ROWS = [
  [['Esc', 1], ['1', 1], ['2', 1], ['3', 1], ['4', 1], ['5', 1], ['6', 1], ['7', 1], ['8', 1], ['9', 1], ['0', 1], ['-', 1], ['=', 1], ['←', 2]],
  [['Tab', 1.5], ['Q', 1], ['W', 1], ['E', 1], ['R', 1], ['T', 1], ['Y', 1], ['U', 1], ['I', 1], ['O', 1], ['P', 1], ['[', 1], [']', 1], ['\\', 1.5]],
  [['Caps', 1.75], ['A', 1], ['S', 1], ['D', 1], ['F', 1], ['G', 1], ['H', 1], ['J', 1], ['K', 1], ['L', 1], [';', 1], ["'", 1], ['Enter', 2.25]],
  [['Shift', 2.25], ['Z', 1], ['X', 1], ['C', 1], ['V', 1], ['B', 1], ['N', 1], ['M', 1], [',', 1], ['.', 1], ['/', 1], ['Shift', 2.75]],
  [['Ctrl', 1.25], ['Fn', 1.25], ['Alt', 1.25], ['', 6.25], ['Alt', 1.25], ['◂', 1.25], ['▾', 1.25], ['▸', 1.25]],
];

export const KEYS = (() => {
  const out = [];
  const left = KB.cx - (15 * KB.u) / 2;
  const back = KB.cz - (5 * KB.u) / 2;
  ROWS.forEach((row, r) => {
    let off = 0;
    for (const [label, w] of row) {
      out.push({ label, units: w, row: r, x: left + (off + w / 2) * KB.u, z: back + (r + 0.5) * KB.u, w: w * KB.u - 0.055, d: KB.u - 0.055 });
      off += w;
    }
  });
  return out;
})();
