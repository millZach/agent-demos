// Things in the air and on the surfaces: what reacts to the board.
//   air: dust in the light, the lamp's beam, puffs thrown by landings and stops, falling grains under a grind.
//   surfaces: the board's soft contact shadow, marks that stay, a glint on bare metal.
// Every pool has a fixed size and is written in place; nothing is made while playing.
// Air is drawn into the lens's own half-size picture (post.js), so it blurs, glows and hides behind things by the same numbers.
// Settings for each look are the `fx` entry of looks.js, merged over AIR below.
import * as THREE from 'three';
import { CHASE } from './rig.js';
import * as S from './fx-shaders.js';
import { FULL_VERT } from './lens-shaders.js';

export const AIR = {
  dust: 160, // motes in the air round the camera
  motes: { size: 0.00022, light: 0.10, forward: 0.6, drift: 0.006 },
  haze: 0, // strength of the visible beam, 0 for none
  beam: { gather: 0.9, forward: 0.6, top: 0.6, narrow: 14, reach: 0.65, steps: 14 }, // gather, narrow: how much of the light keeps to the middle of the beam and how tight that is
  puff: { thick: 0.30, color: '#d8c8b0', fill: 0.10 },
  bulbs: { light: 0, size: 0.004, model: 0.12 }, // round out-of-focus discs of the small lights, exact rather than sampled. model: how bright the bulbs themselves stay under them
  marks: 1,
  contact: 0.8,
  glint: 1,
  lamp: 1, // multiplies the world's key light; 0 turns it off
  room: 1, // multiplies every other light in the room, the baked light with it
  sky: null, // multiplies what is seen past the desk; left out, it follows room
  fill: null, // { color, power, at: [side, up, ahead], fall, least }: a soft light without shadows that goes with the board and comes up where the key does not reach. least: the share of it that stays on under the key, so the shaded side of a finger is still skin
  torch: null, // a light mounted on the camera, which then casts the shadows
};
const TORCH = { color: '#fff4e2', power: 0.35, angle: 58, soft: 0.8, fall: 1.6, at: [-0.05, 0.055, 0.02], aim: [0.01, -0.06, -0.3], size: 2048 };
const PUFFS = 200, MARKS = 360, GUSTS = 4;
const CELLS_X = 9, CELLS_Z = 15, REACH_X = 0.036, REACH_Z = 0.072; // the patch of surface the contact shadow is laid on
const VMAX = 0.52;

const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const smooth = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
const rnd = (a, b) => a + Math.random() * (b - a);

/** A quad drawn many times; attrs: name -> floats each. */
function quads(count, attrs) {
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute([-0.5, -0.5, 0, 0.5, -0.5, 0, 0.5, 0.5, 0, -0.5, 0.5, 0], 3));
  g.setIndex([0, 1, 2, 0, 2, 3]);
  for (const [name, n] of Object.entries(attrs)) g.setAttribute(name, new THREE.InstancedBufferAttribute(new Float32Array(count * n), n).setUsage(THREE.DynamicDrawUsage));
  g.instanceCount = count;
  return g;
}

/** The small visible lights: world.bulbs if the park names them, otherwise the middle of each bulb in its model. */
function findBulbs(scene, world) {
  if (world.bulbs?.length) return world.bulbs.map((q) => { const p = q.position ?? q.pos ?? q, a = Array.isArray(p) ? p : [p.x, p.y, p.z]; return { x: a[0], y: a[1], z: a[2], color: q.color ?? '#ffc88a', power: q.power ?? 1 }; });
  const found = [], v = new THREE.Vector3();
  scene.traverse((m) => {
    if (m.material?.name !== 'fairy_light') return;
    m.updateWorldMatrix(true, false);
    const p = m.geometry.attributes.position;
    for (let i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld);
      const near = found.find((q) => Math.hypot(q.x / q.n - v.x, q.y / q.n - v.y, q.z / q.n - v.z) < 0.012);
      if (near) { near.x += v.x; near.y += v.y; near.z += v.z; near.n++; } else found.push({ x: v.x, y: v.y, z: v.z, n: 1 });
    }
  });
  return found.map((q) => ({ x: q.x / q.n, y: q.y / q.n, z: q.z / q.n, color: '#ffb46a', power: 0.55 + 0.9 * Math.abs(Math.sin(q.x * 917 + q.z * 613)) }));
}

