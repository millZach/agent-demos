// Serves world/, drives one headless chromium on the NVIDIA GPU over a CDP pipe, writes PNGs.
// Use tools/shot.sh: it runs this on the build host (Linux, Vulkan) or, with --laptop, on the Windows laptop (Edge or Chrome, D3D11).
// No npm dependencies. If this process dies, the browser sees the pipe close and exits.
import http from 'node:http';
import { spawn, execFileSync } from 'node:child_process';
import { readFile, writeFile, mkdir, rm, mkdtemp } from 'node:fs/promises';
import { readFileSync, existsSync, openSync, writeSync, closeSync, unlinkSync } from 'node:fs';
import { tmpdir, freemem } from 'node:os';
import path from 'node:path';

const EXIT = { errors: 2, browserDied: 86, noGpu: 87, noResources: 88 };
const WINDOWS = process.platform === 'win32';
const opts = { views: [], cams: [], t: [0], size: '1920x1080', quality: 'high', ss: 1, bench: true, wait: 900, minGpu: 3000, minRam: 3000, out: 'out' };
const argv = process.argv.slice(2);
while (argv.length) {
  const a = argv.shift();
  const next = () => { const v = argv.shift(); if (v === undefined) throw new Error(`${a} needs a value`); return v; };
  if (a === '--out') opts.out = next();
  else if (a === '--cam') {
    const v = next();
    const [label, nums] = v.includes('=') ? v.split('=') : [`cam${opts.cams.length + 1}`, v];
    const cam = nums.split(',').map(Number);
    if (cam.length !== 6 || !cam.every(Number.isFinite)) throw new Error(`--cam wants label=x,y,z,tx,ty,tz, got ${v}`);
    opts.cams.push({ label: label.replace(/[^\w-]/g, '_'), cam });
  } else if (a === '--t') opts.t = next().split(',').map(Number);
  else if (a === '--size') opts.size = next();
  else if (a === '--only') opts.only = next();
  else if (a === '--skip') opts.skip = next();
  else if (a === '--quality') opts.quality = next();
  else if (a === '--ss') opts.ss = Number(next());
  else if (a === '--fov') opts.fov = Number(next());
  else if (a === '--jpg') opts.jpg = true;
  else if (a === '--no-bench') opts.bench = false;
  else if (a === '--live') opts.live = true;
  else if (a === '--laptop') opts.laptop = true;
  else if (a === '--root') opts.root = next(); // serve another copy of world/ (to compare before and after)
    else if (a === '--peek') opts.peek = Number(next()); // also picture the page this many ms after opening it (loading screen)
    else if (a === '--sub') opts.sub = next(); // serve the world from /<name>/, as GitHub Pages does
  else if (a === '--motion') opts.motion = true; // real page, moving camera: frame times per view
  else if (a === '--frames') opts.frames = Number(next());
  else if (a === '--uncapped') opts.uncapped = true; // no vsync, so live numbers show headroom
  else if (a === '--dpr') opts.dpr = Number(next()); // device scale factor of the pretend screen
  else if (a === '--evalfile') opts.eval = readFileSync(next(), 'utf8');
  else if (a === '--wait') opts.wait = Number(next());
  else if (a === '--eval') opts.eval = next();
  else if (a.startsWith('--')) throw new Error(`unknown option ${a}`);
  else opts.views.push(a);
}
const [width, height] = opts.size.split('x').map(Number);
if (!opts.views.length && !opts.cams.length) opts.views.push('hero');

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const log = (...a) => console.error(...a);

