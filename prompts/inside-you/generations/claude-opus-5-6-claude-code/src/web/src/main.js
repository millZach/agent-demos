// Inside You: the viewer. Parts are folders in parts/<name>/ with a json, a glb and .bin files (see CONTRACT.md).
import * as THREE from 'three/webgpu';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { uniform, color, fog, rangeFogFactor, mix, vec3, vec4, pow, dot, max, smoothstep, length, screenUV, vec2, Fn, agxToneMapping } from 'three/tsl';
import { tissue, many, swarm, thin, glowPower, vivid, pixel, fine, quality, cut, micro, keyDir, edgeCool, edgeWarm, fluid, drift } from './tissue.js';
import palette from './palette.json';
import { density, drawMicro, warm, slice, gain, grit, tint } from './micro.js';

const $ = (id) => document.getElementById(id), query = new URLSearchParams(location.search), canvas = $('c');
const PARTS = [
  ['neuron', 'Whole neuron', 'A Purkinje cell. Every bump on its branches is a place where another cell can speak to it.'],
  ['spine', 'One connection', 'A nerve ending above, a spine below, and the narrow gap a message has to cross.'],
  ['membrane', 'Outer membrane', 'Two layers of fat molecules, with the gates that let charged atoms through.'],
  ['mito', 'Mitochondrion', 'Folded membranes lined with tiny turning motors that make the fuel of the cell.']];
const renderer = new THREE.WebGPURenderer({ canvas, antialias: true, forceWebGL: query.has('webgl'), powerPreference: 'high-performance' });
await renderer.init();
// the film look of the Blender pictures: the same curve with its stronger contrast, a little more colour kept
renderer.library.addToneMapping((c, exposure) => { const f = agxToneMapping(c, exposure), k = pow(max(f, vec3(0)), vec3(mix(1.28, 1.58, vivid))).mul(1.16), g = dot(k, vec3(0.2126, 0.7152, 0.0722)); return mix(vec3(g), k, mix(1.18, 1.30, vivid)).clamp(0, 1); }, THREE.CustomToneMapping);
renderer.toneMapping = THREE.CustomToneMapping; renderer.toneMappingExposure = 1.55; renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(32, 1, 0.01, 1000), controls = new OrbitControls(camera, canvas);
Object.assign(controls, { enableDamping: true, dampingFactor: 0.06, rotateSpeed: 0.6, zoomToCursor: true });

// the same lamps as in the Blender pictures, places and strengths taken over: a warm key from behind and above, a wide soft fill from the front, a small warm rim
// strong colours: a small hard lamp from the upper left that grazes the surface, a cool one behind the right edge, a soft weak one from the front. Directions as seen by the eye (right, up, towards the eye)
const dir3 = (v) => new THREE.Vector3(...v).normalize(), DETAIL = { key: dir3([-1.35, 1.10, 0.62]), fill: dir3([1.3, -0.2, 1.6]), rim: dir3([1.55, 0.35, -1.0]), sizes: [1.1, 9.0, 1.6], keyTone: [1, 0.93, 0.83], fillTone: [0.74, 0.88, 1], rimTone: [0.50, 0.80, 1], fillPower: 0.10, rimPower: 0.26, soft: 0.22 }, LIGHT = {
  neuron: { key: dir3([-470, 560, -270]), fill: dir3([-620, 330, 860]), rim: dir3([600, 0, -300]), sizes: [1.7, 1.7, 2.0], fillPower: 0.11, rimPower: 0.47, fillTone: [0.95, 0.97, 1], strong: { exposure: 1.36, glow: 0.45, ...DETAIL }, glow: 1, exposure: 1.6, near: [0.040, 0.029, 0.020], far: [0.0060, 0.0042, 0.0032] },
  part: { key: dir3([-0.9, 1.3, -1.1]), fill: dir3([1.3, 0.3, 1.5]), rim: dir3([1.4, -0.5, -1.0]), sizes: [2.3, 5.0, 1.4], fillPower: 0.134, rimPower: 0.32, fillTone: [0.80, 0.88, 1], strong: { exposure: 1.42, glow: 0.2, ...DETAIL }, glow: 0.3, exposure: 1.5, near: [0.0300, 0.0255, 0.0205], far: [0.0105, 0.0088, 0.0072] } };
