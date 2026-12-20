// The film: the real race, staged shot by shot and drawn frame by frame. Put into the running game by tools/film.mjs.
// Every shot starts a fresh race, places the cars, and tries many starting points until what should happen happens on the beat.
const g = window.__g, { THREE, S, camera, renderer, scene, sound } = g, V = (x, y, z) => new THREE.Vector3(x, y, z), clamp = (x, a, b) => Math.max(a, Math.min(b, x)), mix = (a, b, k) => a + (b - a) * k, ease = (x) => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
const BEAT = 0.375, FPS = 60; let now = null, scaleNow = 1; Object.defineProperty(S, 'scale', { get: () => scaleNow, set() {} }); // the film decides how fast time runs
S.slowOn = false; let sun; scene.traverse((o) => { if (o.isDirectionalLight) sun = o; });
const tag = () => S.race.track.tagS, fr = S.race.track.mk(), P = (s, d = 0, h = 0) => { const f = S.race.track.frame(s, fr); return f.p.clone().addScaledVector(f.r, d).addScaledVector(f.u, h); };
const pos = (i) => S.race.cars[i].pos.clone();

/** A fresh race, already under way, with the cars where the shot wants them. list: [car, s, d, v, extra] */
function stage(r, list, { lap = 1, t = 200, fearless = true } = {}) {
  r.phase = 'race'; r.clock = 30; r.t = t; r.fell = lap >= 2 ? 0 : -1;
  for (const c of r.cars) { c.mode = 'ground'; c.lap = lap; c.laps = lap; c.s = r.track.wrap(list[0][1] - 260 - c.id * 9); c.v = 0; c.d = 0; c.safe = c.fresh = c.spin = c.boost = c.nitro = 0; c.item = null; c.itemAge = -99; c.grab = false; c.grabT = 1e9; c.lane = 0; c.laneT = 9; c.parked = true; if (fearless) c.nerve = { shark: 0, cat: 0, vac: 0, ball: 0, pail: 0 }; }
  for (const [i, s, d, v, more] of list) { const c = r.cars[i]; Object.assign(c, { s: r.track.wrap(s), d, v, lane: d, parked: false }, more); }
  for (const c of r.cars) { if (c.parked) c.stop = 1; r._pose(c, 0); }
  r.boxes.forEach((b) => (b.off = 0)); r._rank(); r._sh = r.shark().st; r._ct = r.cat().st; r._pt = r.pail().st; r._down = r.books();
}
const noBoxes = () => S.race.boxes.forEach((b) => (b.off = 99));
const beatOf = { shark: (r, st, lead) => { for (let i = 0; i < 4000; i++, r.t += 0.005) if (r.shark(r.t + lead).st === st && r.shark(r.t + lead - 0.006).st !== st) return; }, cat: (r, st, lead) => { for (let i = 0; i < 4000; i++, r.t += 0.005) if (r.cat(r.t + lead).st === st && r.cat(r.t + lead - 0.006).st !== st) return; }, pail: (r, st, lead, side) => { for (let i = 0; i < 8000; i++, r.t += 0.005) if (r.pail(r.t + lead).st === st && r.pail(r.t + lead - 0.006).st !== st && (!side || r.pail(r.t + lead).side === side)) return; } };

