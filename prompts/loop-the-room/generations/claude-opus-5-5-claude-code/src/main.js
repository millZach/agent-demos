// PROTOTYPE. Draws the race, reads the controls, runs the camera and the screen text.
// ?cam=A|B|C picks a camera, ?auto=1 lets the computer drive you, ?seed=n repeats a race.
import * as THREE from 'three';
import { loadRoom, SUN_WAY, SUN_COLOUR, SUN_POWER } from './room.js';
import { Race, NAMES } from './sim.js';
import { hazards, moveWorld, boxSticker } from './world.js';
import { stunts, moveStunts } from './stunts.js';
import { makeCar, wheelMesh, underShadow, SWATCH } from './models.js';
import { loadToys, geo, toyMat, marbleMat, glowAt } from './toys.js';
import { buildPost } from './post.js';
import { Sound } from './sound.js';
import { Music } from './music.js';

const $ = (id) => document.getElementById(id), q = new URLSearchParams(location.search), clamp = (x, a, b) => Math.max(a, Math.min(b, x)), mix = (a, b, k) => a + (b - a) * k;
const touch = matchMedia('(pointer: coarse)').matches || q.has('touch');
const CAMS = { A: { name: 'Chase', dist: 10.5, high: 4.3, ahead: 9, fov: 60 }, B: { name: 'Commercial', dist: 6.2, high: 1.7, ahead: 10, fov: 74 }, C: { name: 'High', dist: 17, high: 10, ahead: 10, fov: 52 } };

const renderer = new THREE.WebGLRenderer({ canvas: $('view'), antialias: false, powerPreference: 'high-performance' });
renderer.toneMapping = THREE.AgXToneMapping; renderer.toneMappingExposure = 2.3; renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(60, 1, 0.2, 700); scene.background = new THREE.Color('#bcd8ff').multiplyScalar(3);
const [room] = await Promise.all([loadRoom(renderer, scene, { phone: touch }), loadToys({ phone: touch })]);
const sun = new THREE.DirectionalLight(SUN_COLOUR, SUN_POWER), SUN = SUN_WAY, SH = 44; sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.12;
Object.assign(sun.shadow.camera, { left: -SH, right: SH, top: SH, bottom: -SH, near: 10, far: 330 }); scene.add(sun, sun.target);

const S = { mode: 'menu', cam: CAMS[q.get('cam')] ? q.get('cam') : 'A', slowOn: true, auto: touch, slow: 0, slowWait: 0, scale: 1, shake: 0, dip: 0, race: null, msg: 0, dpr: Math.min(devicePixelRatio || 1, touch ? 1.75 : 2), paused: false, endT: 0, snap: true };
const first = new Race({ seed: 3, autopilot: true }), world = hazards(first.track, first), extra = stunts(first.track, first); scene.add(world, extra);
const sound = new Sound(), music = new Music(sound), from = (o) => new THREE.Vector3().setFromMatrixPosition(o.matrix), spots = { boosters: world.userData.boosters.map(from), shark: from(world.userData.shark), cat: world.userData.cat.position.clone().setY(world.userData.cat.position.y + 14), vac: extra.userData.vac.body.position, ball: extra.userData.ball.p, pail: extra.userData.pail.hang.getWorldPosition(new THREE.Vector3()), books: extra.userData.books[0].b };

