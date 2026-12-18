/**
 * Voxel New York — Golden Sunrise Ultra
 * Lead Systems Integrator entry point (`src/main.js`).
 */

import {
  WORLD_X,
  WORLD_Y,
  WORLD_Z,
  CAMERA_PRESETS,
  BROOKLYN_MUGGING_SPOTS,
} from './core/contracts.js';
import { VoxelStore } from './core/voxelStore.js';
import { buildTerrainAndRoads } from './world/terrainRoads.js';
import { buildCentralPark } from './world/centralPark.js';
import { buildUptown } from './world/uptown.js';
import { buildMidtown } from './world/midtown.js';
import { buildDowntown } from './world/downtown.js';
import { buildBrooklynAndBridges } from './world/brooklyn.js';
import { buildMinecraftOverworld } from './world/minecraftOverworld.js';
import { ChunkMeshManager } from './render/mesher.js';
import { UltraRenderer, InstanceBatch, mat4 } from './render/renderer.js';
import { TrafficSystem } from './entities/traffic.js';
import { CrowdSystem } from './entities/crowds.js';
import { ParticleWildlifeSystem } from './entities/particles.js';
import { MinecraftMobSystem } from './entities/minecraftMobs.js';
import { CameraControls } from './game/controls.js';
import { AudioEngine } from './game/audio.js';
import { HudUI } from './ui/hud.js';

const DEFAULT_TIME_OF_DAY = 6.15;
const DEFAULT_FOV_RAD = (58 * Math.PI) / 180;
const NEAR_PLANE = 0.4;
const FAR_PLANE = 1150.0;
const MAX_DT = 0.05;
const MAX_DPR = 1.5;

// Base renderer tuning matched to UltraRenderer defaults & HUD normalized sliders:
// HUD { godRays: 1.0, bloom: 0.65, fogDensity: 1.0, cloudDensity: 1.0, waterQuality: 1.0 }
const BASE_GOD_RAYS = 1.05;
const BASE_BLOOM_SCALE = 0.44 / 0.65;
const BASE_FOG_DENSITY = 0.00105;
const BASE_CLOUD_DENSITY = 0.88;

function clamp(v, lo, hi) {
  return v < lo ? lo : v > hi ? hi : v;
}

function wrapHours(hours) {
  const n = Number(hours);
  if (!Number.isFinite(n)) return DEFAULT_TIME_OF_DAY;
  return ((n % 24) + 24) % 24;
}

function yieldPaint() {
  return new Promise((resolve) => {
    let done = false;
    const finish = () => {
      if (done) return;
      done = true;
      resolve();
    };
    if (typeof requestAnimationFrame === 'function') {
      requestAnimationFrame(() => setTimeout(finish, 0));
    }
    setTimeout(finish, 32);
  });
}

function glErrorName(gl, code) {
  if (!gl) return `GL_${code}`;
  switch (code) {
    case gl.INVALID_ENUM: return 'INVALID_ENUM';
    case gl.INVALID_VALUE: return 'INVALID_VALUE';
    case gl.INVALID_OPERATION: return 'INVALID_OPERATION';
    case gl.INVALID_FRAMEBUFFER_OPERATION: return 'INVALID_FRAMEBUFFER_OPERATION';
    case gl.OUT_OF_MEMORY: return 'OUT_OF_MEMORY';
    case gl.CONTEXT_LOST_WEBGL: return 'CONTEXT_LOST_WEBGL';
    default: return `GL_ERROR_0x${code.toString(16)}`;
  }
}

