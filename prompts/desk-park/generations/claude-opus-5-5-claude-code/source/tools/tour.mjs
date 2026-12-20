// Put the board at named spots and take a picture of each (look check only). usage: node tools/tour.mjs <url> <out-prefix> [w h]
import { createRequire } from 'node:module';
const require = createRequire(process.env.PW_DIR + '/');
const { chromium } = require('playwright-core');
const [url, prefix, w = '1100', h = '508'] = process.argv.slice(2);
const SPOTS = {
  spawn: [0.74, 0.14, 90], laptop: [0.17, 0.135, 90], rail: [0.36, 0.317, 90], ramp: [-0.2, 0.155, 90],
  books: [-0.44, 0.175, 90], pipe: [-0.6, 0.13, 90], back: [0.3, -0.16, 250], facing_player: [0.0, 0.3, 0],
};
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await (await browser.newContext({ viewport: { width: +w, height: +h }, deviceScaleFactor: 1 })).newPage();
const logs = [];
page.on('console', (m) => { if (m.type() === 'error') logs.push(m.text()); });
page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
await page.goto(url);
await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
await page.waitForTimeout(900);
await page.evaluate(() => { for (const id of ['hint', 'play']) document.getElementById(id).style.display = 'none'; });
for (const [name, [x, z, deg]] of Object.entries(SPOTS)) {
  const info = await page.evaluate(([x, z, deg]) => {
    const fb = window.__fb; fb.state.paused = true;
    fb.skater.respawn({ x, z, heading: deg * Math.PI / 180 });
    fb.rider.ready = false;
    fb.rig.yaw = fb.skater.heading - Math.PI / 2; fb.rig.pos.copy(fb.board.root.position); fb.rig.y = fb.skater.pos.y; fb.rig.camY = fb.skater.pos.y + 0.085;
    for (let i = 0; i < 90; i++) fb.step(1 / 120);
    fb.draw();
    return { y: +(fb.skater.pos.y * 1000).toFixed(1), camY: +(fb.rig.camY * 1000).toFixed(0) };
  }, [x, z, deg]);
  await page.screenshot({ path: `${prefix}_${name}.png` });
  console.log(name, JSON.stringify(info));
}
console.log('LOGS', JSON.stringify(logs));
await browser.close();