// ---- things that move
const cars = NAMES.map((_, i) => { const c = makeCar(i); scene.add(c); return { g: c, body: c.children[0], roll: 0, blink: 0, spin: 0, squash: 0 }; }), wheels = wheelMesh(cars.length * 4); scene.add(wheels);
const inst = (geo, mat, n) => { const m = new THREE.InstancedMesh(geo, mat, n); m.frustumCulled = false; m.castShadow = true; scene.add(m); return m; };
const plastic = toyMat(), boxes = inst(geo('pickup'), plastic, first.boxes.length), under = underShadow(cars.length); scene.add(under);
const marks = inst(...boxSticker(), first.boxes.length); marks.instanceMatrix = boxes.instanceMatrix; marks.castShadow = false; // stuck to the boxes, so they move as one
const marbles = inst(new THREE.SphereGeometry(0.42, 28, 20), marbleMat(), 64), MC = ['#19c2d8', '#e4312b', '#3fbf1f', '#ffd21a', '#b44be0', '#ffffff'].map((c) => new THREE.Color(c)); marbles.setColorAt(0, MC[0]);
const rockets = inst(geo('rocket'), plastic, 10), rings = []; for (let i = 0; i < 4; i++) { const r = new THREE.Mesh(new THREE.RingGeometry(0.82, 1, 48).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#f4fbff', transparent: true, depthWrite: false, side: THREE.DoubleSide })); r.visible = false; r.userData.t = 1; scene.add(r); rings.push(r); }

// soft round specks for smoke, sparks and flame
const PN = 600, pp = { pos: new Float32Array(PN * 3), col: new Float32Array(PN * 4), size: new Float32Array(PN), v: new Float32Array(PN * 3), life: new Float32Array(PN), max: new Float32Array(PN), grow: new Float32Array(PN), g: new Float32Array(PN), at: 0 };
const pgeo = new THREE.BufferGeometry(); pgeo.setAttribute('position', new THREE.BufferAttribute(pp.pos, 3)); pgeo.setAttribute('col', new THREE.BufferAttribute(pp.col, 4)); pgeo.setAttribute('size', new THREE.BufferAttribute(pp.size, 1));
const pmat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { k: { value: 1 } }, vertexShader: 'attribute vec4 col; attribute float size; varying vec4 c; uniform float k; void main(){ c=col; vec4 m=modelViewMatrix*vec4(position,1.); gl_Position=projectionMatrix*m; gl_PointSize=size*k/max(.1,-m.z); }', fragmentShader: 'varying vec4 c; void main(){ float r=length(gl_PointCoord-.5)*2.; float a=smoothstep(1.,.2,r)*c.a; if(a<.01) discard; gl_FragColor=vec4(c.rgb,a); }' });
const specks = new THREE.Points(pgeo, pmat); specks.frustumCulled = false; scene.add(specks); const tc = new THREE.Color();
function puff(p, n, { col = '#ffffff', a = 0.5, size = 0.8, v = 4, up = 2, life = 0.6, grow = 1.5, g = 0, dir = null, hot = 0 } = {}) {
  tc.set(col).multiplyScalar(hot || 0.30 * clamp(eye.g, 0.25, 1.6)); // dust is as bright as the place it is in, fire is brighter
  for (let i = 0; i < n; i++) {
    const k = (pp.at = (pp.at + 1) % PN), r = () => (Math.random() - 0.5) * 2;
    pp.pos.set([p.x + r() * 0.2, p.y + r() * 0.2, p.z + r() * 0.2], k * 3); pp.v.set([r() * v + (dir ? dir.x : 0), r() * v * 0.5 + up + (dir ? dir.y : 0), r() * v + (dir ? dir.z : 0)], k * 3);
    pp.col.set([tc.r, tc.g, tc.b, a], k * 4); pp.size[k] = size * (0.6 + Math.random() * 0.8); pp.life[k] = pp.max[k] = life * (0.6 + Math.random() * 0.7); pp.grow[k] = grow; pp.g[k] = g;
  }
}
function stepSpecks(dt) {
  for (let k = 0; k < PN; k++) { if (pp.life[k] <= 0) { pp.col[k * 4 + 3] = 0; continue; } const f0 = pp.life[k] / pp.max[k]; pp.life[k] -= dt; const f1 = Math.max(0, pp.life[k] / pp.max[k]); pp.v[k * 3 + 1] -= pp.g[k] * dt; for (let a = 0; a < 3; a++) pp.pos[k * 3 + a] += pp.v[k * 3 + a] * dt; pp.col[k * 4 + 3] *= f1 / f0; pp.size[k] += pp.grow[k] * dt; }
  pgeo.attributes.position.needsUpdate = pgeo.attributes.col.needsUpdate = pgeo.attributes.size.needsUpdate = true;
}

