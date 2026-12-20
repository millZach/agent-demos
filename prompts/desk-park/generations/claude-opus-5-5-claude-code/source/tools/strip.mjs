// A strip of frames through one line of lines.json, to judge motion. usage: node tools/strip.mjs <url> <line-name> <out.jpg> <from-secs> <to-secs> [frames=8] [near]
// near: an angle in radians from the board's heading (-2.2 is behind and to the side the arm is not on); the camera goes close there. Needs ffmpeg for the sheet.
import { createRequire } from 'node:module';
import { readFile, mkdtemp, rm } from 'node:fs/promises';
import { execFileSync } from 'node:child_process';
import os from 'node:os'; import path from 'node:path';
const require = createRequire(process.env.PW_DIR + '/');
const { chromium } = require('playwright-core');
const [url, name, out, t0, t1, frames = 8, near = ''] = process.argv.slice(2);
const ln = JSON.parse(await readFile(new URL(process.env.LINES || './lines.json', import.meta.url), 'utf8')).find((l) => l.name === name);
if (!ln) { console.log('no such line'); process.exit(1); }
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await (await browser.newContext({ viewport: { width: 640, height: 360 }, deviceScaleFactor: 1.5 })).newPage();
page.on('pageerror', (e) => console.log('pageerror: ' + e.message));
await page.goto(url);
await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
await page.waitForTimeout(900);
await page.addStyleTag({ content: '#hint,#variants,.zone span{display:none!important}' });
const dir = await mkdtemp(path.join(os.tmpdir(), 'strip-'));
const N = +frames, times = Array.from({ length: N }, (_, i) => +t0 + (i * (t1 - t0)) / (N - 1));
await page.evaluate((ln) => {
  const fb = window.__fb, k = fb.skater;
  fb.state.paused = true; k.respawn({ x: ln.start[0], z: ln.start[1], heading: ln.start[2] * Math.PI / 180 });
  fb.rider.ready = false; fb.rig.snap();
  window.__line = { ph: 0, i: 0, t: 0 };
}, ln);
for (let n = 0; n < N; n++) {
  await page.evaluate(({ ln, until, near }) => {
    const fb = window.__fb, k = fb.skater, L = window.__line;
    while (L.t < until && L.ph < ln.phases.length) {
      const ph = ln.phases[L.ph], i = L.i;
      k.input.throttle = ph.throttle ?? 1; k.input.steer = ph.steer ?? 0; k.input.lean = ph.lean ?? 0; k.input.crouch = ph.hold ? 1 : 0;
      if (i === 0 && ph.pop) { k.input.pop = true; k.input.popPower = ph.pop; }
      if (i === 0 && ph.flick) { k.input.pop = true; k.input.popPower = ph.flick === 'tre' ? 1 : 0.8; }
      if (i < 24 && ph.flick) k.input.flick = ph.flick;
      fb.step(1 / 120); L.t += 1 / 120;
      if (++L.i >= ph.secs * 120) { L.ph++; L.i = 0; }
    }
    if (near) { const p = fb.board.root.position, h = k.heading + 2.2; fb.camera.position.set(p.x - Math.sin(h) * 0.19, p.y + 0.075, p.z - Math.cos(h) * 0.19); fb.camera.lookAt(p.x, p.y + 0.02, p.z); }
    fb.draw();
  }, { ln, until: times[n], near });
  await page.screenshot({ path: path.join(dir, `f${String(n).padStart(2, '0')}.png`) });
}
await browser.close();
execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', path.join(dir, 'f%02d.png'), '-vf', `scale=640:-1,tile=${Math.min(4, N)}x${Math.ceil(N / 4)}`, '-frames:v', '1', '-q:v', '3', out]);
await rm(dir, { recursive: true });
console.log('wrote', out);
