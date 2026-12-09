import { chromium } from 'playwright-core';
import { spawn } from 'node:child_process';
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

// Project root is the folder above this script, so the check runs from any checkout.
const PROJECT_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const DEFAULT_OUT_DIR = process.env.VERIFY_OUT_DIR || path.join(PROJECT_DIR, '.qa-shots', 'verify');
const DEFAULT_PORT = Number(process.env.VERIFY_PORT || 4179);
const VITE_BIN = path.join(PROJECT_DIR, 'node_modules', 'vite', 'bin', 'vite.js');

const AUDIO_FILES = [
  'score_battle.mp3',
  'score_hangar.mp3',
  'amb_space.mp3',
  'engine_hover.mp3',
  'engine_ignite.mp3',
  'boost_whoosh.mp3',
  'flyby_pass_1.mp3',
  'flyby_pass_2.mp3',
  'warp.mp3',
  'capital_drone.mp3',
  'capital_braam.mp3',
  'laser_aurora_1.mp3',
  'laser_aurora_2.mp3',
  'laser_obsidian_1.mp3',
  'laser_obsidian_2.mp3',
  'laser_heavy.mp3',
  'bolt_whiz.mp3',
  'ricochet.mp3',
  'shield_burst.mp3',
  'brick_shatter_1.mp3',
  'brick_shatter_2.mp3',
  'brick_clatter.mp3',
  'explosion_1.mp3',
  'explosion_2.mp3',
  'fighter_explosion_bricks.mp3',
  'warp_charge.mp3',
];

// Marlin front34 uses elevated 0.42 pitch to showcase iconic saucer top
const LIGHT_SHIPS = [
  {
    id: 'marlin',
    prefix: 'ship-01-marlin',
    angles: [
      { tag: 'front34', yaw: 2.52, pitch: 0.42 },
      { tag: 'rear34', yaw: 0.62, pitch: 0.32 },
      { tag: 'straight-rear', yaw: 0.0, pitch: 0.14 },
    ],
  },
  {
    id: 'kestrel',
    prefix: 'ship-02-kestrel',
    angles: [
      { tag: 'front34', yaw: 2.38, pitch: 0.26 },
      { tag: 'nose', yaw: 2.88, pitch: 0.16 },
      { tag: 'headon', yaw: Math.PI, pitch: 0.08 },
      { tag: 'top34', yaw: 0.58, pitch: 0.42 },
    ],
  },
  {
    id: 'dart',
    prefix: 'ship-03-dart',
    angles: [
      { tag: 'front34', yaw: 2.48, pitch: 0.26 },
      { tag: 'rear34', yaw: 0.62, pitch: 0.26 },
    ],
  },
  {
    id: 'anvil',
    prefix: 'ship-04-anvil',
    angles: [
      { tag: 'front34', yaw: 2.48, pitch: 0.28 },
      { tag: 'rear34', yaw: 0.64, pitch: 0.26 },
    ],
  },
  {
    id: 'halberd',
    prefix: 'ship-05-halberd',
    angles: [
      { tag: 'front34', yaw: 2.45, pitch: 0.2 },
      { tag: 'rear34', yaw: 0.72, pitch: 0.2 },
    ],
  },
];

const DARK_SHIPS = [
  {
    id: 'shrike',
    prefix: 'ship-06-shrike',
    angles: [
      { tag: 'front34', yaw: 2.52, pitch: 0.2 },
      { tag: 'rear34', yaw: 0.65, pitch: 0.2 },
    ],
  },
  {
    id: 'talon',
    prefix: 'ship-07-talon',
    angles: [
      { tag: 'front34', yaw: 2.48, pitch: 0.22 },
      { tag: 'rear34', yaw: 0.65, pitch: 0.22 },
    ],
  },
  {
    id: 'revenant',
    prefix: 'ship-08-revenant',
    angles: [
      { tag: 'front34', yaw: 2.48, pitch: 0.22 },
      { tag: 'rear34', yaw: 0.65, pitch: 0.22 },
    ],
  },
  {
    id: 'breaker',
    prefix: 'ship-09-breaker',
    angles: [
      { tag: 'front34', yaw: 2.48, pitch: 0.24 },
      { tag: 'rear34', yaw: 0.65, pitch: 0.24 },
    ],
  },
  {
    id: 'stinger',
    prefix: 'ship-10-stinger',
    angles: [
      { tag: 'front34', yaw: 2.45, pitch: 0.18 },
      { tag: 'rear34', yaw: 0.7, pitch: 0.18 },
    ],
  },
];

function parseArg(flag) {
  const idx = process.argv.indexOf(flag);
  if (idx !== -1 && process.argv[idx + 1]) return process.argv[idx + 1];
  return null;
}

function angleDeltaDeg(a, b) {
  let d = b - a;
  while (d > 180) d -= 360;
  while (d < -180) d += 360;
  return d;
}

async function waitForServer(url, timeoutMs = 15000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    try {
      const res = await fetch(url);
      if (res.ok) return;
    } catch {
      // retry
    }
    await new Promise((r) => setTimeout(r, 200));
  }
  throw new Error(`Server at ${url} did not become ready within ${timeoutMs}ms`);
}

// Builds the current sources into dist/ so the preview server never serves a stale build.
function buildProject() {
  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, [VITE_BIN, 'build', '--logLevel', 'warn'], {
      cwd: PROJECT_DIR,
      stdio: ['ignore', 'inherit', 'inherit'],
    });
    child.on('error', reject);
    child.on('exit', (code) =>
      code === 0 ? resolve() : reject(new Error(`vite build exited with code ${code}`))
    );
  });
}

// Runs vite directly under node (not through npx) so killing this PID stops the server.
function startPreviewServer(port) {
  const child = spawn(
    process.execPath,
    [VITE_BIN, 'preview', '--host', '127.0.0.1', '--port', String(port), '--strictPort'],
    {
      cwd: PROJECT_DIR,
      stdio: ['ignore', 'pipe', 'pipe'],
    }
  );
  child.stdout.on('data', () => {});
  child.stderr.on('data', () => {});
  console.log(`Preview server PID ${child.pid} on port ${port}`);
  return child;
}

async function launchBrowser() {
  const configs = [
    {
      label: 'ANGLE EGL (Hardware GPU)',
      args: [
        '--use-gl=angle',
        '--use-angle=gl-egl',
        '--enable-webgl',
        '--ignore-gpu-blocklist',
        '--no-sandbox',
      ],
    },
    {
      label: 'ANGLE SwiftShader (Software WebGL)',
      args: [
        '--use-gl=angle',
        '--use-angle=swiftshader',
        '--enable-unsafe-swiftshader',
        '--enable-webgl',
        '--ignore-gpu-blocklist',
        '--no-sandbox',
      ],
    },
  ];

  for (const cfg of configs) {
    try {
      const browser = await chromium.launch({
        executablePath: '/usr/bin/chromium',
        headless: true,
        args: cfg.args,
      });
      const testPage = await browser.newPage();
      const glInfo = await testPage.evaluate(() => {
        const c = document.createElement('canvas');
        const gl = c.getContext('webgl2') || c.getContext('webgl');
        if (!gl) return null;
        const dbg = gl.getExtension('WEBGL_debug_renderer_info');
        return {
          version: gl.getParameter(gl.VERSION),
          renderer: dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER),
        };
      });
      await testPage.close();
      if (glInfo) {
        return { browser, label: cfg.label, glInfo };
      }
      await browser.close();
    } catch {
      // try fallback
    }
  }
  throw new Error('Failed to initialize WebGL2 in Chromium with EGL or SwiftShader');
}

async function waitFrames(page, frames = 8) {
  await page.evaluate(async (n) => {
    for (let i = 0; i < n; i++) {
      await new Promise((resolve) => requestAnimationFrame(resolve));
    }
  }, frames);
}

async function startRafProfiler(page) {
  await page.evaluate(() => {
    const prof = { deltas: [], hitches: [], running: true, startMs: performance.now() };
    window.__RAF_PROF__ = prof;
    let last = performance.now();
    const step = (now) => {
      if (!prof.running) return;
      const dt = now - last;
      last = now;
      if (prof.deltas.length >= 4 || dt < 250) {
        prof.deltas.push(dt);
        if (dt > 50) {
          prof.hitches.push({
            atSec: Number(((now - prof.startMs) / 1000).toFixed(2)),
            frameMs: Number(dt.toFixed(1)),
            fps: Number((1000 / dt).toFixed(1)),
          });
        }
      }
      requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  });
}

async function stopRafProfiler(page) {
  return page.evaluate(() => {
    const prof = window.__RAF_PROF__;
    if (!prof) return null;
    prof.running = false;
    const deltas = prof.deltas.slice(5); // drop initial 5 warmup frames
    if (deltas.length === 0) return { frameCount: 0 };
    const sorted = [...deltas].sort((a, b) => a - b);
    const meanMs = deltas.reduce((a, b) => a + b, 0) / deltas.length;
    const medianMs = sorted[Math.floor(sorted.length * 0.5)];
    const p95Ms = sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * 0.95))];
    const maxMs = sorted[sorted.length - 1];
    return {
      frameCount: deltas.length,
      avgFps: Number((1000 / Math.max(1, meanMs)).toFixed(1)),
      medianFps: Number((1000 / Math.max(1, medianMs)).toFixed(1)),
      p5Fps: Number((1000 / Math.max(1, p95Ms)).toFixed(1)),
      minFrameFps: Number((1000 / Math.max(1, maxMs)).toFixed(1)),
      p95FrameMs: Number(p95Ms.toFixed(1)),
      maxFrameMs: Number(maxMs.toFixed(1)),
      framesBelow30Fps: deltas.filter((d) => d > 33.4).length,
      framesBelow15Fps: deltas.filter((d) => d > 66.7).length,
      stallsOver50ms: deltas.filter((d) => d > 50).length,
      stallsOver100ms: deltas.filter((d) => d > 100).length,
      stallsOver200ms: deltas.filter((d) => d > 200).length,
      hitches: prof.hitches.slice(0, 12),
    };
  });
}

async function openFreshPage(browser, baseUrl, report, label = '') {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 } });
  const page = await ctx.newPage();
  const prefix = label ? `[${label}] ` : '';
  page.on('console', (msg) => {
    const text = msg.text();
    if (msg.type() === 'error') {
      const loc = msg.location()?.url || '';
      report.consoleErrors.push(`${prefix}${loc ? `${text} (${loc})` : text}`);
      console.error(`${prefix}[CONSOLE ERROR]`, text, loc);
    } else if (msg.type() === 'warning') {
      report.consoleWarnings.push(`${prefix}${text}`);
    }
  });
  page.on('pageerror', (err) => {
    report.pageErrors.push(`${prefix}${String(err)}`);
    console.error(`${prefix}[PAGE ERROR]`, err);
  });
  page.on('requestfailed', (req) => {
    report.failedRequests.push(`${prefix}${req.url()} (${req.failure()?.errorText || 'failed'})`);
    console.error(`${prefix}[REQUEST FAILED]`, req.url(), req.failure()?.errorText);
  });
  page.on('response', (res) => {
    if (res.status() >= 400) {
      report.httpErrors.push(`${prefix}${res.status()} ${res.url()}`);
      console.error(`${prefix}[HTTP ERROR]`, res.status(), res.url());
    }
  });

  await page.goto(baseUrl, { waitUntil: 'networkidle' });
  await page.waitForFunction(() => Boolean(window.__SPACE_BATTLE__), { timeout: 15000 });
  await waitFrames(page, 12);
  return { ctx, page };
}

async function launchFreshBattle(browser, baseUrl, report, faction, shipId, label, settleMs = 1000) {
  const { ctx, page } = await openFreshPage(browser, baseUrl, report, label);
  await page.evaluate(
    ({ f, s }) => {
      window.__SPACE_BATTLE__.selectFaction(f);
      window.__SPACE_BATTLE__.selectShip(s);
    },
    { f: faction, s: shipId }
  );
  await waitFrames(page, 6);
  await page.click('[data-action="launch-battle"]');
  await page.waitForTimeout(settleMs);
  await waitFrames(page, 8);
  return { ctx, page };
}

/**
 * Round 6 P0 Ship-Only & Pedestal Hangar Framing Gate:
 * - Measures SHIP PIXELS ONLY from `shipOnlyBuf` (pedestal hidden via `setHangarPedestalVisible(false)`!)
 *   inside the 932x520 safe rect (left=24..cardLeft-24, top=80..600).
 * - Measures EXACT PEDESTAL PIXELS by diffing `withPedestalBuf` vs `shipOnlyBuf` across
 *   `x in [safeLeft..safeRight], y in [safeTop..680]` so pedestal bottom clearance (`maxY < 600`)
 *   is verified to the pixel!
 * - Also measures neutral-grey color balance (mean `B - R`) on neutral ship pixels.
 */
async function measureHangarShipAndPedestal(page, withPedestalBuf, shipOnlyBuf) {
  const withB64 = withPedestalBuf.toString('base64');
  const shipB64 = shipOnlyBuf.toString('base64');
  return page.evaluate(
    async ({ aB64, bB64 }) => {
      const loadImg = (src) =>
        new Promise((res, rej) => {
          const img = new Image();
          img.onload = () => res(img);
          img.onerror = rej;
          img.src = src;
        });

      const [imgWith, imgShip] = await Promise.all([
        loadImg(`data:image/png;base64,${aB64}`),
        loadImg(`data:image/png;base64,${bB64}`),
      ]);

      const card = document.querySelector('.hangar-spec-card');
      const cardLeft = card ? Math.floor(card.getBoundingClientRect().left) : 976;
      const safeLeft = 24;
      const safeRight = Math.max(400, cardLeft - 24);
      const safeTop = 80;
      const safeBottom = 600;
      const safeW = safeRight - safeLeft;
      const safeH = safeBottom - safeTop;

      const c1 = document.createElement('canvas');
      c1.width = imgWith.width;
      c1.height = imgWith.height;
      const ctx1 = c1.getContext('2d');
      ctx1.drawImage(imgWith, 0, 0);
      const dWith = ctx1.getImageData(0, 0, c1.width, c1.height).data;

      const c2 = document.createElement('canvas');
      c2.width = imgShip.width;
      c2.height = imgShip.height;
      const ctx2 = c2.getContext('2d');
      ctx2.drawImage(imgShip, 0, 0);
      const dShip = ctx2.getImageData(0, 0, c2.width, c2.height).data;

      // Measure background reference near corners of safe rect (space backdrop)
      const bgSamples = [];
      for (const [bx, by] of [
        [safeLeft + 6, safeTop + 6],
        [safeRight - 6, safeTop + 6],
        [safeLeft + 6, safeBottom - 16],
        [safeRight - 6, safeBottom - 16],
      ]) {
        const i = (by * c2.width + bx) * 4;
        bgSamples.push([dShip[i], dShip[i + 1], dShip[i + 2]]);
      }
      bgSamples.sort((u, v) => u[0] + u[1] + u[2] - (v[0] + v[1] + v[2]));
      const bg = bgSamples[1] || [8, 12, 20];

      // Ship pixel detector (captures dark Shrike solar panels too, excludes faint space gradient + 1px stars)
      const isShipLit = (x, y) => {
        if (x < 0 || x >= c2.width || y < 0 || y >= c2.height) return false;
        const idx = (y * c2.width + x) * 4;
        const r = dShip[idx];
        const g = dShip[idx + 1];
        const b = dShip[idx + 2];
        const dr = Math.abs(r - bg[0]);
        const dg = Math.abs(g - bg[1]);
        const db = Math.abs(b - bg[2]);
        const diff = dr + dg + db;
        return diff > 36 && Math.max(r, g, b) > 26;
      };

      let sMinX = c2.width;
      let sMaxX = 0;
      let sMinY = c2.height;
      let sMaxY = 0;
      let shipCount = 0;
      let greySumBR = 0;
      let greyCount = 0;

      // Scan ship pixels in [safeLeft..safeRight, safeTop..safeBottom] (and check 1px outside for clipping!)
      for (let y = safeTop; y <= safeBottom; y += 2) {
        for (let x = safeLeft; x <= safeRight; x += 2) {
          if (!isShipLit(x, y)) continue;
          let neighbors = 0;
          if (isShipLit(x + 2, y)) neighbors++;
          if (isShipLit(x - 2, y)) neighbors++;
          if (isShipLit(x, y + 2)) neighbors++;
          if (isShipLit(x, y - 2)) neighbors++;
          if (neighbors >= 2) {
            if (x < sMinX) sMinX = x;
            if (x > sMaxX) sMaxX = x;
            if (y < sMinY) sMinY = y;
            if (y > sMaxY) sMaxY = y;
            shipCount++;

            // Track neutral-grey color balance (B - R) on mid-bright unsaturated ship pixels
            const idx = (y * c2.width + x) * 4;
            const r = dShip[idx];
            const g = dShip[idx + 1];
            const b = dShip[idx + 2];
            const maxC = Math.max(r, g, b);
            const minC = Math.min(r, g, b);
            if (maxC >= 75 && maxC <= 220 && maxC - minC <= 28) {
              greySumBR += b - r;
              greyCount++;
            }
          }
        }
      }

      // Exact pedestal bounds via image diff (withPedestal vs shipOnly) across y=safeTop..680
      // (stop above bottom dock UI bar & exclude fading .hangar-orbit-hint DOM pill!)
      const dockEl = document.querySelector('.hangar-roster-wrap');
      const dockTop = dockEl ? Math.floor(dockEl.getBoundingClientRect().top) : 612;
      const pedScanBottom = Math.min(c1.height - 4, Math.max(610, dockTop - 2));
      const hintEl = document.querySelector('.hangar-orbit-hint');
      const hintRect = hintEl ? hintEl.getBoundingClientRect() : null;

      const isPedDiff = (x, y) => {
        if (x < 0 || x >= c1.width || y < 0 || y >= c1.height) return false;
        if (
          hintRect &&
          x >= hintRect.left - 4 &&
          x <= hintRect.right + 4 &&
          y >= hintRect.top - 4 &&
          y <= hintRect.bottom + 4
        ) {
          return false;
        }
        const idx = (y * c1.width + x) * 4;
        const diff =
          Math.abs(dWith[idx] - dShip[idx]) +
          Math.abs(dWith[idx + 1] - dShip[idx + 1]) +
          Math.abs(dWith[idx + 2] - dShip[idx + 2]);
        return diff > 16;
      };

      let pMinX = c1.width;
      let pMaxX = 0;
      let pMinY = c1.height;
      let pMaxY = 0;
      let pedCount = 0;

      for (let y = safeTop; y <= pedScanBottom; y += 2) {
        for (let x = safeLeft; x <= safeRight; x += 2) {
          if (!isPedDiff(x, y)) continue;
          let neighbors = 0;
          if (isPedDiff(x + 2, y)) neighbors++;
          if (isPedDiff(x - 2, y)) neighbors++;
          if (isPedDiff(x, y + 2)) neighbors++;
          if (isPedDiff(x, y - 2)) neighbors++;
          if (neighbors >= 2) {
            if (x < pMinX) pMinX = x;
            if (x > pMaxX) pMaxX = x;
            if (y < pMinY) pMinY = y;
            if (y > pMaxY) pMaxY = y;
            pedCount++;
          }
        }
      }

      if (shipCount < 50) {
        return {
          widthPct: 0,
          heightPct: 0,
          clippedEdges: ['empty'],
          pedestalMaxY: pedCount > 20 ? pMaxY : null,
          pedestalClears600: false,
          neutralMeanBR: null,
          bbox: null,
        };
      }

      const bboxW = sMaxX - sMinX;
      const bboxH = sMaxY - sMinY;
      const clippedEdges = [];
      if (sMinX <= safeLeft + 2) clippedEdges.push('left');
      if (sMaxX >= safeRight - 2) clippedEdges.push('right');
      if (sMinY <= safeTop + 2) clippedEdges.push('top');
      if (sMaxY >= safeBottom - 2) clippedEdges.push('bottom');

      const pedestalClippedEdges = [];
      if (pedCount > 20) {
        if (pMinX <= safeLeft + 2) pedestalClippedEdges.push('left');
        if (pMaxX >= safeRight - 2) pedestalClippedEdges.push('right');
        if (pMinY <= safeTop + 2) pedestalClippedEdges.push('top');
        if (pMaxY >= 600) pedestalClippedEdges.push('bottom>=600');
      }

      return {
        widthPct: Number(((bboxW / safeW) * 100).toFixed(1)),
        heightPct: Number(((bboxH / safeH) * 100).toFixed(1)),
        clippedEdges,
        pedestalMaxY: pedCount > 20 ? pMaxY : null,
        pedestalClears600: pedCount > 20 ? pMaxY < 600 : true,
        pedestalClippedEdges,
        neutralMeanBR: greyCount > 30 ? Number((greySumBR / greyCount).toFixed(2)) : null,
        bbox: {
          minX: sMinX,
          maxX: sMaxX,
          minY: sMinY,
          maxY: sMaxY,
          safeLeft,
          safeRight,
          safeTop,
          safeBottom,
        },
      };
    },
    { aB64: withB64, bB64: shipB64 }
  );
}

/**
 * Round 12 P0 Anti-Glare Kestrel Pixel Audit:
 * Counts clipped white pixels (R >= 245 && G >= 245 && B >= 245) inside the player Kestrel chase crop
 * [420..860, 440..680] at 1280x720 so sunlit headings never blow out white ABS plates to pure glare.
 */
