// GPU time of each pass at phone size. usage: node tools/gputime.mjs <base-url> <variants> [extra-query]   DPR=2 by default
import { createRequire } from 'node:module';
const require = createRequire(process.env.PW_DIR + '/');
const { chromium } = require('playwright-core');
const [base, variants = 'ABC', extra = ''] = process.argv.slice(2);
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--disable-gpu-vsync', '--enable-webgl-developer-extensions'] });
const ctx = await browser.newContext({ viewport: { width: 844, height: 390 }, deviceScaleFactor: Number(process.env.DPR || 2), hasTouch: true, isMobile: true });
for (const v of variants) {
  const page = await ctx.newPage();
  await page.goto(`${base}?variant=${v}${extra ? '&' + extra : ''}`);
  await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
  const r = await page.evaluate(async () => {
    const fb = window.__fb, R = fb.renderer, gl = R.getContext(), ext = gl.getExtension('EXT_disjoint_timer_query_webgl2');
    fb.state.paused = true;
    fb.skater.respawn({ x: 0.55, z: 0.21, heading: Math.PI / 2 }); fb.rig.snap(); fb.skater.input.throttle = 1;
    for (let i = 0; i < 80; i++) fb.step(1 / 120);
    const T = fb.post.targets, name = (t) => t === null ? 'final' : t === T.full ? 'scene + shadow' : t === T.split ? 'blur split' : t === T.blur ? 'blur gather' : t === T.air ? 'air' : 'glow';
    const sums = {}, calls = {}; const pend = [];
    const raw = R.render.bind(R);
    let on = false;
    R.render = (s, c) => {
      const label = name(R.getRenderTarget());
      if (!on || !ext) { raw(s, c); return; }
      const q = gl.createQuery(); gl.beginQuery(ext.TIME_ELAPSED_EXT, q); raw(s, c); gl.endQuery(ext.TIME_ELAPSED_EXT);
      calls[label] = (calls[label] ?? 0) + R.info.render.calls;
      pend.push([label, q]);
    };
    const frame = () => new Promise((r) => requestAnimationFrame(r));
    for (let i = 0; i < 20; i++) await frame();
    on = true; const N = 60;
    for (let i = 0; i < N; i++) await frame(); // the page's own loop draws
    on = false;
    for (let i = 0; i < 20; i++) await frame();
    for (const [l, q] of pend) if (gl.getQueryParameter(q, gl.QUERY_RESULT_AVAILABLE)) sums[l] = (sums[l] ?? 0) + gl.getQueryParameter(q, gl.QUERY_RESULT) / 1e6;
    const out = {}; let total = 0; for (const l in sums) { out[l] = +(sums[l] / N).toFixed(3); total += sums[l] / N; }
    const dc = {}; let all = 0; for (const l in calls) { dc[l] = +(calls[l] / N).toFixed(1); all += calls[l] / N; }
    return { timer: !!ext, size: [T.full.width, T.full.height, T.air.width, T.air.height], ms: out, total: +total.toFixed(2), draws: dc, allDraws: +all.toFixed(1), mem: R.info.memory };
  });
  console.log(v, JSON.stringify(r));
  await page.close();
}
await browser.close();
