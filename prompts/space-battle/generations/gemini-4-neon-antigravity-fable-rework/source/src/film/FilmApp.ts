import * as THREE from 'three';
import { Actor } from './FilmActors';
import { FilmFX } from './FilmFX';
import { FilmOverlay, loadFilmFont } from './FilmOverlay';
import { DEFAULT_LOOK, FilmPost, type PostLook } from './FilmPost';
import { FilmSky } from './FilmSky';
import { installSeededMathRandom, Rng } from './rng';

/**
 * Deterministic film sequencer.
 *
 * Output frame N always shows scene time N/60 exactly: nothing is driven by the wall clock. Each
 * frame is cut into equal sub-steps; the simulation advances on every sub-step and the scene is
 * rendered on those that fall inside the shutter, then averaged. A scene can be rendered on its
 * own, or re-rendered, and produces the same pixels.
 */

export const FILM_FPS = 60;

export interface FilmEvent {
  /** Film time in seconds from the first frame. */
  t: number;
  name: string;
  scene: string;
  [key: string]: unknown;
}

export interface SceneCtx {
  readonly group: THREE.Group;
  readonly camera: THREE.PerspectiveCamera;
  readonly fx: FilmFX;
  readonly sky: FilmSky;
  readonly rng: Rng;
  readonly actors: Actor[];
  /** Reuse an expensive object (a built model) across re-renders of the same scene. */
  cached<T>(key: string, make: () => T): T;
  /** Run `fn` when scene time reaches `time`. */
  at(time: number, fn: (t: number) => void): void;
  /** Record a cue for the sound mix at the current film time. */
  event(name: string, data?: Record<string, unknown>): void;
  add(actor: Actor): Actor;
}

export interface FilmScene {
  readonly name: string;
  /** Scenes that share a seed draw identical random streams (used to loop the film seamlessly). */
  readonly seed?: number;
  /** Seconds of simulation to run before the scene's first frame, so it opens mid-action. */
  readonly preroll?: number;
  /** Create actors and schedule events. Runs every time the scene is (re)started. */
  build(ctx: SceneCtx): void;
  /** Film seconds since the scene's first frame to scene seconds. Monotonic. Default: identity. */
  warp?(tf: number): number;
  /** Place the camera, and anything else not driven by an Actor, at scene time `ts`. */
  pose(ctx: SceneCtx, ts: number, tf: number): void;
  /** Extra per-sample drawing (beams, glints) after engines. */
  draw?(ctx: SceneCtx, ts: number): void;
  /** Bespoke simulation per sub-step. */
  step?(ctx: SceneCtx, ts: number, dt: number): void;
  overlay?(overlay: FilmOverlay, tf: number, duration: number): void;
  /**
   * Least motion-blur samples for the frame at `tf`. The sequencer measures how fast the camera
   * turns and the actors cross the frame, but not scenery rushing past the lens; a shot that skims
   * a surface asks for what it needs here.
   */
  samples?(tf: number): number;
  /** Per-frame grade: partial look overrides plus an optional fade. */
  grade?(tf: number, duration: number): Partial<PostLook> & { fade?: number; fadeColor?: number };
}

export interface TimelineEntry {
  scene: FilmScene;
  frames: number;
}

interface Slot extends TimelineEntry {
  start: number;
  index: number;
}

interface QueuedEvent {
  time: number;
  order: number;
  fn: (t: number) => void;
}

export interface FilmOptions {
  width: number;
  height: number;
  /** Rendered samples per frame. */
  samples: number;
  /** Fraction of the frame interval the shutter is open (0.5 = 180 degrees). */
  shutter: number;
  seed: number;
  /** Inspection camera: replaces every shot's camera so choreography can be checked from outside. */
  debugCam?: { pos: [number, number, number]; look: [number, number, number]; fov: number } | null;
}

export class FilmApp {
  readonly renderer: THREE.WebGLRenderer;
  readonly scene = new THREE.Scene();
  readonly camera: THREE.PerspectiveCamera;
  readonly post: FilmPost;
  readonly sky: FilmSky;
  readonly fx: FilmFX;
  readonly overlay: FilmOverlay;
  readonly events: FilmEvent[] = [];
  private readonly slots: Slot[] = [];
  private readonly cache = new Map<string, unknown>();
  private readonly queue: QueuedEvent[] = [];
  private readonly actors: Actor[] = [];
  private readonly group = new THREE.Group();
  private active: Slot | null = null;
  private nextLocalFrame = -1;
  private ctx: SceneCtx | null = null;
  private filmNow = 0;
  private order = 0;
  private pixels: Uint8Array | null = null;
  totalFrames = 0;

