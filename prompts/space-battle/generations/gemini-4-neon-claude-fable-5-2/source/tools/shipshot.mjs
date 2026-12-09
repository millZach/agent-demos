#!/usr/bin/env node
// Renders a six-view preview sheet of one model module with the game's lighting and post-processing.
//
//   node tools/shipshot.mjs --module src/ships/aurora/kestrel.ts --fn buildKestrel \
//        [--args '["hero"]'] [--label Kestrel] [--out .qa-shots/shipshot/kestrel-hero.png]
//        [--cam x,y,z --look x,y,z --fov 55]   single 1080x1350 film-frame view from a custom camera
//
// Only one headless browser runs at a time on this machine: the script takes a file lock itself,
// so concurrent callers simply queue. While another GPU job (Blender) is running it renders on the
// CPU (SwiftShader) instead of the GPU.
import { chromium } from 'playwright-core';
import { createServer } from 'vite';
import { execFileSync, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const LOCK = '/tmp/space-battle-headless.lock';

function arg(flag, fallback) {
  const i = process.argv.indexOf(flag);
  return i !== -1 && process.argv[i + 1] ? process.argv[i + 1] : fallback;
}

if (!process.env.SHIPSHOT_LOCKED) {
  const r = spawnSync('flock', [LOCK, process.execPath, ...process.argv.slice(1)], {
    stdio: 'inherit',
    env: { ...process.env, SHIPSHOT_LOCKED: '1' },
  });
  process.exit(r.status ?? 1);
}

const modulePath = arg('--module');
const fn = arg('--fn');
if (!modulePath || !fn) {
  console.error('usage: node tools/shipshot.mjs --module <src/...ts> --fn <exportName> [--args <json>] [--label <text>] [--out <png>]');
  process.exit(2);
}
const args = arg('--args', '["hero"]');
const label = arg('--label', fn);
const out = path.resolve(ROOT, arg('--out', `.qa-shots/shipshot/${fn}.png`));
const cam = arg('--cam', '');
const look = arg('--look', '0,0,0');
const fov = arg('--fov', '55');

function gpuBusy() {
  try {
    execFileSync('pgrep', ['-x', 'blender'], { stdio: 'ignore' });
    return true;
  } catch {
    return false;
  }
}

const server = await createServer({
  root: ROOT,
  logLevel: 'error',
  server: { host: '127.0.0.1', port: 0, strictPort: false, hmr: false, watch: null },
  optimizeDeps: { noDiscovery: false },
});
await server.listen();
const port = server.httpServer.address().port;

const software = gpuBusy() || process.env.SHIPSHOT_SOFTWARE === '1';
const browser = await chromium.launch({
  executablePath: '/usr/bin/chromium',
  headless: true,
  args: software
    ? ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--no-sandbox']
    : ['--use-gl=angle', '--use-angle=gl-egl', '--enable-webgl', '--ignore-gpu-blocklist', '--no-sandbox'],
});
let code = 0;
try {
  const page = await browser.newPage({ viewport: { width: 2400, height: 1200 }, deviceScaleFactor: 1 });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  page.on('console', (m) => {
    if (m.type() === 'error') errors.push(m.text());
  });
  const url =
    `http://127.0.0.1:${port}/tools/shipshot/index.html?module=${encodeURIComponent('/' + modulePath.replace(/^\/+/, ''))}` +
    `&fn=${encodeURIComponent(fn)}&args=${encodeURIComponent(args)}&label=${encodeURIComponent(label)}` +
    (cam ? `&cam=${encodeURIComponent(cam)}&look=${encodeURIComponent(look)}&fov=${encodeURIComponent(fov)}` : '');
  await page.goto(url, { waitUntil: 'load' });
  await page.waitForFunction(() => Boolean(window.__SHOT__), { timeout: software ? 240000 : 90000 });
  const result = await page.evaluate(() => window.__SHOT__);
  if (!result.ok) {
    console.error('BUILD/RENDER ERROR:\n' + result.error);
    code = 1;
  } else {
    fs.mkdirSync(path.dirname(out), { recursive: true });
    await page.locator('#sheet').screenshot({ path: out, type: 'png' });
    console.log(JSON.stringify({ out, renderer: software ? 'cpu' : 'gpu', ...result.stats }));
  }
  if (errors.length) console.error('page errors:\n' + errors.slice(0, 12).join('\n'));
} finally {
  await browser.close();
  await server.close();
}
process.exit(code);
