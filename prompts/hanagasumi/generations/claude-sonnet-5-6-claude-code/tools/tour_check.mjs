// Film maker's live-page check: opens the page as a visitor would, from a subfolder, presses "Watch the
// tour" with a real (trusted) click and watches what happens. One headless browser, sound muted.
//
//   node tools/tour_check.mjs <out-dir> [1920x1080]
import http from 'node:http';
import { spawn } from 'node:child_process';
import { readFile, writeFile, mkdir, rm, mkdtemp } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const out = process.argv[2];
if (!out) throw new Error('give an output folder');
const [width, height] = (process.argv[3] || '1920x1080').split('x').map(Number);
await mkdir(out, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const log = (...x) => console.log(...x);

// the draft folder is the web root, so the page lives in a subfolder (/world/)
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.woff2': 'font/woff2', '.png': 'image/png', '.jpg': 'image/jpeg', '.mp3': 'audio/mpeg' };
const requests = [];
const server = http.createServer(async (req, res) => {
  const rel = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  const file = path.join(root, rel.endsWith('/') ? rel + 'index.html' : rel);
  try {
    if (!file.startsWith(path.join(root, 'world') + path.sep)) throw new Error('outside world/');
    const body = await readFile(file);
    requests.push([200, rel]);
    res.writeHead(200, { 'content-type': TYPES[path.extname(file)] || 'application/octet-stream', 'cache-control': 'no-store' });
    res.end(body);
  } catch { requests.push([404, rel]); res.writeHead(404); res.end('not found'); }
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));

const WINDOWS = process.platform === 'win32';
const profile = await mkdtemp(path.join(tmpdir(), 'fsc-tour-'));
const backend = WINDOWS ? ['--use-angle=d3d11', '--force_high_performance_gpu'] : ['--use-angle=vulkan', '--enable-features=Vulkan'];
const executable = process.env.CHROMIUM || (WINDOWS ? ['C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find((p) => existsSync(p)) : '/usr/bin/chromium');
const browser = spawn(executable, ['--headless=new', ...backend, '--ignore-gpu-blocklist', '--enable-gpu', '--remote-debugging-pipe', `--user-data-dir=${profile}`, '--no-first-run', '--no-default-browser-check',
  '--disable-extensions', '--disable-background-networking', '--hide-scrollbars', '--mute-audio', `--window-size=${width},${height}`, 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe', 'pipe', 'pipe'] });
const toBrowser = browser.stdio[3], fromBrowser = browser.stdio[4];
toBrowser.on('error', () => {});
browser.stderr.on('data', () => {});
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
    } else if (m.method === 'Runtime.consoleAPICalled' && (m.params.type === 'error' || m.params.type === 'warning')) consoleLines.push(m.params.args.map((a) => a.value ?? a.description ?? a.type).join(' ').slice(0, 400));
    else if (m.method === 'Runtime.exceptionThrown') consoleLines.push(String(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text).slice(0, 400));
  }
  if (from < chunk.length) buffered.push(chunk.subarray(from));
});
const send = (method, params = {}, sessionId) => new Promise((resolve, reject) => {
  const id = nextId++;
  const timer = setTimeout(() => { pending.delete(id); reject(new Error(`${method} timed out`)); }, 240000);
  pending.set(id, { resolve: (v) => { clearTimeout(timer); resolve(v); }, reject: (e) => { clearTimeout(timer); reject(e); } });
  toBrowser.write(JSON.stringify({ id, method, params, sessionId }) + '\0');
});

let code = 0;
const report = {};
try {
  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  const call = (m, p) => send(m, p, sessionId);
  const evaluate = async (expression) => {
    const r = await call('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
    return r.result.value;
  };
  const shot = async (name) => writeFile(path.join(out, `${name}.jpg`), Buffer.from((await call('Page.captureScreenshot', { format: 'jpeg', quality: 90 })).data, 'base64'));
  const viewport = (w, h, mobile = false) => call('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile });
  const press = async () => {
    const at = await evaluate(`(() => { const r = document.getElementById('tour').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()`);
    for (const type of ['mousePressed', 'mouseReleased']) await call('Input.dispatchMouseEvent', { type, x: at[0], y: at[1], button: 'left', clickCount: 1 });
  };
  const state = () => evaluate(`(() => { const t = window.__tour, a = t.audio, c = window.__world.camera, b = document.getElementById('tour'), s = window.__world.renderer.domElement;
    return { active: t.active, time: t.time, audio: { t: a.currentTime, paused: a.paused, ready: a.readyState, error: a.error?.code || null }, button: b.textContent, font: getComputedStyle(b).fontSize,
      panel: getComputedStyle(document.getElementById('ui')).display, canvas: [s.clientWidth, s.clientHeight], fov: +c.fov.toFixed(2), cam: c.position.toArray().map((v) => +v.toFixed(1)), world: +window.__world.clock.t.toFixed(2) }; })()`);
  const frames = () => evaluate(`(() => { const d = window.__frames.splice(0).sort((a, b) => a - b); return d.length ? { frames: d.length, fps: +(1000 * d.length / d.reduce((s, v) => s + v, 0)).toFixed(1), median: +d[d.length >> 1].toFixed(1), p95: +d[Math.floor(d.length * 0.95)].toFixed(1), worst: +d[d.length - 1].toFixed(1) } : null; })()`);

  await call('Runtime.enable'); await call('Page.enable');
  await viewport(width, height);
  const started = Date.now();
  await call('Page.navigate', { url: `http://127.0.0.1:${server.address().port}/world/index.html` });
  for (;;) {
    await sleep(500);
    const s = await evaluate('({ready: !!window.__ready, tour: !!window.__tour, failed: window.__bootFailed || null, gpu: window.__gpu || null})');
    if (s.failed) throw new Error(s.failed);
    if (s.ready && s.tour) { report.gpu = s.gpu; break; }
    if (Date.now() - started > 300000) throw new Error('not ready after 300 s');
  }
  report.readySeconds = (Date.now() - started) / 1000;
  await evaluate(`(() => { window.__frames = []; let last = null; requestAnimationFrame(function f(t) { if (last !== null) window.__frames.push(t - last); if (t - last > 40) (window.__slow ??= []).push([Math.round(t - last), window.__tour?.time == null ? null : +window.__tour.time.toFixed(2)]); last = t; requestAnimationFrame(f); }); })()`);
  await sleep(12000); // let the quality tuner settle
  await frames();
  await sleep(4000);
  report.exploring = await frames();
  report.before = await state();
  await shot('0-exploring');

  // the crane formations of the open world: stand beside each one and look at it
  report.cranes = await evaluate(`(() => { const m = window.__world.scene.getObjectByName('life:film-crane'); return { drawn: m.visible, birds: m.geometry.instanceCount }; })()`);
  for (let n = 0; n < 3; n++) {
    await evaluate(`(() => { const W = window.__world, r = W.flocks.routes[${n}], a = r.angle + r.rate * (W.clock.t + 1.2 - r.t);
      const x = r.centre[0] + r.radius * Math.cos(a), z = r.centre[1] + r.radius * Math.sin(a), out = 1 + 30 / r.radius;
      W.controls.setView({ pos: [r.centre[0] + r.radius * out * Math.cos(a), r.height + 7, r.centre[1] + r.radius * out * Math.sin(a)], target: [x, r.height, z], fov: 50 }); })()`);
    await sleep(1200);
    await shot(`0-cranes-${n + 1}`);
  }
  await evaluate(`window.__world.controls.setView({ pos: [318, 178, 452], target: [0, 0, 0], fov: 37 })`);
  await sleep(500);

  // a whole tour, start to finish
  await evaluate('window.__slow = []');
  await press();
  report.during = [];
  const wanted = [1.2, 4.6, 6.4, 7.6, 9.5, 12.3, 14.5, 19.2];
  const clock = Date.now();
  for (const at of wanted) {
    while (((await evaluate('window.__tour.time')) ?? 99) < at) { await sleep(40); if (Date.now() - clock > 60000) throw new Error(`the tour never reached ${at} s`); }
    const s = await state();
    await shot(`tour-${String(Math.round(at * 10)).padStart(3, '0')}`);
    report.during.push({ at, time: +s.time?.toFixed(2), audio: +s.audio.t.toFixed(2), paused: s.audio.paused, fov: s.fov, world: s.world, button: s.button, panel: s.panel, canvas: s.canvas });
  }
  report.touring = await frames();
  report.slowFrames = await evaluate('window.__slow?.splice(0) || []');
  while (await evaluate('window.__tour.active')) { await sleep(200); if (Date.now() - clock > 60000) throw new Error('the tour never ended'); }
  report.tourSeconds = (Date.now() - clock) / 1000;
  await sleep(1500);
  report.afterEnd = await state();
  await shot('1-after-end');

  // stopping early: the button, then Esc, must both put the visitor back
  await evaluate(`window.__world.controls.setView({ pos: [-60, 40, 200], target: [-90, 15, 110], fov: 45 })`);
  await sleep(1500);
  const home = await state();
  await press(); await sleep(3500); await shot('2-stop-button-before');
  await press(); await sleep(800);
  const byButton = await state();
  await press(); await sleep(3000);
  for (const type of ['keyDown', 'keyUp']) await call('Input.dispatchKeyEvent', { type, key: 'Escape', code: 'Escape', windowsVirtualKeyCode: 27 });
  await sleep(800);
  const byEsc = await state();
  report.stopping = { home, byButton, byEsc };

  // a phone held upright: the tour letterboxes
  await viewport(390, 844, true);
  await sleep(2000);
  await shot('3-phone-exploring');
  await press(); await sleep(9300); await shot('4-phone-tour');
  report.phone = await state();
  await press(); await sleep(800);
  await shot('5-phone-after');
  report.phoneAfter = await state();

  report.pageErrors = await evaluate('window.__errors');
} catch (e) {
  log(`FAILED: ${e.message}`);
  code = 1;
}
report.console = consoleLines.slice(0, 20);
report.missing = requests.filter((r) => r[0] !== 200).map((r) => r[1]);
report.music = requests.filter((r) => r[1].endsWith('.mp3'));
await writeFile(path.join(out, 'report.json'), JSON.stringify(report, null, 1));
log(JSON.stringify(report));
browser.kill();
await Promise.race([new Promise((r) => (browser.exitCode !== null ? r() : browser.once('exit', r))), sleep(5000)]);
if (browser.exitCode === null) browser.kill('SIGKILL');
server.close();
await rm(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 300 }).catch(() => {});
process.exit(code);