const bgNear = uniform(new THREE.Vector3()), bgFar = uniform(new THREE.Vector3()), water = uniform(new THREE.Vector3());
const surroundings = (l) => { if (vivid.value > 0.5) l = DETAIL; if (l.env) return l.env; const lamps = new THREE.Scene(), power = 26;
  const lamp = (dir, size, c, p) => { const m = new THREE.Mesh(new THREE.CircleGeometry(size, 48), new THREE.MeshBasicMaterial({ color: new THREE.Color(...c).multiplyScalar(p / size ** 2 * 5), side: THREE.DoubleSide })); m.position.copy(dir).multiplyScalar(10); m.lookAt(0, 0, 0); lamps.add(m); };
  lamp(l.key, l.sizes[0], l.keyTone || [1, 0.90, 0.76], power); lamp(l.fill, l.sizes[1], l.fillTone, power * l.fillPower); lamp(l.rim, l.sizes[2], l.rimTone || [1, 0.78, 0.58], power * l.rimPower);
  lamps.background = new THREE.Color(0.030, 0.026, 0.023); return l.env = new THREE.PMREMGenerator(renderer).fromScene(lamps, l.soft || 0.02).texture; };
scene.environmentIntensity = 0.5; let light = LIGHT.neuron;
const key = new THREE.DirectionalLight(new THREE.Color(1, 0.90, 0.76), 4.6), rim = new THREE.DirectionalLight(new THREE.Color(1, 0.76, 0.56), 1.5), fill = new THREE.DirectionalLight(new THREE.Color(0.80, 0.88, 1), 0.22);
key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -0.0004; key.shadow.normalBias = 0.02; key.shadow.autoUpdate = false; scene.add(key, key.target, fill, fill.target, rim, rim.target);
const setLight = (l) => { light = l; scene.environment = surroundings(l);
  const v = vivid.value, s = l.strong, L = (a, b) => a.map((x, i) => x + (b[i] - x) * v), n = (a, b) => a + (b - a) * v; glowPower.value = n(l.glow, s.glow); scene.environmentIntensity = quality.cheap ? 0.70 : n(0.5, 0.27); renderer.toneMappingExposure = n(l.exposure, s.exposure); bgNear.value.set(...L(l.near, [0.0120, 0.0400, 0.0640])); bgFar.value.set(...L(l.far, [0.0016, 0.0042, 0.0100])); water.value.set(...L([0.018, 0.0132, 0.0100], [0.0050, 0.0165, 0.0290]));
  key.color.setRGB(...L([1, 0.90, 0.76], s.keyTone)); fill.color.setRGB(...L(l.fillTone, s.fillTone)); rim.color.setRGB(...L([1, 0.76, 0.56], s.rimTone)); fill.intensity = key.intensity * n(l.fillPower, s.fillPower); rim.intensity = key.intensity * n(l.rimPower, s.rimPower); };
