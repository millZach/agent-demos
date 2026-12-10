// Printed and hand-written surfaces, painted to canvas. Strokes rather than system fonts for
// handwriting, so the MP4 rendered on Linux matches the page on Windows.
import { canvasTexture, rng } from '../common.js';

/** A run of loose cursive: humps, loops, ascenders and descenders on a baseline. */
export function scrawl(g, r, x, y, width, size) {
  const end = x + width;
  while (x < end - size) {
    const letters = 2 + Math.floor(r() * 7);
    g.beginPath();
    g.moveTo(x, y);
    for (let i = 0; i < letters && x < end; i++) {
      const w = size * (0.35 + r() * 0.35);
      const roll = r();
      const h = roll < 0.16 ? size * 1.35 : roll < 0.24 ? -size * 0.75 : size * (0.35 + r() * 0.3);
      g.bezierCurveTo(x + w * 0.1, y - h * 0.9, x + w * 0.95, y - h * 1.15, x + w * 0.6, y - h * 0.25);
      g.quadraticCurveTo(x + w * 0.55, y + size * 0.08, x + w, y + (r() - 0.5) * size * 0.1);
      x += w;
    }
    g.stroke();
    x += size * (0.45 + r() * 0.35);
  }
}

const ink = (g, color, width) => { g.strokeStyle = color; g.lineWidth = width; g.lineCap = 'round'; g.lineJoin = 'round'; };

/** A receding stack of frames: the idea the film's maker was sketching. */
export function drosteSketch(g, x, y, w, h, n = 6) {
  for (let i = 0; i < n; i++) {
    const s = Math.pow(0.68, i);
    g.strokeRect(x + (w - w * s) * 0.55, y + (h - h * s) * 0.45, w * s, h * s);
  }
  g.beginPath();
  for (const [cx, cy] of [[x, y], [x + w, y], [x, y + h], [x + w, y + h]]) {
    g.moveTo(cx, cy);
    g.lineTo(x + w * 0.55, y + h * 0.45);
  }
  g.stroke();
}

export const page = (seed, sketch) => canvasTexture(1024, 1500, (g, w, h) => {
  const r = rng(seed);
  g.fillStyle = '#efe6d0'; g.fillRect(0, 0, w, h);
  ink(g, 'rgba(80,110,160,.22)', 2);
  for (let y = 170; y < h - 60; y += 56) { g.beginPath(); g.moveTo(60, y); g.lineTo(w - 50, y); g.stroke(); }
  ink(g, 'rgba(180,60,50,.35)', 2.5);
  g.beginPath(); g.moveTo(130, 60); g.lineTo(130, h - 40); g.stroke();
  ink(g, '#1d2742', 4.2);
  scrawl(g, r, 160, 110, 560, 52);
  ink(g, '#1d2742', 3.1);
  for (let y = 166; y < (sketch ? 640 : h - 120); y += 56) scrawl(g, r, 160 + (r() < 0.2 ? 60 : 0), y, 380 + r() * 420, 30);
  if (sketch) {
    ink(g, '#2a2f3d', 3);
    drosteSketch(g, 200, 720, 620, 400);
    for (let y = 1190; y < h - 100; y += 56) scrawl(g, r, 170, y, 300 + r() * 420, 30);
    ink(g, '#a33a2c', 5);
    g.beginPath(); g.arc(585, 898, 66, 0.3, 6.5); g.stroke();
    g.beginPath(); g.moveTo(660, 900); g.quadraticCurveTo(900, 850, 880, 1180); g.moveTo(880, 1180); g.lineTo(860, 1140); g.moveTo(880, 1180); g.lineTo(908, 1146); g.stroke();
  }
  const stain = g.createRadialGradient(w * 0.8, h * 0.9, 20, w * 0.8, h * 0.9, 120);
  stain.addColorStop(0, 'rgba(140,90,40,.04)'); stain.addColorStop(0.9, 'rgba(120,70,30,.16)'); stain.addColorStop(1, 'rgba(120,70,30,0)');
  g.fillStyle = stain; g.fillRect(0, 0, w, h);
});

export const sticky = (seed, color) => canvasTexture(384, 384, (g, w, h) => {
  const r = rng(seed);
  const shade = g.createLinearGradient(0, 0, 0, h);
  shade.addColorStop(0, '#00000022'); shade.addColorStop(0.16, '#00000000'); shade.addColorStop(1, '#ffffff18');
  g.fillStyle = color; g.fillRect(0, 0, w, h);
  g.fillStyle = shade; g.fillRect(0, 0, w, h);
  ink(g, '#2a2433', 5.5);
  for (let y = 110; y < h - 50; y += 70) scrawl(g, r, 40, y, 160 + r() * 150, 40);
});

