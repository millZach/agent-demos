#!/usr/bin/env node
// Opens a review page in a real browser, screenshots it, and confirms every video on it plays.
//
//   flock /tmp/space-battle-headless.lock node tools/check-preview.mjs <url> <out.png> [WxH]
//
// Prints one JSON line per video: its size, duration, how far it played in three seconds and how
// many frames the browser dropped. Exits 1 if the page errors or a video does not advance.
import { chromium } from 'playwright-core';

const [url, out, size = '1280x900'] = process.argv.slice(2);
if (!url || !out) {
  console.error('usage: node tools/check-preview.mjs <url> <out.png> [WxH]');
  process.exit(2);
}
const [width, height] = size.split('x').map(Number);

const browser = await chromium.launch({
  executablePath: '/usr/bin/chromium',
  headless: true,
  args: ['--autoplay-policy=no-user-gesture-required', '--no-sandbox'],
});
let code = 0;
try {
  const page = await browser.newPage({ viewport: { width, height } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  page.on('requestfailed', (r) => {
    // A browser cancels its own ranged media requests as it buffers; that is not a failure.
    const why = r.failure()?.errorText ?? '';
    if (why !== 'net::ERR_ABORTED') errors.push(`${r.url()} ${why}`);
  });
  const res = await page.goto(url, { waitUntil: 'load' });
  console.log(JSON.stringify({ url, status: res.status(), title: await page.title() }));

  const count = await page.locator('video').count();
  for (let i = 0; i < count; i++) {
    const r = await page.locator('video').nth(i).evaluate(async (v) => {
      v.muted = true;
      await v.play();
      await new Promise((ok) => setTimeout(ok, 3000));
      const q = v.getVideoPlaybackQuality();
      v.pause();
      return {
        src: v.currentSrc.split('/').pop(),
        width: v.videoWidth,
        height: v.videoHeight,
        duration: Number(v.duration.toFixed(3)),
        playedSeconds: Number(v.currentTime.toFixed(2)),
        frames: q.totalVideoFrames,
        dropped: q.droppedVideoFrames,
        error: v.error ? v.error.message : null,
      };
    });
    console.log(JSON.stringify(r));
    if (r.error || r.playedSeconds < 2) code = 1;
  }
  // Taken after playback, so the shot shows a decoded frame, not just a poster.
  await page.screenshot({ path: out, fullPage: false });
  if (errors.length) {
    console.error('page errors:\n' + errors.join('\n'));
    code = 1;
  }
} finally {
  await browser.close();
}
process.exit(code);
