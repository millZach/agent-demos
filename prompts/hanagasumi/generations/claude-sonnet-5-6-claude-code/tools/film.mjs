// Film maker's runner: serves world/, drives one headless chromium over a CDP pipe and writes pictures.
// Normally started by tools/film.sh (which holds the the build host render lock). Owner: film maker.
//
//   node tools/film.mjs --out dir [--size 1920x1080] [--samples 12] [--shutter 0.5] [--fps 60] [--q 0.96]
//     --frames a:b[:step]        film frames a..b-1 as f00000.jpg (existing files are skipped: resumable)
//     --times 0,1.5,4            film stills at those film seconds as t_01500.jpg
//     --scout jobs.json          [{label, cam:[x,y,z,tx,ty,tz], fov, t}] free cameras
//     --eval file.js             run an expression after load, write its result to result.json
import http from 'node:http';
import { spawn, execFileSync } from 'node:child_process';
import { readFile, writeFile, mkdir, rm, mkdtemp, rename, stat } from 'node:fs/promises';
import { readFileSync, existsSync } from 'node:fs';
import { tmpdir, freemem } from 'node:os';
import path from 'node:path';

const WINDOWS = process.platform === 'win32';
const o = { out: 'film-out', size: '1920x1080', samples: 12, shutter: 0.5, fps: 60, q: 0.96, quality: 'ultra', ss: 1, root: 'world' };
const argv = process.argv.slice(2);
while (argv.length) {
  const a = argv.shift();
  const next = () => { const v = argv.shift(); if (v === undefined) throw new Error(`${a} needs a value`); return v; };
  if (['--out', '--size', '--frames', '--times', '--scout', '--eval', '--root', '--quality'].includes(a)) o[a.slice(2)] = next();
  else if (['--samples', '--shutter', '--fps', '--q', '--ss'].includes(a)) o[a.slice(2)] = Number(next());
  else if (a === '--sheet-label') o.label = true;
  else throw new Error(`unknown option ${a}`);
}
const [width, height] = o.size.split('x').map(Number);
const log = (...x) => console.error(...x);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.woff2': 'font/woff2', '.png': 'image/png', '.jpg': 'image/jpeg', '.mp3': 'audio/mpeg' };
const root = path.resolve(o.root);
const server = http.createServer(async (req, res) => {
  const rel = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  const file = path.join(root, rel.endsWith('/') ? rel + 'index.html' : rel);
  try {
    if (!file.startsWith(root)) throw new Error('outside');
    const body = await readFile(file);
    res.writeHead(200, { 'content-type': TYPES[path.extname(file)] || 'application/octet-stream', 'cache-control': 'no-store' });
    res.end(body);
  } catch { res.writeHead(404); res.end('not found'); }
});

// ---------- what is left to do (checked before a browser is started) ----------
await mkdir(o.out, { recursive: true });
const exists = async (f) => { try { return (await stat(f)).size > 0; } catch { return false; } };
const jobs = [];
if (o.frames) {
  const [a, b, step = 1] = o.frames.split(':').map(Number);
  for (let i = a; i < b; i += step) {
    const file = path.join(o.out, `f${String(i).padStart(5, '0')}.jpg`);
    if (!(await exists(file))) jobs.push({ file, film: i / o.fps });
  }
}
if (o.times) for (const t of o.times.split(',').map(Number)) jobs.push({ file: path.join(o.out, `t_${String(Math.round(t * 1000)).padStart(5, '0')}.jpg`), film: t });
if (o.scout) for (const j of JSON.parse(readFileSync(o.scout, 'utf8'))) jobs.push({ file: path.join(o.out, `${j.label}.jpg`), scout: j });
if (!jobs.length && !o.eval) { log('film.mjs: nothing to do'); process.exit(0); }