// ---------- wait for room on a shared machine ----------
/** Other headless browsers on the laptop (somebody else's run): wait for them, one at a time. */
function otherHeadless() {
  if (!WINDOWS) return 0;
  const query = "@(Get-CimInstance Win32_Process -Filter \"Name='chrome.exe' or Name='msedge.exe'\" | Where-Object { $_.CommandLine -match '--headless' -and $_.CommandLine -notmatch '--type=' }).Count";
  return Number(execFileSync('powershell', ['-NoProfile', '-Command', query]).toString().trim()) || 0;
}
function headroom() {
  const gpu = Number(execFileSync('nvidia-smi', ['--query-gpu=memory.free', '--format=csv,noheader,nounits']).toString().split('\n')[0]);
  const ram = WINDOWS ? freemem() / 1048576 : Number(/MemAvailable:\s+(\d+)/.exec(readFileSync('/proc/meminfo', 'utf8'))[1]) / 1024;
  return { gpu, ram: Math.round(ram) };
}
async function waitForRoom() {
  const start = Date.now();
  let told = 0;
  for (;;) {
    const h = headroom();
    const others = otherHeadless();
    if (h.gpu >= opts.minGpu && h.ram >= opts.minRam && !others) {
      log(`room: ${h.gpu} MiB GPU free, ${h.ram} MB RAM available`);
      return;
    }
    const waited = (Date.now() - start) / 1000;
    if (waited > opts.wait) {
      log(`GAVE UP after ${Math.round(waited)} s: this machine is busy (${others} other headless browser(s); GPU free ${h.gpu} MiB, need ${opts.minGpu}; RAM available ${h.ram} MB, need ${opts.minRam}). Another job is using it. Try again later.`);
      process.exit(EXIT.noResources);
    }
    if (waited >= told) { log(`waiting for room: ${others} other headless browser(s), GPU free ${h.gpu} MiB (need ${opts.minGpu}), RAM ${h.ram} MB (need ${opts.minRam})...`); told += 60; }
    await sleep(5000);
  }
}

// ---------- static server ----------
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.woff2': 'font/woff2', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.wasm': 'application/wasm' };
const root = path.resolve(opts.root || 'world');
const server = http.createServer(async (req, res) => {
  let rel = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  if (opts.sub) rel = rel.startsWith(`/${opts.sub}/`) ? rel.slice(opts.sub.length + 1) : `/outside-the-subfolder${rel}`;
  const file = path.join(root, rel.endsWith('/') ? rel + 'index.html' : rel);
  try {
    if (!file.startsWith(root)) throw new Error('outside root');
    const body = await readFile(file);
    res.writeHead(200, { 'content-type': TYPES[path.extname(file)] || 'application/octet-stream', 'cache-control': 'no-store' });
    res.end(body);
  } catch {
    if (!rel.endsWith('favicon.ico')) log(`404 ${rel}`);
    res.writeHead(404);
    res.end('not found');
  }
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));

// ---------- one run of this tool at a time on the laptop (the build host uses flock in shot.sh) ----------
if (WINDOWS) {
  const lock = path.join(tmpdir(), 'fsc-shot.lock');
  const alive = (pid) => { try { process.kill(pid, 0); return true; } catch { return false; } };
  for (let waited = 0; ; waited += 3) {
    try { const fd = openSync(lock, 'wx'); writeSync(fd, String(process.pid)); closeSync(fd); break; }
    catch {
      let holder = 0;
      try { holder = Number(readFileSync(lock, 'utf8')); } catch { /* just released */ }
      if (holder && !alive(holder)) { try { unlinkSync(lock); } catch { /* raced */ } continue; }
      if (waited > opts.wait) { log('GAVE UP: another laptop screenshot run holds the lock'); process.exit(EXIT.noResources); }
      await sleep(3000);
    }
  }
  process.on('exit', () => { try { unlinkSync(lock); } catch { /* already gone */ } });
}

