// node cost.mjs dist <part>: which layers and copies cost frame rate. Each setting is measured for 1.5 s.
import { chromium } from 'playwright-core'; import http from 'http'; import fs from 'fs'; import path from 'path';
const [dist, part] = process.argv.slice(2), types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json' };
const srv = http.createServer((q, r) => { const f = path.join(dist, q.url.split('?')[0].replace(/\/$/, '/index.html')); fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); r.end(d); }); }).listen(0);
const b = await chromium.launch({ executablePath: '/root/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome', headless: true, args: ['--no-sandbox', '--headless=new', '--use-angle=vulkan', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: 1600, height: 1000 } }); await p.goto(`http://localhost:${srv.address().port}/?fps&dpr=1&webgl&part=${part}`); await p.waitForFunction('window.ready', null, { timeout: 30000 });
const run = async (name, f) => { await p.evaluate(f); await p.waitForTimeout(500); const r = await p.evaluate(`new Promise((ok) => { let n = 0, t0 = performance.now(), js = 0; const f = (t) => { n++; if (performance.now() - t0 > 1500) { const i = inside.renderer.info; ok([Math.round(n / (performance.now() - t0) * 1000), i.render.drawCalls, Math.round(i.render.triangles / 1000) + 'k']); } else requestAnimationFrame(f); }; f(); })`); console.log(name.padEnd(28), r.join('  ')); };
console.log('setting                      pictures/s  draws  triangles');
await run('whole', 'inside.go(inside.now.info.views?.[0] || {}, 0.05)'); await run('last view', 'inside.go((inside.now.info.views || [{}]).at(-1), 0.05)');
await run('no copies', 'inside.state.crowd = 0; inside.setCrowd()'); await run('copies only', 'inside.state.crowd = 1; inside.now.group.children.forEach((o) => { if (o.isMesh) o.visible = false; })');
await run('layers, half size', 'inside.now.group.children.forEach((o) => { if (o.isMesh) o.visible = true; }); inside.renderer.setPixelRatio(0.5)'); await run('no shadows', 'inside.renderer.setPixelRatio(1); inside.renderer.shadowMap.enabled = false');
await run('nothing', 'inside.now.group.visible = false'); await b.close(); srv.close(); process.exit(0);
