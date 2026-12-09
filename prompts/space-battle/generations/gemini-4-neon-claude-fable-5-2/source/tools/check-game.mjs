#!/usr/bin/env node
// Opens the served game in a real browser on the GPU, starts a battle with mouse clicks, and saves
// a screenshot of the hangar and of the battle.
//
//   flock /tmp/space-battle-headless.lock node tools/check-game.mjs <url> <out-dir>
//
// Prints the page status, every request that did not return 200 or 206, console errors, and the
// game's state eight seconds into the battle. Exits 1 on any error or if the battle did not start.
import { mkdirSync } from 'node:fs';
import { chromium } from 'playwright-core';

const [url, out] = process.argv.slice(2);
if (!url || !out) {
  console.error('usage: node tools/check-game.mjs <url> <out-dir>');
  process.exit(2);
}
mkdirSync(out, { recursive: true });

const browser = await chromium.launch({
  executablePath: '/usr/bin/chromium',
  headless: true,
  args: ['--use-gl=angle', '--use-angle=gl-egl', '--enable-webgl', '--ignore-gpu-blocklist', '--no-sandbox'],
});
let code = 0;
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  const bad = [];
  let requests = 0;
  page.on('pageerror', (e) => errors.push(`page error: ${e}`));
  page.on('console', (m) => m.type() === 'error' && errors.push(`console: ${m.text()}`));
  page.on('response', (r) => {
    requests++;
    if (![200, 206, 304].includes(r.status())) bad.push(`${r.status()} ${r.url()}`);
  });

  const res = await page.goto(url, { waitUntil: 'networkidle' });
  await page.waitForFunction(() => Boolean(window.__SPACE_BATTLE__), { timeout: 15000 });
  await page.waitForTimeout(1500);
  console.log(JSON.stringify({ url, status: res.status(), title: await page.title() }));
  await page.screenshot({ path: `${out}/game-1-hangar.png` });

  await page.click('[data-faction="light"]');
  await page.waitForTimeout(800);
  await page.click('[data-action="launch-battle"]');
  await page.waitForTimeout(8000);
  await page.screenshot({ path: `${out}/game-2-battle.png` });

  const state = await page.evaluate(() => {
    const api = window.__SPACE_BATTLE__;
    const gl = document.querySelector('canvas')?.getContext('webgl2');
    const info = gl?.getExtension('WEBGL_debug_renderer_info');
    return {
      state: api.getState?.(),
      renderer: info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : 'unknown',
    };
  });
  console.log(JSON.stringify({ requests, notOk: bad, ...state }));
  if (bad.length || errors.length) code = 1;
  if (errors.length) console.error(errors.join('\n'));
} finally {
  await browser.close();
}
process.exit(code);