// ---------- browser ----------
await waitForRoom();
const profile = await mkdtemp(path.join(tmpdir(), 'fsc-shot-'));
const backend = WINDOWS ? ['--use-angle=d3d11', '--force_high_performance_gpu'] : ['--use-angle=vulkan', '--enable-features=Vulkan'];
const executable = process.env.CHROMIUM || (WINDOWS
  ? ['C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find((p) => existsSync(p))
  : '/usr/bin/chromium');
const flags = ['--headless=new', ...backend, ...(opts.uncapped ? ['--disable-frame-rate-limit', '--disable-gpu-vsync'] : []), '--ignore-gpu-blocklist', '--enable-gpu', '--remote-debugging-pipe',
  `--user-data-dir=${profile}`, '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--disable-background-networking', '--disable-gpu-watchdog',
  '--disable-hang-monitor', '--hide-scrollbars', '--mute-audio', `--window-size=${width},${height}`, 'about:blank'];
const browser = spawn(executable, flags, { stdio: ['ignore', 'ignore', 'pipe', 'pipe', 'pipe'] });
let stderrTail = '';
browser.stderr.on('data', (d) => (stderrTail = (stderrTail + d).slice(-4000)));

let finished = false;
async function cleanup() {
  finished = true;
  try { browser.kill('SIGTERM'); } catch { /* already gone */ }
  await Promise.race([new Promise((r) => (browser.exitCode !== null ? r() : browser.once('exit', r))), sleep(5000)]);
  if (browser.exitCode === null) browser.kill('SIGKILL');
  server.close();
  await rm(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }).catch(() => {});
}
function died(why) {
  if (finished) return;
  finished = true;
  log(`BROWSER DIED: ${why}\n${stderrTail.slice(-1500)}`);
  rm(profile, { recursive: true, force: true }).finally(() => process.exit(EXIT.browserDied));
}
browser.on('exit', (code, signal) => died(`exit ${code} ${signal || ''}`));

const toBrowser = browser.stdio[3], fromBrowser = browser.stdio[4];
toBrowser.on('error', () => {});
const pending = new Map();
let nextId = 1, buffered = [];
const consoleLines = [];
fromBrowser.on('data', (chunk) => {
  let from = 0, at;
  while ((at = chunk.indexOf(0, from)) !== -1) {
    buffered.push(chunk.subarray(from, at));
    const message = JSON.parse(Buffer.concat(buffered).toString('utf8'));
    buffered = [];
    from = at + 1;
    if (message.id) {
      const p = pending.get(message.id);
      if (!p) continue;
      pending.delete(message.id);
      if (message.error) p.reject(new Error(message.error.message));
      else p.resolve(message.result);
    } else if (message.method === 'Runtime.consoleAPICalled') {
      const { type, args } = message.params;
      const text = args.map((a) => a.value ?? a.description ?? a.type).join(' ');
      if (type === 'error' || type === 'warning' || /^\[|^ready/.test(text)) consoleLines.push(`${type}: ${text.slice(0, 1500)}`);
    } else if (message.method === 'Runtime.exceptionThrown') {
      const d = message.params.exceptionDetails;
      consoleLines.push(`exception: ${(d.exception && d.exception.description) || d.text} ${d.url || ''}:${d.lineNumber ?? ''}`.slice(0, 1500));
    } else if (message.method === 'Inspector.targetCrashed') died('the page crashed (out of memory?)');
  }
  if (from < chunk.length) buffered.push(chunk.subarray(from));
});
function send(method, params = {}, sessionId, timeout = 180000) {
  const id = nextId++;
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => { pending.delete(id); reject(new Error(`${method} timed out after ${timeout / 1000} s`)); }, timeout);
    pending.set(id, { resolve: (v) => { clearTimeout(timer); resolve(v); }, reject: (e) => { clearTimeout(timer); reject(e); } });
    toBrowser.write(JSON.stringify({ id, method, params, sessionId }) + '\0');
  });
}

