// The goals with real touches: tick some on the menu's page, no more than six, skate, the list and arrows, do one, the prize, the rack, reload. And frame times with six arrows up.
// usage: node tools/goaltest.mjs <url> <out-prefix> [WxH=844x390]
import { createRequire } from 'node:module';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [url, out, size = '844x390'] = process.argv.slice(2), [width, height] = size.split('x').map(Number);
const b = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
const page = await (await b.newContext({ viewport: { width, height }, deviceScaleFactor: 2, hasTouch: true, isMobile: true })).newPage(), logs = []; let bad = 0;
page.on('pageerror', (e) => logs.push('pageerror: ' + e.message)); page.on('console', (m) => { if (m.type() === 'error') logs.push(m.text().slice(0, 200)); });
const ok = (label, v, more = '') => { if (!v) bad++; console.log(`${v ? 'PASS' : 'FAIL'} ${label}${more ? '   ' + more : ''}`); };
const ready = () => page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 90000 }), get = (f, a) => page.evaluate(f, a), wait = (ms) => page.waitForTimeout(ms), shot = (n) => page.screenshot({ path: `${out}_${n}.png` });
const c = await page.context().newCDPSession(page), L = { x: width * 0.2, y: height * 0.68, id: 1 }, R = { x: width * 0.8, y: height * 0.68, id: 2 }; page.setDefaultTimeout(10000);
const touch = (type, ...pts) => c.send('Input.dispatchTouchEvent', { type, touchPoints: pts }), list = () => get(() => [...document.querySelectorAll('#goals .list > div:not(.done) span')].map((e) => e.textContent));
await page.goto(url); await ready(); await wait(500); await shot('menu');
ok('nothing is ticked at first, and nothing is on the screen', (await list()).length === 0);
ok('every button of the menu can be reached', await get(() => [...document.querySelectorAll('.pick button')].every((e) => { const r = e.getBoundingClientRect(), t = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2); return r.left >= 0 && r.right <= innerWidth && r.bottom <= innerHeight && e.contains(t); })), (await get(() => [...document.querySelectorAll('.pick button')].map((e) => e.textContent))).join(', '));
await page.tap('.pick .goals'); await wait(300); await shot('page0');
ok('the page has all 24 goals', await get(() => document.querySelectorAll('.choose .cols button').length) === 24);
const want = ['grind-curb', 'grind-flat', 'jump-pyramid', 'flip-stairs', 'slide-ruler', 'long-sill'];
for (const id of want) await page.tap(`.choose [data-id=${id}]`);
await page.tap('.choose [data-id=tre-table]'); await wait(350); ok('a seventh is refused and it says why', await get(() => __fb.goals.picks.size === 6 && !__fb.goals.picks.has('tre-table') && document.querySelector('.choose p').textContent.startsWith('Six at a time'))); await shot('page6');
await page.tap('.choose [data-id=long-sill]'); await page.tap('.choose [data-id=tre-table]'); ok('taking one off makes room', await get(() => __fb.goals.picks.has('tre-table') && !__fb.goals.picks.has('long-sill')));
await page.tap('.choose .play'); await page.waitForFunction(() => !__fb.menu.open); await wait(900); await shot('list');
ok('the six are listed and an arrow hangs over each', (await list()).length === 6 && await get(() => __fb.view.arrows.list.length === 6), (await list()).join(', '));
// one of them by hand, from in front of the curb
await get(() => { for (const id of ['jump-stairs', 'jump-sill', 'grind-ruler']) __fb.goals.done.add(id); __fb.skater.respawn({ x: 0.45, z: 0.455, heading: Math.PI / 2 }); __fb.rider.ready = false; __fb.rig.snap(); }); await wait(300);
const total = await get(() => __fb.score.total); await touch('touchStart', L); await wait(250); await touch('touchStart', L, R);
const got = await page.waitForFunction(() => __fb.goals.done.has('grind-curb'), null, { timeout: 6000 }).then(() => true, () => false); await wait(450); await shot('done');
ok('grinding the curb does it: 1,000 points, off the list, ticked', got && await get(() => __fb.score.total) >= total + 1000 && (await list()).length === 5 && await get(() => document.querySelectorAll('#goals .list .done').length === 1));
ok('and as the fourth it earns a deck', await get(() => document.querySelector('#goals .just small').textContent) === 'New deck: Pencil');
await touch('touchEnd'); await wait(5200); ok('after a while it leaves the list', await get(() => !document.querySelector('#goals .list .done')));
await page.tap('#open-menu'); await wait(300); await page.tap('.pick .goals'); await wait(300); await shot('page1');
ok('the page shows it as done and not ticked', await get(() => { const e = document.querySelector('.choose [data-id=grind-curb]'); return e.classList.contains('done') && e.getAttribute('aria-pressed') === 'false'; }), await get(() => document.querySelector('.choose p').textContent));
await page.tap('.choose .back'); await page.tap('.decks'); await wait(300); await page.tap('.rack [data-k=pencil]'); await wait(700); ok('the deck can be put on', await get(() => localStorage.getItem('fb.deck')) === 'pencil'); await page.tap('.rack .back'); await page.tap('.go'); await page.waitForFunction(() => !__fb.menu.open);
const pace = () => get(() => new Promise((done) => { const t = []; let was = performance.now(); const f = (now) => { t.push(now - was); was = now; t.length < 300 ? requestAnimationFrame(f) : (t.shift(), t.sort((a, b) => a - b), done({ median: +t[t.length >> 1].toFixed(1), p95: +t[Math.floor(t.length * 0.95)].toFixed(1), worst: +t.at(-1).toFixed(1) })); }; requestAnimationFrame(f); }));
await touch('touchStart', L); const f = await pace(); await touch('touchEnd'); ok('frames stay even with the arrows up', f.p95 < 18 && f.worst < 34, JSON.stringify(f));
await page.reload(); await ready(); ok('ticks, goals done and deck are there after a reload', await get(() => __fb.goals.picks.size === 5 && __fb.goals.done.size === 4 && __fb.menu.api.deck() === 'pencil'));
console.log(bad ? `${bad} FAILED` : 'all pass', 'LOGS', JSON.stringify(logs)); await b.close();
