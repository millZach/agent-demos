// The film's music: a 45 s loop that stays in step with the picture in both directions.
// Browsers only allow sound after a click, so the film starts silent and the pill in the
// corner turns it on. While sound is playing, its clock drives the picture.
import { DUR } from './common.js';

const PAD = 0.5; // the file carries this much wrap-around audio on both ends (tools/score.py)
const mod = (v) => ((v % DUR) + DUR) % DUR;
const pill = document.getElementById('sound');
const button = pill.querySelector('button');
const volume = pill.querySelector('input');
const SPEAKER = '<svg viewBox="0 0 24 24" width="15" height="15" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 9h3.5L13 4.5v15L7.5 15H4z" fill="currentColor"/><path d="M16.5 8.8a4.5 4.5 0 0 1 0 6.4M19 6.2a8.2 8.2 0 0 1 0 11.6"/></svg>';

let ctx, out, buffers = null, loading = null, failed = false;
let enabled = false, voice = null, dir = 1, from = 0, at = 0, last = null;

async function load() {
  const res = await fetch(pill.dataset.src); // named in index.html, where the site build looks for it
  if (!res.ok) throw new Error(`music: ${res.status}`);
  const forward = await ctx.decodeAudioData(await res.arrayBuffer());
  const length = Math.min(forward.length, Math.round((DUR + 2 * PAD) * forward.sampleRate));
  const backward = ctx.createBuffer(forward.numberOfChannels, length, forward.sampleRate);
  for (let c = 0; c < forward.numberOfChannels; c++) backward.getChannelData(c).set(forward.getChannelData(c).slice(0, length).reverse());
  buffers = { forward, backward };
}

const position = () => mod(from + dir * Math.max(0, ctx.currentTime - at - (ctx.outputLatency || 0)));

function stop() {
  if (!voice) return;
  const now = ctx.currentTime;
  voice.gain.gain.setValueAtTime(voice.gain.gain.value, now);
  voice.gain.gain.linearRampToValueAtTime(0, now + 0.03);
  voice.source.stop(now + 0.04);
  voice = null;
}

function start(time, direction) {
  stop();
  dir = direction; from = time; at = ctx.currentTime;
  const source = ctx.createBufferSource();
  const gain = ctx.createGain();
  gain.gain.setValueAtTime(0, at);
  gain.gain.linearRampToValueAtTime(1, at + 0.03);
  source.buffer = direction > 0 ? buffers.forward : buffers.backward;
  source.loop = true;
  source.loopStart = PAD;
  source.loopEnd = PAD + DUR;
  source.connect(gain).connect(out);
  source.start(at, PAD + mod(time * direction));
  voice = { source, gain };
}

function paint() {
  button.innerHTML = enabled ? (buffers ? SPEAKER : 'Loading sound…') : failed ? 'No sound' : '<i></i><i></i><i></i> Tap for sound';
  button.setAttribute('aria-label', enabled ? 'Turn sound off' : 'Turn sound on');
  button.setAttribute('aria-pressed', enabled);
  pill.classList.toggle('on', enabled && !!buffers);
}

function toggle() {
  enabled = !enabled;
  failed = false;
  if (enabled) {
    if (!ctx) {
      ctx = new AudioContext();
      out = ctx.createGain();
      out.gain.value = Number(volume.value);
      out.connect(ctx.destination);
    }
    ctx.resume();
    loading ||= load().then(paint, (err) => { console.error(err); enabled = false; failed = true; loading = null; paint(); });
  } else stop();
  paint();
}

button.addEventListener('click', toggle);
volume.addEventListener('input', () => { if (out) out.gain.value = Number(volume.value); });
window.addEventListener('keydown', (e) => { if (e.key === 'm' || e.key === 'M') toggle(); });
document.addEventListener('visibilitychange', () => {
  if (!ctx) return;
  if (document.hidden) ctx.suspend(); else if (enabled) ctx.resume();
});
paint();

export const sound = {
  // Called every frame. Returns the film time being heard, or null when the film should
  // keep its own time.
  sync(time, playing, direction) {
    if (!enabled || !buffers || !playing || ctx.state !== 'running') { stop(); return null; }
    if (!voice || direction !== dir || Math.abs(time - last) > 1e-4) start(time, direction);
    last = position();
    return last;
  },
  state: () => ({ enabled, loaded: !!buffers, playing: !!voice, at: voice ? position() : null }),
};