/** A small print: one of the places beyond the glass, as a pencil or wash study. */
export const study = (seed, kind) => canvasTexture(384, 448, (g, w, h) => {
  const r = rng(seed);
  g.fillStyle = '#f2ecdf'; g.fillRect(0, 0, w, h);
  const [bg, line] = [['#13335f', '#bfe0ff'], ['#d8c9a8', '#6a5434'], ['#0e2a22', '#7ee8b0'], ['#231432', '#c9a8ff'], ['#2b160c', '#e8b878']][kind];
  g.fillStyle = bg; g.fillRect(28, 28, w - 56, 332);
  ink(g, line, 3);
  if (kind === 0) { drosteSketch(g, 80, 90, 224, 190, 5); for (let x = 28; x < w - 28; x += 28) { g.globalAlpha = 0.2; g.beginPath(); g.moveTo(x, 28); g.lineTo(x, 360); g.stroke(); g.globalAlpha = 1; } }
  else if (kind === 1) { for (const x of [90, 140, 244, 294]) { g.beginPath(); g.moveTo(x, 340); g.lineTo(x, 160); g.stroke(); } g.beginPath(); g.arc(192, 160, 102, Math.PI, 0); g.arc(192, 160, 74, 0, Math.PI, true); g.stroke(); g.strokeRect(152, 230, 80, 56); }
  else if (kind === 2) { for (let i = 0; i < 22; i++) { const x = 40 + r() * 300; g.beginPath(); g.moveTo(x, 360); g.quadraticCurveTo(x + (r() - 0.5) * 160, 200, x + (r() - 0.5) * 200, 90 + r() * 140); g.stroke(); } g.fillStyle = '#ff9ad8'; for (let i = 0; i < 9; i++) { g.beginPath(); g.arc(60 + r() * 260, 90 + r() * 200, 5 + r() * 9, 0, 7); g.fill(); } }
  else if (kind === 3) { for (let i = 0; i < 9; i++) { g.save(); g.translate(192, 194); g.rotate(i * 0.12); const s = 260 * Math.pow(0.78, i); g.strokeRect(-s / 2, -s * 0.36, s, s * 0.72); g.restore(); } }
  else { g.strokeRect(96, 110, 192, 120); g.beginPath(); g.moveTo(50, 280); g.lineTo(334, 280); g.moveTo(80, 280); g.lineTo(80, 340); g.moveTo(304, 280); g.lineTo(304, 340); g.stroke(); g.fillStyle = '#ffcf80'; g.beginPath(); g.arc(70, 150, 20, 0, 7); g.fill(); }
  ink(g, '#2b2b33', 3);
  scrawl(g, r, 60, 410, 250, 26);
});

export const spine = (seed) => canvasTexture(128, 768, (g, w, h) => {
  const r = rng(seed);
  const cloth = ['#7a231d', '#1c3f60', '#8d6c28', '#25483a', '#4a2c50', '#c2ad86', '#8a431d', '#161b26', '#2f5a63', '#6d6a60', '#9c2f3a', '#2a2420'][seed % 12];
  g.fillStyle = cloth; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 2600; i++) { g.fillStyle = r() < 0.5 ? '#ffffff10' : '#00000022'; g.fillRect(r() * w, r() * h, 2, 1 + r() * 3); }
  const gold = seed % 12 === 5 ? '#4a2f14' : '#e6c27a';
  g.fillStyle = gold;
  for (const y of [38, 54, h - 62, h - 46]) g.fillRect(8, y, w - 16, 4 + (y % 3));
  if (seed % 3 === 0) { g.fillStyle = '#d9c79c'; g.fillRect(16, 96, w - 32, 300); }
  ink(g, seed % 3 === 0 ? '#2a1c10' : gold, 7);
  g.save(); g.translate(w / 2, 110); g.rotate(Math.PI / 2); scrawl(g, r, 10, 12, 250, 34); g.restore();
  ink(g, gold, 4);
  g.beginPath(); g.arc(w / 2, h - 130, 22, 0, 7); g.moveTo(w / 2 - 12, h - 130); g.lineTo(w / 2, h - 144); g.lineTo(w / 2 + 12, h - 130); g.lineTo(w / 2, h - 116); g.closePath(); g.stroke();
  const edge = g.createLinearGradient(0, 0, w, 0);
  edge.addColorStop(0, '#000000aa'); edge.addColorStop(0.18, '#00000000'); edge.addColorStop(0.45, '#ffffff1c'); edge.addColorStop(0.82, '#00000000'); edge.addColorStop(1, '#000000aa');
  g.fillStyle = edge; g.fillRect(0, 0, w, h);
});

export const pageEdges = () => canvasTexture(256, 128, (g, w, h) => {
  const r = rng(31);
  g.fillStyle = '#d9ccac'; g.fillRect(0, 0, w, h);
  for (let y = 0; y < h; y += 2) { g.fillStyle = `rgba(90,70,40,${0.12 + r() * 0.3})`; g.fillRect(0, y, w, 1); }
});

