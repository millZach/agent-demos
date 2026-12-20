// Fixed-step lines through the park: prints what the board did and checks it. usage: node tools/lines.mjs <url> [name-filter]
// Lines live in lines.json: { name, start: [x, z, heading], expect: [event texts in order], phases: [{ secs, throttle=1, steer, lean, hold, pop, flick }] }.
// pop: power of one ollie at the start of the phase. flick: a key of TRICKS at the start of the phase.
import { createRequire } from 'node:module';
import { readFile } from 'node:fs/promises';
const require = createRequire(process.env.PW_DIR + '/');
const { chromium } = require('playwright-core');
const [url, filter = ''] = process.argv.slice(2);
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await (await browser.newContext({ viewport: { width: 844, height: 390 } })).newPage();
const logs = [];
page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
page.on('console', (m) => { if (m.type() === 'error') logs.push(m.text()); });
await page.goto(url);
await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
const err = await page.evaluate(() => window.__error || null);
if (err) { console.log('INIT ERROR', err); await browser.close(); process.exit(1); }
const lines = JSON.parse(await readFile(new URL(process.env.LINES || './lines.json', import.meta.url), 'utf8'));
let bad = 0;
for (const ln of lines) {
  if (filter && !ln.name.includes(filter)) continue;
  const out = await page.evaluate((ln) => {
    const fb = window.__fb, k = fb.skater, r = (v, n = 3) => +v.toFixed(n);
    fb.state.paused = true; k.steady = true; // balance has its own check (balance.mjs)
    k.respawn({ x: ln.start[0], z: ln.start[1], heading: ln.start[2] * Math.PI / 180 });
    k.manualN = 0; k.events.length = 0;
    const ev = [], names = []; let t = 0;
    const pose = () => `x=${r(k.pos.x)} z=${r(k.pos.z)} y=${r(k.pos.y * 1000, 1)} head=${r(k.heading * 57.2958, 0)} v=${r(k.speed, 2)}`;
    const push = k.events.push.bind(k.events);
    k.events.push = (e) => {
      const label = ['trick', 'grind', 'gap'].includes(e.type) ? e.name : e.type;
      names.push(label); ev.push(`${t.toFixed(2)}s ${label}${e.peak ? ' peak ' + r(e.peak * 1000, 0) + 'mm' : ''}${e.secs ? ' ' + r(e.secs, 2) + 's' : ''}  ${pose()}`);
      return push(e);
    };
    for (const ph of ln.phases) for (let i = 0; i < ph.secs * 120; i++) {
      k.input.throttle = ph.throttle ?? 1; k.input.steer = ph.steer ?? 0; k.input.lean = ph.lean ?? 0; k.input.crouch = ph.hold ? 1 : 0;
      if (i === 0 && ph.pop) { k.input.pop = true; k.input.popPower = ph.pop; }
      if (i === 0 && ph.flick) { k.input.pop = true; k.input.popPower = ph.flick === 'tre' ? 1 : 0.8; }
      if (i < 24 && ph.flick) k.input.flick = ph.flick;
      fb.step(1 / 120); t += 1 / 120;
    }
    k.events.push = Array.prototype.push;
    ev.push('end ' + pose());
    return { ev, names };
  }, ln);
  let i = 0;
  for (const n of out.names) if (i < (ln.expect?.length ?? 0) && n === ln.expect[i]) i++;
  const ok = i === (ln.expect?.length ?? 0) && !(ln.never ?? ['fall', 'bail']).some((n) => out.names.includes(n));
  if (!ok) bad++;
  console.log(`${ok ? 'PASS' : 'FAIL'} ${ln.name}${ok ? '' : '   expected ' + JSON.stringify(ln.expect)}`);
  if (!ok || filter) for (const e of out.ev) console.log('      ' + e);
}
console.log(bad ? `${bad} FAILED` : 'all lines pass', 'LOGS', JSON.stringify(logs));
await browser.close();
