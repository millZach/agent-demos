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
const shot = async (name, f, wait = 700) => { await p.evaluate(f); await p.waitForTimeout(wait); await p.screenshot({ path: `${out}/${part}_${mode}_${name}.jpg`, type: 'jpeg', quality: 88, timeout: 12000 }).catch((e) => console.log('no picture', name)); console.log(name, await p.evaluate('document.getElementById("fps").textContent'), 'sharp', await p.evaluate('inside.sharp.toFixed(2)')); };
const set = (o) => `Object.assign(inside.state, ${JSON.stringify(o)}); inside.setCut(); inside.setCrowd()`;
const views = await p.evaluate('(inside.now.info.views || []).map((v) => v.name)'), want = process.argv[8]?.split(',');
if (!want || want.includes('views')) for (let i = 0; i < views.length; i++) await shot('v' + i, `inside.go(inside.now.info.views[${i}], 0.05)`, 1100);
if (!want || want.includes('micro')) { await shot('micro', set({ micro: 1, ...(views.length ? {} : { cut: 0.5 }) }), 1100); await p.evaluate(set({ micro: 0 })); }
if (!want || want.includes('tilted')) await shot('tilted', set({ cut: 0.45, tilt: 35, turn: 50, micro: 0 }));
console.log([...new Set(said)].filter((s) => !/GL Driver/.test(s)).slice(0, 12).join('\n')); await b.close(); srv.close(); process.exit(0);
