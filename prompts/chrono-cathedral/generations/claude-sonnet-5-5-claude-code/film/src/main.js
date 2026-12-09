import * as THREE from 'three';
import { CrystalBuilder, LineBuilder, PaneBuilder, vec } from './geom.js';
import { buildCathedral, C } from './cathedral.js';
import { buildRose, poseRose } from './rose.js';
import { buildFleet, poseFleet } from './fleet.js';
import { createMaterials, viewUniforms } from './materials.js';
import { setPulses, MAXP } from './chrono.js';
import { poseCamera, sampleCamera, Orbit } from './camera.js';
import { Post } from './post.js';
import { DURATION, SHOTS, FILM_PULSES, ROSE_CENTER } from './timeline.js';
import { makeRng } from './rng.js';
import { setupUi } from './ui.js';

const params = new URLSearchParams(location.search);
const renderMode = params.has('render');
const canvas = document.getElementById('view');
const nextPaint = () => new Promise((r) => requestAnimationFrame(() => setTimeout(r, 0)));

let resolveReady, rejectReady;
const ready = new Promise((res, rej) => { resolveReady = res; rejectReady = rej; });
const api = { duration: DURATION, ready };
window.__film = api;

async function start() {
  if (!renderMode) await nextPaint();
  const renderer = new THREE.WebGLRenderer({
    canvas, antialias: false, alpha: false, preserveDrawingBuffer: renderMode, powerPreference: 'high-performance',
  });
  renderer.autoClear = false;
  renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
  renderer.setPixelRatio(1);

  const materials = createMaterials();
  const post = new Post(renderer);
  const camera = new THREE.PerspectiveCamera(60, 16 / 9, 0.4, 3000);
  const scene = new THREE.Scene();
  scene.matrixWorldAutoUpdate = false;
  const entries = [];
  // One mesh, up to two looks: `back` is drawn behind the glass, `front` on it.
  const register = (mesh, back, front, backOrder = 0, frontOrder = 0, parent = scene) => {
    mesh.frustumCulled = false;
    parent.add(mesh);
    entries.push({ mesh, back, front, backOrder, frontOrder });
    return mesh;
  };

  /* ---------------------------------------------------------------- world */
  const rng = makeRng(1_000_000_007);
  const clearance = [];
  for (let t = 0; t <= DURATION; t += 0.2) clearance.push(vec(...sampleCamera(t).pos));
  const ctx = {
    rng,
    crystal: new CrystalBuilder(rng),
    obsidian: new CrystalBuilder(makeRng(31)),
    lines: new LineBuilder(),
    panes: new PaneBuilder(makeRng(53)),
    shards: [],
    keel: [],
    nearCamera: (p, r) => clearance.some((c) => c.distanceToSquared(p) < r * r),
  };
  buildCathedral(ctx);
  const rose = buildRose(ctx);

  const crystalGeo = ctx.crystal.build();
  register(new THREE.Mesh(crystalGeo), materials.solidBack, materials.solidFront, 6, 2);
  register(new THREE.Mesh(ctx.obsidian.build()), materials.obsidianDepth, materials.obsidian, 1, 1);
  const lineGeo = ctx.lines.build();
  register(new THREE.Mesh(lineGeo), materials.line, null, 4);
  register(new THREE.Mesh(lineGeo), materials.lineMirror, null, 4);
  register(new THREE.Mesh(ctx.panes.build()), materials.pane, null, 3);

  materials.disc.uniforms.uCentre.value.set(...ROSE_CENTER);
  register(new THREE.Mesh(rose.disc), materials.disc, null, 2);
  const roseGroups = rose.rings.map((ring) => {
    const group = new THREE.Group();
    scene.add(group);
    register(new THREE.Mesh(ring.crystal), materials.solidBack, materials.solidFront, 6, 2, group);
    register(new THREE.Mesh(ring.lines), materials.line, null, 5, 0, group);
    if (ring.panes) register(new THREE.Mesh(ring.panes), materials.pane, null, 3, 0, group);
    return group;
  });

  const shardMesh = (list) => {
    const unit = new CrystalBuilder(makeRng(5));
    unit.gem(vec(), vec(0, 1, 0), 1, 1, C.diamond, { sides: 4, belly: 0.38 });
    const base = unit.build();
    const g = new THREE.InstancedBufferGeometry();
    for (const name of ['position', 'normal', 'aTan', 'aEdge', 'aInfo']) g.setAttribute(name, base.getAttribute(name));
    const attr = (name, size, pick) => {
      const data = new Float32Array(list.length * size);
      list.forEach((s, i) => data.set(pick(s), i * size));
      g.setAttribute(name, new THREE.InstancedBufferAttribute(data, size));
    };
    attr('iAnchor', 3, (s) => s.anchor.toArray());
    attr('iAxis', 3, (s) => s.axis.toArray());
    attr('iVel', 3, (s) => s.vel.toArray());
    attr('iColor', 3, (s) => s.color);
    attr('iParams', 4, (s) => [s.len, s.rad, s.seed, s.mode]);
    g.instanceCount = list.length;
    return new THREE.Mesh(g);
  };
  register(shardMesh(ctx.shards), materials.shardBack, materials.shardFront, 7, 3);
  register(shardMesh(ctx.keel), materials.keelBack, materials.keelFront, 7, 3);

  const fleet = buildFleet(materials);
  for (const ship of fleet.ships) {
    register(ship.mesh, materials.solidBack, materials.solidFront, 6, 2);
    register(ship.trail, null, ship.trail.material, 0, 3);
    register(ship.wake, ship.wake.material, null, 5);
  }
  register(fleet.glowPoints, null, materials.glow, 0, 9);

  // Frozen dust that becomes sparks.
  {
    const r = makeRng(808), n = 7500;
    const pos = new Float32Array(n * 3), vel = new Float32Array(n * 3), col = new Float32Array(n * 3), seed = new Float32Array(n);
    const palette = [C.diamond, C.diamond, C.cyan, C.violet, C.gold, C.emerald];
    for (let i = 0; i < n; i++) {
      const gal = r() < 0.18;
      pos.set(gal ? [r.range(21, 64), r.range(1, 52), r.range(-176, -66)]
        : [r.range(-30, 30), r.range(0.5, 78), r.range(-294, 58)], i * 3);
      const d = r.unit(), s = r.range(2, 9);
      vel.set([d[0] * s, d[1] * s, d[2] * s], i * 3);
      col.set(r.pick(palette), i * 3);
      seed[i] = r();
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('iVel', new THREE.BufferAttribute(vel, 3));
    g.setAttribute('iColor', new THREE.BufferAttribute(col, 3));
    g.setAttribute('iSeed', new THREE.BufferAttribute(seed, 1));
    register(new THREE.Points(g, materials.ember), null, materials.ember, 0, 8);
  }

  // Bright rings of latitude on each strong front: they erupt from the origin,
  // widen and sweep past the lens.
  const torus = new THREE.TorusGeometry(1, 0.009, 6, 240);
  const rings = [0, 1].flatMap(() => [[0.46, 1], [0.86, 0.45]]).map(([angle, gain], i) => {
    const mesh = new THREE.Mesh(torus);
    const mat = materials.ring();
    register(mesh, mat, null, 4.5);
    return { mesh, mat, angle, gain, which: i < 2 ? 0 : 3 }; // opening pulse and Great Pulse
  });

  const flareGeo = new THREE.BufferGeometry();
  flareGeo.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0], 3));
  const flare = register(new THREE.Points(flareGeo, materials.flare), null, materials.flare, 0, 10);

  const sphere = new THREE.IcosahedronGeometry(1, 28);
  const shells = Array.from({ length: MAXP }, () => {
    const mesh = new THREE.Mesh(sphere);
    const mat = materials.shell();
    register(mesh, mat, null, 4.5);
    return { mesh, mat };
  });

  const skyTri = new THREE.BufferGeometry();
  skyTri.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
  const sky = new THREE.Mesh(skyTri, materials.sky);
  sky.frustumCulled = false;
  const skyScene = new THREE.Scene();
  skyScene.add(sky);

  /* ---------------------------------------------------------------- state */
  const orbit = new Orbit();
  const state = { t: 0, playing: !renderMode, user: [], scale: 1 };
  const size = { w: 0, h: 0 };

  function setSize(w, h) {
    if (w === size.w && h === size.h) return;
    size.w = w;
    size.h = h;
    renderer.setSize(w, h, false);
    post.setSize(w, h);
    viewUniforms.uRes.value.set(w, h);
    camera.aspect = w / h;
  }

  function fit() {
    if (renderMode) {
      const ss = Number(params.get('ss')) || 1;
      setSize(Math.round((Number(params.get('w')) || 1920) * ss), Math.round((Number(params.get('h')) || 1080) * ss));
      return;
    }
    const box = canvas.parentElement.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.max(320, Math.min(1920, box.width * dpr)) * state.scale;
    setSize(Math.round(w), Math.round((w * 9) / 16));
  }

  const inv = new THREE.Matrix4();
  const tmp = new THREE.Vector3();
  const forward = new THREE.Vector3(0, 0, 1);

  function render() {
    const t = state.t;
    const now = performance.now() / 1000;
    const active = setPulses(t, state.user.map((p) => ({ ...p, age: now - p.born })));
    if (orbit.on) orbit.apply(camera);
    else poseCamera(camera, t);
    poseRose(roseGroups, rose, materials.disc, t);
    poseFleet(fleet, t);

    let flash = 0;
    shells.forEach(({ mesh, mat }, i) => {
      const p = active[i];
      const R = p ? (t - p.t0) * p.speed : -1;
      const strength = p && R > 1 ? p.str * (1 - THREE.MathUtils.smoothstep(R, 70, 300)) * (0.2 + 0.8 * THREE.MathUtils.smoothstep(R, 6, 64)) : 0;
      mesh.visible = false;
      mesh.userData.on = strength > 0.003;
      if (!p) return;
      const gap = camera.position.distanceTo(tmp.fromArray(p.origin)) - R;
      if (R > 0) flash = Math.max(flash, p.str * Math.exp(-(gap * gap) / 90) * (1 - THREE.MathUtils.smoothstep(R, 220, 460)));
      if (!mesh.userData.on) return;
      mesh.position.fromArray(p.origin);
      mesh.scale.setScalar(R);
      mesh.updateMatrixWorld(true);
      const u = mat.uniforms;
      u.uCentre.value.fromArray(p.origin);
      u.uRadiusNow.value = R;
      u.uStrength.value = strength * 0.75;
      u.uAxis.value.fromArray(p.axis || [0, 0, 1]).normalize();
    });

    for (const ring of rings) {
      const p = active[ring.which];
      const R = (t - p.t0) * p.speed;
      const strength = R > 2 ? ring.gain * THREE.MathUtils.smoothstep(R, 2, 12) * (1 - THREE.MathUtils.smoothstep(R, 90, 210)) : 0;
      ring.mesh.userData.on = strength > 0.003;
      if (!ring.mesh.userData.on) continue;
      const axis = tmp.fromArray(p.axis).normalize();
      ring.mesh.position.fromArray(p.origin).addScaledVector(axis, R * Math.cos(ring.angle));
      ring.mesh.quaternion.setFromUnitVectors(forward, axis);
      ring.mesh.scale.setScalar(R * Math.sin(ring.angle));
      ring.mesh.updateMatrixWorld(true);
      ring.mat.uniforms.uStrength.value = strength * 1.1;
    }

    // The last glint: a prismatic star sliding across the Rose Window.
    const sweep = THREE.MathUtils.smootherstep(t, 42.2, 44.8);
    const shine = Math.sin(Math.PI * THREE.MathUtils.clamp((t - 42.2) / 2.6, 0, 1));
    flare.userData.on = !orbit.on && shine > 0.001;
    flare.position.set(ROSE_CENTER[0] - 30 + 60 * sweep, ROSE_CENTER[1] - 21 + 42 * sweep, ROSE_CENTER[2] + 4);
    flare.updateMatrixWorld(true);
    materials.flare.uniforms.uStrength.value = shine * shine;
    materials.flare.uniforms.uSize.value = Math.min(size.h * 0.34, 500);

    const height = THREE.MathUtils.smoothstep(camera.position.y, 52, 130);
    viewUniforms.uFog.value = THREE.MathUtils.lerp(0.0029, 0.0003, height);
    viewUniforms.uFar.value = height;
    materials.keelFront.uniforms.uGrow.value = materials.keelBack.uniforms.uGrow.value = height;
    viewUniforms.uGlint.value = t < 42 ? -400 : THREE.MathUtils.lerp(-58, 58, THREE.MathUtils.smootherstep(t, 42.2, 44.8));
    viewUniforms.uPixelWorld.value = (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2)) / size.h;

    const pass = (key, order) => {
      for (const e of entries) {
        const material = e[key];
        e.mesh.visible = !!material && e.mesh.userData.on !== false;
        if (!e.mesh.visible) continue;
        e.mesh.material = material;
        e.mesh.renderOrder = e[order];
      }
      renderer.render(scene, camera);
    };

    inv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse).invert();
    materials.sky.uniforms.uInvViewProj.value.copy(inv);

    // Pass A: everything that lives behind glass.
    viewUniforms.uBack.value = null;
    renderer.setRenderTarget(post.back);
    renderer.clear();
    renderer.render(skyScene, camera);
    pass('back', 'backOrder');

    // Pass B: facets that refract pass A, then the light in front of them.
    renderer.setRenderTarget(post.main);
    renderer.clear();
    post.blit(post.back.texture, post.main);
    viewUniforms.uBack.value = post.back.texture;
    renderer.setRenderTarget(post.main);
    pass('front', 'frontOrder');

    post.finish(flash, Math.round(t * 60) % 997, THREE.MathUtils.lerp(1.18, 1.14, height));
  }

  /* -------------------------------------------------------------- control */
  const control = {
    state,
    orbit,
    camera,
    play(on = !state.playing) {
      if (on && state.t >= DURATION - 1e-3) this.seek(0);
      state.playing = on;
    },
    seek(t) {
      state.t = Math.min(Math.max(t, 0), DURATION);
      state.user = [];
    },
    toggleOrbit() {
      if (orbit.on) orbit.on = false;
      else {
        poseCamera(camera, state.t);
        orbit.start(camera, state.t);
      }
    },
    pulse() {
      const dir = camera.getWorldDirection(new THREE.Vector3());
      const origin = orbit.on ? orbit.target.clone() : camera.position.clone().addScaledVector(dir, 46);
      origin.y = Math.max(origin.y, 3);
      const axis = camera.position.clone().sub(origin).toArray();
      state.user.push({ origin: origin.toArray(), axis, born: performance.now() / 1000 - 0.06, speed: 40, full: 2.4, dec: 2.8, str: 1 });
      if (state.user.length > MAXP - FILM_PULSES.length) state.user.shift();
    },
  };

  // Shell rings are centred on the line from each origin towards the viewer.
  FILM_PULSES.forEach((p) => {
    const eye = sampleCamera(Math.max(p.t0 + 1.5, 0)).pos;
    p.axis = eye.map((v, i) => v - p.origin[i]);
  });

  api.setTime = (t) => {
    state.playing = false;
    orbit.on = false;
    control.seek(t);
    fit();
    render();
    ui?.sync();
  };
  api.getTime = () => state.t;
  api.stats = () => ({
    triangles: crystalGeo.attributes.position.count / 3, shards: ctx.shards.length + ctx.keel.length,
    ships: fleet.ships.length, size: [size.w, size.h],
  });
  api.control = control;
  // Self-check for the camera path: nearest solid and nearest ship to the lens.
  api.clearance = () => {
    const eye = camera.position;
    const reach = (array, count) => {
      let best = Infinity;
      for (let i = 0; i < count; i++) {
        const d = (array[i * 3] - eye.x) ** 2 + (array[i * 3 + 1] - eye.y) ** 2 + (array[i * 3 + 2] - eye.z) ** 2;
        if (d < best) best = d;
      }
      return Math.sqrt(best);
    };
    const solid = crystalGeo.attributes.position;
    return {
      solid: reach(solid.array, solid.count),
      ship: Math.min(...fleet.ships.map((s) => s.mesh.position.distanceTo(eye))),
    };
  };

  fit();
  render();
  let ui = null;
  if (renderMode) {
    document.body.classList.add('render');
  } else {
    ui = setupUi(control, { shots: SHOTS, duration: DURATION });
    // Warm up before the clock starts so the opening is never stuttered over.
    await nextPaint();
    render();
    await nextPaint();
    let last = performance.now(), slow = 0, fast = 0;
    const loop = (stamp) => {
      const dt = Math.min((stamp - last) / 1000, 0.1);
      last = stamp;
      if (state.playing) {
        state.t += dt;
        if (state.t >= DURATION) {
          state.t = DURATION;
          state.playing = false;
        }
        // Trade resolution for frame rate on weaker GPUs.
        slow = dt > 0.028 ? slow + 1 : Math.max(0, slow - 1);
        fast = dt < 0.0175 ? fast + 1 : 0;
        if (slow > 24 && state.scale > 0.5) { state.scale *= 0.84; slow = 0; }
        if (fast > 300 && state.scale < 1) { state.scale = Math.min(1, state.scale / 0.84); fast = 0; }
      }
      fit();
      render();
      ui.sync();
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);
  }
  document.getElementById('loading')?.setAttribute('hidden', '');
  resolveReady(true);
}

start().catch((error) => {
  const box = document.getElementById('loading');
  if (box) box.textContent = `Could not start the film: ${error.message}`;
  rejectReady(error);
  throw error;
});
