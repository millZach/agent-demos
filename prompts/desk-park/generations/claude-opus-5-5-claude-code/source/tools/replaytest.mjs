// Replays and clips with real touches: land a combo, open Replay, change the angle, save a wide and an upright clip (and one with a browser that has no encoders), go back to skating.
// The clips land in <out-folder>. usage: node tools/replaytest.mjs <url> <out-folder> [WxH=844x390] [look=A]
import { createRequire } from 'node:module';
import { mkdirSync, writeFileSync } from 'node:fs';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [url, out, size = '844x390', look = 'A'] = process.argv.slice(2), [width, height] = size.split('x').map(Number); mkdirSync(out, { recursive: true });
const b = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
const ctx = await b.newContext({ viewport: { width, height }, deviceScaleFactor: 2, hasTouch: true, isMobile: true }), page = await ctx.newPage(), logs = []; let bad = 0;
page.on('pageerror', (e) => logs.push('pageerror: ' + e.message)); page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) logs.push(m.text().slice(0, 300)); });
const ok = (label, v, more = '') => { if (!v) bad++; console.log(`${v ? 'PASS' : 'FAIL'} ${label}${more ? '   ' + more : ''}`); };
const get = (f, a) => page.evaluate(f, a), wait = (ms) => page.waitForTimeout(ms), shot = (n) => page.screenshot({ path: `${out}/${size}_${n}.png` }); page.setDefaultTimeout(15000);
const c = await ctx.newCDPSession(page), L = { x: width * 0.2, y: height * 0.68, id: 1 }, R = { x: width * 0.8, y: height * 0.68, id: 2 }, touch = (type, ...pts) => c.send('Input.dispatchTouchEvent', { type, touchPoints: pts });
await page.addInitScript((look) => { if (!localStorage.getItem('fb.look')) localStorage.setItem('fb.look', look); }, look);
await page.goto(url); await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 90000 });
await page.tap('.replay'); await wait(400); await shot('empty'); ok('with no combo yet it says what to do', await page.locator('.film .none').isVisible() && !(await page.locator('.film .saves').isVisible())); await page.tap('.film .back');
await page.tap('.go'); await page.waitForFunction(() => !__fb.menu.open);
const ride = async () => {
  await get(() => { __fb.skater.respawn({ x: 0.5, z: 0.455, heading: Math.PI / 2 }); __fb.rider.ready = false; __fb.rig.snap(); }); await wait(500);
  await touch('touchStart', L); await wait(250); await touch('touchStart', L, R); await page.waitForFunction(() => __fb.skater.rail, null, { timeout: 6000 }).catch(() => {}); await page.waitForFunction(() => !__fb.skater.rail, null, { timeout: 6000 }); await touch('touchEnd', L); await wait(120);
  for (let i = 0; i <= 5; i++) { await touch(i ? 'touchMove' : 'touchStart', L, { ...R, x: R.x - i * 22 }); await wait(12); } await touch('touchEnd', L); await wait(700); await touch('touchEnd');
};
await get(() => { __fb.skater.steady = true; }); await ride(); const landed = await page.waitForFunction(() => __fb.shelf.last, null, { timeout: 9000 }).then(() => true, () => false);
ok('a combo by hand is kept', landed, await get(() => { const T = __fb.shelf.last; return T ? `${T.done.names.join(' + ')}, ${T.done.value} points, ${T.secs.toFixed(1)} s, song ${T.song?.song.title ?? 'none'} at ${T.song?.at.toFixed(1)}` : ''; }));
// it rolls on under the menu for a few seconds, and the menu has the hand do a kickflip on the spot every nine: wait until it stands, then look
const standing = () => get(() => new Promise((done) => { let was = null, n = 0; const t0 = performance.now(), f = () => { const k = __fb.skater, q = k.pos.x + k.pos.y + k.pos.z; n = q === was && !k.air && !k.trick ? n + 1 : 0; was = q; n > 6 || performance.now() - t0 > 12000 ? done() : requestAnimationFrame(f); }; f(); }));
const still = () => get(() => { const k = __fb.skater; return [k.pos.x, k.pos.y, k.pos.z, k.heading, __fb.board.root.position.x, __fb.score.total].map((v) => +v.toFixed(4)); });
await wait(1500); await page.tap('#open-menu'); await standing(); const before = await still();
await page.tap('.replay'); await wait(1200); await shot('page');
const pace = await get(() => new Promise((done) => { const t = []; let was = performance.now(); const f = (now) => { t.push(now - was); was = now; t.length < 300 ? requestAnimationFrame(f) : (t.shift(), t.sort((a, b) => a - b), done({ median: +t[t.length >> 1].toFixed(1), p95: +t[Math.floor(t.length * 0.95)].toFixed(1), worst: +t.at(-1).toFixed(1) })); }; requestAnimationFrame(f); }));
ok('the replay plays evenly', pace.p95 < 18 && pace.worst < 36, JSON.stringify(pace));
const look0 = await get(() => ({ t: __fb.film.t, angle: __fb.film.edit.shots[__fb.film.shot].angle, shot: __fb.film.shot })); await page.touchscreen.tap(width / 2, height * 0.42); await wait(250); await shot('angle');
ok('it plays, and a tap gives another angle', await get((was) => { const s = __fb.film.edit.shots[was.shot]; return s.angle !== was.angle; }, look0), `${look0.angle} to ${await get((i) => __fb.film.edit.shots[i].angle, look0.shot)}`);
const bar = await page.locator('.film .bar').boundingBox(); await page.touchscreen.tap(bar.x + bar.width * 0.8, bar.y + bar.height - 3); await wait(60);
ok('the bar goes to where it is touched', await get(() => Math.abs(__fb.film.s / __fb.film.secs - 0.8) < 0.06), await get(() => (__fb.film.s / __fb.film.secs).toFixed(2)));
const clip = async (p, shape, tag = '') => {
  const t0 = Date.now(); await p.tap(`.film [data-s=${shape}]`); await p.waitForTimeout(1200); await p.screenshot({ path: `${out}/${size}_saving_${shape}${tag}.png` });
  await p.waitForFunction(() => document.querySelector('.film').classList.contains('finished') || !__fb.filming.busy, null, { timeout: 240000 }); const secs = (Date.now() - t0) / 1000;
  if (!(await p.locator('.film .ready').isVisible())) return ok(`a ${shape} clip is made${tag}`, false, await p.locator('.film .angle').textContent());
  await p.screenshot({ path: `${out}/${size}_ready_${shape}${tag}.png` }); const [d] = await Promise.all([p.waitForEvent('download'), p.tap('.film .file')]), name = d.suggestedFilename(); await d.saveAs(`${out}/${tag}${name}`);
  ok(`a ${shape} clip is made and saved${tag}`, true, `${name}, ${await p.locator('.film .ready span').textContent()}, took ${secs.toFixed(1)} s`); await p.tap('.film .done'); await p.waitForTimeout(300);
};
await clip(page, 'wide'); await clip(page, 'tall');
writeFileSync(`${out}/${size}_film.json`, JSON.stringify(await get(() => { const E = __fb.film.edit; return { secs: E.secs, events: E.tape.events.map(({ t, e }) => ({ s: +E.filmAt(t).toFixed(3), type: e.type, impact: e.impact })), shots: E.shots.map((s) => ({ s: +E.filmAt(s.a).toFixed(3), angle: s.angle })) }; }), null, 1));
// stopped half way
await page.tap('.film [data-s=wide]'); await wait(900); await page.tap('.film .stop'); await wait(700); ok('a clip can be cancelled, and the replay plays on', await get(() => !__fb.filming.busy && !__fb.stage.busy && __fb.film.on && __fb.renderer.domElement.width === innerWidth * devicePixelRatio));
await page.tap('.film .back'); await wait(120); await standing(); const after = await still(); ok('back in the menu the board stands where it was', before.every((v, i) => Math.abs(v - after[i]) < 0.001), JSON.stringify([before, after]));
await page.tap('.go'); await page.waitForFunction(() => !__fb.menu.open); await get(() => { __fb.skater.respawn(__fb.skater.terrain.spawn); }); const from = await still(); await touch('touchStart', L); await wait(1200); await touch('touchEnd'); const on = await still(); ok('and skates on', Math.hypot(on[0] - from[0], on[2] - from[2]) > 0.05 && await get(() => Math.abs(__fb.camera.fov - (innerWidth < innerHeight ? __fb.rig.cam.fovUpright : __fb.rig.cam.fov)) < 12)); await shot('after');
// a second, smaller combo: last and best are two now
await get(() => { __fb.shelf.add(Object.assign(Object.create(Object.getPrototypeOf(__fb.shelf.last)), __fb.shelf.last, { done: { ...__fb.shelf.last.done, value: 120, names: ['Ollie'] } })); }); await page.tap('#open-menu'); await wait(200); await page.tap('.replay'); await wait(500); await shot('two');
await page.tap('.film [data-w=best]'); await wait(300); ok('last and best are both there', await get(() => __fb.film.tape === __fb.shelf.best && __fb.shelf.best !== __fb.shelf.last));
// a browser that cannot encode: filmed off the screen
await get(() => { window.VideoEncoder = undefined; }); await clip(page, 'wide', 'screen_');
console.log(bad ? `${bad} FAILED` : 'all pass', 'LOGS', JSON.stringify(logs)); await b.close();