class VoxelNYCApp {
  constructor() {
    this.canvas = document.getElementById('gl-canvas');
    this.gl = null;
    this.store = null;
    this.renderer = null;
    this.mesher = null;
    this.instanceBatch = null;
    this.traffic = null;
    this.crowds = null;
    this.particles = null;
    this.minecraftMobs = null;
    this.controls = null;
    this.audio = null;
    this.hud = null;

    this.ready = false;
    this.disposed = false;
    this.contextLost = false;
    this.rafId = null;

    this.time = 0;
    this.lastFrameMs = 0;
    this.fpsSmoothed = 60;
    this.viewportWidth = 1280;
    this.viewportHeight = 720;

    this.dynamicLights = [];
    this.webglErrors = [];

    // Scratch matrices & camera object (zero GC per frame)
    this._view = mat4.create();
    this._proj = mat4.create();
    this._viewProj = mat4.create();
    this._camState = {
      pos: [374, 34, 434],
      forward: [-1, 0, 0],
      right: [0, 0, -1],
      up: [0, 1, 0],
      target: [195, 34, 345],
      fov: DEFAULT_FOV_RAD,
      aspect: 16 / 9,
      near: NEAR_PLANE,
      far: FAR_PLANE,
      view: this._view,
      proj: this._proj,
      viewProj: this._viewProj,
    };

    // Tracks HUD-scale settings cleanly alongside renderer-scale settings
    this.hudSettings = {
      timeOfDay: DEFAULT_TIME_OF_DAY,
      autoCycle: false,
      godRays: 1.0,
      bloom: 0.65,
      fogDensity: 1.0,
      cloudDensity: 1.0,
      waterQuality: 1.0,
    };

    this._onResize = this._resize.bind(this);
    this._onContextLost = this._handleContextLost.bind(this);
    this._onContextRestored = this._handleContextRestored.bind(this);
    this._onPageHide = () => this.dispose();
    this._loop = this._tick.bind(this);
  }

  _recordGlErrors(contextLabel) {
    if (!this.gl || this.contextLost) return;
    let guard = 0;
    let err = this.gl.getError();
    while (err !== this.gl.NO_ERROR && guard < 16) {
      const msg = `${contextLabel}: ${glErrorName(this.gl, err)}`;
      if (!this.webglErrors.includes(msg)) {
        this.webglErrors.push(msg);
      }
      err = this.gl.getError();
      guard++;
    }
  }

  _handleContextLost(ev) {
    ev.preventDefault();
    this.contextLost = true;
    this.webglErrors.push('CONTEXT_LOST_WEBGL');
  }

  _handleContextRestored() {
    this.contextLost = false;
  }

  _resize() {
    if (!this.canvas) return;
    const rect = this.canvas.getBoundingClientRect();
    const cssW = Math.max(1, Math.round(rect.width || window.innerWidth || 1280));
    const cssH = Math.max(1, Math.round(rect.height || window.innerHeight || 720));
    const dpr = Math.min(window.devicePixelRatio || 1, MAX_DPR);
    const bufW = Math.max(1, Math.round(cssW * dpr));
    const bufH = Math.max(1, Math.round(cssH * dpr));

    this.viewportWidth = cssW;
    this.viewportHeight = cssH;

    if (this.canvas.width !== bufW || this.canvas.height !== bufH) {
      this.canvas.width = bufW;
      this.canvas.height = bufH;
    }

    if (this.renderer && this.renderer.ready) {
      this.renderer.resize(bufW, bufH);
    }
  }

