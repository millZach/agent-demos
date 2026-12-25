// Twenty random cuts of every named part, camera facing the cut: node angles.mjs dist out part webgl 800 500
// Opens the page in a real browser on a real graphics card, takes pictures and measures the frame rate.
// node look.mjs <dist> <outdir> <part> [webgl] [width] [height]
import { chromium } from 'playwright-core'; import http from 'http'; import fs from 'fs'; import path from 'path';
const [dist, out, part, mode = 'webgpu', W = '1600', H = '1000'] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json' };
const srv = http.createServer((q, r) => { const f = path.join(dist, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html')); fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); r.end(d); }); }).listen(0);
const chrome = '/root/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome';
const b = await chromium.launch({ executablePath: chrome, headless: true, args: ['--no-sandbox', '--headless=new', '--enable-unsafe-webgpu', '--enable-features=Vulkan,WebGPU', '--use-angle=vulkan', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: +W, height: +H } }), said = []; p.on('console', (m) => said.push(m.type() + ': ' + m.text().slice(0, 600))); p.on('pageerror', (e) => said.push('page error: ' + e.message.slice(0, 600)));
const t0 = Date.now(); await p.goto(`http://localhost:${srv.address().port}/?fps&dpr=1&part=${part}${mode === 'webgl' ? '&webgl' : ''}`);
await p.waitForFunction('window.ready', null, { timeout: 20000 }).catch(() => said.push('NOT READY after 20 s')); console.log('first seen after', Math.round(await p.evaluate('window.shown || 0')), 'ms, complete after', Date.now() - t0, 'ms');
let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647, views = 20;
for (let i = 0; i < views; i++) { const cut = 0.25 + rnd() * 0.5, tilt = Math.asin(rnd() * 2 - 1) * 180 / Math.PI, turn = rnd() * 360 - 180;
  await p.evaluate(`(() => { const o = inside, st = o.state; Object.assign(st, { cut: ${cut}, tilt: ${tilt}, turn: ${turn}, micro: ${i % 5 === 4 ? 1 : 0} }); o.setCut(); const n = o.normal(), c = o.now.centre, s = o.now.size; o.controls.target.copy(c); o.camera.up.set(0, Math.abs(n.y) > 0.98 ? 0 : 1, Math.abs(n.y) > 0.98 ? 1 : 0); o.camera.position.copy(c).addScaledVector(n, s * 0.95).add({ x: s * 0.12, y: s * 0.1, z: 0 }); })()`);
  await p.waitForTimeout(i % 5 === 4 ? 1100 : 450); await p.screenshot({ path: `${out}/angle_${part}_${String(i).padStart(2, '0')}.jpg`, type: 'jpeg', quality: 80 }); }
console.log(part, [...new Set(said)].filter((x) => !/GL Driver/.test(x)).slice(0, 8).join('\n')); await b.close(); srv.close(); process.exit(0);
