// Can every goal be done, and only by doing it? A scripted rider goes at each one with the trick at many different moments; the same rides with another trick must not count.
// usage: node tools/goalcheck.mjs <url> [goal id or part of one]     ASK=hold: with the thumb held down instead of a tap. Fixed steps, no real time
import { createRequire } from 'node:module';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [url, only = ''] = process.argv.slice(2);
const b = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await (await b.newContext({ viewport: { width: 480, height: 270 } })).newPage(), logs = [];
page.on('pageerror', (e) => logs.push('pageerror: ' + e.message)); page.on('console', (m) => { if (m.type() === 'error') logs.push(m.text()); });
await page.goto(url); await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
const err = await page.evaluate(() => window.__error || null); if (err) { console.log('INIT ERROR', err); await b.close(); process.exit(1); }
// where the rider comes from for each place, already rolling: x, z, heading
const FROM = { stairs: [0.32, 0.215, 90], handrail: [0.32, 0.265, 90], curb: [0.42, 0.455, 90], flat: [0.98, 0.455, 90], pyramid: [-0.14, 0.2, 90], laptop: [0.35, -0.175, 90], table: [0.62, -0.19, -90], set: [0.35, -0.8, 180],
  setrail: [0.42, -0.8, 180], setledge: [0.555, -0.8, 180], sill: [0.2, -0.8, 180], sillledge: [-0.8, -0.468, -90], keyboard: [0.3, -0.7, 90], cable: [0.4, -0.6, -90], window: [0.55, -0.73, -90], ruler: [2.12, 0.33, 90] };
const ids = await page.evaluate(async () => (await import('./src/goals.js')).GOALS.map((g) => g.id));
let bad = 0; const list = ids.filter((i) => only.split(',').some((o) => i.includes(o)));
const pages = [page]; while (pages.length < Math.min(3, list.length)) { const p = await (await b.newContext({ viewport: { width: 480, height: 270 } })).newPage(); p.on('pageerror', (e) => logs.push('pageerror: ' + e.message)); await p.goto(url); await p.waitForFunction(() => window.__ready, null, { timeout: 60000 }); pages.push(p); }
await Promise.all(pages.map(async (page) => { for (let id; (id = list.shift());) {
  const r = await page.evaluate(async ({ id, FROM, ASK }) => {
    const { GOALS } = await import('./src/goals.js'), fb = __fb, k = fb.skater, I = k.input, g = GOALS.find((o) => o.id === id), [x, z, h] = FROM[g.spot];
    if (fb.menu.open) await fb.menu.start(); fb.state.paused = true;
    // trick: what is asked of the hand at moment t. A grind is asked for by holding the thumb, unless a flip is.
    const ride = (t0, trick, style) => {
      fb.goals.picks.clear(); fb.goals._picked(); fb.goals.done.clear(); Object.assign(I, { throttle: 0, steer: 0, lean: 0, crouch: 0, pop: false, flick: '' });
      k.respawn({ x, z, heading: h * Math.PI / 180 }); for (let i = 0; i < 12; i++) fb.step(1 / 120); // the thumb of the ride before is up
      fb.goals.watch.clear(); fb.goals.toggle(id); k.respawn({ x, z, heading: h * Math.PI / 180 }); k.speed = 0.4; I.throttle = 1; k.events.length = 0; k.manualN = 0; const seen = []; const on = (e) => { if (e.type !== 'knock') seen.push(`${['trick', 'grind', 'gap'].includes(e.type) ? e.name : e.type}@${e.x.toFixed(2)},${e.z.toFixed(2)}${e.secs ? ' ' + e.secs.toFixed(2) + 's' : ''}`); };
      const push = k.events.push; k.events.push = (e) => { on(e); return Array.prototype.push.call(k.events, e); };
      let railT = 0;
      for (let i = 0, t = 0; i < 120 * 5 && !fb.goals.done.size; i++, t += 1 / 120) {
        const asks = t >= t0;
        I.crouch = asks && (trick === 'hold' || g.box) ? 1 : 0;
        if (asks && t - 1 / 120 < t0) { if (trick !== 'hold') { I.pop = true; I.popPower = trick === 'tre' ? 1 : 0.8; } }
        I.flick = asks && t < t0 + 0.2 && !['hold', 'ollie'].includes(trick) ? trick : '';
        I.lean = style === 'nose' ? 1 : style === 'five0' ? -1 : 0;
        const R = k.rail; railT = R ? railT + 1 / 120 : 0;
        // a nudge sideways for the boardslide, then a steady hand: pushes back toward the middle
        I.steer = !R ? 0 : style === 'board' && railT < 0.16 ? 1 : Math.max(-1, Math.min(1, R.bal * 2.2 + R.balV * 0.5));
        fb.step(1 / 120);
        if (i > 60 && !k.air && !R && Math.abs(k.speed) < 0.03 && t > t0 + 1) break;
      }
      k.events.push = push; return { got: fb.goals.done.has(id), seen };
    };
    const asks = (ASK || g.trick) ?? g.onto ?? (g.rail ? 'hold' : 'ollie'), times = Array.from({ length: 34 }, (_, i) => 0.05 + i * 0.05), hits = [], wrong = []; let last;
    for (const t of times) { const r = ride(t, asks, g.style); if (r.got) hits.push(t); else (last ??= []).push(`${t.toFixed(2)}: ${r.seen.slice(0, 4).join(' ')}`); }
    // the wrong way: another trick, another grind, or only rolling there
    const other = g.trick || g.onto ? (asks === 'kickflip' ? 'heelflip' : 'kickflip') : g.style ? asks : null;
    for (const t of other ? times : g.spot === 'table' || g.rail ? [] : [9]) if (ride(t, other ?? 'hold', g.style ? 'fifty' : undefined).got) wrong.push(t);
    return { hits: hits.length, of: times.length, span: hits.length ? [hits[0], hits.at(-1)] : null, wrong: wrong.length, last, level: g.level, text: g.text };
  }, { id, FROM, ASK: process.env.ASK || '' });
  const ok = r.hits > 0 && !r.wrong; if (!ok) bad++;
  console.log(`${ok ? 'PASS' : 'FAIL'} ${r.level} ${r.text.padEnd(34)} ${String(r.hits).padStart(2)} of ${r.of} moments${r.span ? ` (${r.span.map((v) => v.toFixed(2)).join(' to ')} s)` : ''}${r.wrong ? `   counted ${r.wrong} wrong rides` : ''}${r.hits ? '' : '\n      ' + r.last?.filter((_, i) => i % 3 === 0).join('\n      ')}`);
} }));
console.log(bad ? `${bad} FAILED` : 'every goal can be done', 'LOGS', JSON.stringify(logs));
await b.close();
