// Parts every reality shares: key legends on the common key layout.
import * as THREE from 'three';
import { canvasTexture, mesh } from './common.js';
import { KEYS } from './layout.js';

export function keyLegends(parent, material, y, font = '"Segoe UI", Arial, sans-serif') {
  const cols = 8, rows = 10, cw = 128, ch = 112;
  material.map = canvasTexture(cols * cw, rows * ch, (g) => {
    g.fillStyle = '#fff'; g.textAlign = 'center'; g.textBaseline = 'middle';
    KEYS.forEach((k, i) => {
      g.font = `600 ${k.label.length > 1 ? 30 : 54}px ${font}`;
      g.fillText(k.label, (i % cols) * cw + cw / 2, Math.floor(i / cols) * ch + ch / 2);
    });
  });
  material.transparent = true;
  material.depthWrite = false;
  const lp = [], luv = [], li = [], ln = [];
  KEYS.forEach((k, i) => {
    const hw = 0.16, hd = 0.14, n = lp.length / 3;
    const cu = (i % cols) / cols, cv = 1 - Math.floor(i / cols) / rows;
    lp.push(k.x - hw, y, k.z - hd, k.x + hw, y, k.z - hd, k.x + hw, y, k.z + hd, k.x - hw, y, k.z + hd);
    for (let j = 0; j < 4; j++) ln.push(0, 1, 0);
    luv.push(cu, cv, cu + 1 / cols, cv, cu + 1 / cols, cv - 1 / rows, cu, cv - 1 / rows);
    li.push(n, n + 2, n + 1, n, n + 3, n + 2);
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(lp, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(ln, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(luv, 2));
  g.setIndex(li);
  mesh(parent, g, material, { cast: false, receive: false });
}
