// Clean 2560 x 1440 stills of named views: node stills.mjs dist out "part:view,part:view:micro"
import { chromium } from 'playwright-core'; import http from 'http'; import fs from 'fs'; import path from 'path';
const [dist, out, part, mode = 'webgpu', W = '1600', H = '1000'] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json' };
const srv = http.createServer((q, r) => { const f = path.join(dist, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html')); fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); r.end(d); }); }).listen(0);
const chrome = '/root/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome';
const b = await chromium.launch({ executablePath: chrome, headless: true, args: ['--no-sandbox', '--headless=new', '--enable-unsafe-webgpu', '--enable-features=Vulkan,WebGPU', '--use-angle=vulkan', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: 2560, height: 1440 } }); let was = '';
for (const w of part.split(';')) { const [name, view, m] = w.split(':'); if (name !== was) { await p.goto(`http://localhost:${srv.address().port}/?clean&dpr=1&webgl&part=${name}`); await p.waitForFunction('window.ready', null, { timeout: 30000 }); was = name; }
  await p.evaluate(`(() => { const v = inside.now.info.views.find((x) => x.name === ${JSON.stringify(view)}); inside.state.micro = ${m ? 1 : 0}; inside.go(v, 0.05); })()`); await p.waitForTimeout(m ? 1500 : 900); await p.screenshot({ path: `${out}/${name}_${view.replaceAll(' ', '_')}${m ? '_micro' : ''}.jpg`, type: 'jpeg', quality: 92 }); console.log(w); }
await b.close(); srv.close(); process.exit(0);