  _applySettings(partial, syncHud = true) {
    if (!partial || typeof partial !== 'object') return;
    const rendererPatch = {};

    const hasOwn = (k) => Object.prototype.hasOwnProperty.call(partial, k) && partial[k] !== undefined && partial[k] !== null;

    if (hasOwn('timeOfDay') || hasOwn('time')) {
      const raw = hasOwn('timeOfDay') ? partial.timeOfDay : partial.time;
      const hours = wrapHours(raw);
      this.hudSettings.timeOfDay = hours;
      rendererPatch.timeOfDay = hours;
    }

    if (hasOwn('autoCycle') || hasOwn('autoSunCycle') || hasOwn('autoTime')) {
      const raw = hasOwn('autoCycle')
        ? partial.autoCycle
        : hasOwn('autoSunCycle')
          ? partial.autoSunCycle
          : partial.autoTime;
      const enabled = Boolean(raw);
      this.hudSettings.autoCycle = enabled;
      rendererPatch.autoCycleSun = enabled;
    }

    if (hasOwn('godRaysIntensity')) {
      const v = clamp(Number(partial.godRaysIntensity), 0, 3.0);
      if (Number.isFinite(v)) {
        rendererPatch.godRaysIntensity = v;
        this.hudSettings.godRays = clamp(v / BASE_GOD_RAYS, 0, 2.0);
      }
    } else if (hasOwn('godRays')) {
      const v = clamp(Number(partial.godRays), 0, 2.0);
      if (Number.isFinite(v)) {
        this.hudSettings.godRays = v;
        rendererPatch.godRaysIntensity = v * BASE_GOD_RAYS;
      }
    }

    if (hasOwn('bloomIntensity')) {
      const v = clamp(Number(partial.bloomIntensity), 0, 2.0);
      if (Number.isFinite(v)) {
        rendererPatch.bloomIntensity = v;
        this.hudSettings.bloom = clamp(v / BASE_BLOOM_SCALE, 0, 1.5);
      }
    } else if (hasOwn('bloom') || hasOwn('bloomStrength')) {
      const raw = hasOwn('bloom') ? partial.bloom : partial.bloomStrength;
      const v = clamp(Number(raw), 0, 1.5);
      if (Number.isFinite(v)) {
        this.hudSettings.bloom = v;
        rendererPatch.bloomIntensity = v * BASE_BLOOM_SCALE;
      }
    }

    if (hasOwn('fogDensity') || hasOwn('fog') || hasOwn('mist')) {
      const raw = Number(
        hasOwn('fogDensity') ? partial.fogDensity : hasOwn('fog') ? partial.fog : partial.mist
      );
      if (Number.isFinite(raw) && raw >= 0) {
        // Distinguish raw shader fog density (e.g. 0.0021) from HUD multiplier (0..2.0)
        if (raw > 0 && raw < 0.05) {
          rendererPatch.fogDensity = raw;
          this.hudSettings.fogDensity = clamp(raw / BASE_FOG_DENSITY, 0, 2.0);
        } else {
          const mult = clamp(raw, 0, 2.0);
          this.hudSettings.fogDensity = mult;
          rendererPatch.fogDensity = mult * BASE_FOG_DENSITY;
        }
      }
    }

    if (hasOwn('cloudDensity') || hasOwn('clouds')) {
      const raw = Number(hasOwn('cloudDensity') ? partial.cloudDensity : partial.clouds);
      if (Number.isFinite(raw)) {
        const v = clamp(raw, 0, 1.5);
        this.hudSettings.cloudDensity = v;
        rendererPatch.cloudDensity = v * BASE_CLOUD_DENSITY;
      }
    }

    if (hasOwn('waterQuality') || hasOwn('water')) {
      const raw = Number(hasOwn('waterQuality') ? partial.waterQuality : partial.water);
      if (Number.isFinite(raw)) {
        const v = clamp(raw, 0.5, 1.5);
        this.hudSettings.waterQuality = v;
        rendererPatch.waterQuality = v;
      }
    }

    if (hasOwn('renderDistance')) {
      const v = clamp(Number(partial.renderDistance), 120, 960);
      if (Number.isFinite(v)) rendererPatch.renderDistance = v;
    }

    if (hasOwn('exposure')) {
      const v = clamp(Number(partial.exposure), 0.3, 2.5);
      if (Number.isFinite(v)) rendererPatch.exposure = v;
    }

    if (this.renderer && Object.keys(rendererPatch).length > 0) {
      this.renderer.setSettings(rendererPatch);
    }

    if (syncHud && this.hud) {
      this.hud.syncSettings(this.hudSettings);
    }
  }

  _buildCameraState() {
    const basis = this.controls.getCameraBasis();
    const aspect = this.viewportWidth / Math.max(1, this.viewportHeight);
    const pos = basis.pos;
    const fwd = basis.forward;
    const up = basis.up;

    mat4.lookAt(
      this._view,
      pos[0], pos[1], pos[2],
      pos[0] + fwd[0], pos[1] + fwd[1], pos[2] + fwd[2],
      up[0], up[1], up[2]
    );
    mat4.perspective(this._proj, DEFAULT_FOV_RAD, aspect, NEAR_PLANE, FAR_PLANE);
    mat4.multiply(this._viewProj, this._proj, this._view);

    const cam = this._camState;
    cam.pos = pos;
    cam.forward = fwd;
    cam.right = basis.right;
    cam.up = up;
    cam.target = basis.target;
    cam.fov = DEFAULT_FOV_RAD;
    cam.aspect = aspect;
    return cam;
  }