// --live: run the real page (animation loop, UI, keyboard) and screenshot it, with frames per second
async function live(call, evaluate) {
  const picture = async (name) => {
    const { data } = await call('Page.captureScreenshot', { format: 'jpeg', quality: 90 });
    await writeFile(path.join(opts.out, `${name}.jpg`), Buffer.from(data, 'base64'));
  };
  const fps = () => evaluate('new Promise((done) => { let n = 0; const start = performance.now(); const tick = () => { n++; if (performance.now() - start < 2500) requestAnimationFrame(tick); else done(n / ((performance.now() - start) / 1000)); }; requestAnimationFrame(tick); })');
  const key = async (code, keyName, ms) => {
    await call('Input.dispatchKeyEvent', { type: 'keyDown', code, key: keyName });
    await sleep(ms);
    await call('Input.dispatchKeyEvent', { type: 'keyUp', code, key: keyName });
  };
  const camera = () => evaluate('window.__world.camera.position.toArray().map((v) => Math.round(v * 10) / 10)');
  await sleep(1500);
  log(`  live: ${(await fps()).toFixed(1)} fps at the start view, clock t=${await evaluate('window.__world.clock.t.toFixed(2)')}`);
  const state = () => evaluate(`(() => { const c = window.__world.renderer.domElement, s = document.querySelector('#ui select'); return (s ? s.value : '?') + ' ' + c.width + 'x' + c.height; })()`);
  log(`  live settings: ${await state()}`);
  if (opts.quality === 'auto') { await sleep(12000); log(`  live settings after 12 s: ${await state()}, ${(await fps()).toFixed(1)} fps`); }
  await picture('live');
  for (const name of opts.views.filter((v) => v !== 'hero')) {
    const clicked = await evaluate(`(() => { const v = ${JSON.stringify(name)}; const label = (window.__world.viewLabels || {})[v]; const b = [...document.querySelectorAll('#ui button')].find((x) => x.textContent === label); if (b) b.click(); return !!b; })()`);
    await sleep(3400);
    log(`  live ${name}: button ${clicked ? 'clicked' : 'NOT FOUND'}, ${(await fps()).toFixed(1)} fps, camera ${await camera()}`);
    await picture(`live-${name}`);
  }
  const before = await camera();
  await key('KeyF', 'f', 50);
  await key('KeyW', 'w', 700);
  const after = await camera();
  log(`  live keys: mode=${await evaluate('window.__world.controls.mode')} camera moved ${Math.hypot(...after.map((v, i) => v - before[i])).toFixed(1)} m`);
  await evaluate(`(() => { const s = document.querySelector('#ui select'); s.value = 'medium'; s.onchange(); })()`);
  await sleep(1000);
  log(`  live medium quality: ${(await fps()).toFixed(1)} fps`);
  await evaluate(`(() => { const s = document.querySelector('#ui select'); s.value = 'ultra'; s.onchange(); })()`);
  await sleep(1000);
  log(`  live ultra quality: ${(await fps()).toFixed(1)} fps`);
  await picture('live-ultra');
  // the rest of the controls: pause, mouse drag, wheel, right-drag, E to climb, Shift, the panel toggle
  await evaluate(`(() => { const s = document.querySelector('#ui select'); s.value = 'high'; s.onchange(); })()`);
  await key('KeyF', 'f', 50);
  const click = (label) => evaluate(`[...document.querySelectorAll('#ui button')].find((b) => b.textContent === ${JSON.stringify(label)}).click()`);
  const time = () => evaluate('window.__world.clock.t');
  await click('Pause time');
  const t0 = await time(); await sleep(800); const t1 = await time();
  await click('Play time'); await sleep(800);
  log(`  live pause: held ${(t1 - t0).toFixed(2)} s, after play ran ${((await time()) - t1).toFixed(2)} s`);
  const rig = () => evaluate('(() => { const w = window.__world, p = w.camera.position, t = w.controls.orbit.target; return [p.x, p.y, p.z, t.x, t.y, t.z, p.distanceTo(t)]; })()');
  const mouse = (type, x, y, extra = {}) => call('Input.dispatchMouseEvent', { type, x, y, ...extra });
  const size = await evaluate('[innerWidth, innerHeight]');
  const [mx, my] = [size[0] * 0.7, size[1] * 0.3];
  const drag = async (button, buttons) => {
    await mouse('mousePressed', mx, my, { button, buttons, clickCount: 1 });
    for (let i = 1; i <= 6; i++) { await mouse('mouseMoved', mx - i * 30, my + i * 6, { button, buttons }); await sleep(60); }
    await mouse('mouseReleased', mx - 180, my + 36, { button, buttons: 0, clickCount: 1 });
    await sleep(900);
  };
  const moved = (a, b, from) => Math.hypot(b[from] - a[from], b[from + 1] - a[from + 1], b[from + 2] - a[from + 2]).toFixed(1);
  let a = await rig(); await drag('left', 1); let b = await rig();
  log(`  live drag: camera swung ${moved(a, b, 0)} m, target moved ${moved(a, b, 3)} m`);
  a = b; await mouse('mouseWheel', mx, my, { deltaX: 0, deltaY: -400 }); await sleep(900); b = await rig();
  log(`  live wheel: distance ${a[6].toFixed(1)} -> ${b[6].toFixed(1)} m`);
  a = b; await drag('right', 2); b = await rig();
  log(`  live right-drag: target panned ${moved(a, b, 3)} m`);
  a = b; await key('KeyE', 'e', 600); await sleep(300); b = await rig();
  log(`  live E: climbed ${(b[1] - a[1]).toFixed(1)} m`);
  await evaluate("document.querySelector('#toggle').click()");
  log(`  live panel: minimised=${await evaluate("document.querySelector('#ui').classList.contains('min')")}`);
  await picture('live-min');
}

