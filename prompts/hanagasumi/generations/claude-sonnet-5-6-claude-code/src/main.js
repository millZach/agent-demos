// Boot: renderer, layout, kit, look, terrain, then each builder's module in its own try/catch. Owner: foundation.
import * as THREE from 'three';
import { layout } from './layout/index.js';
import { createKit } from './kit/index.js';
import { makeRng } from './kit/rng.js';
import { buildTerrain } from './terrain/index.js';
import { createFootprints, createSpots } from './core/registry.js';
import { createControls } from './core/controls.js';
import { createUI } from './core/ui.js';
import { VIEWS } from './views.js';

const MODULES = ['city', 'village', 'water', 'nature', 'life'];
const params = new URLSearchParams(location.search);
const capture = params.get('capture') === '1';
const list = (key) => (params.get(key) || '').split(',').map((s) => s.trim()).filter(Boolean);
const only = list('only'), skip = list('skip');
const enabled = (name) => (only.length ? only.includes(name) : true) && !skip.includes(name);
// quality: the address wins, then what this visitor last picked, else high with the resolution tuned to the machine
const STORE = 'floating-sakura-city:quality';
const storage = (value) => {
  try { if (value === undefined) return localStorage.getItem(STORE); localStorage.setItem(STORE, value); } catch { /* storage is optional */ }
  return null;
};
const asked = params.get('quality') || (capture ? null : storage());
let quality = ['medium', 'high', 'ultra'].includes(asked) ? asked : 'high';
let renderScale = 1;

// ---------- error collection ----------
const errors = (window.__errors = []);
const report = (message) => { if (errors.length < 200) errors.push(String(message).slice(0, 2000)); };
const consoleError = console.error.bind(console);
console.error = (...args) => { report(args.map((a) => (a && a.stack) || a).join(' ')); consoleError(...args); };
addEventListener('error', (e) => report(`uncaught: ${e.message} ${e.filename || ''}:${e.lineno || ''}`));
addEventListener('unhandledrejection', (e) => report(`rejection: ${(e.reason && e.reason.stack) || e.reason}`));
const fail = (what, e) => { consoleError(`[${what}]`, e); report(`[${what}] ${(e && e.stack) || e}`); };

// loading screen: one step per stage of the build, painted before the stage blocks the page
const STAGES = 3 + MODULES.length + 1;
let stage = 0;
const progress = (text) => {
  const el = document.getElementById('progress'), bar = document.querySelector('#bar i');
  if (el) el.textContent = text;
  if (bar) bar.style.width = `${Math.round((++stage / (STAGES + 1)) * 100)}%`;
  return new Promise((resolve) => {
    const done = () => setTimeout(resolve, 0);
    requestAnimationFrame(done);
    setTimeout(done, 120); // a background tab paints no frames: keep building anyway
  });
};

