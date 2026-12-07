// sprites_misc.js — price-tag drones, cursor bolts, chips, casings, debris shards.
(function (G) {
  'use strict';
  const GOO = { b: ['#0f2a66', '#1f56c4', '#4285f4', '#8ab4ff', '#d4e4ff'], r: ['#5a1210', '#a8261c', '#ea4335', '#ff8a7a', '#ffd4cc'],
    y: ['#6a4a00', '#c08a00', '#fbbc05', '#ffe070', '#fff6c8'], g: ['#0c3a1a', '#1d7a36', '#34a853', '#7ad68e', '#d0f4d8'] };
  G.GOO = GOO;
  const M = { BODY: 0, OL: 1, ROT: 2, HOLE: 3, METAL: 4, GLOW: 5 };
  // drone sizes (sim uses these for hitboxes)
  G.DRONE_DIM = { 2: { W: 60, H: 42, tw: 52, th: 26 }, 4: { W: 54, H: 40, tw: 46, th: 24 } };

  function drawDrone(ck, price, rf) {
    const D = G.DRONE_DIM[price], W = D.W, H = D.H, p = new G.Pix(W, H);
    const tw = D.tw, th = D.th, x0 = W - tw - 2, y0 = 11;
    p.poly([[x0, y0 + th / 2], [x0 + 8, y0], [x0 + tw, y0], [x0 + tw, y0 + th], [x0 + 8, y0 + th]], M.BODY, 2);
    p.shade({ hl: 1, sh: 2 });
    p.ellipse(x0 + 6, y0 + th / 2, 2.2, 2.2, M.HOLE, 0);
    const mx = x0 + tw / 2 + 3;
    p.rect(mx - 1, y0 - 5, 3, 5, M.METAL, 1);
    const bw = [21, 12, 3][rf];
    p.rect(mx - bw, y0 - 8, bw * 2 + 1, 3, M.ROT, rf === 1 ? 0 : 1);
    p.rect(mx - 3, y0 - 9, 7, 2, M.METAL, 2);
    p.rect(x0 + tw - 12, y0 + th, 8, 3, M.METAL, 1);
    p.outline(M.OL, 0);
    p.rect(x0 + tw - 11, y0 + th + 3, 6, 2, M.GLOW, rf === 2 ? 1 : 2);
    return { p: p, tx: x0 + 8 + (tw - 8) / 2, ty: y0 + Math.floor((th - 14) / 2), W: W, H: H };
  }
  const RAMPS_D = (ck) => { const r = []; r[M.BODY] = GOO[ck]; r[M.OL] = ['#0b0812']; r[M.ROT] = ['#8890b8', '#c8d0f0']; r[M.HOLE] = ['#0b0812']; r[M.METAL] = ['#2a2f48', '#5a6288', '#9aa4d0']; r[M.GLOW] = ['#ff8a2a', '#ffd23a', '#fff6c8']; return r; };

  // classic mouse pointer (canonical: tip at top, straight left edge, tail down-right)
  const CUR = [[0, 0], [0, 16], [4, 12.3], [7, 18.8], [10, 17.6], [7.2, 11.4], [12.4, 11.4]];
  // rotate so the canonical "up" (the straight edge) points along the travel direction: stays a tilted pointer
  function cursorPix(angDeg, glow) {
    const S = 28, p = new G.Pix(S, S), c = S / 2;
    const a = (angDeg + 90) * Math.PI / 180;
    // pivot around a point near the tip so the tip leads
    const px = 3, py = 8;
    const pts = CUR.map(([x, y]) => { const X = x - px, Y = y - py; return [c + X * Math.cos(a) - Y * Math.sin(a), c + X * Math.sin(a) + Y * Math.cos(a)]; });
    p.poly(pts, 0, 1); p.outline(1, 0); if (glow) p.outline(2, 0);
    return p;
  }

  G.buildMiscSprites = function () {
    const out = { drone: {}, bolt: {}, chips: [], shards: {} };
    for (const ck of ['b', 'r', 'y', 'g']) for (const price of [2, 4]) for (let rf = 0; rf < 3; rf++) {
      const d = drawDrone(ck, price, rf);
      const mk = (flash) => {
        const c = d.p.toCanvas(RAMPS_D(ck), flash), ctx = c.getContext('2d');
        if (!flash) G.drawText(ctx, '$' + price, d.tx, d.ty, { font: 'b', fill: ck === 'y' ? ['#3a2400'] : ['#ffffff'], outline: null, shadow: ck === 'y' ? GOO[ck][3] : GOO[ck][0] }, 'c');
        return c;
      };
      out.drone[ck + price + rf] = { c: mk(null), f: mk([255, 255, 255]), W: d.W, H: d.H };
    }
    const R3 = [['#ffffff', '#ffffff'], ['#0b0812'], ['#2fb8ff']];
    for (const deg of [0, -45, -90, 180, -135, 45, 135, 90]) out.bolt[deg] = cursorPix(deg, true).toCanvas(R3);
    // chips (tiny dies)
    for (const [a, b] of [['#0a0a10', '#76b900'], ['#16161e', '#b0b8d0'], ['#0a0a10', '#ffd060'], ['#1a3a00', '#76b900']]) {
      const c = G.makeCanvas(4, 3), x = c.getContext('2d');
      x.fillStyle = a; x.fillRect(0, 0, 4, 3); x.fillStyle = b; x.fillRect(1, 1, 2, 1);
      out.chips.push(c);
    }
    // drone debris shards per colour: 3 shapes
    for (const ck of ['b', 'r', 'y', 'g']) {
      out.shards[ck] = [[[0, 0], [7, 1], [5, 5], [0, 4]], [[0, 0], [5, 0], [6, 6], [1, 4]], [[0, 2], [8, 0], [8, 3], [2, 5]]].map(poly => {
        const p = new G.Pix(12, 9); p.ox = 2; p.oy = 2; p.poly(poly, 0, 2); p.shade({ hl: 1, sh: 1 }); p.outline(1, 0);
        return p.toCanvas([GOO[ck], ['#0b0812']]);
      });
    }
    return out;
  };
})(typeof window !== 'undefined' ? window.G : global.G);
