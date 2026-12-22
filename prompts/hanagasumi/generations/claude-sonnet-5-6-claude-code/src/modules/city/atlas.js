// One painted canvas for the city: lit shoji windows with silhouettes, lantern skins with brush lettering,
// noren, banners, awnings, the kura diamond tiles and crests. Three materials share it.
import * as THREE from 'three';

const SIZE = 2048;
const FONT = '"Yuji Syuku", serif';

function rng32(seed) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

export function createAtlas(kit) {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = SIZE;
  const g = canvas.getContext('2d');
  g.fillStyle = '#000'; g.fillRect(0, 0, SIZE, SIZE);
  const R = rng32(9157);
  const uv = {};
  /** register a rect (canvas pixels) as uv [u0,v0,u1,v1] with v0 at the bottom edge */
  const reg = (name, x, y, w, h, pad = 3) => { uv[name] = [(x + pad) / SIZE, 1 - (y + h - pad) / SIZE, (x + w - pad) / SIZE, 1 - (y + pad) / SIZE]; };

  const inRect = (x, y, w, h, fn) => { g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip(); g.translate(x, y); fn(w, h); g.restore(); };
  const vtext = (text, cx, cy, size, color, gap = 1.02) => {
    g.font = `${size}px ${FONT}`; g.fillStyle = color; g.textAlign = 'center'; g.textBaseline = 'middle';
    const chars = [...text];
    chars.forEach((ch, i) => g.fillText(ch, cx, cy + (i - (chars.length - 1) / 2) * size * gap));
  };
  const htext = (text, cx, cy, size, color) => { g.font = `${size}px ${FONT}`; g.fillStyle = color; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, cx, cy); };

  // ---------- shoji windows, 8 x (256 x 256), rows at y 0 and 256 ----------
  const paperGrad = (w, h, top, bottom) => {
    const gr = g.createLinearGradient(0, 0, 0, h);
    gr.addColorStop(0, top); gr.addColorStop(1, bottom);
    g.fillStyle = gr; g.fillRect(0, 0, w, h);
  };
  const lamp = (cx, cy, r, color = 'rgba(255,226,160,0.85)') => {
    const gr = g.createRadialGradient(cx, cy, 2, cx, cy, r);
    gr.addColorStop(0, color); gr.addColorStop(1, 'rgba(255,200,120,0)');
    g.fillStyle = gr; g.fillRect(cx - r, cy - r, r * 2, r * 2);
  };
  const fibre = (w, h, n = 900) => {
    for (let i = 0; i < n; i++) { g.fillStyle = `rgba(${R() < 0.5 ? '90,50,20' : '255,245,215'},${0.04 + R() * 0.07})`; g.fillRect(R() * w, R() * h, 1 + R() * 5, 1); }
  };
  const kumiko = (w, h, nx, ny, color = '#3a2414', lw = 5) => {
    g.strokeStyle = color;
    g.lineWidth = lw;
    for (let i = 1; i < nx; i++) { g.beginPath(); g.moveTo((i * w) / nx, 0); g.lineTo((i * w) / nx, h); g.stroke(); }
    for (let j = 1; j < ny; j++) { g.beginPath(); g.moveTo(0, (j * h) / ny); g.lineTo(w, (j * h) / ny); g.stroke(); }
    g.lineWidth = 14; g.strokeRect(0, 0, w, h);
    g.lineWidth = 9; g.beginPath(); g.moveTo(w / 2, 0); g.lineTo(w / 2, h); g.stroke();
  };
  const person = (cx, base, s, shade = 'rgba(92,48,22,0.62)') => {
    g.fillStyle = shade;
    g.beginPath(); g.ellipse(cx, base - 96 * s, 17 * s, 20 * s, 0, 0, Math.PI * 2); g.fill();
    g.beginPath(); g.arc(cx + 4 * s, base - 117 * s, 9 * s, 0, Math.PI * 2); g.fill(); // hair knot
    g.beginPath(); g.moveTo(cx - 16 * s, base - 78 * s); g.quadraticCurveTo(cx - 40 * s, base - 62 * s, cx - 44 * s, base - 14 * s); g.quadraticCurveTo(cx - 52 * s, base, cx - 20 * s, base); g.lineTo(cx + 36 * s, base); g.quadraticCurveTo(cx + 46 * s, base - 20 * s, cx + 24 * s, base - 72 * s); g.closePath(); g.fill();
  };
  const room = (w, h) => {
    paperGrad(w, h, '#7a4520', '#c58a45');
    g.fillStyle = '#3d2313'; g.fillRect(0, 0, w, h * 0.09);
    g.fillStyle = '#b3a25a'; g.fillRect(0, h * 0.8, w, h * 0.2);
    g.strokeStyle = 'rgba(60,45,20,0.7)'; g.lineWidth = 3;
    for (let i = 0; i < 9; i++) { g.beginPath(); g.moveTo(0, h * 0.82 + i * 6); g.lineTo(w, h * 0.82 + i * 6); g.stroke(); }
  };
  const drawWindow = [
    (w, h) => { paperGrad(w, h, '#e8b670', '#ffd79a'); fibre(w, h); lamp(w * 0.35, h * 0.72, 120); kumiko(w, h, 4, 6); },
    (w, h) => { paperGrad(w, h, '#c98f52', '#ffdfa0'); fibre(w, h); lamp(w * 0.7, h * 0.78, 150, 'rgba(255,236,180,0.95)'); kumiko(w, h, 6, 5); },
    (w, h) => { paperGrad(w, h, '#e0a862', '#ffd391'); fibre(w, h); lamp(w * 0.3, h * 0.55, 130); person(w * 0.68, h * 0.97, 1.35); kumiko(w, h, 4, 5); },
    (w, h) => {
      paperGrad(w, h, '#dca566', '#ffd598'); fibre(w, h); lamp(w * 0.55, h * 0.8, 130);
      g.strokeStyle = 'rgba(90,45,20,0.6)'; g.lineWidth = 4;
      for (let i = 0; i < 6; i++) { const x = w * 0.28; g.beginPath(); g.moveTo(x, h * 0.72); g.quadraticCurveTo(x + (R() - 0.3) * 90, h * 0.5 - R() * 50, x + (R() - 0.2) * 130, h * 0.25 + R() * 90); g.stroke(); for (let j = 0; j < 7; j++) { g.fillStyle = 'rgba(120,55,35,0.55)'; g.beginPath(); g.arc(x + (R() - 0.25) * 130, h * 0.22 + R() * 120, 3 + R() * 4, 0, 7); g.fill(); } }
      g.fillStyle = 'rgba(80,40,18,0.65)'; g.beginPath(); g.ellipse(w * 0.28, h * 0.82, 24, 34, 0, 0, 7); g.fill();
      kumiko(w, h, 4, 6);
    },
    (w, h) => {
      room(w, h);
      // hanging scroll, ikebana, low table and paper lamp
      g.fillStyle = '#efe0bb'; g.fillRect(w * 0.16, h * 0.14, w * 0.18, h * 0.52); g.fillStyle = '#39281a'; g.fillRect(w * 0.14, h * 0.13, w * 0.22, 6); g.fillRect(w * 0.14, h * 0.66, w * 0.22, 6);
      vtext('花鳥風月', w * 0.25, h * 0.4, 22, '#2b1c10');
      g.fillStyle = '#4a2a16'; g.fillRect(w * 0.46, h * 0.73, w * 0.34, 9); g.fillRect(w * 0.49, h * 0.73, 7, 26); g.fillRect(w * 0.75, h * 0.73, 7, 26);
      g.fillStyle = '#2e4438'; g.beginPath(); g.ellipse(w * 0.58, h * 0.7, 11, 9, 0, 0, 7); g.fill();
      g.fillStyle = '#d9d1bb'; g.fillRect(w * 0.66, h * 0.68, 12, 13);
      lamp(w * 0.84, h * 0.6, 80, 'rgba(255,238,180,1)');
      g.fillStyle = '#ffe9b0'; g.fillRect(w * 0.79, h * 0.52, 30, 46); g.strokeStyle = '#3a2414'; g.lineWidth = 3; g.strokeRect(w * 0.79, h * 0.52, 30, 46);
      // open shoji on the left edge
      g.fillStyle = '#e9b46c'; g.fillRect(0, 0, w * 0.11, h); g.strokeStyle = '#3a2414'; g.lineWidth = 4; for (let j = 1; j < 7; j++) { g.beginPath(); g.moveTo(0, (j * h) / 7); g.lineTo(w * 0.11, (j * h) / 7); g.stroke(); }
      g.lineWidth = 12; g.strokeRect(0, 0, w, h);
    },
    (w, h) => { paperGrad(w, h, '#dfa560', '#ffd08c'); fibre(w, h); lamp(w * 0.5, h * 0.5, 150); person(w * 0.3, h * 0.96, 1.15); person(w * 0.72, h * 0.96, 1.0, 'rgba(110,60,28,0.55)'); g.fillStyle = 'rgba(92,48,22,0.6)'; g.fillRect(w * 0.43, h * 0.78, 40, 10); kumiko(w, h, 4, 4); },
    (w, h) => { paperGrad(w, h, '#94795a', '#b29571'); fibre(w, h); kumiko(w, h, 4, 6, '#2e1d10'); },
    (w, h) => {
      // shop interior: deep shelving crowded with small stock, each piece shaded and catching the lamp
      paperGrad(w, h, '#7c4a22', '#c4853f');
      lamp(w * 0.5, h * 0.12, 210, 'rgba(255,220,150,0.85)');
      const COLS = ['#c9b283', '#7c2f24', '#2b4258', '#526034', '#9a6a34', '#d5c9ae', '#5a3a2a', '#31506a', '#a8402c', '#8c8266'];
      for (let j = 0; j < 6; j++) {
        const sy = h * (0.17 + j * 0.158);
        g.fillStyle = 'rgba(10,4,0,0.38)'; g.fillRect(0, sy - 34, w, 34);
        let x = 7;
        while (x < w - 16) {
          const bw = 9 + R() * 15, bh = 11 + R() * 22, kind = R();
          const col = COLS[Math.floor(R() * COLS.length)];
          const gr = g.createLinearGradient(x, 0, x + bw, 0);
          gr.addColorStop(0, 'rgba(0,0,0,0.55)'); gr.addColorStop(0.45, 'rgba(0,0,0,0)'); gr.addColorStop(0.7, 'rgba(255,225,170,0.22)'); gr.addColorStop(1, 'rgba(0,0,0,0.4)');
          const shape = () => {
            g.beginPath();
            if (kind < 0.35) { g.moveTo(x + bw * 0.32, sy - bh); g.lineTo(x + bw * 0.68, sy - bh); g.lineTo(x + bw * 0.64, sy - bh * 0.82); g.quadraticCurveTo(x + bw * 1.08, sy - bh * 0.5, x + bw * 0.8, sy); g.lineTo(x + bw * 0.2, sy); g.quadraticCurveTo(x - bw * 0.08, sy - bh * 0.5, x + bw * 0.36, sy - bh * 0.82); g.closePath(); }
            else if (kind < 0.62) g.rect(x, sy - bh * 0.72, bw, bh * 0.72);
            else if (kind < 0.8) { g.rect(x, sy - bh * 0.28, bw, bh * 0.28); g.rect(x + 2, sy - bh * 0.58, bw - 4, bh * 0.28); g.rect(x + 4, sy - bh * 0.86, bw - 8, bh * 0.26); }
            else g.ellipse(x + bw / 2, sy - bw * 0.42, bw * 0.5, bw * 0.42, 0, 0, 7);
          };
          g.fillStyle = col; shape(); g.fill();
          g.fillStyle = gr; shape(); g.fill();
          if (kind >= 0.35 && kind < 0.62 && R() < 0.7) { g.fillStyle = 'rgba(245,232,200,0.75)'; g.fillRect(x + bw * 0.25, sy - bh * 0.58, bw * 0.5, bh * 0.4); g.fillStyle = 'rgba(40,20,10,0.8)'; g.fillRect(x + bw * 0.47, sy - bh * 0.53, 2, bh * 0.3); }
          x += bw + 2 + R() * 5;
        }
        g.fillStyle = '#8a5a30'; g.fillRect(0, sy, w, 4);
        g.fillStyle = '#1c0e05'; g.fillRect(0, sy + 4, w, 5);
      }
      for (const px of [0.02, 0.5, 0.98]) { g.fillStyle = '#20100a'; g.fillRect(w * px - 4, 0, 8, h); }
      const v = g.createRadialGradient(w / 2, h * 0.38, 30, w / 2, h / 2, w * 0.75);
      v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(12,4,0,0.42)');
      g.fillStyle = v; g.fillRect(0, 0, w, h);
      g.strokeStyle = '#24140a'; g.lineWidth = 12; g.strokeRect(0, 0, w, h);
    },
  ];
  drawWindow.forEach((fn, i) => {
    const x = (i % 4) * 256, y = Math.floor(i / 4) * 256;
    inRect(x, y, 256, 256, fn);
    reg(`win${i}`, x, y, 256, 256, 2);
  });

  // ---------- solid warm / white swatches (for tinted glow and plain cloth) ----------
  const swatch = (name, x, y, color) => { g.fillStyle = color; g.fillRect(x, y, 64, 64); reg(name, x, y, 64, 64, 14); };
  swatch('glowWarm', 1024, 0, '#ffc27a');
  swatch('white', 1088, 0, '#ffffff');
  swatch('glowDim', 1152, 0, '#8a5a30');
  // warm interior wall with a soft falloff (open shop back walls)
  inRect(1024, 64, 256, 192, (w, h) => {
    paperGrad(w, h, '#6e401c', '#b8783a');
    for (let i = 0; i < 260; i++) { g.fillStyle = `rgba(${R() < 0.5 ? '20,8,0' : '255,210,150'},${0.05 + R() * 0.08})`; g.fillRect(R() * w, R() * h, 1 + R() * 2, 8 + R() * 30); }
    lamp(w * 0.5, h * 0.28, 170, 'rgba(255,218,145,0.92)');
    g.fillStyle = 'rgba(28,12,4,0.85)'; for (let i = 0; i < 4; i++) g.fillRect((i * w) / 3 - 4, 0, 8, h);
    g.fillRect(0, h * 0.62, w, 7); g.fillRect(0, 0, w, 14);
  });
  reg('wallWarm', 1024, 64, 256, 192);

  // ---------- lantern skins, 8 per row of (256 x 192), y from 512 ----------
  const lanternSkin = (bg, ink, text, { bands = '#160e0a', stripe = null, size = 66 } = {}) => (w, h) => {
    const gr = g.createLinearGradient(0, 0, 0, h);
    gr.addColorStop(0, bg[0]); gr.addColorStop(0.55, bg[1]); gr.addColorStop(1, bg[0]);
    g.fillStyle = gr; g.fillRect(0, 0, w, h);
    if (stripe) { g.fillStyle = stripe; g.fillRect(0, h * 0.16, w, h * 0.1); g.fillRect(0, h * 0.74, w, h * 0.1); }
    g.strokeStyle = 'rgba(60,15,5,0.28)'; g.lineWidth = 2;
    for (let j = 1; j < 15; j++) { g.beginPath(); g.moveTo(0, (j * h) / 15); g.lineTo(w, (j * h) / 15); g.stroke(); }
    g.fillStyle = bands; g.fillRect(0, 0, w, h * 0.07); g.fillRect(0, h * 0.93, w, h * 0.07);
    if (text) {
      const n = [...text].length;
      vtext(text, w * 0.5, h * 0.5, Math.min(size, (h * 0.76) / n), ink);
    }
  };
  const red = ['#c8280f', '#ff5a24'], white = ['#e9d3a2', '#fff0c4'], amber = ['#e07a1c', '#ffb04a'];
  const skins = [
    ['lanSake', red, '#190a05', '酒'], ['lanCha', red, '#190a05', '茶屋'], ['lanMatsuri', red, '#190a05', '祭'], ['lanYado', red, '#190a05', '御宿'],
    ['lanRed', red, '#190a05', ''], ['lanWhiteGoshin', white, '#1a120c', '御神燈'], ['lanDango', white, '#a11d10', '団子'], ['lanFuku', white, '#a11d10', '福'],
    ['lanWhite', white, '#1a120c', ''], ['lanFest', white, '#1a120c', '', { stripe: '#c3311b' }], ['lanAmber', amber, '#3a1205', '春'], ['lanSoba', white, '#1a120c', 'そば'],
    ['lanUnagi', red, '#190a05', 'うなぎ'], ['lanKou', amber, '#2a0d04', '甘味'], ['lanSakura', ['#e7a0a4', '#ffd5d0'], '#8c1f2c', '櫻'], ['lanUo', white, '#16305e', '魚'],
  ];
  skins.forEach(([name, bg, ink, text, o], i) => {
    const x = (i % 8) * 256, y = 512 + Math.floor(i / 8) * 192;
    inRect(x, y, 256, 192, lanternSkin(bg, ink, text, o));
    reg(name, x, y, 256, 192, 3);
  });

  // ---------- noren, 8 x (512 x 256) at y 896 (two rows of four) ----------
  const cloth = (bg, w, h) => {
    g.fillStyle = bg; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 2600; i++) { g.fillStyle = `rgba(${R() < 0.5 ? '0,0,0' : '255,255,255'},${0.025 + R() * 0.04})`; g.fillRect(R() * w, R() * h, 1 + R() * 3, 1 + R() * 7); }
    const sh = g.createLinearGradient(0, 0, 0, h); sh.addColorStop(0, 'rgba(0,0,0,0.28)'); sh.addColorStop(0.18, 'rgba(0,0,0,0)'); sh.addColorStop(1, 'rgba(255,230,190,0.10)');
    g.fillStyle = sh; g.fillRect(0, 0, w, h);
  };
  const crest = (cx, cy, r, color, kind) => {
    g.strokeStyle = color; g.fillStyle = color; g.lineWidth = r * 0.14;
    g.beginPath(); g.arc(cx, cy, r, 0, 7); g.stroke();
    if (kind === 0) for (let i = 0; i < 5; i++) { const a = (i / 5) * Math.PI * 2 - Math.PI / 2; g.beginPath(); g.ellipse(cx + Math.cos(a) * r * 0.46, cy + Math.sin(a) * r * 0.46, r * 0.34, r * 0.24, a, 0, 7); g.fill(); }
    else if (kind === 1) { for (let i = 0; i < 3; i++) { const a = (i / 3) * Math.PI * 2 - Math.PI / 2; g.beginPath(); g.arc(cx + Math.cos(a) * r * 0.4, cy + Math.sin(a) * r * 0.4, r * 0.3, 0, 7); g.fill(); } }
    else { g.fillRect(cx - r * 0.55, cy - r * 0.4, r * 1.1, r * 0.2); g.fillRect(cx - r * 0.55, cy + r * 0.18, r * 1.1, r * 0.2); g.fillRect(cx - r * 0.1, cy - r * 0.62, r * 0.2, r * 1.24); }
  };
  const seigaiha = (w, h, color) => {
    g.strokeStyle = color; g.lineWidth = 3;
    for (let row = 0; row < 5; row++) for (let i = -1; i < 12; i++) {
      const cx = i * 52 + (row % 2) * 26, cy = h - 92 + row * 24;
      for (let k = 1; k <= 3; k++) { g.beginPath(); g.arc(cx, cy, k * 8.4, Math.PI, 0); g.stroke(); }
    }
  };
  const norens = [
    (w, h) => { cloth('#1d2f55', w, h); crest(w * 0.5, h * 0.48, 62, '#ece4d0', 0); },
    (w, h) => { cloth('#8f2316', w, h); htext('茶', w * 0.5, h * 0.52, 150, '#f6e6c4'); },
    (w, h) => { cloth('#e6dcc3', w, h); htext('酒', w * 0.5, h * 0.52, 160, '#20305a'); },
    (w, h) => { cloth('#3a2a4e', w, h); htext('藤乃屋', w * 0.5, h * 0.5, 100, '#efe2c4'); crest(w * 0.5, 36, 20, '#efe2c4', 2); },
    (w, h) => { cloth('#a5521c', w, h); seigaiha(w, h, '#f3dcae'); crest(w * 0.5, h * 0.32, 40, '#fbeccc', 1); },
    (w, h) => { cloth('#2f4a36', w, h); htext('団子', w * 0.5, h * 0.52, 130, '#f2e7c6'); },
    (w, h) => { cloth('#20263a', w, h); htext('旅 籠', w * 0.5, h * 0.52, 130, '#f0dfae'); },
    (w, h) => { cloth('#d9cfb6', w, h); htext('そ ば', w * 0.5, h * 0.52, 130, '#8a2418'); },
  ];
  norens.forEach((fn, i) => {
    const x = (i % 4) * 512, y = 896 + Math.floor(i / 4) * 256;
    inRect(x, y, 512, 256, fn);
    reg(`nor${i}`, x, y, 512, 256, 3);
  });

  // ---------- nobori banners, 8 x (128 x 512) at y 1408 ----------
  const banners = [
    ['#c22c18', '#fff1d0', '春祭り'], ['#eee4cc', '#b02416', '甘酒'], ['#1e3560', '#f0e8d4', '桜まつり'], ['#eee4cc', '#1e3560', '団子'],
    ['#2f5a3a', '#f4ead0', '抹茶'], ['#d8861e', '#2a1206', '大売出し'], ['#6b2244', '#f7e2d8', '花見酒'], ['#eee4cc', '#111', '天下一'],
  ];
  banners.forEach(([bg, ink, text], i) => {
    const x = i * 128, y = 1408;
    inRect(x, y, 128, 512, (w, h) => {
      cloth(bg, w, h);
      g.fillStyle = ink; g.fillRect(8, 10, w - 16, 7); g.fillRect(8, h - 17, w - 16, 7);
      vtext(text, w / 2, h * 0.52, Math.min(92, (h * 0.8) / [...text].length), ink);
    });
    reg(`ban${i}`, x, y, 128, 512, 3);
  });

  // ---------- awnings, felt, crests ----------
  const stripes = (name, x, y, a, b) => {
    inRect(x, y, 256, 256, (w, h) => { for (let i = 0; i < 8; i++) { g.save(); g.translate((i * w) / 8, 0); cloth(i % 2 ? a : b, w / 8 + 1, h); g.restore(); } });
    reg(name, x, y, 256, 256, 3);
  };
  stripes('awnRed', 1024, 1408, '#a82a1a', '#e8dcc0');
  stripes('awnBlue', 1280, 1408, '#1f3660', '#e4dcc6');
  stripes('awnGreen', 1536, 1408, '#35583a', '#dfd4b4');
  stripes('awnBrown', 1792, 1408, '#6a3a1c', '#d9b77e');
  inRect(1024, 1664, 256, 256, (w, h) => { cloth('#b01d18', w, h); });
  reg('felt', 1024, 1664, 256, 256, 6);
  inRect(1280, 1664, 256, 256, (w, h) => {
    cloth('#e8ddc4', w, h); g.fillStyle = '#b62c1c';
    for (let i = 0; i < 4; i++) g.fillRect((i * w) / 4, 0, w / 8, h);
  });
  reg('kouhaku', 1280, 1664, 256, 256, 3); // red and white festival curtain
  // namako kabe: dark square tiles set on the diagonal with raised white joints
  inRect(1536, 1664, 256, 256, (w, h) => {
    g.fillStyle = '#2b2d33'; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 1500; i++) { g.fillStyle = `rgba(${R() < 0.5 ? '0,0,0' : '160,165,180'},0.12)`; g.fillRect(R() * w, R() * h, 4, 4); }
    g.strokeStyle = '#e9e2d2'; g.lineWidth = 17; g.lineCap = 'butt';
    for (let k = -2; k <= 4; k++) { g.beginPath(); g.moveTo((k * w) / 2, 0); g.lineTo((k * w) / 2 + w, h); g.stroke(); g.beginPath(); g.moveTo((k * w) / 2, h); g.lineTo((k * w) / 2 + w, 0); g.stroke(); }
    g.strokeStyle = 'rgba(0,0,0,0.3)'; g.lineWidth = 3;
    for (let k = -2; k <= 4; k++) { g.beginPath(); g.moveTo((k * w) / 2 + 10, 0); g.lineTo((k * w) / 2 + w + 10, h); g.stroke(); }
  });
  reg('namako', 1536, 1664, 256, 256, 0);
  inRect(1792, 1664, 256, 256, (w, h) => { g.fillStyle = '#e7e0d0'; g.fillRect(0, 0, w, h); crest(w / 2, h / 2, 92, '#22222a', 0); });
  reg('crest', 1792, 1664, 256, 256, 3);

  // ---------- sake barrel wrap (komodaru), 4 x (256 x 128) at y 1920 ----------
  [['鶴亀', '#f1e7cf', '#111'], ['月桂', '#f1e7cf', '#a01c10'], ['櫻正', '#c22c18', '#fbeccc'], ['松風', '#dfc58a', '#1b2b4a']].forEach(([text, bg, ink], i) => {
    const x = i * 256, y = 1920;
    inRect(x, y, 256, 128, (w, h) => {
      cloth(bg, w, h);
      g.strokeStyle = 'rgba(90,60,20,0.5)'; g.lineWidth = 2; for (let k = 0; k < 40; k++) { g.beginPath(); g.moveTo(0, R() * h); g.lineTo(w, R() * h); g.stroke(); }
      g.fillStyle = '#7a4c1c'; g.fillRect(0, 4, w, 11); g.fillRect(0, h - 15, w, 11);
      htext(text, w / 2, h / 2, 74, ink);
    });
    reg(`taru${i}`, x, y, 256, 128, 2);
  });

  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 8;

  const glowPatch = (material, key) => {
    material.onBeforeCompile = (shader) => {
      shader.fragmentShader = shader.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance *= vColor.rgb;');
    };
    material.customProgramCacheKey = () => key;
    return material;
  };
  const make = (name, opts) => {
    const m = new THREE.MeshStandardMaterial({ map: texture, vertexColors: true, roughness: 0.9, metalness: 0, ...opts });
    m.name = name;
    return m;
  };
  // windows and interiors: light comes out of them
  const glow = glowPatch(make('city-glow', { color: new THREE.Color(0.22, 0.2, 0.18), emissive: 0xffffff, emissiveMap: texture, emissiveIntensity: 0.92 }), 'city-glow');
  // paper lanterns: stirred a little by the wind
  const lantern = glowPatch(make('city-lantern', { color: new THREE.Color(0.5, 0.45, 0.4), emissive: 0xffffff, emissiveMap: texture, emissiveIntensity: 1.05 }), 'city-lantern');
  kit.wind.patch(lantern);
  // cloth: noren, banners, awnings
  const cloth_ = make('city-cloth', { side: THREE.DoubleSide, envMapIntensity: 0.8 });
  kit.wind.patch(cloth_);
  kit.translucent(cloth_, 0.5);
  // printed, unlit surfaces
  const print = make('city-print', { roughness: 0.82 });
  // surfaces inside lit shops: a little warm light of their own, as if the lamps reached them
  const lit = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.8, metalness: 0, emissive: 0xff9a4a, emissiveIntensity: 0.85 });
  lit.name = 'city-lit';
  glowPatch(lit, 'city-lit');

  return { uv, texture, glow, lantern, cloth: cloth_, print, lit };
}