// ---- controls
const keys = {}, input = { steer: 0, gas: 0, brake: 0, use: false }, pads = { steer: null, x0: 0, dx: 0, brake: false };
addEventListener('keydown', (e) => {
  if (!window.__ready) return;
  if (e.repeat) return; keys[e.code] = true;
  if (e.code === 'Space') { e.preventDefault(); if (S.mode === 'menu') begin(); else if (S.mode === 'done') begin(); else input.use = true; }
  if (e.code === 'Enter' && S.mode !== 'race') begin(); if (e.code === 'KeyC') nextCam(); if (e.code === 'KeyM') mute(); if (e.code === 'KeyR' && S.mode !== 'menu') begin(); if (e.code === 'KeyP' || e.code === 'Escape') pause();
  if (/^Arrow/.test(e.code)) e.preventDefault();
});
addEventListener('keyup', (e) => { keys[e.code] = false; }); addEventListener('blur', () => { for (const k in keys) keys[k] = false; });
const zone = $('steer');
zone.addEventListener('pointerdown', (e) => { if (pads.steer !== null) return; pads.steer = e.pointerId; pads.x0 = e.clientX; pads.dx = 0; zone.setPointerCapture(e.pointerId); knob(e.clientX, e.clientY, 0, true); });
zone.addEventListener('pointermove', (e) => { if (e.pointerId !== pads.steer) return; const R = 56; let dx = e.clientX - pads.x0; if (Math.abs(dx) > R) { pads.x0 += dx - Math.sign(dx) * R; dx = Math.sign(dx) * R; } pads.dx = dx / R; knob(pads.x0, null, dx, true); });
for (const t of ['pointerup', 'pointercancel']) zone.addEventListener(t, (e) => { if (e.pointerId === pads.steer) { pads.steer = null; pads.dx = 0; knob(0, 0, 0, false); } });
function knob(x, y, dx, on) { const k = $('knob'); k.style.opacity = on ? 1 : 0; if (on) { k.style.left = x + 'px'; if (y !== null) k.style.top = y + 'px'; k.firstElementChild.style.transform = `translateX(${dx}px)`; } }
$('use').addEventListener('pointerdown', (e) => { e.preventDefault(); input.use = true; });
$('brake').addEventListener('pointerdown', (e) => { e.preventDefault(); pads.brake = true; $('brake').setPointerCapture(e.pointerId); }); for (const t of ['pointerup', 'pointercancel']) $('brake').addEventListener(t, () => { pads.brake = false; });
document.addEventListener('contextmenu', (e) => e.preventDefault());
let padUse = false;
function readInput() {
  let s = (keys.KeyD || keys.ArrowRight ? 1 : 0) - (keys.KeyA || keys.ArrowLeft ? 1 : 0), g = keys.KeyW || keys.ArrowUp ? 1 : 0, b = keys.KeyS || keys.ArrowDown ? 1 : 0;
  if (pads.steer !== null) s = Math.sign(pads.dx) * Math.abs(pads.dx) ** 1.25; if (pads.brake) b = 1;
  const p = navigator.getGamepads?.().find((x) => x?.connected); if (p) { const x = p.axes[0] || 0; if (Math.abs(x) > 0.14) s = Math.sign(x) * ((Math.abs(x) - 0.14) / 0.86) ** 1.3; g = Math.max(g, p.buttons[7]?.value || 0, p.buttons[0]?.pressed ? 1 : 0); b = Math.max(b, p.buttons[6]?.value || 0); const u = !!(p.buttons[2]?.pressed || p.buttons[5]?.pressed); if (u && !padUse) input.use = true; padUse = u; if (S.mode !== 'race' && p.buttons[9]?.pressed) begin(); }
  if (S.auto && !b) g = 1; input.steer = clamp(s, -1, 1); input.gas = g; input.brake = b;
}