// the strong lamps turn with the view: they swing along on every trip, and follow when somebody has turned the cell far enough, so the light always grazes what is looked at
const eye = new THREE.Quaternion(), shaded = new THREE.Vector3(), one = new THREE.Vector3(), two = new THREE.Vector3(); let follows = false;
function aim(dt, at_once) {
  if (!now) return; const v = vivid.value, off = eye.angleTo(camera.quaternion), c = now.centre, far = now.size * 1.5;
  if (at_once) eye.copy(camera.quaternion); else { if (trip || off > 0.55) follows = true; else if (off < 0.03) follows = false; if (follows) eye.slerp(camera.quaternion, 1 - Math.exp(-dt * (trip ? 5 : 1.8))); }
  for (const [lamp, k] of [[key, 'key'], [fill, 'fill'], [rim, 'rim']]) { one.copy(light[k]).lerp(two.copy(DETAIL[k]).applyQuaternion(eye), v * v * (3 - 2 * v)).normalize(); lamp.position.copy(c).addScaledVector(one, far); lamp.target.position.copy(c); if (lamp === key) { keyDir.value.copy(one); if (shaded.distanceTo(one) > (effort > 0.7 ? 0.015 : 0.10)) { shaded.copy(one); key.shadow.needsUpdate = true; } } }
  edgeCool.value.set(1.35, 0.45, -0.75).normalize().applyQuaternion(camera.quaternion); edgeWarm.value.set(-1.0, -0.6, -0.9).normalize().applyQuaternion(camera.quaternion);
  if (v > 0.5) scene.environmentRotation.setFromQuaternion(eye); else scene.environmentRotation.set(0, 0, 0);
}
let natural = query.has('real'); vivid.value = natural ? 0 : 1; setLight(light);
scene.background = new THREE.Color(0.0085, 0.0072, 0.0062); scene.backgroundNode = Fn(() => { const d = length(screenUV.sub(vec2(0.10, 0.02)).mul(vec2(1.0, 1.15))); return mix(bgNear, bgFar, smoothstep(0.0, 0.95, d)); })();
scene.fogNode = fog(water, rangeFogFactor(fluid.near, fluid.far).mul(0.92));

const loader = new GLTFLoader(); loader.setMeshoptDecoder(MeshoptDecoder);
const plain = (g) => { const q = new THREE.BufferGeometry(); q.setIndex(g.index); for (const k of ['position', 'normal', 'color']) { const a = g.attributes[k]; if (!a) continue;   // compressed whole numbers -> real ones
  const f = new Float32Array(a.count * 3); for (let i = 0; i < a.count; i++) { f[i * 3] = a.getX(i); f[i * 3 + 1] = a.getY(i); f[i * 3 + 2] = a.getZ(i); } q.setAttribute(k, new THREE.BufferAttribute(f, 3)); } return q; };
function unpack(raw, { min, size }) {                                                    // 3 x 16 bit place, 3 x 8 bit direction, 8 bit scale
  const b = new DataView(raw), n = raw.byteLength / 10, d = new Float32Array(n * 8);
  for (let i = 0; i < n; i++) { const o = i * 10, w = i * 8; for (let k = 0; k < 3; k++) d[w + k] = min[k] + b.getUint16(o + k * 2, true) / 65535 * size[k];
    let x = b.getInt8(o + 6), y = b.getInt8(o + 7), z = b.getInt8(o + 8); const l = Math.hypot(x, y, z) || 1; x /= l; y /= l; z /= l;
    if (z < -0.9999) d[w + 3] = 1; else { const s = 1 / Math.hypot(x, y, 1 + z); d[w + 3] = -y * s; d[w + 4] = x * s; d[w + 6] = (1 + z) * s; } d[w + 7] = b.getUint8(o + 9) / 255 * 2; }
  return d; }