// --motion: the real page with the camera swinging round each view. Two numbers per view:
//   synced  = one frame at a time, waiting for the GPU (the whole cost of a frame, CPU then GPU)
//   loop    = the page's own animation loop, frame to frame (what the eye gets; add --uncapped to see past 60)
const MOTION = `async (job, frames) => {
  const W = window.__world, { renderer, camera, controls, clock } = W;
  const gl = renderer.getContext(), pixel = new Uint8Array(4);
  const sync = () => { renderer.setRenderTarget(null); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel); };
  renderer.setAnimationLoop(null);
  window.__render(job.view ? { view: job.view, t: 2 } : { cam: job.cam, t: 2 });
  const pos = camera.position.toArray(), target = controls.orbit.target.toArray(), fov = camera.fov;
  const at = (k) => {
    const a = Math.sin(k * Math.PI * 2) * 0.35, d = 1 + 0.18 * Math.sin(k * Math.PI * 4);
    const x = pos[0] - target[0], y = pos[1] - target[1], z = pos[2] - target[2];
    return [target[0] + (x * Math.cos(a) + z * Math.sin(a)) * d, target[1] + y * d, target[2] + (z * Math.cos(a) - x * Math.sin(a)) * d, ...target];
  };
  sync();
  const synced = [], cpu = [];
  let calls = 0, triangles = 0;
  for (let i = 0; i < frames; i++) {
    const start = performance.now();
    const s = window.__render({ cam: at(i / frames), fov, t: 2 + i / 60 });
    cpu.push(performance.now() - start); // the page's own share: scene update and draw submission
    sync();
    synced.push(performance.now() - start);
    calls = Math.max(calls, s.calls); triangles = Math.max(triangles, s.triangles);
  }
  let i = 0, last = 0, t = 3;
  const loop = [];
  await new Promise((done) => renderer.setAnimationLoop((now) => {
    if (last) loop.push(now - last);
    last = now;
    t += 1 / 60;
    window.__render({ cam: at(i / frames), fov, t });
    if (++i > frames) { renderer.setAnimationLoop(null); done(); }
  }));
  const worstAt = loop.indexOf(Math.max(...loop));
  const stat = (list) => {
    const s = list.slice().sort((a, b) => a - b), at = (q) => s[Math.min(s.length - 1, Math.floor(q * s.length))];
    return { mean: list.reduce((a, b) => a + b, 0) / list.length, p50: at(0.5), p95: at(0.95), max: s[s.length - 1] };
  };
  return { synced: stat(synced), cpu: stat(cpu), loop: stat(loop), worstAt, late: stat(loop.slice(8)), calls, triangles, size: [renderer.domElement.width, renderer.domElement.height] };
}`;
async function motion(evaluate) {
  const jobs = [...opts.views.map((v) => ({ label: v, view: v })), ...opts.cams];
  log('  view            cpu ms   frame ms (synced p50/p95)   loop fps (p50, 5% low)   worst ms   calls   M tris   drawn size');
  for (const job of jobs) {
    const r = await evaluate(`(${MOTION})(${JSON.stringify(job)}, ${opts.frames || 120})`, 600000);
    log(`  ${job.label.padEnd(14)} ${r.cpu.p50.toFixed(1).padStart(6)}   ${r.synced.p50.toFixed(1).padStart(7)} / ${r.synced.p95.toFixed(1).padEnd(7)}           ${(1000 / r.loop.p50).toFixed(1).padStart(6)} , ${(1000 / r.loop.p95).toFixed(1).padEnd(7)}   ${r.loop.max.toFixed(0).padStart(6)} @${String(r.worstAt).padEnd(3)} late ${r.late.max.toFixed(0).padStart(4)}  ${String(r.calls).padStart(5)}  ${(r.triangles / 1e6).toFixed(2).padStart(6)}   ${r.size.join('x')}`);
  }
}