// beats: how long. hit: what must happen, to whom, at which second of the shot. tries: how many starting points to try
export const SHOTS = {
  charge: { beats: 4, s: 74, setup(r) { stage(r, [[0, 50, 0.7, 44, { nitro: 3 }], [1, 55, -2.5, 43], [2, 57, 2.6, 42], [3, 47, 3.0, 44], [4, 61, -1.5, 41], [5, 45, -2.9, 44]]); noBoxes(); }, cam(t) { const s = 73 + 33 * t; return { at: P(s, 0.75, 0.75), look: P(s - 14, 0.1, 1.0), fov: 42, roll: 0.03 }; }, focus: () => pos(0) },
  gap: { beats: 6, s: 150, scale: () => 0.42, setup(r) { stage(r, [[0, 133, 0.6, 52, { boost: 1.2 }], [1, 137, -2.4, 52, { boost: 1.2 }], [2, 127, 2.6, 52, { boost: 1.2 }], [3, 121, -1.4, 52, { boost: 1.2 }], [4, 141, 2.2, 51, { boost: 1.2 }], [5, 116, 0.6, 52, { boost: 1.2 }]]); }, cam(t) { const k = ease(t / 2.25), c = mixV(pos(4), pos(2), 0.5); return { at: P(141, 0, 0).add(V(10 + 16 * k, -3.4 - 2.2 * k, 13 - 4 * k)), look: c.add(V(1, 0.3, 0)), fov: 46, roll: -0.04 }; }, focus: () => pos(0) },
  loop: { beats: 4, s: 480, setup(r) { stage(r, [[0, 440, 0.6, 56, { boost: 1.2 }], [1, 449, -1.8, 56, { boost: 1.2 }], [2, 458, 1.8, 56, { boost: 1.2 }], [5, 431, -1, 56, { boost: 1.2 }], [3, 466, -0.4, 55, { boost: 1 }]]); }, cam(t) { const a = P(424), b = P(514), m = a.clone().add(b).multiplyScalar(0.5), f = S.race.track.frame(514, fr), side = f.r.clone(), t0 = f.t.clone(); return { at: m.clone().addScaledVector(side, 12 - 2 * t).addScaledVector(t0, 24 - 3 * t).add(V(0, 1.8, 0)), look: m.clone().addScaledVector(t0, 3).add(V(0, 7.8, 0)), fov: 54, roll: 0.05 }; }, focus: () => pos(0) },
  ball: { beats: 4, s: 270, hit: ['wreck', 'ball', 4, 0.75], tries: 120, scale: (t) => (t < 0.74 ? 1 : mix(0.3, 0.75, ease((t - 0.74) / 0.8))), setup(r, k) { stage(r, [[4, 238, 0.3, 43], [0, 228, -2.4, 44], [1, 231, 2.5, 43]], { t: 200 + k * 0.02 }); }, cam(t) { return { at: P(280.5 - 2.5 * t, -2.4, 1.1), look: P(268, 0.6, 2.4), fov: 60, roll: -0.04 }; }, focus: () => pos(4) },
  shark: { beats: 4, s: 566, hit: ['chomp', null, 3, 0.75], tries: 120, scale: (t) => (t < 0.74 ? 1 : mix(0.35, 1, ease((t - 0.74) / 0.6))), setup(r, k) { stage(r, [[0, 551, 1.6, 44], [3, 537, 0.2, 43], [2, 518, 1.8, 43]]); beatOf.shark(r, 'shut', 0.75 - 0.2 + k * 0.004); }, cam(t) { return { at: P(552 + 3 * t, -6.2, 2.0), look: P(571, 0.2, 3.6), fov: 50, roll: -0.04 }; }, focus: () => P(568, 0, 2) },
  vac: { beats: 4, s: 735, hit: ['wreck', 'vac', 2, 0.75], tries: 160, scale: (t) => (t < 0.74 ? 1 : mix(0.3, 0.8, ease((t - 0.74) / 0.8))), setup(r, k) { stage(r, [[2, 703, 0.4, 43], [0, 690, -2.6, 44], [5, 684, 2.0, 43]], { t: 200 + k * 0.045 }); }, cam(t) { return { at: P(747.5 - 2 * t, -4.6, 1.7), look: P(734, 0.8, 2.0), fov: 60, roll: 0.04 }; }, focus: () => pos(2) },
  rocket: { beats: 4, s: 868, hit: ['spin', 'rocket', 1, 0.75], tries: 80, scale: (t) => (t < 0.74 ? 1 : mix(0.3, 0.8, ease((t - 0.74) / 0.6))), setup(r, k) { stage(r, [[0, 830, 0.8, 44], [1, 848 + k * 0.2, -0.8, 43], [3, 822, -2.2, 43], [5, 826, 2.8, 43]]); noBoxes(); r.cars[0].item = 'rocket'; r.cars[0].itemAge = 0; }, on(t, r, did) { if (t >= 0.12 && !did.fired) { did.fired = true; r.cars[0].use = true; } }, cam(t) { const c = S.race.cars[1]; now.v ??= 0; return { at: P(c.s + 8.5, c.d * 0.4 + 2.2, 1.5), look: P(c.s - 5, 0, 1.0), fov: 52, roll: 0.03 }; }, focus: () => pos(1) },
  pail: { beats: 4, s: 933, hit: ['wreck', 'pail', null, 0.75], tries: 120, scale: (t) => (t < 0.74 ? 1 : mix(0.3, 0.8, ease((t - 0.74) / 0.8))), setup(r, k) { stage(r, [[1, 904, -1.4, 42], [3, 896, -2.6, 42], [4, 893, -0.2, 42], [0, 887, 2.6, 44]]); beatOf.pail(r, 'pour', 0.05 + k * 0.004, -1); }, cam(t) { return { at: P(944 - 2 * t, 1.6, 0.85), look: P(932, -1.9, 2.5), fov: 64, roll: -0.03 }; }, focus: () => P(936, -1, 0.6) },
  cat: { beats: 4, s: 1115, hit: ['swat', null, 0, 0.75], tries: 120, scale: (t) => (t < 0.74 ? 1 : mix(0.3, 0.8, ease((t - 0.74) / 0.6))), setup(r, k) { stage(r, [[0, 1084, 0.4, 43], [5, 1070, 2.2, 43], [2, 1062, -1, 43]]); beatOf.cat(r, 'swipe', 0.75 - 0.3 + k * 0.004); }, cam(t) { return { at: P(1128 - 2 * t, 7.8, 3.9), look: P(1114, -3.6, 4.3), fov: 60 }; }, focus: () => P(1115, -5, 4) },
  books: { beats: 3, s: 45, hit: ['thud', null, null, 0.75], tries: 1, setup(r) { stage(r, [[0, -4, 1.6, 43], [1, 14, -0.8, 43], [4, 27, 1.2, 42]], { lap: 2 }); noBoxes(); r.fell = r.t - 0.05; }, cam(t) { return { at: P(59 + t, 3.4, 1.5), look: P(42, -2.4, 4.6 - 3.0 * ease(t / 0.75)), fov: 62, roll: 0.04 }; }, focus: () => P(46, 0, 1) },
  hop: { beats: 3, s: 60, scale: () => 0.52, setup(r) { stage(r, [[0, 48, -0.4, 48, { nitro: 2 }], [3, 39, 2.2, 45], [2, 36, -2.6, 45], [1, 32, 0.8, 45]], { lap: 2 }); noBoxes(); r.fell = r.t - 5; }, cam(t) { return { at: P(66 + 5 * t, 1.8, 0.8), look: pos(0).add(V(0, 0.2, 0)), fov: 50, roll: 0.05 }; }, focus: () => pos(0) },
  end: { beats: 28 / 3, s: 700, scale: () => 0.6, setup(r) { stage(r, [[0, 560, 0.4, 44], [1, 640, -2.2, 43], [2, 780, 2.2, 43], [3, 860, -0.8, 43], [4, 930, 1.6, 43], [5, 340, -2, 43]]); }, cam(t) { return { at: V(-104 + 5 * t, 62 - 1.2 * t, 84 - 2 * t), look: V(22, 4, -14), fov: 62 }; }, focus: () => V(10, 0, 0) },
};
const mixV = (a, b, k) => a.clone().lerp(b, k);
const SUB = () => window.__sub || 8;

