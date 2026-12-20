// Play the control prototype with real touches and keys, phone held sideways. usage: node tools/playtest.mjs <base-url> <out-prefix>
import { createRequire } from 'node:module';
const require = createRequire(process.env.PW_DIR + '/');
const { chromium } = require('playwright-core');
const [url, prefix] = process.argv.slice(2);
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const ctx = await browser.newContext({ viewport: { width: 844, height: 390 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
const page = await ctx.newPage();
const logs = [];
page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') logs.push(m.type() + ': ' + m.text()); });
page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
page.on('response', (r) => { if (r.status() >= 400) logs.push(r.status() + ': ' + r.url()); });
await page.goto(url + '?variant=A');
await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
const cdp = await ctx.newCDPSession(page);
const pts = new Map();
const send = (type) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: [...pts.values()] });
const down = async (id, x, y) => { pts.set(id, { x, y, id }); await send('touchStart'); };
// touchEnd names the finger being lifted; the others stay down
const up = async (id) => { const p = pts.get(id); pts.delete(id); await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [p] }); };
const move = async (moves, ms, steps = 8) => { // moves: {id: [x, y]}
  const from = {}; for (const id in moves) from[id] = { ...pts.get(+id) };
  for (let i = 1; i <= steps; i++) {
    for (const id in moves) { const p = pts.get(+id); p.x = from[id].x + (moves[id][0] - from[id].x) * i / steps; p.y = from[id].y + (moves[id][1] - from[id].y) * i / steps; }
    await send('touchMove'); await page.waitForTimeout(ms / steps);
  }
};
const stats = () => page.evaluate(() => { const m = window.__fb.motion; return { speed: +m.stats.speed.toFixed(2), tricks: m.stats.tricks, last: m.stats.last, h: +(m.pose.height * 1000).toFixed(0), x: +m.x.toFixed(2) }; });
const wait = (ms) => page.waitForTimeout(ms);
const label = () => page.locator('#proto span').textContent();
const shot = (n) => page.screenshot({ path: `${prefix}_${n}.png` });

console.log('A:', await label());
await down(1, 200, 250); await down(2, 640, 250);
await move({ 1: [270, 250], 2: [710, 250] }, 200); await wait(700);
console.log(' roll right', JSON.stringify(await stats())); await shot('A1_roll');
await move({ 1: [270, 340] }, 50, 5); await wait(130);
console.log(' pop (left thumb down)', JSON.stringify(await stats())); await shot('A2_ollie');
await wait(900); await move({ 1: [270, 250] }, 200); await wait(100);
await move({ 1: [270, 340] }, 50, 5); await wait(20); await move({ 2: [710, 160] }, 50, 5); await wait(90);
console.log(' pop + right thumb up', JSON.stringify(await stats())); await shot('A3_kickflip');
await wait(900); await move({ 1: [200, 250], 2: [640, 250] }, 150); await wait(900);
console.log(' thumbs back to centre', JSON.stringify(await stats()));
await up(1); await up(2);

await page.locator('#proto .next').tap(); console.log('B:', await label());
await down(1, 200, 250); await move({ 1: [130, 250] }, 150); await wait(800);
console.log(' roll left', JSON.stringify(await stats()));
await down(2, 640, 220); await move({ 2: [640, 290] }, 220); await shot('B1_crouch'); await move({ 2: [640, 190] }, 60, 5); await wait(130);
console.log(' pull down, flick up', JSON.stringify(await stats())); await shot('B2_ollie');
await wait(900); await move({ 2: [640, 290] }, 220); await move({ 2: [570, 200] }, 60, 5); await wait(150);
console.log(' pull down, flick up-left', JSON.stringify(await stats())); await shot('B3_kickflip');
await wait(900); await move({ 2: [640, 290] }, 220); await move({ 2: [710, 200] }, 60, 5); await wait(150);
console.log(' pull down, flick up-right', JSON.stringify(await stats()));
await up(2); await up(1); await wait(900);

await page.locator('#proto .next').tap(); console.log('C:', await label());
const box = async (name) => { const b = await page.getByRole('button', { name, exact: true }).boundingBox(); return [b.x + b.width / 2, b.y + b.height / 2]; };
let [x, y] = await box('\u25B6'); await down(1, x, y); await wait(800);
console.log(' hold right arrow', JSON.stringify(await stats()));
[x, y] = await box('Ollie'); await down(2, x, y); await wait(300); await up(2); await wait(140);
console.log(' hold and release Ollie', JSON.stringify(await stats())); await shot('C1_ollie');
await wait(900); [x, y] = await box('Kickflip'); await down(2, x, y); await up(2); await wait(170);
console.log(' tap Kickflip', JSON.stringify(await stats())); await shot('C2_kickflip');
await wait(900); [x, y] = await box('Heelflip'); await down(2, x, y); await up(2); await wait(170);
console.log(' tap Heelflip', JSON.stringify(await stats()));
await up(1); await wait(900);

console.log('Keyboard:');
await page.keyboard.down('a'); await wait(700); console.log(' hold A', JSON.stringify(await stats())); await page.keyboard.up('a');
await page.keyboard.down(' '); await wait(250); await page.keyboard.up(' '); await wait(140); console.log(' Space', JSON.stringify(await stats()));
await wait(900); await page.keyboard.press('f'); await wait(170); console.log(' F', JSON.stringify(await stats()));
await wait(900); await page.keyboard.press('ArrowRight'); console.log(' ArrowRight ->', await label(), new URL(page.url()).search);
console.log('LOGS', JSON.stringify(logs));
await browser.close();
