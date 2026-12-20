// When does a sideways thumb give a boardslide, and what happens when it comes too late? The push starts this many seconds before (-) or after the board lands on the curb, for each thumb habit.
// tap: pushed for 0.25 s and back to the middle. hold: kept over until the end. right: pushed, then used for balance as a decent player would.
// usage: node tools/boardwindow.mjs <url>
import { createRequire } from 'node:module';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const b = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: 844, height: 390 } }); p.on('pageerror', (e) => console.log('pageerror', e.message));
await p.goto(process.argv[2]); await p.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
console.log(await p.evaluate(() => {
  const fb = window.__fb, k = fb.skater, I = k.input, big = k.terrain.spawn.x > 0.7, lines = []; fb.state.paused = true;
  const run = (offset, habit, side, x0) => {
    k.respawn({ x: (big ? 0.30 : -0.12) + x0, z: big ? 0.455 : 0.375, heading: Math.PI / 2 }); k.manual = null; Object.assign(I, { throttle: 1, crouch: 1, steer: 0, lean: 0 });
    let land = null, t = 0, style = '', fell = false, missed = false; const was = k._event; k._event = function (type, d) { if (type === 'bail') fell = true; was.call(this, type, d); };
    // the landing time with no push, then the same again with it
    if (run.at === undefined || run.x !== x0) { for (let n = 0; n < 480 && !k.rail; n++) fb.step(1 / 120), t += 1 / 120; run.at = t; run.x = x0; k._event = was; return run(offset, habit, side, x0); }
    let off = null;
    for (let n = 0; n < 5 * 120; n++) {
      const u = t - (run.at + offset); I.steer = u < 0 ? 0 : habit === 'hold' ? side : u < 0.25 ? side : habit === 'right' && k.rail ? Math.max(-1, Math.min(1, k.rail.bal * 1.6)) : 0;
      fb.step(1 / 120); t += 1 / 120; if (k.rail) { land ??= t; style = k.rail.style; } else if (land !== null) { off = t; break; }
    }
    k._event = was; return { style: land === null ? 'missed' : style, fell };
  };
  for (const habit of ['tap', 'hold', 'right']) for (const o of [-0.3, -0.2, -0.1, -0.05, 0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6]) {
    const c = { board: 0, fifty: 0, missed: 0, fell: 0, n: 0 }; for (const side of [1, -1]) for (const x0 of [0, 0.01, 0.02, 0.03, 0.04]) { const r = run(o, habit, side, x0); c.n++; c[r.style] = (c[r.style] ?? 0) + 1; if (r.fell) c.fell++; }
    lines.push(`${habit.padEnd(5)} ${(o >= 0 ? '+' : '') + o.toFixed(2)} s: boardslide ${c.board}/${c.n}, 50-50 ${c.fifty}, missed the curb ${c.missed}, fell off ${c.fell}`);
  }
  return lines.join('\n');
})); await b.close();
