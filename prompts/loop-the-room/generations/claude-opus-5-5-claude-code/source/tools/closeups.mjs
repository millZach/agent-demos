// Close pictures of single models inside the real game, with nothing written on screen. usage: PW_DIR=<folder with node_modules/playwright-core> node tools/closeups.mjs <url> <out-prefix> [names, comma separated] [WxH]
// Names: the six cars (you, muscle, bug, toast, van, night, add -back, -side or -front), cat, catface, paw, shark, sharkside, sharkshut, booster, gate, pickup, marbles, wheel
import { createRequire } from 'node:module';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const CARS = ['you', 'muscle', 'bug', 'toast', 'van', 'night'];
const [url, out, names = [...CARS, 'cat', 'catface', 'shark', 'booster', 'gate', 'pickup'].join(','), size = '1280x720'] = process.argv.slice(2), [w, h] = size.split('x').map(Number);
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await (await browser.newContext({ viewport: { width: w, height: h } })).newPage(), logs = [];
page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') logs.push(m.text().slice(0, 400)); }); page.on('pageerror', (e) => logs.push('PAGE ERROR ' + e.message)); page.on('response', (r) => { if (r.status() >= 400) logs.push(r.status() + ' ' + r.url()); });
await page.goto(`${url}?auto=1&seed=5&hold=1`);
try { await page.waitForFunction(() => window.__ready, null, { timeout: 60000 }); } catch { console.log('NOT READY', logs); await browser.close(); process.exit(1); }
await page.addStyleTag({ content: 'body > *:not(canvas#view) { display: none !important; }' });
await page.evaluate(() => { const g = window.__g; g.manual = true; g.begin(); for (let i = 0; i < 40; i++) g.advance(1 / 60); });
for (const name of names.split(',')) {
  await page.evaluate(([name, CARS]) => {
    const g = window.__g, { THREE, S, camera, cars, world } = g, r = S.race, tr = r.track, V = (x, y, z) => new THREE.Vector3(x, y, z), [kind, side] = name.split('-'), i = CARS.indexOf(kind);
    const look = (o, from, to, fov) => { const f = tr.frame(o), M = new THREE.Matrix4().makeBasis(f.r, f.u, f.t.clone().negate()).setPosition(f.p); camera.up.copy(f.u); camera.position.copy(V(...from).applyMatrix4(M)); S.focus = V(...to).applyMatrix4(M); camera.lookAt(S.focus); camera.fov = fov; };
    cars.forEach((c, k) => { c.g.visible = true; });
    if (i >= 0) {
      const c = r.cars[i], from = { back: [1.5, 1.5, 3.6], side: [-4.4, 1.0, -0.1], front: [0.9, 1.0, -3.9] }[side] || [-2.5, 1.7, -3.3];
      cars.forEach((q, k) => { q.g.visible = k === i; }); const M = cars[i].g.matrixWorld.copy(cars[i].g.matrix); camera.up.set(0, 1, 0); camera.position.copy(V(...from).applyMatrix4(M)); S.focus = V(0, kind === 'van' || kind === 'toast' ? 0.85 : 0.45, 0).applyMatrix4(M); camera.lookAt(S.focus); camera.fov = kind === 'van' ? 40 : 34;
    } else if (kind === 'cat' || kind === 'catface') {
      const p = world.userData.cat.position; camera.up.set(0, 1, 0); if (kind === 'cat') { camera.position.set(p.x + 30, p.y + 15, p.z - 30); S.focus = V(p.x, p.y + 11, p.z - 4); camera.fov = 42; } else { camera.position.set(p.x - 5, p.y + 20, p.z - 30); S.focus = V(p.x, p.y + 21, p.z - 7); camera.fov = 34; } camera.lookAt(S.focus);
    } else if (kind === 'paw') look(tr.tagS.cat, [-3, 5, 14], [5, 1.5, 0], 45);
    else if (kind === 'shark') look(tr.tagS.shark + 3.6, [-7, 6, 26], [0, 4, 4], 42);
    else if (kind === 'sharkside') look(tr.tagS.shark + 3.6, [26, 9, 10], [0, 4, 0], 42);
    else if (kind === 'booster') look(r.pads.find((p) => p.wheels).s, [-8, 7, 19], [0, 3.6, 0], 48);
    else if (kind === 'gate') look(tr.tagS.start, [-5, 5, 17], [0, 5, 0], 48);
    else if (kind === 'pickup') { const b = r.boxes[0]; look(b.s, [b.d - 1.6, 2.2, 4.2], [b.d, 1, 0], 40); }
    camera.updateProjectionMatrix(); camera.updateMatrixWorld(); g.draw(); delete S.focus;
  }, [name, CARS]);
  await page.screenshot({ path: `${out}-${name}.jpg`, quality: 90, type: 'jpeg' });
}
console.log('problems', JSON.stringify([...new Set(logs)])); await browser.close();