// the strong colour of a structure, the same at every size; cut faces of membranes lighter, of fillings darker
const paint = (part, name, cap) => { const k = `${part}.${name.split('.').pop()}`, c = palette[k]; return c ? { colour: c, cap: palette[k + '_cap'] || (cap === 'filling' ? c.map((x) => x * 0.34) : cap === 'membrane' ? c.map((x, i) => x * 0.55 + [0.40, 0.35, 0.27][i]) : c) } : null; };
const rough = ({ bump: b, cap }) => b ? { grain: b.scale_per_unit, bump: Math.min(1.6, b.height_units * b.scale_per_unit / 0.35), capBump: cap === 'membrane' ? 0.12 : Math.min(1.2, b.height_units * b.scale_per_unit / 0.35) } : {};
// slow graphics chips: first fewer triangles and no fine grain, then fewer dots
const chip = (() => { try { const g = document.createElement('canvas').getContext('webgl2', { powerPreference: 'high-performance' }), x = g.getExtension('WEBGL_debug_renderer_info'), n = g.getParameter(x ? x.UNMASKED_RENDERER_WEBGL : g.RENDERER); g.getExtension('WEBGL_lose_context')?.loseContext(); return n; } catch { return ''; } })();
const weak = /intel|uhd|iris|adreno|mali|powervr|swiftshader|microsoft basic/i.test(chip) || innerWidth < 700;
let effort = +(query.get('effort') || (weak ? 0.45 : 1)), sharp = +(query.get('sharp') || (weak ? 0.75 : 1)); fine.value = query.has('fine') ? +query.get('fine') : weak ? 0 : 1; quality.cheap = query.has('cheap') ? query.get('cheap') !== '0' : weak; if (quality.cheap) { rim.visible = fill.visible = false; scene.environmentIntensity = 0.70; }
const cache = new Map(); let now = null, busy = false;
async function load(name) {
  if (cache.has(name)) return cache.get(name);
  const at = `parts/${name}/`, info = await (await fetch(at + name + '.json')).json(), g = new THREE.Group(), glb = await loader.loadAsync(at + (info.file || name + '.glb')), found = {};
  glb.scene.updateMatrixWorld(true);
  glb.scene.traverse((o) => { if (o.isMesh) { const q = plain(o.geometry); q.applyMatrix4(o.matrixWorld); if (!q.attributes.normal) q.computeVertexNormals(); found[o.name] = found[o.name.replace(/[._]/g, '')] = q; } });
  const pick = (n) => found[n] || found[n.replace(/[._]/g, '')];
  const box = new THREE.Box3();
  for (const l of info.layers) { const q = pick(l.name); if (!q) { console.warn('missing layer', l.name); continue; }
    if (l.shrink) { const a = q.attributes.position.array, n = q.attributes.normal.array; for (let i = 0; i < a.length; i++) a[i] -= n[i] * l.shrink; }          // a filling ends just before the walls around it
    const m = new THREE.Mesh(q, tissue({ show: paint(name, l.name, l.cap), colour: l.colour, cap: l.cap_colour, em_grey: l.em_grey, grain: 5, ...(l.look || {}), ...rough(l), recess: l.recess || 0, first: ['filling', 'protein', 'fluid'].includes(l.cap), shade: !!q.attributes.color })); m.name = l.name; m.userData.density = density(l.em_grey); m.castShadow = m.receiveShadow = true; if (l.only_micro) { m.visible = false; m.castShadow = false; m.userData.onlyMicro = true; } if (l.until || l.from) { m.userData.until = l.until || Infinity; m.userData.from = l.from || 0; } g.add(m); q.computeBoundingBox(); box.union(q.boundingBox); }
  const crowdList = [], swarms = [], files = {};
  const rest = async () => { for (const i of info.instances || []) { const q = pick(i.mesh); if (!q) { console.warn('missing mesh', i.mesh); continue; }
    const raw = await (files[i.file] ||= fetch(at + i.file).then((r) => r.arrayBuffer())), data = i.packed ? unpack(raw, i.packed) : new Float32Array(raw);
    const make = i.tile ? many : swarm, o = make(q, data, { show: paint(name, i.name), colour: i.colour || 'bone', em_grey: i.em_grey ?? 0.4, bump: 0, grain: i.grain || 12, ...(i.look || {}) }, { spin: i.spin === true ? 0.05 : +i.spin || 0, shake: i.shake ?? 0, tile: i.tile || 0, sunk: i.sunk || 0, whole: !!i.whole, far: i.mesh_far && pick(i.mesh_far), farAt: (i.far_beyond_units || 0) * (i.tile ? 1 : lod), dot: i.mesh_dot && pick(i.mesh_dot), dotAt: i.dot_beyond_units || 0, near: i.near || 0, shade: i.shade ? new Uint8Array(await (await fetch(at + i.shade)).arrayBuffer()) : null });
    o.name = i.name; const thick = density(i.em_grey ?? 0.4, { copies: true, inside: i.inside_grey ?? 0.7 }); g.add(o);
    for (const c of o.children) { c.userData.density = thick; c.castShadow = !!i.shadow; c.userData.near = i.near || 0; c.userData.crowd = i.crowd !== false; if (i.tile) crowdList.push(c); } if (!i.tile) { o.userData.all = i.crowd === false; swarms.push(o); } if (now === part) { $('crowd').parentNode.hidden = false; seen = ''; setCrowd(); } await new Promise((r) => setTimeout(r)); } await warm(renderer, scene, camera, g).catch((e) => console.warn('warm', e)); part.whole = true; seen = ''; if (now === part) requestAnimationFrame(() => { if (!state.micro) micro.value = 0.0035; }); };   // one invisible microscope picture, so its first use does not stutter
  const size = box.getSize(new THREE.Vector3()).length(), part = { name, info, group: g, box, size, centre: box.getCenter(new THREE.Vector3()), crowdList, swarms };
  cache.set(name, part); part.filling = rest().catch((e) => console.error(e)); return part;   // the body shows at once, the crowd fills in
}