let exitCode = 0;
try {
  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  const call = (m, p, timeout) => send(m, p, sessionId, timeout);
  const evaluate = async (expression, timeout) => {
    const r = await call('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true }, timeout);
    if (r.exceptionDetails) throw new Error((r.exceptionDetails.exception && r.exceptionDetails.exception.description) || r.exceptionDetails.text);
    return r.result.value;
  };
  await call('Runtime.enable');
  await call('Page.enable');
  await call('Inspector.enable');
  await call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: opts.dpr || 1, mobile: false });
  if (opts.motion) opts.live = true;

  const query = new URLSearchParams(opts.live ? { quality: opts.quality, t: String(opts.t[0]) } : { capture: '1', ui: '0', quality: opts.quality, ss: String(opts.ss), t: String(opts.t[0]) });
  if (opts.quality === 'auto') query.delete('quality'); // what a first visitor gets: the page tunes itself
  if (opts.only) query.set('only', opts.only);
  if (opts.skip) query.set('skip', opts.skip);
  const started = Date.now();
  await call('Page.navigate', { url: `http://127.0.0.1:${server.address().port}/${opts.sub ? `${opts.sub}/` : ''}index.html?${query}` });
  if (opts.peek) {
    await sleep(opts.peek);
    const { data } = await call('Page.captureScreenshot', { format: 'jpeg', quality: 90 }, 300000);
    await mkdir(opts.out, { recursive: true });
    await writeFile(path.join(opts.out, 'loading.jpg'), Buffer.from(data, 'base64'));
    log(`  peek: ${await evaluate(`(document.getElementById('progress') || {}).textContent || ''`, 300000)}`);
  }
  let gpu = null, wrongGpu = false, broken = false;
  for (;;) {
    await sleep(250);
    const state = await evaluate('({ready: !!window.__ready, failed: window.__bootFailed || null, gpu: window.__gpu || null, screen: document.querySelector("#loading.failed") ? document.getElementById("progress").textContent : null})', 300000);
    // check the GPU as soon as the page knows it, before a software renderer grinds through the whole world
    if (state.gpu && !gpu) {
      gpu = state.gpu;
      log(`renderer: ${gpu}`);
      wrongGpu = !/NVIDIA/i.test(gpu) || /SwiftShader|llvmpipe/i.test(gpu);
    }
    if (wrongGpu || state.ready) break;
    if (state.failed || state.screen) {
      if (opts.peek) { // picture what the visitor is told
        await sleep(500);
        const { data } = await call('Page.captureScreenshot', { format: 'jpeg', quality: 90 });
        await writeFile(path.join(opts.out, 'loading.jpg'), Buffer.from(data, 'base64'));
        log(`  failure screen: ${state.screen}`);
        broken = true;
        break;
      }
      throw new Error(`boot failed: ${state.failed || state.screen}`);
    }
    if (Date.now() - started > 300000) throw new Error('window.__ready not set after 300 s');
  }
  if (broken) exitCode = 1;
  else if (wrongGpu) {
    log('FAIL: not rendering on the NVIDIA GPU. No pictures taken.');
    exitCode = EXIT.noGpu;
  } else {
    log(`ready in ${((Date.now() - started) / 1000).toFixed(1)} s at ${width}x${height} quality=${opts.quality}`);
    await mkdir(opts.out, { recursive: true });
    if (opts.motion) await motion(evaluate);
    else if (opts.live) await live(call, evaluate);
    const jobs = opts.live ? [] : [...opts.views.map((v) => ({ label: v, view: v })), ...opts.cams];
    if (opts.eval) log(`eval: ${JSON.stringify(await evaluate(opts.eval))}`);
    for (const job of jobs) {
      for (const t of opts.t) {
        const request = { t, width, height, type: opts.jpg ? 'image/jpeg' : 'image/png', q: 0.92 };
        if (job.view) request.view = job.view;
        else request.cam = job.cam;
        if (opts.fov) request.fov = opts.fov;
        const name = `${job.label}${opts.t.length > 1 ? `@${t}` : ''}.${opts.jpg ? 'jpg' : 'png'}`;
        try {
          const shot = await evaluate(`window.__frame(${JSON.stringify(request)})`);
          await writeFile(path.join(opts.out, name), Buffer.from(shot.url.split(',')[1], 'base64'));
          const ms = opts.bench ? await evaluate('window.__bench(8)') : null;
          log(`  ${name}: ${shot.stats.calls} draw calls, ${(shot.stats.triangles / 1e6).toFixed(2)} M triangles${ms ? `, ${ms.toFixed(1)} ms/frame` : ''} (all passes)`);
        } catch (e) {
          log(`  ${name}: FAILED ${e.message.split('\n')[0]}`);
          exitCode = EXIT.errors;
        }
      }
    }
    const report = await evaluate('({errors: window.__errors, modules: window.__world.moduleStats(), spots: window.__world.spots.counts(), memory: window.__world.renderer.info.memory})');
    log('scene content per module (meshes, triangles):');
    for (const [name, s] of Object.entries(report.modules)) log(`  ${name.padEnd(8)} ${String(s.draws).padStart(5)} meshes ${(s.triangles / 1e6).toFixed(3).padStart(8)} M tris${s.lights ? `  ${s.lights} lights` : ''}`);
    log(`spots: ${JSON.stringify(report.spots)}`);
    log(`geometries ${report.memory.geometries}, textures ${report.memory.textures}`);
    if (report.errors.length) {
      exitCode = EXIT.errors;
      log(`\n!!! ${report.errors.length} PAGE ERROR(S):`);
      for (const e of report.errors.slice(0, 20)) log(`  - ${e.slice(0, 1200)}`);
    } else log('no page errors');
  }
} catch (e) {
  log(`FAILED: ${e.message}`);
  exitCode = EXIT.errors;
}
const warnings = consoleLines.filter((l) => !l.startsWith('log: ready'));
if (exitCode || process.env.SHOT_VERBOSE) warnings.slice(0, 30).forEach((l) => log(l));
else warnings.filter((l) => l.startsWith('warning')).slice(0, 6).forEach((l) => log(l.slice(0, 300)));
await cleanup();
process.exit(exitCode);
