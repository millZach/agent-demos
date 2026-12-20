// The rails and ledge beside stairs, seen the way the player does from the foot of the big stairs and then from the side, close up. usage: node tools/railpics.mjs <url> <out.jpg> [look=A]
import { createRequire } from 'node:module';
import { writeFileSync } from 'node:fs';
const { chromium } = createRequire(process.env.PW_DIR + '/')('playwright-core');
const [url, out, look = 'A'] = process.argv.slice(2), W = 1280, H = 636;
const b = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] }), p = await (await b.newContext({ viewport: { width: W, height: H } })).newPage(), logs = [];
p.on('pageerror', (e) => logs.push(e.message)); p.on('console', (m) => { if (m.type() === 'error') logs.push(m.text()); });
await p.goto(`${url}?variant=${look}`); await p.waitForFunction(() => window.__ready || window.__error, null, { timeout: 90000 });
const r = await p.evaluate(({ W, H }) => {
  const fb = __fb, k = fb.skater, I = k.input, cam = fb.camera, c = document.createElement('canvas'), g = c.getContext('2d'); c.width = W * 2; c.height = H * 3; fb.state.paused = true; let n = 0;
  const put = () => { fb.draw(); g.drawImage(fb.renderer.domElement, (n % 2) * W, Math.floor(n / 2) * H); n++; };
  const stand = (x, z, h) => { k.respawn({ x, z, heading: h * Math.PI / 180 }); fb.rider.ready = false; fb.rig.snap(); Object.assign(I, { throttle: 0, steer: 0, lean: 0, crouch: 0 }); for (let i = 0; i < 90; i++) fb.step(1 / 120); };
  stand(0.24, -0.16, 0); put(); // where the fault was reported from
  const see = (from, to, fov) => { cam.position.set(...from); cam.lookAt(...to); cam.fov = fov; cam.updateProjectionMatrix(); cam.updateMatrixWorld(); fb.board.root.position.set(to[0], to[1], to[2]); fb.board.root.visible = fb.hand.root.visible = false; put(); };
  stand(0.9, 0.3, 0);
  see([0.16, 0.2, -0.20], [0.42, 0.13, -0.34], 40); see([0.18, 0.16, -0.36], [0.42, 0.145, -0.40], 26); see([0.80, 0.18, -0.2], [0.558, 0.13, -0.34], 40); see([-0.02, 0.15, 0.50], [-0.02, 0.085, 0.265], 46); see([0.42, 0.21, 0.02], [0.45, 0.12, -0.36], 40);
  return c.toDataURL('image/jpeg', 0.9);
}, { W, H });
writeFileSync(out, Buffer.from(r.split(',')[1], 'base64')); console.log(look, 'LOGS', JSON.stringify(logs)); await b.close();