// ---- screen
const ICON = {
  rocket: '<svg viewBox="0 0 48 48"><path d="M30 6c6-1 11 0 12 0 0 1 1 6 0 12L26 34l-12-12z" fill="#fff"/><path d="M14 22l-8 4 7 3M26 34l-4 8-3-7" fill="#ff5347"/><circle cx="32" cy="16" r="4" fill="#1466ff"/><path d="M13 35c-4 1-6 6-6 6s5-2 6-6z" fill="#ffd21a"/></svg>',
  marbles: '<svg viewBox="0 0 48 48"><circle cx="15" cy="31" r="9" fill="#19c2d8"/><circle cx="33" cy="32" r="9" fill="#e4312b"/><circle cx="24" cy="15" r="9" fill="#ffd21a"/><g fill="#fff" opacity=".85"><circle cx="12" cy="28" r="2.4"/><circle cx="30" cy="29" r="2.4"/><circle cx="21" cy="12" r="2.4"/></g></svg>',
  shock: '<svg viewBox="0 0 48 48"><circle cx="24" cy="24" r="18" fill="none" stroke="#7df0ff" stroke-width="4"/><circle cx="24" cy="24" r="10" fill="none" stroke="#7df0ff" stroke-width="3" opacity=".7"/><path d="M26 12l-9 14h7l-2 10 9-14h-7z" fill="#fff"/></svg>',
  nitro: '<svg viewBox="0 0 48 48"><path d="M24 4c3 9 13 13 13 25a13 13 0 01-26 0c0-6 4-8 5-13 4 2 5 5 5 8 4-5 4-12 3-20z" fill="#ff8a1f"/><path d="M24 24c1 5 6 6 6 12a6 6 0 01-12 0c0-5 5-6 6-12z" fill="#ffe680"/></svg>',
}, ITEM = { rocket: 'Rocket', marbles: 'Marbles', shock: 'Shockwave', nitro: 'Nitro' }, ORD = ['', '1st', '2nd', '3rd', '4th', '5th', '6th'];
function say(text, secs = 1.4, big = false) { const m = $('msg'); m.textContent = text; m.className = big ? 'big on' : 'on'; S.msg = secs; }
const shown = {}; const put = (id, v, f) => { if (shown[id] !== v) { shown[id] = v; f(v); } };
function hud() {
  const r = S.race, y = r.cars[0]; put('place', y.place, (v) => { $('place').textContent = ORD[v]; }); put('lap', clamp((y.laps || 0) + 1, 1, r.T.laps), (v) => { $('lap').textContent = `Lap ${v}/${r.T.laps}`; }); put('speed', Math.round(Math.max(0, y.v) * 3.6), (v) => { $('speed').textContent = v; });
  put('item', y.item || '', (v) => { $('use').innerHTML = v ? ICON[v] + `<b>${ITEM[v]}</b>` : '<i>No item</i>'; $('use').classList.toggle('has', !!v); });
  put('order', r.order.map((c) => c.id).join(), () => { $('order').innerHTML = r.order.map((c) => `<li class="${c.id ? '' : 'me'}"><s style="background:${SWATCH[c.id]}"></s>${c.name}</li>`).join(''); });
  if (r.clock < 0 && S.mode === 'race') { const n = Math.ceil(-r.clock); if (n <= 3) put('count', n, (v) => { say(String(v), 1, true); sound.count(); }); } map(r);
}
const mc = $('map'), mx = mc.getContext('2d'), still = document.createElement('canvas'); let mapOf;
{ const P = first.track.P, w = (mc.width = still.width = 220), h = (mc.height = still.height = 150), k = 0.76; mapOf = (p) => [w / 2 + (p.x + 5) * k, h / 2 + (p.z + 2) * k]; const x = still.getContext('2d'); x.lineJoin = 'round'; for (const [c, lw] of [['rgba(10,16,30,.65)', 9], ['#ff8a3c', 5]]) { x.strokeStyle = c; x.lineWidth = lw; x.beginPath(); P.forEach((p, i) => { const [a, b] = mapOf(p); i ? x.lineTo(a, b) : x.moveTo(a, b); }); x.closePath(); x.stroke(); } }
function map(r) { mx.clearRect(0, 0, mc.width, mc.height); mx.drawImage(still, 0, 0); for (const c of [...r.cars].reverse()) { const [a, b] = mapOf(c.pos); mx.beginPath(); mx.arc(a, b, c.id ? 5 : 7, 0, 7); mx.fillStyle = SWATCH[c.id]; mx.fill(); mx.lineWidth = c.id ? 1.5 : 3; mx.strokeStyle = '#fff'; mx.stroke(); } }
function nextCam() { const k = Object.keys(CAMS); S.cam = k[(k.indexOf(S.cam) + 1) % k.length]; const u = new URL(location); u.searchParams.set('cam', S.cam); history.replaceState(null, '', u); camLabel(); }
function camLabel() { document.querySelectorAll('[data-cam]').forEach((b) => b.classList.toggle('on', b.dataset.cam === S.cam)); $('camname').textContent = `${S.cam} ${CAMS[S.cam].name}`; }
function screenMode(m) { S.mode = m; document.body.dataset.mode = m; }
function pause() { if (S.mode !== 'race') return; S.paused = !S.paused; $('pause').hidden = !S.paused; music.behind(S.paused); }
function mute() { sound.set(sound.off); soundLabel(); }
function soundLabel() { $('soundon').checked = !sound.off; $('mute').textContent = sound.off ? 'Sound off' : 'Sound on'; }
function songLabel() { $('musicon').checked = music.on; $('skip').disabled = !music.on; $('songname').textContent = music.on ? (music.song ? `Song: ${music.song.title}` : '') : 'Music off'; }
// the name of the song, for the first few seconds of it
function songCard() { const c = $('song'); c.textContent = music.song?.title || ''; c.classList.toggle('on', music.on && !sound.off); clearTimeout(S.card); S.card = setTimeout(() => c.classList.remove('on'), 4000); }
function begin() {
  S.race = new Race({ seed: q.has('seed') ? +q.get('seed') : (Math.random() * 1e9) | 0, autopilot: q.has('auto') }); S.snap = true; S.paused = false; $('pause').hidden = true; S.slow = S.dip = S.shake = 0; S.scale = 1; S.endT = 0; S.slowWait = 0; shown.count = null; input.use = false; screenMode('race'); $('results').hidden = true; $('song').classList.remove('on'); music.grid();
  for (const c of cars) { c.blink = 0; c.squash = 0; }
}
function results() { const r = S.race; if ($('results').hidden) { music.behind(true); $('rsong').textContent = music.on && !sound.off && music.song ? `Song: ${music.song.title}` : ''; } $('results').hidden = false; const y = r.cars[0]; $('rtitle').textContent = y.place === 1 ? 'You won!' : `You came ${ORD[y.place]}`; $('rlist').innerHTML = r.order.map((c, i) => `<li class="${c.id ? '' : 'me'}"><em>${i + 1}</em><s style="background:${SWATCH[c.id]}"></s><span>${c.name}</span><b>${c.done ? c.done.toFixed(1) + ' s' : 'racing'}</b></li>`).join(''); }
$('go').onclick = begin; $('again').onclick = begin; $('resume').onclick = pause; $('camname').onclick = nextCam; $('pausebtn').onclick = pause; document.querySelectorAll('[data-cam]').forEach((b) => (b.onclick = () => { S.cam = b.dataset.cam; camLabel(); }));
$('slowmo').onchange = (e) => { S.slowOn = e.target.checked; }; $('autogas').checked = S.auto; $('autogas').onchange = (e) => { S.auto = e.target.checked; }; document.body.classList.toggle('touch', touch); camLabel(); screenMode('menu');
$('soundon').onchange = $('mute').onclick = mute; $('musicon').onchange = (e) => music.set(e.target.checked); $('skip').onclick = () => music.skip(); music.listeners.push(songLabel); music.ready.then(songLabel); soundLabel();

