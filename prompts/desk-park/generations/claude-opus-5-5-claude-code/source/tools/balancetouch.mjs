// Balance with real touches in real time, on the longest rail: a thumb that answers the lean a fifth of a second late stays on; one that only holds forward falls off and loses the combo.
// usage: node tools/balancetouch.mjs <url> [tries=6]
import { createRequire } from 'node:module';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [url, tries = 6] = process.argv.slice(2);
const b = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const p = await (await b.newContext({ viewport: { width: 844, height: 390 }, deviceScaleFactor: 2, hasTouch: true })).newPage(), logs = []; p.on('pageerror', (e) => logs.push(e.message)); p.on('console', (m) => { if (m.type() === 'error') logs.push(m.text()); });
await p.goto(url); await p.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
const cdp = await p.context().newCDPSession(p), touch = (type, pts) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y]) => ({ x, y, id: 1 })) });
const run = async (answers) => {
  await p.evaluate(() => { const fb = __fb, k = fb.skater, r = k.terrain.rails.map((r) => ({ r, len: Math.hypot(r.b[0] - r.a[0], r.b[1] - r.a[1]) })).sort((a, b) => b.len - a.len)[0], ux = (r.r.b[0] - r.r.a[0]) / r.len, uz = (r.r.b[1] - r.r.a[1]) / r.len;
    k.respawn({ x: r.r.a[0] + ux * 0.02, z: r.r.a[1] + uz * 0.02, heading: Math.atan2(-ux, -uz) + (Math.random() - 0.5) * 0.3 }); k.pos.y = r.r.ya; k.speed = 0.4; fb.rig.snap(); fb.score._clear(); window.__on = { t: performance.now(), end: 0, bail: false };
    const was = k._event.bind(k); if (!k.__w) { k.__w = 1; k._event = (t, m) => { if (t === 'grindEnd') window.__on.end = performance.now(); if (t === 'bail') window.__on.bail = true; was(t, m); }; } k._lockRail(k._railNear(0.03, 0.7), k.input); });
  await touch('touchStart', [[200, 250]]); const seen = [];
  for (let i = 0; i < 400; i++) {
    const s = await p.evaluate(() => ({ bal: __fb.skater.rail?.bal ?? null, v: __fb.skater.rail?.balV ?? 0, now: performance.now() })); if (s.bal === null) break;
    seen.push(s); const old = seen.filter((q) => q.now <= s.now - 200).pop(); // what an eye and a thumb could have answered by now
    const lean = old ? old.bal + old.v * 0.12 : 0, push = answers && Math.abs(lean) > 0.1 ? Math.max(-1, Math.min(1, -lean * 1.5)) : 0;
    await touch('touchMove', [[200 + push * 58, 250]]); await p.waitForTimeout(16);
  }
  await touch('touchEnd', []); return p.evaluate(() => ({ secs: +((window.__on.end - window.__on.t) / 1000).toFixed(2), bail: window.__on.bail, open: __fb.score.open }));
};
const on = [], off = [];
for (let i = 0; i < +tries; i++) on.push(await run(true)); for (let i = 0; i < Math.max(3, tries / 2); i++) off.push(await run(false));
const stayed = on.filter((r) => !r.bail).length; console.log(`${stayed >= tries * 0.8 ? 'PASS' : 'FAIL'} an answering thumb stays on ${stayed} of ${tries} (${on.map((r) => r.secs).join(', ')} s)`);
console.log(`${off.every((r) => r.bail && !r.open) ? 'PASS' : 'FAIL'} an idle thumb falls off and loses the combo (${off.map((r) => r.secs + (r.bail ? '' : ' stayed')).join(', ')} s)`);
console.log('LOGS', JSON.stringify(logs)); await b.close();