const state = { cut: 0, tilt: 0, turn: 0, micro: 0, crowd: 1 }, ease = (x) => x * x * x * (x * (6 * x - 15) + 10);
let trip = null;
const tall = (view) => view === now.info.views?.[0] ? Math.min(3.6, 1.6 * innerHeight / innerWidth) : 1.45;       // a tall screen: step back until the whole part fits across
function go(view, seconds = 2.8) {                                                    // one smooth move of camera and cut to a named view
  const c = now.centre, s = now.size, target = new THREE.Vector3(...(view.target || c.toArray())), to = new THREE.Vector3(...(view.position || [c.x + s * 0.30, c.y + s * 0.26, c.z + s * 1.12])); if (innerWidth < innerHeight) to.sub(target).multiplyScalar(tall(view)).add(target);
  const end = { cut: 0, tilt: state.tilt, turn: state.turn };
  if (view.cut) { const n = new THREE.Vector3(...view.cut.normal).normalize(), h = now.box.getSize(new THREE.Vector3()).multiplyScalar(0.5), reach = Math.abs(n.x) * h.x + Math.abs(n.y) * h.y + Math.abs(n.z) * h.z;
    end.tilt = Math.asin(n.y) * 180 / Math.PI; end.turn = Math.atan2(n.x, n.z) * 180 / Math.PI; end.cut = (1.02 - (n.dot(new THREE.Vector3(...view.cut.point)) - n.dot(c)) / reach) / 2.04; if (state.cut < 0.01) { state.tilt = end.tilt; state.turn = end.turn; state.cut = 0.001; } }
  if (state.micro && !view.cut) end.cut = now.info.micro_cut ?? 0.5;                          // the microscope needs a slice to look at
  while (end.turn - state.turn > 180) state.turn += 360; while (end.turn - state.turn < -180) state.turn -= 360;
  const from = camera.position.clone().sub(controls.target), toward = to.clone().sub(target), a = new THREE.Spherical().setFromVector3(from), b = new THREE.Spherical().setFromVector3(toward); while (b.theta - a.theta > Math.PI) b.theta -= 2 * Math.PI; while (b.theta - a.theta < -Math.PI) b.theta += 2 * Math.PI;
  hidden = view.hide || []; seen = ''; for (const o of now.group.children) if (o.isMesh) o.visible = !o.userData.onlyMicro && !(view.hide || []).includes(o.name);
  trip = { t0: performance.now(), ms: seconds * 1000, a, b, t: controls.target.clone(), target, fov: camera.fov, fov1: view.fov || 32, s: { ...state }, end, name: view.name }; mark(view.name);
}
function travel() {
  if (!trip) return; const x = Math.min(1, (performance.now() - trip.t0) / trip.ms), k = ease(x), L = (p, q) => p + (q - p) * k, { a, b, s, end } = trip;
  controls.target.lerpVectors(trip.t, trip.target, k); camera.position.setFromSpherical(new THREE.Spherical(Math.exp(L(Math.log(a.radius), Math.log(b.radius))), L(a.phi, b.phi), L(a.theta, b.theta))).add(controls.target); camera.fov = L(trip.fov, trip.fov1); camera.updateProjectionMatrix();
  for (const q of ['cut', 'tilt', 'turn']) { state[q] = L(s[q], end[q]); $(q).value = state[q]; } setCut(); if (x >= 1) { if (state.cut < 0.002) state.cut = 0; trip = null; setCut(); }
}
const mark = (name) => document.querySelectorAll('#views button').forEach((b) => b.setAttribute('aria-pressed', b.dataset.v === name));
const lod = +(query.get('lod') || 2);
function setCut() {
  if (!now) return; const n = new THREE.Vector3(0, 0, 1).applyEuler(new THREE.Euler(-state.tilt * Math.PI / 180, state.turn * Math.PI / 180, 0, 'YXZ')), h = now.box.getSize(new THREE.Vector3()).multiplyScalar(0.5);
  const reach = Math.abs(n.x) * h.x + Math.abs(n.y) * h.y + Math.abs(n.z) * h.z; cut.n.value.copy(n); cut.d.value = n.dot(now.centre) + reach * (state.cut <= 0.001 && !state.micro ? 1e3 : 1.02 - state.cut * 2.04);
}
async function show(name) {
  if (busy) return; busy = true; const row = PARTS.find((p) => p[0] === name) || [name, name, '']; $('line').innerHTML = `<b>${row[1]}</b>${row[2]}`;
  try { const part = await load(name); if (now) scene.remove(now.group); now = part; scene.add(part.group); trip = null; Object.assign(state, { cut: state.micro ? part.info.micro_cut ?? 0.5 : 0, tilt: 0, turn: 0 }); for (const q of ['cut', 'tilt', 'turn']) $(q).value = state[q]; for (const o of part.group.children) o.visible = !o.userData.onlyMicro;
    $('views').replaceChildren(...(part.info.views || []).map((w) => { const b = document.createElement('button'); b.textContent = w.name[0].toUpperCase() + w.name.slice(1); b.dataset.v = w.name; b.onclick = () => go(w); return b; })); if (part.info.views) mark(part.info.views[0].name);
    const v = (part.info.views || [])[0], c = part.centre, s = part.size; camera.fov = v?.fov || 32;
    controls.target.set(...(v?.target || c.toArray())); camera.position.set(...(v?.position || [c.x + s * 0.30, c.y + s * 0.26, c.z + s * 1.12])); if (innerWidth < innerHeight) camera.position.sub(controls.target).multiplyScalar(tall(v)).add(controls.target);
    camera.near = s / 4000; camera.far = s * 12; camera.updateProjectionMatrix(); controls.minDistance = s / 200; controls.maxDistance = s * 4;
    setLight(LIGHT[name] || LIGHT.part); drift.size.value = s * (part.info.drift ?? 0.0014); drift.waves.value = 5 / s; slice.value = (part.info.slice_nm || 50) / part.info.nm_per_unit; gain.value = part.info.stain || 1; grit.value = part.info.grit || 0; tint.value.set(...(part.info.tint || [1, 1, 1])); em.textContent = part.info.micro_name || 'Microscope view'; const far = camera.position.distanceTo(controls.target); fluid.near.value = far * 0.75; fluid.far.value = far + s * 1.6;
    camera.lookAt(controls.target); aim(0, true);
    const k = key.shadow.camera; k.left = k.bottom = -s * 0.55; k.right = k.top = s * 0.55; k.near = s * 0.3; k.far = s * 3; k.updateProjectionMatrix(); key.shadow.normalBias = s * 0.0006;
    document.querySelectorAll('#parts button').forEach((b) => b.setAttribute('aria-pressed', b.dataset.p === name)); setCut(); setCrowd(); $('tools').hidden = false; $('crowd').parentNode.hidden = !part.crowdList.length && !part.swarms.length; document.title = `Inside You: ${row[1]}`;
  } catch (e) { console.error(e); $('line').innerHTML = `<b>${row[1]}</b>This part is not ready yet.`; } busy = false; }