/** Seven-segment numerals, so the clock faces do not depend on any font. */
export function digits(g, text, x, y, h, color) {
  const SEG = { 0: 'abcdef', 1: 'bc', 2: 'abged', 3: 'abgcd', 4: 'fgbc', 5: 'afgcd', 6: 'afgedc', 7: 'abc', 8: 'abcdefg', 9: 'abfgcd' };
  const w = h * 0.52;
  g.strokeStyle = color; g.lineWidth = h * 0.085; g.lineCap = 'round';
  for (const ch of text) {
    if (ch === ':') { g.fillStyle = color; for (const k of [0.32, 0.68]) { g.beginPath(); g.arc(x + h * 0.07, y + h * k, h * 0.05, 0, 7); g.fill(); } x += h * 0.3; continue; }
    const L = { a: [0, 0, w, 0], b: [w, 0, w, h / 2], c: [w, h / 2, w, h], d: [0, h, w, h], e: [0, h / 2, 0, h], f: [0, 0, 0, h / 2], g: [0, h / 2, w, h / 2] };
    for (const s of SEG[ch]) { const [a, b, c, d] = L[s]; g.beginPath(); g.moveTo(x + a, y + b); g.lineTo(x + c, y + d); g.stroke(); }
    x += w + h * 0.22;
  }
}

export const phoneScreen = () => canvasTexture(384, 800, (g, w, h) => {
  const bg = g.createLinearGradient(0, 0, w, h);
  bg.addColorStop(0, '#16243f'); bg.addColorStop(0.55, '#2a1c3c'); bg.addColorStop(1, '#4a2430');
  g.fillStyle = bg; g.fillRect(0, 0, w, h);
  digits(g, '02:14', 62, 130, 104, '#f2f4ff');
  const r = rng(5);
  ink(g, '#9fb0d8', 4);
  scrawl(g, r, 100, 290, 190, 22);
  for (const y of [430, 540]) {
    g.fillStyle = '#ffffff1f'; g.beginPath(); g.roundRect(26, y, w - 52, 92, 22); g.fill();
    g.fillStyle = y === 430 ? '#ffb45e' : '#5aa0ff'; g.beginPath(); g.arc(70, y + 46, 20, 0, 7); g.fill();
    ink(g, '#e8ecff', 3.5); scrawl(g, r, 108, y + 40, 220, 18); ink(g, '#9fa8c0', 3); scrawl(g, r, 108, y + 72, 180, 15);
  }
});

export const watchDial = () => canvasTexture(256, 256, (g, w) => {
  const c = w / 2;
  g.fillStyle = '#101722'; g.fillRect(0, 0, w, w);
  g.strokeStyle = '#d9dde6';
  for (let i = 0; i < 60; i++) {
    const a = (i / 60) * Math.PI * 2, r0 = i % 5 ? 114 : 100;
    g.lineWidth = i % 5 ? 2 : 7;
    g.beginPath(); g.moveTo(c + Math.sin(a) * r0, c - Math.cos(a) * r0); g.lineTo(c + Math.sin(a) * 122, c - Math.cos(a) * 122); g.stroke();
  }
  const hand = (a, len, width, color) => { ink(g, color, width); g.beginPath(); g.moveTo(c - Math.sin(a) * 16, c + Math.cos(a) * 16); g.lineTo(c + Math.sin(a) * len, c - Math.cos(a) * len); g.stroke(); };
  hand((2.233 / 12) * Math.PI * 2, 62, 11, '#f2f4f8');
  hand((14 / 60) * Math.PI * 2, 94, 7, '#f2f4f8');
  hand(4.1, 104, 3, '#ff8a3c');
  g.fillStyle = '#ff8a3c'; g.beginPath(); g.arc(c, c, 7, 0, 7); g.fill();
});

export const leafSkin = () => canvasTexture(256, 512, (g, w, h) => {
  const r = rng(12);
  const base = g.createLinearGradient(0, h, 0, 0);
  base.addColorStop(0, '#1d4a24'); base.addColorStop(1, '#3a7a36');
  g.fillStyle = base; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 900; i++) { g.fillStyle = r() < 0.5 ? '#0a2a1022' : '#9fd07a14'; g.beginPath(); g.arc(r() * w, r() * h, 2 + r() * 9, 0, 7); g.fill(); }
  ink(g, '#9ac46e', 7);
  g.beginPath(); g.moveTo(w / 2, h); g.quadraticCurveTo(w / 2 + 6, h / 2, w / 2, 14); g.stroke();
  for (let y = h - 60; y > 50; y -= 54) for (const s of [-1, 1]) {
    ink(g, '#86b45e99', 3.5);
    g.beginPath(); g.moveTo(w / 2, y); g.quadraticCurveTo(w / 2 + s * 60, y - 26, w / 2 + s * 122, y - 86); g.stroke();
  }
});