async function boot() {
  const canvas = document.getElementById('view');
  canvas.addEventListener('webglcontextlost', (e) => {
    e.preventDefault();
    window.__fail?.('The graphics card restarted and the island was lost. Reload to come back.');
  });
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', stencil: false });
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;
  renderer.toneMapping = THREE.NoToneMapping;
  renderer.info.autoReset = false;
  const gl = renderer.getContext();
  const dbg = gl.getExtension('WEBGL_debug_renderer_info');
  window.__gpu = String(gl.getParameter(dbg ? dbg.UNMASKED_RENDERER_WEBGL : gl.RENDERER));

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(45, innerWidth / innerHeight, 0.5, 9000);
  const clock = { t: Number(params.get('t') || 0), playing: !capture };
  const uniforms = { uTime: { value: clock.t } };
  const env = {
    sunDirection: new THREE.Vector3(-0.92, 0.2, 0.33).normalize(),
    sunColor: new THREE.Color(1, 0.62, 0.34),
    sunIntensity: 5,
  };
  const footprints = createFootprints();
  const spots = createSpots((m) => fail('spots', m));
  let updaters = [];
  const moduleRoots = {};

  await progress('Firing roof tiles and planing timber…');
  const kit = await createKit(renderer, { uTime: uniforms.uTime, warn: report });
  footprints.addLayout(layout);

  const ctxShared = { terrain: null, look: null };
  const contextFor = (name, root) => ({
    THREE, name, scene, root, camera, renderer, kit, layout, env, uniforms, quality, capture, params,
    terrain: ctxShared.terrain,
    look: ctxShared.look,
    footprints: { ...footprints, add: (shape, kind) => footprints.add(shape, kind, name) },
    spots: { ...spots, add: (spot) => spots.add(spot, name) },
    /** fn(t, camera): everything it sets must depend only on t (and camera), never on previous frames. */
    onUpdate: (fn) => updaters.push({ name, fn }),
    rng: (label = '') => makeRng(`${name}:${label}`),
  });

  // look first: it patches shader chunks before anything compiles
  await progress('Lighting the golden hour…');
  let look = null;
  if (!skip.includes('look')) {
    const root = new THREE.Group();
    root.name = 'look';
    scene.add(root);
    try {
      const mod = await import('./look/index.js');
      look = await mod.default(contextFor('look', root));
      moduleRoots.look = root;
    } catch (e) { fail('look', e); scene.remove(root); }
  }
  if (!look) {
    renderer.shadowMap.autoUpdate = true;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    scene.background = new THREE.Color(0.55, 0.4, 0.5);
    const sun = new THREE.DirectionalLight(env.sunColor, 4);
    sun.position.copy(env.sunDirection).multiplyScalar(400);
    scene.add(sun, new THREE.HemisphereLight(0x8090d0, 0x604030, 2));
  }
  ctxShared.look = look;

  await progress('Shaping the island…');
  try {
    const root = new THREE.Group();
    root.name = 'terrain';
    scene.add(root);
    ctxShared.terrain = buildTerrain({ layout, kit, root });
    moduleRoots.terrain = root;
  } catch (e) { fail('terrain', e); }

  for (const name of MODULES) {
    if (!enabled(name)) continue;
    await progress(`Building ${name}…`);
    const root = new THREE.Group();
    root.name = name;
    scene.add(root);
    const started = performance.now();
    try {
      const mod = await import(`./modules/${name}/index.js`);
      await mod.default(contextFor(name, root));
      moduleRoots[name] = root;
      console.log(`[${name}] built in ${Math.round(performance.now() - started)} ms`);
    } catch (e) {
      fail(name, e);
      scene.remove(root);
      footprints.removeOwner(name);
      spots.removeOwner(name);
      updaters = updaters.filter((u) => u.name !== name);
    }
  }

  // shared materials are vertex coloured: give any mesh without colours a white attribute
  scene.traverse((o) => {
    const g = o.geometry;
    if (!o.isMesh || !g || g.attributes.color || !g.attributes.position) return;
    if (![].concat(o.material).some((m) => m && m.vertexColors)) return;
    g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 3).fill(1), 3));
  });

  function moduleStats() {
    const out = {};
    for (const [name, root] of Object.entries(moduleRoots)) {
      const s = { draws: 0, triangles: 0, lights: 0 };
      root.traverse((o) => {
        if (o.isLight) s.lights++;
        if (!(o.isMesh || o.isPoints || o.isLine || o.isSprite) || !o.geometry) return;
        const g = o.geometry, n = g.index ? g.index.count : g.attributes.position?.count || 0;
        const times = o.isInstancedMesh ? o.count : g.isInstancedBufferGeometry ? (Number.isFinite(g.instanceCount) ? g.instanceCount : 1) : 1;
        s.draws++;
        if (o.isMesh) s.triangles += (n / 3) * times;
      });
      s.triangles = Math.round(s.triangles);
      out[name] = s;
    }
    return out;
  }

  // ---------- camera, frame, size ----------
  const controls = createControls(camera, canvas, layout);
  const viewName = params.get('view') || 'hero';
  controls.setView(VIEWS[viewName] || VIEWS.hero);
  if (params.get('cam')) {
    const c = params.get('cam').split(',').map(Number);
    if (c.length === 6 && c.every(Number.isFinite)) controls.setView({ pos: c.slice(0, 3), target: c.slice(3), fov: camera.fov });
  }
  if (params.get('fov')) { camera.fov = Number(params.get('fov')); camera.updateProjectionMatrix(); }

  let size = [0, 0];
  let tour = null; // the film maker's flight, live page only
  const pixelRatio = () => (capture ? Number(params.get('ss') || 1) : renderScale * (quality === 'medium' ? Math.min(devicePixelRatio, 1) : quality === 'ultra' ? Math.min(devicePixelRatio, 2) : Math.min(devicePixelRatio, 1.35)));
  function setSize(w, h) {
    const ratio = pixelRatio();
    const W = Math.round(w * ratio), H = Math.round(h * ratio);
    renderer.setSize(W, H, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    look?.setSize(W, H);
    size = [w, h];
  }
  const lodFactor = () => (quality === 'ultra' ? 4 : quality === 'medium' ? 0.7 : capture ? 1.8 : 1);
  function setQuality(q) {
    quality = q;
    look?.setQuality(q);
    kit.lod.setFactor(lodFactor());
    setSize(innerWidth, innerHeight);
  }
  setQuality(quality);
  addEventListener('resize', () => (tour?.active ? tour.fit() : setSize(innerWidth, innerHeight)));

  function frame(t) {
    uniforms.uTime.value = t;
    camera.updateMatrixWorld();
    for (const u of updaters) {
      if (u.dead) continue;
      try { u.fn(t, camera); } catch (e) { u.dead = true; fail(`${u.name} update`, e); }
    }
    kit.lod.update(camera);
    renderer.info.reset();
    if (look) look.render(camera, t);
    else renderer.render(scene, camera);
  }
  const stats = () => ({ calls: renderer.info.render.calls, triangles: renderer.info.render.triangles, programs: renderer.info.programs?.length, geometries: renderer.info.memory.geometries, textures: renderer.info.memory.textures });

  // ---------- capture hooks ----------
  const pixel = new Uint8Array(4);
  const sync = () => { renderer.setRenderTarget(null); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel); };
  /** Set camera and time, render exactly one finished frame. opts: {view, cam:[x,y,z,tx,ty,tz], fov, t, width, height}. */
  window.__render = (opts = {}) => {
    if (opts.width && (opts.width !== size[0] || opts.height !== size[1])) setSize(opts.width, opts.height);
    const view = opts.cam ? { pos: opts.cam.slice(0, 3), target: opts.cam.slice(3, 6), fov: opts.fov || 45 } : VIEWS[opts.view];
    if (opts.view && !view) throw new Error(`unknown view "${opts.view}"`);
    if (view) controls.setView(view);
    if (opts.fov) { camera.fov = opts.fov; camera.updateProjectionMatrix(); }
    if (opts.t !== undefined) clock.t = opts.t;
    frame(clock.t);
    return stats();
  };
  /** __render then return the picture at the requested size (supersampled frames are scaled down): {url, stats}. */
  let scaled = null;
  window.__frame = (opts = {}) => {
    const s = window.__render(opts);
    let source = canvas;
    if (canvas.width !== size[0] || canvas.height !== size[1]) {
      scaled ??= document.createElement('canvas');
      scaled.width = size[0];
      scaled.height = size[1];
      const g = scaled.getContext('2d');
      g.imageSmoothingQuality = 'high';
      g.drawImage(canvas, 0, 0, size[0], size[1]);
      source = scaled;
    }
    return { url: source.toDataURL(opts.type || 'image/png', opts.q ?? 0.95), stats: s };
  };
  window.__bench = (n = 20) => {
    frame(clock.t); sync();
    const start = performance.now();
    for (let i = 0; i < n; i++) frame(clock.t + i / 30);
    sync();
    const ms = (performance.now() - start) / n;
    frame(clock.t);
    return ms;
  };
  window.__views = Object.keys(VIEWS);
  const viewLabels = Object.fromEntries(Object.entries(VIEWS).map(([name, v]) => [name, v.label]));
  window.__world = { scene, camera, renderer, kit, layout, spots, footprints, look, controls, clock, moduleStats, moduleRoots, viewLabels };

  await progress('Compiling shaders…');
  try { await document.fonts.ready; } catch { /* fonts are optional */ }
  if (!capture) {
    // compile the scene's shaders side by side where the driver can (Windows compiles them slowly one by one)
    const warm = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType });
    renderer.setRenderTarget(warm);
    try { await renderer.compileAsync(scene, camera); } catch (e) { console.warn('[compile]', e); }
    renderer.setRenderTarget(null);
    warm.dispose();
    // draw each viewpoint once behind the loading screen, so the first visit does not stutter while shaders compile
    const start = { pos: camera.position.toArray(), target: controls.orbit.target.toArray(), fov: camera.fov };
    for (const view of Object.values(VIEWS)) {
      if (!view.label) continue;
      controls.setView(view);
      frame(clock.t);
      sync();
      await new Promise((resolve) => setTimeout(resolve, 0));
    }
    controls.setView(start);
  }
  frame(clock.t);
  sync();
  window.__ready = true;
  document.getElementById('loading').classList.add('done');
  console.log(`ready: ${Object.keys(moduleRoots).join(', ')}; spots ${JSON.stringify(spots.counts())}; errors ${errors.length}`);

  if (capture) {
    document.getElementById('loading').remove();
    return;
  }
  // Until someone picks a quality: if frames run long, render fewer pixels (two steps), then also drop to medium.
  let tune = ['medium', 'high', 'ultra'].includes(asked) ? null : { rest: 2, times: [], total: 0 };
  const choose = (q) => { tune = null; renderScale = 1; storage(q); setQuality(q); };
  const panel = params.get('ui') !== '0' ? createUI({ views: VIEWS, controls, clock, quality, setQuality: choose }) : null;
  function autoTune(seconds) {
    if (!tune || document.hidden || seconds > 0.5) return;
    if (tune.rest > 0) { tune.rest -= seconds; return; }
    tune.times.push(seconds);
    tune.total += seconds;
    if (tune.total < 2.5) return;
    const typical = tune.times.sort((a, b) => a - b)[tune.times.length >> 1];
    if (typical < 0.024) { tune = null; return; } // better than 40 frames a second: leave it
    const pixels = renderer.domElement.width * renderer.domElement.height;
    if (renderScale > 0.75 && pixels > 1.5e6) { renderScale *= 0.85; setSize(innerWidth, innerHeight); }
    else if (quality === 'high') {
      setQuality('medium');
      const select = panel?.querySelector('select');
      if (select) select.value = 'medium';
    } else { tune = null; return; }
    tune.rest = 1; tune.times = []; tune.total = 0;
  }
  // the film maker's additions: the crane formations in the open world, and the film as a tour
  if (params.get('ui') !== '0') {
    try {
      const { createTour } = await import('./film/tour.js');
      tour = createTour({ world: window.__world, resize: setSize, restore: () => { kit.lod.setFactor(lodFactor()); setSize(innerWidth, innerHeight); } });
      window.__tour = tour;
    } catch (e) { fail('tour', e); }
  }
  let last = performance.now();
  renderer.setAnimationLoop((now) => {
    const dt = Math.min(0.1, Math.max(0, (now - last) / 1000));
    if (!tour?.active) autoTune((now - last) / 1000);
    last = now;
    if (!tour?.step(now)) {
      if (clock.playing) clock.t += dt;
      controls.update(dt);
      tour?.ambient(clock.t);
    }
    frame(clock.t);
  });
}

boot().catch((e) => {
  fail('boot', e);
  window.__bootFailed = String((e && e.stack) || e);
  const noGl = /webgl|context/i.test(String(e && e.message));
  window.__fail?.(noGl
    ? 'This browser could not start 3D graphics (WebGL 2). Turn on hardware acceleration in its settings, or try another browser.'
    : `The island could not be built: ${e.message || e}`);
});
