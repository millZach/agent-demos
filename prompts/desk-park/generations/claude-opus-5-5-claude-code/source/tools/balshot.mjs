// Pictures of a grind being balanced: leaning a little, nearly gone, and a strip of the board tipping off. One page per look, side by side in the one browser.
// usage: node tools/balshot.mjs <url> <out-folder> [x,z,heading of the start on the rail=0.1,0.375,90] [WxH=844x390]
import { createRequire } from 'node:module';
import { mkdirSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [url, out, at = '', size = '844x390'] = process.argv.slice(2); mkdirSync(out, { recursive: true });
const [w, h] = size.split('x').map(Number), q = url.includes('?') ? '&' : '?';
const b = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
await Promise.all(['A', 'B', 'C'].map(async (look) => {
  const p = await (await b.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1.5 })).newPage(); p.on('pageerror', (e) => console.log(look, 'pageerror', e.message)); p.on('console', (m) => { if (m.type() === 'error') console.log(look, m.text()); });
  await p.goto(`${url}${q}variant=${look}`); await p.waitForFunction(() => window.__ready || window.__error, null, { timeout: 90000 });
  const pose = (style, lean, secs) => p.evaluate(({ style, lean, secs, at }) => {
    const fb = __fb, k = fb.skater, I = k.input; fb.state.paused = true; fb.coach._next();
    let r = k.terrain.rails.map((r) => ({ r, len: Math.hypot(r.b[0] - r.a[0], r.b[1] - r.a[1]) })).sort((a, b) => b.len - a.len)[0];
    if (at) { const [x, z] = at.split(',').map(Number); const d = (q) => Math.hypot((q.r.a[0] + q.r.b[0]) / 2 - x, (q.r.a[1] + q.r.b[1]) / 2 - z); r = k.terrain.rails.map((r) => ({ r, len: Math.hypot(r.b[0] - r.a[0], r.b[1] - r.a[1]) })).sort((a, b) => d(a) - d(b))[0]; }
    const ux = (r.r.b[0] - r.r.a[0]) / r.len, uz = (r.r.b[1] - r.r.a[1]) / r.len, s = ux > 0 ? r.r.b : r.r.a, g = ux > 0 ? -1 : 1; // ridden right to left, as from the start
    k.respawn({ x: s[0] + ux * g * 0.02, z: s[1] + uz * g * 0.02, heading: Math.atan2(-ux * g, -uz * g) }); k.pos.y = ux > 0 ? r.r.yb : r.r.ya; k.speed = 0.4;
    Object.assign(I, { throttle: 1, steer: style === 'board' ? -1 : 0, lean: style === 'five0' ? -0.7 : 0, crouch: 0 });
    fb.score.on({ type: 'trick', key: 'kickflip', name: 'Kickflip', peak: 0.05 });
    k._lockRail(k._railNear(0.03, 0.7), I); fb.rig.snap(); window.__hold = lean;
    for (let t = 0; t < secs && k.rail; t += 1 / 120) { if (t > 0.2) I.steer = 0; k.rail.bal = lean * Math.min(1, t / 0.3); k.rail.balV = 0; fb.step(1 / 120); fb.balance.update(1 / 120); fb.hud.update(1 / 120); }
    fb.draw();
  }, { style, lean, secs, at });
  for (const [n, style, lean] of [[1, 'board', -0.4], [2, 'fifty', 0.4], [3, 'board', -0.85], [4, 'fifty', 0.85]]) { await pose(style, lean, 0.45); await p.waitForTimeout(260); await p.screenshot({ path: `${out}/${look}_${n}.png` }); }
  await pose('fifty', 0.97, 0.4); // and over
  for (let i = 0; i < 8; i++) { await p.evaluate((i) => { const fb = __fb; if (!i) fb.skater.rail.bal = 1.01; for (let n = 0; n < (i ? 6 : 1); n++) { fb.step(1 / 120); fb.balance.update(1 / 120); fb.hud.update(1 / 120); } fb.draw(); }, i); await p.waitForTimeout(40); await p.screenshot({ path: `${out}/${look}_fall${i}.png` }); }
}));
await b.close();
for (const look of ['A', 'B', 'C']) {
  execFileSync('ffmpeg', ['-v', 'error', '-y', ...[1, 2, 3, 4].flatMap((n) => ['-i', `${out}/${look}_${n}.png`]), '-filter_complex', '[0][1]hstack[a];[2][3]hstack[b];[a][b]vstack,scale=1700:-2', `${out}/${look}_sheet.jpg`]);
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', `${out}/${look}_fall%d.png`, '-vf', 'scale=640:-2,tile=4x2', '-frames:v', '1', `${out}/${look}_fall.jpg`]);
}
console.log('wrote', out);