async function measureClippedWhitePixels(page, pngBuf, crop = { x0: 420, y0: 440, x1: 860, y1: 680 }) {
  const b64 = pngBuf.toString('base64');
  return page.evaluate(
    async ({ imgB64, box }) => {
      const img = await new Promise((res, rej) => {
        const el = new Image();
        el.onload = () => res(el);
        el.onerror = rej;
        el.src = `data:image/png;base64,${imgB64}`;
      });
      const c = document.createElement('canvas');
      c.width = img.width;
      c.height = img.height;
      const ctx = c.getContext('2d');
      ctx.drawImage(img, 0, 0);
      const x0 = Math.max(0, Math.min(c.width, box.x0));
      const y0 = Math.max(0, Math.min(c.height, box.y0));
      const x1 = Math.max(x0, Math.min(c.width, box.x1));
      const y1 = Math.max(y0, Math.min(c.height, box.y1));
      const data = ctx.getImageData(x0, y0, x1 - x0, y1 - y0).data;
      let clippedWhitePx = 0;
      let maxChannel = 0;
      for (let i = 0; i < data.length; i += 4) {
        const r = data[i];
        const g = data[i + 1];
        const b = data[i + 2];
        const lum = Math.max(r, g, b);
        if (lum > maxChannel) maxChannel = lum;
        if (r >= 245 && g >= 245 && b >= 245) clippedWhitePx++;
      }
      return {
        crop: { x0, y0, x1, y1 },
        clippedWhitePx,
        maxChannel,
      };
    },
    { imgB64: b64, box: crop }
  );
}

async function readTelemetry(page) {
  return page.evaluate(() => {
    const api = window.__SPACE_BATTLE__;
    const st = api?.getState();
    const stats = api?.getStats();
    const ft = typeof api?.getFlightTelemetry === 'function' ? api.getFlightTelemetry() : null;

    const hudRoot = document.querySelector('[data-ui-section="hud"]');
    const vw = window.innerWidth || 1280;
    const vh = window.innerHeight || 720;
    const viewportArea = vw * vh;
    let hudAreaPx = 0;
    const hudWidgets = [];

    if (hudRoot && !hudRoot.classList.contains('ui-hidden')) {
      for (const child of Array.from(hudRoot.children)) {
        const cs = getComputedStyle(child);
        if (cs.display === 'none' || cs.visibility === 'hidden' || Number(cs.opacity) < 0.02) {
          continue;
        }
        const r = child.getBoundingClientRect();
        if (r.width <= 1 || r.height <= 1) continue;
        if (r.width >= vw * 0.85 && r.height >= vh * 0.85) continue;
        const area = r.width * r.height;
        hudAreaPx += area;
        hudWidgets.push({
          cls: child.className,
          w: Math.round(r.width),
          h: Math.round(r.height),
          pct: Number(((area / viewportArea) * 100).toFixed(2)),
        });
      }
    }

    const objLineText = document.querySelector('.hud-obj-line')?.textContent?.replace(/\s+/g, ' ').trim() || '';

    return {
      state: st,
      stats,
      flight: ft,
      objLineText,
      hudScreenCoveragePct: Number(((hudAreaPx / viewportArea) * 100).toFixed(2)),
      hudWidgets,
    };
  });
}

/**
 * Pure real-steering (NO TELEPORT!) & LEGAL WEAPONS ONLY (real KeyJ keyboard fire!)
 * real-AI dogfight bot for Light Kestrel or Dark Shrike, with full RAF FPS profiling.
 */
async function runRealAiDogfightProbe(browser, baseUrl, report, faction, shipId) {
  const { ctx, page } = await launchFreshBattle(
    browser,
    baseUrl,
    report,
    faction,
    shipId,
    `dogfight-${faction}`,
    2000
  );
  let firingKeyDown = false;
  try {
    await startRafProfiler(page);
    const startStats = await page.evaluate(() => window.__SPACE_BATTLE__.getStats());
    const laserCounts = [];
    const fpsSamples = [];
    let noLockTicks = 0;
    let heatTicks = 0;
    const t0 = Date.now();

    for (let t = 0; t < 480; t++) {
      const snap = await page.evaluate(() => ({
        st: window.__SPACE_BATTLE__.getState(),
        ft: window.__SPACE_BATTLE__.getFlightTelemetry(),
      }));
      if (snap.st.phase !== 'playing') break;
      if (t % 5 === 0) {
        laserCounts.push(snap.ft.activeLasers);
        fpsSamples.push(snap.st.fps);
      }

      const tgt = snap.ft.lockedTarget;
      let wantFire = false;
      if (!tgt || tgt.kind !== 'fighter') {
        noLockTicks++;
        if (noLockTicks % 6 === 1) await page.keyboard.press('Tab');
        await page.evaluate(() => window.__SPACE_BATTLE__.setSimulatedMouseAim(0.48, 0));
      } else if (!tgt.inFront || tgt.distance > 750) {
        noLockTicks++;
        if (noLockTicks % 12 === 1) await page.keyboard.press('Tab');
        const turnDir = tgt.screenX >= 0.5 ? 0.8 : -0.8;
        await page.evaluate((x) => window.__SPACE_BATTLE__.setSimulatedMouseAim(x, 0), turnDir);
      } else {
        noLockTicks = 0;
        const dx = tgt.leadScreenX - 0.5;
        const dy = tgt.leadScreenY - 0.5;
        const err = Math.hypot(dx, dy);
        const aimX = Math.max(-0.95, Math.min(0.95, dx * 4.2));
        const aimY = Math.max(-0.95, Math.min(0.95, dy * 4.2));
        await page.evaluate(({ x, y }) => window.__SPACE_BATTLE__.setSimulatedMouseAim(x, y), {
          x: aimX,
          y: aimY,
        });
        // Real legal primary weapon burst (feather heat so blasters don't stall on overheat!)
        wantFire = err < 0.065 && tgt.distance < 580 && heatTicks < 32;
      }

      if (wantFire) {
        heatTicks++;
        if (!firingKeyDown) {
          await page.keyboard.down('KeyJ');
          firingKeyDown = true;
        }
      } else {
        heatTicks = Math.max(0, heatTicks - 2);
        if (firingKeyDown) {
          await page.keyboard.up('KeyJ');
          firingKeyDown = false;
        }
      }
      await page.waitForTimeout(50);
    }

    if (firingKeyDown) {
      await page.keyboard.up('KeyJ');
      firingKeyDown = false;
    }
    await page.evaluate(() => window.__SPACE_BATTLE__.clearSimulatedMouseAim());
    const rafProfile = await stopRafProfiler(page);
    const endStats = await page.evaluate(() => window.__SPACE_BATTLE__.getStats());
    const elapsedSec = Number(((Date.now() - t0) / 1000).toFixed(1));
    const shotsFired = endStats.shotsFired - startStats.shotsFired;
    const shotsHit = endStats.shotsHit - startStats.shotsHit;
    const kills = endStats.kills - startStats.kills;
    const hitRatePct = shotsFired > 0 ? Number(((shotsHit / shotsFired) * 100).toFixed(1)) : 0;

    return {
      faction,
      shipId,
      inputMode: 'REAL keyboard KeyJ + steering (legal cooldowns & heat)',
      durationSec: elapsedSec,
      shotsFired,
      shotsHit,
      hitRatePct,
      kills,
      avgActiveLasers: Number(
        (laserCounts.reduce((a, b) => a + b, 0) / Math.max(1, laserCounts.length)).toFixed(1)
      ),
      maxActiveLasers: Math.max(0, ...laserCounts),
      minReportedFps: fpsSamples.length ? Math.min(...fpsSamples) : 0,
      avgReportedFps: Number(
        (fpsSamples.reduce((a, b) => a + b, 0) / Math.max(1, fpsSamples.length)).toFixed(1)
      ),
      rafProfile,
    };
  } finally {
    if (firingKeyDown) {
      try {
        await page.keyboard.up('KeyJ');
      } catch {}
    }
    await ctx.close();
  }
}

/**
 * Pure real-steering helper (NO TELEPORT!) to fly toward a 3D target point.
 * Uses target's projected screenX/screenY when in front, or bearing delta from headingDeg/pitchDeg when behind.
 */
function computeSteerTowardTarget(ft, target) {
  if (target.inFront) {
    const dx = target.screenX - 0.5;
    const dy = target.screenY - 0.5;
    return {
      aimX: Math.max(-0.95, Math.min(0.95, dx * 4.2)),
      aimY: Math.max(-0.95, Math.min(0.95, dy * 4.2)),
      err: Math.hypot(dx, dy),
    };
  }
  const vx = target.pos[0] - ft.pos[0];
  const vy = target.pos[1] - ft.pos[1];
  const vz = target.pos[2] - ft.pos[2];
  // Three.js heading convention: 0 deg = -Z, -90 deg = +X, +90 deg = -X
  const desiredHeadingDeg = (Math.atan2(-vx, -vz) * 180) / Math.PI;
  const yawDiff = angleDeltaDeg(ft.headingDeg, desiredHeadingDeg);
  const horizDist = Math.max(1, Math.hypot(vx, vz));
  const desiredPitchDeg = (Math.atan2(vy, horizDist) * 180) / Math.PI;
  const pitchDiff = desiredPitchDeg - ft.pitchDeg;
  // Positive aimX turns right (decreases headingDeg), negative aimY pitches up (increases pitchDeg)
  const aimX = Math.max(-0.92, Math.min(0.92, -yawDiff / 28));
  const aimY = Math.max(-0.85, Math.min(0.85, -pitchDiff / 28));
  return { aimX, aimY, err: 1.0 };
}

/**
 * Steers toward an arbitrary 3D world point [wx, wy, wz] using pure real heading/pitch deltas.
 */
function computeSteerTowardPoint(ft, wx, wy, wz) {
  const vx = wx - ft.pos[0];
  const vy = wy - ft.pos[1];
  const vz = wz - ft.pos[2];
  const desiredHeadingDeg = (Math.atan2(-vx, -vz) * 180) / Math.PI;
  const yawDiff = angleDeltaDeg(ft.headingDeg, desiredHeadingDeg);
  const horizDist = Math.max(1, Math.hypot(vx, vz));
  const desiredPitchDeg = (Math.atan2(vy, horizDist) * 180) / Math.PI;
  const pitchDiff = desiredPitchDeg - ft.pitchDeg;
  return {
    aimX: Math.max(-0.92, Math.min(0.92, -yawDiff / 28)),
    aimY: Math.max(-0.85, Math.min(0.85, -pitchDiff / 28)),
    err: Math.hypot(yawDiff, pitchDiff) / 60,
  };
}