let seen = '', hidden = [];
const setCrowd = () => { if (now) { camera.updateMatrixWorld(); const key = [now.name, ...camera.matrixWorld.elements, camera.fov, camera.aspect, cut.d.value, ...cut.n.value, state.crowd, effort, micro.value > 0.01].join(); if (key !== seen) { seen = key; thin.value = effort; for (const o of now.group.children) if (o.userData.until) { const d = o.geometry.boundingBox.distanceToPoint(camera.position); o.visible = !hidden.includes(o.name) && d < o.userData.until * effort ** 0.5 && d >= o.userData.from * effort ** 0.5; }
    for (const g of now.swarms) g.userData.pick(camera, g.userData.all ? 1 : state.crowd, state.micro || micro.value > 0.01 ? slice.value : 0); } setTiles(); } };
const setTiles = () => now.crowdList.forEach((o) => {                         // far tiles show fewer copies than near ones
  const u = o.userData, s = o.geometry.boundingSphere, far = Math.max(1e-6, camera.position.distanceTo(s.center) - s.radius), high = s.center.dot(cut.n.value) - cut.d.value;
  if (high - s.radius > 0 || (u.sunk && high + s.radius < -Math.max(u.sunk + u.r * 1.2, state.micro || micro.value > 0.01 ? slice.value : 0)) || (u.to && far > u.to * effort) || (u.from && far <= u.from * effort)) { o.visible = false; return; }
  const part = o.userData.near ? Math.min(1, Math.max(0.10 + 0.28 * effort, (o.userData.near * effort / far) ** 1.5)) : 1;
  const n = Math.round(o.userData.full * part * (o.userData.crowd ? state.crowd : 1)); o.geometry.instanceCount = n; o.visible = n > 0; });

