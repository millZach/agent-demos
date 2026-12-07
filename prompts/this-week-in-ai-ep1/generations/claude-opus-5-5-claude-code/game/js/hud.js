// hud.js — boss bar, title cards.
(function (G) {
  'use strict';
  const NAME = { font: 'b', fill: ['#ffffff', '#e8ffd0', '#b4f040', '#76b900'], outline: '#0a0d04', shadow: '#000000' };
  const NAME_ALT = { font: 'b', fill: ['#ffffff', '#fff0c0', '#ffc040', '#ff8a1a'], outline: '#140a04', shadow: '#000000' };
  const RED = { font: 'b', fill: ['#ffffff', '#ffd8d0', '#ff7a6a', '#ff3b30'], outline: '#1a0404', shadow: '#000000' };
  G.HUD_STYLE = { NAME, NAME_ALT, RED };
  // lines: array of strings; frac 0..1; trail 0..1 (>= frac); opts.flash, opts.style, opts.barCol
  G.drawBossBar = function (ctx, lines, frac, trail, opts) {
    opts = opts || {};
    const st = opts.style || NAME;
    let y = 8;
    for (const ln of lines) { G.drawText(ctx, ln, 180, y, st, 'c'); y += 17; }
    const bx = 28, bw = 304, by = y + 2, bh = 12;
    // frame
    ctx.fillStyle = '#05060c'; ctx.fillRect(bx - 3, by - 3, bw + 6, bh + 6);
    ctx.fillStyle = opts.flash ? '#ffffff' : '#5a6290'; ctx.fillRect(bx - 2, by - 2, bw + 4, 1); ctx.fillRect(bx - 2, by + bh + 1, bw + 4, 1);
    ctx.fillRect(bx - 2, by - 2, 1, bh + 4); ctx.fillRect(bx + bw + 1, by - 2, 1, bh + 4);
    ctx.fillStyle = '#141626'; ctx.fillRect(bx, by, bw, bh);
    const col = opts.barCol || ['#2f5a00', '#76b900', '#b4f040', '#e8ffb0'];
    const fw = Math.round(bw * Math.max(0, frac)), tw = Math.round(bw * Math.max(0, trail || 0));
    if (tw > fw) { ctx.fillStyle = '#ff5a4a'; ctx.fillRect(bx + fw, by, tw - fw, bh); ctx.fillStyle = '#ffb0a0'; ctx.fillRect(bx + fw, by, tw - fw, 2); }
    if (fw > 0) {
      ctx.fillStyle = col[1]; ctx.fillRect(bx, by, fw, bh);
      ctx.fillStyle = col[2]; ctx.fillRect(bx, by + 2, fw, 3);
      ctx.fillStyle = col[3]; ctx.fillRect(bx, by + 2, fw, 1);
      ctx.fillStyle = col[0]; ctx.fillRect(bx, by + bh - 3, fw, 3);
    }
    // segment ticks
    ctx.fillStyle = '#05060c';
    for (let x = bx + 19; x < bx + bw; x += 19) ctx.fillRect(x, by, 1, bh);
    return by + bh + 3;
  };
})(typeof window !== 'undefined' ? window.G : global.G);
