// The board and hand in mid-grind from all the way round, to choose camera angles: one row for each height. usage: node tools/roundshot.mjs <url> <out.jpg> [metres away=0.24] [fov=30]
import { createRequire } from 'node:module';
import { writeFileSync } from 'node:fs';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [url, out, away = '0.24', fov = '30'] = process.argv.slice(2);
const b = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const p = await (await b.newContext({ viewport: { width: 480, height: 300 }, deviceScaleFactor: 1 })).newPage();
p.on('pageerror', (e) => console.log('pageerror', e.message));
await p.goto(url + '?variant=A'); await p.waitForFunction(() => window.__ready || window.__error, null, { timeout: 90000 });
const data = await p.evaluate(async ({ away, fov }) => {
  const fb = __fb, k = fb.skater, I = k.input; fb.state.paused = true; k.steady = true;
  k.respawn({ x: 0.42, z: 0.455, heading: Math.PI / 2 }); fb.rider.ready = false; fb.rig.snap();
  for (let t = 0; t < 1.1; t += 1 / 120) { Object.assign(I, { throttle: 1, steer: 0, lean: 0, crouch: 1 }); fb.step(1 / 120); }
  const sheet = document.createElement('canvas'), W = 480, H = 300, cols = 4; sheet.width = W * cols; sheet.height = H * 6; const x = sheet.getContext('2d'); x.font = '20px sans-serif';
  const q = fb.board.root.position, c = fb.camera, h = k.heading; c.fov = fov; c.updateProjectionMatrix(); let i = 0;
  for (const up of [0.012, 0.09]) for (let a = 0; a < 360; a += 30) {
    // a: degrees from straight ahead of the nose, toward the board's right
    const r = a * Math.PI / 180, f = Math.cos(r), s = Math.sin(r), fx = -Math.sin(h), fz = -Math.cos(h), rx = Math.cos(h), rz = -Math.sin(h);
    c.position.set(q.x + (fx * f + rx * s) * away, q.y + 0.02 + up, q.z + (fz * f + rz * s) * away); c.lookAt(q.x, q.y + 0.03, q.z);
    fb.fx.update(0); fb.draw(); x.drawImage(fb.renderer.domElement, (i % cols) * W, Math.floor(i / cols) * H, W, H);
    x.fillStyle = '#fff'; x.fillText(`${a} right, up ${up * 100} cm`, (i % cols) * W + 8, Math.floor(i / cols) * H + 24); i++;
  }
  return sheet.toDataURL('image/jpeg', 0.85);
}, { away: +away, fov: +fov });
writeFileSync(out, Buffer.from(data.split(',')[1], 'base64')); await b.close();
