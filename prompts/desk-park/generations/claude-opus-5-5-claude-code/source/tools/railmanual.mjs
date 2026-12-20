// How often does a slide off the curb's end turn into a manual with the thumb still down? It always should. Fixed steps, no real touches, nothing drawn.
// usage: node tools/railmanual.mjs <page-url>
import { createRequire } from 'node:module';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const b = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: 844, height: 390 } });
await p.goto(process.argv[2]); await p.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
const runs = await p.evaluate(() => {
  const fb = window.__fb, k = fb.skater, start = k.terrain.spawn.x > 0.7 ? { x: 0.30, z: 0.455 } : { x: -0.12, z: 0.375 }; fb.state.paused = true; k.steady = true; const out = []; // the curb of the 4x park, or of the first one
  const was = k._event.bind(k); let log = [];
  k._event = (t, d) => { if (t === 'land' || t === 'manual' || t === 'grind' || t === 'grindEnd') log.push([t, +k.pos.x.toFixed(4), +(k.pitchT * 57.3).toFixed(1), +k.speed.toFixed(2), d?.style]); was(t, d); };
  for (const gas of [0.45, 0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 1]) for (const back of [0.3, 0.6, 3]) for (let i = 0; i < 16; i++) {
    const at = 0.2 + i * 0.1; // when the stick goes sideways: as it lands it makes a boardslide, later it is only balance
    k.respawn({ ...start, heading: Math.PI / 2 }); k.events.length = 0; k.manual = null; fb.rider.ready = false; log = [];
    for (let n = 0; n < 6 * 120; n++) {
      const t = n / 120;
      k.input.throttle = gas; k.input.crouch = 1; k.input.steer = t > at && t < at + back ? 0.95 : 0; k.input.lean = 0;
      fb.step(1 / 120);
    }
    const e = log.findIndex((l) => l[0] === 'grindEnd'), after = e < 0 ? [] : log.slice(e);
    let end = ''; for (const l of log) { if (l[0] === 'grindEnd') break; if (l[0] === 'grind') end = l[4]; }
    out.push({ gas, end, back, at: +at.toFixed(3), slide: log.some((l) => l[0] === 'grind') , manual: after.some((l) => l[0] === 'manual'), after });
  }
  return out;
});
for (const end of ['board', 'fifty']) {
  const all = runs.filter((r) => r.end === end && r.after.length), lost = all.filter((r) => !r.manual);
  console.log(lost.length || all.length < 20 ? 'FAIL' : 'PASS', `left the curb in "${end}":`, all.length, 'runs,', lost.length, 'without a manual', lost[0] ? JSON.stringify(lost[0]) : '');
}
await b.close();