for (const [p, label] of PARTS) { const b = document.createElement('button'); b.textContent = label; b.dataset.p = p; b.onclick = () => show(p); $('parts').append(b); }
const slider = (label, id, min, max, step, f) => { const l = document.createElement('label'); l.innerHTML = `${label}<input type="range" id="${id}" min="${min}" max="${max}" step="${step}" value="${state[id]}">`; l.lastChild.oninput = (e) => { trip = null; state[id] = +e.target.value; f(); }; $('tools').append(l); };
slider('Cut', 'cut', 0, 1, 0.001, setCut); slider('Tilt', 'tilt', -90, 90, 1, setCut); slider('Turn', 'turn', -180, 180, 1, setCut); slider('Crowd', 'crowd', 0, 1, 0.01, setCrowd);
const em = document.createElement('button'); em.textContent = 'Microscope view'; em.setAttribute('aria-pressed', 'false');
em.onclick = () => { state.micro = 1 - state.micro; em.setAttribute('aria-pressed', !!state.micro); const at = now.info.micro_cut ?? 0.5; if (state.micro && state.cut < 0.02) { state.cut = at; $('cut').value = at; setCut(); } else { if (state.cut <= 0.011) { state.cut = 0; $('cut').value = 0; } setCut(); } }; $('tools').append(em);

const natColours = document.createElement('button'); natColours.textContent = 'Realistic colors'; natColours.setAttribute('aria-pressed', natural); natColours.onclick = () => { natural = !natural; natColours.setAttribute('aria-pressed', natural); }; $('tools').append(natColours);