// ---- what happened in the race, turned into things you see
const tmp = new THREE.Vector3(), tmp2 = new THREE.Vector3(), fr = first.track.mk(), M4 = new THREE.Matrix4(), M5 = new THREE.Matrix4(), Q = new THREE.Quaternion(), V1 = new THREE.Vector3(1, 1, 1), AX = new THREE.Vector3(1, 0, 0), ZERO = new THREE.Matrix4().makeScale(0, 0, 0);
const place = (s, d, h, out) => { const f = first.track.frame(s, fr); return out.copy(f.p).addScaledVector(f.r, d).addScaledVector(f.u, h); };
function slowmo(secs) { if (!S.slowOn || S.slowWait > 0 || S.mode !== 'race') return; S.slow = secs; S.slowWait = 9; }
const WHY = { loop: 'Too slow for the loop', gap: 'Came up short', edge: 'Off the edge', hop: 'Off the track', shark: 'Chomped!', vac: 'Vacuumed!', ball: 'Smashed!', pail: 'Lost your marbles!', book: 'Flattened!' }, STUNT = /^(vac|ball|pail|book)$/, BY = { rocket: 'rocket', marbles: 'marbles', shock: 'shockwave', ram: 'bumper', cross: 'crossing' };
function happen(r) {
  const live = S.mode !== 'menu';
  for (const e of r.events) {
    const c = e.c !== undefined ? r.cars[e.c] : null, me = live && e.c === 0, near = c ? c.pos.distanceTo(camera.position) : 99; if (c) tmp.copy(c.pos);
    sound.on(e, r, spots); if (live && e.type === 'go') { music.go(); songCard(); } if (me && /^(spin|wreck|swat)$/.test(e.type)) music.knock();
    if (e.type === 'go' && live) say('Go!', 0.9, true);
    else if (e.type === 'boost') { puff(tmp, 7, { col: '#d8cfc2', a: 0.10, size: 0.5, v: 4, life: 0.4, grow: 1.6 }); if (me) S.kick = 1; }
    else if (e.type === 'pickup') puff(tmp, 10, { col: '#f2b313', a: 0.95, size: 0.26, v: 7, up: 4, life: 0.5, grow: -0.2, g: 16, hot: 0.8 });
    else if (e.type === 'spin') { puff(tmp, 14, { col: '#d8cfc2', a: 0.14, size: 0.5, v: 4, up: 1.4, life: 0.6, grow: 1.8 }); if (me) { say(e.by > 0 ? `${NAMES[e.by]}: ${BY[e.why]}` : `Hit: ${BY[e.why]}`); S.shake = 0.8; } else if (live && e.by === 0) say(`You got ${c.name}!`); }
    else if (e.type === 'bump') { if (near < 60) puff(tmp.lerp(r.cars[e.o].pos, 0.5).add(tmp2.set(0, 0.4, 0)), 8, { col: '#ffb65a', a: 1, size: 0.15, v: 9, up: 4, life: 0.3, grow: 0, g: 22, hot: 5 }); if (live && (e.c === 0 || e.o === 0)) S.shake = Math.max(S.shake, Math.min(0.6, e.f / 30)); }
    else if (e.type === 'boom') { place(e.s, e.d, 0.6, tmp); puff(tmp, e.hit ? 18 : 6, { col: '#ff7a1a', a: 0.9, size: 1.1, v: 8, up: 3, life: 0.35, grow: 2, hot: 3 }); puff(tmp, 12, { col: '#8a847a', a: 0.26, size: 0.8, v: 4, up: 3, life: 0.8, grow: 2.4 }); }
    else if (e.type === 'use' && e.item === 'shock') { const k = rings.find((x) => x.userData.t >= 1) || rings[0]; k.userData.t = 0; k.userData.c = c; }
    else if (e.type === 'wreck') { puff(tmp, 12, { col: '#d8cfc2', a: 0.16, size: 0.5, v: 4, life: 0.6, grow: 1.8 }); if (STUNT.test(e.why)) puff(tmp, 14, { col: '#ffb65a', a: 1, size: 0.16, v: 11, up: 6, life: 0.35, grow: 0, g: 22, hot: 5 }); if (me) { if (e.why !== 'shark') say(WHY[e.why] || 'Wrecked', 1.4, STUNT.test(e.why)); S.shake = 1; } }
    else if (e.type === 'thud') { for (const d of [-3, -1, 1, 3]) { place(r.T.book.end, d, 0.3, tmp); puff(tmp, 5, { col: '#e0cdb8', a: 0.16, size: 0.7, v: 6, up: 1, life: 0.7, grow: 2.2 }); } if (live) S.shake = Math.max(S.shake, 0.7); }
    else if (e.type === 'chomp') { world.userData.chew = 1.2; if (me) say('Chomped!', 1.5, true); }
    else if (e.type === 'swat' && me) { say('Swatted!', 1.4, true); S.shake = 1; }
    else if (e.type === 'back' || e.type === 'spit') { cars[e.c].blink = e.type === 'back' ? 1.4 : 0.8; if (me) S.snap = true; }
    else if (e.type === 'land') { cars[e.c].squash = 1; puff(tmp, 8, { col: '#e0cdb8', a: 0.13, size: 0.45, v: 5, up: 0.8, life: 0.4, grow: 1.6 }); if (me) S.shake = Math.max(S.shake, 0.45); }
    else if (e.type === 'jump' && me && e.v > 38) slowmo(0.75);
    else if (e.type === 'near' && me) { slowmo(0.85); if (S.slow > 0) say('Close one!', 1.1); }
    else if (e.type === 'lap' && me && e.lap > 0) say(e.lap === r.T.laps - 1 ? 'Final lap' : `Lap ${e.lap + 1}`, 1.6, true);
    else if (e.type === 'finish' && me) { say(e.place === 1 ? 'You win!' : `${ORD[e.place]} place`, 2.2, true); S.endT = 2.4; }
  }
  r.events.length = 0;
}