// ---------- browser ----------
const free = () => Number(execFileSync('nvidia-smi', ['--query-gpu=memory.free', '--format=csv,noheader,nounits']).toString().split('\n')[0]);
const ram = () => (WINDOWS ? freemem() / 1048576 : Number(/MemAvailable:\s+(\d+)/.exec(readFileSync('/proc/meminfo', 'utf8'))[1]) / 1024);
for (let waited = 0; free() < 3000 || ram() < 3800; waited += 10) {
  if (waited > 900) { log(`film.mjs: machine stayed busy (GPU free ${free()} MB, RAM free ${ram().toFixed(0)} MB)`); process.exit(88); }
  await sleep(10000);
}
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const profile = await mkdtemp(path.join(tmpdir(), 'fsc-film-'));
const backend = WINDOWS ? ['--use-angle=d3d11', '--force_high_performance_gpu'] : ['--use-angle=vulkan', '--enable-features=Vulkan'];
const executable = process.env.CHROMIUM || (WINDOWS ? ['C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find((p) => existsSync(p)) : '/usr/bin/chromium');
const browser = spawn(executable, ['--headless=new', ...backend, '--ignore-gpu-blocklist', '--enable-gpu', '--remote-debugging-pipe', `--user-data-dir=${profile}`, '--no-first-run',
  '--no-default-browser-check', '--disable-extensions', '--disable-background-networking', '--disable-gpu-watchdog', '--disable-hang-monitor', '--hide-scrollbars', '--mute-audio',
  `--window-size=${width},${height}`, 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe', 'pipe', 'pipe'] });
let tail = '', finished = false;
browser.stderr.on('data', (d) => (tail = (tail + d).slice(-3000)));
browser.on('exit', (code, signal) => { if (!finished) { log(`BROWSER DIED ${code} ${signal || ''}\n${tail}`); rm(profile, { recursive: true, force: true }).finally(() => process.exit(86)); } });
const toBrowser = browser.stdio[3], fromBrowser = browser.stdio[4];
toBrowser.on('error', () => {});
const pending = new Map();
let nextId = 1, buffered = [];
const consoleLines = [];
fromBrowser.on('data', (chunk) => {
  let from = 0, at;
  while ((at = chunk.indexOf(0, from)) !== -1) {
    buffered.push(chunk.subarray(from, at));
    const m = JSON.parse(Buffer.concat(buffered).toString('utf8'));
    buffered = [];
    from = at + 1;
    if (m.id) {
      const p = pending.get(m.id);
      if (!p) continue;
      pending.delete(m.id);
      if (m.error) p.reject(new Error(m.error.message)); else p.resolve(m.result);
    } else if (m.method === 'Runtime.consoleAPICalled' && (m.params.type === 'error' || m.params.type === 'warning')) consoleLines.push(m.params.args.map((a) => a.value ?? a.description ?? a.type).join(' ').slice(0, 600));
    else if (m.method === 'Inspector.targetCrashed') { log('page crashed'); process.exit(86); }
  }
  if (from < chunk.length) buffered.push(chunk.subarray(from));
});
const send = (method, params = {}, sessionId, timeout = 300000) => new Promise((resolve, reject) => {
  const id = nextId++;
  const timer = setTimeout(() => { pending.delete(id); reject(new Error(`${method} timed out`)); }, timeout);
  pending.set(id, { resolve: (v) => { clearTimeout(timer); resolve(v); }, reject: (e) => { clearTimeout(timer); reject(e); } });
  toBrowser.write(JSON.stringify({ id, method, params, sessionId }) + '\0');
});

let code = 0;
try {
  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  const call = (m, p) => send(m, p, sessionId);
  const evaluate = async (expression) => {
    const r = await call('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
    return r.result.value;
  };
  await call('Runtime.enable'); await call('Page.enable'); await call('Inspector.enable');
  await call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
  await call('Page.navigate', { url: `http://127.0.0.1:${server.address().port}/index.html?capture=1&ui=0&quality=${o.quality}&ss=${o.ss}` });
  const started = Date.now();
  for (;;) {
    await sleep(250);
    const s = await evaluate('({ready: !!window.__ready, failed: window.__bootFailed || null, gpu: window.__gpu || null})');
    if (s.gpu && !/NVIDIA/i.test(s.gpu)) { log(`not on the NVIDIA GPU: ${s.gpu}`); process.exitCode = 87; throw new Error('wrong gpu'); }
    if (s.ready) break;
    if (s.failed) throw new Error(s.failed);
    if (Date.now() - started > 300000) throw new Error('not ready after 300 s');
  }
  log(`ready in ${((Date.now() - started) / 1000).toFixed(1)} s; ${jobs.length} pictures to make`);
  await evaluate(`import('./src/film/render.js').then((m) => m.install({ width: ${width}, height: ${height} }))`);
  if (o.eval) {
    const result = await evaluate(readFileSync(o.eval, 'utf8'));
    await writeFile(path.join(o.out, 'result.json'), JSON.stringify(result, null, 1));
    log('eval result written');
  }
  let done = 0;
  const t0 = Date.now();
  for (const job of jobs) {
    const opts = JSON.stringify({ samples: o.samples, shutter: o.shutter, fps: o.fps, q: o.q });
    const url = await evaluate(job.scout ? `window.__film.scout(${JSON.stringify(job.scout)}, ${opts})` : `window.__film.frame(${job.film}, ${opts})`);
    await writeFile(job.file + '.part', Buffer.from(url.split(',')[1], 'base64'));
    await rename(job.file + '.part', job.file);
    done++;
    if (done % 50 === 0 || done === jobs.length) log(`  ${done}/${jobs.length}  ${((Date.now() - t0) / done).toFixed(0)} ms each`);
  }
  const errors = await evaluate('window.__errors');
  if (errors.length) { code = 2; log(`${errors.length} page error(s):`); errors.slice(0, 10).forEach((e) => log('  - ' + e.slice(0, 600))); }
} catch (e) {
  log(`film.mjs FAILED: ${e.message}`);
  consoleLines.slice(0, 20).forEach((l) => log(l));
  code = process.exitCode || 2;
}
finished = true;
browser.kill('SIGTERM');
await Promise.race([new Promise((r) => (browser.exitCode !== null ? r() : browser.once('exit', r))), sleep(5000)]);
if (browser.exitCode === null) browser.kill('SIGKILL');
server.close();
await rm(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }).catch(() => {});
process.exit(code);