function begin(shot, k) { g.begin(); g.S.race.cars.forEach((c) => (c.grab = false)); shot.setup(S.race, k); S.race.events.length = 0; }
function times(shot) { const n = Math.round(shot.beats * BEAT * FPS), out = []; for (let i = 0; i < n; i++) out.push(i / FPS); return out; }
/** Try starting points without drawing; keep the one whose hit lands closest to the moment asked for. */
function cast(name) {
  const shot = SHOTS[name]; if (!shot.hit) { shot.k = 0; return `${name}: no hit to time`; } const [type, why, who, when] = shot.hit; let best = null; const keep = scaleNow;
  for (let k = 0; k < shot.tries; k++) {
    begin(shot, k); const r = S.race, did = {}, dt = 1 / FPS / SUB(); let at = null, extra = 0;
    for (const t0 of times(shot)) for (let j = 0; j < SUB(); j++) { const t = t0 + j * dt; shot.on?.(t, r, did); r.step(dt * (shot.scale ? shot.scale(t) : 1), {}); for (const e of r.events) { if (e.type === type && (!why || e.why === why) && (who === null || e.c === who)) { if (at === null) at = t; } else if (/wreck|spin/.test(e.type) && t < when) extra++; } r.events.length = 0; }
    if (at !== null) { const miss = Math.abs(at - when) + extra * 0.2; if (!best || miss < best.miss) best = { k, at, miss, extra }; }
  }
  scaleNow = keep; shot.k = best ? best.k : 0; return best ? `${name}: start ${best.k}, ${type} at ${best.at.toFixed(3)} s (asked ${when})${best.extra ? `, ${best.extra} earlier upsets` : ''}` : `${name}: NEVER HAPPENS`;
}
const up = V(0, 1, 0), q1 = new THREE.Quaternion(), SH = 44, SUN = sun.position.clone().sub(sun.target.position).normalize();
function aimAt(t) { const c = now.cam(t, S.race); camera.up.copy(c.up || up); camera.position.copy(c.at); camera.lookAt(c.look); if (c.roll) camera.quaternion.multiply(q1.setFromAxisAngle(V(0, 0, 1), c.roll)); camera.fov = c.fov; camera.updateProjectionMatrix(); camera.updateMatrixWorld(); }
const hear = sound.update.bind(sound); let tNow = 0; sound.update = (...a) => { if (now) aimAt(tNow); hear(...a); }; // the game aims its own camera first; ours goes on top before anything is heard or drawn