// ---- camera: rides the track behind the car, so it goes round loops the right way up
const cam = { d: 0, dist: 1, high: 1, ahead: 1, rel: new THREE.Vector3(), look: new THREE.Vector3(), up: new THREE.Vector3(0, 1, 0), pos: new THREE.Vector3(), fov: 60, s: 0 }, f1 = first.track.mk(), f2 = first.track.mk(), f3 = first.track.mk(), want = new THREE.Vector3(), wantL = new THREE.Vector3();
function aim(r, dt) {
  const c = S.mode === 'menu' ? r.order[0] : r.cars[0], tr = r.track, m = S.mode === 'menu' ? CAMS.A : CAMS[S.cam], low = S.dip, k = S.snap ? 1 : 1 - Math.exp(-7 * dt), gone = c.mode === 'wreck';
  const dist = mix(m.dist, Math.min(m.dist, 6.5), low), high = mix(m.high, Math.min(m.high, 1.6), low);
  cam.dist = mix(cam.dist, dist * (1 + clamp(c.v - 43, 0, 25) * 0.006), k); cam.high = mix(cam.high, high, k); cam.ahead = mix(cam.ahead, m.ahead, k); if (!gone) { cam.s = c.s; cam.d = S.snap ? c.d : mix(cam.d, c.d, 1 - Math.exp(-9 * dt)); }
  tr.frame(cam.s, f1); tr.frame(cam.s - cam.dist, f2); cam.bend = mix(cam.bend || 0, clamp(f1.kUp * 14, 0, 1), S.snap ? 1 : 1 - Math.exp(-9 * dt)); tr.frame(cam.s + cam.ahead * (1 - 0.8 * cam.bend), f3);
  tmp.copy(c.pos).sub(f1.p).addScaledVector(f1.r, -clamp(c.d, -5, 5)); if (gone || c.mode === 'ground') tmp.set(0, 0, 0); cam.rel.lerp(tmp, S.snap ? 1 : 1 - Math.exp(-14 * dt)); // how far it is off the track
  want.copy(f2.p).addScaledVector(f2.r, cam.d * 0.86).addScaledVector(f2.u, cam.high).add(cam.rel); wantL.copy(f3.p).addScaledVector(f3.r, cam.d * 0.7).addScaledVector(f3.u, 1).add(cam.rel); if (gone && c.why !== 'shark') wantL.lerp(c.pos, 0.75);
  if (S.snap) { cam.pos.copy(want); cam.look.copy(wantL); cam.up.copy(f1.u); } else { cam.pos.lerp(want, gone ? k : 1); cam.look.lerp(wantL, gone ? k : 1 - Math.exp(-26 * dt)); cam.up.lerp(f1.u, 1 - Math.exp(-14 * dt)).normalize(); }
  S.snap = false; const j = S.shake * 0.28, t = performance.now() / 1000; camera.position.copy(cam.pos).add(tmp2.set(Math.sin(t * 61) * j, Math.sin(t * 73) * j, Math.sin(t * 67) * j)); camera.up.copy(cam.up); camera.lookAt(cam.look);
  const asp = camera.aspect, fast = clamp((c.v - 30) / 40, 0, 1) * 12; cam.fov = mix(cam.fov, m.fov + fast, k); let fov = cam.fov; if (asp < 1.2) fov = Math.max(fov, (Math.atan(Math.tan((62 * Math.PI) / 360) / asp) * 360) / Math.PI); camera.fov = Math.min(fov, 100); camera.updateProjectionMatrix();
  // the sun's shadow follows you, moved in whole texels so edges do not crawl
  tmp.copy(f3.p); const tex = (2 * SH) / 2048; tmp.x = Math.round(tmp.x / tex) * tex; tmp.y = Math.round(tmp.y / tex) * tex; tmp.z = Math.round(tmp.z / tex) * tex; sun.target.position.copy(tmp); sun.position.copy(tmp).addScaledVector(SUN, 170);
}