  _stepSimulation(dt) {
    this.time += dt;

    if (this.controls) {
      this.controls.update(dt);
    }

    if (this.mesher) {
      this.mesher.rebuildDirtyChunks(4);
    }

    this.dynamicLights.length = 0;

    if (this.instanceBatch) {
      this.instanceBatch.reset();
    }

    if (this.traffic) {
      this.traffic.update(dt, this.time, this.dynamicLights);
      this.traffic.render(this.instanceBatch);
    }

    if (this.crowds) {
      this.crowds.update(dt, this.time, this.dynamicLights);
      this.crowds.render(this.instanceBatch);
    }

    const timeOfDay = this.renderer ? this.renderer.settings.timeOfDay : this.hudSettings.timeOfDay;
    const camPos = this.controls ? this.controls.pos : this._camState.pos;

    if (this.particles) {
      this.particles.update(dt, this.time, timeOfDay, camPos);
      this.particles.render(this.instanceBatch);
    }

    if (this.minecraftMobs) {
      this.minecraftMobs.update(dt, this.time);
      this.minecraftMobs.render(this.instanceBatch);
    }

    if (this.audio) {
      this.audio.update(dt, camPos, timeOfDay);
    }
  }

  _renderScene(dt) {
    if (!this.renderer || !this.renderer.ready || this.contextLost) return;

    const cam = this._buildCameraState();

    this.renderer.renderFrame({
      camera: cam,
      time: this.time,
      dt,
      chunkManager: this.mesher,
      store: this.store,
      entityBatch: this.instanceBatch,
      extraLights: this.dynamicLights,
      hoverBlock: this.controls && this.controls.mode === 'walk' ? this.controls.hoveredBlock : null,
    });

    // Keep HUD clock & slider synced when Auto Sun Cycle advances timeOfDay
    const currentTod = this.renderer.settings.timeOfDay;
    if (this.renderer.settings.autoCycleSun) {
      this.hudSettings.timeOfDay = currentTod;
    }

    if (this.hud) {
      const entityCount =
        (this.traffic ? this.traffic.getCount() : 0) +
        (this.crowds ? this.crowds.getCount() : 0) +
        (this.minecraftMobs ? this.minecraftMobs.getCount() : 0);

      this.hud.updateTelemetry({
        fps: this.fpsSmoothed,
        camPos: cam.pos,
        timeOfDay: currentTod,
        mode: this.controls ? this.controls.mode : 'fly',
        presetId: this.controls ? this.controls.currentPresetId : CAMERA_PRESETS[0]?.id,
        entityCount,
      });

      if (this.crowds) {
        const annotations = this.crowds.getWorldAnnotations();
        this.hud.updateWorldPins(
          annotations,
          cam.viewProj,
          this.viewportWidth,
          this.viewportHeight,
          cam.pos
        );
      }
    }
  }

  _tick(nowMs) {
    if (this.disposed) return;
    this.rafId = requestAnimationFrame(this._loop);

    const rawDt = this.lastFrameMs > 0 ? (nowMs - this.lastFrameMs) * 0.001 : (1 / 60);
    this.lastFrameMs = nowMs;
    const dt = clamp(rawDt, 0.0001, MAX_DT);

    if (rawDt > 0.0001) {
      const instFps = 1.0 / rawDt;
      this.fpsSmoothed = this.fpsSmoothed * 0.9 + Math.min(instFps, 240) * 0.1;
    }

    this._stepSimulation(dt);
    this._renderScene(dt);
  }

  _renderImmediate() {
    this._stepSimulation(0);
    this._renderScene(0);
    this._recordGlErrors('renderImmediate');
  }

