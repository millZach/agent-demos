// Voxel Manhattan — Ultra Shader Edition Orchestrator
import * as THREE from '../vendor/three.module.js';
import { LANDMARKS, SUBWAY } from './config.js';
import { BLOCKS, HOTBAR_BLOCKS } from './blocks.js';
import { generateVoxelAtlas } from './atlas.js';
import { VoxelWorld } from './world.js';
import { computeWorldLighting } from './lighting.js';
import { WorldMesher } from './mesher.js';
import {
  createVoxelMaterial, createWaterMaterial, createSkyMaterial, createPostPipeline,
} from './shaders.js';
import { WorldEntities } from './entities.js';
import { WalkthroughDirector, WALKTHROUGH_DURATION, CHAPTERS } from './walkthrough.js';
import { PlayerController } from './controls.js';

const canvas = document.getElementById('viewport');
const loadEl = document.getElementById('loader');
const loadBar = document.getElementById('loader-bar');
const loadMsg = document.getElementById('loader-msg');

function setProgress(pct, msg) {
  if (loadBar) loadBar.style.width = `${pct}%`;
  if (loadMsg) loadMsg.textContent = msg;
}

// Safe time-of-day mood palette (0=Sunrise/Golden, 0.22=Golden Hour, 0.48=Crisp Noon, 0.78=Blue Hour, 0.96=Midnight)
function evalMood(tod) {
  const angle = Math.PI * (0.06 + tod * 0.88);
  const sunDir = new THREE.Vector3(
    Math.cos(angle) * 0.86,
    Math.max(0.06, Math.sin(angle) * 0.82),
    0.42
  ).normalize();
  // Night curve rises sharply past Blue Hour
  const night = tod > 0.66 ? Math.min(1, (tod - 0.66) / 0.24) : 0;
  const golden = Math.exp(-Math.pow((tod - 0.18) / 0.16, 2));
  const dusk = Math.exp(-Math.pow((tod - 0.72) / 0.12, 2));

  const zenith = new THREE.Color().setRGB(0.08, 0.28, 0.72)
    .lerp(new THREE.Color().setRGB(0.14, 0.24, 0.56), golden * 0.42)
    .lerp(new THREE.Color().setRGB(0.04, 0.08, 0.24), dusk * 0.75)
    .lerp(new THREE.Color().setRGB(0.012, 0.022, 0.068), night);

  const horizon = new THREE.Color().setRGB(0.54, 0.74, 0.94)
    .lerp(new THREE.Color().setRGB(0.98, 0.58, 0.30), golden * 0.85)
    .lerp(new THREE.Color().setRGB(0.76, 0.36, 0.34), dusk * 0.68)
    .lerp(new THREE.Color().setRGB(0.038, 0.062, 0.14), night);

  const sunColor = new THREE.Color().setRGB(1.0, 0.96, 0.88)
    .lerp(new THREE.Color().setRGB(1.0, 0.72, 0.38), golden * 0.82)
    .lerp(new THREE.Color().setRGB(0.55, 0.68, 1.0), night);

  const fogColor = horizon.clone().lerp(zenith, 0.22);
  const sunIntensity = (1 - night * 0.86) * (2.85 + golden * 0.65);
  const ambient = 0.44 * (1 - night * 0.65);
  const exposure = 1.00 + night * 0.48 - (tod > 0.35 && tod < 0.58 ? 0.08 : 0);
  const bloom = 0.30 + night * 0.24 + golden * 0.08;
  const fogDensity = 0.00088 + golden * 0.00024 + night * 0.0002;

  return { sunDir, zenith, horizon, sunColor, fogColor, sunIntensity, ambient, exposure, bloom, fogDensity, night, golden };
}

