// Japanese shop signs, noren and banners, packed into one canvas atlas so all signs share one material.
import * as THREE from 'three';

const FAMILY = 'Yuji Syuku';
const SIZE = 2048;

export async function loadFonts() {
  const faces = [
    ['yuji-syuku-japanese-400-normal.woff2'],
    ['yuji-syuku-latin-400-normal.woff2'],
  ].map(([file]) => new FontFace(FAMILY, `url(${new URL(`../../vendor/fonts/yuji-syuku/${file}`, import.meta.url).href})`));
  for (const f of faces) { document.fonts.add(f); await f.load(); }
}

export const SHOP_NAMES = ['茶屋', '酒', '蕎麦', '団子', '呉服', '米', '旅籠', '薬', '扇', '陶器', '染物', '豆腐', '寿司', 'うなぎ', '甘味処', '書道', '筆墨', '香', '和菓子', '湯', '花', '櫻屋', '鶴亀', '月見', '福', '藤乃', '松風', '味噌'];

export function createSigns() {
  const canvases = [];
  const pages = [];
  let x = 0, y = 0, rowH = 0;
  const addPage = () => {
    const c = document.createElement('canvas');
    c.width = c.height = SIZE;
    const texture = new THREE.CanvasTexture(c);
    texture.colorSpace = THREE.SRGBColorSpace;
    texture.anisotropy = 8;
    const opts = { map: texture, vertexColors: true, roughness: 0.82, alphaTest: 0.5, side: THREE.DoubleSide };
    const flat = new THREE.MeshStandardMaterial(opts);
    const glow = new THREE.MeshStandardMaterial({ ...opts, emissive: 0xffc58a, emissiveMap: texture, emissiveIntensity: 0.45 });
    flat.name = `signs${pages.length}`; glow.name = `signsGlow${pages.length}`;
    canvases.push(c);
    pages.push({ ctx: c.getContext('2d'), texture, flat, glow });
    x = y = rowH = 0;
  };

  const STYLES = {
    kanban: { bg: ['#3a2314', '#24140b'], ink: '#f2d999', frame: '#8a6433' },
    kanbanLight: { bg: ['#d9b684', '#c39a63'], ink: '#1d130c', frame: '#5b3b1f' },
    noren: { bg: ['#1f3358', '#172743'], ink: '#efe8d8' },
    norenRed: { bg: ['#9a2a1c', '#7c1f15'], ink: '#f6ead2' },
    norenWhite: { bg: ['#ece3cf', '#dccfb2'], ink: '#24325a' },
    banner: { bg: ['#f1e8d6', '#e2d4b8'], ink: '#a5241a', frame: '#a5241a' },
    bannerRed: { bg: ['#b02b1c', '#8f2015'], ink: '#fbf0d8' },
    ink: { bg: null, ink: '#171009' },
    inkLight: { bg: null, ink: '#f8edd6' },
  };
  const cache = new Map();

  function draw({ text, style = 'kanban', w = 1.6, h = 0.6, vertical = h > w * 1.2 }) {
    const key = `${text}|${style}|${w}|${h}|${vertical}`;
    if (cache.has(key)) return cache.get(key);
    const ppm = Math.min(200, 384 / Math.max(w, h));
    const pw = Math.max(32, Math.round(w * ppm)), ph = Math.max(32, Math.round(h * ppm));
    if (!pages.length) addPage();
    if (x + pw > SIZE) { x = 0; y += rowH + 4; rowH = 0; }
    if (y + ph > SIZE) addPage();
    const page = pages[pages.length - 1], g = page.ctx, s = STYLES[style] || STYLES.kanban;
    g.save();
    g.translate(x, y);
    g.beginPath(); g.rect(0, 0, pw, ph); g.clip();
    if (s.bg) {
      const grad = g.createLinearGradient(0, 0, 0, ph);
      grad.addColorStop(0, s.bg[0]); grad.addColorStop(1, s.bg[1]);
      g.fillStyle = grad; g.fillRect(0, 0, pw, ph);
      g.globalAlpha = 0.13; g.strokeStyle = '#000';
      for (let i = 0; i < 26; i++) { const yy = ((i * 97) % 101) / 101 * ph; g.beginPath(); g.moveTo(0, yy); g.bezierCurveTo(pw * 0.3, yy + 3, pw * 0.6, yy - 3, pw, yy + 1); g.stroke(); }
      g.globalAlpha = 1;
    }
    if (s.frame) { g.strokeStyle = s.frame; g.lineWidth = Math.max(3, Math.min(pw, ph) * 0.06); g.strokeRect(g.lineWidth / 2, g.lineWidth / 2, pw - g.lineWidth, ph - g.lineWidth); }
    const chars = [...text];
    g.fillStyle = s.ink; g.textAlign = 'center'; g.textBaseline = 'middle';
    const n = chars.length;
    const size = vertical ? Math.min(pw * 0.74, (ph * 0.86) / n) : Math.min(ph * 0.72, (pw * 0.88) / n);
    g.font = `${size}px "${FAMILY}", serif`;
    chars.forEach((ch, i) => {
      const cx = vertical ? pw / 2 : pw / 2 + (i - (n - 1) / 2) * size;
      const cy = vertical ? ph / 2 + (i - (n - 1) / 2) * size : ph / 2 + size * 0.04;
      g.fillText(ch, cx, cy);
    });
    g.restore();
    page.texture.needsUpdate = true;
    const entry = { page, u0: (x + 1) / SIZE, u1: (x + pw - 1) / SIZE, v0: 1 - (y + ph - 1) / SIZE, v1: 1 - (y + 1) / SIZE };
    x += pw + 4;
    rowH = Math.max(rowH, ph);
    cache.set(key, entry);
    return entry;
  }

  /** A double-sided sign plane centred on the origin, facing +Z. Returns {geo, mat}. opts.glow lights it softly. */
  function plane(opts) {
    const { w = 1.6, h = 0.6, segments = 1, glow = false } = opts;
    const e = draw({ ...opts, w, h });
    const geo = new THREE.PlaneGeometry(w, h, segments, segments);
    const uv = geo.attributes.uv;
    for (let i = 0; i < uv.count; i++) uv.setXY(i, e.u0 + uv.getX(i) * (e.u1 - e.u0), e.v0 + uv.getY(i) * (e.v1 - e.v0));
    geo.setAttribute('color', new THREE.Float32BufferAttribute(new Float32Array(uv.count * 3).fill(1), 3));
    geo.clearGroups();
    return { geo, mat: glow ? e.page.glow : e.page.flat };
  }

  return { plane, names: SHOP_NAMES, family: FAMILY, canvases };
}
