// Screenshot the running game. usage: node tools/shot.mjs <out-prefix> [--views a,b] [--mode rest] [--time 1.5] [--phone] [--set json]
import { createRequire } from 'node:module';
const require = createRequire(process.env.PW_DIR + '/');
const { chromium } = require('playwright-core');

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf('--' + k); return i >= 0 ? args[i + 1] : d; };
const prefix = args[0];
const views = opt('views', 'rider').split(',');
const mode = opt('mode', 'rest');
const time = Number(opt('time', '1.5'));
const phone = args.includes('--phone');
const port = opt('port', '8377');
const setJson = opt('set', null);
const hideUi = !args.includes('--ui');

const browser = await chromium.launch({
  channel: 'msedge', headless: true,
  args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--enable-webgl'],
});
const ctx = await browser.newContext(
  phone ? { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true }
        : { viewport: { width: Number(opt('w', '1280')), height: Number(opt('h', '800')) }, deviceScaleFactor: 1 },
);
const page = await ctx.newPage();
const logs = [];
page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') logs.push(m.type() + ': ' + m.text()); });
page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
await page.goto(`http://127.0.0.1:${port}/?look=1&mode=${mode}${args.includes('--nodof') ? '&dof=0' : ''}${args.includes('--lensdebug') ? '&lens=debug' : ''}`);
try {
  await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 30000 });
} catch (e) { logs.push('timeout waiting for ready'); }
const err = await page.evaluate(() => window.__error || null);
if (err) logs.push('init error: ' + err);
if (!err) {
  await page.evaluate(({ time, setJson, hideUi }) => {
    const fb = window.__fb;
    fb.state.paused = true;
    if (setJson) {
      const s = JSON.parse(setJson);
      for (const [k, v] of Object.entries(s.stance || {})) fb.rider.stance[k] = v;
      for (const [k, v] of Object.entries(s.tilt || {})) fb.rider.tilt[k] = v;
      for (const [k, v] of Object.entries(s.contact || {})) fb.rider.contact[k].set(...v);
      if (s.exposure) fb.renderer.toneMappingExposure = s.exposure;
    }
    const n = Math.round(time * 120);
    for (let i = 0; i < n; i++) fb.step(1 / 120);
    if (hideUi) { document.getElementById('bar').style.display = 'none'; document.getElementById('hint').style.display = 'none'; }
  }, { time, setJson, hideUi });
  const times = opt('times', null);
  if (times) {
    // a strip of moments from one view: step the simulation to each time in turn
    let now = time;
    await page.evaluate((v) => window.__fb.setView(v), views[0]);
    let i = 0;
    for (const tt of times.split(',').map(Number)) {
      await page.evaluate((n) => { const fb = window.__fb; for (let k = 0; k < n; k++) fb.step(1 / 240); fb.draw(); }, Math.max(0, Math.round((tt - now) * 240)));
      now = Math.max(now, tt);
      await page.waitForTimeout(250);
      await page.screenshot({ path: `${prefix}_t${i++}.png` });
    }
  } else {
    for (const v of views) {
      await page.evaluate((v) => { window.__fb.setView(v); window.__fb.draw(); }, v);
      await page.waitForTimeout(350);
      await page.screenshot({ path: `${prefix}_${v}.png` });
    }
  }
  const info = await page.evaluate(() => {
    const fb = window.__fb; const gl = fb.renderer.getContext();
    const ext = gl.getExtension('WEBGL_debug_renderer_info');
    const s = fb.hand.solved;
    const f = (o) => o ? { a: o.a, pip: +(o.pipFlex * 57.3).toFixed(1), dip: +(o.dipFlex * 57.3).toFixed(1), mcp: +(o.mcpFlex * 57.3).toFixed(1), stretch: +(o.stretch * 1000).toFixed(2) } : null;
    return { focus: fb.post ? +fb.post.uniforms.uFocus.value.toFixed(3) : null, gpu: ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : 'n/a', index: f(s.index), middle: f(s.middle), tris: fb.renderer.info.render.triangles };
  });
  console.log(JSON.stringify(info));
}
if (logs.length) console.log('LOGS\n' + [...new Set(logs)].slice(0, 12).join('\n'));
await browser.close();
