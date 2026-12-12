// The flat cut-out for assets/transform.py: the bird and bicycle alone, frightened, on transparency.
//   SVG_DIR=<svg/final> CHROME=/usr/bin/chromium node transform_art/capture.mjs
// loop_000..071.png: one 3 s pedalling loop at 1x. hold.png: the frame that turns real, at 2x.
// meta.json: the shared crop box in the drawing's 1920x1080 coordinates.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';

const out = path.dirname(fileURLToPath(import.meta.url));
const svgDir = path.resolve(process.env.SVG_DIR || path.join(out, '..', 'svg', 'final'));
const { chromium } = createRequire(path.join(svgDir, 'package.json'))('playwright-core');
const HOLD = 24, FRAMES = 72, FPS = 24;

if (os.freemem() / 1024 ** 3 < 4) { console.error('under 4 GB free; not launching Chrome'); process.exit(2); }
const browser = await chromium.launch({
  ...(process.env.CHROME ? { executablePath: process.env.CHROME } : { channel: 'chrome' }), headless: true,
  args: ['--disable-gpu', '--disable-partial-raster', '--disable-skia-runtime-opts'],
});
const errors = [];
async function open(scale) {
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: scale });
  page.on('pageerror', (e) => errors.push(String(e.stack || e)));
  await page.goto(pathToFileURL(path.join(svgDir, 'pelican.svg')).href + '?manual&world=0&page=0');
  await page.waitForFunction(() => typeof window.setTime === 'function');
  await page.evaluate(() => window.setFear(1));
  return page;
}
const at = (page, i) => page.evaluate((t) => { window.setTime(t); }, 4 + i / FPS);
try {
  const one = await open(1);
  let box = null;
  for (let i = 0; i < FRAMES; i++) {
    await at(one, i);
    const r = await one.evaluate(() => {
      const b = document.getElementById('key').parentNode.getBoundingClientRect();
      return [b.left, b.top, b.right, b.bottom];
    });
    box = box ? [Math.min(box[0], r[0]), Math.min(box[1], r[1]), Math.max(box[2], r[2]), Math.max(box[3], r[3])] : r;
  }
  box = [Math.max(0, Math.floor(box[0]) - 12), Math.max(0, Math.floor(box[1]) - 12),
    Math.min(1920, Math.ceil(box[2]) + 12), Math.min(1080, Math.ceil(box[3]) + 12)];
  const clip = { x: box[0], y: box[1], width: box[2] - box[0], height: box[3] - box[1] };
  for (let i = 0; i < FRAMES; i++) {
    await at(one, i);
    await one.screenshot({ path: path.join(out, `loop_${String(i).padStart(3, '0')}.png`), clip, omitBackground: true });
  }
  await one.close();
  const two = await open(2);
  await at(two, HOLD);
  await two.screenshot({ path: path.join(out, 'hold.png'), clip, omitBackground: true });
  if (errors.length) throw new Error(errors.join('\n'));
  fs.writeFileSync(path.join(out, 'meta.json'), JSON.stringify({ box, frames: FRAMES, hold: HOLD }) + '\n');
  console.log('box', box.join(','), 'frames', FRAMES);
} finally {
  await browser.close();
}