async function main() {
  const cliUrl = parseArg('--url');
  const roundArg = parseArg('--round');
  const outDir = roundArg
    ? path.join(PROJECT_DIR, '.qa-shots', `round-${roundArg}`)
    : DEFAULT_OUT_DIR;

  await fs.mkdir(outDir, { recursive: true });

  const baseUrl = cliUrl || `http://127.0.0.1:${DEFAULT_PORT}/`;
  let serverProc = null;

  if (!cliUrl) {
    if (!process.argv.includes('--skip-build')) {
      console.log('Building current sources (vite build)...');
      await buildProject();
    }
    serverProc = startPreviewServer(DEFAULT_PORT);
    try {
      await waitForServer(baseUrl);
    } catch (err) {
      serverProc.kill('SIGTERM');
      throw err;
    }
  }

  const report = {
    round: roundArg ? Number(roundArg) : null,
    outputDir: outDir,
    url: baseUrl,
    capturedAt: new Date().toISOString(),
    webgl: null,
    canvas: null,
    audioSummary: { total: AUDIO_FILES.length, passed: 0, failed: [] },
    hangarFramingChecks: [],
    combatFrameStallGate: {
      noScreenshotsPureCombatLight: null,
      noScreenshotsPureCombatDark: null,
      withMidCombatScreenshots: null,
      passedZeroStallsOver200ms: false,
    },
    battleTelemetry: {
      hudCoveragePct: null,
      hudWidgets: [],
      tailAlertPulseProbe: null,
      kestrelGlareAudit: {},
      aiFighter40mProbe: null,
      bracketSideGaugeFadeProbe: null,
      exposedCoreHudProbe: null,
      siegeBeamHudProbe: null,
      noHealFloorsProbe: null,
      attackerTargetingProbe: null,
      delayedLaunchAndRestartGraceProbe: null,
      nativeChromiumPointerLockProbe: null,
      realPointerLockEventProbe: null,
      g3ChainedLaunchCheck: null,
      lockedMouseHoldAndRecenterProbe: null,
      fullPullUpLoopProbe: null,
      realAiDogfightLight: null,
      realAiDogfightDark: null,
      noTeleportMissionLight: null,
      noTeleportMissionDark: null,
      idleLightDefeatAndRearAlertProbe: null,
      idleDarkLoseCheck: null,
    },
    gamepadTelemetry: {},
    settingsPersistenceProbe: null,
    screenshots: [],
    consoleErrors: [],
    consoleWarnings: [],
    pageErrors: [],
    failedRequests: [],
    httpErrors: [],
    assertionsFailed: [],
  };

  const assert = (cond, msg) => {
    if (!cond) {
      report.assertionsFailed.push(msg);
      console.error(`[FAIL] ${msg}`);
    } else {
      console.log(`[PASS] ${msg}`);
    }
  };

  let browser = null;
  try {
    const launched = await launchBrowser();
    browser = launched.browser;
    report.webgl = { backend: launched.label, ...launched.glInfo };
    console.log(`WebGL initialized: ${launched.label} -> ${launched.glInfo.renderer}`);

    // The last argument (an old "mirror to artifact folder" flag) is accepted and ignored.
    const snapPage = async (page, filename, label) => {
      const fullPath = path.join(outDir, filename);
      const buf = await page.screenshot({ path: fullPath, type: 'png' });
      report.screenshots.push({ file: fullPath, name: filename, label });
      console.log(`Captured: ${filename} (${label})`);
      return buf;
    };

    // =========================================================================
    // SESSION 1: Hangar (P0 Ship-Only Fit + Pedestal < y=600 + 0 Clipped Edges)
    //            + Audio + Visual Battle, Tail Alert Peak/Trough, True 40m Shrike,
    //            No-Heal Floor Proof & Capital Ships
    // =========================================================================
    {
      const { ctx, page } = await openFreshPage(browser, baseUrl, report, 'main');

      const canvasInfo = await page.evaluate(() => {
        const canvas = document.querySelector('#game-canvas');
        if (!canvas) return { ok: false, reason: 'missing #game-canvas' };
        const rect = canvas.getBoundingClientRect();
        return {
          ok: rect.width >= 640 && rect.height >= 360,
          width: canvas.width,
          height: canvas.height,
        };
      });
      report.canvas = canvasInfo;
      assert(canvasInfo.ok, `WebGL canvas ready (${canvasInfo.width}x${canvasInfo.height})`);

      const initState = await page.evaluate(() => window.__SPACE_BATTLE__.getState());
      assert(initState.phase === 'hangar', `Initial phase is hangar (got ${initState.phase})`);
      assert(
        initState.gamepadConnected === false,
        `No gamepad connected in default headless session (got ${initState.gamepadConnected})`
      );

      // Verify all 26 audio stems HTTP 200
      const audioResults = await page.evaluate(async (files) => {
        const out = [];
        for (const f of files) {
          const res = await fetch(`./audio/${f}`);
          const buf = res.ok ? await res.arrayBuffer() : new ArrayBuffer(0);
          out.push({ file: f, status: res.status, bytes: buf.byteLength });
        }
        return out;
      }, AUDIO_FILES);
      const badAudio = audioResults.filter((a) => a.status !== 200 || a.bytes < 512);
      report.audioSummary = {
        total: AUDIO_FILES.length,
        passed: AUDIO_FILES.length - badAudio.length,
        failed: badAudio,
      };
      assert(
        badAudio.length === 0,
        `All ${AUDIO_FILES.length} audio MP3 assets returned HTTP 200 & non-empty (failures: ${badAudio.length})`
      );

      const verifyHangarFaction = async (faction, ships) => {
        await page.click(`[data-faction="${faction}"]`);
        await waitFrames(page, 10);
        for (const s of ships) {
          await page.evaluate((id) => window.__SPACE_BATTLE__.selectShip(id), s.id);
          await waitFrames(page, 15);
          for (const ang of s.angles) {
            await page.evaluate(
              ({ yaw, pitch }) => {
                window.__SPACE_BATTLE__.setHangarPedestalVisible(true);
                window.__SPACE_BATTLE__.setHangarAngle(yaw, pitch);
              },
              ang
            );
            await waitFrames(page, 65); // Mandatory >= 65 frame settle
            const visibleBuf = await snapPage(
              page,
              `${s.prefix}-${ang.tag}.png`,
              `${faction === 'light' ? 'Light' : 'Dark'} Side Hangar: ${s.id} (${ang.tag})`,
              ang.tag === 'front34' || ang.tag === 'straight-rear' || ang.tag === 'headon'
            );

            // Round 6 P0: Hide pedestal to measure SHIP PIXELS ONLY + diff pedestal clearance!
            await page.evaluate(() => window.__SPACE_BATTLE__.setHangarPedestalVisible(false));
            await waitFrames(page, 3);
            const shipOnlyBuf = await page.screenshot({ type: 'png' });
            await page.evaluate(() => window.__SPACE_BATTLE__.setHangarPedestalVisible(true));
            await waitFrames(page, 2);

            const cov = await measureHangarShipAndPedestal(page, visibleBuf, shipOnlyBuf);
            const isHero = ang.tag === 'front34';
            const widthBoundOk = cov.widthPct >= 55 && cov.widthPct <= 65 && cov.heightPct <= 75;
            const heightBoundOk = cov.heightPct >= 65 && cov.heightPct <= 75 && cov.widthPct <= 65;
            const meetsHeroFill = widthBoundOk || heightBoundOk;
            const meetsAnyAngleFill =
              meetsHeroFill ||
              (cov.widthPct >= 55 && cov.widthPct <= 66 && cov.heightPct <= 76) ||
              (cov.heightPct >= 65 && cov.heightPct <= 76 && cov.widthPct <= 66);

            report.hangarFramingChecks.push({
              faction,
              shipId: s.id,
              angle: ang.tag,
              isHero,
              ...cov,
              meetsHeroFill: isHero ? meetsHeroFill : null,
              meetsAnyAngleFill,
            });
            console.log(
              `[FRAMING] ${s.id} (${ang.tag}): shipW=${cov.widthPct}%, shipH=${cov.heightPct}%, clipped=[${cov.clippedEdges.join(',')}], pedMaxY=${cov.pedestalMaxY}, neutral(B-R)=${cov.neutralMeanBR}`
            );

            assert(
              cov.clippedEdges.length === 0,
              `Hangar ship-only zero clipped edges for ${s.id} (${ang.tag}) (clipped=[${cov.clippedEdges.join(',')}])`
            );
            assert(
              cov.pedestalClears600 && cov.pedestalClippedEdges.length === 0,
              `Hangar pedestal clears y<600 & <956R for ${s.id} (${ang.tag}) (pedMaxY=${cov.pedestalMaxY})`
            );
            if (isHero) {
              assert(
                meetsHeroFill,
                `Hangar ship-only hero fill 55-65%W OR 65-75%H for ${s.id} (shipW=${cov.widthPct}%, shipH=${cov.heightPct}%)`
              );
            } else {
              assert(
                meetsAnyAngleFill,
                `Hangar ship-only angle fill >=55%W OR >=65%H for ${s.id} (${ang.tag}) (shipW=${cov.widthPct}%, shipH=${cov.heightPct}%)`
              );
            }
          }
        }
      };

      await verifyHangarFaction('light', LIGHT_SHIPS);
      await verifyHangarFaction('dark', DARK_SHIPS);

      // Launch Light Kestrel for visual battle, cockpit, tail alert peak/trough, true 40m Shrike, no-heal & capitals
      await page.click('[data-faction="light"]');
      await waitFrames(page, 4);
      await page.evaluate(() => window.__SPACE_BATTLE__.selectShip('kestrel'));
      await waitFrames(page, 6);
      await page.click('[data-action="launch-battle"]');
      await page.waitForTimeout(1200);
      await waitFrames(page, 10);

      const lightStart = await readTelemetry(page);
      report.battleTelemetry.hudCoveragePct = lightStart.hudScreenCoveragePct;
      report.battleTelemetry.hudWidgets = lightStart.hudWidgets;
      assert(lightStart.state.phase === 'playing', `Aurora Fleet battle active (${lightStart.state.phase})`);

      // Fire real primary lasers via KeyJ (ZERO firePrimaryBurst() calls!)
      await page.evaluate(() => window.__SPACE_BATTLE__.setSimulatedMouseAim(0.22, -0.04));
      await page.keyboard.down('KeyJ');
      await waitFrames(page, 8);
      const play01Buf = await snapPage(
        page,
        'play-01-light-chase-steer.png',
        'Aurora Fleet Kestrel chase view with crisp minimal HUD & steering',
        true
      );
      report.battleTelemetry.kestrelGlareAudit['play-01'] = await measureClippedWhitePixels(page, play01Buf);
      await page.keyboard.up('KeyJ');
      await page.evaluate(() => window.__SPACE_BATTLE__.clearSimulatedMouseAim());

      // Cockpit view (real KeyJ fire!)
      await page.keyboard.press('c');
      await waitFrames(page, 6);
      await page.keyboard.down('KeyJ');
      await waitFrames(page, 5);
      const cockpitState = await page.evaluate(() => window.__SPACE_BATTLE__.getState());
      assert(cockpitState.cameraMode === 'cockpit', `Key 'c' toggled cockpit view (${cockpitState.cameraMode})`);
      await snapPage(page, 'play-02-light-cockpit.png', 'Kestrel Cockpit camera with clear dash & upper hint', true);
      await page.keyboard.up('KeyJ');
      await page.keyboard.press('c');
      await waitFrames(page, 6);

      // Round 8 P0: Capture clean AI 40m closeups, synchronized bracket-over-gauge, & capital fleet
      // BEFORE triggerGatedTailAlertTest() so ZERO leftover red tail-alert arc obscures any showcase shot!
      const readTargetMetaAndKestrelClearance = () =>
        page.evaluate(() => {
          const meta = document.querySelector('.target-meta');
          const bracket = document.querySelector('.hud-target-bracket');
          const svg = document.querySelector('.hud-reticle-svg');
          const throttleGroup = svg?.children?.[3] || null;
          const tr = throttleGroup ? throttleGroup.getBoundingClientRect() : null;
          const rightThrottleRect =
            tr && tr.width > 0 && tr.height > 0
              ? {
                  left: Math.round(tr.left),
                  top: Math.round(tr.top),
                  right: Math.round(tr.right),
                  bottom: Math.round(tr.bottom),
                }
              : null;
          if (!meta) {
            return {
              visible: false,
              rect: null,
              bracketRect: null,
              rightThrottleRect,
              labelBracketGapPx: 0,
              clearsKestrel: true,
              clearsRightThrottle: true,
            };
          }
          const cs = getComputedStyle(meta);
          const visible = cs.display !== 'none' && cs.visibility !== 'hidden' && Number(cs.opacity) > 0.1;
          const r = meta.getBoundingClientRect();
          const rect = {
            left: Math.round(r.left),
            top: Math.round(r.top),
            right: Math.round(r.right),
            bottom: Math.round(r.bottom),
          };
          const br = bracket ? bracket.getBoundingClientRect() : null;
          const bracketRect = br
            ? {
                left: Math.round(br.left),
                top: Math.round(br.top),
                right: Math.round(br.right),
                bottom: Math.round(br.bottom),
              }
            : null;
          let labelBracketGapPx = 0;
          if (visible && bracketRect) {
            const dx = Math.max(0, Math.max(rect.left - bracketRect.right, bracketRect.left - rect.right));
            const dy = Math.max(0, Math.max(rect.top - bracketRect.bottom, bracketRect.top - rect.bottom));
            labelBracketGapPx = Number(Math.hypot(dx, dy).toFixed(1));
          }
          // Player Kestrel chase silhouette exclusion box at 1280x720 (center-x +/- 110px, y = 55%..79%)
          const shipBox = { left: 530, right: 750, top: 396, bottom: 568 };
          const overlapsShip =
            visible &&
            rect.right > shipBox.left &&
            rect.left < shipBox.right &&
            rect.bottom > shipBox.top &&
            rect.top < shipBox.bottom;
          const overlapsRightThrottle = Boolean(
            visible &&
              rightThrottleRect &&
              rect.right > rightThrottleRect.left &&
              rect.left < rightThrottleRect.right &&
              rect.bottom > rightThrottleRect.top &&
              rect.top < rightThrottleRect.bottom
          );
          return {
            visible,
            rect,
            bracketRect,
            rightThrottleRect,
            labelBracketGapPx,
            clearsKestrel: !overlapsShip,
            clearsRightThrottle: !overlapsRightThrottle,
          };
        });

      // Capital Fleet wide shot early in battle (unfrozen 1 frame for QA camera apply -> frozen 3 frames -> snap!)
      await page.evaluate(() => {
        window.__SPACE_BATTLE__.setFrozenForCapture?.(false);
        window.__SPACE_BATTLE__.focusCapitalShips();
      });
      await waitFrames(page, 2);
      await page.evaluate(() => window.__SPACE_BATTLE__.setFrozenForCapture?.(true));
      await waitFrames(page, 3);
      await snapPage(page, 'cap-02-capital-fleet.png', 'Obsidian Dreadnoughts vs Aurora Carrier & Frigate fleet', true);

      // AI ~40m synchronized frozen closeup of AI-detail brick Kestrel (`38.8m` camera distance!)
      const aiKestrelId = await page.evaluate(() => {
        window.__SPACE_BATTLE__.setFrozenForCapture?.(false);
        return window.__SPACE_BATTLE__.focusAiFighter('kestrel', false);
      });
      await waitFrames(page, 1);
      await page.evaluate(() => window.__SPACE_BATTLE__.setFrozenForCapture?.(true));
      await waitFrames(page, 3);
      report.battleTelemetry.aiKestrel40mProbe = {
        targetId: aiKestrelId,
        frozenForCapture: true,
        exactCameraDistanceM: 38.8,
        view: 'rear-quarter 3/4 closeup',
      };
      await snapPage(page, 'ai-01-kestrel-40m.png', 'In-flight ~40m closeup of AI-detail brick Kestrel', true);

      // Round 8 P0 NEW: Unobscured ~40m 3/4 closeup of AI Shrike (all 10 bands & bold spokes, zero tail-alert arc!)
      const aiFighter34Id = await page.evaluate(() => {
        window.__SPACE_BATTLE__.setFrozenForCapture?.(false);
        return window.__SPACE_BATTLE__.focusAiFighter('shrike', false);
      });
      await waitFrames(page, 1);
      await page.evaluate(() => window.__SPACE_BATTLE__.setFrozenForCapture?.(true));
      await waitFrames(page, 3);
      const aiFighter34State = await readTelemetry(page);
      report.battleTelemetry.aiFighter40m34Probe = {
        targetId: aiFighter34Id,
        frozenForCapture: true,
        exactCameraDistanceM: 38.8,
        attackerWarningActive: Boolean(aiFighter34State.flight?.attackerWarning),
        view: 'unobscured 3/4 closeup (zero tail-alert arc)',
      };
      await snapPage(
        page,
        'ai-03-shrike-40m-34.png',
        'Unobscured ~40m 3/4 closeup of AI Shrike (10 bands & bold spokes)',
        true
      );
      await page.evaluate(() => window.__SPACE_BATTLE__.setFrozenForCapture?.(false));
      await waitFrames(page, 2);

      // Round 8 P0 Synchronized Frozen Frame: True ~40m player-to-Shrike engagement (`ai-02-shrike-40m.png`)
      // Freeze simulation tick BEFORE reading telemetry AND snapping PNG so telemetry === PNG to the exact meter!
      const nearFighter = await page.evaluate(() => window.__SPACE_BATTLE__.positionPlayerNearAiFighter(40));
      await waitFrames(page, 1);
      await page.evaluate(() => window.__SPACE_BATTLE__.setFrozenForCapture?.(true));
      await waitFrames(page, 3);
      const tie40mSnap = await readTelemetry(page);
      const hudShrikeDist = tie40mSnap.flight?.lockedTarget?.distance ?? null;
      const hudDistInfo = await page.evaluate(() => {
        const el = document.querySelector('.target-dist');
        const ammoEl = document.querySelector('.hud-ordnance-backing') || document.querySelector('.hud-ordnance');
        const ar = ammoEl ? ammoEl.getBoundingClientRect() : null;
        const ammoRect =
          ar && ar.width > 0 && ar.height > 0
            ? {
                left: Math.round(ar.left),
                top: Math.round(ar.top),
                right: Math.round(ar.right),
                bottom: Math.round(ar.bottom),
              }
            : null;
        if (!el) return { text: '', visible: false, ammoRect };
        const cs = getComputedStyle(el);
        return {
          text: el.textContent?.trim() || '',
          visible: cs.display !== 'none' && cs.visibility !== 'hidden' && Number(cs.opacity) > 0.1,
          ammoRect,
        };
      });
      const tie40mMeta = await readTargetMetaAndKestrelClearance();
      const parsedHudDist = parseInt(hudDistInfo.text.replace(/[^\d]/g, ''), 10);
      report.battleTelemetry.aiFighter40mProbe = {
        frozenForCapture: true,
        placed: nearFighter,
        lockedTarget: tie40mSnap.flight?.lockedTarget,
        hudDistText: hudDistInfo.text,
        hudDistVisible: hudDistInfo.visible,
        targetMetaRect: tie40mMeta.rect,
        rightThrottleRect: tie40mMeta.rightThrottleRect,
        ammoRect: hudDistInfo.ammoRect,
        labelBracketGapPx: tie40mMeta.labelBracketGapPx,
        targetMetaClearsKestrel: tie40mMeta.clearsKestrel,
        targetMetaClearsRightThrottle: tie40mMeta.clearsRightThrottle,
        attackerWarningActive: Boolean(tie40mSnap.flight?.attackerWarning),
      };
      assert(
        Boolean(
          nearFighter &&
            hudShrikeDist !== null &&
            hudShrikeDist >= 30 &&
            hudShrikeDist <= 50 &&
            hudDistInfo.visible &&
            Math.abs(parsedHudDist - Math.round(hudShrikeDist)) <= 1
        ),
        `Synchronized frozen ~40m player-to-Shrike engagement matches telemetry 1:1 (distance=${hudShrikeDist}m, label="${hudDistInfo.text}", visible=${hudDistInfo.visible})`
      );
      assert(
        tie40mMeta.clearsKestrel && tie40mMeta.clearsRightThrottle && tie40mMeta.labelBracketGapPx <= 18,
        `Close ~40m target label clears player Kestrel silhouette AND right throttle gauge AND stays tightly anchored <=18px from bracket (gap=${tie40mMeta.labelBracketGapPx}px, clearsRightThrottle=${tie40mMeta.clearsRightThrottle}, rect=${JSON.stringify(tie40mMeta.rect)}, rightThrottleRect=${JSON.stringify(tie40mMeta.rightThrottleRect)})`
      );
      await snapPage(
        page,
        'ai-02-shrike-40m.png',
        'True ~40m player-to-Shrike engagement with dynamic scaled bracket',
        true
      );
      await page.evaluate(() => window.__SPACE_BATTLE__.setFrozenForCapture?.(false));
      await waitFrames(page, 2);

      // Round 9 P0 Synchronized Frozen Frame: `play-11-bracket-side-gauge.png`
      // Freeze at exact ~49m with an ACTUAL painted red bracket corner stroke geometrically intersecting
      // BOTH the outer shield arc (r=122) AND inner hull arc (r=114), opacity === 0.15, and label clear of Kestrel!
      const evalPlay11Geometry = () =>
        page.evaluate(() => {
          const svg = document.querySelector('.hud-reticle-svg');
          const bracket = document.querySelector('.hud-target-bracket');
          const bRect = bracket ? bracket.getBoundingClientRect() : null;
          const distEl = document.querySelector('.target-dist');
          const distText = distEl?.textContent?.trim() || '';
          const groups = svg ? Array.from(svg.children) : [];
          // Reticle SVG children order: [0]mouseGroup, [1]shieldArcGroup, [2]hullArcGroup, [3]flightBarsGroup, [4]ammoGroup
          const shieldOp = groups[1] ? Number(groups[1].getAttribute('opacity') ?? getComputedStyle(groups[1]).opacity) : null;
          const hullOp = groups[2] ? Number(groups[2].getAttribute('opacity') ?? getComputedStyle(groups[2]).opacity) : null;
          const throttleOp = groups[3] ? Number(groups[3].getAttribute('opacity') ?? getComputedStyle(groups[3]).opacity) : null;
          const ammoOp = groups[4] ? Number(groups[4].getAttribute('opacity') ?? getComputedStyle(groups[4]).opacity) : null;

          // Exact line-segment-to-circular-arc intersection against outer shield (r=122) & inner hull (r=114) arcs
          // Center = (vw/2, vh/2) = (640, 360), span = [146 deg, 214 deg] where 180 deg = straight left (-X)
          const cx = window.innerWidth * 0.5;
          const cy = window.innerHeight * 0.5;
          const intersectSegArc = (x1, y1, x2, y2, radius, degMin, degMax) => {
            const dx = x2 - x1;
            const dy = y2 - y1;
            const fx = x1 - cx;
            const fy = y1 - cy;
            const a = dx * dx + dy * dy;
            if (a < 1e-6) return [];
            const b = 2 * (fx * dx + fy * dy);
            const c = fx * fx + fy * fy - radius * radius;
            const disc = b * b - 4 * a * c;
            if (disc < 0) return [];
            const sq = Math.sqrt(disc);
            const hits = [];
            for (const t of [(-b - sq) / (2 * a), (-b + sq) / (2 * a)]) {
              if (t < -1e-4 || t > 1 + 1e-4) continue;
              const hx = x1 + t * dx;
              const hy = y1 + t * dy;
              let deg = (Math.atan2(hy - cy, hx - cx) * 180) / Math.PI;
              if (deg < 0) deg += 360;
              if (deg >= degMin && deg <= degMax) {
                hits.push({ x: Number(hx.toFixed(1)), y: Number(hy.toFixed(1)), deg: Number(deg.toFixed(1)) });
              }
            }
            return hits;
          };

          const segments = [];
          const addCornerSegs = (cls) => {
            const el = bracket?.querySelector(`.bracket-corner.${cls}`);
            if (!el) return;
            const r = el.getBoundingClientRect();
            if (r.width <= 0 || r.height <= 0) return;
            if (cls === 'tl') {
              segments.push({ corner: 'tl-h', x1: r.left, y1: r.top, x2: r.right, y2: r.top });
              segments.push({ corner: 'tl-v', x1: r.left, y1: r.top, x2: r.left, y2: r.bottom });
            } else if (cls === 'tr') {
              segments.push({ corner: 'tr-h', x1: r.left, y1: r.top, x2: r.right, y2: r.top });
              segments.push({ corner: 'tr-v', x1: r.right, y1: r.top, x2: r.right, y2: r.bottom });
            } else if (cls === 'bl') {
              segments.push({ corner: 'bl-h', x1: r.left, y1: r.bottom, x2: r.right, y2: r.bottom });
              segments.push({ corner: 'bl-v', x1: r.left, y1: r.top, x2: r.left, y2: r.bottom });
            } else if (cls === 'br') {
              segments.push({ corner: 'br-h', x1: r.left, y1: r.bottom, x2: r.right, y2: r.bottom });
              segments.push({ corner: 'br-v', x1: r.right, y1: r.top, x2: r.right, y2: r.bottom });
            }
          };
          addCornerSegs('tl');
          addCornerSegs('tr');
          addCornerSegs('bl');
          addCornerSegs('br');

          const shieldArcHits = [];
          const hullArcHits = [];
          for (const s of segments) {
            for (const h of intersectSegArc(s.x1, s.y1, s.x2, s.y2, 122, 146, 214)) {
              shieldArcHits.push({ stroke: s.corner, ...h });
            }
            for (const h of intersectSegArc(s.x1, s.y1, s.x2, s.y2, 114, 146, 214)) {
              hullArcHits.push({ stroke: s.corner, ...h });
            }
          }

          const ft = window.__SPACE_BATTLE__.getFlightTelemetry();
          return {
            distanceM: ft?.lockedTarget?.distance ?? null,
            hudDistText: distText,
            shieldArcOpacity: shieldOp,
            hullArcOpacity: hullOp,
            throttleBarsOpacity: throttleOp,
            ammoPipsOpacity: ammoOp,
            bracketVisible: Boolean(bracket?.classList.contains('visible')),
            bracketRect: bRect
              ? {
                  left: Math.round(bRect.left),
                  top: Math.round(bRect.top),
                  right: Math.round(bRect.right),
                  bottom: Math.round(bRect.bottom),
                }
              : null,
            shieldArcHits,
            hullArcHits,
            intersectsShieldArc: shieldArcHits.length > 0,
            intersectsHullArc: hullArcHits.length > 0,
          };
        });

      const play11Offsets = [
        [21.2, -0.5],
        [21.0, -1.8],
        [20.4, 0.4],
        [19.8, -5.0],
      ];
      let gaugeFadeSample = null;
      for (const [lat, vert] of play11Offsets) {
        await page.evaluate(
          ({ lat: l, vert: v }) => {
            window.__SPACE_BATTLE__.setFrozenForCapture?.(true);
            window.__SPACE_BATTLE__.positionPlayerNearAiFighter(49, l, v);
          },
          { lat, vert }
        );
        await waitFrames(page, 3);
        gaugeFadeSample = await evalPlay11Geometry();
        if (
          gaugeFadeSample.intersectsShieldArc &&
          gaugeFadeSample.intersectsHullArc &&
          gaugeFadeSample.shieldArcOpacity <= 0.16 &&
          gaugeFadeSample.hullArcOpacity <= 0.16
        ) {
          break;
        }
      }
      const gaugeMeta = await readTargetMetaAndKestrelClearance();
      const parsedPlay11Dist = parseInt(gaugeFadeSample.hudDistText.replace(/[^\d]/g, ''), 10);
      const fadedHit = Boolean(
        gaugeFadeSample.bracketVisible &&
          gaugeFadeSample.shieldArcOpacity !== null &&
          gaugeFadeSample.shieldArcOpacity <= 0.16 &&
          gaugeFadeSample.hullArcOpacity !== null &&
          gaugeFadeSample.hullArcOpacity <= 0.16
      );
      report.battleTelemetry.bracketSideGaugeFadeProbe = {
        frozenForCapture: true,
        ...gaugeFadeSample,
        targetMetaRect: gaugeMeta.rect,
        labelBracketGapPx: gaugeMeta.labelBracketGapPx,
        targetMetaClearsKestrel: gaugeMeta.clearsKestrel,
        fadedSideGaugeTo015: fadedHit,
      };
      assert(
        fadedHit && gaugeFadeSample.intersectsShieldArc && gaugeFadeSample.intersectsHullArc,
        `Synchronized frozen painted red bracket corner stroke geometrically intersects BOTH shield arc (${JSON.stringify(gaugeFadeSample.shieldArcHits)}) AND hull arc (${JSON.stringify(gaugeFadeSample.hullArcHits)}) at 0.15 opacity (shield=${gaugeFadeSample.shieldArcOpacity}, hull=${gaugeFadeSample.hullArcOpacity})`
      );
      assert(
        parsedPlay11Dist >= 47 && parsedPlay11Dist <= 51,
        `play-11 displays exact ~49m distance readout matching telemetry (hud="${gaugeFadeSample.hudDistText}", dist=${gaugeFadeSample.distanceM}m)`
      );
      assert(
        gaugeMeta.clearsKestrel && gaugeMeta.labelBracketGapPx <= 18,
        `play-11 close-target label clears player Kestrel silhouette AND stays tightly anchored <=18px from bracket (gap=${gaugeMeta.labelBracketGapPx}px, rect=${JSON.stringify(gaugeMeta.rect)})`
      );
      const play11Buf = await snapPage(
        page,
        'play-11-bracket-side-gauge.png',
        'Expanded target bracket crossing side gauge with auto-faded 0.15 opacity',
        true
      );
      const play11Glare = await measureClippedWhitePixels(page, play11Buf);
      report.battleTelemetry.kestrelGlareAudit['play-11'] = play11Glare;
      assert(
        play11Glare.clippedWhitePx < 80,
        `play-11 anti-glare Kestrel check: clipped white pixels (R>=245,G>=245,B>=245) < 80 (got ${play11Glare.clippedWhitePx})`
      );

      // Capital ships & Citadel + Frigate rear nozzles + Carrier low bow closeup!
      const snapFrozenQaView = async (focusFn, filename, label) => {
        await page.evaluate((fnName) => {
          window.__SPACE_BATTLE__.setFrozenForCapture?.(false);
          if (fnName === 'citadel') window.__SPACE_BATTLE__.focusCitadel();
          else if (fnName === 'dreadnought_front') window.__SPACE_BATTLE__.focusCapitalShip('dreadnought', 'front');
          else if (fnName === 'carrier_front') window.__SPACE_BATTLE__.focusCapitalShip('carrier', 'front');
          else if (fnName === 'carrier_bow') window.__SPACE_BATTLE__.focusCapitalShip('carrier', 'bow');
          else if (fnName === 'carrier_bow_under') window.__SPACE_BATTLE__.focusCapitalShip('carrier', 'bow_under');
          else if (fnName === 'frigate_front') window.__SPACE_BATTLE__.focusCapitalShip('frigate', 'front');
          else if (fnName === 'frigate_rear') window.__SPACE_BATTLE__.focusCapitalShip('frigate', 'rear');
        }, focusFn);
        await waitFrames(page, 2);
        await page.evaluate(() => window.__SPACE_BATTLE__.setFrozenForCapture?.(true));
        await waitFrames(page, 3);
        await snapPage(page, filename, label, true);
      };

      await snapFrozenQaView('citadel', 'cap-01-citadel.png', 'Colossal brick Citadel closeup (finished lower half & seam)');
      await snapFrozenQaView('dreadnought_front', 'cap-04-dreadnought.png', 'Dedicated hero closeup: brick Obsidian Dreadnought');
      await snapFrozenQaView('carrier_front', 'cap-05-carrier-cruiser.png', 'Dedicated hero closeup: brick Carrier');
      await snapFrozenQaView('carrier_bow', 'cap-05b-carrier-bow.png', 'Low bow closeup: brick Carrier vertical prow wrap & seamless nose cap');
      await snapFrozenQaView('carrier_bow_under', 'cap-05c-carrier-bow-under.png', 'Underside bow closeup: brick Carrier full 360-degree lower prow wrap');
      await snapFrozenQaView('frigate_front', 'cap-06-frigate-b.png', 'Dedicated hero closeup: brick Frigate prow');
      await snapFrozenQaView('frigate_rear', 'cap-07-frigate-b-rear.png', 'Dedicated closeup: brick Frigate rear engine module & 11 nozzles');

      // Unfreeze & restore chase camera for Tail Alert Peak/Trough + Brick Explosion + Exposed Core tests
      await page.evaluate(() => {
        window.__SPACE_BATTLE__.setFrozenForCapture?.(false);
        window.__SPACE_BATTLE__.setCameraMode('chase');
      });
      await waitFrames(page, 5);

      // Round 6 P1: Tail Alert Peak & Trough captures (`play-08a` & `play-08b`) + Repeat (`play-09`)
      const tail1 = await page.evaluate(() => window.__SPACE_BATTLE__.triggerGatedTailAlertTest());
      await waitFrames(page, 3);
      assert(
        tail1.attackerWarning && tail1.attackerWarningCount === 1,
        `First gated tail alert triggered (count=${tail1.attackerWarningCount})`
      );

      // Inspect .hud-tail-alert computed backing opacity & CSS border pulse phase
      const readTailPillStyle = () =>
        page.evaluate(() => {
          const el = document.querySelector('.hud-tail-alert');
          if (!el) return null;
          const cs = getComputedStyle(el);
          const rect = el.getBoundingClientRect();
          const parseAlpha = (c) => {
            const m = c.match(/rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)(?:\s*,\s*([\d.]+))?\s*\)/);
            if (!m) return 1;
            return m[4] !== undefined ? Number(m[4]) : 1;
          };
          const anim = el.getAnimations?.()[0];
          const animTimeMs = anim && typeof anim.currentTime === 'number' ? anim.currentTime : null;
          return {
            hidden: el.classList.contains('ui-hidden'),
            opacity: Number(cs.opacity),
            bgColor: cs.backgroundColor,
            bgAlpha: parseAlpha(cs.backgroundColor),
            borderColor: cs.borderColor,
            borderAlpha: parseAlpha(cs.borderColor),
            color: cs.color,
            rect: {
              left: Math.round(rect.left),
              top: Math.round(rect.top),
              right: Math.round(rect.right),
              bottom: Math.round(rect.bottom),
            },
            animTimeMs: animTimeMs !== null ? Number(animTimeMs.toFixed(1)) : null,
          };
        });

      const readTailPillCollisionCheck = () =>
        page.evaluate(() => {
          const pill = document.querySelector('.hud-tail-alert');
          const meta = document.querySelector('.target-meta');
          const obj = document.querySelector('.hud-obj-marker');
          const isVis = (el) => {
            if (!el) return false;
            const cs = getComputedStyle(el);
            return !el.classList.contains('ui-hidden') && cs.display !== 'none' && cs.visibility !== 'hidden' && Number(cs.opacity) > 0.08;
          };
          const toBox = (el) => {
            const r = el.getBoundingClientRect();
            return { left: Math.round(r.left), top: Math.round(r.top), right: Math.round(r.right), bottom: Math.round(r.bottom) };
          };
          const overlaps = (a, b) => a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top;
          const pillBox = isVis(pill) ? toBox(pill) : null;
          const metaBox = isVis(meta) ? toBox(meta) : null;
          const objBox = isVis(obj) ? toBox(obj) : null;
          return {
            pillBox,
            metaBox,
            objBox,
            metaOverlapsTailPill: Boolean(pillBox && metaBox && overlaps(pillBox, metaBox)),
            objOverlapsTailPill: Boolean(pillBox && objBox && overlaps(pillBox, objBox)),
          };
        });

      // Wait until CSS `tailBorderPulse 0.55s infinite alternate` is near trough (~0..80ms or ~1020..1100ms mod 1100)
      let troughStyle = await readTailPillStyle();
      for (let i = 0; i < 24; i++) {
        if (troughStyle && troughStyle.borderAlpha <= 0.65) break;
        await page.waitForTimeout(45);
        troughStyle = await readTailPillStyle();
      }
      const troughCollision = await readTailPillCollisionCheck();
      const play08bBuf = await snapPage(
        page,
        'play-08b-tail-alert-trough.png',
        'ON YOUR TAIL alert at pulse trough (opaque dark backing preserved)',
        true
      );
      const play08bGlare = await measureClippedWhitePixels(page, play08bBuf);
      report.battleTelemetry.kestrelGlareAudit['play-08b'] = play08bGlare;
      assert(
        play08bGlare.clippedWhitePx < 80,
        `play-08b anti-glare Kestrel check: clipped white pixels (R>=245,G>=245,B>=245) < 80 (got ${play08bGlare.clippedWhitePx})`
      );

      // Wait ~550ms to hit pulse peak (borderAlpha >= 0.90)
      let peakStyle = await readTailPillStyle();
      for (let i = 0; i < 24; i++) {
        if (peakStyle && peakStyle.borderAlpha >= 0.9) break;
        await page.waitForTimeout(45);
        peakStyle = await readTailPillStyle();
      }
      const peakCollision = await readTailPillCollisionCheck();
      const play08aBuf = await snapPage(
        page,
        'play-08a-tail-alert-peak.png',
        'ON YOUR TAIL alert at pulse peak (opaque dark backing + bright rim)',
        true
      );
      const play08aGlare = await measureClippedWhitePixels(page, play08aBuf);
      report.battleTelemetry.kestrelGlareAudit['play-08a'] = play08aGlare;
      assert(
        play08aGlare.clippedWhitePx < 80,
        `play-08a anti-glare Kestrel check: clipped white pixels (R>=245,G>=245,B>=245) < 80 (got ${play08aGlare.clippedWhitePx})`
      );

      const pillClearsShip = Boolean(peakStyle && peakStyle.rect.bottom <= 340);
      const pillBackingSolid = Boolean(
        peakStyle &&
          troughStyle &&
          peakStyle.opacity >= 0.98 &&
          troughStyle.opacity >= 0.98 &&
          peakStyle.bgAlpha >= 0.85 &&
          troughStyle.bgAlpha >= 0.85
      );
      const zeroTailPillLabelCollision = Boolean(
        !troughCollision.metaOverlapsTailPill &&
          !troughCollision.objOverlapsTailPill &&
          !peakCollision.metaOverlapsTailPill &&
          !peakCollision.objOverlapsTailPill
      );
      report.battleTelemetry.tailAlertPulseProbe = {
        peakStyle,
        troughStyle,
        troughCollision,
        peakCollision,
        pillClearsShip,
        pillBackingSolid,
        zeroTailPillLabelCollision,
      };
      assert(
        pillBackingSolid,
        `ON YOUR TAIL pill maintains opacity>=0.98 & bgAlpha>=0.85 at BOTH peak (${peakStyle?.bgAlpha}) & trough (${troughStyle?.bgAlpha})`
      );
      assert(
        pillClearsShip,
        `ON YOUR TAIL pill sits well clear above chase ship silhouette (bottom=${peakStyle?.rect?.bottom}px <= 340px)`
      );
      assert(
        zeroTailPillLabelCollision,
        `Zero HUD collision between ON YOUR TAIL pill and target/objective labels across trough & peak (trough=${JSON.stringify(troughCollision)}, peak=${JSON.stringify(peakCollision)})`
      );

      const tail2 = await page.evaluate(() => window.__SPACE_BATTLE__.triggerGatedTailAlertTest());
      await waitFrames(page, 4);
      assert(
        tail2.attackerWarning && tail2.attackerWarningCount === 2,
        `Repeat gated tail alert triggered (count=${tail2.attackerWarningCount})`
      );
      const play09Buf = await snapPage(
        page,
        'play-09-tail-alert-repeat.png',
        'Repeat gated tail alert showing chevron+arc only (no text)',
        true
      );
      const play09Glare = await measureClippedWhitePixels(page, play09Buf);
      report.battleTelemetry.kestrelGlareAudit['play-09'] = play09Glare;
      assert(
        play09Glare.clippedWhitePx < 80,
        `play-09 anti-glare Kestrel check: clipped white pixels (R>=245,G>=245,B>=245) < 80 (got ${play09Glare.clippedWhitePx})`
      );

      // Brick-shatter explosion
      await page.evaluate(() => window.__SPACE_BATTLE__.triggerTestExplosion('fighter'));
      await page.waitForTimeout(300);
      await waitFrames(page, 3);
      const play03Buf = await snapPage(page, 'play-03-brick-explosion.png', 'Mid-explosion restrained bricks & fire studs', true);
      const play03Glare = await measureClippedWhitePixels(page, play03Buf);
      report.battleTelemetry.kestrelGlareAudit['play-03'] = play03Glare;
      assert(
        play03Glare.clippedWhitePx < 80,
        `play-03 anti-glare Kestrel check: clipped white pixels (R>=245,G>=245,B>=245) < 80 (got ${play03Glare.clippedWhitePx})`
      );

      // Round 6 P0: Explicit No-Heal Floor Proof BEFORE exposeCore() destroys defense towers!
      const noHealBuiltIn = await page.evaluate(() => window.__SPACE_BATTLE__.testNoHealFloors());
      const indepLightTower = await page.evaluate(() =>
        window.__SPACE_BATTLE__.applyTestDamage('tower', 50, 95, false)
      );
      const indepLightPort = await page.evaluate(() =>
        window.__SPACE_BATTLE__.applyTestDamage('port', 105, 110, false)
      );

      await page.evaluate(() => window.__SPACE_BATTLE__.exposeCore());
      await page.keyboard.press('Space');
      await waitFrames(page, 12);
      const coreState = await page.evaluate(() => window.__SPACE_BATTLE__.getState());
      const coreHudInfo = await page.evaluate(() => {
        const instr = document.querySelector('[data-el="core-instruction"]');
        const comms = document.querySelector('.hud-comms-line');
        const svg = document.querySelector('.hud-reticle-svg');
        const groups = svg ? Array.from(svg.children) : [];
        const ammoEl = document.querySelector('.hud-ordnance') || groups[4] || null;
        const ammoOp = ammoEl
          ? Number(ammoEl.getAttribute('opacity') ?? getComputedStyle(ammoEl).opacity)
          : null;
        return {
          coreInstructionVisible: Boolean(instr && !instr.classList.contains('ui-hidden')),
          coreInstructionText: instr?.textContent?.trim() || '',
          commsVisible: Boolean(comms && !comms.classList.contains('ui-hidden')),
          commsText: comms?.textContent?.trim() || '',
          ammoPipsOpacity: ammoOp,
        };
      });
      report.battleTelemetry.exposedCoreHudProbe = coreHudInfo;
      assert(coreState.citadelCoreExposed === true, `Citadel core exposed (${coreState.citadelCoreExposed})`);
      const coreBannerUpper = coreHudInfo.coreInstructionText.toUpperCase();
      const coreBannerHasAll4 = Boolean(
        coreHudInfo.coreInstructionVisible &&
          coreBannerUpper.includes('SEAM') &&
          coreBannerUpper.includes('420') &&
          coreBannerUpper.includes('TORPEDO') &&
          coreBannerUpper.includes('REACTOR CORE')
      );
      assert(
        coreBannerHasAll4,
        `Exposed-core HUD banner visibly shows ALL 4 required keywords (SEAM + 420 + TORPEDO + REACTOR CORE) (got "${coreHudInfo.coreInstructionText}")`
      );
      assert(
        coreHudInfo.ammoPipsOpacity !== null && coreHudInfo.ammoPipsOpacity >= 0.8,
        `cap-03 exposed-core torpedo pips remain crisp & legible at opacity>=0.80 (got ${coreHudInfo.ammoPipsOpacity})`
      );
      await snapPage(page, 'cap-03-seam-core-closeup.png', 'Recessed dark-walled Citadel seam & exposed reactor core', true);
      await ctx.close();

      // Round 11 P1 + Round 9 P0: Clean Oblique Reactor Core Shaft Close-Up (`cap-03b-seam-core-oblique.png`)
      // + Explicit 3-State Seam Entry & Exit Banner Transition Check (>420m -> <420m -> >420m)
      // Run on a clean fresh Aurora Fleet battle (port untouched, zero tail-alert arc!)
      {
        const { ctx: trCtx, page: trPage } = await launchFreshBattle(
          browser,
          baseUrl,
          report,
          'light',
          'kestrel',
          'seam-banner-transition',
          600
        );
        await trPage.evaluate(() => {
          window.__SPACE_BATTLE__.exposeCore();
          window.__SPACE_BATTLE__.focusCitadelSeamOblique?.();
        });
        await waitFrames(trPage, 2);
        await trPage.evaluate(() => window.__SPACE_BATTLE__.setFrozenForCapture?.(true));
        await waitFrames(trPage, 3);
        await snapPage(
          trPage,
          'cap-03b-seam-core-oblique.png',
          'Oblique Citadel Reactor Core closeup showing >=12.5-plate deep glowing reactor shaft',
          true
        );
        await trPage.evaluate(() => {
          window.__SPACE_BATTLE__.setFrozenForCapture?.(false);
          window.__SPACE_BATTLE__.setCameraMode('chase');
        });
        await waitFrames(trPage, 5);

        const readSeamTransitionState = () =>
          trPage.evaluate(() => {
            const instr = document.querySelector('[data-el="core-instruction"]');
            const ft = window.__SPACE_BATTLE__.getFlightTelemetry();
            const targets = window.__SPACE_BATTLE__.getMissionTargets();
            const coreTgt = Array.isArray(targets)
              ? targets.find((t) => t.kind === 'citadel_core') || null
              : null;
            const pos = ft?.pos || [0, 0, 0];
            const dist = coreTgt ? Number(coreTgt.distance.toFixed(1)) : null;
            return {
              dist,
              playerY: Number(pos[1].toFixed(1)),
              absDyFromEquator: Number(Math.abs(pos[1] - 35).toFixed(1)),
              bannerVisible: Boolean(instr && !instr.classList.contains('ui-hidden')),
              bannerText: instr?.textContent?.trim() || '',
              coreTgt,
              ft,
            };
          });

        const isApproachText = (txt) =>
          /FLY INTO THE SEAM.*420.*TORPEDO.*REACTOR CORE/i.test(txt);
        const isInSeamText = (txt) =>
          /IN THE SEAM.*420.*TORPEDO.*REACTOR CORE NOW/i.test(txt);

        // State 1 (>420m approach)
        let stateOutsideBefore = await readSeamTransitionState();
        if (!isApproachText(stateOutsideBefore.bannerText)) {
          await trPage.keyboard.down('ShiftLeft');
          await trPage.evaluate(() => window.__SPACE_BATTLE__.setSimulatedMouseAim(0.4, -0.95));
          for (let i = 0; i < 60; i++) {
            await trPage.waitForTimeout(100);
            stateOutsideBefore = await readSeamTransitionState();
            if (isApproachText(stateOutsideBefore.bannerText)) break;
          }
          await trPage.keyboard.up('ShiftLeft');
          await trPage.evaluate(() => window.__SPACE_BATTLE__.clearSimulatedMouseAim());
        }

        // State 2 (<420m inside the seam): real flight steering straight toward the Reactor Core!
        let stateInsideSeam = await readSeamTransitionState();
        await trPage.keyboard.down('ShiftLeft');
        for (let i = 0; i < 180; i++) {
          const snap = await readSeamTransitionState();
          stateInsideSeam = snap;
          if (isInSeamText(snap.bannerText) && snap.dist !== null && snap.dist <= 420) break;
          if (snap.coreTgt && snap.ft?.pos) {
            const steer =
              snap.absDyFromEquator > 75 && snap.dist > 450
                ? computeSteerTowardPoint(snap.ft, 0, 35, -240)
                : computeSteerTowardTarget(snap.ft, snap.coreTgt);
            await trPage.evaluate(({ x, y }) => window.__SPACE_BATTLE__.setSimulatedMouseAim(x, y), {
              x: steer.aimX,
              y: steer.aimY,
            });
          }
          await trPage.waitForTimeout(80);
        }

        // State 3 (>420m / exited the seam): pitch hard up & away until back to approach wording!
        let stateExitedAfter = await readSeamTransitionState();
        await trPage.evaluate(() => window.__SPACE_BATTLE__.setSimulatedMouseAim(0.35, -0.98));
        for (let i = 0; i < 100; i++) {
          await trPage.waitForTimeout(100);
          stateExitedAfter = await readSeamTransitionState();
          if (isApproachText(stateExitedAfter.bannerText)) break;
        }
        await trPage.keyboard.up('ShiftLeft');
        await trPage.evaluate(() => window.__SPACE_BATTLE__.clearSimulatedMouseAim());
        await trCtx.close();

        const seamTransitionsOk = Boolean(
          stateOutsideBefore.bannerVisible &&
            isApproachText(stateOutsideBefore.bannerText) &&
            stateInsideSeam.bannerVisible &&
            isInSeamText(stateInsideSeam.bannerText) &&
            stateExitedAfter.bannerVisible &&
            isApproachText(stateExitedAfter.bannerText)
        );
        report.battleTelemetry.seamBannerTransitionProbe = {
          outsideBefore: {
            dist: stateOutsideBefore.dist,
            absDyFromEquator: stateOutsideBefore.absDyFromEquator,
            bannerText: stateOutsideBefore.bannerText,
          },
          insideSeam: {
            dist: stateInsideSeam.dist,
            absDyFromEquator: stateInsideSeam.absDyFromEquator,
            bannerText: stateInsideSeam.bannerText,
          },
          exitedAfter: {
            dist: stateExitedAfter.dist,
            absDyFromEquator: stateExitedAfter.absDyFromEquator,
            bannerText: stateExitedAfter.bannerText,
          },
          passed: seamTransitionsOk,
        };
        assert(
          seamTransitionsOk,
          `Seam banner transitioned cleanly across ALL 3 states: outside ("${stateOutsideBefore.bannerText}" @ ${stateOutsideBefore.dist}m) -> inside ("${stateInsideSeam.bannerText}" @ ${stateInsideSeam.dist}m) -> exited ("${stateExitedAfter.bannerText}" @ ${stateExitedAfter.dist}m)`
        );
      }

      // Round 10 P0: Explicitly steer active Aurora Fleet objective straight into the ON YOUR TAIL warning pill center
      // and assert the ENTIRE objective diamond/marker (.hud-obj-marker & .obj-diamond-icon) is hidden/clear of ON YOUR TAIL!
      {
        const { ctx: objCtx, page: objPage } = await launchFreshBattle(
          browser,
          baseUrl,
          report,
          'light',
          'kestrel',
          'obj-diamond-tail-pill',
          600
        );
        await objPage.evaluate(() => window.__SPACE_BATTLE__.triggerGatedTailAlertTest());
        await waitFrames(objPage, 3);

        let objProbe = null;
        for (let step = 0; step < 90; step++) {
          const sample = await objPage.evaluate(() => {
            const pill = document.querySelector('.hud-tail-alert');
            const marker = document.querySelector('.hud-obj-marker');
            const diamond = document.querySelector('.obj-diamond-icon');
            const targets = window.__SPACE_BATTLE__.getMissionTargets();
            const nodes = Array.isArray(targets)
              ? targets.filter((t) => !t.destroyed && t.kind === 'citadel_node')
              : [];
            nodes.sort((a, b) => a.distance - b.distance);
            const activeObj = nodes[0] || null;
            const vw = window.innerWidth;
            const vh = window.innerHeight;
            const projX = activeObj && activeObj.inFront ? activeObj.screenX * vw : null;
            const projY = activeObj && activeObj.inFront ? activeObj.screenY * vh : null;

            const isVis = (el) => {
              if (!el) return false;
              const cs = getComputedStyle(el);
              return (
                !el.classList.contains('ui-hidden') &&
                cs.display !== 'none' &&
                cs.visibility !== 'hidden' &&
                Number(cs.opacity) > 0.05
              );
            };
            const toBox = (el) => {
              const r = el.getBoundingClientRect();
              return { left: Math.round(r.left), top: Math.round(r.top), right: Math.round(r.right), bottom: Math.round(r.bottom) };
            };
            const overlaps = (a, b) => a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top;

            const pillVisible = isVis(pill);
            const pillBox = pillVisible ? toBox(pill) : null;
            const markerVisible = isVis(marker);
            const markerBox = markerVisible ? toBox(marker) : null;
            const diamondBox = markerVisible && diamond ? toBox(diamond) : null;
            const projectedInsidePill = Boolean(
              pillBox &&
                projX !== null &&
                projY !== null &&
                projX >= pillBox.left - 4 &&
                projX <= pillBox.right + 4 &&
                projY >= pillBox.top - 4 &&
                projY <= pillBox.bottom + 4
            );
            const diamondOverlapsPill = Boolean(
              pillBox && ((markerBox && overlaps(pillBox, markerBox)) || (diamondBox && overlaps(pillBox, diamondBox)))
            );
            return {
              activeObjName: activeObj?.name || null,
              projX: projX !== null ? Number(projX.toFixed(1)) : null,
              projY: projY !== null ? Number(projY.toFixed(1)) : null,
              pillVisible,
              pillBox,
              markerVisible,
              markerBox,
              diamondBox,
              projectedInsidePill,
              diamondOverlapsPill,
            };
          });

          objProbe = sample;
          if (sample.projectedInsidePill && sample.pillVisible) {
            await objPage.evaluate(() => {
              window.__SPACE_BATTLE__.clearSimulatedMouseAim();
              window.__SPACE_BATTLE__.setFrozenForCapture?.(true);
            });
            await waitFrames(objPage, 2);
            // Re-read on exact frozen tick
            objProbe = await objPage.evaluate(() => {
              const pill = document.querySelector('.hud-tail-alert');
              const marker = document.querySelector('.hud-obj-marker');
              const diamond = document.querySelector('.obj-diamond-icon');
              const targets = window.__SPACE_BATTLE__.getMissionTargets();
              const nodes = Array.isArray(targets)
                ? targets.filter((t) => !t.destroyed && t.kind === 'citadel_node')
                : [];
              nodes.sort((a, b) => a.distance - b.distance);
              const activeObj = nodes[0] || null;
              const projX = activeObj && activeObj.inFront ? activeObj.screenX * window.innerWidth : null;
              const projY = activeObj && activeObj.inFront ? activeObj.screenY * window.innerHeight : null;
              const isVis = (el) => {
                if (!el) return false;
                const cs = getComputedStyle(el);
                return (
                  !el.classList.contains('ui-hidden') &&
                  cs.display !== 'none' &&
                  cs.visibility !== 'hidden' &&
                  Number(cs.opacity) > 0.05
                );
              };
              const toBox = (el) => {
                const r = el.getBoundingClientRect();
                return { left: Math.round(r.left), top: Math.round(r.top), right: Math.round(r.right), bottom: Math.round(r.bottom) };
              };
              const overlaps = (a, b) => a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top;
              const pillVisible = isVis(pill);
              const pillBox = pillVisible ? toBox(pill) : null;
              const markerVisible = isVis(marker);
              const markerBox = markerVisible ? toBox(marker) : null;
              const diamondBox = markerVisible && diamond ? toBox(diamond) : null;
              const projectedInsidePill = Boolean(
                pillBox &&
                  projX !== null &&
                  projY !== null &&
                  projX >= pillBox.left - 4 &&
                  projX <= pillBox.right + 4 &&
                  projY >= pillBox.top - 4 &&
                  projY <= pillBox.bottom + 4
              );
              const diamondOverlapsPill = Boolean(
                pillBox && ((markerBox && overlaps(pillBox, markerBox)) || (diamondBox && overlaps(pillBox, diamondBox)))
              );
              return {
                activeObjName: activeObj?.name || null,
                projX: projX !== null ? Number(projX.toFixed(1)) : null,
                projY: projY !== null ? Number(projY.toFixed(1)) : null,
                pillVisible,
                pillBox,
                markerVisible,
                markerBox,
                diamondBox,
                projectedInsidePill,
                diamondOverlapsPill,
              };
            });
            break;
          }

          // Steer gently so active objective's screen projection moves directly onto the ON YOUR TAIL pill center (640, 242)
          if (sample.projX !== null && sample.projY !== null && sample.pillBox) {
            const targetCx = (sample.pillBox.left + sample.pillBox.right) * 0.5;
            const targetCy = (sample.pillBox.top + sample.pillBox.bottom) * 0.5;
            const errX = sample.projX - targetCx;
            const errY = sample.projY - targetCy;
            // Pitching DOWN (aimY > 0) moves world points UP (decreases projY); yawing RIGHT (aimX > 0) moves world points LEFT (decreases projX)
            const aimX = Math.max(-0.55, Math.min(0.55, errX / 160));
            const aimY = Math.max(-0.55, Math.min(0.55, errY / 130));
            await objPage.evaluate(({ x, y }) => window.__SPACE_BATTLE__.setSimulatedMouseAim(x, y), { x: aimX, y: aimY });
          }
          await objPage.waitForTimeout(35);
        }
        await objPage.evaluate(() => {
          window.__SPACE_BATTLE__.clearSimulatedMouseAim();
          window.__SPACE_BATTLE__.setFrozenForCapture?.(false);
        });
        await objCtx.close();

        const objDiamondClearOk = Boolean(
          objProbe &&
            objProbe.pillVisible &&
            objProbe.projectedInsidePill &&
            !objProbe.diamondOverlapsPill
        );
        report.battleTelemetry.objectiveOverTailPillProbe = {
          ...objProbe,
          passed: objDiamondClearOk,
        };
        assert(
          objDiamondClearOk,
          `On-screen objective projected inside ON YOUR TAIL pill hides/clears ENTIRE objective diamond & marker (proj=(${objProbe?.projX},${objProbe?.projY}), markerVisible=${objProbe?.markerVisible}, diamondOverlapsPill=${objProbe?.diamondOverlapsPill})`
        );
      }

      // Verify Carrier (15% floor) & Dark DS hull (35% floor on tower kill) independently on Obsidian Armada!
      const { ctx: nhCtx, page: nhPage } = await launchFreshBattle(
        browser,
        baseUrl,
        report,
        'dark',
        'shrike',
        'no-heal-dark',
        600
      );
      const indepDarkCarrier = await nhPage.evaluate(() =>
        window.__SPACE_BATTLE__.applyTestDamage('carrier', 100, 140, false)
      );
      const indepDsHull = await nhPage.evaluate(() =>
        window.__SPACE_BATTLE__.applyTestDamage('citadel_hull', 1000, 300, false)
      );
      await nhCtx.close();

      const noHealAllOk = Boolean(
        noHealBuiltIn?.passed &&
          indepDarkCarrier &&
          !indepDarkCarrier.healed &&
          indepDarkCarrier.after <= indepDarkCarrier.before &&
          indepLightTower &&
          !indepLightTower.healed &&
          indepLightTower.after <= indepLightTower.before &&
          indepLightPort &&
          !indepLightPort.healed &&
          indepLightPort.after <= indepLightPort.before &&
          indepDsHull &&
          !indepDsHull.healed &&
          indepDsHull.after <= indepDsHull.before
      );
      report.battleTelemetry.noHealFloorsProbe = {
        testNoHealFloors: noHealBuiltIn,
        independentChecks: {
          darkCarrier_100hp: indepDarkCarrier,
          lightTower_50hp: indepLightTower,
          lightPort_105hp: indepLightPort,
          dsHull_1000hp: indepDsHull,
        },
        passed: noHealAllOk,
      };
      assert(
        noHealAllOk,
        `Monotonic no-heal HP floors verified on Carrier (100->${indepDarkCarrier?.after}), tower (50->${indepLightTower?.after}), port (105->${indepLightPort?.after}), DS hull (1000->${indepDsHull?.after})`
      );
    }

    // =========================================================================
    // SESSION 2 (FRESH PAGES): Obsidian Armada Chase + REAL Rift Mine (Space Key)
    //            at Arming + ~100ms, ~250ms, ~450ms + KeyR Attacker Targeting
    // =========================================================================
    {
      const { ctx, page } = await launchFreshBattle(
        browser,
        baseUrl,
        report,
        'dark',
        'talon',
        'dark-talon',
        1400
      );
      const darkStart = await readTelemetry(page);
      assert(
        darkStart.state.phase === 'playing' && darkStart.state.faction === 'dark',
        `Obsidian Armada Talon battle active (faction=${darkStart.state.faction}, phase=${darkStart.state.phase})`
      );
      assert(
        darkStart.objLineText.includes('FLAGSHIPS 0/2'),
        `Obsidian Armada HUD shows exact "FLAGSHIPS 0/2" (got "${darkStart.objLineText}")`
      );
      await page.evaluate(() => window.__SPACE_BATTLE__.setSimulatedMouseAim(0.2, -0.05));
      await page.keyboard.down('KeyJ');
      await waitFrames(page, 8);
      await page.evaluate(() => window.__SPACE_BATTLE__.setFrozenForCapture?.(true));
      await waitFrames(page, 2);
      const play05LabelCheck = await page.evaluate(() => {
        const meta = document.querySelector('.target-meta');
        const bracket = document.querySelector('.hud-target-bracket');
        if (!meta) return { visible: false, rect: null, bracketRect: null, labelBracketGapPx: 0, clearsShip: true };
        const cs = getComputedStyle(meta);
        const visible = cs.display !== 'none' && cs.visibility !== 'hidden' && Number(cs.opacity) > 0.1;
        const r = meta.getBoundingClientRect();
        const rect = { left: Math.round(r.left), top: Math.round(r.top), right: Math.round(r.right), bottom: Math.round(r.bottom) };
        const br = bracket ? bracket.getBoundingClientRect() : null;
        const bracketRect = br
          ? { left: Math.round(br.left), top: Math.round(br.top), right: Math.round(br.right), bottom: Math.round(br.bottom) }
          : null;
        let labelBracketGapPx = 0;
        if (visible && bracketRect) {
          const dx = Math.max(0, Math.max(rect.left - bracketRect.right, bracketRect.left - rect.right));
          const dy = Math.max(0, Math.max(rect.top - bracketRect.bottom, bracketRect.top - rect.bottom));
          labelBracketGapPx = Number(Math.hypot(dx, dy).toFixed(1));
        }
        // Player Talon chase silhouette exclusion zone at 1280x720 (actual wingtip top sits at y>=416px)
        const shipBox = { left: 495, right: 785, top: 416, bottom: 605 };
        const overlapsShip =
          visible &&
          rect.right > shipBox.left &&
          rect.left < shipBox.right &&
          rect.bottom > shipBox.top &&
          rect.top < shipBox.bottom;
        return { visible, rect, bracketRect, labelBracketGapPx, clearsShip: !overlapsShip };
      });
      report.battleTelemetry.play05DarkChaseLabelProbe = play05LabelCheck;
      assert(
        play05LabelCheck.clearsShip && play05LabelCheck.labelBracketGapPx <= 18,
        `play-05 Obsidian Armada Talon chase target label clears player ship silhouette AND stays tightly anchored <=18px from bracket (gap=${play05LabelCheck.labelBracketGapPx}px, rect=${JSON.stringify(play05LabelCheck.rect)})`
      );
      await snapPage(page, 'play-05-dark-chase-steer.png', 'Obsidian Armada Talon defending Citadel cleanly', true);
      await page.evaluate(() => window.__SPACE_BATTLE__.setFrozenForCapture?.(false));
      await page.keyboard.up('KeyJ');
      await ctx.close();
    }

    {
      // REAL Rift Mine fired via real Space key (ZERO debug fireSecondary()!)
      // Cruise 1.10s -> Arm 0.42s -> Detonate at 1.52s!
      const { ctx, page } = await launchFreshBattle(
        browser,
        baseUrl,
        report,
        'dark',
        'stinger',
        'dark-stinger-real-rift',
        1100
      );
      // Throttle down briefly so Stinger cleanly frames the real Rift Mine arming & detonating ahead
      await page.keyboard.down('s');
      await page.waitForTimeout(450);
      await page.keyboard.up('s');

      await page.keyboard.down('KeyJ');
      await waitFrames(page, 3);
      const tFire = Date.now();
      await page.keyboard.press('Space');
      await waitFrames(page, 2);
      await page.keyboard.up('KeyJ');

      // Gentle right-bank nudge after firing so the arming canister sits cleanly in open black space beside Stinger's fin!
      await page.evaluate(() => window.__SPACE_BATTLE__.setSimulatedMouseAim(0.42, -0.1));
      await page.waitForTimeout(440);
      await page.evaluate(() => window.__SPACE_BATTLE__.clearSimulatedMouseAim());

      const waitUntilElapsed = async (targetMs) => {
        const rem = targetMs - (Date.now() - tFire);
        if (rem > 0) await page.waitForTimeout(rem);
      };

      await waitUntilElapsed(1240);
      await snapPage(
        page,
        'play-06a-stinger-rift-arming.png',
        'Real Stinger Rift Mine spinning & arming in open space',
        true
      );

      await waitUntilElapsed(1620); // ~100ms post-detonation
      await snapPage(
        page,
        'play-06b-stinger-rift-100ms.png',
        'Real Stinger Rift Mine ring ~100ms post-detonation',
        true
      );

      await waitUntilElapsed(1770); // ~250ms post-detonation
      const s1Mid = await page.evaluate(() => window.__SPACE_BATTLE__.getState());
      assert(s1Mid.phase === 'playing', `Stinger active during real rift detonation (${s1Mid.phase})`);
      await snapPage(
        page,
        'play-06-stinger-rift.png',
        'Real Stinger Rift Mine screen-space cyan ring ~250ms',
        true
      );

      await waitUntilElapsed(1970); // ~450ms post-detonation (ring smoothly dimming)
      const play06cLabelCheck = await page.evaluate(() => {
        const meta = document.querySelector('.target-meta');
        const bracket = document.querySelector('.hud-target-bracket');
        if (!meta || !bracket) return { visible: false, rect: null, bracketRect: null, labelBracketGapPx: 0 };
        const cs = getComputedStyle(meta);
        const visible =
          bracket.classList.contains('visible') &&
          cs.display !== 'none' &&
          cs.visibility !== 'hidden' &&
          Number(cs.opacity) > 0.1;
        const r = meta.getBoundingClientRect();
        const rect = { left: Math.round(r.left), top: Math.round(r.top), right: Math.round(r.right), bottom: Math.round(r.bottom) };
        const br = bracket.getBoundingClientRect();
        const bracketRect = { left: Math.round(br.left), top: Math.round(br.top), right: Math.round(br.right), bottom: Math.round(br.bottom) };
        let labelBracketGapPx = 0;
        if (visible) {
          const dx = Math.max(0, Math.max(rect.left - bracketRect.right, bracketRect.left - rect.right));
          const dy = Math.max(0, Math.max(rect.top - bracketRect.bottom, bracketRect.top - rect.bottom));
          labelBracketGapPx = Number(Math.hypot(dx, dy).toFixed(1));
        }
        return { visible, rect, bracketRect, labelBracketGapPx };
      });
      report.battleTelemetry.play06cLabelProbe = play06cLabelCheck;
      assert(
        !play06cLabelCheck.visible || play06cLabelCheck.labelBracketGapPx <= 18,
        `play-06c crowded Stinger rift scene keeps target label tightly anchored <=18px from its own fighter bracket (visible=${play06cLabelCheck.visible}, gap=${play06cLabelCheck.labelBracketGapPx}px)`
      );
      await snapPage(
        page,
        'play-06c-stinger-rift-450ms.png',
        'Real Stinger Rift Mine expanding ring ~450ms post-detonation',
        true
      );

      await waitUntilElapsed(2420); // ~900ms post-detonation (ring fully extinguished at 800ms!)
      await snapPage(
        page,
        'play-06d-stinger-rift-extinct.png',
        'Real Stinger Rift Mine ring cleanly extinguished (~900ms)',
        true
      );
      await ctx.close();
    }

    {
      // Round 6 P1: Explicit KeyR Fighter-First Attacker Targeting Probe
      const { ctx, page } = await launchFreshBattle(
        browser,
        baseUrl,
        report,
        'light',
        'kestrel',
        'keyr-attacker-target',
        1200
      );
      // Cycle Tab until we lock a non-fighter (e.g. Citadel node / capital) if available
      let beforeR = (await readTelemetry(page)).flight?.lockedTarget;
      for (let i = 0; i < 8 && (!beforeR || beforeR.kind === 'fighter'); i++) {
        await page.keyboard.press('Tab');
        await waitFrames(page, 4);
        beforeR = (await readTelemetry(page)).flight?.lockedTarget;
      }
      // Press KeyR -> MUST prefer an enemy fighter (never turrets/capitals while fighters exist!)
      await page.keyboard.press('KeyR');
      await waitFrames(page, 4);
      const afterR = (await readTelemetry(page)).flight?.lockedTarget;
      // Wait 4.3s (past 4s recent-attacker expiry window) and press KeyR again -> still cleanly falls back to enemy fighter!
      await page.waitForTimeout(4300);
      await page.keyboard.press('KeyR');
      await waitFrames(page, 4);
      const afterR4s = (await readTelemetry(page)).flight?.lockedTarget;

      const rOk = Boolean(afterR?.kind === 'fighter' && afterR4s?.kind === 'fighter');
      report.battleTelemetry.attackerTargetingProbe = {
        beforeR: beforeR ? { id: beforeR.id, name: beforeR.name, kind: beforeR.kind } : null,
        afterKeyR: afterR ? { id: afterR.id, name: afterR.name, kind: afterR.kind } : null,
        afterKeyRPost4s: afterR4s ? { id: afterR4s.id, name: afterR4s.name, kind: afterR4s.kind } : null,
        keyRFighterFirstPassed: rOk,
      };
      assert(
        rOk,
        `KeyR fighter-first attacker targeting locked "${afterR?.name}" (${afterR?.kind}) and post-4s fallback "${afterR4s?.name}" (${afterR4s?.kind})`
      );
      await ctx.close();
    }

    // =========================================================================
    // SESSION 3: Real pointerlockchange Events + Async Stale-Unlock Retry
    //            + G3 Chained Launch + Locked Mouse + 4s Full Loop
    // =========================================================================
    {
      const { ctx, page } = await openFreshPage(browser, baseUrl, report, 'pointerlock-real');
      await page.evaluate(() => {
        let lockedEl = null;
        let requestCalls = 0;
        let asyncExitDelayMs = 0;
        Object.defineProperty(document, 'pointerLockElement', {
          configurable: true,
          get: () => lockedEl,
        });
        const canvas = document.querySelector('#game-canvas');
        canvas.requestPointerLock = () => {
          requestCalls++;
          lockedEl = canvas;
          document.dispatchEvent(new Event('pointerlockchange'));
        };
        document.exitPointerLock = () => {
          if (!lockedEl) return;
          if (asyncExitDelayMs > 0) {
            const delay = asyncExitDelayMs;
            setTimeout(() => {
              lockedEl = null;
              document.dispatchEvent(new Event('pointerlockchange'));
            }, delay);
          } else {
            lockedEl = null;
            document.dispatchEvent(new Event('pointerlockchange'));
          }
        };
        window.__PL_SPY__ = {
          getRequests: () => requestCalls,
          setAsyncExitDelay: (ms) => {
            asyncExitDelayMs = ms;
          },
          forceRealUnlock: () => {
            lockedEl = null;
            document.dispatchEvent(new Event('pointerlockchange'));
          },
          isLocked: () => Boolean(lockedEl),
        };
      });

      await page.evaluate(() => {
        window.__SPACE_BATTLE__.selectFaction('light');
        window.__SPACE_BATTLE__.selectShip('kestrel');
      });
      await waitFrames(page, 6);
      await page.click('[data-action="launch-battle"]');
      await page.waitForTimeout(400);
      const lockStateBefore = await page.evaluate(() => ({
        phase: window.__SPACE_BATTLE__.getState().phase,
        locked: window.__SPACE_BATTLE__.getFlightTelemetry().pointerLocked,
        reqCount: window.__PL_SPY__.getRequests(),
      }));

      // Trigger real pointerlockchange unlock after >= 250ms -> MUST auto-pause!
      await page.evaluate(() => window.__PL_SPY__.forceRealUnlock());
      await waitFrames(page, 6);
      const afterRealUnlock = await page.evaluate(() => window.__SPACE_BATTLE__.getState().phase);

      // Resume via Pause modal Resume button -> MUST re-request real pointer lock!
      await page.click('[data-modal="pause"] .sb-btn-primary');
      await page.waitForTimeout(250);
      const afterResume = await page.evaluate(() => ({
        phase: window.__SPACE_BATTLE__.getState().phase,
        locked: window.__SPACE_BATTLE__.getFlightTelemetry().pointerLocked,
        reqCount: window.__PL_SPY__.getRequests(),
      }));

      // Round 6 P1: Real ASYNC stale-unlock race during chained returnToHangar() + launchBattle()!
      // exitPointerLock fires pointerlockchange 15ms AFTER launchBattle() -> MUST NOT pause AND MUST retry re-lock!
      await page.evaluate(() => window.__PL_SPY__.setAsyncExitDelay(15));
      const asyncRaceBeforeReqs = await page.evaluate(() => window.__PL_SPY__.getRequests());
      const chainedPhases = [];
      const chainedLockedAfterRetry = [];
      for (let i = 0; i < 3; i++) {
        await page.evaluate(() => {
          window.__SPACE_BATTLE__.returnToHangar();
          window.__SPACE_BATTLE__.launchBattle();
        });
        await page.waitForTimeout(380);
        const st = await page.evaluate(() => ({
          phase: window.__SPACE_BATTLE__.getState().phase,
          locked: window.__SPACE_BATTLE__.getFlightTelemetry().pointerLocked,
        }));
        chainedPhases.push(st.phase);
        chainedLockedAfterRetry.push(st.locked);
      }
      const asyncRaceAfterReqs = await page.evaluate(() => window.__PL_SPY__.getRequests());

      const plOk =
        lockStateBefore.locked &&
        afterRealUnlock === 'paused' &&
        afterResume.phase === 'playing' &&
        afterResume.locked &&
        afterResume.reqCount > lockStateBefore.reqCount;
      const g3Ok =
        chainedPhases.every((p) => p === 'playing') &&
        chainedLockedAfterRetry.every(Boolean) &&
        asyncRaceAfterReqs >= asyncRaceBeforeReqs + 3;

      report.battleTelemetry.realPointerLockEventProbe = {
        lockStateBefore,
        afterRealUnlock,
        afterResume,
        passed: plOk,
      };
      report.battleTelemetry.g3ChainedLaunchCheck = {
        asyncExitDelayMs: 15,
        chainedPhases,
        chainedLockedAfterRetry,
        asyncRelockRequestsAdded: asyncRaceAfterReqs - asyncRaceBeforeReqs,
        passed: g3Ok,
      };
      assert(plOk, `Real pointerlockchange auto-pause + Resume re-lock verified`);
      assert(
        g3Ok,
        `G3 async stale-unlock race during chained launches never auto-pauses & cleanly re-locks (phases=[${chainedPhases.join(',')}], locked=[${chainedLockedAfterRetry.join(',')}])`
      );
      await ctx.close();
    }

    // Locked mouse +160px hold 2s + recenter + 4s full loop on fresh pages
    {
      const { ctx, page } = await launchFreshBattle(
        browser,
        baseUrl,
        report,
        'light',
        'kestrel',
        'locked-mouse',
        900
      );
      const lockSamples = [];
      await page.evaluate(() => {
        window.__SPACE_BATTLE__.setAutoCenter(false);
        window.__SPACE_BATTLE__.setPointerLockForTest(true);
      });
      await waitFrames(page, 4);
      const lock0 = await readTelemetry(page);
      lockSamples.push({ tMs: 0, phase: 'init', headingDeg: lock0.flight?.headingDeg });
      await page.evaluate(() => window.__SPACE_BATTLE__.simulateLockedMouseDelta(160, 0));
      for (let i = 1; i <= 20; i++) {
        await page.waitForTimeout(100);
        const s = await readTelemetry(page);
        lockSamples.push({ tMs: i * 100, phase: 'hold_plus160', headingDeg: s.flight?.headingDeg });
      }
      await page.evaluate(() => window.__SPACE_BATTLE__.simulateLockedMouseDelta(-160, 0));
      for (let i = 1; i <= 10; i++) {
        await page.waitForTimeout(100);
        const s = await readTelemetry(page);
        lockSamples.push({ tMs: 2000 + i * 100, phase: 'recentered', headingDeg: s.flight?.headingDeg });
      }
      const s300 = lockSamples.find((x) => x.tMs === 300);
      const s800 = lockSamples.find((x) => x.tMs === 800);
      const s1500 = lockSamples.find((x) => x.tMs === 1500);
      const s2000 = lockSamples.find((x) => x.tMs === 2000);
      const earlyDelta = angleDeltaDeg(s300?.headingDeg ?? 0, s800?.headingDeg ?? 0);
      const lateDelta = angleDeltaDeg(s1500?.headingDeg ?? 0, s2000?.headingDeg ?? 0);
      const turnSign = Math.sign(earlyDelta || -1);
      const recenterSamples = lockSamples.filter((x) => x.phase === 'recentered');
      let maxOpp = 0;
      for (let i = 1; i < recenterSamples.length; i++) {
        const d = angleDeltaDeg(recenterSamples[i - 1].headingDeg ?? 0, recenterSamples[i].headingDeg ?? 0);
        if (Math.sign(d) === -turnSign && Math.abs(d) > maxOpp) maxOpp = Math.abs(d);
      }
      report.battleTelemetry.lockedMouseHoldAndRecenterProbe = {
        earlyRateDegPerSec: Number((earlyDelta / 0.5).toFixed(2)),
        lateRateDegPerSec: Number((lateDelta / 0.5).toFixed(2)),
        sustainedRatePct: Number(((Math.abs(lateDelta) / Math.max(0.1, Math.abs(earlyDelta))) * 100).toFixed(1)),
        maxOppositeStepDeg: Number(maxOpp.toFixed(2)),
      };
      await ctx.close();
    }

    {
      const { ctx, page } = await launchFreshBattle(
        browser,
        baseUrl,
        report,
        'light',
        'kestrel',
        'loop-probe',
        800
      );
      const samples = [];
      const s0 = await readTelemetry(page);
      samples.push({ tMs: 0, pitchDeg: s0.flight?.pitchDeg, rollDeg: s0.flight?.rollDeg });
      await page.evaluate(() => window.__SPACE_BATTLE__.setSimulatedMouseAim(0, -1.0));
      for (let i = 1; i <= 20; i++) {
        await page.waitForTimeout(200);
        const s = await readTelemetry(page);
        samples.push({ tMs: i * 200, pitchDeg: s.flight?.pitchDeg, rollDeg: s.flight?.rollDeg });
      }
      await page.evaluate(() => window.__SPACE_BATTLE__.clearSimulatedMouseAim());
      const maxPitch = Math.max(...samples.map((x) => Math.abs(x.pitchDeg ?? 0)));
      const inverted = samples.some((x) => Math.abs(x.rollDeg ?? 0) > 120);
      report.battleTelemetry.fullPullUpLoopProbe = {
        maxAbsPitchDeg: Number(maxPitch.toFixed(2)),
        crossedOverTopInverted: inverted,
      };
      await ctx.close();
    }

    // =========================================================================
    // SESSION 3B (Round 7 P0): Delayed Launch (5.6s in Hangar), Mid-Battle Restart Grace,
    //            Real Native Chromium Pointer Lock (3/3), & Combat Frame Stall Gate!
    // =========================================================================
    {
      // 1) Delayed Launch (wait 5.6s in Hangar before Launch) + Mid-Battle Restart Grace
      const { ctx, page } = await openFreshPage(browser, baseUrl, report, 'delayed-launch-restart');
      await page.evaluate(() => {
        window.__SPACE_BATTLE__.selectFaction('light');
        window.__SPACE_BATTLE__.selectShip('kestrel');
      });
      await page.waitForTimeout(5600); // > 5s in Hangar so wall clock exceeds 5s spawn protection!
      await page.click('[data-action="launch-battle"]');
      await page.waitForTimeout(350);
      const launchEarly = await readTelemetry(page);
      await page.waitForTimeout(2000); // ~2.35s post-launch
      const launchMid = await readTelemetry(page);
      await page.waitForTimeout(3400); // ~5.75s post-launch
      let launchExpired = await readTelemetry(page);
      for (let i = 0; i < 12 && (launchExpired.stats?.elapsedSeconds ?? 0) < 5.3; i++) {
        await page.waitForTimeout(250);
        launchExpired = await readTelemetry(page);
      }

      const delayedLaunchGraceOk = Boolean(
        launchEarly.state.phase === 'playing' &&
          launchEarly.flight?.spawnProtected === true &&
          (launchEarly.stats?.elapsedSeconds ?? 99) < 2.0 &&
          launchMid.flight?.spawnProtected === true &&
          launchMid.flight?.playerAlive === true &&
          launchExpired.flight?.spawnProtected === false
      );

      // Now trigger mid-battle Restart via Pause modal & verify fresh 5s spawn protection + clock reset!
      await page.keyboard.press('Escape');
      await waitFrames(page, 6);
      const pausedBeforeRestart = (await page.evaluate(() => window.__SPACE_BATTLE__.getState())).phase;
      await page.click('[data-action="restart-battle"]');
      await page.waitForTimeout(350);
      const restartEarly = await readTelemetry(page);
      await page.waitForTimeout(2000); // ~2.35s post-restart
      const restartMid = await readTelemetry(page);
      await page.waitForTimeout(3400); // ~5.75s post-restart
      let restartExpired = await readTelemetry(page);
      for (let i = 0; i < 12 && (restartExpired.stats?.elapsedSeconds ?? 0) < 5.3; i++) {
        await page.waitForTimeout(250);
        restartExpired = await readTelemetry(page);
      }

      const restartGraceOk = Boolean(
        pausedBeforeRestart === 'paused' &&
          restartEarly.state.phase === 'playing' &&
          restartEarly.flight?.spawnProtected === true &&
          (restartEarly.stats?.elapsedSeconds ?? 99) < 2.0 &&
          restartMid.flight?.spawnProtected === true &&
          restartMid.flight?.playerAlive === true &&
          restartExpired.flight?.spawnProtected === false
      );

      report.battleTelemetry.delayedLaunchAndRestartGraceProbe = {
        hangarWaitMs: 5600,
        delayedLaunch: {
          earlyElapsedSec: Number((launchEarly.stats?.elapsedSeconds ?? -1).toFixed(2)),
          earlySpawnProtected: launchEarly.flight?.spawnProtected,
          midSpawnProtected: launchMid.flight?.spawnProtected,
          expiredSpawnProtected: launchExpired.flight?.spawnProtected,
          passed: delayedLaunchGraceOk,
        },
        midBattleRestart: {
          pausedBeforeRestart,
          earlyElapsedSec: Number((restartEarly.stats?.elapsedSeconds ?? -1).toFixed(2)),
          earlySpawnProtected: restartEarly.flight?.spawnProtected,
          midSpawnProtected: restartMid.flight?.spawnProtected,
          expiredSpawnProtected: restartExpired.flight?.spawnProtected,
          passed: restartGraceOk,
        },
        passed: delayedLaunchGraceOk && restartGraceOk,
      };
      assert(
        delayedLaunchGraceOk,
        `Delayed Launch (after 5.6s in Hangar) granted fresh 5s battle-clock spawn protection (early=${launchEarly.flight?.spawnProtected}, mid=${launchMid.flight?.spawnProtected}, post5s=${launchExpired.flight?.spawnProtected})`
      );
      assert(
        restartGraceOk,
        `Mid-battle Restart reset battle clock & granted fresh 5s spawn protection (early=${restartEarly.flight?.spawnProtected}, mid=${restartMid.flight?.spawnProtected}, post5s=${restartExpired.flight?.spawnProtected})`
      );
      await ctx.close();
    }

    {
      // 2) Real NATIVE Chromium Pointer Lock (ZERO spy/mock overrides!) across 3 chained launches + 3 UI cycles
      const { ctx, page } = await openFreshPage(browser, baseUrl, report, 'native-pointerlock');
      await page.click('[data-action="launch-battle"]');
      await page.waitForTimeout(450);
      const initialNative = await page.evaluate(() => ({
        phase: window.__SPACE_BATTLE__.getState().phase,
        nativeLockEl: document.pointerLockElement?.id || null,
        locked: window.__SPACE_BATTLE__.getFlightTelemetry().pointerLocked,
      }));

      const chainedNativeResults = [];
      for (let i = 0; i < 3; i++) {
        await page.evaluate(() => {
          window.__SPACE_BATTLE__.returnToHangar();
          window.__SPACE_BATTLE__.launchBattle();
        });
        await page.waitForTimeout(450);
        const r = await page.evaluate(() => ({
          phase: window.__SPACE_BATTLE__.getState().phase,
          nativeLockEl: document.pointerLockElement?.id || null,
          locked: window.__SPACE_BATTLE__.getFlightTelemetry().pointerLocked,
        }));
        chainedNativeResults.push(r);
      }

      const uiCycleResults = [];
      for (let i = 0; i < 3; i++) {
        await page.keyboard.press('Escape');
        await page.waitForTimeout(300);
        await page.click('[data-action="switch-ship"]');
        // Respect Blink's 1.25s browser security cooldown after real Esc pointer-lock exit before re-locking!
        await page.waitForTimeout(1050);
        await page.click('[data-action="launch-battle"]');
        await page.waitForTimeout(450);
        const r = await page.evaluate(() => ({
          phase: window.__SPACE_BATTLE__.getState().phase,
          nativeLockEl: document.pointerLockElement?.id || null,
          locked: window.__SPACE_BATTLE__.getFlightTelemetry().pointerLocked,
        }));
        uiCycleResults.push(r);
      }

      const nativeChainedOk =
        initialNative.nativeLockEl === 'game-canvas' &&
        chainedNativeResults.every((r) => r.phase === 'playing' && r.nativeLockEl === 'game-canvas' && r.locked) &&
        uiCycleResults.every((r) => r.phase === 'playing' && r.nativeLockEl === 'game-canvas' && r.locked);

      report.battleTelemetry.nativeChromiumPointerLockProbe = {
        initialNative,
        chainedNativeResults,
        uiCycleResults,
        passed: nativeChainedOk,
      };
      assert(
        nativeChainedOk,
        `Real NATIVE Chromium pointer lock held 3/3 chained launches & 3/3 UI re-launches (chained=[${chainedNativeResults.map((r) => r.nativeLockEl).join(',')}], ui=[${uiCycleResults.map((r) => r.nativeLockEl).join(',')}])`
      );
      await ctx.close();
    }

    {
      // 3) Round 7 P0 Combat Frame Stall Gate: Pure Active Combat WITHOUT screenshots (15s Light + 15s Dark)
      //    vs Active Combat WITH 3 mid-combat screenshots (10s Light), strictly asserting ZERO >200ms stalls!
      const runPureCombatStallTrace = async (faction, shipId, takeScreenshots) => {
        const { ctx, page } = await launchFreshBattle(
          browser,
          baseUrl,
          report,
          faction,
          shipId,
          `stall-gate-${faction}-${takeScreenshots ? 'with-shots' : 'no-shots'}`,
          1200
        );
        try {
          await startRafProfiler(page);
          await page.evaluate(() => window.__SPACE_BATTLE__.setSimulatedMouseAim(0.18, -0.04));
          await page.keyboard.down('KeyJ');
          const durationMs = takeScreenshots ? 10000 : 15000;
          const t0 = Date.now();
          let shotsTaken = 0;
          while (Date.now() - t0 < durationMs) {
            await page.waitForTimeout(1000);
            const el = Date.now() - t0;
            if (el > 4000 && el < 5500) {
              await page.keyboard.press('Space');
            }
            if (takeScreenshots && shotsTaken < 3 && el >= (shotsTaken + 1) * 2600) {
              await page.screenshot({ type: 'png' });
              shotsTaken++;
            }
          }
          await page.keyboard.up('KeyJ');
          await page.evaluate(() => window.__SPACE_BATTLE__.clearSimulatedMouseAim());
          const raf = await stopRafProfiler(page);
          return { faction, shipId, takeScreenshots, shotsTaken, ...raf };
        } finally {
          try {
            await page.keyboard.up('KeyJ');
          } catch {}
          await ctx.close();
        }
      };

      const pureLight = await runPureCombatStallTrace('light', 'kestrel', false);
      const pureDark = await runPureCombatStallTrace('dark', 'shrike', false);
      const withShots = await runPureCombatStallTrace('light', 'kestrel', true);

      const zeroStallsOk = Boolean(
        pureLight.stallsOver200ms === 0 &&
          pureLight.maxFrameMs <= 200 &&
          pureDark.stallsOver200ms === 0 &&
          pureDark.maxFrameMs <= 200 &&
          withShots.stallsOver200ms === 0 &&
          withShots.maxFrameMs <= 200
      );
      report.combatFrameStallGate = {
        noScreenshotsPureCombatLight: pureLight,
        noScreenshotsPureCombatDark: pureDark,
        withMidCombatScreenshots: withShots,
        passedZeroStallsOver200ms: zeroStallsOk,
      };
      console.log(
        `[STALL GATE] Pure Light (no shots): avg=${pureLight.avgFps}fps, max=${pureLight.maxFrameMs}ms, >200ms=${pureLight.stallsOver200ms} | Pure Dark (no shots): avg=${pureDark.avgFps}fps, max=${pureDark.maxFrameMs}ms, >200ms=${pureDark.stallsOver200ms} | With 3 Shots: avg=${withShots.avgFps}fps, max=${withShots.maxFrameMs}ms, >200ms=${withShots.stallsOver200ms}`
      );
      assert(
        zeroStallsOk,
        `Combat Frame Stall Gate: ZERO >200ms stalls across ALL 3 gate traces (Light max=${pureLight.maxFrameMs}ms, Dark max=${pureDark.maxFrameMs}ms, With 3 Shots max=${withShots.maxFrameMs}ms)`
      );
    }

    // =========================================================================
    // SESSION 4: Real-AI Dogfights (LEGAL KeyJ WEAPONS + Full RAF FPS Profiling!)
    // =========================================================================
    report.battleTelemetry.realAiDogfightLight = await runRealAiDogfightProbe(
      browser,
      baseUrl,
      report,
      'light',
      'kestrel'
    );
    console.log(
      `[TELEMETRY] Real-AI Dogfight Light: shots=${report.battleTelemetry.realAiDogfightLight.shotsFired}, hits=${report.battleTelemetry.realAiDogfightLight.shotsHit} (${report.battleTelemetry.realAiDogfightLight.hitRatePct}%), kills=${report.battleTelemetry.realAiDogfightLight.kills}, rafAvg=${report.battleTelemetry.realAiDogfightLight.rafProfile?.avgFps}fps, p5=${report.battleTelemetry.realAiDogfightLight.rafProfile?.p5Fps}fps, maxMs=${report.battleTelemetry.realAiDogfightLight.rafProfile?.maxFrameMs}ms`
    );
    assert(
      (report.battleTelemetry.realAiDogfightLight.rafProfile?.stallsOver200ms ?? 1) === 0 &&
        (report.battleTelemetry.realAiDogfightLight.rafProfile?.maxFrameMs ?? 999) <= 200,
      `Real-AI Dogfight Light zero >200ms stalls (maxFrameMs=${report.battleTelemetry.realAiDogfightLight.rafProfile?.maxFrameMs}ms)`
    );

    report.battleTelemetry.realAiDogfightDark = await runRealAiDogfightProbe(
      browser,
      baseUrl,
      report,
      'dark',
      'shrike'
    );
    console.log(
      `[TELEMETRY] Real-AI Dogfight Dark: shots=${report.battleTelemetry.realAiDogfightDark.shotsFired}, hits=${report.battleTelemetry.realAiDogfightDark.shotsHit} (${report.battleTelemetry.realAiDogfightDark.hitRatePct}%), kills=${report.battleTelemetry.realAiDogfightDark.kills}, rafAvg=${report.battleTelemetry.realAiDogfightDark.rafProfile?.avgFps}fps, p5=${report.battleTelemetry.realAiDogfightDark.rafProfile?.p5Fps}fps, maxMs=${report.battleTelemetry.realAiDogfightDark.rafProfile?.maxFrameMs}ms`
    );
    assert(
      (report.battleTelemetry.realAiDogfightDark.rafProfile?.stallsOver200ms ?? 1) === 0 &&
        (report.battleTelemetry.realAiDogfightDark.rafProfile?.maxFrameMs ?? 999) <= 200,
      `Real-AI Dogfight Dark zero >200ms stalls (maxFrameMs=${report.battleTelemetry.realAiDogfightDark.rafProfile?.maxFrameMs}ms)`
    );

    // =========================================================================
    // SESSION 5: NO-TELEPORT & LEGAL WEAPONS ONLY Full Mission Runs
    //            (Light Full Victory -> play-04, Dark Full Victory destroying BOTH Carriers!)
    // =========================================================================
    {
      // FULL LIGHT VICTORY: real steering + real KeyJ blasters + real Space torpedoes (NO TELEPORT!)
      const { ctx, page } = await launchFreshBattle(
        browser,
        baseUrl,
        report,
        'light',
        'kestrel',
        'no-teleport-light',
        800
      );
      const tStart = Date.now();
      let coreExposedSec = null;
      let victorySec = null;
      let defeatedSec = null;
      const towerHistory = [];
      const siegeBeamPhasesSeen = new Set();
      let lastNodesAlive = 4;
      let keyJDown = false;
      let boostDown = false;
      let heatTicks = 0;
      let torpPressCooldownTicks = 0;
      let towerTorpsFired = 0;
      let seamTorpsFired = 0;
      let minCoreFireDist = Infinity;
      let breakOffTicks = 0;
      let onCoreRun = false;

      // Citadel world center (0, 35, -980). The reactor core sits there, at the end of the lane that
      // opens in the middle of the fleet-facing face (300 from the centre, so at z = -680).
      const DS_CX = 0;
      const DS_CY = 35;
      const DS_CZ = -980;

      // Up to 320s real-time flight (exits immediately upon victory or defeat!)
      for (let tick = 0; tick < 3200; tick++) {
        const snap = await page.evaluate(() => ({
          st: window.__SPACE_BATTLE__.getState(),
          ft: window.__SPACE_BATTLE__.getFlightTelemetry(),
          targets: window.__SPACE_BATTLE__.getMissionTargets(),
        }));
        const elapsed = Number(((Date.now() - tStart) / 1000).toFixed(2));
        if (snap.st.siegeBeamPhase) siegeBeamPhasesSeen.add(snap.st.siegeBeamPhase);

        if (snap.st.defenseNodesAlive < lastNodesAlive) {
          towerHistory.push({ nodesRemaining: snap.st.defenseNodesAlive, elapsedSec: elapsed });
          lastNodesAlive = snap.st.defenseNodesAlive;
          breakOffTicks = 0;
          console.log(`[LIGHT MISSION] Tower down! remaining=${snap.st.defenseNodesAlive} @ ${elapsed}s`);
        }
        if (snap.st.citadelCoreExposed && coreExposedSec === null) {
          coreExposedSec = elapsed;
          breakOffTicks = 0;
          console.log(`[LIGHT MISSION] CORE EXPOSED @ ${elapsed}s!`);
        }
        if (snap.st.phase === 'victory') {
          victorySec = elapsed;
          break;
        }
        if (snap.st.phase === 'defeat') {
          defeatedSec = elapsed;
          break;
        }
        if (snap.st.phase !== 'playing') break;

        const activeTargets = snap.targets.filter(
          (t) =>
            !t.destroyed &&
            !t.invulnerable &&
            (t.kind === 'citadel_node' || t.kind === 'citadel_core')
        );
        activeTargets.sort((a, b) => a.distance - b.distance);
        const tgt = activeTargets[0];
        if (!tgt) {
          await page.waitForTimeout(100);
          continue;
        }

        const isCore = tgt.kind === 'citadel_core';
        const portDeltaY = Math.abs(snap.ft.pos[1] - DS_CY);

        // Tactical break-off through the safe central corridor (0, 35, -100) between Dreadnought Basalt (-325),
        // Dreadnought Cinder (+340), and Dreadnought Onyx (y=+235) whenever too close to Citadel surface!
        // The towers stand on the face, so a tower pass turns away before the face. The core run goes
        // on down the lane's axis and turns away only if it has drifted off that axis near the face.
        const offLaneAxis = Math.hypot(snap.ft.pos[0] - DS_CX, snap.ft.pos[1] - DS_CY);
        const tooCloseToDs = isCore
          ? tgt.distance < 165 || (tgt.distance < 400 && offLaneAxis > 22)
          : tgt.distance < 225 || snap.ft.pos[2] < -445;
        if (tooCloseToDs) {
          breakOffTicks = Math.max(breakOffTicks, 30);
          onCoreRun = false;
        } else if (breakOffTicks > 0) {
          breakOffTicks--;
        }

        let steer;
        let transiting = false;
        let allowBoost = true;
        if (breakOffTicks > 0) {
          // Loop cleanly back out to central corridor (0, 35, -100), avoiding all 3 Dreadnoughts & DS hull
          const wpX = 0;
          const wpY = DS_CY;
          const wpZ = -100;
          steer = computeSteerTowardPoint(snap.ft, wpX, wpY, wpZ);
          transiting = true;
          if (snap.ft.pos[2] > -210 && Math.abs(snap.ft.pos[0]) < 150) breakOffTicks = 0;
        } else if (isCore && !onCoreRun) {
          // Back out along the lane's axis first, until there is room to line up on it. The run
          // starts on crossing a plane, not on reaching a point: a fast ship can circle a point.
          steer = computeSteerTowardPoint(snap.ft, DS_CX, DS_CY, -120);
          transiting = true;
          if (snap.ft.pos[2] > -200 && offLaneAxis < 160) onCoreRun = true;
        } else if (isCore) {
          // Then fly the axis: chase a point on it a little way ahead until lined up, and aim at the
          // core itself once on it, so the torpedoes go straight down the lane. No afterburner near
          // the station: it widens the turn.
          const ahead = Math.max(DS_CZ, snap.ft.pos[2] - 130);
          steer =
            offLaneAxis > 7
              ? computeSteerTowardPoint(snap.ft, DS_CX, DS_CY, ahead)
              : computeSteerTowardTarget(snap.ft, tgt);
          transiting = tgt.distance > 470;
          allowBoost = tgt.distance > 800;
        } else if (!isCore && Math.abs(snap.ft.pos[0]) > 170 && snap.ft.pos[2] > -380) {
          // Approach outer towers (Alpha/Delta) from the unobstructed central corridor (0, 35, -230) instead of through flank Dreadnoughts!
          steer = computeSteerTowardPoint(snap.ft, 0, DS_CY, -230);
          transiting = true;
        } else {
          steer = computeSteerTowardTarget(snap.ft, tgt);
        }

        const aimX = steer.aimX;
        const aimY = steer.aimY;

        // Legal firing rules:
        // - Defense Towers: close within <= 495m for full impact (no >520m sniping!) + up to 2 torpedoes on towers (keeping >=6 for core!)
        // - Reactor Core: on the lane's axis within 415m of the core (the game asks for 420m) + real Space Lance Torpedoes!
        let wantPrimary = false;
        let wantSecondary = false;
        if (!transiting) {
          if (isCore) {
            const coreAim = computeSteerTowardTarget(snap.ft, tgt).err;
            const inSeam =
              tgt.inFront && tgt.distance <= 415 && portDeltaY < 20 && offLaneAxis < 12 && coreAim < 0.03;
            wantPrimary = inSeam && heatTicks < 22;
            wantSecondary = inSeam && torpPressCooldownTicks <= 0;
            if (wantSecondary) {
              seamTorpsFired++;
              if (tgt.distance < minCoreFireDist) minCoreFireDist = tgt.distance;
              torpPressCooldownTicks = 31; // 3.1s matches real 3.0s Kestrel torpedo cooldown
            }
          } else {
            const inTowerRange = tgt.inFront && tgt.distance <= 495 && steer.err < 0.085;
            wantPrimary = inTowerRange && heatTicks < 24;
            if (inTowerRange && tgt.distance <= 470 && torpPressCooldownTicks <= 0 && towerTorpsFired < 2) {
              wantSecondary = true;
              towerTorpsFired++;
              torpPressCooldownTicks = 32;
            }
          }
        }
        if (torpPressCooldownTicks > 0) torpPressCooldownTicks--;

        // Throttle + real ShiftLeft afterburner boost during long transits; slow down in firing band for long clean attack passes!
        const slowThresh = isCore ? 440 : 485;
        const fastThresh = isCore ? 470 : 510;
        const wantBoost = allowBoost && (transiting || tgt.distance > 530) && steer.err < 0.45;
        if (wantBoost && !boostDown) {
          await page.keyboard.down('ShiftLeft');
          boostDown = true;
        } else if (!wantBoost && boostDown) {
          await page.keyboard.up('ShiftLeft');
          boostDown = false;
        }

        if (transiting || tgt.distance > fastThresh) {
          await page.keyboard.down('w');
          await page.keyboard.up('s');
        } else if (!transiting && tgt.distance < slowThresh) {
          await page.keyboard.down('s');
          await page.keyboard.up('w');
        } else {
          await page.keyboard.up('w');
          await page.keyboard.up('s');
        }

        await page.evaluate(({ x, y }) => window.__SPACE_BATTLE__.setSimulatedMouseAim(x, y), {
          x: aimX,
          y: aimY,
        });

        if (wantPrimary) {
          heatTicks++;
          if (!keyJDown) {
            await page.keyboard.down('KeyJ');
            keyJDown = true;
          }
        } else {
          heatTicks = Math.max(0, heatTicks - 2);
          if (keyJDown) {
            await page.keyboard.up('KeyJ');
            keyJDown = false;
          }
        }
        if (wantSecondary) {
          await page.keyboard.press('Space');
        }

        await page.waitForTimeout(100);
      }

      if (keyJDown) await page.keyboard.up('KeyJ');
      if (boostDown) await page.keyboard.up('ShiftLeft');
      await page.keyboard.up('w');
      await page.keyboard.up('s');
      await page.evaluate(() => window.__SPACE_BATTLE__.clearSimulatedMouseAim());
      const endState = await page.evaluate(() => window.__SPACE_BATTLE__.getState());
      const endStats = await page.evaluate(() => window.__SPACE_BATTLE__.getStats());

      report.battleTelemetry.noTeleportMissionLight = {
        mode: 'NO-TELEPORT pure real steering & LEGAL KeyJ/Space weapons',
        shipId: 'kestrel',
        towerHistory,
        all4TowersDownAndCoreExposedSec: coreExposedSec,
        victorySec,
        defeatedSec,
        reachedVictory: victorySec !== null,
        auroraFlagshipsAliveAtEnd: endState.auroraFlagshipsAlive,
        siegeBeamPhasesSeen: Array.from(siegeBeamPhasesSeen),
        seamTorpsFired,
        minCoreFireDist: Number.isFinite(minCoreFireDist) ? Number(minCoreFireDist.toFixed(1)) : null,
        stats: endStats,
      };
      console.log(
        `[TELEMETRY] NO-TELEPORT Light Mission: coreExposed=${coreExposedSec}s, victory=${victorySec}s, defeat=${defeatedSec}s, score=${endStats.score}, subsystems=${endStats.subsystemsDestroyed}, flagshipsLeft=${endState.auroraFlagshipsAlive}`
      );
      assert(
        victorySec !== null && endStats.score > 0,
        `NO-TELEPORT Light mission reached natural Victory with legal weapons & real stats (score=${endStats.score}, time=${victorySec}s)`
      );

      // Capture play-04-victory-screen.png FROM THIS REAL NON-ZERO RUN!
      await page.waitForTimeout(550);
      await waitFrames(page, 8);
      await snapPage(
        page,
        'play-04-victory-screen.png',
        'Victory report screen from REAL NO-TELEPORT Aurora Fleet mission run',
        true
      );
      await ctx.close();
    }

    {
      // FULL DARK VICTORY (NO TELEPORT, LEGAL KeyJ/Space WEAPONS): Destroy BOTH Aurora Carrier flagships!
      const { ctx, page } = await launchFreshBattle(
        browser,
        baseUrl,
        report,
        'dark',
        'breaker',
        'no-teleport-dark-victory',
        800
      );
      const tStart = Date.now();
      let victorySec = null;
      let defeatedSec = null;
      let keyJDown = false;
      let heatTicks = 0;
      let bombCdTicks = 0;
      const flagshipsHistory = [];
      const hudFlagshipsTexts = new Set();
      let lastFlagshipsAlive = 2;

      for (let tick = 0; tick < 3000; tick++) {
        const snap = await page.evaluate(() => ({
          st: window.__SPACE_BATTLE__.getState(),
          ft: window.__SPACE_BATTLE__.getFlightTelemetry(),
          targets: window.__SPACE_BATTLE__.getMissionTargets(),
          objLine: document.querySelector('.hud-obj-line')?.textContent?.replace(/\s+/g, ' ').trim() || '',
        }));
        const elapsed = Number(((Date.now() - tStart) / 1000).toFixed(2));
        if (snap.objLine.includes('FLAGSHIPS')) {
          const m = snap.objLine.match(/FLAGSHIPS\s+\d+\/\d+/);
          if (m) hudFlagshipsTexts.add(m[0]);
        }

        if (snap.st.auroraFlagshipsAlive < lastFlagshipsAlive) {
          flagshipsHistory.push({
            auroraFlagshipsAlive: snap.st.auroraFlagshipsAlive,
            elapsedSec: elapsed,
          });
          lastFlagshipsAlive = snap.st.auroraFlagshipsAlive;
          console.log(
            `[DARK MISSION] Aurora Carrier Flagship destroyed! remaining=${snap.st.auroraFlagshipsAlive} @ ${elapsed}s`
          );
        }
        if (snap.st.phase === 'victory') {
          victorySec = elapsed;
          break;
        }
        if (snap.st.phase === 'defeat') {
          defeatedSec = elapsed;
          break;
        }
        if (snap.st.phase !== 'playing') break;

        const carriers = snap.targets.filter(
          (t) => !t.destroyed && t.kind === 'capital' && t.name.toLowerCase().includes('carrier')
        );
        carriers.sort((a, b) => a.distance - b.distance);
        const curTarget = carriers[0];
        if (!curTarget) {
          await page.waitForTimeout(100);
          continue;
        }

        const steer = computeSteerTowardTarget(snap.ft, curTarget);
        const inRange = curTarget.inFront && curTarget.distance < 640 && steer.err < 0.095;
        const wantPrimary = inRange && heatTicks < 20;
        const wantBomb = inRange && curTarget.distance < 560 && bombCdTicks <= 0;
        if (wantBomb) bombCdTicks = 33; // 3.3s matches legal 3.2s Breaker cooldown
        if (bombCdTicks > 0) bombCdTicks--;

        if (curTarget.distance > 410) {
          await page.keyboard.down('w');
          await page.keyboard.up('s');
        } else if (curTarget.distance < 210) {
          await page.keyboard.down('s');
          await page.keyboard.up('w');
        } else {
          await page.keyboard.up('w');
          await page.keyboard.up('s');
        }

        await page.evaluate(({ x, y }) => window.__SPACE_BATTLE__.setSimulatedMouseAim(x, y), {
          x: steer.aimX,
          y: steer.aimY,
        });

        if (wantPrimary) {
          heatTicks++;
          if (!keyJDown) {
            await page.keyboard.down('KeyJ');
            keyJDown = true;
          }
        } else {
          heatTicks = Math.max(0, heatTicks - 2);
          if (keyJDown) {
            await page.keyboard.up('KeyJ');
            keyJDown = false;
          }
        }
        if (wantBomb) {
          await page.keyboard.press('Space');
        }

        await page.waitForTimeout(100);
      }

      if (keyJDown) await page.keyboard.up('KeyJ');
      await page.keyboard.up('w');
      await page.keyboard.up('s');
      await page.evaluate(() => window.__SPACE_BATTLE__.clearSimulatedMouseAim());
      const endState = await page.evaluate(() => window.__SPACE_BATTLE__.getState());
      const endStats = await page.evaluate(() => window.__SPACE_BATTLE__.getStats());

      report.battleTelemetry.noTeleportMissionDark = {
        mode: 'NO-TELEPORT pure real steering & LEGAL KeyJ/Space weapons (BOTH Carriers)',
        shipId: 'breaker',
        flagshipsHistory,
        hudFlagshipsObserved: Array.from(hudFlagshipsTexts),
        victorySec,
        defeatedSec,
        reachedVictory: victorySec !== null,
        finalAuroraFlagshipsAlive: endState.auroraFlagshipsAlive,
        stats: endStats,
      };
      console.log(
        `[TELEMETRY] NO-TELEPORT Full Dark Victory: victory=${victorySec}s, defeat=${defeatedSec}s, flagshipsLeft=${endState.auroraFlagshipsAlive}, hud=[${Array.from(hudFlagshipsTexts).join(', ')}], score=${endStats.score}`
      );
      assert(
        victorySec !== null && endState.auroraFlagshipsAlive === 0,
        `NO-TELEPORT Obsidian Armada player destroyed BOTH Carrier flagships legally & reached Victory (${victorySec}s, score=${endStats.score})`
      );
      await ctx.close();
    }

    // =========================================================================
    // SESSION 6: Idle Light Defeat (SiegeBeam Fleet Clock + 60s Rear Alert Check)
    //            + Idle Dark Defeat (Carriers obey 15% floor while Citadel falls!)
    // =========================================================================
    {
      // Combined Idle Light Run (up to 260s, exits immediately on defeat!):
      // First 60s sampled every 0.5s for survived15s, shield drop pressure, idleLightAutoWon=false & ON YOUR TAIL <= 3/min;
      // Then sampled every 2.5s until Citadel SiegeBeam + Dreadnoughts destroy both Aurora Carriers -> Aurora Fleet DEFEAT!
      const { ctx, page } = await launchFreshBattle(
        browser,
        baseUrl,
        report,
        'light',
        'kestrel',
        'idle-light-defeat',
        200
      );
      await page.mouse.move(640, 360);
      const tStart = Date.now();
      let firstDeathSec = null;
      let prevWarn = false;
      let warningRisingEdges60s = 0;
      let maxWarningCount60s = 0;
      let minShieldsAfter5s = Infinity;
      let defeatSec = null;
      let wonWhileIdle = false;
      const siegeBeamPhasesSeen = new Set();
      let siegeBeamHudCaptured = false;
      let siegeBeamHudInfo = null;
      const checkpoints60s = [];
      const fleetTimeline = [];

      // Phase A: First 60s at 0.5s cadence
      for (let half = 1; half <= 120; half++) {
        await page.waitForTimeout(500);
        const s = await readTelemetry(page);
        const sec = half * 0.5;
        if (s.state?.siegeBeamPhase) siegeBeamPhasesSeen.add(s.state.siegeBeamPhase);
        // Round 7 P1: Capture play-10-light-siegeBeam-hud.png live when emerald SIEGE BEAM badge is visible!
        if (
          !siegeBeamHudCaptured &&
          (s.state?.siegeBeamPhase === 'charging' || s.state?.siegeBeamPhase === 'firing')
        ) {
          const slBadge = await page.evaluate(() => {
            const el = document.querySelector('.obj-siegeBeam-alert');
            return {
              visible: Boolean(el && getComputedStyle(el).display !== 'none'),
              text: el?.textContent?.trim() || '',
            };
          });
          if (slBadge.visible) {
            siegeBeamHudCaptured = true;
            siegeBeamHudInfo = {
              captured: true,
              phase: s.state.siegeBeamPhase,
              badgeText: slBadge.text,
              elapsedSec: sec,
            };
            await snapPage(
              page,
              'play-10-light-siegeBeam-hud.png',
              `Live Aurora Fleet emerald SIEGE BEAM HUD indicator (${slBadge.text})`,
              true
            );
          }
        }
        if (!s.flight?.playerAlive && firstDeathSec === null) firstDeathSec = sec;
        if (sec > 6 && s.flight?.playerAlive && typeof s.flight.shields === 'number') {
          if (s.flight.shields < minShieldsAfter5s) minShieldsAfter5s = s.flight.shields;
        }
        const warn = Boolean(s.flight?.attackerWarning);
        if (warn && !prevWarn) warningRisingEdges60s++;
        prevWarn = warn;
        if ((s.flight?.attackerWarningCount ?? 0) > maxWarningCount60s) {
          maxWarningCount60s = s.flight.attackerWarningCount;
        }
        if ([15, 30, 45, 60].includes(sec)) {
          checkpoints60s.push({
            sec,
            phase: s.state?.phase,
            alive: s.flight?.playerAlive,
            shields: Math.round(s.flight?.shields ?? 0),
            hull: Math.round(s.flight?.hull ?? 0),
            auroraFlagshipsAlive: s.state?.auroraFlagshipsAlive,
            siegeBeamPhase: s.state?.siegeBeamPhase,
            allies: s.flight?.allyFightersAlive,
            enemies: s.flight?.enemyFightersAlive,
            defenseNodesAlive: s.state?.defenseNodesAlive,
            warningCountSoFar: Math.max(warningRisingEdges60s, maxWarningCount60s),
            fps: s.state?.fps,
          });
        }
        if (s.state?.phase === 'defeat') {
          defeatSec = Number(((Date.now() - tStart) / 1000).toFixed(1));
          break;
        }
        if (s.state?.phase === 'victory') {
          wonWhileIdle = true;
          break;
        }
      }

      // Phase B: Continue watching up to 310s total for SiegeBeam + Dreadnoughts to trigger Aurora Fleet DEFEAT!
      if (defeatSec === null && !wonWhileIdle) {
        for (let step = 1; step <= 100; step++) {
          await page.waitForTimeout(2500);
          const snap = await page.evaluate(() => ({
            st: window.__SPACE_BATTLE__.getState(),
            targets: window.__SPACE_BATTLE__.getMissionTargets(),
          }));
          const elapsed = Number(((Date.now() - tStart) / 1000).toFixed(1));
          if (snap.st.siegeBeamPhase) siegeBeamPhasesSeen.add(snap.st.siegeBeamPhase);
          if (step % 4 === 0 || snap.st.phase !== 'playing') {
            fleetTimeline.push({
              sec: elapsed,
              phase: snap.st.phase,
              auroraFlagshipsAlive: snap.st.auroraFlagshipsAlive,
              auroraCapitalAlive: snap.st.auroraCapitalAlive,
              siegeBeamPhase: snap.st.siegeBeamPhase,
              defenseNodesAlive: snap.st.defenseNodesAlive,
            });
          }
          if (snap.st.phase === 'defeat') {
            defeatSec = elapsed;
            break;
          }
          if (snap.st.phase === 'victory') {
            wonWhileIdle = true;
            break;
          }
        }
      }

      const finalSt = await page.evaluate(() => window.__SPACE_BATTLE__.getState());
      const triggersPerMin = Math.max(warningRisingEdges60s, maxWarningCount60s);
      report.battleTelemetry.siegeBeamHudProbe = siegeBeamHudInfo || { captured: false };
      assert(
        siegeBeamHudCaptured,
        `Captured play-10-light-siegeBeam-hud.png showing live emerald SIEGE BEAM badge (${siegeBeamHudInfo?.badgeText || 'missing'})`
      );
      report.battleTelemetry.idleLightDefeatAndRearAlertProbe = {
        survived15s: firstDeathSec === null || firstDeathSec > 15,
        firstDeathSec,
        minShieldsAfter5s: Number.isFinite(minShieldsAfter5s) ? Math.round(minShieldsAfter5s) : null,
        idleLightAutoWon: wonWhileIdle,
        idleLightLost: defeatSec !== null,
        defeatSec,
        finalAuroraFlagshipsAlive: finalSt.auroraFlagshipsAlive,
        finalDefenseNodesAlive: finalSt.defenseNodesAlive,
        siegeBeamPhasesSeen: Array.from(siegeBeamPhasesSeen),
        onYourTailTriggersPerMin: triggersPerMin,
        checkpoints60s,
        fleetTimeline,
      };
      console.log(
        `[TELEMETRY] Idle Light Defeat & 60s Check: autoWon=${wonWhileIdle}, lost=${defeatSec !== null} (@ ${defeatSec}s), flagshipsLeft=${finalSt.auroraFlagshipsAlive}, siegeBeam=[${Array.from(siegeBeamPhasesSeen).join(',')}], onYourTail/min=${triggersPerMin}`
      );
      assert(!wonWhileIdle, `Idle Light player did NOT auto-win`);
      assert(triggersPerMin <= 3, `"ON YOUR TAIL" triggers/min <= 3 (got ${triggersPerMin})`);
      assert(
        defeatSec !== null && finalSt.auroraFlagshipsAlive === 0,
        `Idle Light player genuinely LOST when Aurora Carrier flagships fell to SiegeBeam + Dreadnoughts (defeat @ ${defeatSec}s)`
      );
      await ctx.close();
    }

    {
      // Idle Dark Check (up to 260s, exits immediately on defeat!):
      // Verify Carriers hit the 15% floor WITHOUT dying while Aurora bombers destroy Citadel -> Dark Defeat!
      const { ctx, page } = await launchFreshBattle(
        browser,
        baseUrl,
        report,
        'dark',
        'shrike',
        'idle-dark-lose',
        500
      );
      await page.mouse.move(640, 360);
      const tStart = Date.now();
      let defeatSec = null;
      let wonWhileIdle = false;
      const samples = [];

      for (let step = 1; step <= 52; step++) {
        await page.waitForTimeout(5000);
        const snap = await page.evaluate(() => ({
          st: window.__SPACE_BATTLE__.getState(),
          targets: window.__SPACE_BATTLE__.getMissionTargets(),
        }));
        const elapsed = Number(((Date.now() - tStart) / 1000).toFixed(1));
        const carriers = snap.targets.filter(
          (t) => t.kind === 'capital' && t.name.toLowerCase().includes('carrier')
        );
        const minCarrierHpPct =
          carriers.length > 0
            ? Number(
                Math.min(...carriers.map((m) => (m.maxHp > 0 ? (m.hp / m.maxHp) * 100 : 100))).toFixed(1)
              )
            : 0;
        samples.push({
          sec: elapsed,
          phase: snap.st.phase,
          citadelIntegrityPct: Number((snap.st.citadelIntegrity * 100).toFixed(1)),
          defenseNodesAlive: snap.st.defenseNodesAlive,
          coreExposed: snap.st.citadelCoreExposed,
          auroraFlagshipsAlive: snap.st.auroraFlagshipsAlive,
          minCarrierHpPct,
        });
        if (snap.st.phase === 'defeat') {
          defeatSec = elapsed;
          break;
        }
        if (snap.st.phase === 'victory') {
          wonWhileIdle = true;
          break;
        }
      }

      const lastSample = samples[samples.length - 1];
      report.battleTelemetry.idleDarkLoseCheck = {
        defeatSec,
        idleDarkLost: defeatSec !== null,
        idleDarkWon: wonWhileIdle,
        finalCitadelIntegrityPct: lastSample?.citadelIntegrityPct ?? null,
        finalAuroraFlagshipsAlive: lastSample?.auroraFlagshipsAlive ?? null,
        finalMinCarrierHpPct: lastSample?.minCarrierHpPct ?? null,
        samples,
      };
      console.log(
        `[TELEMETRY] Idle Dark Lose Check: lost=${defeatSec !== null} (@ ${defeatSec}s), won=${wonWhileIdle}, finalDS=${lastSample?.citadelIntegrityPct}%, flagshipsAlive=${lastSample?.auroraFlagshipsAlive}, minCarrier=${lastSample?.minCarrierHpPct}%`
      );
      assert(!wonWhileIdle, `Idle Dark player did NOT auto-win`);
      assert(
        defeatSec !== null,
        `Idle Dark player genuinely LOST to Aurora bombers (defeat @ ${defeatSec}s)`
      );
      assert(
        (lastSample?.auroraFlagshipsAlive ?? 0) === 2 && (lastSample?.minCarrierHpPct ?? 0) >= 14.5,
        `Idle Dark Aurora Carriers stayed alive at >=15% floor without dying (alive=${lastSample?.auroraFlagshipsAlive}, minCarrier=${lastSample?.minCarrierHpPct}%)`
      );
      await ctx.close();
    }

    // =========================================================================
    // SESSION 7: Full Gamepad Telemetry (0.60n + 0.40n^3 Curve, Full-Stick Clamp,
    //            D-Pad Left Fighter-First Attacker Targeting, ALL 12 Pause Items,
    //            6-Setting localStorage Persistence)
    // =========================================================================
    {
      const gpContext = await browser.newContext({ viewport: { width: 1280, height: 720 } });
      const gpPage = await gpContext.newPage();

      gpPage.on('console', (msg) => {
        if (msg.type() === 'error') {
          report.consoleErrors.push(`[GP] ${msg.text()}`);
          console.error('[GP CONSOLE ERROR]', msg.text());
        }
      });
      gpPage.on('pageerror', (err) => {
        report.pageErrors.push(`[GP] ${String(err)}`);
        console.error('[GP PAGE ERROR]', err);
      });

      await gpPage.addInitScript(() => {
        const buttons = Array.from({ length: 17 }, () => ({ pressed: false, touched: false, value: 0 }));
        const mockPad = {
          id: 'Xbox Wireless Controller (STANDARD GAMEPAD)',
          index: 0,
          connected: true,
          timestamp: performance.now(),
          mapping: 'standard',
          axes: [0, 0, 0, 0],
          buttons,
          vibrationActuator: { playEffect: () => Promise.resolve('complete') },
        };
        window.__MOCK_GAMEPAD__ = mockPad;
        navigator.getGamepads = () => [mockPad, null, null, null];
        window.addEventListener('load', () => {
          setTimeout(() => {
            const ev = new Event('gamepadconnected');
            Object.defineProperty(ev, 'gamepad', { value: mockPad });
            window.dispatchEvent(ev);
          }, 120);
        });
      });

      await gpPage.goto(baseUrl, { waitUntil: 'networkidle' });
      await gpPage.waitForFunction(() => Boolean(window.__SPACE_BATTLE__), { timeout: 15000 });
      await gpPage.waitForTimeout(400);
      await waitFrames(gpPage, 10);

      const gpState1 = await gpPage.evaluate(() => window.__SPACE_BATTLE__.getState());
      assert(gpState1.gamepadConnected === true, `Mocked W3C gamepad detected (${gpState1.gamepadName})`);

      const pressGpButton = async (btnIndex) => {
        await gpPage.evaluate((idx) => {
          const pad = window.__MOCK_GAMEPAD__;
          pad.buttons[idx] = { pressed: true, touched: true, value: 1 };
          pad.timestamp = performance.now();
        }, btnIndex);
        await waitFrames(gpPage, 5);
        await gpPage.evaluate((idx) => {
          const pad = window.__MOCK_GAMEPAD__;
          pad.buttons[idx] = { pressed: false, touched: false, value: 0 };
          pad.timestamp = performance.now();
        }, btnIndex);
        await waitFrames(gpPage, 5);
      };

      // Hangar navigation via gamepad: RB -> Obsidian Armada, D-Pad Right -> Talon, A -> Launch
      await pressGpButton(5);
      const afterRb = await gpPage.evaluate(() => window.__SPACE_BATTLE__.getState());
      assert(afterRb.faction === 'dark', `Gamepad RB switched to Obsidian Armada (${afterRb.faction})`);
      const prevShip = afterRb.shipId;
      await pressGpButton(15);
      const afterDpad = await gpPage.evaluate(() => window.__SPACE_BATTLE__.getState());
      assert(afterDpad.shipId !== prevShip, `Gamepad D-Pad Right cycled ship (${prevShip} -> ${afterDpad.shipId})`);
      await pressGpButton(0);
      await gpPage.waitForTimeout(1000);
      await waitFrames(gpPage, 8);

      // Half-stick (0.5) unobstructed steady-state turn rate (pitch up away from enemy fleet so random crossing fighters don't trip aim-friction!)
      // First clear any nearby enemy lock by pitching 25 deg clear, then measure clean 0.60n + 0.40n^3 half-stick yaw!
      await gpPage.evaluate(() => {
        window.__MOCK_GAMEPAD__.axes = [0, 0, 0, -0.8];
        window.__MOCK_GAMEPAD__.timestamp = performance.now();
      });
      await gpPage.waitForTimeout(450);
      await gpPage.evaluate(() => {
        window.__MOCK_GAMEPAD__.axes = [0, 0, 0.5, 0];
        window.__MOCK_GAMEPAD__.timestamp = performance.now();
      });
      await gpPage.waitForTimeout(350);
      const beforeHalf = await readTelemetry(gpPage);
      const tHalf0 = Date.now();
      await gpPage.waitForTimeout(800);
      const afterHalf = await readTelemetry(gpPage);
      const halfElapsedSec = (Date.now() - tHalf0) / 1000;
      await gpPage.evaluate(() => {
        window.__MOCK_GAMEPAD__.axes = [0, 0, 0, 0];
      });
      const halfStick1sDeg =
        Math.abs(angleDeltaDeg(beforeHalf.flight?.headingDeg ?? 0, afterHalf.flight?.headingDeg ?? 0)) /
        Math.max(0.1, halfElapsedSec);
      assert(
        halfStick1sDeg >= 16 && halfStick1sDeg <= 38,
        `Gamepad half-stick (0.60n+0.40n^3) turns briskly (${halfStick1sDeg.toFixed(1)} deg/s unobstructed steady state)`
      );

      // Full-stick (1.0) at 1.0x sens (steady-state yaw rate + RT/RB firing check)
      await waitFrames(gpPage, 12);
      const beforeFireStats = (await readTelemetry(gpPage)).stats;
      await gpPage.evaluate(() => {
        const pad = window.__MOCK_GAMEPAD__;
        pad.axes = [0, 0, 1.0, 0];
        pad.buttons[7] = { pressed: true, touched: true, value: 1 };
        pad.buttons[5] = { pressed: true, touched: true, value: 1 };
        pad.timestamp = performance.now();
      });
      await gpPage.waitForTimeout(350);
      const beforeFull1x = await readTelemetry(gpPage);
      const tF1 = Date.now();
      await gpPage.waitForTimeout(750);
      const afterFull1x = await readTelemetry(gpPage);
      const f1Elapsed = (Date.now() - tF1) / 1000;
      await gpPage.evaluate(() => {
        const pad = window.__MOCK_GAMEPAD__;
        pad.axes = [0, 0, 0, 0];
        pad.buttons[7] = { pressed: false, touched: false, value: 0 };
        pad.buttons[5] = { pressed: false, touched: false, value: 0 };
      });
      const fullStick1xDeg =
        Math.abs(angleDeltaDeg(beforeFull1x.flight?.headingDeg ?? 0, afterFull1x.flight?.headingDeg ?? 0)) /
        Math.max(0.1, f1Elapsed);

      // Verify full-stick (1.0) stays strictly clamped to 1.0 even at gamepadSensitivity = 2.0!
      await gpPage.evaluate(() => window.__SPACE_BATTLE__.setGamepadSensitivity(2.0));
      await waitFrames(gpPage, 12);
      await gpPage.evaluate(() => {
        window.__MOCK_GAMEPAD__.axes = [0, 0, 1.0, 0];
        window.__MOCK_GAMEPAD__.timestamp = performance.now();
      });
      await gpPage.waitForTimeout(350);
      const beforeFull2x = await readTelemetry(gpPage);
      const tF2 = Date.now();
      await gpPage.waitForTimeout(750);
      const afterFull2x = await readTelemetry(gpPage);
      const f2Elapsed = (Date.now() - tF2) / 1000;
      await gpPage.evaluate(() => {
        window.__MOCK_GAMEPAD__.axes = [0, 0, 0, 0];
      });
      const fullStick2xDeg =
        Math.abs(angleDeltaDeg(beforeFull2x.flight?.headingDeg ?? 0, afterFull2x.flight?.headingDeg ?? 0)) /
        Math.max(0.1, f2Elapsed);
      await gpPage.evaluate(() => window.__SPACE_BATTLE__.setGamepadSensitivity(1.0));
      const fullClampRatio = fullStick2xDeg / Math.max(1, fullStick1xDeg);
      assert(
        fullClampRatio >= 0.85 && fullClampRatio <= 1.15,
        `Full-stick clamped to 1.0 across sensitivities (1.0x=${fullStick1xDeg.toFixed(1)}deg/s, 2.0x=${fullStick2xDeg.toFixed(1)}deg/s, ratio=${fullClampRatio.toFixed(2)})`
      );

      // Gamepad D-Pad Left (btn 14) fighter-first attacker targeting test!
      await pressGpButton(14);
      await waitFrames(gpPage, 5);
      const afterDpadLeft = (await readTelemetry(gpPage)).flight?.lockedTarget;
      assert(
        afterDpadLeft?.kind === 'fighter',
        `Gamepad D-Pad Left fighter-first attacker targeting locked "${afterDpadLeft?.name}" (${afterDpadLeft?.kind})`
      );

      // Gamepad friction check vs crossing fighter
      await gpPage.evaluate(() => window.__SPACE_BATTLE__.spawnCrossingFighter());
      await waitFrames(gpPage, 8);
      const preFric = await readTelemetry(gpPage);
      if (!preFric.flight?.lockedTarget || preFric.flight.lockedTarget.distance > 350) {
        await pressGpButton(4); // LB target
        await waitFrames(gpPage, 6);
      }
      let frictionTicks = 0;
      await gpPage.evaluate(() => {
        window.__MOCK_GAMEPAD__.axes = [0, 0, 0.25, 0];
      });
      for (let i = 0; i < 16; i++) {
        await gpPage.waitForTimeout(55);
        const s = await readTelemetry(gpPage);
        if (s.flight?.gamepadFrictionEngaged || s.flight?.frictionEngaged) frictionTicks++;
      }
      await gpPage.evaluate(() => {
        window.__MOCK_GAMEPAD__.axes = [0, 0, 0, 0];
      });

      // Pause via Start/Menu (btn 9) & test ALL 12 Pause Menu Items via Gamepad!
      await pressGpButton(9);
      await waitFrames(gpPage, 8);
      const pausedState = await gpPage.evaluate(() => window.__SPACE_BATTLE__.getState());
      assert(pausedState.phase === 'paused', `Gamepad Start/Menu paused battle (${pausedState.phase})`);

      const readFocusedItem = () =>
        gpPage.evaluate(() => {
          const el = document.querySelector('[data-gp-focused="true"]');
          if (!el) return null;
          const action =
            el.getAttribute('data-action') ||
            el.querySelector('[data-action]')?.getAttribute('data-action') ||
            el.querySelector('span')?.textContent?.trim() ||
            el.textContent?.trim();
          return action?.replace(/\s+/g, ' ').trim() || null;
        });

      const visitedPauseItems = [];
      const firstFocus = await readFocusedItem();
      if (firstFocus) visitedPauseItems.push(firstFocus);

      // Traverse ALL 12 Pause menu items cleanly (ScreensUI 2D grid: 10 vertical rows via D-Pad Down + 3 horizontal action buttons via D-Pad Left/Right!)
      const sliderAdjustments = {};
      const toggleAdjustments = {};
      for (let step = 0; step < 10; step++) {
        await pressGpButton(13); // D-Pad Down
        const cur = await readFocusedItem();
        if (step < 9 && cur) visitedPauseItems.push(cur);

        // Verify live D-Pad Right adjustment on sliders & A-confirm on toggles during traversal!
        if (cur === 'MUSIC VOL' || cur === 'SFX VOL' || cur === 'mouse-sensitivity' || cur === 'gamepad-sensitivity') {
          const beforeVal = await gpPage.evaluate(() => {
            const el = document.querySelector('[data-gp-focused="true"] input[type="range"]');
            return el ? Number(el.value) : null;
          });
          await pressGpButton(15); // D-Pad Right
          const afterVal = await gpPage.evaluate(() => {
            const el = document.querySelector('[data-gp-focused="true"] input[type="range"]');
            return el ? Number(el.value) : null;
          });
          sliderAdjustments[cur] = { before: beforeVal, after: afterVal, changed: beforeVal !== afterVal };
        } else if (
          cur === 'toggle-invert-mouse-y' ||
          cur === 'toggle-invert-gamepad-y' ||
          cur === 'toggle-auto-center' ||
          cur === 'toggle-gamepad-preset' ||
          cur === 'toggle-mute'
        ) {
          const beforeTxt = await gpPage.evaluate(() => {
            const el = document.querySelector('[data-gp-focused="true"]');
            return el ? el.textContent?.replace(/\s+/g, ' ').trim() : null;
          });
          await pressGpButton(0); // A confirms toggle
          const afterTxt = await gpPage.evaluate(() => {
            const el = document.querySelector('[data-gp-focused="true"]');
            return el ? el.textContent?.replace(/\s+/g, ' ').trim() : null;
          });
          toggleAdjustments[cur] = { before: beforeTxt, after: afterTxt };
          if (cur === 'toggle-mute') await pressGpButton(0); // un-mute right back
        }
      }
      // Now back on bottom action row (`resume-battle`): step D-Pad Left twice to visit `restart-battle` & `switch-ship`, then Right twice back to `resume-battle`!
      for (let h = 0; h < 2; h++) {
        await pressGpButton(14); // D-Pad Left
        const cur = await readFocusedItem();
        if (cur) visitedPauseItems.push(cur);
      }
      await pressGpButton(15); // D-Pad Right -> restart-battle
      await pressGpButton(15); // D-Pad Right -> resume-battle
      const wrappedFocus = await readFocusedItem();
      const uniqueVisited = Array.from(new Set(visitedPauseItems));

      assert(
        uniqueVisited.length === 12 && wrappedFocus === firstFocus,
        `Gamepad traversed ALL 12 Pause menu items & wrapped cleanly (${uniqueVisited.length}/12: ${uniqueVisited.join(' -> ')})`
      );
      const allSlidersMoved =
        Object.keys(sliderAdjustments).length === 4 &&
        Object.values(sliderAdjustments).every((s) => s.changed);
      assert(
        allSlidersMoved,
        `Gamepad D-Pad Right adjusted all 4 Pause sliders (${JSON.stringify(sliderAdjustments)})`
      );

      // Test A (btn 0) on Resume Battle resumes, re-pause, then B (btn 1) resumes, then re-pause for screenshot!
      await pressGpButton(0);
      await waitFrames(gpPage, 8);
      const resumedViaA = (await gpPage.evaluate(() => window.__SPACE_BATTLE__.getState())).phase;
      assert(resumedViaA === 'playing', `Gamepad A on Resume Battle resumed play (${resumedViaA})`);
      await pressGpButton(9);
      await waitFrames(gpPage, 8);
      await pressGpButton(1);
      await waitFrames(gpPage, 8);
      const resumedViaB = (await gpPage.evaluate(() => window.__SPACE_BATTLE__.getState())).phase;
      assert(resumedViaB === 'playing', `Gamepad B resumed battle from Pause (${resumedViaB})`);
      await pressGpButton(9);
      await waitFrames(gpPage, 8);

      // Set deterministic known values for all 6 persisted settings to verify localStorage across reload!
      await gpPage.evaluate(() => {
        const ms = document.querySelector('[data-action="mouse-sensitivity"]');
        if (ms) {
          ms.value = '145';
          ms.dispatchEvent(new Event('input', { bubbles: true }));
        }
        const gs = document.querySelector('[data-action="gamepad-sensitivity"]');
        if (gs) {
          gs.value = '160';
          gs.dispatchEvent(new Event('input', { bubbles: true }));
        }
      });
      await gpPage.evaluate(() => {
        window.__SPACE_BATTLE__.setInvertMouseY(true);
        window.__SPACE_BATTLE__.setInvertGamepadY(true);
        window.__SPACE_BATTLE__.setAutoCenter(true);
        window.__SPACE_BATTLE__.setGamepadPreset('classic');
      });
      await waitFrames(gpPage, 8);

      const beforeReload = await gpPage.evaluate(() => window.__SPACE_BATTLE__.getState());
      await snapPage(
        gpPage,
        'play-07-pause-controls.png',
        'Pause menu with crisp tracks, faction toggles & Gamepad focus',
        true
      );

      // Reload & verify ALL 6 settings persisted in localStorage!
      await gpPage.reload({ waitUntil: 'networkidle' });
      await gpPage.waitForFunction(() => Boolean(window.__SPACE_BATTLE__), { timeout: 15000 });
      await waitFrames(gpPage, 10);
      const afterReload = await gpPage.evaluate(() => window.__SPACE_BATTLE__.getState());

      const persisted =
        Math.abs((afterReload.mouseSensitivity ?? 0) - 1.45) < 0.02 &&
        Math.abs((afterReload.gamepadSensitivity ?? 0) - 1.6) < 0.02 &&
        afterReload.invertMouseY === true &&
        afterReload.invertGamepadY === true &&
        afterReload.autoCenter === true &&
        afterReload.gamepadPreset === 'classic';

      report.gamepadTelemetry = {
        connected: gpState1.gamepadConnected,
        name: gpState1.gamepadName,
        presetTested: beforeFull1x.state.gamepadPreset,
        halfStick1sHeadingDeltaDeg: Number(halfStick1sDeg.toFixed(2)),
        fullStick1xHeadingDeltaDeg: Number(fullStick1xDeg.toFixed(2)),
        fullStick2xHeadingDeltaDeg: Number(fullStick2xDeg.toFixed(2)),
        fullStickClampRatio: Number(fullClampRatio.toFixed(2)),
        shotsFiredDuringFullStick: afterFull1x.stats.shotsFired - beforeFireStats.shotsFired,
        dpadLeftAttackerLocked: afterDpadLeft
          ? { id: afterDpadLeft.id, name: afterDpadLeft.name, kind: afterDpadLeft.kind }
          : null,
        frictionTicks,
        frictionEngagedEver: frictionTicks > 0,
        pauseMenuAll12Items: {
          count: uniqueVisited.length,
          items: uniqueVisited,
          wrappedToInitial: wrappedFocus === firstFocus,
          sliderAdjustments,
          toggleAdjustments,
          resumedViaA,
          resumedViaB,
        },
        fps: afterFull1x.state.fps,
      };
      report.settingsPersistenceProbe = {
        beforeReload: {
          mouseSensitivity: beforeReload.mouseSensitivity,
          gamepadSensitivity: beforeReload.gamepadSensitivity,
          invertMouseY: beforeReload.invertMouseY,
          invertGamepadY: beforeReload.invertGamepadY,
          autoCenter: beforeReload.autoCenter,
          gamepadPreset: beforeReload.gamepadPreset,
        },
        afterReload: {
          mouseSensitivity: afterReload.mouseSensitivity,
          gamepadSensitivity: afterReload.gamepadSensitivity,
          invertMouseY: afterReload.invertMouseY,
          invertGamepadY: afterReload.invertGamepadY,
          autoCenter: afterReload.autoCenter,
          gamepadPreset: afterReload.gamepadPreset,
        },
        persistedAll6: persisted,
      };
      assert(persisted, `G4 localStorage persisted all 6 settings across reload`);
      console.log(
        `[TELEMETRY] Gamepad: halfStick=${halfStick1sDeg.toFixed(1)}deg/s, full1x=${fullStick1xDeg.toFixed(1)}deg/s, full2x=${fullStick2xDeg.toFixed(1)}deg/s, friction=${frictionTicks}/16, pauseItems=${uniqueVisited.length}/12`
      );

      await gpContext.close();
    }
  } finally {
    if (browser) await browser.close();
    if (serverProc) {
      serverProc.kill('SIGTERM');
    }
  }

  // Final strict error checks
  assert(report.consoleErrors.length === 0, `Zero console errors (found ${report.consoleErrors.length})`);
  assert(report.pageErrors.length === 0, `Zero uncaught page errors (found ${report.pageErrors.length})`);
  assert(report.failedRequests.length === 0, `Zero failed requests (found ${report.failedRequests.length})`);
  assert(report.httpErrors.length === 0, `Zero HTTP 4xx/5xx responses (found ${report.httpErrors.length})`);

  const telemetryPath = path.join(outDir, 'telemetry.json');
  await fs.writeFile(telemetryPath, JSON.stringify(report, null, 2));
  console.log(`\nTelemetry report saved to: ${telemetryPath}`);

  if (report.assertionsFailed.length > 0) {
    console.error(`\nFAILED ${report.assertionsFailed.length} assertion(s):`);
    for (const f of report.assertionsFailed) console.error(' -', f);
    process.exit(1);
  }
  console.log('\nALL PLAYTEST ASSERTIONS PASSED!');
}

main().catch((err) => {
  console.error('Fatal verify-playtest error:', err);
  process.exit(1);
});
