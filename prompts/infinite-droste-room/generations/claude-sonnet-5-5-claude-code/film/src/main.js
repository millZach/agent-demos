import * as THREE from 'three';
import { DUR } from './common.js';
import { BOUNDS, SWITCH_TIMES } from './timeline.js';
import { Pipeline } from './pipeline.js';
import { sound } from './sound.js';
import { softShadows } from './kit.js';
import { mergeStatic } from './merge.js';
import { build as walnut } from './levels/walnut.js';
import { build as blueprint } from './levels/blueprint.js';
import { build as marble } from './levels/marble.js';
import { build as greenhouse } from './levels/greenhouse.js';
import { build as prism } from './levels/prism.js';

const NAMES = ['Walnut Studio', 'Blueprint', 'Marble & Gold', 'Greenhouse', 'Prism Void'];
const params = new URLSearchParams(location.search);
const offline = params.has('render');
const $ = (id) => document.getElementById(id);

const canvas = $('view');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: offline });
renderer.setPixelRatio(1);
renderer.outputColorSpace = THREE.LinearSRGBColorSpace; // the final pass writes sRGB itself
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.BasicShadowMap; // softened in the shader, see kit.js
softShadows();

let time = Number(params.get('t') || 0);
let playing = !offline && !params.has('t');
let direction = 1;
let quality = 1;
let pipeline;

function size() {
  if (offline) return [Number(params.get('w') || 1920), Number(params.get('h') || 1080)];
  const stage = $('stage').getBoundingClientRect();
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const cssW = Math.min(stage.width, (stage.height * 16) / 9);
  canvas.style.width = `${cssW}px`;
  canvas.style.height = `${(cssW * 9) / 16}px`;
  const w = Math.max(480, Math.round(Math.min(1920, cssW * dpr) * quality / 2) * 2);
  return [w, Math.round((w * 9) / 16)];
}

function draw() {
  pipeline.render(time);
  $('scrub').value = time;
  $('clock').textContent = `${time.toFixed(1).padStart(4, '0')} / ${DUR}`;
  // label the reality that currently surrounds the camera
  let level = 0;
  while (level < 5 && time >= SWITCH_TIMES[level]) level++;
  const name = NAMES[level % 5];
  if ($('reality').textContent !== name) $('reality').textContent = name;
  document.querySelectorAll('[data-jump]').forEach((b) => b.classList.toggle('on', Number(b.dataset.jump) === level % 5));
}

function setPlaying(p) {
  playing = p;
  $('play').textContent = p ? 'Pause' : 'Play';
}

async function start() {
  const levels = [];
  for (const build of [walnut, blueprint, marble, greenhouse, prism]) {
    levels.push(await build(renderer));
    mergeStatic(levels.at(-1));
    await new Promise((r) => setTimeout(r)); // let the poster stay painted
  }
  pipeline = new Pipeline(renderer, levels);
  pipeline.sampleStep = offline ? 0.75 : 1.7;
  pipeline.setSize(...size());
  // compile every shader (in parallel, where the browser can) and draw each shadow map
  // before the first visible frame
  renderer.setRenderTarget(pipeline.rtScene);
  const compiling = levels.map((level) => renderer.compileAsync(level.scene, pipeline.cameras[0]));
  renderer.setRenderTarget(null);
  await Promise.all(compiling);
  for (const level of levels) level.prepare?.();
  for (const t of [...BOUNDS.slice(0, 5), ...SWITCH_TIMES]) pipeline.render(t);
  draw();
  $('poster').classList.add('gone');
  setPlaying(playing);

  let last = null, slow = [];
  const loop = (now) => {
    requestAnimationFrame(loop);
    const heard = sound.sync(time, playing, direction); // with sound on, the audio is the clock
    if (!playing) { last = null; return; }
    if (last !== null) {
      const dt = Math.min(0.1, (now - last) / 1000);
      time = heard ?? (time + dt * direction + DUR) % DUR;
      slow.push(dt);
      // drop resolution on slower machines, raise it again when there is headroom
      if (slow.length === 60) {
        const avg = slow.sort((a, b) => a - b)[30];
        const next = avg > 0.028 ? Math.max(0.45, quality * 0.82) : avg < 0.0175 ? Math.min(1, quality * 1.1) : quality;
        if (Math.abs(next - quality) > 0.01) { quality = next; pipeline.setSize(...size()); }
        slow = [];
      }
    }
    last = now;
    draw();
  };
  if (!offline) requestAnimationFrame(loop);

  window.addEventListener('resize', () => { pipeline.setSize(...size()); draw(); });
  window.__film = {
    duration: DUR,
    switches: SWITCH_TIMES,
    setTime(t) { setPlaying(false); time = ((t % DUR) + DUR) % DUR; draw(); },
    // verification hook: draw this instant with the outer reality forced
    force(level) { pipeline.override = level; },
    sound: sound.state,
    pipeline,
    ready: true,
  };
}

const jump = (i) => { time = BOUNDS[i]; draw(); };
$('play').addEventListener('click', () => setPlaying(!playing));
$('scrub').addEventListener('input', (e) => { setPlaying(false); time = Math.min(DUR - 0.001, Number(e.target.value)); draw(); });
$('reverse').addEventListener('click', () => { direction *= -1; $('reverse').setAttribute('aria-pressed', direction < 0); setPlaying(true); });
document.querySelectorAll('[data-jump]').forEach((b) => b.addEventListener('click', () => jump(Number(b.dataset.jump))));
window.addEventListener('keydown', (e) => {
  if (!pipeline) return;
  if (e.code === 'Space') { e.preventDefault(); setPlaying(!playing); }
  else if (e.key === 'r' || e.key === 'R') $('reverse').click();
  else if (e.key >= '1' && e.key <= '5') jump(Number(e.key) - 1);
  else if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') { e.preventDefault(); setPlaying(false); time = (time + (e.key === 'ArrowLeft' ? -0.25 : 0.25) + DUR) % DUR; draw(); }
  else if (e.key === 'h' || e.key === 'H') document.body.classList.toggle('clean');
});
let idle;
const wake = () => {
  document.body.classList.remove('idle');
  clearTimeout(idle);
  idle = setTimeout(() => document.body.classList.add('idle'), 2800);
};
window.addEventListener('pointermove', wake);
window.addEventListener('pointerdown', wake);
window.addEventListener('keydown', wake);
wake();
if (offline) document.body.classList.add('clean');

start().catch((err) => {
  $('error').textContent = `This film needs WebGL 2. ${err.message}`;
  $('error').hidden = false;
  console.error(err);
});
