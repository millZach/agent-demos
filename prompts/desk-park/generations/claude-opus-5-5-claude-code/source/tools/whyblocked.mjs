// Ride from a start pose with the throttle held until the board is knocked back, then print what the collision test saw.
// usage: node tools/whyblocked.mjs <url> <x> <z> <heading-deg>
import { createRequire } from 'node:module';
const require = createRequire(process.env.PW_DIR + '/');
const { chromium } = require('playwright-core');
const [url, x, z, hd] = process.argv.slice(2);
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await (await browser.newContext({ viewport: { width: 800, height: 400 } })).newPage();
await page.goto(url);
await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
const out = await page.evaluate(({ x, z, hd }) => {
  const fb = window.__fb, k = fb.skater, b = fb.board.info;
  fb.state.paused = true;
  k.respawn({ x, z, heading: hd * Math.PI / 180 });
  const mm = (v) => +(v * 1000).toFixed(1);
  for (let i = 0; i < 1200; i++) {
    const before = { x: k.pos.x, z: k.pos.z, y: k.pos.y, pitch: k.pitchT, speed: k.speed };
    k.input.throttle = 1;
    fb.step(1 / 120);
    if (k.speed < -0.01 && before.speed > 0.05) {
      const step = before.speed / 120, PROBE = 0.0025;
      const s = Math.sin(k.heading), c = Math.cos(k.heading);
      const g = k._support(before.x - s * (step + PROBE), before.z - c * (step + PROBE), k.heading);
      const ax = b.axles.truck_f[1], sp = Math.sin(before.pitch);
      const yf = before.y + ax * sp, yr = before.y - ax * sp;
      const half = b.length / 2 - 0.003, tip = b.deckBottom + b.noseTipRise;
      return {
        frame: i, x: mm(before.x), y: mm(before.y), pitchDeg: +(before.pitch * 57.3).toFixed(1), speed: before.speed.toFixed(2),
        lim: mm(Math.max(0.0024, (step + PROBE) * 1.3)),
        points: g.points.map(mm), at: [yf, yf, yr, yr, yf, yr].map(mm),
        nose: mm(g.nose), noseAt: mm(before.y + half * sp + tip), noseLim: mm(0.0005 + (step + PROBE) * 1.3),
        gy: mm(g.y), gpitch: +(g.pitch * 57.3).toFixed(1),
      };
    }
  }
  return 'never knocked back';
}, { x: +x, z: +z, hd: +hd });
console.log(JSON.stringify(out, null, 1));
await browser.close();
