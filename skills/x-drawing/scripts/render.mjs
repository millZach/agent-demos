#!/usr/bin/env node
// Render a drawing.html canvas to PNG with no browser, and cut close-up crops to look at.
//
// Usage: node render.mjs <drawing.html> [--out <file.png>] [--crop x,y,w,h ...]
//   --out   the full-size PNG (default: drawing.png beside the html)
//   --crop  a region in canvas pixels, saved 1:1 as crop-<x>-<y>.png beside the PNG;
//           repeat for several. Look at crops to judge the marks up close.
//
// The html contract (BRIEF.md): one <canvas id="art" width=".." height=".."> and one
// <script id="draw"> holding all the drawing code, which draws on that canvas. The script
// runs here against @napi-rs/canvas (Skia, the engine Chrome draws with), so the PNG
// matches what a browser shows. It may use document.getElementById("art"),
// document.createElement("canvas"), new OffscreenCanvas(w, h), Path2D, ImageData,
// requestAnimationFrame (frames run one after another until none are queued), and may set
// window.drawingDone to a promise the renderer waits for.
// Needs @napi-rs/canvas in ~/.cache/x-drawing: cd ~/.cache/x-drawing && npm i @napi-rs/canvas
import { createRequire } from "node:module";
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { homedir } from "node:os";
import vm from "node:vm";

const args = process.argv.slice(2);
if (!args.length || args[0].startsWith("--")) {
  console.log(readFileSync(new URL(import.meta.url), "utf8").split("\n").slice(1, 16).join("\n"));
  process.exit(2);
}

let canvasLib;
try {
  canvasLib = createRequire(join(homedir(), ".cache", "x-drawing", "/"))("@napi-rs/canvas");
} catch {
  console.log("FAILED: @napi-rs/canvas is missing. Run: mkdir -p ~/.cache/x-drawing && cd ~/.cache/x-drawing && npm init -y && npm i @napi-rs/canvas");
  process.exit(1);
}
const { createCanvas, Path2D, ImageData, DOMMatrix } = canvasLib;

const html = resolve(args[0]);
let out = join(dirname(html), "drawing.png");
const crops = [];
for (let i = 1; i < args.length; i++) {
  if (args[i] === "--out") out = resolve(args[++i]);
  else if (args[i] === "--crop") crops.push(args[++i].split(",").map(Number));
  else { console.log(`FAILED: unknown argument ${args[i]}`); process.exit(2); }
}

const source = readFileSync(html, "utf8");
const tag = source.match(/<canvas\b[^>]*\bid=["']art["'][^>]*>/i);
const script = source.match(/<script\b[^>]*\bid=["']draw["'][^>]*>([\s\S]*?)<\/script>/i);
if (!tag || !script) {
  console.log('FAILED: the html needs <canvas id="art" width=".." height=".."> and <script id="draw">');
  process.exit(1);
}
const size = (name) => Number((tag[0].match(new RegExp(`\\b${name}=["']?(\\d+)`, "i")) || [])[1]);
const W = size("width"), H = size("height");
if (!W || !H) { console.log("FAILED: the art canvas needs width and height attributes"); process.exit(1); }

const art = createCanvas(W, H);
art.id = "art";
art.style = {};
const frames = [];
const fakeElement = () => ({ style: {}, appendChild() {}, addEventListener() {}, setAttribute() {} });
const document = {
  getElementById: (id) => (id === "art" ? art : null),
  querySelector: (sel) => (sel === "#art" || sel === "canvas" ? art : null),
  createElement: (name) => (name.toLowerCase() === "canvas" ? createCanvas(300, 150) : fakeElement()),
  body: fakeElement(), documentElement: fakeElement(), addEventListener() {},
};
const context = {
  document, console, Math, Date, performance, setTimeout, clearTimeout, Path2D, ImageData,
  DOMMatrix, Float32Array, Float64Array, Uint8Array, Uint8ClampedArray, Uint32Array, Int32Array,
  OffscreenCanvas: function (w, h) { return createCanvas(w, h); },
  requestAnimationFrame: (fn) => frames.push(fn),
  devicePixelRatio: 1, innerWidth: W, innerHeight: H, addEventListener() {},
};
context.window = context;
context.self = context;
vm.createContext(context);

const started = Date.now();
vm.runInContext(script[1], context, { filename: html });
for (let n = 0; frames.length && n < 100000; n++) frames.shift()(performance.now());
if (context.drawingDone && typeof context.drawingDone.then === "function") await context.drawingDone;
for (let n = 0; frames.length && n < 100000; n++) frames.shift()(performance.now());

writeFileSync(out, art.toBuffer("image/png"));
console.log(`OK ${out} ${W}x${H} drew in ${((Date.now() - started) / 1000).toFixed(1)} s`);
for (const [x, y, w, h] of crops) {
  const piece = createCanvas(w, h);
  piece.getContext("2d").drawImage(art, x, y, w, h, 0, 0, w, h);
  const file = join(dirname(out), `crop-${x}-${y}.png`);
  writeFileSync(file, piece.toBuffer("image/png"));
  console.log(`OK ${file} ${w}x${h} from ${x},${y}`);
}
