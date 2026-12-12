// The film's 2D layers at 1920x1080, from svg/final/pelican.svg (never rebuilt here).
//   SVG=<folder of pelican.svg>/pelican.svg CHROME=/usr/bin/chromium \
//   PLAYWRIGHT_FROM=<folder with node_modules>/x node film/capture.mjs
//   -> film/opening/{world_NNNN.png, bare_NNNN.png, rider_NNNN.png}, NNNN = film frame
// world: the whole picture up to the click, and again for the loop at the end. bare: the same world without
// the rider, while the tab shuts.
// rider: bird and bicycle alone on transparency, from the click until the 3D card has taken over.
// Which frames, at which time of the drawing and with how much fear: film/stage.py (capture_plan).
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { execFileSync } from 'node:child_process';
import { createRequire } from 'node:module';

const dir = path.dirname(fileURLToPath(import.meta.url));
const svg = path.resolve(process.env.SVG || path.join(dir, '..', 'svg', 'final', 'pelican.svg'));
const { chromium } = createRequire(process.env.PLAYWRIGHT_FROM || path.join(path.dirname(svg), 'x'))('playwright-core');
const out = path.join(dir, 'opening');
const python = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
const plan = JSON.parse(execFileSync(python, ['-c',
  'import json,sys; sys.path.insert(0, sys.argv[1]); import stage; print(json.dumps(stage.capture_plan()))',
  dir]).toString());

if (os.freemem() / 1024 ** 3 < 4) { console.error('under 4 GB free; not launching Chrome'); process.exit(2); }
fs.mkdirSync(out, { recursive: true });
// these raster flags make the same t give the same pixels, bit for bit
const browser = await chromium.launch({
  ...(process.env.CHROME ? { executablePath: process.env.CHROME } : { channel: 'chrome' }), headless: true,
  args: ['--disable-gpu', '--disable-partial-raster', '--disable-skia-runtime-opts'],
});
const errors = [];
async function open(query) {
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  page.on('pageerror', (e) => errors.push(String(e.stack || e)));
  await page.goto(pathToFileURL(svg).href + query);
  await page.waitForFunction(() => typeof window.setTime === 'function');
  return page;
}
const name = (kind, f) => path.join(out, `${kind}_${String(f).padStart(4, '0')}.png`);
try {
  const full = await open('?manual');
  for (const [f, time] of plan.world) {
    await full.evaluate((t) => { window.setTime(t); }, time);
    await full.screenshot({ path: name('world', f) });
  }
  await full.evaluate(() => { document.getElementById('key').parentNode.style.display = 'none'; });
  for (const [f, time] of plan.bare) {
    await full.evaluate((t) => { window.setTime(t); }, time);
    await full.screenshot({ path: name('bare', f) });
  }
  const alone = await open('?manual&world=0&page=0');
  for (const [f, time, fear] of plan.rider) {
    await alone.evaluate(([t, k]) => { window.setFear(k); window.setTime(t); }, [time, fear]);
    await alone.screenshot({ path: name('rider', f), omitBackground: true });
  }
  if (errors.length) throw new Error(errors.join('\n'));
  console.log('captured', plan.world.length, 'world,', plan.bare.length, 'bare,', plan.rider.length, 'rider');
} finally {
  await browser.close();
}