  async init() {
    this.audio = new AudioEngine();

    this.hud = new HudUI({
      onPresetSelect: (presetId) => {
        this.audio?.init();
        this.goToPreset(presetId, false);
      },
      onModeChange: (mode) => {
        this.audio?.init();
        this.controls?.setMode(mode);
      },
      onSettingsChange: (partial) => {
        this.audio?.init();
        this._applySettings(partial, false);
      },
      onToggleMute: () => {
        this.audio?.init();
        const muted = this.audio ? this.audio.toggleMute() : true;
        this.hud?.setMuted(muted);
      },
      onSlotSelect: (slotIndex) => {
        this.audio?.init();
        this.controls?.selectSlot(slotIndex);
      },
    });
    this.hud.setMuted(this.audio.isMuted);
    this.hud.syncSettings(this.hudSettings);

    if (!this.canvas) {
      this.webglErrors.push('Canvas #gl-canvas not found');
      this.hud.setProgress(0, 'Error: canvas #gl-canvas missing.');
      this._exposeHook();
      return;
    }

    this.canvas.addEventListener('webglcontextlost', this._onContextLost, false);
    this.canvas.addEventListener('webglcontextrestored', this._onContextRestored, false);
    window.addEventListener('resize', this._onResize, false);
    window.addEventListener('pagehide', this._onPageHide, false);

    // 5%: Creating WebGL2 context & compiling Ultra Shaders + PBR Texture Arrays
    this.hud.setProgress(5, 'Creating WebGL2 context & compiling Ultra Shaders + PBR Texture Arrays');
    await yieldPaint();

    this.gl = this.canvas.getContext('webgl2', {
      antialias: false, // Post-FX runs HDR MRT -> Bloom -> Composite
      alpha: false,
      depth: true,
      stencil: false,
      powerPreference: 'high-performance',
      preserveDrawingBuffer: false,
    });

    if (!this.gl) {
      this.webglErrors.push('WebGL2 context unavailable');
      this.hud.setProgress(5, 'Error: WebGL2 is required to render Voxel New York.');
      this._exposeHook();
      return;
    }

    this._resize();

    this.renderer = new UltraRenderer(this.gl, {
      settings: {
        timeOfDay: DEFAULT_TIME_OF_DAY,
        godRaysIntensity: this.hudSettings.godRays * BASE_GOD_RAYS,
        bloomIntensity: this.hudSettings.bloom * BASE_BLOOM_SCALE,
        fogDensity: this.hudSettings.fogDensity * BASE_FOG_DENSITY,
        cloudDensity: this.hudSettings.cloudDensity * BASE_CLOUD_DENSITY,
        waterQuality: this.hudSettings.waterQuality,
        autoCycleSun: this.hudSettings.autoCycle,
        renderDistance: 580,
        exposure: 1.08,
      },
    });
    if (this.renderer.webglError) {
      this.webglErrors.push(this.renderer.webglError);
    }
    this._recordGlErrors('rendererInit');

    // 15%: Sculpting Manhattan, Brooklyn, Hudson & East Rivers, Streets & Subway
    this.hud.setProgress(15, 'Sculpting Manhattan, Brooklyn, Hudson & East Rivers, Streets & Subway');
    await yieldPaint();

    this.store = new VoxelStore();
    this.store.trackDirty = false;
    buildTerrainAndRoads(this.store);

    // 32%: Growing Expansive Central Park (Reservoir, Lakes, Bridges, Forests)
    this.hud.setProgress(32, 'Growing Expansive Central Park (Reservoir, Lakes, Bridges, Forests)');
    await yieldPaint();
    buildCentralPark(this.store);

    // 46%: Constructing Upper West & Upper East Side Museums & Towers
    this.hud.setProgress(46, 'Constructing Upper West & Upper East Side Museums & Towers');
    await yieldPaint();
    buildUptown(this.store);

    // 60%: Raising Midtown, Times Square, Empire State & Chrysler Building
    this.hud.setProgress(60, 'Raising Midtown, Times Square, Empire State & Chrysler Building');
    await yieldPaint();
    buildMidtown(this.store);

    // 74%: Building Downtown, One WTC, Wall Street & Statue of Liberty
    this.hud.setProgress(74, 'Building Downtown, One WTC, Wall Street & Statue of Liberty');
    await yieldPaint();
    buildDowntown(this.store);

    // 84%: Spanning Brooklyn Bridge, Manhattan Bridge & Gritty Brooklyn Alleys
    this.hud.setProgress(84, 'Spanning Brooklyn Bridge, Manhattan Bridge & Gritty Brooklyn Alleys');
    await yieldPaint();
    buildBrooklynAndBridges(this.store);

    // 88%: Sculpting Minecraft Overworld Biomes & Village...
    this.hud.setProgress(88, 'Sculpting Minecraft Overworld Biomes & Village...');
    await yieldPaint();
    buildMinecraftOverworld(this.store);

    // Re-enable live dirty-chunk tracking for Minecraft block breaking/placing
    this.store.dirtyChunks.clear();
    this.store.trackDirty = true;

    // 92%: Computing Smooth Voxel Lighting & Meshing Chunks
    this.hud.setProgress(92, 'Computing Smooth Voxel Lighting & Meshing Chunks');
    await yieldPaint();

    const heroPreset = CAMERA_PRESETS[0];
    this.mesher = new ChunkMeshManager(this.gl, this.store);
    this.mesher.computeLighting();

    const camStartX = heroPreset ? heroPreset.pos[0] : WORLD_X * 0.5;
    const camStartZ = heroPreset ? heroPreset.pos[2] : WORLD_Z * 0.5;
    const BATCH_CHUNKS = 192;
    let totalMeshed = 0;
    const totalChunks = this.mesher.totalChunks || 2688;

    while (true) {
      const res = this.mesher.buildBatch(BATCH_CHUNKS, camStartX, camStartZ);
      totalMeshed += res.built;
      const pct = 92 + Math.min(6, (totalMeshed / Math.max(1, totalChunks)) * 6);
      this.hud.setProgress(pct, `Computing Smooth Voxel Lighting & Meshing Chunks (${totalMeshed}/${totalChunks})`);
      if (res.remaining <= 0 || res.built === 0) break;
      await yieldPaint();
    }
    this.store.dirtyChunks.clear();
    this._recordGlErrors('meshing');

    // 100%: Spawning NYC Traffic, Pedestrians, Brooklyn Muggings & Sunrise Wildlife
    this.hud.setProgress(99, 'Spawning NYC Traffic, Pedestrians, Brooklyn Muggings & Sunrise Wildlife');
    await yieldPaint();

    this.instanceBatch = new InstanceBatch(36000);
    this.traffic = new TrafficSystem(this.store);
    this.crowds = new CrowdSystem(this.store);
    this.particles = new ParticleWildlifeSystem(this.store);
    this.minecraftMobs = new MinecraftMobSystem(this.store);

    this.controls = new CameraControls(this.canvas, this.store, {
      onBlockChanged: (_x, _y, _z, _newId, _prevId, action) => {
        if (action === 'break') this.audio?.playBlockBreak();
        else if (action === 'place') this.audio?.playBlockPlace();
      },
      onPresetChanged: (preset) => {
        if (preset && typeof preset.timeOfDay === 'number') {
          this._applySettings({ timeOfDay: preset.timeOfDay }, true);
        }
      },
      onModeChanged: (mode) => {
        this.hud?.updateTelemetry({ mode });
      },
      onHotbarChanged: (hotbar, selectedSlot) => {
        this.hud?.setHotbar(hotbar, selectedSlot);
      },
      onPointerLockChange: (locked) => {
        this.hud?.setPointerLocked(locked);
      },
      onFootstep: () => {
        this.audio?.playFootstep();
      },
      onFirstInteraction: () => {
        this.audio?.init();
      },
    });

    this.hud.setHotbar(this.controls.hotbar, this.controls.selectedSlot);

    // Start directly on the HERO SUNRISE SHOT (CAMERA_PRESETS[0], timeOfDay = 6.15)
    if (heroPreset) {
      this.controls.goToPreset(heroPreset.id, true);
      this._applySettings({ timeOfDay: heroPreset.timeOfDay ?? DEFAULT_TIME_OF_DAY }, true);
    }

    // Expose verification hook before first render
    this._exposeHook();

    // Render opening frame cleanly before revealing the city
    this._stepSimulation(1 / 60);
    this._renderScene(1 / 60);
    this._recordGlErrors('firstFrame');

    this.ready = Boolean(this.renderer && this.renderer.ready && this.mesher.builtCount > 0);
    this.hud.setProgress(100, 'Welcome to New York City — Golden Sunrise Ultra');
    this.hud.hideLoader();

    this.lastFrameMs = performance.now();
    this.rafId = requestAnimationFrame(this._loop);
  }

