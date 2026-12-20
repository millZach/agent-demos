// One frozen moment under several settings, side by side. usage: node tools/lensab.mjs <base-url> <out.jpg> <variant> <x:z:deg:secs> <crop x,y,w,h in css pixels or -> <settings.json> [extra-query]
//   settings.json: a list of scripts to run in the page, one picture each, e.g. ["", "__fb.post.uniforms.uSharpen.value = 0"]
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [base, out, v, spot, crop, file, extra = ''] = process.argv.slice(2);
const list = JSON.parse(fs.readFileSync(file)), [x, z, hd, secs = 0.3] = spot.split(':').map(Number);
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const ctx = await browser.newContext({ viewport: { width: 844, height: 390 }, deviceScaleFactor: Number(process.env.DPR || 2), hasTouch: true, isMobile: true });
const page = await ctx.newPage(), logs = [], tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'lensab-'));
page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') logs.push(m.text().slice(0, 700)); });
page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
await page.goto(`${base}?variant=${v}${extra ? '&' + extra : ''}`);
await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
await page.addStyleTag({ content: '#load,#hint,#variants{display:none!important}' });
await page.evaluate(({ x, z, hd, secs }) => {
  const fb = window.__fb, k = fb.skater; fb.state.paused = true;
  window.__fxU = {}; fb.scene.userData.lens.air.children.forEach((m) => { for (const [n, u] of Object.entries(m.material.uniforms)) window.__fxU[n] ??= u; });
  k.respawn({ x, z, heading: hd * Math.PI / 180 }); k.events.length = 0; fb.rider.ready = false; fb.rig.snap();
  for (let i = 0; i < 60; i++) fb.step(1 / 120);
  k.input.throttle = 1; for (let i = 0; i < secs * 120; i++) fb.step(1 / 120);
}, { x, z, hd, secs });
const clip = crop === '-' ? undefined : (([a, b, w, h]) => ({ x: a, y: b, width: w, height: h }))(crop.split(',').map(Number));
for (const [i, js] of list.entries()) {
  if (js) await page.evaluate(js);
  await page.evaluate(() => window.__fb.draw());
  await page.screenshot({ path: path.join(tmp, `t_${i}.png`), clip });
}
const cols = list.length > 1 ? 2 : 1;
execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', path.join(tmp, 't_%d.png'), '-vf', `tile=${cols}x${Math.ceil(list.length / cols)}:padding=6:color=white`, '-frames:v', '1', '-q:v', '2', out]);
console.log('wrote', out, 'logs', JSON.stringify(logs));
await browser.close(); fs.rmSync(tmp, { recursive: true, force: true });
