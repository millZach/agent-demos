// Processor time of the riding code alone: random play in fixed steps, two steps to a frame as on a 60 Hz screen. Nothing is drawn.
// PARTS=1 also says which parts of skate.js the time went to, over all and in the six slowest frames.
// SLOW=4 slows the processor down that many times, roughly a phone. usage: node tools/steptime.mjs <url> [sim-seconds=60]
import { createRequire } from 'node:module';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [url, secs = 60] = process.argv.slice(2);
const b = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const p = await (await b.newContext({ viewport: { width: 844, height: 390 } })).newPage();
await p.goto(url); await p.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
if (process.env.SLOW) await (await p.context().newCDPSession(p)).send('Emulation.setCPUThrottlingRate', { rate: +process.env.SLOW });
console.log(url, await p.evaluate(({ secs, parts }) => {
  const fb = window.__fb, k = fb.skater, t = []; fb.state.paused = true; let a = 7;
  const rnd = () => { a |= 0; a = a + 0x6D2B79F5 | 0; let q = Math.imul(a ^ a >>> 15, 1 | a); q = q + Math.imul(q ^ q >>> 7, 61 | q) ^ q; return ((q ^ q >>> 14) >>> 0) / 4294967296; };
  const took = {}, frames = [];
  if (parts) for (const f of ['_support', '_inside', '_keepClear', '_seek', '_wallAhead', '_openSide', '_homeWay', '_railAhead', '_gapAhead', '_flight', '_blocked', '_apply', '_airHit']) {
    if (!k[f]) continue; const was = k[f].bind(k); k[f] = (...q) => { const s = performance.now(), r = was(...q), o = took[f] ??= [0, 0]; o[0] += performance.now() - s; o[1]++; return r; };
  }
  k.respawn(k.terrain.spawn);
  for (let i = 0; i < secs * 60; i++) {
    if (i % 50 === 0) { k.input.throttle = 1; k.input.steer = rnd() * 2 - 1; k.input.crouch = rnd() < 0.3 ? 1 : 0; if (rnd() < 0.2) { k.input.pop = true; k.input.popPower = 0.6; } }
    const before = parts ? JSON.parse(JSON.stringify(took)) : 0, s = performance.now(); fb.step(1 / 120); fb.step(1 / 120); const ms = performance.now() - s; t.push(ms);
    if (parts && i > 60) frames.push({ ms, i, by: Object.entries(took).map(([f, o]) => [f, o[0] - (before[f]?.[0] ?? 0), o[1] - (before[f]?.[1] ?? 0)]).filter((q) => q[1] > 0.2).sort((x, y) => y[1] - x[1]).slice(0, 5).map((q) => `${q[0]} ${q[1].toFixed(1)}ms x${q[2]}`).join(', ') });
  }
  const all = t.slice(60).sort((x, y) => x - y), at = (f) => +all[Math.floor(all.length * f)].toFixed(2);
  if (parts) return '\n  all: ' + Object.entries(took).sort((x, y) => y[1][0] - x[1][0]).map(([f, o]) => `${f} ${o[0].toFixed(0)}ms x${o[1]}`).join(', ') + frames.sort((x, y) => y.ms - x.ms).slice(0, 6).map((f) => `\n  ${f.ms.toFixed(1)} ms at ${(f.i / 60).toFixed(1)} s: ${f.by}`).join('');
  return { meanMs: +(all.reduce((x, y) => x + y, 0) / all.length).toFixed(3), p99: at(0.99), p999: at(0.999), worst: +all[all.length - 1].toFixed(2) };
}, { secs: +secs, parts: !!process.env.PARTS }));
await b.close();
