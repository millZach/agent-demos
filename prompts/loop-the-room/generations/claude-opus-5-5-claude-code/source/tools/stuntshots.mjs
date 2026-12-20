// Pictures of the four stunts in the real game, at the moment that matters. usage: PW_DIR=<folder with node_modules/playwright-core> node tools/stuntshots.mjs <url> <out-prefix> [names, comma separated] [WxH]
// Names: vac, vacclimb, vacdrive, ball, ballside, balldrive, pail, pour, pourdrive, pile, fall, ramp, rampdrive
import { createRequire } from 'node:module';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const ALL = 'vac,vacclimb,vacdrive,ball,ballside,balldrive,pail,pour,pourdrive,pile,fall,ramp,rampdrive', [url, out, names = ALL, size = '1280x720'] = process.argv.slice(2), [w, h] = size.split('x').map(Number);
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await (await browser.newContext({ viewport: { width: w, height: h } })).newPage(), logs = [];
page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') logs.push(m.text().slice(0, 400)); }); page.on('pageerror', (e) => logs.push('PAGE ERROR ' + e.message)); page.on('response', (r) => { if (r.status() >= 400) logs.push(r.status() + ' ' + r.url()); });
await page.goto(`${url}?auto=1&seed=5&hold=1`);
try { await page.waitForFunction(() => window.__ready, null, { timeout: 60000 }); } catch { console.log('NOT READY', logs); await browser.close(); process.exit(1); }
await page.addStyleTag({ content: 'body > *:not(canvas#view) { display: none !important; }' });
await page.evaluate(() => { const g = window.__g; g.manual = true; g.begin(); for (let i = 0; i < 40; i++) g.advance(1 / 60); });
for (const name of names.split(',')) {
  const said = await page.evaluate((name) => {
    const g = window.__g, { THREE, S, camera } = g, r = S.race, T = r.T, tr = r.track, V = (x, y, z) => new THREE.Vector3(x, y, z), y = r.cars[0];
    const look = (s, from, to, fov) => { const f = tr.frame(s), M = new THREE.Matrix4().makeBasis(f.r, f.u, f.t.clone().negate()).setPosition(f.p); camera.up.set(0, 1, 0); camera.position.copy(V(...from).applyMatrix4(M)); S.focus = V(...to).applyMatrix4(M); camera.lookAt(S.focus); camera.fov = fov; };
    const when = (ok) => { for (let i = 0; i < 4000; i++, r.t += 0.01) if (ok()) return; throw new Error('never: ' + name); }, still = (s) => { S.cs = s; for (let i = 0; i < 90; i++) g.advance(1e-5); };
    const drive = (s, v, ok) => { when(ok); y.mode = 'ground'; y.s = s; y.d = 0; y.v = v; y.fresh = y.safe = 9; S.snap = true; S.cs = undefined; g.advance(1 / 60); for (let i = 0; i < 4; i++) g.advance(1 / 120); };
    const K = T.pail, n = K.rest + K.tip + K.pour + K.hold + K.back; let d = false; r.fell = -1; r.marbles.length = 0; S.slow = 0; S.scale = 1;
    if (name === 'vac') { when(() => r.vac().on && r.vac().way < 0 && r.vac().d < 12 && r.vac().d > 11); still(T.vac.at); look(T.vac.at, [-9, 11, 13], [8, 1, 0], 44); }
    else if (name === 'vacclimb') { when(() => r.vac().on && r.vac().way < 0 && r.vac().d < 7 && r.vac().d > 6.4); still(T.vac.at); look(T.vac.at, [-5, 5, 17], [3, 1.6, 0], 42); }
    else if (name === 'vacdrive') { drive(T.vac.at - 30, 40, () => r.vac().on && r.vac().d < 4 && r.vac().d > 3 && r.vac().way < 0); d = true; }
    else if (name === 'ball') { when(() => r.ball().a > 0.75); still(T.ball.at); look(T.ball.at, [26, 8, 34], [2, 4, 0], 50); }
    else if (name === 'ballside') { when(() => Math.abs(r.ball().a) < 0.04); still(T.ball.at); look(T.ball.at, [-3, 3.2, 11], [0.5, 2.6, 0], 48); }
    else if (name === 'balldrive') { drive(T.ball.at - 34, 44, () => r.ball().a < -0.3 && r.ball().a > -0.45); d = true; }
    else if (name === 'pail') { when(() => r.pail().st === 'rest' && r.pail().k > 0.7); still(K.at); look(K.at, [9, 9, 15], [-5, 5.5, 0], 46); }
    else if (name === 'pour') { when(() => r.pail().st === 'tip'); S.cs = K.at; for (let i = 0; i < 52; i++) g.advance(1 / 60); look(K.at, [9, 8, 15], [-3, 3.5, 0], 50); }
    else if (name === 'pourdrive') { when(() => r.pail().st === 'tip'); for (let i = 0; i < 46; i++) g.advance(1 / 60); const t = r.t; drive(K.at - 30, 38, () => true); void t; d = true; }
    else if (name === 'pile') { still(36); look(36, [14, 13, 20], [-5, 8, 4], 46); }
    else if (name === 'fall') { r.fell = r.t - T.book.fall * 0.62; still(40); look(42, [16, 11, 18], [-3, 5, 2], 50); }
    else if (name === 'ramp') { r.fell = r.t - 2; still(44); look(46, [13, 8, 15], [0, 1, 0], 44); }
    else if (name === 'rampdrive') { r.fell = r.t - 2; drive(22, 43, () => true); r.fell = r.t - 2; d = true; }
    if (!d) { camera.updateProjectionMatrix(); camera.updateMatrixWorld(); } g.draw(); delete S.focus; return `${name}: draws ${g.renderer.info.render.calls}, triangles ${g.renderer.info.render.triangles}`;
  }, name).catch((e) => `${name} FAILED ${e.message.slice(0, 200)}`);
  console.log(said); await page.screenshot({ path: `${out}-${name}.jpg`, quality: 88, type: 'jpeg' });
}
console.log('problems', JSON.stringify([...new Set(logs)])); await browser.close();
