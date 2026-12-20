// Check that the fingers stay on the board through a hard turn. usage: node tools/turncheck.mjs <url> [out.png]
import { createRequire } from 'node:module';
const require = createRequire(process.env.PW_DIR + '/');
const { chromium } = require('playwright-core');
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await (await browser.newContext({ viewport: { width: 844, height: 390 }, deviceScaleFactor: 1 })).newPage();
await page.goto(process.argv[2]);
await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
const rows = await page.evaluate(() => {
  const fb = window.__fb, T = fb.THREE; fb.state.paused = true;
  const out = [];
  const tipErr = (name) => {
    // distance from the solved last finger bone's pad to where it was asked to be
    const s = fb.hand.solved[name], t = fb.hand.targets[name];
    const b3 = fb.hand.bones[name + '3']; b3.updateWorldMatrix(true, false);
    const dip = new T.Vector3().setFromMatrixPosition(b3.matrixWorld);
    return { stretch: +(s.stretch * 1000).toFixed(1), toTarget: +(dip.distanceTo(t.point) * 1000).toFixed(1), pip: Math.round(s.pipFlex * 57.3), mcp: Math.round(s.mcpFlex * 57.3) };
  };
  const run = (label, throttle, steer, secs) => {
    fb.skater.input.throttle = throttle; fb.skater.input.steer = steer;
    for (let i = 0; i < secs * 120; i++) fb.step(1 / 120);
    out.push({ label, head: Math.round(fb.skater.heading * 57.3), index: tipErr('index'), middle: tipErr('middle') });
  };
  run('straight', 1, 0, 1);
  run('turning 0.5s', 1, 1, 0.5);
  run('turning 1.5s', 1, 1, 1.0);
  run('straight again', 1, 0, 0.6);
  run('other way', 1, -1, 1.0);
  fb.draw();
  return out;
});
for (const r of rows) console.log(JSON.stringify(r));
if (process.argv[3]) await page.screenshot({ path: process.argv[3] });
await browser.close();