function show(r, dt) {
  const t = r.t, f = fr;
  r.cars.forEach((c, i) => {
    const v = cars[i], g = v.g; v.blink = Math.max(0, v.blink - dt); v.squash = Math.max(0, v.squash - dt * 4); const gone = (c.mode === 'wreck' && c.why === 'shark') || (v.blink > 0 && Math.floor(v.blink * 12) % 2 === 0);
    g.visible = !gone; g.position.copy(c.pos); g.quaternion.copy(c.q); v.roll = mix(v.roll, clamp(-(c.side || 0) * 0.008, -0.14, 0.14), Math.min(1, 10 * dt)); v.body.rotation.z = v.roll; v.body.scale.y = 1 - Math.sin(v.squash * Math.PI) * 0.16; g.updateMatrix(); v.spin -= (c.v * dt) / 0.27;
    glowAt(c.s, g.userData.glow); const gl = g.userData.glow, ga = wheels.geometry.attributes.glow; for (let k = 0; k < 4; k++) ga.setXYZ(i * 4 + k, gl.r, gl.g, gl.b); under.setMatrixAt(i, gone || c.mode !== 'ground' ? ZERO : g.matrix);
    g.userData.wheels.forEach(([x, y, z, rad], k) => { if (gone) wheels.setMatrixAt(i * 4 + k, ZERO); else wheels.setMatrixAt(i * 4 + k, M5.multiplyMatrices(g.matrix, M4.compose(tmp.set(x, y, z), Q.setFromAxisAngle(AX, v.spin), tmp2.set(rad, rad, rad)))); });
    if (!gone && dt > 0 && c.nitro > 0 && c.mode !== 'wreck') { tmp.set(0, 0.35, 1.25).applyQuaternion(c.q).add(c.pos); tmp2.set(0, 0, 1).applyQuaternion(c.q).multiplyScalar(6); puff(tmp, 2, { col: Math.random() < 0.3 ? '#ffd27a' : '#ff7a1a', a: 0.8, size: 0.55, v: 0.8, up: 0, life: 0.18, grow: -1, dir: tmp2, hot: 4 }); }
  });
  wheels.instanceMatrix.needsUpdate = under.instanceMatrix.needsUpdate = wheels.geometry.attributes.glow.needsUpdate = true;
  r.boxes.forEach((b, i) => { if (b.off > 0) return boxes.setMatrixAt(i, ZERO); place(b.s, b.d, 1 + Math.sin(t * 3 + i) * 0.12, tmp); boxes.setMatrixAt(i, M4.compose(tmp, Q.setFromAxisAngle(tmp2.set(0.35, 1, 0).normalize(), t * 1.8 + i), V1)); }); boxes.instanceMatrix.needsUpdate = true;
  for (let i = 0; i < 64; i++) { const m = r.marbles[i]; if (!m || m.age < -0.42) { marbles.setMatrixAt(i, ZERO); continue; } if (m.age < 0) { const k = 1 + m.age / 0.42; place(mix(r.T.pail.at, m.s, k), mix(-4.4, m.d, k), 0.42 + 7.2 * (1 - k * k), tmp); } else place(m.s, m.d, 0.42 + Math.abs(Math.sin(m.age * 9)) * Math.max(0, 0.8 - m.age) * 1.6 + r.rise(m.s), tmp); marbles.setMatrixAt(i, M4.makeTranslation(tmp.x, tmp.y, tmp.z)); marbles.setColorAt(i, MC[m.k]); } marbles.instanceMatrix.needsUpdate = true; marbles.instanceColor.needsUpdate = true;
  for (let i = 0; i < 10; i++) { const k = r.rockets[i]; if (!k) { rockets.setMatrixAt(i, ZERO); continue; } r.track.frame(k.s, f); tmp.copy(f.p).addScaledVector(f.r, k.d).addScaledVector(f.u, 0.75 + r.rise(k.s)); M4.makeBasis(f.r, f.u, f.t.clone().negate()).setPosition(tmp); rockets.setMatrixAt(i, M4); if (dt > 0) puff(tmp, 2, { col: '#ffb04a', a: 0.7, size: 0.4, v: 0.8, up: 0.5, life: 0.25, grow: 1, hot: 2.5 }); } rockets.instanceMatrix.needsUpdate = true;
  for (const k of rings) { if (k.userData.t >= 1) { k.visible = false; continue; } k.userData.t += dt * 2.4; const u = Math.min(1, k.userData.t); k.visible = true; k.position.copy(k.userData.c.pos); k.quaternion.copy(k.userData.c.q); k.translateY(0.5); k.scale.setScalar(1 + u * 10); k.material.opacity = 1 - u; }
  moveWorld(world, r, dt, camera); moveStunts(extra, r, dt); stepSpecks(dt);
}