  constructor(readonly canvas: HTMLCanvasElement, readonly opts: FilmOptions) {
    installSeededMathRandom(opts.seed);
    canvas.width = opts.width;
    canvas.height = opts.height;
    this.renderer = new THREE.WebGLRenderer({
      canvas,
      antialias: false,
      alpha: false,
      powerPreference: 'high-performance',
      preserveDrawingBuffer: true,
    });
    this.renderer.setPixelRatio(1);
    this.renderer.setSize(opts.width, opts.height, false);
    this.renderer.shadowMap.enabled = false;
    this.scene.background = new THREE.Color(0x000000);
    this.camera = new THREE.PerspectiveCamera(50, opts.width / opts.height, 0.5, 14000);
    this.scene.add(this.camera);
    this.group.name = 'FilmSceneRoot';
    this.scene.add(this.group);
    this.sky = new FilmSky(this.scene, this.renderer, { seed: opts.seed });
    this.sky.pixelHeight = opts.height;
    this.fx = new FilmFX(this.scene, new Rng(opts.seed), 27000);
    this.post = new FilmPost(this.renderer, this.scene, this.camera, opts.width, opts.height);
    this.overlay = new FilmOverlay(opts.width, opts.height);
  }

  async init(timeline: TimelineEntry[]): Promise<void> {
    await loadFilmFont();
    let start = 0;
    timeline.forEach((entry, index) => {
      this.slots.push({ ...entry, start, index });
      start += entry.frames;
    });
    this.totalFrames = start;
  }

  info(): { width: number; height: number; fps: number; totalFrames: number; samples: number; scenes: Array<{ name: string; start: number; frames: number }> } {
    return {
      width: this.opts.width,
      height: this.opts.height,
      fps: FILM_FPS,
      totalFrames: this.totalFrames,
      samples: this.opts.samples,
      scenes: this.slots.map((s) => ({ name: s.scene.name, start: s.start, frames: s.frames })),
    };
  }

  private slotFor(frame: number): Slot {
    for (const s of this.slots) if (frame >= s.start && frame < s.start + s.frames) return s;
    throw new Error(`Frame ${frame} is outside the film (0..${this.totalFrames - 1})`);
  }

  private activate(slot: Slot): void {
    // Tear down whatever the previous scene left in the world.
    for (const child of [...this.group.children]) this.group.remove(child);
    this.actors.length = 0;
    this.queue.length = 0;
    this.order = 0;
    const sceneSeed = slot.scene.seed ?? slot.index + 1;
    const rng = new Rng(this.opts.seed ^ Math.imul(sceneSeed, 0x9e3779b1));
    this.fx.reset(rng.fork(1));
    installSeededMathRandom(this.opts.seed + sceneSeed * 977);
    this.post.look = { ...DEFAULT_LOOK };
    this.camera.near = 0.5;
    this.camera.far = 14000;
    this.camera.fov = 50;
    this.camera.updateProjectionMatrix();
    this.sky.setPlanet(null);
    this.sky.setDust(0);
    this.sky.setKey(1);
    // Drop cues from an earlier render of this scene.
    for (let i = this.events.length - 1; i >= 0; i--) if (this.events[i].scene === slot.scene.name) this.events.splice(i, 1);

    const self = this;
    const ctx: SceneCtx = {
      group: this.group,
      camera: this.camera,
      fx: this.fx,
      sky: this.sky,
      rng: rng.fork(2),
      actors: this.actors,
      cached<T>(key: string, make: () => T): T {
        const k = `${slot.index}:${key}`;
        if (!self.cache.has(k)) self.cache.set(k, make());
        return self.cache.get(k) as T;
      },
      at(time, fn) {
        self.queue.push({ time, order: self.order++, fn });
        self.queue.sort((a, b) => a.time - b.time || a.order - b.order);
      },
      event(name, data) {
        self.events.push({ t: Math.round(self.filmNow * 1e4) / 1e4, name, scene: slot.scene.name, ...(data ?? {}) });
      },
      add(actor) {
        self.actors.push(actor);
        if (!actor.root.parent) self.group.add(actor.root);
        return actor;
      },
    };
    this.ctx = ctx;
    this.active = slot;
    this.nextLocalFrame = 0;
    slot.scene.build(ctx);

    // Pre-roll: simulate up to the first frame without rendering.
    const pre = slot.scene.preroll ?? 0;
    if (pre > 0) {
      const t0 = this.warp(slot, 0);
      const steps = Math.ceil(pre * 960);
      this.filmNow = slot.start / FILM_FPS;
      for (let i = 0; i < steps; i++) {
        const a = t0 - pre + (pre * i) / steps;
        const b = t0 - pre + (pre * (i + 1)) / steps;
        this.poseAll(slot, a, 0);
        this.simulate(slot, a, b);
      }
    }
  }

