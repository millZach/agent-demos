// Pictures the menu needs, taken from the game itself. usage: node tools/menushots.mjs <url> <out-dir> decks|angles|looks
//   decks: the board from below with each look's graphic, clear background (DECKS=pencil,cat,... for others, see src/decks.js). angles: the menu camera from all round, to choose one. looks: one still per look.
import { createRequire } from 'node:module';
import { writeFile, mkdir } from 'node:fs/promises';
const require = createRequire(process.env.PW_DIR + '/');
const { chromium } = require('playwright-core');
const [url, out, ...what] = process.argv.slice(2);
await mkdir(out, { recursive: true });
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const logs = [];
async function open(w, h, scale = 1) {
  const page = await (await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: scale })).newPage();
  page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
  page.on('console', (m) => { if (m.type() === 'error') logs.push(m.text().slice(0, 300)); });
  await page.goto(url); await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 });
  const err = await page.evaluate(() => window.__error || null); if (err) { console.log('INIT ERROR', err); await browser.close(); process.exit(1); }
  return page;
}
const frames = (page, n = 3) => page.evaluate((n) => new Promise((r) => { const f = () => (n-- ? requestAnimationFrame(f) : r()); f(); }), n);

if (what.includes('decks')) {
  const page = await open(400, 400);
  for (const key of process.env.DECKS ? process.env.DECKS.split(',') : ['A', 'B', 'C']) {
    const data = await page.evaluate(async (key) => {
      const { THREE, board } = window.__fb, { HDRLoader } = await import('three/addons/loaders/HDRLoader.js');
      const r = new THREE.WebGLRenderer({ alpha: true, antialias: true, preserveDrawingBuffer: true });
      r.setPixelRatio(1); r.setSize(460, 1430); r.toneMapping = THREE.NeutralToneMapping; r.toneMappingExposure = 1.15; r.shadowMap.enabled = true;
      const hdr = await new HDRLoader().loadAsync('./assets/tex/park_A_env.hdr'); hdr.mapping = THREE.EquirectangularReflectionMapping;
      const s = new THREE.Scene(); s.environment = new THREE.PMREMGenerator(r).fromEquirectangular(hdr).texture; s.environmentIntensity = 0.5;
      const t = await new THREE.TextureLoader().loadAsync('./assets/tex/' + (await import('./src/decks.js')).deckOf(key).tex);
      t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = 8;
      const m = board.model.clone(); m.position.set(0, 0, 0);
      m.traverse((o) => { if (o.isMesh) { o.material = o.material.clone(); if (o.material.name === 'deck_bottom') { o.material.map = t; o.material.clearcoat = 0.25; } } });
      const g = new THREE.Group(); g.add(m); s.add(g);
      const L = board.info.length, h = L * 1.045, w = h * 460 / 1430, cam = new THREE.OrthographicCamera(-w / 2, w / 2, h / 2, -h / 2, 0.01, 1);
      cam.position.set(0, -0.3, 0); cam.up.set(0, 0, -1); cam.lookAt(0, 0, 0);
      const sun = new THREE.DirectionalLight(0xfffaf4, 2.7); sun.position.set(-0.12, -0.3, -0.16); sun.castShadow = true; Object.assign(sun.shadow.camera, { left: -0.07, right: 0.07, top: 0.07, bottom: -0.07, near: 0.1, far: 0.6 }); sun.shadow.mapSize.set(2048, 2048); sun.shadow.radius = 4; sun.shadow.normalBias = 0.0002; s.add(sun);
      r.render(s, cam);
      const d = r.domElement.toDataURL('image/png'); r.dispose(); r.forceContextLoss();
      return d;
    }, key);
    await writeFile(`${out}/deck_${key}.png`, Buffer.from(data.split(',')[1], 'base64'));
  }
  await page.close();
}

if (what.includes('angles') || what.includes('looks')) {
  const still = what.includes('looks');
  const page = await open(still ? 640 : 844, still ? 640 : 390, still ? 2 : 1);
  await page.addStyleTag({ content: '#menu, #hud, #open-menu, #hint, #play, #load { opacity: 0 !important; transition: none !important; }' });
  for (const key of ['A', 'B', 'C']) {
    const t = await page.evaluate(async (key) => { const t0 = performance.now(); const fb = window.__fb; fb.menu.open || fb.menu.show(); if (fb.variant !== key) await fb.changeLook(key, () => true); return Math.round(performance.now() - t0); }, key);
    console.log(key, 'swap', t, 'ms', JSON.stringify(await page.evaluate(() => window.__fb.renderer.info.memory)));
    await page.evaluate(() => { document.getElementById('veil').style.display = 'none'; });
    if (still) {
      // a kickflip, a moment at a time, to choose one for each window
      await page.evaluate(() => { const fb = window.__fb; fb.state.paused = true; fb.menu.it.shot = { turn: 5.15, aside: 0.004, dist: 0.22, lift: 0.004 }; fb.state.time = 0; for (let i = 0; i < 240; i++) fb.step(1 / 120); fb.play.trick('kickflip'); fb.skater.input.flick = 'kickflip'; });
      for (let t = 4; t <= 44; t += 4) { await page.evaluate(() => { for (let i = 0; i < 4; i++) window.__fb.step(1 / 120); }); await frames(page); await page.screenshot({ path: `${out}/flip_${key}_${t}.png` }); }
    }
    for (const turn of still ? [] : [0.5, 1.2, 1.9, 2.6, 3.3, 4.0, 4.7, 5.4]) {
      await page.evaluate((turn) => { const fb = window.__fb; fb.state.paused = true; fb.menu.it.shot = turn !== null ? { turn, aside: 0 } : { turn: 5.15, aside: 0.004, dist: 0.2 }; fb.state.time = 0; for (let i = 0; i < 60; i++) { fb.step(1 / 120); } }, turn);
      await frames(page);
      await page.screenshot({ path: still ? `${out}/look_${key}.png` : `${out}/angle_${key}_${turn}.png` });
    }
    await page.evaluate(() => { window.__fb.state.paused = false; });
  }
  await page.close();
}
console.log('LOGS', JSON.stringify(logs));
await browser.close();
