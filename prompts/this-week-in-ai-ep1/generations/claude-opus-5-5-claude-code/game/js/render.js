// render.js — draws a sim state to a 360x450 canvas. Integer positions only (crisp pixels).
(function (G) {
  'use strict';
  const L = G.LEVEL;
  G.buildAssets = function () {
    return { bg: G.buildBackground(), hs: G.buildHeroSprites(), bs: G.buildBossSprites(), ms: G.buildMiscSprites() };
  };
  const ST = {
    title: { font: 'b', fill: ['#ffffff', '#fff2b0', '#ffc040', '#ff7a2a'], outline: '#1a0b14', shadow: '#000000' },
    payoff: { font: 'm', fill: ['#ffffff', '#fff6d0', '#ffe08a', '#ffc040', '#ff9a2a', '#ff7a2a'], outline: '#1a0b14', shadow: '#000000' },
    logo: { font: 'x', fill: ['#ffffff', '#fff6d0', '#ffe08a', '#ffc040', '#ff9a2a', '#ff7a2a', '#e0501a'], outline: '#1a0b14', shadow: '#000000' },
    green: { font: 'b', fill: ['#ffffff', '#e8ffd0', '#b4f040', '#76b900'], outline: '#0a0d04', shadow: '#000000' },
    gold: { font: 'b', fill: ['#ffffff', '#fff0c0', '#ffd060', '#e0a020'], outline: '#140a04', shadow: '#000000' },
    white: { font: 'b', fill: ['#ffffff', '#dfe6ff'], outline: '#05060c', shadow: '#000000' },
    q: { font: 'b', fill: ['#ffffff', '#fff6c8', '#ffd23a'], outline: '#1a1004', shadow: '#000000' },
    small: { font: 's', fill: ['#c9d0ff'], outline: '#05060c' },
  };
  G.RSTYLE = ST;

  function shakeOff(s) {
    if (s.shake.t <= 0) return [0, 0];
    const k = s.shake.mag * s.shake.t / s.shake.T;
    const a = Math.sin(s.f * 2.7) * k, b = Math.cos(s.f * 3.9) * k;
    return [Math.round(a), Math.round(b)];
  }

  function drawMuzzle(ctx, x, y, f) {
    const r = f % 2 ? 4 : 5;
    ctx.fillStyle = '#2fb8ff'; ctx.fillRect(x - r, y - 1, r * 2 + 1, 3); ctx.fillRect(x - 1, y - r, 3, r * 2 + 1);
    ctx.fillStyle = '#ffffff'; ctx.fillRect(x - 2, y - 2, 5, 5); ctx.fillRect(x - r + 1, y, r * 2 - 1, 1); ctx.fillRect(x, y - r + 1, 1, r * 2 - 1);
  }

  function dither(ctx, x, y, rad, col, amt) {
    ctx.fillStyle = col; const R = Math.ceil(rad);
    for (let j = -R; j <= R; j++) for (let i = -R; i <= R; i++) {
      if (i * i + j * j > rad * rad) continue;
      const X = x + i, Y = y + j;
      if ((G.BAYER[Y & 3][X & 3] + 0.5) / 16 < amt) ctx.fillRect(X, Y, 1, 1);
    }
  }

  G.render = function (ctx, s, A) {
    const [sx, sy] = shakeOff(s);
    const camX = Math.round(s.cam.x), f = Math.max(0, s.f);
    const X = (wx) => Math.round(wx) - camX + sx, Y = (wy) => Math.round(wy) + sy;
    const o = { shakeX: sx, shakeY: sy };
    if (s.phase === 'end' && s.phaseT > 14) { drawEndCard(ctx, s, A); return; }
    // loom: the giant boss silhouette behind the skyline during the intro, then it sinks away
    const loomY = 66 + Math.max(0, s.f - 96) * 1.5;
    if (loomY < 330) o.loom = { x: 52, y: loomY };
    G.drawBackground(ctx, A.bg, s.cam.x, f, o);
    G.drawWorldBack(ctx, A.bg, s.cam.x, f, o);
    G.drawRacks(ctx, A.bg, s.cam.x, f, o);
    G.drawFloor(ctx, A.bg, s.cam.x, f, o);
    // gate shutter
    if (s.gate) {
      const gx = X(L.AX - 8), bot = Math.round(-40 + (L.GROUND + 40) * Math.min(1, s.gateY)) + sy;
      for (let y = -10; y < bot; y++) {
        ctx.fillStyle = (y & 7) === 0 ? '#0a0b18' : (y & 7) < 3 ? '#4a5280' : '#2c3258';
        ctx.fillRect(gx, y, 16, 1);
      }
      ctx.fillStyle = '#0a0b18'; ctx.fillRect(gx - 1, -10, 1, bot + 10); ctx.fillRect(gx + 16, -10, 1, bot + 10);
      ctx.fillStyle = (f >> 4) & 1 ? '#76b900' : '#2f5a00'; ctx.fillRect(gx + 5, bot - 8, 6, 3);
    }
    // debris on the deck (behind actors)
    drawDebris(ctx, s, A, X, Y, true);
    // boss
    const D = G.JENSEN_DIM;
    if (s.boss) {
      const B = s.boss, spr = A.bs.J[B.pose] || A.bs.J.idle0, right = B.face > 0;
      const img = B.big > 0 ? (right ? spr.FR : spr.FL) : B.fl > 0 ? (right ? spr.HR : spr.HL) : (right ? spr.R : spr.L);
      const ax = right ? D.W - 1 - D.CX : D.CX;
      ctx.drawImage(img, X(B.x) - ax, Y(B.y) - D.FEET);
      if (B.st === 'windup') { const g = A.bs.gpu[(Math.floor(B.t / 4)) % 2 ? 1 : 0]; ctx.drawImage(g.L, X(B.x + 47) - 20, Y(B.y - 140) - 20); }
    }
    // jacket
    if (s.jacket) {
      const j = s.jacket, k = j.st === 'heap' ? 'heap' : ((j.t >> 3) & 1 ? 'fall1' : 'fall0');
      ctx.drawImage(A.bs.jacket[k].L, X(j.x) - 45, Y(j.y) - 35);
    }
    if (s.col) {
      const c = s.col, spr = A.bs.C[c.pose] || A.bs.C.stand;
      ctx.drawImage(spr.L, X(c.x) - D.CX, Y(c.y) - D.FEET);
      // the giant report, held at chest height, hands gripping its edges
      const rx = X(c.x) - 72, ry = Y(c.y) - 110 + ((c.st === 'walk' && (c.t >> 3) & 1) ? 1 : 0);
      ctx.drawImage(A.bs.report, rx, ry);
      for (const hx of [rx - 2, rx + 117]) { ctx.fillStyle = '#0b0812'; ctx.fillRect(hx - 1, ry + 33, 7, 10); ctx.fillStyle = '#e8ae88'; ctx.fillRect(hx, ry + 34, 5, 8); ctx.fillStyle = '#cf8c64'; ctx.fillRect(hx, ry + 40, 5, 2); }
    }
    // GPUs
    for (const g of s.gpus) { const i = ((Math.round(g.ang / (Math.PI / 8)) % 16) + 16) % 16; ctx.drawImage(A.bs.gpu[i].L, X(g.x) - 20, Y(g.y) - 20); }
    // drones
    for (const d of s.drones) { const spr = A.ms.drone[d.ck + d.price + d.rf]; ctx.drawImage(d.fl > 0 ? spr.f : spr.c, X(d.x), Y(d.y)); }
    // hero
    const h = s.hero, HS = A.hs;
    const blink = h.hurtT > 0 && s.mode === 'play' && ((s.f >> 2) & 1);
    if (!blink) {
      const spr = HS[h.pose + h.aim] || HS.stand0, right = h.face > 0;
      const ax = right ? HS.CX : HS.W - 1 - HS.CX;
      ctx.drawImage(h.hurtT > 80 ? (right ? spr.FR : spr.FL) : (right ? spr.R : spr.L), X(h.x) - ax, Y(h.y) - HS.FEET);
      if (h.muzzleT > 0) { const m = G.heroMuzzle(h.pose, h.aim); drawMuzzle(ctx, X(h.x + m[0] * h.face), Y(h.y + m[1]), h.muzzleT); }
    }
    // bolts with a short glow trail
    for (const b of s.bolts) {
      ctx.fillStyle = '#1a7fa8';
      ctx.fillRect(X(b.x - b.vx * 1.6) - 1, Y(b.y - b.vy * 1.6) - 1, 2, 2);
      ctx.fillStyle = '#3ad8ff';
      ctx.fillRect(X(b.x - b.vx * 0.9) - 1, Y(b.y - b.vy * 0.9) - 1, 3, 3);
      const img = A.ms.bolt[b.deg] || A.ms.bolt[0];
      ctx.drawImage(img, X(b.x) - 14, Y(b.y) - 14);
    }
    drawDebris(ctx, s, A, X, Y, false);
    // particles
    for (const p of s.parts) {
      const px = X(p.x), py = Y(p.y), u = p.life / p.max;
      if (p.k === 'spark') {
        const cols = [['#ffffff', '#ffe08a', '#ff9a3a'], ['#ffffff', '#bfefff', '#3ad8ff'], ['#ffffff', '#d8ff9a', '#76b900']][p.col];
        ctx.fillStyle = u > 0.6 ? cols[0] : u > 0.3 ? cols[1] : cols[2];
        const sz = u > 0.5 ? 2 : 1; ctx.fillRect(px, py, sz, sz);
      } else if (p.k === 'dust') dither(ctx, px, py, 2 + (1 - u) * 3, '#5a5f8e', u * 0.9);
      else if (p.k === 'smoke') dither(ctx, px, py, 3 + (1 - u) * 5, u > 0.5 ? '#3a3d5e' : '#2a2c48', u);
      else if (p.k === 'pop') G.drawText(ctx, 'X2', px, py, ST.q, 'c');
    }
    drawHUD(ctx, s, A, X, Y);
    if (s.phase === 'end') drawWipe(ctx, s.phaseT);
  };

  function drawDebris(ctx, s, A, X, Y, resting) {
    for (const d of s.deb) {
      if (!!d.rest !== resting) continue;
      const x = X(d.x), y = Y(d.y);
      if (d.k === 'casing') { ctx.fillStyle = '#5a3a10'; ctx.fillRect(x - 1, y - 2, 3, 2); ctx.fillStyle = '#ffd060'; ctx.fillRect(x - 1, y - 2, 2, 1); }
      else if (d.k === 'chip') ctx.drawImage(A.ms.chips[d.j], x - 2, y - 3);
      else if (d.k === 'shard') ctx.drawImage(A.ms.shards[d.ck][d.j], x - 6, y - 8);
      else if (d.k === 'rotor') { ctx.fillStyle = '#0b0812'; ctx.fillRect(x - 7, y - 4, 15, 4); ctx.fillStyle = '#c8d0f0'; ctx.fillRect(x - 6, y - 3, 13, 2); }
      else if (d.k === 'pcb') { ctx.fillStyle = '#0b0812'; ctx.fillRect(x - 5, y - 5, 11, 5); ctx.fillStyle = '#3f7400'; ctx.fillRect(x - 4, y - 4, 9, 3); ctx.fillStyle = '#ffd060'; ctx.fillRect(x - 3, y - 2, 5, 1); }
    }
  }

  function drawHUD(ctx, s, A, X, Y) {
    const f = s.f;
    // intro title
    if (f < 140) {
      const y = f < 118 ? 16 : 16 - (f - 118) * 5;
      G.drawText(ctx, 'THIS WEEK', 180, y, ST.logo, 'c');
      G.drawText(ctx, 'IN AI', 152, y + 36, ST.logo, 'c');
      // EP 1 badge
      const bx = 226, by = y + 40;
      ctx.fillStyle = '#0a0b18'; ctx.fillRect(bx - 2, by - 2, 62, 26);
      ctx.fillStyle = '#ff7a2a'; ctx.fillRect(bx, by, 58, 22);
      ctx.fillStyle = '#ffc040'; ctx.fillRect(bx, by, 58, 2);
      ctx.fillStyle = '#b84a10'; ctx.fillRect(bx, by + 20, 58, 2);
      G.drawText(ctx, 'EP 1', bx + 29, by + 4, { font: 'b', fill: ['#ffffff', '#fff2d0'], outline: '#5a1a04', shadow: null }, 'c');
    }
    // boss bar
    const bar = s.bar;
    if (bar.show) {
      let style = G.HUD_STYLE.NAME, barCol = null, flash = false;
      if (bar.mode === 'resigned') { style = G.HUD_STYLE.RED; flash = ((bar.flashT >> 3) & 1) === 1; barCol = ['#4a4a5a', '#8a8aa0', '#b0b0c8', '#e0e0f0']; }
      if (s.phase === 'interim' || s.phase === 'end') { style = ST.gold; barCol = ['#7a4a00', '#e0a020', '#ffd060', '#fff0b0']; }
      G.drawBossBar(ctx, bar.lines, bar.frac, bar.trail, { style, barCol, flash });
    }
    // boss title card
    if (s.title) {
      const t = s.title.t, open = Math.min(1, t / 8) * (t > 112 ? Math.max(0, 1 - (t - 112) / 10) : 1);
      const hh = Math.round(22 * open), cy = 196;
      if (hh > 0) {
        ctx.fillStyle = '#05080a'; ctx.fillRect(0, cy - hh, 360, hh * 2);
        ctx.fillStyle = '#76b900'; ctx.fillRect(0, cy - hh, 360, 1); ctx.fillRect(0, cy + hh - 1, 360, 1);
        ctx.fillStyle = '#2f5a00'; ctx.fillRect(0, cy - hh + 2, 360, 1); ctx.fillRect(0, cy + hh - 3, 360, 1);
        if (open >= 1) {
          G.drawText(ctx, 'BOSS: JENSEN HUANG', 180, cy - 7, ST.green, 'c');
          // chevrons
          for (let i = 0; i < 4; i++) { const x = ((t * 2 + i * 12) % 48); ctx.fillStyle = '#76b900'; ctx.fillRect(4 + x, cy - 2, 3, 4); ctx.fillRect(353 - x, cy - 2, 3, 4); }
        }
      }
    }
    // hero's "?" during the resignation
    if (s.phase === 'resign' && s.phaseT > 24) {
      const h = s.hero, bob = Math.round(Math.sin(s.phaseT * 0.15) * 2);
      G.drawText(ctx, '?', X(h.x) + 2, Y(h.y) - 92 + bob, ST.q, 'c');
    }
    // TO BE CONTINUED
    if (s.tbc) {
      const y = Math.round(s.tbc.y);
      ctx.fillStyle = '#05060c'; ctx.fillRect(0, y - 6, 360, 26);
      ctx.fillStyle = '#ffd060'; ctx.fillRect(0, y - 6, 360, 1); ctx.fillRect(0, y + 19, 360, 1);
      G.drawText(ctx, 'TO BE CONTINUED', 180, y, ST.title, 'c');
    }
    // hero HP (playable only)
    if (s.mode === 'play' && s.phase !== 'end') {
      for (let i = 0; i < 5; i++) { ctx.fillStyle = '#05060c'; ctx.fillRect(8 + i * 9, 432, 8, 8); ctx.fillStyle = i < s.hero.hp ? '#ff8a3a' : '#2a2c48'; ctx.fillRect(9 + i * 9, 433, 6, 6); }
    }
  }

  function drawWipe(ctx, t) {
    // pixel blinds closing (0..14), the end card opens behind them (render switches at 14)
    const k = Math.min(1, t / 14);
    ctx.fillStyle = '#05060c';
    for (let x = 0; x < 360; x += 24) ctx.fillRect(x, 0, Math.ceil(24 * k), 450);
  }

  function drawEndCard(ctx, s, A) {
    const t = s.phaseT - 14, f = s.f;
    ctx.drawImage(A.bg.skyNoMoon, 0, 0);
    ctx.drawImage(A.bg.far, -Math.floor(L.AX * A.bg.f.far), 0);
    ctx.drawImage(A.bg.mid, -Math.floor(L.AX * A.bg.f.mid), 0);
    ctx.drawImage(A.bg.stage, -24, 0);
    ctx.fillStyle = 'rgba(4,6,12,0.6)'; ctx.fillRect(0, 0, 360, 450);
    G.drawFloor(ctx, A.bg, L.AX - 24, f, {});
    const xs = [76, 180, 284], cols = ['#3ad8ff', '#ffd23a', '#ff4fa3'];
    // spotlights first (faint, narrow, soft dithered edges), then the silhouettes on top
    xs.forEach((x, i) => {
      if (t <= 6 + i * 8) return;
      const fadeIn = Math.min(1, (t - 6 - i * 8) / 10);
      ctx.fillStyle = cols[i]; ctx.globalAlpha = 0.28;
      for (let y = 172; y < L.GROUND; y++) {
        const w = 5 + (y - 172) * 0.13;
        for (let xx = Math.floor(x - w); xx <= Math.ceil(x + w); xx++) {
          const r = Math.abs(xx + 0.5 - x) / w; if (r > 1) continue;
          const amt = 0.5 * (1 - r * r) * fadeIn * (0.55 + 0.45 * (y - 172) / (L.GROUND - 172)) * Math.min(1, (y - 172) / 60);
          if ((G.BAYER[y & 3][xx & 3] + 0.5) / 16 < amt) ctx.fillRect(xx, y, 1, 1);
        }
      }
      // soft pool of light on the deck
      for (let yy = -3; yy <= 3; yy++) for (let xx = -30; xx <= 30; xx++) {
        const r = Math.sqrt((xx / 30) ** 2 + (yy / 3.5) ** 2); if (r > 1) continue;
        const X = x + xx, Y = L.GROUND - 2 + yy;
        if ((G.BAYER[Y & 3][X & 3] + 0.5) / 16 < 0.6 * (1 - r) * fadeIn) ctx.fillRect(X, Y, 1, 1);
      }
      ctx.globalAlpha = 1;
    });
    xs.forEach((x, i) => {
      if (t <= 6 + i * 8) return;
      const m = A.bs.mystery[i];
      if (!m.c) m.c = m.toCanvas([['#06070e'], [cols[i]]]);
      ctx.drawImage(m.c, x - 45, L.GROUND - 128);
      const bob = Math.round(Math.sin((t + i * 10) * 0.12) * 2);
      G.drawText(ctx, '?', x, L.GROUND - 102 + bob, ST.q, 'c');
    });
    if (t > 2) {
      G.drawText(ctx, "NEXT WEEK'S BOSS?", 180, 104, ST.payoff, 'c');
      G.drawText(ctx, 'THIS WEEK IN AI', 180, 138, ST.small, 'c');
    }
    if (s.mode === 'play' && t > 120 && ((f >> 5) & 1)) G.drawText(ctx, 'PRESS FIRE TO PLAY AGAIN', 180, 432, ST.small, 'c');
  }

})(typeof window !== 'undefined' ? window.G : global.G);
