// Replays as pictures: a scripted combo, then the replay page in each look, as one sheet of moments for each, and the page itself. One page per look, side by side in the one browser.
// usage: node tools/replayshot.mjs <url> <out-folder> [looks=A,B,C] [WxH=844x390]
import { createRequire } from 'node:module';
import { mkdirSync, writeFileSync } from 'node:fs';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [url, out, looks = 'A,B,C', size = '844x390'] = process.argv.slice(2), [w, h] = size.split('x').map(Number); mkdirSync(out, { recursive: true });
const b = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] }), logs = [];
await Promise.all(looks.split(',').map(async (look) => {
  const p = await (await b.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1 })).newPage(), name = `${out}/${look}${w < h ? '_tall' : ''}`;
  p.on('pageerror', (e) => logs.push(look + ' pageerror ' + e.message + ' ' + (e.stack || '').split('\n')[1])); p.on('console', (m) => { if (['error', 'warning'].includes(m.type())) logs.push(look + ' ' + m.text().slice(0, 300)); });
  await p.addInitScript((look) => { localStorage.setItem('fb.look', look); }, look);
  await p.goto(url); await p.waitForFunction(() => window.__ready || window.__error, null, { timeout: 90000 });
  await p.click('.go'); await p.waitForFunction(() => !__fb.menu.open);
  const info = await p.evaluate(() => {
    const fb = __fb, k = fb.skater, I = k.input; fb.state.paused = true; k.steady = true;
    k.respawn({ x: 0.5, z: 0.455, heading: Math.PI / 2 }); fb.rider.ready = false; fb.rig.snap(); let off = null, flips = 0, air = false;
    for (let t = 0; t < 14 && !fb.shelf.last; t += 1 / 120) {
      Object.assign(I, { throttle: t < 7 ? 1 : 0, steer: 0, lean: 0, crouch: flips ? 0 : 1 });
      if (k.rail) off = t; else if (off && !flips && t - off > 0.25 && !k.air) { I.pop = true; I.popPower = 0.9; I.flick = 'kickflip'; flips++; }
      fb.step(1 / 120);
    }
    const T = fb.shelf.last; return T && { ...T.done, secs: T.secs, rows: T.times.length, events: T.events.map((q) => q.t.toFixed(2) + ' ' + q.e.type + (q.e.style ? ':' + q.e.style : '') + (q.e.name ? ':' + q.e.name : '')).join(', ') };
  });
  if (look === looks.split(',')[0]) console.log(JSON.stringify(info));
  await p.evaluate(() => { __fb.state.paused = false; __fb.menu.show(); }); await p.click('.replay'); await p.waitForTimeout(900); await p.screenshot({ path: `${name}_page.png` });
  const r = await p.evaluate(({ W, H }) => {
    const fb = __fb, f = fb.film, E = f.edit; fb.state.paused = true;
    const c = document.createElement('canvas'), cols = W > H ? 4 : 8, rows = W > H ? 5 : 2, x = c.getContext('2d'), k = W > H ? 480 / W : 200 / W; c.width = cols * W * k; c.height = rows * H * k; x.font = '15px sans-serif'; x.fillStyle = '#fff';
    f.seek(0); const n = cols * rows, gap = f.secs / n; let s = 0;
    for (let i = 0; i < n; i++) { const to = (i + 0.5) * gap; while (s < to - 1e-6) { const d = Math.min(1 / 60, to - s); f.step(d, null); s += d; } fb.draw(); const X = (i % cols) * W * k, Y = Math.floor(i / cols) * H * k; x.drawImage(fb.renderer.domElement, X, Y, W * k, H * k); x.fillText(`${to.toFixed(1)}s  ${E.shots[f.shot].angle}  ${E.speedAt(f.t).toFixed(2)}x`, X + 8, Y + 18); }
    return { sheet: c.toDataURL('image/jpeg', 0.88), secs: f.secs.toFixed(2), shots: E.shots.map((q) => `${q.kind}:${q.angle} ${(E.filmAt(q.b) - E.filmAt(q.a)).toFixed(1)}s`).join(' | ') };
  }, { W: w, H: h });
  writeFileSync(`${name}_sheet.jpg`, Buffer.from(r.sheet.split(',')[1], 'base64')); console.log(look, r.secs + ' s', r.shots);
  await p.close();
}));
await b.close(); console.log('LOGS', JSON.stringify(logs));