/** Get a shot ready: staged, lit, exposed. */
function ready(name) {
  now = null; const shot = SHOTS[name]; begin(shot, shot.k ?? 0); S.cs = shot.s; scaleNow = 0; now = shot; tNow = 0; shot.did = {}; const t = S.race.t; for (let i = 0; i < 40; i++) g.advance(0.1); S.race.t = t; S.shake = 0; S.msg = 0;
}
/** One sub-frame of time, and the camera, light and focus that go with it. */
function tick(t, dt) { tNow = t; now.on?.(t, S.race, now.did); scaleNow = now.scale ? now.scale(t) : 1; g.advance(dt); const f = S.focus = now.focus(t, S.race), tex = (2 * SH) / 2048, q = f.clone(); for (const k of ['x', 'y', 'z']) q[k] = Math.round(q[k] / tex) * tex; sun.target.position.copy(q); sun.position.copy(q).addScaledVector(SUN, 170); }

// ---- motion blur: a frame is the average, in light, of the pictures taken while the shutter is open
const size = () => renderer.getDrawingBufferSize(new THREE.Vector2()); let grab, sum, quad, qcam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
function lens() { const s = size(); grab = new THREE.FramebufferTexture(s.x, s.y); grab.minFilter = grab.magFilter = THREE.NearestFilter; sum = new THREE.WebGLRenderTarget(s.x, s.y, { type: THREE.FloatType, depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
  const mat = (frag, add) => new THREE.ShaderMaterial({ uniforms: { t: { value: null }, k: { value: 1 } }, vertexShader: 'varying vec2 u; void main(){ u=uv; gl_Position=vec4(position.xy,0.,1.); }', fragmentShader: `varying vec2 u; uniform sampler2D t; uniform float k; void main(){ ${frag} }`, depthTest: false, depthWrite: false, transparent: add, blending: add ? THREE.CustomBlending : THREE.NoBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor });
  const geo = new THREE.PlaneGeometry(2, 2); quad = { add: new THREE.Mesh(geo, mat('gl_FragColor=vec4(pow(texture2D(t,u).rgb,vec3(2.2))*k,1.);', true)), out: new THREE.Mesh(geo, mat('gl_FragColor=vec4(pow(texture2D(t,u).rgb,vec3(1./2.2)),1.);', false)) }; }
function take(n, i) { renderer.copyFramebufferToTexture(grab); const auto = renderer.autoClear, t = renderer.getRenderTarget(); renderer.autoClear = false; renderer.setRenderTarget(sum); if (!i) { renderer.setClearColor(0, 0); renderer.clear(); } quad.add.material.uniforms.t.value = grab; quad.add.material.uniforms.k.value = 1 / n; renderer.render(quad.add, qcam); renderer.setRenderTarget(t); renderer.autoClear = auto; }
function develop() { renderer.setRenderTarget(null); quad.out.material.uniforms.t.value = sum.texture; renderer.render(quad.out, qcam); const s = size(), gl = renderer.getContext(), b = new Uint8Array(s.x * s.y * 4); gl.readPixels(0, 0, s.x, s.y, gl.RGBA, gl.UNSIGNED_BYTE, b); return b; }

const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
/** Draw a shot. every > 1 draws only some frames, for a contact sheet. */
async function shoot(name, port, { every = 1, shutter = 0.5 } = {}) {
  if (!grab) lens(); ready(name); const n = SUB(), dt = 1 / FPS / n, open = Math.max(1, Math.round(n * shutter)); let sent = 0; const list = times(now);
  for (let i = 0; i < list.length; i++) { const draw = i % every === 0; for (let j = 0; j < n; j++) { tick(list[i] + j * dt, dt); if (draw && j < open) { const z = size(); camera.setViewOffset(z.x, z.y, halton(j + 1, 2) - 0.5, halton(j + 1, 3) - 0.5, z.x, z.y); g.draw(); camera.clearViewOffset(); take(open, j); } } if (draw) { const b = develop(); const a = await fetch(`http://localhost:${port}/${name}`, { method: 'POST', body: b }); if (!a.ok) throw new Error('lost a frame'); sent++; } }
  now = null; return `${name}: ${sent} frames`;
}

/** The game's own sound for the whole film, made faster than real time but in step with the picture. gaps: [name, start second] */
async function tape(order) {
  const info = await (await fetch('./assets/sfx/sfx.json')).json(), rate = 48000, total = order.reduce((a, n) => a + SHOTS[n].beats * BEAT, 0), off = new OfflineAudioContext(2, Math.ceil((total + 1.5) * rate), rate), out = off.createGain(), bufs = {};
  if (!sound.ctx) sound.wake(); await sound.ready; for (const [n, i] of Object.entries(info)) bufs[n] = await Promise.all(i.files.map(async (f) => off.decodeAudioData(await (await fetch('./assets/sfx/' + f)).arrayBuffer()))); out.connect(off.destination);
  const kit = new sound.kit.constructor(off, out, { info, bufs }), n = SUB(), dt = 1 / FPS / n, plan = []; let t = 0; for (const name of order) { for (const x of times(SHOTS[name])) plan.push([name, x, t + x]); t += SHOTS[name].beats * BEAT; }
  sound.kit = kit; sound.set(true); g.music.set(false); const log = [], was = kit.hit.bind(kit); kit.hit = (a, gain, ...b) => { if (off.currentTime > 0 || plan.going) log.push([+off.currentTime.toFixed(3), a, +gain.toFixed(2)]); was(a, gain, ...b); };
  let last = null; const work = ([name, x]) => { if (name !== last) { const h = kit.hit; kit.hit = () => {}; ready(name); kit.hit = h; last = name; } for (let j = 0; j < n; j++) tick(x + j * dt, dt); };
  work(plan[0]); plan.going = true; for (const p of plan.slice(1)) off.suspend(Math.ceil((p[2] * rate) / 128) * 128 / rate).then(() => { work(p); off.resume(); });
  off.suspend(Math.ceil((total * rate) / 128) * 128 / rate).then(() => { for (const l of Object.values(kit.loops)) l.gain.gain.setTargetAtTime(0, off.currentTime, 0.15); off.resume(); });
  const b = await off.startRendering(), L = b.getChannelData(0), R = b.getChannelData(1), o = new Float32Array(L.length * 2); for (let i = 0; i < L.length; i++) { o[i * 2] = L[i]; o[i * 2 + 1] = R[i]; } now = null; return { pcm: o, log };
}
window.__film = { SHOTS, cast, shoot, tape, BEAT }; g.manual = true;
