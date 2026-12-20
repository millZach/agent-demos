// Close-ups of the skin between the middle and ring knuckles through one line of lines.json, three ways: as played, without shadows, and with the
// inside of the skin painted red (red showing means the mesh is turned through itself). Ends with how far apart the two sides of the fold are.
// MODES may also hold noshadow (the skin as played, but nothing casts on it). TILE=480 makes each picture bigger. AT=index1,thumb2 looks between two other bones. SIZE=200x170 is the part of the picture shown.
// usage: node tools/webcheck.mjs <url> <line-name> <out.jpg> <from-secs> <to-secs> [frames=8]
import { createRequire } from 'node:module';
import { readFile, mkdtemp, rm } from 'node:fs/promises';
import { execFileSync } from 'node:child_process';
import os from 'node:os'; import path from 'node:path';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [url, name, out, t0, t1, frames = 8] = process.argv.slice(2);
const MODES = (process.env.MODES || 'play,plain,red').split(','); // also front (the lit side casts), shrink1.5 (the shadow is cast by a hand 1.5 mm thinner)
const ln = JSON.parse(await readFile(new URL('./lines.json', import.meta.url), 'utf8')).find((l) => l.name === name);
const AT = (process.env.AT || 'middle1,ring1').split(','), [CW, CH] = (process.env.SIZE || '200x170').split('x').map(Number);
const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await (await browser.newContext({ viewport: { width: 844, height: 390 }, deviceScaleFactor: 2 })).newPage();
page.on('pageerror', (e) => console.log('pageerror: ' + e.message));
await page.goto(url); await page.waitForFunction(() => window.__ready || window.__error, null, { timeout: 60000 }); await page.waitForTimeout(600);
await page.addStyleTag({ content: '#hint,#hud,#open-menu,.zone{display:none!important}' });
const dir = await mkdtemp(path.join(os.tmpdir(), 'web-')), N = +frames;
await page.evaluate((ln) => {
  const fb = window.__fb, k = fb.skater, T = fb.THREE; fb.state.paused = true;
  k.respawn({ x: ln.start[0], z: ln.start[1], heading: ln.start[2] * Math.PI / 180 }); fb.rider.ready = false; fb.rig.snap(); window.__line = { ph: 0, i: 0, t: 0 };
  window.__skin = fb.hand.meshes.map((m) => m.material); window.__depth = fb.hand.meshes.map((m) => m.customDepthMaterial);
  const red = new T.MeshLambertMaterial({ color: 0xffffff, side: T.DoubleSide, emissive: 0x333333 });
  red.onBeforeCompile = (s) => { s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', 'if (!gl_FrontFacing) outgoingLight = vec3(1.0, 0.0, 0.0);\n#include <opaque_fragment>'); };
  window.__red = red;
}, ln);
for (let n = 0; n < N; n++) {
  const until = +t0 + (n * (t1 - t0)) / Math.max(1, N - 1);
  const at = await page.evaluate(({ ln, until, AT }) => {
    const fb = window.__fb, k = fb.skater, L = window.__line;
    while (L.t < until && L.ph < ln.phases.length) {
      const ph = ln.phases[L.ph], i = L.i;
      k.input.throttle = ph.throttle ?? 1; k.input.steer = ph.steer ?? 0; k.input.lean = ph.lean ?? 0; k.input.crouch = ph.hold ? 1 : 0;
      if (i === 0 && ph.pop) { k.input.pop = true; k.input.popPower = ph.pop; }
      if (i === 0 && ph.flick) { k.input.pop = true; k.input.popPower = 0.8; }
      if (i < 24 && ph.flick) k.input.flick = ph.flick;
      fb.step(1 / 120); L.t += 1 / 120; if (++L.i >= ph.secs * 120) { L.ph++; L.i = 0; }
    }
    const v = fb.hand.bones[AT[0]].getWorldPosition(new fb.THREE.Vector3()).lerp(fb.hand.bones[AT[1]].getWorldPosition(new fb.THREE.Vector3()), 0.5).project(fb.camera);
    return [(v.x + 1) * 422, (1 - v.y) * 195];
  }, { ln, until, AT });
  const clip = { width: CW, height: CH, x: Math.max(0, Math.min(844 - CW, at[0] - CW / 2)), y: Math.max(0, Math.min(390 - CH, at[1] - CH * 0.4)) };
  for (const [m, mode] of MODES.entries()) {
    await page.evaluate((mode) => { const fb = window.__fb; fb.hand.meshes.forEach((h, i) => { h.material = mode === 'red' ? window.__red : window.__skin[i]; h.receiveShadow = mode !== "plain" && mode !== "red" && mode !== "noshadow"; h.material.shadowSide = mode === 'front' ? fb.THREE.FrontSide : null;
      if (mode.startsWith('shrink')) { const d = new fb.THREE.MeshDepthMaterial(), by = (+mode.slice(6) / 1000).toFixed(5); d.onBeforeCompile = (s) => { s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\ntransformed -= normalize( normal ) * ' + by + ';'); }; d.customProgramCacheKey = () => mode; h.customDepthMaterial = d; } else h.customDepthMaterial = window.__depth[i];
      h.material.needsUpdate = true; }); fb.draw(); }, mode);
    await page.screenshot({ path: path.join(dir, `f${String(m * N + n).padStart(3, '0')}.png`), clip });
  }
}
await browser.close();
execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', path.join(dir, 'f%03d.png'), '-vf', `scale=${process.env.TILE || 240}:-1,tile=${N}x${MODES.length}`, '-frames:v', '1', '-q:v', '3', out]);
await rm(dir, { recursive: true }); console.log('wrote', out);