  goToPreset(id, instant = true) {
    if (!this.controls) return false;
    const preset = CAMERA_PRESETS.find((p) => p.id === id) || null;
    if (!preset) return false;
    if (this.controls.mode === 'tour') {
      this.controls.setMode('fly');
    }
    this.controls.goToPreset(preset.id, instant);
    if (typeof preset.timeOfDay === 'number') {
      this._applySettings({ timeOfDay: preset.timeOfDay }, true);
    }
    if (instant) {
      this._renderImmediate();
    }
    return true;
  }

  setView(pos, target) {
    if (!this.controls || !Array.isArray(pos) || !Array.isArray(target)) return false;
    if (this.controls.mode === 'tour') {
      this.controls.setMode('fly');
    }
    this.controls.setView(pos, target);
    this._renderImmediate();
    return true;
  }

  setTimeOfDay(hours) {
    this._applySettings({ timeOfDay: hours }, true);
    this._renderImmediate();
  }

  setSettings(partial) {
    this._applySettings(partial, true);
    this._renderImmediate();
  }

  setHudVisible(visible) {
    this.hud?.setHudVisible(visible);
  }

  setPinsVisible(visible) {
    this.hud?.setPinsVisible(visible);
    if (this.hud && this.crowds) {
      this.hud.updateWorldPins(
        this.crowds.getWorldAnnotations(),
        this._camState.viewProj,
        this.viewportWidth,
        this.viewportHeight,
        this._camState.pos
      );
    }
  }