const nice = (x) => { const e = 10 ** Math.floor(Math.log10(x)), m = x / e; return (m >= 5 ? 5 : m >= 2 ? 2 : 1) * e; };
function scaleBar() { if (!now) return; const far = camera.position.distanceTo(controls.target), nm = 2 * far * Math.tan(camera.fov * Math.PI / 360) / innerHeight * now.info.nm_per_unit, n = nice(nm * innerWidth * 0.14); $('scale').innerHTML = `${n >= 1000 ? n / 1000 + ' µm' : n + ' nm'}<i style="width:${n / nm}px"></i>`; }
                                                                      // slow graphics chips draw fewer dots, step by step
function size() { renderer.setPixelRatio(Math.min(devicePixelRatio, query.get('dpr') ? +query.get('dpr') : 2) * sharp); renderer.setSize(innerWidth, innerHeight, false); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); }
addEventListener('resize', size); size();
const frames = []; let slow = 0, lastCheck = 0; canvas.addEventListener('pointerdown', () => { trip = null; mark(''); }); canvas.addEventListener('wheel', () => { trip = null; mark(''); }, { passive: true }); $('fps').hidden = !query.has('fps'); if (query.has('clean')) for (const id of ['left', 'low', 'scale']) $(id).style.display = 'none';
let turnNo = 0, cutWas = '';
renderer.setAnimationLoop((t) => { turnNo++; const cutNow = `${now?.name} ${cut.d.value} ${cut.n.value.x} ${cut.n.value.y} ${now?.whole}`; if (cutNow !== cutWas || turnNo % (effort > 0.7 ? 4 : 45) === 0) { key.shadow.needsUpdate = true; cutWas = cutNow; }                 // slow drift: shadows every fourth picture are enough
  { const to = natural ? 0 : 1; if (vivid.value !== to) { const step = Math.min(0.1, (t - (frames.at(-1) ?? t)) / 1000) / 0.6; vivid.value = to > vivid.value ? Math.min(to, vivid.value + step) : Math.max(to, vivid.value - step); setLight(light); } }
  travel(); controls.update(); aim(Math.min(0.1, (t - (frames.at(-1) ?? t)) / 1000)); if (now) { const far = camera.position.distanceTo(controls.target), near = far * 0.012, end = far + now.size * 2.5; if (Math.abs(near / camera.near - 1) > 0.02 || Math.abs(end / camera.far - 1) > 0.02) { camera.near = near; camera.far = end; camera.updateProjectionMatrix(); } pixel.value = 2 * Math.tan(camera.fov * Math.PI / 360) / canvas.height; } setCrowd(); micro.value += (state.micro - micro.value) * (1 - Math.exp(-Math.min(0.1, (t - (frames.at(-1) ?? t)) / 1000) * 7)); if (Math.abs(state.micro - micro.value) < 0.002) micro.value = state.micro; renderer.render(scene, camera); drawMicro(renderer, scene, camera);
  if (t - lastCheck > 1000 && !query.has('dpr') && document.visibilityState === 'visible') { const rate = frames.length; lastCheck = t; slow = window.ready && rate < 38 ? slow + 1 : 0; if (slow >= 2 && effort > 0.3) { effort = Math.max(0.3, effort * 0.6); fine.value = 0; slow = 0; seen = ''; } else if (slow >= 2 && sharp > 0.5) { sharp = Math.max(0.5, sharp * Math.max(0.7, Math.sqrt(rate / 50))); slow = 0; size(); } }
  frames.push(t); while (frames[0] < t - 1000) frames.shift(); if (turnNo % 6 === 0) scaleBar(); if (turnNo % 12 === 0) { $('fps').textContent = `${frames.length} pictures a second, ${renderer.backend.isWebGPUBackend ? 'WebGPU' : 'WebGL 2'}, ${canvas.width} x ${canvas.height}`; } });
window.inside = { normal: () => cut.n.value.clone(), show, go, get sharp() { return sharp; }, get effort() { return effort; }, chip, state, setCut, setCrowd, camera, controls, renderer, frames, cache, micro, get now() { return now; } };
await show(query.get('part') || 'neuron'); window.shown = performance.now(); await now?.filling; window.ready = true;
