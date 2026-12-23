// The page around the film: loading, the drop that waits to be touched, chapters, pausing and looking around.
// There are no words in the picture. The film's clock follows the sound, and pace.js fits the picture to the graphics card.
import { App } from './app.js'; import { Film, clamp, T } from './film.js'; import { ACTS } from './acts/index.js'; import { Sound } from './sound.js'; import { Pace } from './pace.js'; import { recorded } from './recorded.js';
const NAMES = { genesis: 'The drop', face: 'The god wakes', ocean: 'The ocean', wave: 'The great wave', part: 'The parted sea', cosmos: 'The swallowed world' }; // read out by screen readers, never shown
const $ = id => document.getElementById(id), body = document.body, LEN = ACTS.reduce((a, b) => a + b.len, 0), q = new URLSearchParams(location.search), num = new Intl.NumberFormat('en-US');

export async function start() {
  const canvas = $('c'), sound = new Sound(q.get('music') === 'choir' ? './audio/choir.mp3' : './audio/harp.mp3'), app = new App(), width = clamp(Math.round(Math.max(screen.width, screen.height) * devicePixelRatio / 8) * 8, 960, +(q.get('width') ?? 2560)), height = Math.round(width / 2.2); let film, stop;
  const say = s => { body.dataset.state = s; }, fail = (head, text, at) => { stop = true; sound.stop(); recorded(head, text, at); };
  const go = app.init({ canvas, width, height, scale: .5, maxN: 2e6, maxB: 10239, first: ACTS[0].kinds[0], during: async a => { film = new Film(a, ACTS, { lazy: true }); for (const x of film.acts) { film.load(x); await new Promise(r => setTimeout(r)); } } }), heard = sound.load();
  const watch = setInterval(() => { const g = app.gpu; if (g?.pipes.length) { const p = g.built / g.pipes.length; $('loading').style.setProperty('--p', p); $('loading').setAttribute('aria-valuenow', Math.round(p * 100)); } }, 80);
  try { await go; } catch (e) { clearInterval(watch); console.error(e); return e.message === 'no-webgpu' ? fail('This browser found no graphics card', 'The water is simulated while you watch, and that needs WebGPU and a graphics card. Try Chrome or Edge on a computer that has one, or watch the recorded film here.') : fail('This graphics card can’t play the live version', 'It doesn’t offer everything the simulation of the water uses. This is the recorded film.'); }
  clearInterval(watch); app.dev.lost.then(i => { if (i.reason !== 'destroyed') fail('The graphics card stopped answering', 'Reload the page to start again, or watch the recorded film here.'); });
  app.gpu.timing = true; const pace = new Pace(app, { fixed: +(q.get('scale') ?? 0) }), has = await heard; $('mute').hidden = !has;

  // ---- the clock: `at` is the film's second. While the drop waits it stays at zero, and the water goes on moving
  const P = window.player = { app, film, pace, sound, state: 'waiting', at: 0, paused: false }; let last = 0, idle = 0, still = 0, slow = 0, asleep = false, drag = null, rest = 0; film.orbit = [0, 0, 1]; film.look = [0, 0];
  const mouse = { x: .5, y: .5, over: false, p: null, v: new T.Vector3() }, wake = () => { idle = 0; still = 0; body.classList.remove('quiet'); }, show = s => { P.state = s; say(P.paused ? 'paused' : s); $('play').setAttribute('aria-label', s === 'film' && !P.paused ? 'Pause' : 'Play'); wake(); };
  const calm = () => { film.U.set('user', [0, 0, 0, 0]); mouse.p = null; mouse.v.set(0, 0, 0); };
  const begin = () => { if (P.state !== 'waiting') return; sound.open(); P.at = 0; sound.play(0); calm(); show('film'); };
  const jump = i => { sound.open(); film.act = null; film.orbit = [0, 0, 1]; P.at = ACTS[i].at; P.paused = false; sound.play(P.at); calm(); show('film'); };
  const pause = on => { if (P.state !== 'film' || on === P.paused) return; P.paused = on; sound.hold(on); show('film'); };
  const over = () => { sound.stop(); film.act = null; film.orbit = [0, 0, 1]; P.at = 0; show('waiting'); };
  const play = () => P.state === 'waiting' ? begin() : pause(!P.paused); Object.assign(P, { begin, jump, pause, over });

  // ---- the bar
  const list = $('chapters'), bars = ACTS.map((a, i) => { const li = document.createElement('li'), b = document.createElement('button'); li.style.flexGrow = a.len; b.type = 'button'; b.setAttribute('aria-label', NAMES[a.name]); b.append(document.createElement('i')); b.onclick = () => jump(i); li.append(b); list.append(li); return b; }), here = () => ACTS.findLastIndex(a => P.at >= a.at);
  const full = () => document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.(), mute = () => { sound.mute(!sound.muted); $('mute').setAttribute('aria-pressed', sound.muted); }, figures = () => { $('numbers').hidden = !$('numbers').hidden; };
  $('play').onclick = play; $('mute').onclick = mute; $('full').onclick = full; document.addEventListener('fullscreenchange', () => $('full').setAttribute('aria-pressed', !!document.fullscreenElement));
  addEventListener('keydown', e => { if (e.ctrlKey || e.metaKey || e.altKey) return; const k = e.key.toLowerCase(), press = e.target.closest?.('button') && (k === ' ' || k === 'enter'); wake(); if (press) return; const i = here(), a = ACTS[i];
    if (k === ' ' || k === 'k' || k === 'enter') { e.preventDefault(); play(); } else if (k === 'f') full(); else if (k === 'm' && has) mute(); else if (k === 'n') figures(); else if (P.state === 'film' && k === 'arrowright') jump(Math.min(i + 1, ACTS.length - 1)); else if (P.state === 'film' && k === 'arrowleft') jump(P.at - a.at > 3 ? i : Math.max(i - 1, 0)); });

  // ---- the pointer: it pushes the waiting drop, and a click starts the film; in the film it turns the camera, and a click stops time
  addEventListener('pointermove', e => { if (e.movementX || e.movementY) wake(); const r = canvas.getBoundingClientRect(); mouse.x = (e.clientX - r.left) / r.width; mouse.y = (e.clientY - r.top) / r.height; mouse.over = e.target === canvas; if (drag) { const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.far += Math.abs(dx) + Math.abs(dy); drag.x = e.clientX; drag.y = e.clientY; if (drag.far > 5 && P.state === 'film') { film.orbit[0] -= dx / r.width * 3.4; film.orbit[1] -= dy / r.height * 1.9; } } });
  canvas.addEventListener('pointerdown', e => { if (e.button) return; canvas.setPointerCapture(e.pointerId); drag = { x: e.clientX, y: e.clientY, far: 0 }; wake(); });
  for (const n of ['pointerup', 'pointercancel']) canvas.addEventListener(n, () => { if (drag && drag.far <= 5 && n === 'pointerup') play(); drag = null; rest = 0; });
  canvas.addEventListener('dblclick', full); canvas.addEventListener('wheel', e => { if (P.state !== 'film') return; e.preventDefault(); film.orbit[2] = clamp(film.orbit[2] * Math.exp(e.deltaY * .0011), .3, 2.4); rest = 0; wake(); }, { passive: false });
  document.addEventListener('visibilitychange', () => { if (document.hidden) { asleep = P.state === 'film' && !P.paused; if (asleep) sound.hold(true); } else { last = 0; if (asleep) sound.hold(false); asleep = false; } });
  // where the pointer's ray meets the plane of the drop, and how fast that point moves
  const push = dt => { const U = film.U, c = app.camera, f = c.getWorldDirection(new T.Vector3()), n = new T.Vector3(mouse.x * 2 - 1, 1 - mouse.y * 2, .5).unproject(c).sub(c.position), p = n.multiplyScalar(-c.position.dot(f) / n.dot(f)).add(c.position), v = mouse.p ? p.clone().sub(mouse.p).divideScalar(Math.max(dt, .004)).clampLength(0, 95) : new T.Vector3(); mouse.p = p; mouse.v.lerp(v, .4); const s = mouse.v.length(); U.set('user', [p.x + 256, p.y + 160, p.z + 256, mouse.over && s > 5 ? 11 : 0]); U.set('userV', [mouse.v.x, mouse.v.y, mouse.v.z, clamp(s / 60, 0, .7)]); for (const [i, m] of [[0, mouse.x * 2 - 1], [1, 1 - mouse.y * 2]]) film.look[i] += (clamp(m, -1, 1) - film.look[i]) * Math.min(1, dt * 2.2); };

  // Five seconds in a row below 15 pictures a second: the card won't get through the film. It is let go, and the recorded film goes on from the same second.
  const tired = real => { slow = Math.max(0, slow + (real > 1 / 15 ? real : -2 * real)); if (slow < 5 || pace.fixed) return false; fail('The live version is too slow on this computer', 'The water is simulated while you watch, and that takes a faster graphics card. The recorded film goes on from here. If another program was using the card, close it and reload the page.', P.at); app.dev.destroy(); return true; };

  // ---- every picture
  let tick = 0; const step = ts => {
    if (stop) return; requestAnimationFrame(step); if (document.hidden || !pace.beat(ts)) return; const real = last ? Math.min((ts - last) / 1000, .4) : 1 / 60; last = ts; idle += real; if (idle > 2.6 && P.state === 'film' && !P.paused && !drag) body.classList.add('quiet');
    { const kinds = ACTS[P.state === 'film' ? here() : 0].kinds; if (!app.trace.has(kinds)) { if (!P.held) { P.held = ts; sound.hold(true); say('loading'); } $('loading').style.setProperty('--p', 1 - Math.exp((P.held - ts) / 6000)); return; } if (P.held) { P.held = 0; if (!P.paused) sound.hold(false); show(P.state); } }
    if (P.paused) { const k = film.orbit.join(); if (k !== P.seen) { P.seen = k; still = 0; } if (still++ < 90) { film.hold(); pace.sent(ts); } }
    else {
      let d = real; if (P.state === 'waiting') push(real); else {
        if (tired(real)) return;
        const s = sound.where(); if (s !== null) { const e = s - (P.at + real); d = Math.max(0, real + (Math.abs(e) > .25 ? e : e * .06)); }
        if (!drag) { rest += real; if (rest > .7) { const k = Math.exp(-real * 3.2), o = film.orbit; o[0] = Math.abs(o[0]) < .002 ? 0 : o[0] * k; o[1] = Math.abs(o[1]) < .002 ? 0 : o[1] * k; o[2] = Math.abs(o[2] - 1) < .002 ? 1 : 1 + (o[2] - 1) * k; } }
        P.at += d; if (P.at >= LEN) over(); }
      film.step(P.at, clamp(d, 1 / 240, 1 / 24)); pace.sent(ts);
    }
    { const i = P.state === 'film' ? here() : -1; bars.forEach((b, j) => { b.style.setProperty('--p', clamp((P.at - ACTS[j].at) / ACTS[j].len, 0, 1)); if (j === i) b.setAttribute('aria-current', 'true'); else b.removeAttribute('aria-current'); }); }
    if (++tick % 15 === 0 && !$('numbers').hidden) { const c = app.count ?? {}, w = Math.round(width * app.scale), wet = Math.max(0, app.sim.n - (c.dead ?? 0)); $('numbers').replaceChildren(...[[Math.round(pace.fps), 'pictures a second'], [num.format(Math.round(wet / 1e4) * 1e4), 'particles'], [num.format(Math.round((c.bricks ?? app.bricks ?? 0) * 512 / 1e4) * 1e4), 'cells solved'], [`${num.format(w)} × ${num.format(Math.round(height * app.scale))}`, `traced, shown at ${num.format(width)} × ${num.format(height)}`]].map(([a, b]) => { const s = document.createElement('span'), x = document.createElement('b'); x.textContent = a; s.append(x, ' ' + b); return s; })); }
  };
  document.addEventListener('selectstart', e => e.preventDefault()); show('waiting'); requestAnimationFrame(step); $('play').focus({ preventScroll: true, focusVisible: false });
}