  stepFrames(n = 1) {
    const count = Math.max(1, Math.min(120, Math.floor(Number(n) || 1)));
    const dt = 1 / 60;
    for (let i = 0; i < count; i++) {
      this._stepSimulation(dt);
    }
    this._renderScene(dt);
    this._recordGlErrors('stepFrames');
    return this.getStats();
  }

  getStats() {
    this._recordGlErrors('getStats');
    const rStats = this.renderer ? this.renderer.getStats() : {};
    const mStats = this.mesher ? this.mesher.getStats() : {};
    const errors = this.webglErrors.slice();
    if (rStats.webglError && !errors.includes(rStats.webglError)) {
      errors.push(rStats.webglError);
    }

    return {
      fps: Math.round(this.fpsSmoothed),
      drawCalls: rStats.drawCalls ?? 0,
      triangles: rStats.triangles ?? 0,
      chunksTotal: mStats.totalChunks ?? 0,
      chunksRendered: rStats.chunksRendered ?? 0,
      entityBoxes: rStats.entityBoxes ?? 0,
      trafficCount: this.traffic ? this.traffic.getCount() : 0,
      crowdCount: this.crowds ? this.crowds.getCount() : 0,
      particleCount: this.particles ? this.particles.getCount() : 0,
      mobCount: this.minecraftMobs ? this.minecraftMobs.getCount() : 0,
      webglErrors: errors,
      ready: this.ready,
      landmarks: this.store ? this.store.landmarks : {},
    };
  }

  _exposeHook() {
    const app = this;
    window.__VOXEL_NYC__ = {
      get ready() {
        return app.ready;
      },
      goToPreset: (id) => app.goToPreset(id, true),
      setView: (pos, target) => app.setView(pos, target),
      setTimeOfDay: (hours) => app.setTimeOfDay(hours),
      setSettings: (partial) => app.setSettings(partial),
      setHudVisible: (visible) => app.setHudVisible(visible),
      setPinsVisible: (visible) => app.setPinsVisible(visible),
      stepFrames: (n) => app.stepFrames(n),
      getStats: () => app.getStats(),
      presets: CAMERA_PRESETS,
      muggingSpots: BROOKLYN_MUGGING_SPOTS,
    };
  }

  dispose() {
    if (this.disposed) return;
    this.disposed = true;
    this.ready = false;

    if (this.rafId !== null) {
      cancelAnimationFrame(this.rafId);
      this.rafId = null;
    }

    window.removeEventListener('resize', this._onResize);
    window.removeEventListener('pagehide', this._onPageHide);
    if (this.canvas) {
      this.canvas.removeEventListener('webglcontextlost', this._onContextLost);
      this.canvas.removeEventListener('webglcontextrestored', this._onContextRestored);
    }

    this.controls?.dispose();
    this.hud?.dispose();
    this.audio?.dispose();
    this.mesher?.dispose();
    this.renderer?.dispose();
  }
}

const app = new VoxelNYCApp();
app.init().catch((err) => {
  console.error('[VoxelNYC] Fatal startup error:', err);
  app.webglErrors.push(String(err && err.stack ? err.stack : err));
  app.hud?.setProgress(0, `Startup failed: ${err && err.message ? err.message : err}`);
  app._exposeHook();
});