/** on(event): something the board did (the list is in skate.js). update(dt): once per simulation step. */
export function buildFx({ scene, camera, renderer, world, board, skater, look }) {
  const o = look.fx ?? {};
  const set = { ...AIR, ...o, motes: { ...AIR.motes, ...o.motes }, beam: { ...AIR.beam, ...o.beam }, puff: { ...AIR.puff, ...o.puff }, bulbs: { ...AIR.bulbs, ...o.bulbs } };
  const lens = scene.userData.lens; // set by post.js; without it (?dof=0) only the surfaces are drawn
  const terrain = skater.terrain, info = board.info;
  let time = 0;

  // --- light: the look's key, or a torch on the camera
  const a = new THREE.Vector3(), b = new THREE.Vector3();
  const undo = []; // puts back what is changed here on things that belong to others, for dispose()
  const change = (thing, name, value) => { const was = thing[name]; undo.push(() => { thing[name] = was; }); thing[name] = value; };
  let key = world.lamp ?? null;
  if (key && set.lamp !== 1) { change(key, 'intensity', key.intensity * set.lamp); if (set.lamp === 0) { change(key, 'visible', false); change(key, 'castShadow', false); } }
  change(scene, 'backgroundIntensity', scene.backgroundIntensity * (set.sky ?? set.room));
  if (set.room !== 1) {
    change(scene, 'environmentIntensity', scene.environmentIntensity * set.room);
    scene.traverse((q) => { if (q.isLight && q !== key) change(q, 'intensity', q.intensity * set.room); });
  }
  let torch = null;
  if (set.torch) {
    const T = { ...TORCH, ...set.torch };
    if (key) change(key, 'castShadow', false); // one light with shadows is all a phone should pay for
    torch = new THREE.SpotLight(T.color, T.power * (look.cam?.back ?? CHASE.back) ** T.fall, 0, THREE.MathUtils.degToRad(T.angle), T.soft, T.fall);
    torch.castShadow = true;
    torch.shadow.mapSize.set(T.size, T.size);
    torch.shadow.camera.near = 0.03; torch.shadow.camera.far = 2.2;
    torch.shadow.bias = -0.0006; torch.shadow.normalBias = 0.0008; torch.shadow.radius = 1.6;
    torch.userData.at = new THREE.Vector3(...T.at); torch.userData.aim = new THREE.Vector3(...T.aim);
    scene.add(torch, torch.target);
    key = torch;
  }
  let fill = null;
  if (set.fill) {
    const F = { color: '#ffb676', power: 0.2, at: [0.1, 0.3, 0.1], fall: 1.5, least: 0.12, ...set.fill };
    fill = new THREE.PointLight(F.color, F.power, 0, F.fall);
    fill.userData.look = F;
    scene.add(fill);
  }
  const placeFill = (dt) => {
    if (!fill) return;
    const F = fill.userData.look, p = board.root.position, s = Math.sin(skater.heading), c = Math.cos(skater.heading);
    // it stays on the wall's side of the board (z below zero) whichever way the board goes
    fill.position.set(p.x - s * F.at[2] + F.at[0] * 0.3, p.y + F.at[1], p.z - c * F.at[2] - F.at[0]);
    let dark = 1;
    if (key && key.visible && key !== torch) {
      a.subVectors(p, key.position); const far = a.length();
      b.subVectors(key.target.position, key.position).normalize();
      dark = 1 - smooth(Math.cos(key.angle), Math.cos(key.angle * (1 - key.penumbra * 0.8)), a.dot(b) / far);
    }
    const want = F.power * (F.least + (1 - F.least) * dark);
    fill.intensity += (want - fill.intensity) * (dt ? 1 - Math.exp(-dt * 3) : 1);
  };
  const placeTorch = () => {
    if (!torch) return;
    camera.updateMatrixWorld();
    torch.position.copy(torch.userData.at).applyMatrix4(camera.matrixWorld);
    torch.target.position.copy(torch.userData.aim).applyMatrix4(camera.matrixWorld);
    torch.updateMatrixWorld(); torch.target.updateMatrixWorld();
  };

  const keyU = {
    tKey: { value: null }, uKeyMatrix: { value: new THREE.Matrix4() }, uKeyPos: { value: new THREE.Vector3() }, uKeyDir: { value: new THREE.Vector3(0, -1, 0) },
    uKeyCone: { value: new THREE.Vector4(0, 0.1, 0, 0) }, uKeyColor: { value: new THREE.Vector3() },
  };
  const beamDir = new THREE.Vector3(0, -1, 0);
  function syncKey() {
    if (!key) return;
    a.setFromMatrixPosition(key.matrixWorld); b.setFromMatrixPosition(key.target.matrixWorld);
    keyU.uKeyPos.value.copy(a);
    keyU.uKeyDir.value.subVectors(b, a).normalize();
    const way = torch ? null : world.lampHead?.direction; // the lamp head, when the park says which way it points
    if (way) beamDir.set(...(Array.isArray(way) ? way : [way.x, way.y, way.z])).normalize(); else beamDir.copy(keyU.uKeyDir.value);
    keyU.uKeyColor.value.set(key.color.r, key.color.g, key.color.b).multiplyScalar(key.visible ? key.intensity : 0);
    const map = key.castShadow ? key.shadow?.map : null;
    keyU.tKey.value = map?.depthTexture ?? null;
    if (map) keyU.uKeyMatrix.value.copy(key.shadow.matrix);
    if (key.isSpotLight) keyU.uKeyCone.value.set(Math.cos(key.angle), Math.cos(key.angle * (1 - key.penumbra)), 0, map ? 1 : 0);
    else keyU.uKeyCone.value.set(-1, -1, 1, map ? 1 : 0);
  }

  // --- the air
  const air = lens?.air ?? null;
  const gusts = { uGust: { value: Array.from({ length: GUSTS }, () => new THREE.Vector4(0, 0, 0, 99)) }, uGustPower: { value: new Array(GUSTS).fill(0) } };
  let gustAt = 0, beam = null, dust = null, puffs = null, puffAt = 0;
  const focus = new THREE.Vector3(), unproject = new THREE.Matrix4(), forward = new THREE.Vector3(), mid = new THREE.Vector3();
  if (air) {
    const L = lens.uniforms, tNoise = L.tNoise;
    const airMaterial = (vertexShader, fragmentShader, uniforms, over) => new THREE.ShaderMaterial({
      glslVersion: THREE.GLSL3, vertexShader, fragmentShader, uniforms: { ...L, ...keyU, ...uniforms }, depthTest: false, depthWrite: false, transparent: true,
      blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: over ? THREE.OneMinusSrcAlphaFactor : THREE.OneFactor,
    });
    const add = (geometry, material, order) => {
      const m = new THREE.Mesh(geometry, material);
      m.frustumCulled = false; m.renderOrder = order; m.matrixAutoUpdate = false;
      air.add(m);
      return m;
    };
    if (set.haze > 0) {
      const tri = new THREE.BufferGeometry();
      tri.setAttribute('position', new THREE.Float32BufferAttribute([-1, 3, 0, -1, -1, 0, 3, -1, 0], 3));
      tri.setAttribute('uv', new THREE.Float32BufferAttribute([0, 2, 0, 0, 2, 0], 2));
      beam = add(tri, airMaterial(S.BEAM_VERT, S.BEAM_FRAG, {
        uUnproject: { value: unproject }, uForward: { value: forward }, uHaze: { value: set.haze },
        uBeam: { value: new THREE.Vector4(set.beam.gather, set.beam.forward, set.beam.top, set.beam.narrow) }, uBeamDir: { value: beamDir }, uReach: { value: set.beam.reach }, uSteps: { value: set.beam.steps },
      }), 0);
    }
    if (set.dust > 0) {
      const g = quads(set.dust, { aSeed: 4 });
      const seed = g.attributes.aSeed.array;
      for (let i = 0; i < seed.length; i++) seed[i] = Math.random();
      dust = add(g, airMaterial(S.DUST_VERT, S.DUST_FRAG, {
        ...gusts, uBox: { value: new THREE.Vector3(0.62, 0.27, 0.62) }, uMid: { value: mid },
        uDust: { value: new THREE.Vector4(set.motes.size, set.motes.light, set.motes.forward, set.motes.drift) },
      }), 2);
    }
    const bulbs = findBulbs(scene, world);
    if (bulbs.length && lens.dof && set.bulbs.light > 0) {
      // left at full strength they would be spread a second time by the blur, into white blobs
      const dimmed = new Set();
      scene.traverse((m) => { if (/^(fairy_light|bulb)/.test(m.material?.name ?? '') && !dimmed.has(m.material)) { dimmed.add(m.material); change(m.material, 'emissiveIntensity', m.material.emissiveIntensity * set.bulbs.model); } });
      const g = quads(bulbs.length, { aBulb: 4, aTint: 3 }), c = new THREE.Color();
      bulbs.forEach((q, i) => { g.attributes.aBulb.setXYZW(i, q.x, q.y, q.z, q.power); c.set(q.color); g.attributes.aTint.setXYZ(i, c.r, c.g, c.b); });
      add(g, airMaterial(S.BULB_VERT, S.BULB_FRAG, { uBulb: { value: new THREE.Vector4(set.bulbs.light, set.bulbs.size, lens.dof.rim, lens.dof.lemon) } }), 0.5);
    }
    const g = quads(PUFFS, { aFrom: 4, aMove: 4, aLook: 4, aMore: 4 });
    g.attributes.aFrom.array.fill(-99);
    const c = new THREE.Color(set.puff.color);
    puffs = add(g, airMaterial(S.PUFF_VERT, S.PUFF_FRAG, {
      uPuffColor: { value: new THREE.Vector3(c.r, c.g, c.b) }, uPuffFill: { value: new THREE.Vector3(1, 0.95, 0.88).multiplyScalar(set.puff.fill) },
    }, true), 1);
    air.onBeforeRender = () => {
      syncKey();
      unproject.multiplyMatrices(camera.matrixWorld, camera.projectionMatrixInverse);
      camera.getWorldDirection(forward);
    };
  }

  /** One puff (fall 0) or one grain (fall 1). */
  function throwDust(x, y, z, vx, vy, vz, life, size0, size1, thick, fall, floor, tone) {
    if (!puffs) return;
    const t = puffs.geometry.attributes, i = puffAt;
    puffAt = (puffAt + 1) % PUFFS;
    t.aFrom.setXYZW(i, x, y, z, lens.uniforms.uTime.value + 0.001); t.aMove.setXYZW(i, vx, vy, vz, life);
    t.aLook.setXYZW(i, size0, size1, thick, fall); t.aMore.setXYZW(i, floor, tone, Math.random(), 0);
    t.aFrom.needsUpdate = t.aMove.needsUpdate = t.aLook.needsUpdate = t.aMore.needsUpdate = true;
  }
  function gust(x, y, z, power) {
    gusts.uGust.value[gustAt].set(x, y, z, 0); gusts.uGustPower.value[gustAt] = power;
    gustAt = (gustAt + 1) % GUSTS;
  }

  // --- marks that stay
  const markGeo = quads(MARKS, { aAt: 4, aWay: 4, aKind: 4 });
  const multiply = { blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.ZeroFactor, blendDst: THREE.SrcColorFactor, transparent: true, depthWrite: false };
  const noise = lens?.uniforms.tNoise ?? { value: null };
  const marks = new THREE.Mesh(markGeo, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: S.MARK_VERT, fragmentShader: S.MARK_FRAG, uniforms: { tNoise: noise }, side: THREE.DoubleSide, ...multiply }));
  marks.frustumCulled = false; marks.matrixAutoUpdate = false; marks.renderOrder = 1;
  marks.visible = set.marks > 0 && !!noise.value;
  scene.add(marks);
  let markAt = 0;
  function mark(x, y, z, heading, slope, halfLength, halfWidth, strength, r, gr, bl) {
    const t = markGeo.attributes, i = markAt;
    markAt = (markAt + 1) % MARKS;
    t.aAt.setXYZW(i, x, y, z, halfLength); t.aWay.setXYZW(i, heading, slope, halfWidth, strength * set.marks); t.aKind.setXYZW(i, r, gr, bl, Math.random());
    t.aAt.needsUpdate = t.aWay.needsUpdate = t.aKind.needsUpdate = true;
  }

  // --- the contact shadow, laid over whatever the board is above
  const vx = CELLS_X + 1, vz = CELLS_Z + 1;
  const patch = new THREE.BufferGeometry();
  const pPos = new THREE.BufferAttribute(new Float32Array(vx * vz * 3), 3).setUsage(THREE.DynamicDrawUsage);
  const pKeep = new THREE.BufferAttribute(new Float32Array(vx * vz), 1).setUsage(THREE.DynamicDrawUsage);
  const pUv = new THREE.BufferAttribute(new Float32Array(vx * vz * 2), 2);
  const index = [];
  for (let j = 0; j < vz; j++) for (let i = 0; i < vx; i++) {
    pUv.setXY(j * vx + i, (i / CELLS_X * 2 - 1) * REACH_X, (j / CELLS_Z * 2 - 1) * REACH_Z);
    if (i < CELLS_X && j < CELLS_Z) { const n = j * vx + i; index.push(n, n + vx, n + 1, n + 1, n + vx, n + vx + 1); }
  }
  patch.setAttribute('position', pPos); patch.setAttribute('aKeep', pKeep); patch.setAttribute('uv', pUv); patch.setIndex(index);
  const contactU = {
    uContact: { value: new THREE.Vector4(0, set.contact, info.width / 2 - 0.002, info.length / 2 - 0.004) },
    uWheel: { value: new THREE.Vector3(info.wheelX, info.axles.truck_f[1], info.wheelRadius) },
  };
  const contact = new THREE.Mesh(patch, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: S.CONTACT_VERT, fragmentShader: S.CONTACT_FRAG, uniforms: contactU, side: THREE.DoubleSide, ...multiply }));
  contact.frustumCulled = false; contact.matrixAutoUpdate = false; contact.renderOrder = 2;
  contact.visible = set.contact > 0;
  scene.add(contact);
  function layContact() {
    const p = skater.pos, yaw = skater.heading + (skater.turnOff || 0), s = Math.sin(yaw), c = Math.cos(yaw);
    const ground = Math.max(0, skater.ground), tilt = skater.air ? 0 : Math.tan(skater.pitchT), slack = skater.air ? 0.02 : 0.009;
    const P = pPos.array, K = pKeep.array, Q = pUv.array;
    for (let i = 0, n = vx * vz; i < n; i++) {
      const lx = Q[i * 2], lz = Q[i * 2 + 1];
      const x = p.x + lx * c + lz * s, z = p.z - lx * s + lz * c;
      const h = terrain.height(x, z), want = ground - lz * tilt;
      const there = h > -0.5;
      P[i * 3] = x; P[i * 3 + 1] = there ? h + 0.0003 : ground; P[i * 3 + 2] = z;
      K[i] = there ? 1 - smooth(slack * 0.5, slack, Math.abs(h - want)) : 0; // not down the side of a step
    }
    pPos.needsUpdate = pKeep.needsUpdate = true;
    contactU.uContact.value.x = Math.max(0, board.root.position.y - ground);
  }

  // --- a glint under the truck on a metal rail
  const glintU = { uColor: { value: new THREE.Vector3() } };
  const glint = new THREE.Mesh(new THREE.PlaneGeometry(0.011, 0.011), new THREE.ShaderMaterial({
    glslVersion: THREE.GLSL3, vertexShader: FULL_VERT.replace('vec4( position.xy, 0.0, 1.0 )', 'projectionMatrix * modelViewMatrix * vec4( position, 1.0 )'), fragmentShader: S.GLINT_FRAG, uniforms: glintU,
    blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, transparent: true, depthWrite: false,
  }));
  glint.visible = false; glint.renderOrder = 3;
  scene.add(glint);

  // --- what a grind leaves: wear is remembered along each rail, so going over it again does not turn it black
  const STEP = 0.005;
  const rails = (terrain.rails ?? []).map((r) => {
    const ax = r.b[0] - r.a[0], az = r.b[1] - r.a[1], len = Math.hypot(ax, az);
    return { r, ax: ax / len, az: az / len, len, ya: r.ya ?? r.y, yb: r.yb ?? r.y, wear: new Float32Array(Math.ceil(len / STEP) + 1), head: Math.atan2(-ax, -az) };
  });
  let rail = skater.rail ? rails.find((q) => q.r === skater.rail.r) ?? null : null, lastU = null, grainT = 0, glow = 0; // a look may be swapped in the middle of a grind
  // where the board touches the rail, along its length: the trailing truck, one truck, or the middle of the deck
  const touching = (style, way) => { const a = info.axles.truck_f[1]; return style === 'board' ? 0 : style === 'five0' ? a : style === 'nose' ? -a : a * way; };
  function grindAlong(dt) {
    const s = Math.sin(skater.heading), c = Math.cos(skater.heading), v = skater.speed;
    const q = rail, style = skater.rail.style, back = touching(style, v >= 0 ? 1 : -1), slide = style === 'board';
    const tx = skater.pos.x + s * back, tz = skater.pos.z + c * back;
    const u = (tx - q.r.a[0]) * q.ax + (tz - q.r.a[1]) * q.az;
    const stone = q.r.kind !== 'rail';
    if (u > 0 && u < q.len) {
      if (lastU === null) lastU = u;
      if (Math.abs(u - lastU) >= STEP) {
        const m = (u + lastU) / 2, k = clamp(Math.round(m / STEP), 0, q.wear.length - 1), w = q.wear[k];
        const y = q.ya + (q.yb - q.ya) * m / q.len, slope = Math.atan2(q.yb - q.ya, q.len);
        const x = q.r.a[0] + q.ax * m, z = q.r.a[1] + q.az * m, half = Math.abs(u - lastU) * 0.62;
        if (w < 0.9) {
          q.wear[k] = Math.min(1, w + 0.3);
          if (stone) { // wax and worn concrete: two dark lines, and a pale scrape between; a deck leaves one wide smear
            mark(x + q.az * 0.0035, y + 0.0002, z - q.ax * 0.0035, q.head, slope, half, slide ? 0.0034 : 0.0016, 0.5 * (1 - w), -0.8, -0.78, -0.74);
            if (!slide) mark(x - q.az * 0.004, y + 0.0002, z + q.ax * 0.004, q.head, slope, half, 0.0011, 0.4 * (1 - w), 0.7, 0.72, 0.75);
          } else mark(x, y + 0.0003, z, q.head, slope, half, slide ? 0.0011 : 0.0008, 0.8 * (1 - w), 0.5, 0.75, 0.9); // paint rubbed toward bare metal
        }
        lastU = u;
      }
    } else lastU = null;
    grainT = Math.min(0.02, grainT + Math.abs(v) * dt);
    if (stone) {
      while (grainT > 0.0035) {
        grainT -= 0.0035;
        const side = Math.random() < 0.5 ? -1 : 1, gx = tx + c * side * rnd(0, 0.008), gz = tz - s * side * rnd(0, 0.008), y = skater.pos.y + 0.001;
        const floor = Math.max(0, terrain.height(gx + c * side * 0.02, gz - s * side * 0.02));
        // fine grains fall off the edge, and a thin haze trails behind
        throwDust(gx, y, gz, c * side * rnd(0.02, 0.09) - s * v * 0.25, rnd(0.0, 0.12), -s * side * rnd(0.02, 0.09) - c * v * 0.25, rnd(0.5, 1.1), rnd(0.00012, 0.0003), 0.0002, 0.9, 1, floor, 1.15);
        if (Math.random() < 0.4) throwDust(tx, y, tz, rnd(-0.02, 0.02) - s * v * 0.15, rnd(0.005, 0.03), rnd(-0.02, 0.02) - c * v * 0.15, rnd(0.5, 1.0), 0.002, rnd(0.008, 0.014), 0.16 * set.puff.thick / 0.3, 0, floor, 1.1);
      }
    } else if (!slide) {
      // the contact point catches the light in short flashes as the metal turns under it
      const f = 0.5 + 0.5 * Math.sin(u * 900) * Math.sin(u * 377 + 1.3);
      const lead = touching(style, v >= 0 ? -1 : 1), e = camera.matrixWorld.elements;
      const at = u + (s * q.ax + c * q.az) * (lead - back); // where the glinting truck is along the rail
      if (at < 0 || at > q.len) glow = 0; // off the end: nothing left to shine
      else glow += ((Math.abs(v) > 0.06 ? f * f * 1.6 : 0) - glow) * (1 - Math.exp(-dt * 45));
      glint.position.set(skater.pos.x + s * lead + e[8] * 0.004, skater.pos.y + 0.002, skater.pos.z + c * lead + e[10] * 0.004);
    }
  }

  /** Dust knocked up round the wheels. power 0..1.6; ahead pushes it the way the board was going. */
  function knockUp(power, ahead) {
    const s = Math.sin(skater.heading), c = Math.cos(skater.heading), p = skater.pos, ground = Math.max(0, skater.ground);
    const n = Math.round(5 + 9 * power), thick = set.puff.thick * clamp(power, 0.25, 1.3), drift = skater.speed * 0.35;
    for (let i = 0; i < n; i++) {
      const side = i % 2 ? 1 : -1, end = i % 4 < 2 ? -1 : 1;
      const lx = side * (info.wheelX + rnd(0, 0.004)), lz = end * info.axles.truck_f[1] + rnd(-0.006, 0.006);
      const out = rnd(0.05, 0.16) * (0.5 + power * 0.6), turn = Math.atan2(lz * 0.6, lx) + rnd(-0.5, 0.5);
      const dx = Math.cos(turn) * out, dz = Math.sin(turn) * out - ahead * rnd(0.05, 0.12);
      throwDust(p.x + lx * c + lz * s, ground + 0.0015, p.z - lx * s + lz * c, dx * c + dz * s - s * drift, rnd(0.008, 0.05) * power, -dx * s + dz * c - c * drift,
        rnd(0.4, 0.9), rnd(0.002, 0.004), rnd(0.012, 0.026) * (0.7 + 0.3 * power), thick * rnd(0.4, 1), 0, ground, 1);
      if (i < 10 * power) throwDust(p.x + lx * c + lz * s, ground + 0.001, p.z - lx * s + lz * c, (dx * c + dz * s) * 1.6 - s * drift, rnd(0.08, 0.3) * power, (-dx * s + dz * c) * 1.6 - c * drift,
        rnd(0.4, 0.8), rnd(0.0001, 0.00026), 0.00018, 0.8, 1, ground, 1.1);
    }
  }
  /** Four short rubs where the wheels hit. */
  function scuff(strength, slide) {
    if (skater.ground < 0) return;
    const yaw = skater.heading + (skater.turnOff || 0), s = Math.sin(yaw), c = Math.cos(yaw), p = skater.pos, slope = skater.pitchT;
    for (let i = 0; i < 4; i++) {
      const lx = (i % 2 ? 1 : -1) * info.wheelX, lz = (i < 2 ? -1 : 1) * info.axles.truck_f[1] + slide * 0.5;
      const x = p.x + lx * c + lz * s, z = p.z - lx * s + lz * c, h = terrain.height(x, z);
      if (h < -0.5 || Math.abs(h - (skater.ground - lz * Math.tan(slope))) > 0.004) continue;
      mark(x, h + 0.0003, z, yaw + rnd(-0.05, 0.05), slope, 0.003 + Math.abs(slide) * 0.5 + rnd(0, 0.002), 0.0017, strength * rnd(0.6, 1), -0.75, -0.78, -0.8);
    }
  }

  return {
    settings: set, torch, fill,
    /** Fixed pools, for the checks. */
    pools: { puffs: PUFFS, marks: MARKS, dust: set.dust },
    on(e) {
      if (e.type === 'land') {
        const k = e.impact;
        if (e.grind) { gust(e.x, e.y, e.z, 0.012); return; }
        if (k > 0.45) { knockUp(k * 0.75, 0); gust(e.x, e.y + 0.004, e.z, 0.022 * k); }
        if (k > 0.6) scuff(clamp(k * 0.38, 0, 0.5), clamp(skater.speed, -VMAX, VMAX) * 0.02);
      } else if (e.type === 'pop') {
        // the tail cracks on the surface
        const s = Math.sin(skater.heading), c = Math.cos(skater.heading), ground = Math.max(0, skater.ground), back = info.length / 2 - 0.004;
        const x = e.x + s * back, z = e.z + c * back;
        for (let i = 0; i < 4; i++) throwDust(x + rnd(-0.006, 0.006), ground + 0.001, z + rnd(-0.006, 0.006), s * rnd(0.02, 0.1) + rnd(-0.04, 0.04), rnd(0.01, 0.04), c * rnd(0.02, 0.1) + rnd(-0.04, 0.04), rnd(0.35, 0.7), 0.002, rnd(0.008, 0.013), set.puff.thick * 0.55, 0, ground, 1);
        gust(x, ground + 0.005, z, 0.012);
        if (!skater.rail && terrain.height(x, z) > -0.5) mark(x, Math.max(0, terrain.height(x, z)) + 0.0003, z, skater.heading, 0, 0.0026, 0.0052, 0.12, -0.7, -0.72, -0.75);
      } else if (e.type === 'knock') {
        knockUp(clamp(e.impact, 0, 1.2) * 0.7, 1); gust(e.x, e.y + 0.006, e.z, 0.014);
        scuff(0.3, 0.008);
      } else if (e.type === 'bail') {
        knockUp(1.1, 0); gust(e.x, e.y + 0.006, e.z, 0.03);
      } else if (e.type === 'grind') {
        const on = skater.rail && rails.find((q) => q.r === skater.rail.r);
        if (on !== rail) { rail = on ?? null; lastU = null; } // it fires again when the board changes how it sits
      } else if (e.type === 'manualEnd') {
        knockUp(0.25, 0);
      } else if (e.type === 'grindEnd') {
        rail = null; lastU = null; glow = 0;
      }
    },
    update(dt) {
      time += dt;
      placeTorch(); placeFill(dt);
      for (let i = 0; i < GUSTS; i++) gusts.uGust.value[i].w += dt;
      if (contact.visible) layContact();
      if (rail && skater.rail) grindAlong(dt);
      else glow *= Math.exp(-dt * 30);
      glint.visible = set.glint > 0 && glow > 0.02;
      if (glint.visible) {
        glint.quaternion.copy(camera.quaternion);
        glintU.uColor.value.set(1, 0.93, 0.82).multiplyScalar(glow * 6 * set.glint);
      }
      if (lens?.dof) {
        // focus on the near half of the board and the fingers standing on it
        const p = board.root.position;
        focus.subVectors(camera.position, p).setY(0).normalize().multiplyScalar(0.012).add(p); focus.y += 0.016;
        lens.focus = focus;
      }
      if (air) {
        const s = Math.sin(skater.heading), c = Math.cos(skater.heading);
        mid.set(board.root.position.x - s * 0.08, 0.135, board.root.position.z - c * 0.08);
        if (dust) dust.geometry.instanceCount = Math.round(set.dust * (0.4 + 0.6 * lens.quality));
        if (beam) beam.material.uniforms.uSteps.value = Math.max(4, Math.round(set.beam.steps * (0.4 + 0.6 * lens.quality)));
      }
    },
    /** Takes all of it away again and puts the room's lights back as they were. Call it before the world and the lens it was built on go. */
    dispose() {
      for (const m of [marks, contact, glint, ...(air ? [...air.children] : [])]) { m.removeFromParent(); m.geometry.dispose(); m.material.dispose(); }
      for (const l of [torch, fill]) if (l) { l.target?.removeFromParent(); l.removeFromParent(); l.dispose(); }
      if (air) delete air.onBeforeRender;
      if (lens) lens.focus = null;
      keyU.tKey.value = null;
      while (undo.length) undo.pop()(); // last change first
    },
  };
}
