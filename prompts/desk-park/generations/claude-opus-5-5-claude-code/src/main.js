import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { loadHand } from './hand.js';
import { loadBoard } from './board.js';
import { Rider } from './rider.js';
import { Motion } from './motion.js';
import { Skater, flatTerrain } from './skate.js';
import { Controls } from './controls.js';
import { buildWorld } from './world.js';
import { loadPark, terrainFrom } from './park.js';
import { buildGrey } from './grey.js';
import { makeSkinMaterial, makeSleeveMaterials, makeBoardMaterials } from './materials.js';
import { loadTextures } from './textures.js';
import { buildPost } from './post.js';
import { buildFx } from './fx.js';
import { LOOKS } from './looks.js';
import { ChaseCam, CHASE } from './rig.js';
import { Score } from './score.js';
import { Sound } from './sound.js';
import { Music } from './music.js';
import { Hud } from './hud.js';
import { Coach } from './coach.js';
import { Balance } from './balance.js';
import { Menu } from './menu.js';
import { choice, deckOf } from './decks.js';
import { Goals } from './goals.js';
import { GoalView } from './goalview.js';
import { Recorder, Player, Shelf } from './replay.js';
import { ReplayView } from './replayview.js';

const params = new URLSearchParams(location.search);
const canvas = document.getElementById('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.92;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(32, 1, 0.01, 30);
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.minDistance = 0.08;
controls.maxDistance = 1.2;
controls.maxPolarAngle = Math.PI * 0.495;

const VIEWS = {
  // name: [camera position, look-at] relative to the board. The board runs right to left; the player sits at +Z.
  rider: [[-0.2, 0.2, 0.2], [0.012, 0.03, 0.012]],
  close: [[-0.11, 0.1, 0.1], [-0.01, 0.022, -0.012]],
  top: [[0.0, 0.36, 0.021], [0.0, 0.0, 0.02]],
  side: [[-0.26, 0.045, 0.02], [0.0, 0.028, 0.0]],
  far: [[0.02, 0.08, -0.3], [0.0, 0.03, 0.0]],
  macro: [[-0.035, 0.085, 0.075], [-0.005, 0.02, -0.012]],
  nails: [[-0.06, 0.06, -0.085], [0.0, 0.018, -0.01]],
};

const state = { paused: false, time: 0, follow: true, view: 'rider' };
let hand, board, rider, motion, world, post, skater, play;

// The look is the player's, chosen in the menu and remembered. ?variant=A|B|C goes straight into one without the menu (for the checks).
const asked = LOOKS[(params.get('variant') || '').toUpperCase()] ? params.get('variant').toUpperCase() : '';
let lookKey = asked || (LOOKS[localStorage.getItem('fb.look')] ? localStorage.getItem('fb.look') : Object.keys(LOOKS)[0]);
let look = LOOKS[lookKey];
let rig, fx, score, sound, music, hud, coach, balance, menu, goals, view, tape, shelf, film, filming, boardMats, handMats;
const aside = () => !!menu?.open; // the hand shows off and nothing counts

/** Everything a look brings besides the park itself: exposure, lens, camera, air. */
function putUp() {
  renderer.toneMappingExposure = look.exposure ?? 1;
  handMats.skin.userData.uniforms.uTransStrength.value = look.glow ?? 0.55;
  post = useDof ? buildPost(renderer, scene, camera, look.post) : null;
  rig.cam = { ...CHASE, ...look.cam };
  resize(); // the look brings its own lens
  rig.snap();
  fx = buildFx({ scene, camera, renderer, world, board, skater, look });
}

/** Swap the look while the game is open. wanted(): false if the player has already picked another one. */
async function changeLook(key, wanted) {
  const deck = new THREE.TextureLoader().loadAsync('./assets/tex/' + choice.for(key).tex);
  const put = await loadPark(renderer, scene, LOOKS[key]), graphic = await deck;
  if (!wanted()) return;
  const veil = document.getElementById('veil');
  veil.classList.add('on');
  await new Promise((r) => setTimeout(r, 170));
  if (!wanted()) return;
  fx.dispose(); post?.dispose(); fx = post = null; world.dispose?.();
  lookKey = key; look = LOOKS[key];
  world = put();
  deckGraphic(graphic);
  putUp();
  localStorage.setItem('fb.look', key);
  step(1 / 120); draw(); // compiles the new look's shaders behind the veil
  requestAnimationFrame(() => requestAnimationFrame(() => { if (wanted()) veil.classList.remove('on'); }));
  lastTrick = 0.6;
}

function deckGraphic(t) {
  const old = boardMats.deck_bottom.map;
  t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = old?.anisotropy ?? 4;
  boardMats.deck_bottom.map = t; boardMats.deck_bottom.needsUpdate = !old;
  old?.dispose();
}

/** Another graphic under the board, shown off with a flip. Picking the look's own goes back to following the look. */
async function wear(key) {
  choice.key = key === lookKey ? '' : key;
  const t = await new THREE.TextureLoader().loadAsync('./assets/tex/' + deckOf(key).tex);
  if (choice.for(lookKey).key !== key) return t.dispose(); // another one was picked meanwhile
  deckGraphic(t); lastTrick = 0.9;
}

/** With the menu open: the camera drifts round the board from the front, and the hand does a trick now and then. */
let lastTrick = 0, showing = false;
const menuAt = new THREE.Vector3(), menuTo = new THREE.Vector3();
function menuView(dt) {
  const shot = menu.shot, near = look.menu?.closer ?? 1, p = board.root.position, t = state.time;
  const a = skater.heading + (shot.turn ?? 2.5) + Math.sin(t * 0.21) * 0.09, d = (shot.dist ?? 0.25) * near;
  menuAt.set(p.x - Math.sin(a) * d, Math.max(0, skater.view) + (shot.high ?? 0.075) * (0.4 + 0.6 * near) + Math.sin(t * 0.17) * 0.004, p.z - Math.cos(a) * d);
  camera.position.copy(menuAt);
  // aside: how far the board stands to the left of the middle of the picture, in metres at its distance
  menuTo.set(p.x - Math.cos(a) * (shot.aside ?? 0), Math.max(0, skater.view) + 0.035 + (shot.lift ?? 0), p.z + Math.sin(a) * (shot.aside ?? 0));
  camera.lookAt(menuTo);
  lastTrick += dt;
  if (lastTrick > 1.1 && lastTrick - dt <= 1.1) play.trick('kickflip');
  if (lastTrick > 9) lastTrick = 0;
}

/** Things the board just did (see skate.js), passed on to everything that reacts to them. */
function onEvent(e) {
  if (e.type === 'land') rig.bump(e.impact);
  fx.on(e); sound.on(e); music.react(e);
  if (e.type === 'pop') showing = aside(); // the hand showing off behind the menu earns nothing
  if (!showing) { tape.on(e); score.on(e); goals.on(e); coach.on(e); }
  // a tick in the hand, on phones that can (iPhones cannot from a web page)
  if (e.type === 'pop') navigator.vibrate?.(8);
  else if (e.type === 'land') navigator.vibrate?.(Math.round(10 * e.impact));
}

const useDof = params.get('dof') !== '0';

function setView(name) {
  const v = VIEWS[name];
  if (!v) return;
  state.view = name;
  const base = board ? board.root.position : new THREE.Vector3();
  controls.target.set(v[1][0] + base.x, v[1][1], v[1][2] + base.z);
  // an upright phone sees a narrow slice, so stand a little further back
  const k = window.innerWidth < window.innerHeight ? 1.4 : 1;
  camera.position.set(v[0][0] - v[1][0], v[0][1] - v[1][1], v[0][2] - v[1][2]).multiplyScalar(k).add(controls.target);
  controls.update();
}

function resize() {
  if (stage.busy) return;
  const w = window.innerWidth, h = window.innerHeight;
  renderer.setSize(w, h, false);
  if (post) post.setSize();
  camera.aspect = w / h;
  const lens = rig?.cam ?? CHASE;
  camera.fov = w < h ? lens.fovUpright : lens.fov; // a little wider when the phone is upright
  camera.updateProjectionMatrix();
  filming?.again();
}
window.addEventListener('resize', resize);

/** What a clip is drawn on (clip.js): the game's own canvas, for as long as it takes in the clip's size instead of the screen's. */
const stage = {
  canvas, busy: false,
  size(w, h) {
    this.busy = !!w; document.body.classList.toggle('filmed', this.busy);
    renderer.setPixelRatio(w ? 1 : Math.min(window.devicePixelRatio, 2));
    if (!w) return resize();
    renderer.setSize(w, h, false); post.setSize();
    post.uniforms.uGrain.value.y *= Math.min(w, h) / 390; // the grain of a phone's picture, at this size
  },
  draw(s) { state.time = s; draw(); },
};

async function init() {
  const loader = new GLTFLoader();
  const tex = await loadTextures(renderer, { desk: params.has('look'), deck: params.has('look') ? '' : choice.for(lookKey).tex });
  // the look test keeps its plain daytime desk; the game is the desk park at night
  world = params.has('look') ? await buildWorld(renderer, scene, tex) : params.get('park') === 'grey' ? await buildGrey(renderer, scene, terrainFrom) : (await loadPark(renderer, scene, look))();
  boardMats = makeBoardMaterials(tex);
  [hand, board] = await Promise.all([loadHand(loader), loadBoard(loader, boardMats)]);
  handMats = { skin: makeSkinMaterial(tex.skin), ...makeSleeveMaterials(tex.sleeve) };
  for (const m of hand.meshes) m.material = handMats[m.material.name] ?? handMats.skin;
  scene.add(board.root);
  scene.add(hand.root);
  rider = new Rider(hand, board);
  motion = new Motion(board, rider);
  if (useDof && params.has('look')) post = buildPost(renderer, scene, camera, {});

  const bar = document.getElementById('bar');
  for (const [id, label] of [['rest', 'Rest'], ['roll', 'Roll'], ['ollie', 'Ollie'], ['kickflip', 'Kickflip'], ['slow', 'Slow motion']]) {
    const b = document.createElement('button');
    b.textContent = label;
    b.dataset.id = id;
    b.addEventListener('click', () => {
      if (id === 'slow') motion.rate = motion.rate === 1 ? 0.2 : 1;
      else motion.play(id);
      syncButtons();
    });
    bar.appendChild(b);
  }
  // camera button: steps through the fixed viewpoints
  const CAMS = [['far', 'Front'], ['rider', 'Player'], ['close', 'Close'], ['top', 'Top']];
  const camBtn = document.createElement('button');
  camBtn.dataset.id = 'camera';
  camBtn.addEventListener('click', () => {
    const i = CAMS.findIndex((c) => c[0] === state.view);
    setView(CAMS[(i + 1) % CAMS.length][0]);
    syncButtons();
  });
  bar.appendChild(camBtn);
  function syncButtons() {
    camBtn.textContent = 'Camera: ' + (CAMS.find((c) => c[0] === state.view)?.[1] ?? 'Free');
    for (const b of bar.children) b.classList.toggle('on', b.dataset.id === motion.mode || (b.dataset.id === 'slow' && motion.rate !== 1));
  }
  motion.play(params.get('mode') || 'rest');
  syncButtons();

  resize();
  setView(params.get('view') || 'far');
  syncButtons();

  // The game is the default page. ?look=1 keeps the hand look test with its demo buttons.
  if (!params.has('look')) {
    bar.style.display = 'none';
    controls.enabled = false;
    state.follow = false;
    const terrain = world.terrain ?? flatTerrain();
    skater = new Skater(board, rider, terrain);
    skater.keepNatural = false; // the camera turns with the board, so the arm may come from anywhere
    rider.ready = false;
    play = new Controls(document.getElementById('play'), skater);
    document.body.classList.add('game');
    score = new Score(skater);
    sound = new Sound(skater);
    music = new Music(sound);
    hud = new Hud(document.getElementById('hud'), score, sound, music);
    balance = new Balance(document.getElementById('hud'), skater, (p) => post?.place(p) ?? [0.5, 0.6]);
    score.listeners.push((what) => { if (what === 'save') balance.saved(); });
    coach = new Coach(document.getElementById('hint'), skater, !matchMedia('(pointer: fine)').matches, params.has('tips'));
    rig = new ChaseCam(camera, board, skater, look.cam);
    putUp();
    tape = new Recorder(board, hand, skater); shelf = new Shelf();
    let since = 0; // when the open combo began
    score.listeners.push((what, d) => { if (what === 'add' && score.items.length === 1) since = tape.time; else if (what === 'bank') shelf.add(tape.cut(since, d, music.on ? { song: music.song, at: music.el.currentTime } : null)); });
    goals = new Goals(skater, score);
    view = new GoalView(document.getElementById('goals'), { scene, camera, skater, goals });
    goals.listeners.push((what) => { if (what === 'goal') sound.goal(); });
    menu = new Menu(document.getElementById('menu'), {
      looks: LOOKS, current: () => lookKey, change: changeLook, music, goals, deck: () => choice.for(lookKey).key, wear,
      replay() { filming.enter(); },
      open() { music.behind(true); },
      play() { rig.snap(); lastTrick = 0; music.behind(false); hud.song(music.song); },
    });
    film = new Player({
      board, hand, skater, camera, world: () => world, fx: () => fx, lens: () => look.film, on: (e, slow) => { sound.slow = slow; sound.on(e); }, aspect: () => window.innerWidth / window.innerHeight,
      start(t) { music.behind(false); if (t.song) music.film(t.song.song, t.song.at); },
    });
    filming = new ReplayView({ menu, player: film, shelf, sound, music, stage, leave() { sound.slow = 1; music.film(null); music.behind(true); resize(); lastTrick = 0; } });
    document.getElementById('open-menu').addEventListener('click', () => menu.show());
    // the checks go straight into a look; everyone else meets the menu
    if (!asked && params.get('park') !== 'grey') menu.show(); else music.behind(false);
  }
  window.__fb = { THREE, scene, camera, controls, renderer, hand, board, rider, motion, skater, play, rig, score, sound, music, hud, balance, coach, menu, goals, view, tape, shelf, film, filming, stage, wear, state, setView, step, draw, VIEWS, changeLook,
    // these change with the look
    get world() { return world; }, get post() { return post; }, get fx() { return fx; }, get look() { return look; }, get variant() { return lookKey; } };
  renderer.setAnimationLoop(frame);
}

const clock = new THREE.Timer();
const lastBoard = new THREE.Vector3();

/** Advance the simulation by dt seconds (also used by the screenshot checks). */
function step(dt) {
  state.time += dt;
  if (skater) skater.update(dt); else motion.update(dt);
  rider.update(dt);
  if (skater) {
    for (const e of skater.events.splice(0)) onEvent(e);
    if (aside()) tape.gap(); else tape.take(dt);
    if (aside()) menuView(dt); else { rig.tip = balance.roll; rig.update(dt); }
    fx.update(dt);
    score.update(dt);
    if (!aside()) goals.update(dt);
    coach.update(dt);
  }
  world.update(board, dt);
  if (state.follow) {
    const d = new THREE.Vector3().subVectors(board.root.position, lastBoard).setY(0);
    camera.position.add(d);
    controls.target.add(d);
  }
  lastBoard.copy(board.root.position);
}

function frame() {
  clock.update();
  const dt = Math.min(clock.getDelta(), 1 / 20);
  if (stage.busy) return; // a clip is being drawn
  if (film?.on) {
    if (!state.paused) { state.time += dt; if (!filming.drag) film.play(dt); sound.slow = film.slow; sound.update(); music.update(dt); filming.update(); }
    return draw();
  }
  if (play && !state.paused) { play.update(); if (aside()) { skater.input.throttle = skater.input.steer = skater.input.lean = skater.input.crouch = 0; } }
  if (!state.paused) {
    // fixed small steps keep the springs stable at any frame rate
    const n = Math.max(1, Math.ceil(dt / (1 / 120)));
    for (let i = 0; i < n; i++) step(dt / n);
  }
  if (skater) { sound.update(); music.update(dt); hud.update(dt); balance.update(dt); view.update(dt, !aside()); }
  draw();
  if (!shown) {
    // the first picture compiles every shader; only then is there something to show
    shown = true;
    document.getElementById('load').classList.add('done');
    window.__ready = true;
  }
}
let shown = false;

const focusPoint = new THREE.Vector3();
function draw() {
  if (!skater) controls.update();
  if (post) {
    // focus a little this side of the board, on the fingers
    focusPoint.copy(board.root.position).setY(board.root.position.y + 0.025).lerp(hand.wrist, 0.4);
    post.focusOn(focusPoint);
    post.render(state.time);
  } else {
    renderer.render(scene, camera);
  }
}

init().catch((err) => {
  console.error(err);
  document.getElementById('load').textContent = 'Could not load: ' + err.message;
  window.__error = String(err.stack || err);
});