// the lens: shallow focus as when filming something this small, a little glow, gentle contrast
const post = buildPost(renderer, scene, camera, { quality: touch ? 0.5 : 1, tone: 'agx', dof: { aperture: 0.0070, far: 0.0070, near: 0.007, zone: 0.18, nearBy: 0.8 }, glow: { mix: 0.035, add: 0.02, knee: 3.2, hold: 0.05, tints: ['#ffffff', '#fff4e6', '#ffe9d2'] }, vignette: [0.12, 0.5], contrast: 0.55, saturation: 1.22, tame: 0.12, grain: [0.012, 1.1] });
renderer.info.autoReset = false;
function size() { const w = innerWidth, h = innerHeight; renderer.setPixelRatio(S.dpr); renderer.setSize(w, h, false); camera.aspect = w / h; post.setSize(); pmat.uniforms.k.value = post.targets.full.height * 0.8; } addEventListener('resize', size); size();

// one picture's worth of time. real = seconds on the clock on the wall
function advance(real) {
  if (S.paused) return sound.update(S.race, camera, 1, true, true, spots); S.slow = Math.max(0, S.slow - real); S.slowWait = Math.max(0, S.slowWait - real); S.scale = mix(S.scale, S.slow > 0 ? 0.28 : 1, 1 - Math.exp(-(S.slow > 0 ? 18 : 7) * real)); S.dip = mix(S.dip, S.slow > 0 ? 1 : 0, 1 - Math.exp(-6 * real)); S.shake = Math.max(0, S.shake - real * 2.4);
  const dt = real * S.scale, n = Math.max(1, Math.ceil(dt * 120)), r = S.race; readInput();
  for (let i = 0; i < n; i++) { r.step(dt / n, input); input.use = false; }
  happen(r); aim(r, dt); expose(real); show(r, dt); sound.update(r, camera, S.scale, S.mode !== 'menu', false, spots); music.update(real, S.scale); if (S.msg > 0 && (S.msg -= real) <= 0) $('msg').className = '';
  if (S.mode === 'menu') { if (r.finished.length >= 3) { S.race = new Race({ seed: (Math.random() * 1e9) | 0, autopilot: true }); S.race.clock = -0.01; S.snap = true; } } else { hud(); if (S.endT > 0 && (S.endT -= real) <= 0) { screenMode('done'); results(); } else if (S.mode === 'done') { S.tick = (S.tick || 0) + real; if (S.tick > 0.5) { S.tick = 0; results(); } } }
}
const focus = new THREE.Vector3(), eye = new THREE.Color(); let open = 0;
// the camera opens up in the dark end of the desk and closes down in the sun, slowly, like a real one
function expose(dt) { glowAt(S.cs ?? cam.s + 6, eye); const want = clamp(Math.pow(0.75 / Math.max(0.1, eye.g), 0.42), 0.8, 1.75); open = open ? mix(open, want, 1 - Math.exp(-1.8 * dt)) : want; renderer.toneMappingExposure = 2.3 * open; }
const draw = () => { renderer.info.reset(); camera.updateMatrixWorld(); room.update(camera); const r = S.race; focus.copy((S.mode === 'menu' ? r.order[0] : r.cars[0]).pos); if (S.focus) focus.copy(S.focus); post.focusOn(focus); post.render(performance.now() / 1000); };
// steps the sharpness down if the device cannot keep up
const pace = { n: 0, sum: 0 }; function keepUp(ms) { if (ms > 100 || q.has('hold')) return; pace.sum += ms; if (++pace.n < 90) return; const avg = pace.sum / pace.n; pace.n = pace.sum = 0; S.ms = avg; if (avg > 21) { if (post.quality > 0.3) post.setQuality(post.quality - 0.25); else if (S.dpr > 0.9) S.dpr = Math.max(0.9, S.dpr * 0.85); size(); } }
S.race = first; first.clock = -0.01; let last = 0;
function loop(now) { requestAnimationFrame(loop); if (window.__g.manual) return; const ms = last ? now - last : 16; last = now; keepUp(ms); advance(Math.min(0.05, ms / 1000)); draw(); }
window.__g = { THREE, post, room, S, sound, music, CAMS, cars, cam, camera, renderer, scene, world, extra, input, keys, advance, draw, begin, manual: false }; aim(first, 0); show(first, 0);
{ // draw everything once, effects included, so nothing is compiled in the middle of a race
  const hid = []; scene.traverse((o) => { if (o.isMesh || o.isPoints) { hid.push([o, o.frustumCulled, o.visible]); o.frustumCulled = false; o.visible = true; } });
  draw(); for (const [o, f, v] of hid) { o.frustumCulled = f; o.visible = v; }
}
draw(); $('go').disabled = false; $('go').textContent = 'Race'; delete document.body.dataset.loading; window.__ready = true; requestAnimationFrame(loop);
