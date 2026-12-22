// The film flown in the live page: the same path, looks and birds, timed by the music. It also owns
// the crane formations of the open world. Owner: film maker.
import { evaluate, DURATION } from './path.js';
import { createStage } from './stage.js';
import { flocksOf } from './flock.js';

const MUSIC = new URL('../../assets/take-b.mp3', import.meta.url).href;
const WIDE = 16 / 9;
const NARROWEST = 1.5;   // narrower windows are letterboxed to this shape

const CSS = `
#tour { position: fixed; top: 14px; right: 14px; z-index: 2; cursor: pointer;
  font: 600 max(17px, 1.8vh)/1.2 ui-sans-serif, system-ui, "Segoe UI", sans-serif;
  color: #2a1520; background: #f3b58f; border: 1px solid #ffd9bd; border-radius: 999px; padding: .6em 1.15em;
  box-shadow: 0 4px 18px rgba(20, 8, 20, .35); }
#tour:hover { background: #ffc9a6; }
#tour.playing { color: #fbeee4; background: rgba(30, 18, 30, .5); border-color: rgba(255, 220, 190, .3); box-shadow: none; }
#tour.playing:hover { background: rgba(60, 36, 56, .7); }`;

/** world: window.__world. resize(w, h) sets the drawing size; restore() puts the live settings back. */
export function createTour({ world, resize, restore }) {
  const { camera, controls, clock, kit, renderer } = world;
  const canvas = renderer.domElement;
  const flocks = flocksOf(world);

  const style = document.createElement('style');
  style.textContent = CSS;
  document.head.append(style);
  const button = document.createElement('button');
  button.id = 'tour';
  button.type = 'button';
  button.textContent = 'Watch the tour';
  document.body.append(button);

  const audio = new Audio(MUSIC);
  audio.preload = 'auto';

  let stage = null, active = false, started = null, run = 0, saved = null;

  function fit() {
    const W = innerWidth, H = innerHeight;
    const h = W / H < NARROWEST ? Math.round(W / NARROWEST) : H;
    canvas.style.cssText = h === H ? '' : `height:${h}px;margin-top:${Math.floor((H - h) / 2)}px`;
    resize(W, h);
  }

  function show(film) {
    const view = evaluate(film);
    stage.apply({ ...view, capture: false });
    camera.position.set(...view.pos);
    camera.lookAt(...view.target);
    // a window narrower than the film keeps the film's width
    const narrow = Math.max(1, WIDE / camera.aspect);
    camera.fov = (Math.atan(Math.tan((view.fov * Math.PI) / 360) * narrow) * 360) / Math.PI;
    camera.updateProjectionMatrix();
    clock.t = view.t;
  }

  function start() {
    active = true;
    started = null;
    const mine = ++run;
    saved = { pos: camera.position.toArray(), target: controls.orbit.target.toArray(), fov: camera.fov, t: clock.t };
    controls.setMode('orbit');
    controls.orbit.enabled = false;
    stage ??= createStage(world);
    const panel = document.getElementById('ui');
    if (panel) panel.style.display = 'none';
    document.body.style.background = '#000';
    button.textContent = 'Stop tour';
    button.title = 'Or press Esc';
    button.classList.add('playing');
    kit.lod.setFactor(4);
    fit();
    // the picture starts when the music does; a browser that will not play it still gets the flight
    const go = () => { if (active && mine === run && started === null) started = performance.now(); };
    audio.currentTime = 0;
    audio.play().then(go, go);
    setTimeout(go, 1500);
  }

  function stop(finished = false) {
    if (!active) return;
    active = false;
    audio.pause();
    const end = finished ? evaluate(DURATION - 1e-3) : null;
    stage.release();
    canvas.style.cssText = '';
    document.body.style.background = '';
    const panel = document.getElementById('ui');
    if (panel) panel.style.display = '';
    button.textContent = 'Watch the tour';
    button.title = '';
    button.classList.remove('playing');
    restore();
    // after the last chord you keep the closing view; stopping early puts you back where you were
    if (end) controls.setView({ pos: end.pos, target: end.target, fov: end.fov });
    else { controls.setView(saved); clock.t = saved.t; }
  }

  button.onclick = () => { button.blur(); if (active) stop(); else start(); };
  addEventListener('keydown', (e) => { if (e.code === 'Escape') stop(); });

  return {
    audio,
    get active() { return active; },
    /** Film seconds on screen, or null while no tour is running. */
    get time() { return active ? (started === null ? 0 : (performance.now() - started) / 1000) : null; },
    fit,
    /** Drive this frame if a tour is running (sets camera and clock). */
    step(now) {
      if (!active) return false;
      let film = started === null ? 0 : Math.max(0, (now - started) / 1000);
      if (started !== null && !audio.paused && audio.currentTime > 0.05 && Math.abs(film - audio.currentTime) > 0.1) {
        film = audio.currentTime;
        started = now - film * 1000;
      }
      if (film >= DURATION) { stop(true); return false; }
      show(film);
      return true;
    },
    /** The crane formations in the open world. */
    ambient(t) { flocks.ambient(t); },
  };
}
