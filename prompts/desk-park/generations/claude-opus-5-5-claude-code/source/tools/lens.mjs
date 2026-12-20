// Pictures of the looks at phone size. usage: node tools/lens.mjs <base-url> <out-prefix> <variants, e.g. ABC> <jobs> [cams.json] [extra-query]
//   jobs (comma separated): sheet (fixed spots), ollie, flip, land, grind, stone, curb, turn, knock, spot:<x>:<z>:<deg>[:secs]
//   cams.json: a list of camera overrides to try, one sheet each; {} is the look as it stands.
// Every job ends as one tiled jpg: <prefix>_<variant>_<job>[_camN].jpg
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
const require = createRequire(process.env.PW_DIR + '/');
const { chromium } = require('playwright-core');
const [base, prefix, variants = 'ABC', jobs = 'sheet', camFile = '', extra = ''] = process.argv.slice(2);
const cams = camFile && camFile !== '-' ? JSON.parse(fs.readFileSync(camFile)) : [{}];
const DPR = Number(process.env.DPR || 1.5);
// x, z, heading in degrees, seconds of rolling before the picture
const SPOTS = [[0.55, 0.21, 90, 0.5], [0.30, 0.22, 90, 0.2], [0.72, 0.375, 90, 0.4], [-0.60, 0.16, 90, 0.5], [0.72, -0.07, 90, 0.3], [-0.15, 0.20, 180, 0.4]];
// name: [line of lines.json or a line here, event to count from (or ''), seconds at which to take a picture]
const LINES = Object.fromEntries(JSON.parse(fs.readFileSync(new URL('./lines.json', import.meta.url))).map((l) => [l.name, l]));
LINES.ollie = { start: [0.52, 0.34, 0], phases: [{ secs: 0.5 }, { secs: 1.5, pop: 0.8 }] };
LINES.drop = { start: [0.16, 0.30, 90], phases: [{ secs: 0.28 }, { secs: 1.6, pop: 1 }] };
LINES.turn = { start: [0.52, 0.36, 0], phases: [{ secs: 0.4 }, { secs: 1.0, steer: 1 }, { secs: 1.2, steer: -1 }] };
LINES.wall = { start: [0.12, 0.40, 0], phases: [{ secs: 2.5 }] };
const STRIPS = {
  ollie: ['ollie', '', [0.5, 0.62, 0.70, 0.78, 0.86, 0.94, 1.02, 1.2]],
  flip: ['flat kickflip', '', [0.3, 0.42, 0.48, 0.54, 0.6, 0.66, 0.74, 0.9]],
  land: ['drop', 'land', [-0.12, 0, 0.04, 0.09, 0.16, 0.26, 0.42, 0.7]],
  grind: ['handrail 50-50', 'grind', [-0.1, 0.02, 0.1, 0.18, 0.26, 0.34, 0.45, 0.7]],
  stone: ['curb boardslide', 'grind', [-0.1, 0.05, 0.15, 0.25, 0.35, 0.45, 0.6, 0.8]],
  curb: ['curb, pop off, back down', 'grind', [-0.1, 0.05, 0.15, 0.25, 0.35, 0.45, 0.6, 0.8]],
  turn: ['turn', '', [0.3, 0.6, 0.9, 1.2, 1.5, 1.8, 2.1, 2.4]],
  knock: ['wall', 'knock', [-0.1, 0, 0.06, 0.12, 0.2, 0.3, 0.5, 0.8]],
};
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const ctx = await browser.newContext({ viewport: process.env.UPRIGHT ? { width: 390, height: 844 } : { width: 844, height: 390 }, deviceScaleFactor: DPR, hasTouch: true, isMobile: true });
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'lens-'));
const tile = (files, out, cols) => {
  files.forEach((f, i) => fs.renameSync(f, path.join(tmp, `t_${i}.jpg`)));
  execFileSync('ffmpeg', ['-y', '-v', 'error', '-start_number', '0', '-i', path.join(tmp, 't_%d.jpg'), '-vf', `tile=${cols}x${Math.ceil(files.length / cols)}:padding=6:color=white`, '-frames:v', '1', '-q:v', '2', out]);
  files.forEach((_, i) => fs.rmSync(path.join(tmp, `t_${i}.jpg`)));
  console.log('wrote', out);
};
for (const v of variants) {
  const page = await ctx.newPage();
  const logs = [];
  page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') logs.length < 6 && logs.push(m.type() + ": " + m.text().slice(0, 900)); });
  page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
  await page.goto(`${base}?variant=${v}${extra ? '&' + extra : ''}`);
  await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 }).catch(() => logs.push('not ready after 60 s'));
  const err = await page.evaluate(() => window.__error || null);
  if (err) { console.log(v, 'INIT ERROR', err, JSON.stringify(logs)); await page.close(); continue; }
  await page.addStyleTag({ content: '#load,#hint{display:none!important}' });
  await page.evaluate(() => {
    const fb = window.__fb;
    fb.state.paused = true;
    document.getElementById('hint').style.display = 'none';
    window.__put = (x, z, hd) => {
      const k = fb.skater;
      k.respawn({ x, z, heading: hd * Math.PI / 180 });
      Object.assign(k.input, { throttle: 0, steer: 0, lean: 0, crouch: 0, pop: false, flick: '' });
      k.events.length = 0; fb.rider.ready = false; fb.rig.snap();
      for (let i = 0; i < 60; i++) fb.step(1 / 120);
    };
    window.__start = (ln) => { window.__put(...ln.start); window.__line = { ph: 0, i: 0, n: 0 }; };
    window.__tick = (ln) => { // one step of 1/120 s through a line; the same player as strip.mjs
      const k = fb.skater, L = window.__line, ph = ln.phases[Math.min(L.ph, ln.phases.length - 1)], i = L.i;
      k.input.throttle = ph.throttle ?? 1; k.input.steer = ph.steer ?? 0; k.input.lean = ph.lean ?? 0; k.input.crouch = ph.hold ? 1 : 0;
      if (i === 0 && ph.pop) { k.input.pop = true; k.input.popPower = ph.pop; }
      if (i === 0 && ph.flick) { k.input.pop = true; k.input.popPower = 0.8; }
      if (i < 24 && ph.flick) k.input.flick = ph.flick;
      fb.step(1 / 120); L.n++;
      if (++L.i >= ph.secs * 120 && L.ph < ln.phases.length - 1) { L.ph++; L.i = 0; }
    };
    const on = fb.fx.on; fb.fx.on = (e) => { (window.__seen ??= []).push(e.type); on(e); };
  });
  if (process.env.EVAL) await page.evaluate(process.env.EVAL); // try a setting without editing a file, e.g. EVAL="__fb.post.uniforms.uSharpen.value = 0"
  const shoot = async (n) => { const f = path.join(tmp, `s_${n}.jpg`); await page.screenshot({ path: f, type: 'jpeg', quality: 92 }); return f; };
  for (const [ci, cam] of cams.entries()) {
    await page.evaluate((cam) => { const r = window.__fb.rig; window.__cam0 ??= { ...r.cam }; Object.assign(r.cam, window.__cam0, cam); window.dispatchEvent(new Event('resize')); }, cam);
    const tag = cams.length > 1 ? `_cam${ci}` : '';
    for (const job of jobs.split(',')) {
      const files = [];
      if (job === 'sheet' || job.startsWith('spot')) {
        const list = job === 'sheet' ? SPOTS : [job.split(':').slice(1).map(Number)];
        for (const [x, z, hd, secs = 0.3] of list) {
          await page.evaluate(({ x, z, hd, secs }) => { const fb = window.__fb; window.__put(x, z, hd); fb.skater.input.throttle = 1; for (let i = 0; i < secs * 120; i++) fb.step(1 / 120); fb.draw(); }, { x, z, hd, secs });
          files.push(await shoot(files.length));
        }
        tile(files, `${prefix}_${v}_${job.replace(/:/g, '_')}${tag}.jpg`, files.length > 1 ? 2 : 1);
        continue;
      }
      const [name, until, frames] = STRIPS[job], ln = LINES[name];
      // run it once without pictures to find when the event happens, then again, stopping at each moment
      const t0 = until ? await page.evaluate(({ ln, until }) => {
        window.__start(ln); window.__seen = [];
        for (let i = 0; i < 480; i++) { window.__tick(ln); if (window.__seen.includes(until)) return i / 120; }
        return -1;
      }, { ln, until }) : 0;
      if (t0 < 0) { console.log(v, job, 'never reached', until); continue; }
      await page.evaluate((ln) => window.__start(ln), ln);
      for (const f of frames) {
        await page.evaluate(({ ln, t }) => { while (window.__line.n / 120 <= t) window.__tick(ln); window.__fb.draw(); }, { ln, t: t0 + f });
        files.push(await shoot(files.length));
      }
      tile(files, `${prefix}_${v}_${job}${tag}.jpg`, 2);
    }
  }
  console.log(v, 'logs', JSON.stringify(logs));
  await page.close();
}
await browser.close();
fs.rmSync(tmp, { recursive: true, force: true });