  private warp(slot: Slot, tf: number): number {
    return slot.scene.warp ? slot.scene.warp(tf) : tf;
  }

  private poseAll(slot: Slot, ts: number, tf: number): void {
    const ctx = this.ctx as SceneCtx;
    for (const a of this.actors) a.pose(ts);
    slot.scene.pose(ctx, ts, tf);
    const dbg = this.opts.debugCam;
    if (dbg) {
      this.camera.position.set(dbg.pos[0], dbg.pos[1], dbg.pos[2]);
      this.camera.up.set(0, 1, 0);
      this.camera.lookAt(dbg.look[0], dbg.look[1], dbg.look[2]);
      if (this.camera.fov !== dbg.fov) {
        this.camera.fov = dbg.fov;
        this.camera.updateProjectionMatrix();
      }
    }
    this.camera.updateMatrixWorld(true);
  }

  private simulate(slot: Slot, ts0: number, ts1: number): void {
    const ctx = this.ctx as SceneCtx;
    while (this.queue.length && this.queue[0].time < ts1) {
      const ev = this.queue.shift() as QueuedEvent;
      ev.fn(Math.max(ev.time, ts0));
    }
    const dt = ts1 - ts0;
    if (dt > 0) {
      slot.scene.step?.(ctx, ts0, dt);
      this.fx.update(dt);
    }
  }

  /**
   * Samples needed so motion blur stays continuous: the faster the picture moves across the
   * shutter, the more sub-frame renders it takes before the steps between them disappear. A pure
   * function of the frame, so a re-render makes the same choice.
   */
  private samplesFor(slot: Slot, f: number): number {
    const base = this.opts.samples;
    if (base <= 1) return base;
    const tfA = f / FILM_FPS;
    const tfB = (f + this.opts.shutter) / FILM_FPS;
    if (this.ndcA.length < this.actors.length * 3) {
      this.ndcA = new Float32Array(this.actors.length * 3 + 48);
      this.ndcB = new Float32Array(this.actors.length * 3 + 48);
    }
    this.poseAll(slot, this.warp(slot, tfA), tfA);
    this.qA.copy(this.camera.quaternion);
    const pxPerRad = this.opts.height / THREE.MathUtils.degToRad(this.camera.fov);
    this.projectActors(this.ndcA);
    this.poseAll(slot, this.warp(slot, tfB), tfB);
    this.projectActors(this.ndcB);
    let px = this.qA.angleTo(this.camera.quaternion) * pxPerRad;
    for (let i = 0; i < this.actors.length; i++) {
      const ax = this.ndcA[i * 3], ay = this.ndcA[i * 3 + 1], az = this.ndcA[i * 3 + 2];
      const bx = this.ndcB[i * 3], by = this.ndcB[i * 3 + 1], bz = this.ndcB[i * 3 + 2];
      if (az <= 0 || bz <= 0 || Math.abs(ax) > 1.3 || Math.abs(ay) > 1.3) continue;
      const d = Math.hypot((bx - ax) * this.opts.width * 0.5, (by - ay) * this.opts.height * 0.5);
      if (d > px) px = d;
    }
    const want = Math.ceil(px / 4 / 4) * 4;
    return Math.min(32, Math.max(base, want, slot.scene.samples?.(tfA) ?? 0));
  }

  private readonly qA = new THREE.Quaternion();
  private ndcA = new Float32Array(0);
  private ndcB = new Float32Array(0);
  private readonly proj = new THREE.Vector3();

  private projectActors(dst: Float32Array): void {
    this.camera.updateMatrixWorld(true);
    this.camera.matrixWorldInverse.copy(this.camera.matrixWorld).invert();
    for (let i = 0; i < this.actors.length; i++) {
      const a = this.actors[i];
      if (!a.alive || !a.root.visible) {
        dst[i * 3 + 2] = -1;
        continue;
      }
      this.proj.copy(a.root.position).applyMatrix4(this.camera.matrixWorldInverse);
      const depth = -this.proj.z;
      this.proj.applyMatrix4(this.camera.projectionMatrix);
      dst[i * 3] = this.proj.x;
      dst[i * 3 + 1] = this.proj.y;
      dst[i * 3 + 2] = depth;
    }
  }

