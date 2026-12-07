// sprites_boss.js — JENSEN HUANG and COLETTE KRESS caricatures, GPU, jacket, earnings report, mystery bosses.
(function (G) {
  'use strict';
  const M = { JKT: 0, TEE: 1, SKIN: 2, HAIR: 3, JEANS: 4, SHOE: 5, TEETH: 6, MOUTH: 7, EYEW: 8, PUPIL: 9, ZIP: 10, OL: 11, BROW: 12,
    SUIT: 13, BLOUSE: 14, HAIR2: 15, PAPER: 16, INK: 17, LIP: 18, GOLD: 19, GREEN: 20, JKTA: 21, COLL: 22, TEEA: 23, JEANS2: 24, HAND: 25,
    HA: 26, HB: 27, HC: 28, HD: 29, HE: 30, HBASE: 31, SUITA: 32, SUIT2: 33, LAP: 34, PUMP: 35, H2A: 36, H2B: 37, H2C: 38, H2D: 39, H2BASE: 40 };
  const R = [];
  R[M.JKT] = ['#050508', '#0e0e15', '#1a1a26', '#2a2a3a', '#46465f', '#8486ac'];
  R[M.TEE] = ['#07070a', '#111116', '#1b1b23', '#272731'];
  R[M.SKIN] = ['#5a3022', '#9a5a3c', '#cf8c64', '#e8ae88', '#f8d2b2'];
  R[M.HAIR] = ['#22222c', '#44444f', '#6c6c7c', '#9898aa', '#c4c4d2', '#ececf6'];
  R[M.JEANS] = ['#0b0d16', '#161a2a', '#232942', '#343d5c', '#4a5578'];
  R[M.SHOE] = ['#050507', '#121218', '#262632', '#55556a'];
  R[M.TEETH] = ['#cfc6bc', '#ffffff'];
  R[M.MOUTH] = ['#2a0a10', '#5e1820', '#9a3038'];
  R[M.EYEW] = ['#d8d4e0', '#ffffff'];
  R[M.PUPIL] = ['#1a1010', '#3a2a20'];
  R[M.ZIP] = ['#5a5c70', '#a6aabf', '#eef0ff'];
  R[M.OL] = ['#060409', '#16101a'];
  R[M.BROW] = ['#2a2a32', '#4a4a56'];
  R[M.SUIT] = ['#0a0f22', '#16203e', '#22305e', '#344a88', '#5a74b8'];
  R[M.BLOUSE] = ['#9aa0b8', '#d6dae8', '#f6f7fc'];
  R[M.HAIR2] = ['#5a3c1e', '#8c6436', '#bc9258', '#ddb87c', '#f2dca6', '#fff2d0'];
  R[M.PAPER] = ['#9c9886', '#d6d2bc', '#f4f0de', '#ffffff'];
  R[M.INK] = ['#141018', '#2a2030'];
  R[M.LIP] = ['#6a2030', '#b04858', '#d87080'];
  R[M.GOLD] = ['#6a4a10', '#c08a20', '#ffd060'];
  R[M.GREEN] = ['#1e3a00', '#3f7400', '#76b900', '#b4f040'];
  R[M.PUMP] = ['#06070e', '#121630', '#242c52', '#5a6aa0'];
  for (const k of ['JKTA', 'COLL']) R[M[k]] = R[M.JKT];
  R[M.TEEA] = R[M.TEE]; R[M.JEANS2] = R[M.JEANS]; R[M.HAND] = R[M.SKIN];
  for (const k of ['HA', 'HB', 'HC', 'HD', 'HE', 'HBASE']) R[M[k]] = R[M.HAIR];
  for (const k of ['SUITA', 'SUIT2', 'LAP']) R[M[k]] = R[M.SUIT];
  for (const k of ['H2A', 'H2B', 'H2C', 'H2D', 'H2BASE']) R[M[k]] = R[M.HAIR2];
  G.BOSS_RAMPS = R;
  G.BOSS_MAT = M;

  // canvas: figures are drawn in "source" coordinates (feet at y=172) and shifted down by OY for headroom
  const JW = 160, JH = 192, CX = 80, OY = 16, SFEET = 172, FEET = SFEET + OY;
  G.JENSEN_DIM = { W: JW, H: JH, CX: CX, FEET: FEET };

  const POSES = {
    idle0: { lean: 0, bob: 0, armF: [-38, 82, -50, 72], armB: [36, 84, 30, 104], face: 'grin', handF: 'open' },
    idle1: { lean: 0, bob: 1, armF: [-38, 83, -50, 74], armB: [36, 85, 30, 105], face: 'grin', handF: 'open' },
    windup: { lean: 5, bob: 2, armF: [-34, 80, -42, 92], armB: [44, 50, 40, 26], face: 'grin2', handF: 'fist' },
    throw: { lean: -6, bob: 1, armF: [-34, 88, -30, 106], armB: [-18, 66, -56, 62], face: 'grin2', handF: 'open' },
    hurt: { lean: 7, bob: 2, armF: [-42, 70, -54, 58], armB: [42, 70, 54, 56], face: 'wince', handF: 'open' },
    calm: { lean: 0, bob: 0, armF: [-34, 86, -34, 108], armB: [34, 86, 32, 108], face: 'smile', handF: 'fist' },
    shrug: { lean: 0, bob: 0, armF: [-40, 76, -50, 62], armB: [40, 76, 50, 62], face: 'smile', handF: 'open' },
  };
  // [kx,ky,fx,fy] relative to hips. Wide planted stance, knees a touch bent.
  const STAND_LEGS = [[-17, 26, -24, 52], [17, 26, 24, 52]];
  const WALK_LEGS = [
    [[-12, 25, -22, 52], [10, 26, 16, 52]],
    [[-4, 26, -6, 52], [8, 21, 14, 44]],
    [[10, 26, 16, 52], [-12, 25, -22, 52]],
    [[8, 21, 14, 44], [-4, 26, -6, 52]],
  ];

  function legsDraw(p, hipX, hipY, legs, mats, shoeMat, faceRight, thick) {
    legs.forEach((L, i) => {
      const side = i === 0 ? -1 : 1;
      const hx = hipX + side * 12, kx = hipX + L[0], ky = hipY + L[1], fx = hipX + L[2], fy = SFEET - 6 + (L[3] - 52);
      const mat = mats[i];
      p.capsule(hx, hipY + 1, kx, ky, thick[0], mat, 2, thick[1]);
      p.capsule(kx, ky, fx, fy - 4, thick[1], mat, 2, thick[2]);
      const a = faceRight ? 0.8 : 1.9, b = faceRight ? 1.9 : 0.8, sl = 7;
      p.poly([[fx - sl * a, fy - 7], [fx + sl * b, fy - 7], [fx + sl * b + 2, fy + 1], [fx + sl * b + 1, fy + 4], [fx - sl * a - 2, fy + 4], [fx - sl * a - 3, fy]], shoeMat, 2);
    });
  }

  // swept-back silver hair built from layered clumps (each its own material so they shade apart)
  function hairJensen(p, hx, hy) {
    const clump = (p0, p1, p2, r0, r1, bulge, mat) => {
      for (let k = 0; k <= 40; k++) {
        const u = k / 40, X = (1 - u) * (1 - u) * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0], Y = (1 - u) * (1 - u) * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1];
        const r = r0 + (r1 - r0) * u + bulge * Math.sin(Math.PI * u);
        p.ellipse(hx + X, hy + Y, r, r, mat, 3);
      }
    };
    // scalp base (dark, shows between clumps)
    p.poly([[hx - 16, hy - 17], [hx - 8, hy - 26], [hx + 6, hy - 31], [hx + 19, hy - 25], [hx + 23, hy - 6], [hx + 19, hy + 8], [hx + 14, hy - 4], [hx + 6, hy - 14], [hx - 4, hy - 18]], M.HBASE, 1);
    clump([4, -20], [27, -22], [22, 8], 8.5, 3.5, 2.5, M.HA);      // back mass to the nape
    clump([-8, -26], [15, -34], [27, -12], 7.5, 3.5, 1.5, M.HB);   // crown
    clump([-15, -24], [1, -36], [23, -27], 6.5, 3, 1.5, M.HC);  // volume on top
    clump([-18, -19], [-19, -30], [5, -33], 5, 2.5, 1.5, M.HD);  // front quiff off the hairline
    clump([1, -17], [15, -22], [23, -3], 4.5, 2, 1, M.HE);     // side, swept back over the ear
  }
  function hairJensenDetail(p, hx, hy) {
    // per-clump light: top-left edges brighter, a strand line along each clump
    const mats = [M.HA, M.HB, M.HC, M.HD, M.HE];
    for (let y = Math.floor(hy - 52); y < hy + 14; y++) for (let x = Math.floor(hx - 26); x < hx + 32; x++) {
      const m = p.getM(x, y); if (mats.indexOf(m) < 0) continue;
      const lit = -(x - hx) * 0.3 - (y - hy) * 0.6;
      let t = p.getT(x, y);
      if (lit < 4 && t > 2) t--;
      if (lit > 26 && t >= 3) t++;
      p.setT(x, y, Math.min(5, t));
    }
    const strand = (p0, p1, p2, t) => {
      for (let k = 0; k <= 60; k++) {
        const u = k / 60, X = (1 - u) * (1 - u) * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0], Y = (1 - u) * (1 - u) * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1];
        const xi = Math.round(hx + X), yi = Math.round(hy + Y);
        if (mats.indexOf(p.getM(xi, yi)) >= 0) p.setT(xi, yi, t);
      }
    };
    strand([-6, -27], [15, -37], [26, -13], 5);
    strand([-14, -27], [1, -40], [22, -30], 5);
    strand([-17, -23], [-18, -33], [4, -36], 4);
    strand([6, -24], [24, -28], [22, 4], 4);
    strand([-10, -22], [8, -32], [24, -18], 1);
    strand([3, -19], [16, -24], [22, -2], 4);
  }

  function drawJensen(pose, opts) {
    opts = opts || {};
    const p = new G.Pix(JW, JH); p.oy = OY;
    const jacket = opts.jacket !== false;
    const bob = pose.bob || 0, lean = pose.lean || 0;
    const hipY = 122 + bob, hipX = CX;
    const sk = (x, y) => [x + lean * Math.max(0, (hipY - y)) / 70, y];
    const P = (pts) => pts.map(q => sk(hipX + q[0], q[1] + bob));
    legsDraw(p, hipX, hipY, opts.legs || STAND_LEGS, [M.JEANS, M.JEANS2], M.SHOE, !!opts.faceRight, [12, 10.5, 9.5]);
    // ---- torso ----
    if (jacket) p.poly(P([[-33, 58], [31, 58], [39, 68], [36, 124], [-38, 124], [-41, 68]]), M.JKT, 2);
    else p.poly(P([[-27, 58], [25, 58], [30, 68], [26, 122], [-28, 122], [-32, 68]]), M.TEE, 2);
    if (jacket) p.poly(P([[-15, 54], [7, 54], [4, 124], [-13, 124]]), M.TEE, 2);
    // ---- arms ----
    const arm = (A, front, open) => {
      const sx = jacket ? (front ? -32 : 30) : (front ? -28 : 26), sy = 68;
      const s = sk(hipX + sx, sy + bob), e = sk(hipX + A[0], A[1] + 4 + bob), h = sk(hipX + A[2], A[3] + 4 + bob);
      if (jacket) {
        p.capsule(s[0], s[1], e[0], e[1], 10, M.JKTA, front ? 2 : 1, 9);
        p.capsule(e[0], e[1], h[0], h[1], 9, M.JKTA, front ? 2 : 1, 7.5);
      } else {
        p.capsule(s[0], s[1], s[0] + (e[0] - s[0]) * 0.5, s[1] + (e[1] - s[1]) * 0.5, 10, M.TEEA, 2, 9);
        p.capsule(s[0] + (e[0] - s[0]) * 0.45, s[1] + (e[1] - s[1]) * 0.45, e[0], e[1], 7, M.SKIN, 2, 6.5);
        p.capsule(e[0], e[1], h[0], h[1], 6.5, M.SKIN, 2, 6);
      }
      p.ellipse(h[0], h[1] + 2, open ? 7 : 6.5, 6.5, M.HAND, open ? 3 : 2);
      if (open) p.capsule(h[0] + (front ? 4 : -4), h[1] - 2, h[0] + (front ? 6 : -6), h[1] - 7, 2, M.HAND, 3);
      return h;
    };
    const handB = arm(pose.armB, false, false);
    if (jacket) {
      p.poly(P([[-20, 50], [-9, 57], [-17, 86], [-31, 62]]), M.COLL, 2);
      p.poly(P([[3, 50], [16, 50], [25, 62], [6, 84]]), M.COLL, 2);
    }
    p.poly(P([[-11, 44], [5, 44], [6, 58], [-12, 58]]), M.SKIN, 1);
    p.poly(P([[-13, 55], [5, 55], [3, 60], [-11, 60]]), M.TEE, 3);
    const handF = arm(pose.armF, true, pose.handF === 'open');
    // ---- head ----
    const hc = sk(hipX - 4, 40 + bob), hx = hc[0], hy = hc[1];
    p.ellipse(hx + 15, hy + 4, 4.5, 6.5, M.SKIN, 2);
    p.ellipse(hx, hy, 18.5, 20, M.SKIN, 3);
    p.poly([[hx - 18, hy + 4], [hx - 15, hy + 15], [hx - 6, hy + 22], [hx + 6, hy + 21], [hx + 15, hy + 12], [hx + 17, hy + 2]], M.SKIN, 3);
    hairJensen(p, hx, hy);
    p.shade({ hl: 2, sh: 3, mats: new Set([M.JKT, M.JKTA, M.COLL, M.TEE, M.TEEA, M.JEANS, M.JEANS2, M.SHOE, M.SKIN, M.HAND]), maxT: { [M.JKT]: 3, [M.JKTA]: 3, [M.COLL]: 3, [M.SKIN]: 4 } });
    p.shade({ hl: 1, sh: 2, mats: new Set([M.HA, M.HB, M.HC, M.HD, M.HE]), maxT: { [M.HA]: 4, [M.HB]: 4, [M.HC]: 4, [M.HD]: 5, [M.HE]: 4 } });
    hairJensenDetail(p, hx, hy);
    // jeans: knee highlights + inseam shadow for weight
    p.lock = new Set([M.JEANS, M.JEANS2]);
    (opts.legs || STAND_LEGS).forEach((L, i) => {
      const kx = hipX + L[0], ky = hipY + L[1];
      p.toneLine(kx - 4, ky - 3, kx - 2, ky + 2, 4); p.toneLine(kx - 5, ky - 6, kx - 4, ky - 3, 3);
    });
    p.lock = null;
    const sheen = (cx, cy, rx, ry, t, mats) => {
      p.lock = new Set(mats);
      for (let y = Math.floor(cy - ry); y <= cy + ry; y++) for (let x = Math.floor(cx - rx); x <= cx + rx; x++) {
        const dx = (x + 0.5 - cx) / rx, dy = (y + 0.5 - cy) / ry;
        if (dx * dx + dy * dy <= 1 && p.getM(x, y) >= 0 && p.getT(x, y) < t) p.setT(x, y, t);
      }
      p.lock = null;
    };
    if (jacket) {
      const sA = sk(hipX - 30, 66 + bob); sheen(sA[0], sA[1], 7, 4, 3, [M.JKTA]);
      const sB = sk(hipX + 22, 63 + bob); sheen(sB[0], sB[1], 6, 3, 3, [M.JKT]);
      const sC = sk(hipX - 26, 96 + bob); sheen(sC[0], sC[1], 2, 12, 3, [M.JKT]);
      const sD = sk(hipX + 24, 100 + bob); sheen(sD[0], sD[1], 2.5, 10, 3, [M.JKT]);
      for (const A of [pose.armF, pose.armB]) {
        const front = A === pose.armF;
        const s = sk(hipX + (front ? -32 : 30), 68 + bob), e = sk(hipX + A[0], A[1] + 4 + bob);
        for (let u = 0.15; u < 0.75; u += 0.04) { const qx = s[0] + (e[0] - s[0]) * u - 4, qy = s[1] + (e[1] - s[1]) * u - 4; sheen(qx, qy, 1.4, 1.4, front ? 4 : 3, [M.JKTA]); }
      }
      const l1 = sk(hipX - 22, 62 + bob); sheen(l1[0], l1[1], 2, 5, 4, [M.COLL]);
    }
    // ---- face ----
    const face = pose.face || 'grin';
    const ex1 = hx - 11, ex2 = hx + 3, ey = hy - 2;
    if (face === 'wince') {
      for (const ex of [ex1, ex2]) { p.line(ex - 2, ey, ex + 3, ey + 2, M.PUPIL, 0); p.line(ex - 2, ey + 4, ex + 3, ey + 2, M.PUPIL, 0); }
    } else {
      for (const ex of [ex1, ex2]) {
        p.rect(ex - 2, ey, 7, 5, M.EYEW, 1);
        p.rect(ex - 2, ey + 1, 3, 4, M.PUPIL, 0);
        p.set(ex - 1, ey + 1, M.EYEW, 1);
        p.rect(ex - 2, ey + 4, 7, 1, M.SKIN, 2);
        p.rect(ex - 3, ey - 1, 9, 1, M.SKIN, 1);
      }
    }
    const browUp = face === 'grin2' ? 2 : face === 'wince' ? -1 : 1;
    p.poly([[ex1 - 4, ey - 4 - browUp], [ex1 + 5, ey - 6 - browUp], [ex1 + 5, ey - 3 - browUp], [ex1 - 4, ey - 1 - browUp]], M.BROW, 0);
    p.poly([[ex2 - 2, ey - 6 - browUp], [ex2 + 7, ey - 5 - browUp], [ex2 + 7, ey - 2 - browUp], [ex2 - 2, ey - 3 - browUp]], M.BROW, 0);
    p.lock = new Set([M.SKIN]);
    p.toneLine(hx - 6, ey + 4, hx - 7, ey + 9, 2);
    p.toneLine(hx - 8, ey + 10, hx - 3, ey + 10, 1);
    p.lock = null;
    const my = hy + 13;
    if (face === 'grin' || face === 'grin2') {
      const big = face === 'grin2' ? 2 : 0;
      p.poly([[hx - 17, my - 2], [hx + 7, my - 2], [hx + 4, my + 4 + big], [hx - 5, my + 8 + big], [hx - 13, my + 5 + big]], M.MOUTH, 1);
      p.rect(hx - 15, my - 2, 21, 3, M.TEETH, 1);
      for (let x = hx - 12; x < hx + 5; x += 4) p.set(x, my, M.TEETH, 0);
      p.poly([[hx - 11, my + 5 + big], [hx - 1, my + 5 + big], [hx - 4, my + 7 + big], [hx - 9, my + 7 + big]], M.MOUTH, 2);
      p.lock = new Set([M.SKIN]);
      p.toneLine(hx - 19, my - 6, hx - 18, my + 1, 1);
      p.toneLine(hx + 8, my - 6, hx + 9, my + 1, 1);
      p.toneLine(hx - 17, my - 5, hx - 14, my - 5, 4);
      p.toneLine(hx + 4, my - 5, hx + 6, my - 5, 4);
      p.lock = null;
    } else if (face === 'smile') {
      p.line(hx - 14, my - 1, hx - 10, my + 2, M.MOUTH, 0);
      p.line(hx - 10, my + 2, hx + 1, my + 2, M.MOUTH, 0);
      p.line(hx + 1, my + 2, hx + 4, my - 1, M.MOUTH, 0);
    } else if (face === 'wince') {
      p.ellipse(hx - 4, my + 2, 4.5, 4.5, M.MOUTH, 0);
      p.rect(hx - 7, my - 2, 7, 1, M.TEETH, 1);
    }
    if (jacket) {
      for (let y = 72 + bob; y < 122 + bob; y++) {
        const xl = sk(hipX - 15 + (y - 54) * 2 / 68, y)[0], xr = sk(hipX + 7 - (y - 54) * 3 / 68, y)[0];
        if (p.getM(Math.round(xl) - 1, y) === M.JKT) p.set(Math.round(xl) - 1, y, M.ZIP, (y % 3 === 0) ? 2 : 1);
        if (p.getM(Math.round(xr), y) === M.JKT) p.set(Math.round(xr), y, M.ZIP, (y % 3 === 0) ? 2 : 1);
      }
      const a = P([[-33, 98], [-22, 94]]), b = P([[17, 94], [28, 98]]);
      p.line(a[0][0], a[0][1], a[1][0], a[1][1], M.ZIP, 1);
      p.line(b[0][0], b[0][1], b[1][0], b[1][1], M.ZIP, 1);
      const hm = P([[-38, 119], [36, 119]]);
      p.lock = new Set([M.JKT]); p.toneLine(hm[0][0], hm[0][1], hm[1][0], hm[1][1], 1); p.lock = null;
    }
    p.outline(M.OL, 0, false);
    p.cleanup();
    return { pix: p, handB: [handB[0] - CX, handB[1] - SFEET], handF: [handF[0] - CX, handF[1] - SFEET] };
  }

  // ---------- COLETTE KRESS: sharp navy suit, shoulder-length hair, holds the giant report ----------
  function drawColette(opts) {
    opts = opts || {};
    const p = new G.Pix(JW, JH); p.oy = OY;
    const bob = opts.bob || 0, hipX = CX, hipY = 120 + bob;
    const P = (pts) => pts.map(q => [hipX + q[0], q[1] + bob]);
    legsDraw(p, hipX, hipY, opts.legs || [[-9, 26, -13, 52], [9, 26, 13, 52]], [M.SUIT, M.SUIT2], M.PUMP, false, [9, 7.5, 6]);
    // tailored jacket: broad sharp shoulders, nipped waist, hem at the hip
    p.poly(P([[-29, 58], [27, 58], [33, 64], [26, 96], [29, 126], [-31, 126], [-28, 96], [-35, 64]]), M.SUIT, 2);
    // blouse V
    p.poly(P([[-12, 54], [4, 54], [-4, 82]]), M.BLOUSE, 2);
    // notched lapels
    p.poly(P([[-15, 52], [-5, 58], [-4, 84], [-19, 66], [-14, 64], [-22, 60]]), M.LAP, 3);
    p.poly(P([[1, 52], [12, 58], [16, 62], [8, 66], [-2, 84], [-2, 58]]), M.LAP, 3);
    // arms reaching forward to hold the report at chest height
    const arm = (sx, ex, ey, hx2, hy2, mat, tone) => {
      p.capsule(hipX + sx, 66 + bob, hipX + ex, ey + bob, 8, mat, tone, 7);
      p.capsule(hipX + ex, ey + bob, hipX + hx2, hy2 + bob, 7, mat, tone, 6);
      p.rect(hipX + hx2 - 5, hy2 + bob - 2, 9, 4, M.BLOUSE, 2); // cuff
      p.ellipse(hipX + hx2, hy2 + 4 + bob, 5.5, 5.5, M.HAND, 3);
    };
    arm(26, 34, 92, opts.reportOff ? 30 : 22, opts.reportOff ? 110 : 88, M.SUITA, 1);
    // neck + head
    p.poly(P([[-9, 44], [3, 44], [4, 56], [-10, 56]]), M.SKIN, 2);
    const hx = hipX - 4, hy = 36 + bob;
    // hair back layer (shoulder length, behind the face)
    p.poly([[hx - 19, hy - 8], [hx - 14, hy - 20], [hx, hy - 25], [hx + 14, hy - 21], [hx + 22, hy - 8], [hx + 24, hy + 10], [hx + 26, hy + 24], [hx + 18, hy + 26], [hx - 20, hy + 26], [hx - 23, hy + 12]], M.H2BASE, 1);
    p.ellipse(hx + 13, hy + 3, 4, 6, M.SKIN, 2);
    p.ellipse(hx, hy, 16, 18.5, M.SKIN, 3);
    p.poly([[hx - 16, hy + 3], [hx - 12, hy + 14], [hx - 4, hy + 20], [hx + 5, hy + 19], [hx + 13, hy + 10], [hx + 15, hy + 2]], M.SKIN, 3);
    // front hair layers: side part, fringe swept toward the back, curtains framing the face to the shoulders
    p.poly([[hx - 18, hy - 6], [hx - 12, hy - 20], [hx + 2, hy - 25], [hx + 16, hy - 20], [hx + 22, hy - 6], [hx + 12, hy - 14], [hx - 2, hy - 15], [hx - 12, hy - 8]], M.H2A, 3);
    p.poly([[hx - 18, hy - 7], [hx - 13, hy - 9], [hx - 15, hy + 6], [hx - 17, hy + 18], [hx - 13, hy + 26], [hx - 22, hy + 26], [hx - 22, hy + 10]], M.H2B, 3);
    p.poly([[hx + 14, hy - 12], [hx + 22, hy - 6], [hx + 25, hy + 10], [hx + 27, hy + 25], [hx + 17, hy + 26], [hx + 19, hy + 12], [hx + 15, hy]], M.H2C, 2);
    p.poly([[hx - 8, hy - 21], [hx + 6, hy - 25], [hx + 18, hy - 18], [hx + 8, hy - 16]], M.H2D, 4);
    p.shade({ hl: 2, sh: 2, mats: new Set([M.SUIT, M.SUITA, M.SUIT2, M.LAP, M.BLOUSE, M.SKIN, M.HAND, M.PUMP]), maxT: { [M.SUIT]: 3, [M.SUITA]: 3, [M.LAP]: 4, [M.SKIN]: 4 } });
    p.shade({ hl: 1, sh: 2, mats: new Set([M.H2A, M.H2B, M.H2C, M.H2D, M.H2BASE]) });
    // hair strands
    p.lock = new Set([M.H2A, M.H2B, M.H2C, M.H2D]);
    p.toneLine(hx - 12, hy - 17, hx + 14, hy - 19, 5); p.toneLine(hx - 15, hy - 4, hx - 18, hy + 20, 4);
    p.toneLine(hx + 20, hy - 4, hx + 23, hy + 20, 3); p.toneLine(hx - 6, hy - 22, hx + 10, hy - 22, 5);
    p.toneLine(hx - 10, hy - 13, hx + 10, hy - 16, 2);
    p.lock = null;
    // face: eyes with lashes, arched brows (poised), lipstick smile
    const ex1 = hx - 10, ex2 = hx + 3, ey = hy - 1;
    for (const ex of [ex1, ex2]) {
      p.rect(ex - 2, ey, 6, 4, M.EYEW, 1);
      p.rect(ex - 2, ey + 1, 3, 3, M.PUPIL, 1);
      p.set(ex - 1, ey + 1, M.EYEW, 1);
      p.rect(ex - 3, ey - 1, 8, 1, M.INK, 0); // lash line
      p.set(ex + 5, ey - 2, M.INK, 0);
      p.line(ex - 2, ey - 5, ex + 1, ey - 6, M.H2BASE, 1); p.line(ex + 1, ey - 6, ex + 5, ey - 5, M.H2BASE, 1);
    }
    p.lock = new Set([M.SKIN]);
    p.toneLine(hx - 6, ey + 5, hx - 7, ey + 9, 2); p.toneLine(hx - 8, ey + 10, hx - 4, ey + 10, 1);
    p.toneLine(hx - 15, hy + 7, hx - 13, hy + 7, 4); // cheek
    p.lock = null;
    const my = hy + 12;
    p.poly([[hx - 12, my], [hx + 1, my], [hx - 1, my + 3], [hx - 9, my + 3]], M.LIP, 1);
    p.rect(hx - 11, my, 11, 1, M.LIP, 0);
    // earring (gold)
    p.rect(hx + 13, hy + 9, 2, 2, M.GOLD, 2);
    // suit button + pocket line
    p.rect(hipX - 5, 100 + bob, 2, 2, M.GOLD, 1);
    p.lock = new Set([M.SUIT]); p.toneLine(hipX + 10, 108 + bob, hipX + 22, 108 + bob, 1); p.lock = null;
    // near arm (drawn last, in front of the body; the report goes in front of the hands)
    arm(-30, -36, 92, opts.reportOff ? -32 : -40, opts.reportOff ? 110 : 88, M.SUITA, 2);
    p.outline(M.OL, 0, false);
    p.cleanup();
    return p;
  }

  // the giant earnings report (drawn in front of Colette's hands)
  function buildReport() {
    const W = 120, H = 80, c = G.makeCanvas(W, H), ctx = c.getContext('2d');
    const p = new G.Pix(W, H);
    p.rect(2, 2, W - 4, H - 4, M.PAPER, 2);
    p.rect(W - 6, 4, 3, H - 6, M.PAPER, 0); // page stack edge
    p.rect(2, H - 5, W - 6, 2, M.PAPER, 0);
    p.rect(2, 2, W - 4, 7, M.GREEN, 2);       // green header band (colour only)
    for (let x = 8; x < W - 8; x += 8) p.rect(x, 0, 3, 5, M.ZIP, 1); // binder rings
    p.shade({ hl: 1, sh: 1, mats: new Set([M.PAPER]) });
    p.outline(M.OL, 0);
    ctx.drawImage(p.toCanvas(R), 0, 0);
    const ink = { font: 'b', fill: ['#141c3a', '#1a2a5a'], outline: null };
    G.drawText(ctx, 'Q3', W / 2 - 2, 13, ink, 'c');
    G.drawText(ctx, 'EARNINGS:', W / 2 - 2, 32, ink, 'c');
    G.drawText(ctx, 'NOV 17', W / 2 - 2, 52, { font: 'b', fill: ['#2a5a00', '#3f7400'], outline: null }, 'c');
    // underline + bar chart doodle
    ctx.fillStyle = '#76b900'; ctx.fillRect(28, 69, 62, 2);
    return c;
  }

  // the leather jacket alone (for the drop). state: 'fall0','fall1','heap'
  function drawJacket(state) {
    const p = new G.Pix(90, 70);
    if (state === 'heap') {
      p.poly([[6, 66], [12, 54], [26, 48], [44, 46], [62, 49], [78, 56], [85, 66]], M.JKT, 2);
      p.poly([[30, 52], [44, 48], [52, 54], [40, 58]], M.JKT, 3);
      p.capsule(14, 64, 34, 60, 4, M.JKT, 1);
      p.capsule(58, 60, 80, 64, 4, M.JKT, 1);
    } else {
      const sw = state === 'fall1' ? 4 : 0;
      p.poly([[16 - sw, 10], [72 + sw, 10], [78 + sw, 20], [72 + sw, 60], [18 - sw, 60], [12 - sw, 20]], M.JKT, 2);
      p.capsule(14 - sw, 16, 6 - sw * 2, 50 + sw, 7, M.JKT, 1, 6);
      p.capsule(76 + sw, 16, 84 + sw * 2, 50 + sw, 7, M.JKT, 1, 6);
      p.poly([[30, 8], [58, 8], [48, 30], [40, 30]], M.JKT, 0);
      p.poly([[26, 6], [36, 8], [40, 32], [30, 20]], M.JKT, 3);
      p.poly([[52, 8], [62, 6], [58, 20], [48, 32]], M.JKT, 3);
    }
    p.shade({ hl: 2, sh: 2, maxT: { [M.JKT]: 3 } });
    p.lock = new Set([M.JKT]);
    if (state === 'heap') { p.toneLine(18, 54, 30, 50, 5); p.toneLine(56, 50, 70, 54, 4); p.toneLine(40, 60, 60, 60, 1); }
    else { p.toneLine(20, 14, 30, 12, 5); p.toneLine(62, 12, 70, 14, 4); p.toneLine(16, 24, 16, 52, 4); p.toneLine(44, 34, 44, 58, 1);
      for (let y = 32; y < 58; y += 3) { p.set(42, y, M.ZIP, 1); p.set(47, y, M.ZIP, 1); } }
    p.lock = null;
    p.outline(M.OL, 0);
    p.cleanup();
    return p;
  }

  function drawGPU(a) {
    const S = 40, p = new G.Pix(S, S), c = S / 2;
    const rot = (x, y) => [c + x * Math.cos(a) - y * Math.sin(a), c + x * Math.sin(a) + y * Math.cos(a)];
    const poly = (pts, m, t) => p.poly(pts.map(q => rot(q[0], q[1])), m, t);
    poly([[-16, -6], [16, -6], [16, 6], [-16, 6]], M.JKT, 2);
    poly([[-16, 6], [14, 6], [14, 8], [-16, 8]], M.GREEN, 1);
    poly([[-8, 8], [6, 8], [6, 9.5], [-8, 9.5]], M.GOLD, 2);
    poly([[16, -7], [18, -7], [18, 8], [16, 8]], M.ZIP, 1);
    poly([[-16, -6], [16, -6], [16, -4.5], [-16, -4.5]], M.GREEN, 2);
    for (const fx of [-7.5, 6.5]) {
      const f = rot(fx, 0.5);
      p.ellipse(f[0], f[1], 5.2, 5.2, M.TEE, 0);
      p.ellipse(f[0], f[1], 3.8, 3.8, M.JKT, 3);
      p.ellipse(f[0], f[1], 1.3, 1.3, M.GREEN, 2);
    }
    p.shade({ hl: 1, sh: 1, mats: new Set([M.JKT]), maxT: { [M.JKT]: 4 } });
    p.outline(M.OL, 0);
    return p;
  }

  // generic mystery boss silhouettes for the end card (no real person)
  function drawMystery(kind) {
    const W = 90, H = 130, p = new G.Pix(W, H), cx = 45;
    // shoulders/torso
    if (kind === 0) p.poly([[cx - 34, H], [cx - 32, 64], [cx - 18, 54], [cx + 18, 54], [cx + 32, 64], [cx + 34, H]], 0, 1);
    if (kind === 1) p.poly([[cx - 30, H], [cx - 28, 66], [cx - 14, 56], [cx + 14, 56], [cx + 28, 66], [cx + 30, H]], 0, 1);
    if (kind === 2) p.poly([[cx - 38, H], [cx - 36, 62], [cx - 20, 52], [cx + 20, 52], [cx + 36, 62], [cx + 38, H]], 0, 1);
    p.rect(cx - 7, 42, 14, 16, 0, 1);
    p.ellipse(cx, 32, 15, 18, 0, 1);
    if (kind === 0) p.poly([[cx - 16, 26], [cx - 12, 12], [cx + 2, 9], [cx + 14, 14], [cx + 17, 26], [cx + 8, 18], [cx - 8, 18]], 0, 1);
    if (kind === 1) { p.ellipse(cx, 24, 17, 14, 0, 1); }
    if (kind === 2) p.poly([[cx - 17, 30], [cx - 18, 14], [cx - 6, 6], [cx + 10, 8], [cx + 19, 18], [cx + 18, 34], [cx + 12, 20], [cx - 10, 20]], 0, 1);
    p.outline(1, 0);
    return p;
  }

  G.jensenPix = function (poseName, opts) { return drawJensen(POSES[poseName], opts || {}).pix; };
  G.buildBossSprites = function () {
    const out = { J: {}, C: {}, jacket: {}, gpu: [], mystery: [] };
    const RH = R.map(r => r && r.map((c, i) => r[Math.min(r.length - 1, i + 1)]));
    const mk = (pix) => { const fx = pix.flipX(); return { L: pix.toCanvas(R), R: fx.toCanvas(R), FL: pix.toCanvas(R, [255, 255, 255]), FR: fx.toCanvas(R, [255, 255, 255]), HL: pix.toCanvas(RH), HR: fx.toCanvas(RH) }; };
    for (const k in POSES) {
      const r = drawJensen(POSES[k], {});
      out.J[k] = Object.assign(mk(r.pix), { handB: r.handB, handF: r.handF });
    }
    out.J.tee = mk(drawJensen(POSES.calm, { jacket: false }).pix);
    out.J.teeShrug = mk(drawJensen(POSES.shrug, { jacket: false }).pix);
    out.J.teeWave = mk(drawJensen({ lean: 0, bob: 0, armF: [-40, 64, -46, 40], armB: [34, 86, 32, 108], face: 'grin', handF: 'open' }, { jacket: false }).pix);
    WALK_LEGS.forEach((L, i) => {
      const sw = i < 2 ? 1 : -1;
      const pose = { lean: 0, bob: i % 2 ? -1 : 0, armF: [-30 + 4 * sw, 86, -26 + 8 * sw, 106], armB: [30, 86, 30 - 8 * sw, 106], face: 'grin', handF: 'fist' };
      out.J['walk' + i] = mk(drawJensen(pose, { jacket: false, legs: L }).pix);
    });
    // Colette: stand + 4 walk frames (all facing left)
    out.C.stand = mk(drawColette({}));
    const CW = [[[-10, 25, -18, 52], [8, 26, 12, 52]], [[-3, 26, -4, 52], [6, 21, 10, 45]], [[8, 26, 12, 52], [-10, 25, -18, 52]], [[6, 21, 10, 45], [-3, 26, -4, 52]]];
    CW.forEach((L, i) => { out.C['walk' + i] = mk(drawColette({ legs: L, bob: i % 2 ? -1 : 0 })); });
    out.report = buildReport();
    for (const s of ['fall0', 'fall1', 'heap']) out.jacket[s] = mk(drawJacket(s));
    for (let i = 0; i < 16; i++) out.gpu.push(mk(drawGPU(i * Math.PI / 8)));
    for (let k = 0; k < 3; k++) out.mystery.push(drawMystery(k));
    return out;
  };
})(typeof window !== 'undefined' ? window.G : global.G);
