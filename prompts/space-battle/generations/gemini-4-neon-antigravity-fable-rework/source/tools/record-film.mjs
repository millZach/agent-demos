#!/usr/bin/env node
// Renders the highlight film (the game's `?film=1` mode) to video or to a contact sheet.
//
//   node tools/record-film.mjs --out exports/film.mp4            whole film, video only
//   node tools/record-film.mjs --out shot.mp4 --only dogfight    one shot
//   node tools/record-film.mjs --out sheet.png --only dogfight --every 6     contact sheet
//   node tools/record-film.mjs --out still.png --frames 30,96    chosen frames, tiled
//
// Options: --from N --to M (frame range, end exclusive), --samples N (motion-blur samples per
// frame, default 8), --scale S (resolution scale for drafts), --crf N, --events file.json
// (sound cues the film emitted), --camera file.json (the camera's pose at every frame, for the
// smoothness audit; works on its own, without --out), --cols N (sheet columns), --tile WxH,
// --cam x,y,z --look x,y,z --fov N (inspection camera overriding every shot's own).
//
// The page renders each frame from the film clock, never the wall clock, reads the pixels back and
// posts them here; this script pipes them straight into ffmpeg. One headless browser at a time:
// the script queues itself on a file lock. While Blender is rendering it falls back to the CPU.
import { chromium } from 'playwright-core';
import { createServer } from 'vite';
import { execFileSync, spawn, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const LOCK = '/tmp/space-battle-headless.lock';

function arg(flag, fallback) {
  const i = process.argv.indexOf(flag);
  return i !== -1 && process.argv[i + 1] ? process.argv[i + 1] : fallback;
}

if (!process.env.FILM_LOCKED) {
  const r = spawnSync('flock', [LOCK, process.execPath, ...process.argv.slice(1)], {
    stdio: 'inherit',
    env: { ...process.env, FILM_LOCKED: '1' },
  });
  process.exit(r.status ?? 1);
}

const outArg = arg('--out');
const cameraOut = arg('--camera', '');
if (!outArg && !cameraOut) {
  console.error('usage: node tools/record-film.mjs --out <file.mp4|file.png> [--only a,b] [--from N --to M] [--frames a,b,c] [--every N] [--samples N] [--scale S]');
  process.exit(2);
}
const out = outArg ? path.resolve(ROOT, outArg) : '';
const isSheet = out.endsWith('.png');
const samples = arg('--samples', '8');
const scale = arg('--scale', '1');
const only = arg('--only', '');
const crf = arg('--crf', '14');
const eventsOut = arg('--events', '');
const every = Number(arg('--every', isSheet ? '6' : '1'));
const cam = arg('--cam', '');
const look = arg('--look', '0,0,0');
const fov = arg('--fov', '50');

function gpuBusy() {
  try {
    execFileSync('pgrep', ['-x', 'blender'], { stdio: 'ignore' });
    return true;
  } catch {
    return false;
  }
}

let ffmpeg = null;
let received = 0;
const framePlugin = {
  name: 'film-frame-sink',
  configureServer(server) {
    server.middlewares.use('/__film/frame', (req, res) => {
      if (req.method !== 'POST' || !ffmpeg) {
        res.statusCode = 405;
        res.end();
        return;
      }
      req.pipe(ffmpeg.stdin, { end: false });
      req.on('end', () => {
        received++;
        res.statusCode = 200;
        res.end('ok');
      });
      req.on('error', () => {
        res.statusCode = 500;
        res.end();
      });
    });
  },
};

const server = await createServer({
  root: ROOT,
  logLevel: 'error',
  plugins: [framePlugin],
  server: { host: '127.0.0.1', port: 0, strictPort: false, hmr: false, watch: null },
});
await server.listen();
const port = server.httpServer.address().port;

const software = gpuBusy() || process.env.FILM_SOFTWARE === '1';
const browser = await chromium.launch({
  executablePath: '/usr/bin/chromium',
  headless: true,
  args: software
    ? ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--no-sandbox']
    : ['--use-gl=angle', '--use-angle=gl-egl', '--enable-webgl', '--ignore-gpu-blocklist', '--no-sandbox', '--disable-gpu-vsync', '--disable-frame-rate-limit'],
});

let code = 0;
const started = Date.now();
try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  page.on('console', (m) => {
    if (m.type() === 'error' && !/favicon|404/.test(m.text())) errors.push(m.text());
  });
  const url = `http://127.0.0.1:${port}/index.html?film=1&samples=${samples}&scale=${scale}` + (only ? `&only=${encodeURIComponent(only)}` : '') +
    (cam ? `&cam=${encodeURIComponent(cam)}&look=${encodeURIComponent(look)}&fov=${encodeURIComponent(fov)}` : '');
  await page.goto(url, { waitUntil: 'load' });
  await page.waitForFunction(() => Boolean(window.__FILM__?.ready) || Boolean(window.__FILM_ERROR__), { timeout: software ? 600000 : 180000 });
  const bootError = await page.evaluate(() => window.__FILM_ERROR__ ?? null);
  if (bootError) throw new Error(`film failed to start:\n${bootError}`);
  const info = await page.evaluate(() => window.__FILM__.info());
  if (cameraOut) {
    const track = await page.evaluate(() => window.__FILM__.cameraTrack());
    fs.mkdirSync(path.dirname(path.resolve(ROOT, cameraOut)), { recursive: true });
    fs.writeFileSync(path.resolve(ROOT, cameraOut), JSON.stringify({ fps: info.fps, totalFrames: info.totalFrames, scenes: info.scenes, track }));
    if (!out) {
      console.log(JSON.stringify({ camera: cameraOut, frames: track.length }));
      throw Object.assign(new Error('done'), { done: true });
    }
  }

  const from = Number(arg('--from', '0'));
  const to = Number(arg('--to', String(info.totalFrames)));
  let frames = [];
  const list = arg('--frames', '');
  if (list) frames = list.split(',').map(Number);
  else for (let i = from; i < to; i += every) frames.push(i);
  if (frames.length === 0) throw new Error('no frames selected');

  fs.mkdirSync(path.dirname(out), { recursive: true });
  const input = ['-hide_banner', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${info.width}x${info.height}`, '-r', String(info.fps), '-i', 'pipe:0'];
  let output;
  if (isSheet) {
    const cols = Number(arg('--cols', String(Math.min(frames.length, frames.length <= 4 ? frames.length : frames.length <= 12 ? 4 : 7))));
    const rows = Math.ceil(frames.length / cols);
    const [tw, th] = arg('--tile', frames.length <= 4 ? '540x675' : frames.length <= 12 ? '432x540' : '270x338').split('x').map(Number);
    output = ['-vf', `vflip,scale=${tw}:${th}:flags=lanczos,tile=${cols}x${rows}:padding=3:color=0x202020`, '-frames:v', '1', '-update', '1', out];
  } else {
    output = [
      '-vf', 'vflip,scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p',
      '-c:v', 'libx264', '-preset', 'slow', '-crf', crf, '-profile:v', 'high', '-pix_fmt', 'yuv420p',
      '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv',
      '-r', String(info.fps), '-movflags', '+faststart', out,
    ];
  }
  ffmpeg = spawn('ffmpeg', [...input, ...output], { stdio: ['pipe', 'inherit', 'inherit'] });
  const ffmpegDone = new Promise((resolve) => ffmpeg.on('close', resolve));
  ffmpeg.stdin.on('error', () => {});

  const sink = `http://127.0.0.1:${port}/__film/frame`;
  const CHUNK = 30;
  for (let i = 0; i < frames.length; i += CHUNK) {
    const part = frames.slice(i, i + CHUNK);
    await page.evaluate(
      async ({ part, sink }) => {
        const film = window.__FILM__;
        for (const f of part) {
          film.renderFrame(f);
          const body = film.app.readPixels();
          const res = await fetch(`${sink}?frame=${f}`, { method: 'POST', body });
          if (!res.ok) throw new Error(`frame ${f}: HTTP ${res.status}`);
        }
      },
      { part, sink }
    );
    if (!isSheet && process.stdout.isTTY) process.stdout.write(`\r${Math.min(i + CHUNK, frames.length)}/${frames.length}`);
    if (errors.length) break;
  }
  ffmpeg.stdin.end();
  const rc = await ffmpegDone;
  if (rc !== 0) throw new Error(`ffmpeg exited ${rc}`);

  const events = await page.evaluate(() => window.__FILM__.events());
  if (eventsOut) {
    fs.mkdirSync(path.dirname(path.resolve(ROOT, eventsOut)), { recursive: true });
    fs.writeFileSync(path.resolve(ROOT, eventsOut), JSON.stringify({ fps: info.fps, totalFrames: info.totalFrames, scenes: info.scenes, events }, null, 1));
  }
  const secs = (Date.now() - started) / 1000;
  console.log(JSON.stringify({ out, frames: frames.length, received, size: `${info.width}x${info.height}`, samples: info.samples, renderer: software ? 'cpu' : 'gpu', seconds: Math.round(secs), scenes: info.scenes, events: events.length }));
  if (errors.length) {
    console.error('page errors:\n' + errors.slice(0, 12).join('\n'));
    code = 1;
  }
} catch (err) {
  if (!err?.done) {
    console.error(String(err?.stack ?? err));
    code = 1;
  }
  try {
    ffmpeg?.stdin.end();
  } catch {
    // already closed
  }
} finally {
  await browser.close();
  await server.close();
}
process.exit(code);