  /** Advance one output frame; render it when `draw` is set. */
  private frame(slot: Slot, f: number, draw: boolean, globalFrame: number): void {
    const ctx = this.ctx as SceneCtx;
    const R = this.samplesFor(slot, f);
    const S = Math.max(1, Math.round(R / this.opts.shutter));
    if (draw) this.post.beginFrame(R);
    for (let s = 0; s < S; s++) {
      const tf0 = (f + s / S) / FILM_FPS;
      const tf1 = (f + (s + 1) / S) / FILM_FPS;
      const ts0 = this.warp(slot, tf0);
      const ts1 = this.warp(slot, tf1);
      this.filmNow = slot.start / FILM_FPS + tf0;
      this.poseAll(slot, ts0, tf0);
      if (draw && s < R) {
        this.fx.beginSample();
        for (const a of this.actors) a.drawEngines(this.fx, ts0);
        slot.scene.draw?.(ctx, ts0);
        this.fx.endSample();
        this.sky.follow(this.camera);
        this.post.addSample(globalFrame);
      }
      this.simulate(slot, ts0, ts1);
    }
    if (draw) {
      const tf = f / FILM_FPS;
      const duration = slot.frames / FILM_FPS;
      this.overlay.begin();
      slot.scene.overlay?.(this.overlay, tf, duration);
      this.post.setOverlay(this.overlay.end() ? this.overlay.texture : null);
      const g = slot.scene.grade?.(tf, duration);
      if (g) {
        const { fade, fadeColor, ...look } = g;
        this.post.look = { ...DEFAULT_LOOK, ...look };
        this.post.setFade(fade ?? 0, fadeColor ?? 0x000000);
      } else {
        this.post.setFade(0);
      }
      this.post.endFrame(globalFrame);
    }
  }

  /** Render film frame `i` to the canvas. Sequential calls are cheap; a jump re-simulates the scene. */
  renderFrame(i: number): void {
    const slot = this.slotFor(i);
    const f = i - slot.start;
    if (this.active !== slot || f < this.nextLocalFrame) this.activate(slot);
    while (this.nextLocalFrame < f) {
      this.frame(slot, this.nextLocalFrame, false, slot.start + this.nextLocalFrame);
      this.nextLocalFrame++;
    }
    this.frame(slot, f, true, i);
    this.nextLocalFrame = f + 1;
  }

  /**
   * The camera at the start of every frame, without rendering anything: position, orientation and
   * field of view exactly as the film uses them. This is what a smoothness audit should measure.
   */
  cameraTrack(): Array<{ frame: number; scene: string; pos: number[]; quat: number[]; fov: number }> {
    const out: Array<{ frame: number; scene: string; pos: number[]; quat: number[]; fov: number }> = [];
    for (const slot of this.slots) {
      this.activate(slot);
      for (let f = 0; f < slot.frames; f++) {
        const tf = f / FILM_FPS;
        this.poseAll(slot, this.warp(slot, tf), tf);
        const c = this.camera;
        out.push({
          frame: slot.start + f,
          scene: slot.scene.name,
          pos: [c.position.x, c.position.y, c.position.z],
          quat: [c.quaternion.x, c.quaternion.y, c.quaternion.z, c.quaternion.w],
          fov: c.fov,
        });
      }
    }
    // Nothing was simulated: make the next render start its scene afresh.
    this.active = null;
    return out;
  }

  /** The canvas as raw RGBA, bottom row first (as WebGL reads it). */
  readPixels(): Uint8Array {
    const { width, height } = this.opts;
    if (!this.pixels) this.pixels = new Uint8Array(width * height * 4);
    const gl = this.renderer.getContext();
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.readPixels(0, 0, width, height, gl.RGBA, gl.UNSIGNED_BYTE, this.pixels);
    return this.pixels;
  }

  /** Render frames [from, to) and POST each one, in order, to `url`. */
  async capture(from: number, to: number, url: string): Promise<number> {
    let sent = 0;
    for (let i = from; i < to; i++) {
      this.renderFrame(i);
      const body = this.readPixels();
      const res = await fetch(`${url}?frame=${i}`, { method: 'POST', body: body as unknown as BodyInit, headers: { 'Content-Type': 'application/octet-stream' } });
      if (!res.ok) throw new Error(`Frame ${i} upload failed: ${res.status}`);
      sent++;
    }
    return sent;
  }
}