async function boot() {
  await new Promise((r) => setTimeout(r, 15));
  setProgress(12, 'Synthesizing 16×8 PBR Voxel Texture Atlas...');

  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance', preserveDrawingBuffer: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(window.innerWidth, window.innerHeight, false);
  renderer.autoClear = false;
  renderer.outputColorSpace = THREE.LinearSRGBColorSpace; // Final pass outputs gamma!

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(58, window.innerWidth / window.innerHeight, 0.25, 1300);

  // Fill lights for standard-material dynamic entities (trains, taxis, mobs, clouds!)
  const entSun = new THREE.DirectionalLight(0xffdfb0, 2.2);
  entSun.position.set(160, 120, 180);
  scene.add(entSun);
  scene.add(new THREE.HemisphereLight(0x88b4f0, 0x3b3428, 0.95));

  const atlas = generateVoxelAtlas();
  await new Promise((r) => setTimeout(r, 10));
  setProgress(32, 'Generating Minecraft Valley, Manhattan, Grand Central & Subway...');

  const world = new VoxelWorld();
  world.build();

  await new Promise((r) => setTimeout(r, 10));
  setProgress(58, 'Flood-filling 3D Sky-Light & Warm Block-Light...');
  computeWorldLighting(world);

  await new Promise((r) => setTimeout(r, 10));
  setProgress(78, 'Meshing Face-Culled Chunks with Smooth Voxel AO...');

  const mats = {
    opaque: createVoxelMaterial(atlas, { cutout: false, translucent: false, underground: false }),
    cutout: createVoxelMaterial(atlas, { cutout: true, translucent: false, underground: false }),
    translucent: createVoxelMaterial(atlas, { cutout: false, translucent: true, underground: false }),
    underground: createVoxelMaterial(atlas, { cutout: false, translucent: false, underground: true }),
    water: createWaterMaterial(),
  };
  const allVoxelMats = [mats.opaque, mats.cutout, mats.translucent, mats.underground];

  const mesher = new WorldMesher(world, mats);
  mesher.buildAll();
  scene.add(mesher.group);

  // Sky dome
  const skyMat = createSkyMaterial();
  const skyMesh = new THREE.Mesh(new THREE.SphereGeometry(960, 32, 20), skyMat);
  scene.add(skyMesh);

  // Seamless outer harbor ocean skirt matched to expanded 416x512 world!
  const oceanMat = new THREE.ShaderMaterial({
    uniforms: {
      uColor: { value: new THREE.Color(0.032, 0.11, 0.19) },
      uFogColor: { value: new THREE.Color(0.75, 0.65, 0.56) },
      uNightFactor: { value: 0.0 },
    },
    vertexShader: /* glsl */ `varying vec3 vWp; void main(){ vec4 wp = modelMatrix * vec4(position, 1.0); vWp = wp.xyz; gl_Position = projectionMatrix * viewMatrix * wp; }`,
    fragmentShader: /* glsl */ `
      precision highp float; uniform vec3 uColor; uniform vec3 uFogColor; uniform float uNightFactor; varying vec3 vWp;
      void main() {
        float insideX = step(0.0, vWp.x) * step(vWp.x, 416.0);
        float insideZ = step(0.0, vWp.z) * step(vWp.z, 512.0);
        if (insideX * insideZ > 0.5) discard;
        float dist = length(vWp.xz - vec2(208.0, 256.0));
        float fog = smoothstep(200.0, 760.0, dist);
        vec3 base = mix(uColor, vec3(0.015, 0.03, 0.07), uNightFactor);
        gl_FragColor = vec4(mix(base, uFogColor, fog), 1.0);
      }
    `,
  });
  const oceanSkirt = new THREE.Mesh(new THREE.PlaneGeometry(2400, 2400), oceanMat);
  oceanSkirt.rotation.x = -Math.PI / 2;
  oceanSkirt.position.set(208, 13.86, 256);
  scene.add(oceanSkirt);

  // Living Entities (Subway Trains, Traffic, Boats, Mobs, Clouds, Sunbeams, Overlays)
  const entities = new WorldEntities(scene, world);

  // Dedicated Crisp Soft Shadow Map DepthTexture Pass!
  let shadowRes = 2048;
  let shadowRT = new THREE.WebGLRenderTarget(shadowRes, shadowRes, {
    minFilter: THREE.NearestFilter,
    magFilter: THREE.NearestFilter,
    depthBuffer: true,
  });
  shadowRT.depthTexture = new THREE.DepthTexture(shadowRes, shadowRes);
  shadowRT.depthTexture.type = THREE.UnsignedIntType;
  shadowRT.depthTexture.minFilter = THREE.NearestFilter;
  shadowRT.depthTexture.magFilter = THREE.NearestFilter;

  const shadowOpaqueMat = new THREE.MeshBasicMaterial({ colorWrite: false });
  const shadowCutoutMat = new THREE.ShaderMaterial({
    uniforms: {
      uAlbedo: { value: atlas.albedoMap },
      uAtlasGrid: { value: new THREE.Vector2(16, 8) },
    },
    vertexShader: /* glsl */ `
      attribute vec2 aTile; attribute vec2 aLocalUV; varying vec2 vTile; varying vec2 vLuv;
      void main() { vTile = aTile; vLuv = aLocalUV; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }
    `,
    fragmentShader: /* glsl */ `
      precision highp float; uniform sampler2D uAlbedo; uniform vec2 uAtlasGrid; varying vec2 vTile; varying vec2 vLuv;
      void main() { if (texture2D(uAlbedo, (vTile + clamp(vLuv, 0.01, 0.99)) / uAtlasGrid).a < 0.45) discard; }
    `,
    colorWrite: false,
    side: THREE.DoubleSide,
  });

  const shadowCam = new THREE.OrthographicCamera(-265, 265, 265, -265, 10, 760);
  const shadowCenter = new THREE.Vector3(215, 32, 262);
  const shadowMatrix = new THREE.Matrix4();
  let shadowDirty = true;
  let lastSunDir = new THREE.Vector3();

  function renderShadowMap(sunDir) {
    shadowCam.position.copy(shadowCenter).addScaledVector(sunDir, 240);
    shadowCam.lookAt(shadowCenter);
    shadowCam.updateMatrixWorld(true);
    shadowMatrix.multiplyMatrices(shadowCam.projectionMatrix, shadowCam.matrixWorldInverse);

    // Temporarily swap materials for ultra-fast depth-only shadow pass!
    const saved = [];
    for (const child of mesher.group.children) {
      if (!child.userData.castShadow) {
        saved.push([child, child.visible, null]);
        child.visible = false;
      } else {
        saved.push([child, child.visible, child.material]);
        child.material = child.material === mats.cutout ? shadowCutoutMat : shadowOpaqueMat;
      }
    }
    const prevSky = skyMesh.visible;
    const prevEnt = entities.group.visible;
    const prevChunks = entities.chunkOverlay.visible;
    const prevSub = entities.subwayOverlay.visible;
    skyMesh.visible = false;
    entities.group.visible = false;
    entities.chunkOverlay.visible = false;
    entities.subwayOverlay.visible = false;

    renderer.setRenderTarget(shadowRT);
    renderer.clear();
    renderer.render(scene, shadowCam);
    renderer.setRenderTarget(null);

    for (const [child, vis, mat] of saved) {
      child.visible = vis;
      if (mat) child.material = mat;
    }
    skyMesh.visible = prevSky;
    entities.group.visible = prevEnt;
    entities.chunkOverlay.visible = prevChunks;
    entities.subwayOverlay.visible = prevSub;

    for (const m of [...allVoxelMats, mats.water]) {
      m.uniforms.uShadowMap.value = shadowRT.depthTexture;
      m.uniforms.uShadowMatrix.value.copy(shadowMatrix);
      m.uniforms.uShadowEnabled.value = 1.0;
      m.uniforms.uShadowRes.value = shadowRes;
    }
    lastSunDir.copy(sunDir);
    shadowDirty = false;
  }

  // HDR Bloom + ACES Post Pipeline
  const post = createPostPipeline(renderer, canvas.width, canvas.height);

  // Walkthrough & Player Controllers
  const director = new WalkthroughDirector();
  const player = new PlayerController(camera, canvas, world, mesher, scene);
  player.onVoxelEdit = () => { shadowDirty = true; };

  // State
  let manualTod = 0.22; // Golden Hour default when exploring
  let useLiveTod = false;
  let manualCutaway = 0;
  let manualChunks = false;
  let manualSubwayOverlay = false;
  let manualDebug = 0;
  let enableBloom = true;
  let rideTrainIdx = 0;
  let activeMode = 'walkthrough'; // walkthrough | walk | fly | subway | custom
  let customCam = null;
  let quality = 'ultra';
  let elapsed = 0;

  // Background music: "Clean Soul" by Kevin MacLeod (CC BY 3.0, non-AI)
  const bgMusic = new Audio('./music.mp3');
  bgMusic.loop = true;
  bgMusic.volume = 0.65;
  let audioOn = false;
  function toggleAudio() {
    if (!audioOn) {
      bgMusic.currentTime = activeMode === 'walkthrough' ? (director.time % 58) : 0;
      bgMusic.play().catch(() => {});
      audioOn = true;
    } else {
      bgMusic.pause();
      audioOn = false;
    }
    const ab = document.getElementById('btn-audio');
    if (ab) ab.textContent = audioOn ? 'Music: On' : 'Music: Off';
  }

  // UI Wiring
  const $ = (id) => document.getElementById(id);
  const hotbarEl = $('hotbar');
  if (hotbarEl) {
    HOTBAR_BLOCKS.forEach((id, i) => {
      const btn = document.createElement('button');
      btn.className = 'hb-slot' + (i === 0 ? ' active' : '');
      btn.textContent = `${i + 1} · ${BLOCKS[id].name.split(' ')[0]}`;
      btn.onclick = () => {
        player.selectedSlot = i;
        updateHotbarUI(i);
      };
      hotbarEl.appendChild(btn);
    });
  }
  function updateHotbarUI(idx) {
    if (!hotbarEl) return;
    [...hotbarEl.children].forEach((c, i) => c.classList.toggle('active', i === idx));
  }
  player.onHotbarChange = updateHotbarUI;

  const chPills = $('chapter-pills');
  if (chPills) {
    CHAPTERS.forEach((c, i) => {
      const b = document.createElement('button');
      b.className = 'ch-pill';
      b.textContent = c.title.split('·')[1].trim();
      b.onclick = () => {
        setMode('walkthrough');
        director.time = c.t0 + 0.1;
        director.playing = true;
      };
      chPills.appendChild(b);
    });
  }

  function setMode(m, teleport) {
    activeMode = m;
    document.querySelectorAll('[data-mode]').forEach((el) => el.classList.toggle('active', el.dataset.mode === m));
    if (hotbarEl) hotbarEl.style.display = (m === 'walk' || m === 'fly') ? 'flex' : 'none';
    if ($('wt-bar')) $('wt-bar').style.display = m === 'walkthrough' ? 'flex' : 'none';
    if ($('subway-hud')) $('subway-hud').style.display = m === 'subway' ? 'flex' : 'none';

    if (m === 'walkthrough') {
      player.setMode('walkthrough');
    } else if (m === 'walk') {
      player.setMode('walk', teleport || { x: 76, y: 31, z: 266, yaw: -1.5, pitch: -0.04 });
    } else if (m === 'fly') {
      player.setMode('fly', teleport || { x: 102, y: 92, z: 368, yaw: -1.25, pitch: -0.22 });
    } else if (m === 'subway') {
      player.setMode('subway');
    }
  }

  document.querySelectorAll('[data-mode]').forEach((el) => {
    el.onclick = () => setMode(el.dataset.mode);
  });

  // Quick teleport pills
  const teleports = {
    mc: { mode: 'fly', x: 92, y: 38, z: 292, yaw: 1.05, pitch: -0.14 },
    park: { mode: 'fly', x: 256, y: 58, z: 178, yaw: 0.45, pitch: -0.26 },
    gc: { mode: 'walk', x: 272, y: 20.5, z: 276, yaw: 0.0, pitch: 0.14 },
    wtc: { mode: 'fly', x: 132, y: 82, z: 428, yaw: -1.15, pitch: -0.1 },
    sub: { mode: 'walk', x: 278.5, y: 8.6, z: 272, yaw: 0.25, pitch: -0.04 },
  };
  document.querySelectorAll('[data-tp]').forEach((el) => {
    el.onclick = () => {
      const t = teleports[el.dataset.tp];
      setMode(t.mode, t);
    };
  });

  if ($('btn-play')) $('btn-play').onclick = () => {
    director.playing = !director.playing;
    $('btn-play').textContent = director.playing ? 'Pause' : 'Play';
    if (audioOn) { if (director.playing) bgMusic.play().catch(() => {}); else bgMusic.pause(); }
  };
  if ($('btn-restart')) $('btn-restart').onclick = () => {
    setMode('walkthrough');
    director.time = 0;
    director.playing = true;
    if (audioOn) { bgMusic.currentTime = 0; bgMusic.play().catch(() => {}); }
  };
  if ($('scrub')) $('scrub').oninput = (e) => {
    setMode('walkthrough');
    director.time = parseFloat(e.target.value) * WALKTHROUGH_DURATION;
    if (audioOn) bgMusic.currentTime = director.time % 58;
  };
  if ($('btn-cutaway')) $('btn-cutaway').onclick = () => {
    manualCutaway = manualCutaway > 0.5 ? 0 : 0.94;
    $('btn-cutaway').classList.toggle('active', manualCutaway > 0.5);
    manualSubwayOverlay = manualCutaway > 0.5;
  };
  if ($('btn-chunks')) $('btn-chunks').onclick = () => {
    manualChunks = !manualChunks;
    $('btn-chunks').classList.toggle('active', manualChunks);
  };
  if ($('btn-shader')) $('btn-shader').onclick = () => {
    manualDebug = (manualDebug + 1) % 5;
    const names = ['PBR Full', 'Albedo', 'AO+Light', 'Normals', 'ORM'];
    $('btn-shader').textContent = `Shader: ${names[manualDebug]}`;
  };
  if ($('btn-tod')) $('btn-tod').onclick = () => {
    const presets = [0.20, 0.46, 0.78, 0.95];
    const labels = ['Golden Hr', 'Crisp Noon', 'Blue Hour', 'Midnight'];
    const cur = presets.findIndex((v) => Math.abs(v - manualTod) < 0.08);
    const next = (cur + 1) % presets.length;
    manualTod = presets[next];
    useLiveTod = true;
    $('btn-tod').textContent = labels[next];
  };
  if ($('btn-train')) $('btn-train').onclick = () => {
    rideTrainIdx = (rideTrainIdx + 1) % entities.trains.length;
    setMode('subway');
  };
  if ($('btn-audio')) $('btn-audio').onclick = toggleAudio;
  if ($('btn-quality')) $('btn-quality').onclick = () => {
    quality = quality === 'ultra' ? 'balanced' : 'ultra';
    enableBloom = quality === 'ultra';
    shadowRes = quality === 'ultra' ? 2048 : 1024;
    shadowRT.setSize(shadowRes, shadowRes);
    shadowDirty = true;
    $('btn-quality').textContent = quality === 'ultra' ? 'Ultra' : 'Balanced';
  };
  if ($('btn-hud')) $('btn-hud').onclick = () => {
    document.body.classList.toggle('hud-min');
  };

  window.addEventListener('resize', () => {
    const w = window.innerWidth, h = window.innerHeight;
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h, false);
    post.resize(canvas.width, canvas.height);
  });

  // Update stats readout in "How It Works" card
  if ($('stat-readout')) {
    const s = mesher.stats;
    $('stat-readout').textContent =
      `${s.activeChunks.toLocaleString()} chunks · ${s.rawSolidBlocks.toLocaleString()} voxels · ${s.renderedFaces.toLocaleString()} faces · ${s.triangles.toLocaleString()} tris`;
  }

  // Initial shadow bake & ready!
  const initMood = evalMood(0.22);
  renderShadowMap(initMood.sunDir);
  setProgress(100, 'Ready!');
  if (loadEl) setTimeout(() => { loadEl.style.opacity = '0'; setTimeout(() => loadEl.remove(), 450); }, 180);

  // Sync camera/state renderer function (used both by RAF loop AND Playwright verification API!)
  function stepFrame(dt, forceRender = true) {
    elapsed += dt;
    let tod = manualTod;
    let cutaway = manualCutaway;
    let showChunks = manualChunks;
    let showSubway = manualSubwayOverlay;
    let debugMode = manualDebug;

    if (activeMode === 'walkthrough') {
      if (director.playing) {
        director.time = (director.time + dt) % WALKTHROUGH_DURATION;
      }
      const ev = director.evaluate(director.time);
      camera.position.copy(ev.pos);
      camera.lookAt(ev.look);
      if (!useLiveTod) tod = ev.todValue;
      cutaway = Math.max(ev.cutaway, manualCutaway);
      showChunks = ev.showChunks || manualChunks;
      showSubway = ev.showSubwayOverlay || manualSubwayOverlay;
      debugMode = manualDebug || ev.debugMode;

      // Update Walkthrough HUD
      if ($('ch-title')) $('ch-title').textContent = ev.chapter.title;
      if ($('ch-caption')) $('ch-caption').textContent = ev.subLabel ? `${ev.subLabel} — ${ev.chapter.caption}` : ev.chapter.caption;
      if ($('scrub')) $('scrub').value = (director.time / WALKTHROUGH_DURATION).toFixed(4);
      if ($('ch-time')) $('ch-time').textContent = `${Math.floor(director.time)}s / ${WALKTHROUGH_DURATION}s`;
      if (chPills) {
        [...chPills.children].forEach((b, i) => b.classList.toggle('active', CHAPTERS[i].id === ev.chapter.id));
      }
      if ($('how-stats')) $('how-stats').style.display = (ev.chapter.id === 'how' || showChunks || cutaway > 0.2) ? 'block' : 'none';
    } else if (activeMode === 'subway') {
      const tr = entities.trains[rideTrainIdx];
      if (tr) {
        if (tr.axis === 'z') {
          camera.position.set(tr.fixedX, tr.y + 3.05, tr.pos - tr.dir * (tr.halfLen + 3.5));
          camera.lookAt(tr.fixedX, tr.y + 2.1, tr.pos + tr.dir * 22.0);
        } else {
          camera.position.set(tr.pos - tr.dir * (tr.halfLen + 3.2), tr.y + 3.05, tr.fixedZ);
          camera.lookAt(tr.pos + tr.dir * 20.0, tr.y + 2.1, tr.fixedZ);
        }
        if ($('subway-line')) {
          $('subway-line').textContent = tr.label;
          $('subway-line').style.borderColor = tr.color;
        }
        if ($('subway-status')) {
          $('subway-status').textContent = tr.dwell > 0 ? 'Stopped at Station · Doors Open' : 'Express Service · Dynamic Headlight Beam';
        }
      }
      tod = useLiveTod ? manualTod : 0.85;
    } else if (activeMode === 'custom' && customCam) {
      player.targetHighlight.visible = false;
      camera.position.set(customCam.pos[0], customCam.pos[1], customCam.pos[2]);
      camera.lookAt(customCam.look[0], customCam.look[1], customCam.look[2]);
      if ($('how-stats')) $('how-stats').style.display = (showChunks || cutaway > 0.2 || debugMode > 0) ? 'block' : 'none';
    } else {
      player.update(dt);
      if ($('how-stats')) $('how-stats').style.display = (showChunks || cutaway > 0.2 || debugMode > 0) ? 'block' : 'none';
    }

    const mood = evalMood(tod);
    entities.update(dt, elapsed, mood.night);
    entities.chunkOverlay.visible = showChunks;
    entities.subwayOverlay.visible = showSubway || cutaway > 0.35;

    // Keep shadow map fresh when sun moves
    if (shadowDirty || lastSunDir.distanceToSquared(mood.sunDir) > 0.0025) {
      renderShadowMap(mood.sunDir);
    }

    // Feed uniforms to all voxel, water, sky, entity & post shaders!
    const dyn = entities.getDynamicPointLights();
    for (const m of allVoxelMats) {
      m.uniforms.uTime.value = elapsed;
      m.uniforms.uSunDir.value.copy(mood.sunDir);
      m.uniforms.uSunColor.value.copy(mood.sunColor);
      m.uniforms.uSunIntensity.value = mood.sunIntensity;
      m.uniforms.uSkyTop.value.copy(mood.zenith);
      m.uniforms.uSkyHorizon.value.copy(mood.horizon);
      m.uniforms.uFogColor.value.copy(mood.fogColor);
      m.uniforms.uFogDensity.value = mood.fogDensity;
      m.uniforms.uNightFactor.value = mood.night;
      m.uniforms.uAmbientStrength.value = mood.ambient;
      m.uniforms.uDebugMode.value = debugMode;
      m.uniforms.uCutaway.value = cutaway;
      m.uniforms.uPointPos.value = dyn.pos;
      m.uniforms.uPointCol.value = dyn.col;
      m.uniforms.uPointRad.value = dyn.rad;
    }

    mats.water.uniforms.uTime.value = elapsed;
    mats.water.uniforms.uSunDir.value.copy(mood.sunDir);
    mats.water.uniforms.uSunColor.value.copy(mood.sunColor);
    mats.water.uniforms.uSkyTop.value.copy(mood.zenith);
    mats.water.uniforms.uSkyHorizon.value.copy(mood.horizon);
    mats.water.uniforms.uFogColor.value.copy(mood.fogColor);
    mats.water.uniforms.uFogDensity.value = mood.fogDensity;
    mats.water.uniforms.uNightFactor.value = mood.night;
    mats.water.uniforms.uCutaway.value = cutaway;

    skyMat.uniforms.uSunDir.value.copy(mood.sunDir);
    skyMat.uniforms.uTime.value = elapsed;
    skyMat.uniforms.uNightFactor.value = mood.night;
    skyMat.uniforms.uZenith.value.copy(mood.zenith);
    skyMat.uniforms.uHorizon.value.copy(mood.horizon);
    skyMat.uniforms.uSunColor.value.copy(mood.sunColor);
    skyMesh.position.copy(camera.position);
    oceanMat.uniforms.uFogColor.value.copy(mood.fogColor);
    oceanMat.uniforms.uNightFactor.value = mood.night;

    entSun.position.copy(camera.position).addScaledVector(mood.sunDir, 120);
    entSun.color.copy(mood.sunColor);
    entSun.intensity = 2.0 * (1 - mood.night * 0.85);

    post.finalMat.uniforms.uExposure.value = mood.exposure;
    post.finalMat.uniforms.uBloomStrength.value = (enableBloom && debugMode === 0) ? mood.bloom : 0.0;
    post.finalMat.uniforms.uTime.value = elapsed;
    post.finalMat.uniforms.uWarmth.value = mood.golden * 0.055;

    if (forceRender) {
      post.render(scene, camera, enableBloom && debugMode === 0);
    }
  }

  // Expose deterministic inspection & MP4 frame-capture API!
  let captureFrozen = false;
  window.__VOXEL_MANHATTAN__ = {
    ready: true,
    duration: WALKTHROUGH_DURATION,
    stats: mesher.stats,
    pauseLoop() { captureFrozen = true; },
    frameAt(t, dt = 1 / 30) {
      captureFrozen = true;
      activeMode = 'walkthrough';
      director.playing = false;
      director.time = Math.max(0, Math.min(WALKTHROUGH_DURATION, t));
      useLiveTod = false;
      manualCutaway = 0;
      manualChunks = false;
      manualSubwayOverlay = false;
      manualDebug = 0;
      stepFrame(dt, true);
    },
    setWalkthroughTime(t) {
      setMode('walkthrough');
      director.playing = false;
      director.time = t;
      useLiveTod = false;
      manualCutaway = 0;
      manualChunks = false;
      manualSubwayOverlay = false;
      manualDebug = 0;
      stepFrame(0.016, true);
    },
    setShot(opts) {
      customCam = { pos: opts.pos, look: opts.look };
      activeMode = 'custom';
      player.mode = 'walkthrough';
      player.targetHighlight.visible = false;
      if ($('hotbar')) $('hotbar').style.display = 'none';
      if ($('wt-bar')) $('wt-bar').style.display = 'none';
      if ($('subway-hud')) $('subway-hud').style.display = 'none';
      if (opts.trainPos !== undefined && entities.trains[opts.trainIdx ?? 0]) {
        const tr = entities.trains[opts.trainIdx ?? 0];
        tr.pos = opts.trainPos;
        tr.dwell = 5.0;
      }
      if (opts.hudMin !== undefined) document.body.classList.toggle('hud-min', !!opts.hudMin);
      useLiveTod = opts.tod !== undefined;
      if (opts.tod !== undefined) manualTod = opts.tod;
      manualCutaway = opts.cutaway ?? 0;
      manualChunks = opts.chunks ?? false;
      manualSubwayOverlay = opts.subwayOverlay ?? false;
      manualDebug = opts.debug ?? 0;
      stepFrame(0.016, true);
    },
  };

  let lastTs = performance.now();
  function loop(ts) {
    const dt = Math.min(0.05, Math.max(0.001, (ts - lastTs) / 1000));
    lastTs = ts;
    if (!captureFrozen) stepFrame(dt, true);
    requestAnimationFrame(loop);
  }
  requestAnimationFrame(loop);
}

boot().catch((err) => {
  console.error('Voxel Manhattan boot failed:', err);
  if (loadMsg) loadMsg.textContent = `Error: ${err.message}`;
});
