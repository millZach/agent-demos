import * as THREE from 'three';
import { buildBrickGeometry, type ExplosionBrickKind } from '../bricks/StudGeometry';
import type { Rng } from './rng';

/**
 * Deterministic effects for the film: brick debris, laser streaks, glow sprites, shock shells and
 * flash lights. All state advances only through update(dt) with the scene's own seeded Rng, so a
 * scene replays identically, and every pool is integrated at sub-frame steps so motion blur
 * samples see true in-between positions.
 */

// ---------------------------------------------------------------------------------------------
// Brick debris
// ---------------------------------------------------------------------------------------------

const _m4 = new THREE.Matrix4();
const _q = new THREE.Quaternion();
const _dq = new THREE.Quaternion();
const _v = new THREE.Vector3();
const _s = new THREE.Vector3();
const _c = new THREE.Color();
const ZERO_MATRIX = new THREE.Matrix4().makeScale(0, 0, 0);

export interface BrickSpawn {
  x: number;
  y: number;
  z: number;
  vx: number;
  vy: number;
  vz: number;
  /** World units per stud. */
  scale: number;
  r: number;
  g: number;
  b: number;
  life: number;
  /** Seconds the brick holds still (and invisible unless `visibleWhileHeld`) before it is released. */
  delay?: number;
  visibleWhileHeld?: boolean;
  /** Velocity applied at release instead of at spawn (used with `delay`). */
  heat?: number;
  spin?: number;
}

class BrickPool {
  readonly mesh: THREE.InstancedMesh;
  private readonly cap: number;
  private readonly px: Float32Array;
  private readonly py: Float32Array;
  private readonly pz: Float32Array;
  private readonly vx: Float32Array;
  private readonly vy: Float32Array;
  private readonly vz: Float32Array;
  private readonly qx: Float32Array;
  private readonly qy: Float32Array;
  private readonly qz: Float32Array;
  private readonly qw: Float32Array;
  private readonly wx: Float32Array;
  private readonly wy: Float32Array;
  private readonly wz: Float32Array;
  private readonly scale: Float32Array;
  private readonly age: Float32Array;
  private readonly life: Float32Array;
  private readonly delay: Float32Array;
  private readonly heat: Float32Array;
  private readonly held: Uint8Array;
  private readonly heatAttr: THREE.InstancedBufferAttribute;
  private cursor = 0;
  private high = 0;

  constructor(kind: ExplosionBrickKind, cap: number, material: THREE.Material, parent: THREE.Object3D) {
    this.cap = cap;
    const f = () => new Float32Array(cap);
    this.px = f();
    this.py = f();
    this.pz = f();
    this.vx = f();
    this.vy = f();
    this.vz = f();
    this.qx = f();
    this.qy = f();
    this.qz = f();
    this.qw = f();
    this.wx = f();
    this.wy = f();
    this.wz = f();
    this.scale = f();
    this.age = f();
    this.life = f();
    this.delay = f();
    this.heat = f();
    this.held = new Uint8Array(cap);
    const geom = buildBrickGeometry(kind).clone();
    this.heatAttr = new THREE.InstancedBufferAttribute(new Float32Array(cap), 1);
    this.heatAttr.setUsage(THREE.DynamicDrawUsage);
    geom.setAttribute('aHeat', this.heatAttr);
    this.mesh = new THREE.InstancedMesh(geom, material, cap);
    this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.mesh.frustumCulled = false;
    this.mesh.count = 0;
    this.mesh.name = `FilmBricks_${kind}`;
    this.mesh.setColorAt(0, _c.setRGB(1, 1, 1));
    parent.add(this.mesh);
  }

  reset(): void {
    this.cursor = 0;
    this.high = 0;
    this.life.fill(0);
    this.mesh.count = 0;
  }

  spawn(b: BrickSpawn, rng: Rng): void {
    const i = this.cursor;
    this.cursor = (this.cursor + 1) % this.cap;
    if (this.high < this.cap) this.high = Math.max(this.high, i + 1);
    this.px[i] = b.x;
    this.py[i] = b.y;
    this.pz[i] = b.z;
    this.vx[i] = b.vx;
    this.vy[i] = b.vy;
    this.vz[i] = b.vz;
    // Random initial orientation.
    const u1 = rng.next();
    const u2 = rng.next() * Math.PI * 2;
    const u3 = rng.next() * Math.PI * 2;
    const a = Math.sqrt(1 - u1);
    const c = Math.sqrt(u1);
    this.qx[i] = a * Math.sin(u2);
    this.qy[i] = a * Math.cos(u2);
    this.qz[i] = c * Math.sin(u3);
    this.qw[i] = c * Math.cos(u3);
    const spin = b.spin ?? 7;
    this.wx[i] = rng.signed() * spin;
    this.wy[i] = rng.signed() * spin;
    this.wz[i] = rng.signed() * spin;
    this.scale[i] = b.scale;
    this.age[i] = 0;
    this.life[i] = b.life;
    this.delay[i] = b.delay ?? 0;
    this.held[i] = b.visibleWhileHeld ? 1 : 0;
    this.heat[i] = b.heat ?? 0;
    this.mesh.setColorAt(i, _c.setRGB(b.r, b.g, b.b));
    if (this.mesh.instanceColor) this.mesh.instanceColor.needsUpdate = true;
  }

  update(dt: number, fields: readonly ForceField[], time: number): void {
    const n = this.high;
    for (let i = 0; i < n; i++) {
      if (this.life[i] <= 0) continue;
      if (this.delay[i] > 0) {
        this.delay[i] -= dt;
        continue;
      }
      this.age[i] += dt;
      if (this.age[i] >= this.life[i]) {
        this.life[i] = 0;
        continue;
      }
      for (let k = 0; k < fields.length; k++) {
        const fd = fields[k];
        if (time < fd.t0 || time > fd.t1) continue;
        const dx = this.px[i] - fd.x;
        const dy = this.py[i] - fd.y;
        const dz = this.pz[i] - fd.z;
        const d2 = dx * dx + dy * dy + dz * dz;
        if (d2 > fd.radius * fd.radius || d2 < 1e-4) continue;
        const d = Math.sqrt(d2);
        const fall = 1 - d / fd.radius;
        const acc = (fd.strength * fall * dt) / d;
        this.vx[i] += dx * acc;
        this.vy[i] += dy * acc;
        this.vz[i] += dz * acc;
      }
      this.px[i] += this.vx[i] * dt;
      this.py[i] += this.vy[i] * dt;
      this.pz[i] += this.vz[i] * dt;
      // Integrate orientation by the world-space angular velocity.
      const wx = this.wx[i];
      const wy = this.wy[i];
      const wz = this.wz[i];
      const w = Math.sqrt(wx * wx + wy * wy + wz * wz);
      if (w > 1e-5) {
        const half = 0.5 * w * dt;
        const sn = Math.sin(half) / w;
        _dq.set(wx * sn, wy * sn, wz * sn, Math.cos(half));
        _q.set(this.qx[i], this.qy[i], this.qz[i], this.qw[i]).premultiply(_dq);
        this.qx[i] = _q.x;
        this.qy[i] = _q.y;
        this.qz[i] = _q.z;
        this.qw[i] = _q.w;
      }
      if (this.heat[i] > 0.001) this.heat[i] *= Math.exp(-dt * 3.6);
    }
  }

  /** Write instance matrices for the current state (call before each render sample). */
  flush(): void {
    const n = this.high;
    const heat = this.heatAttr.array as Float32Array;
    for (let i = 0; i < n; i++) {
      const alive = this.life[i] > 0;
      const waiting = this.delay[i] > 0;
      if (!alive || (waiting && !this.held[i])) {
        this.mesh.setMatrixAt(i, ZERO_MATRIX);
        heat[i] = 0;
        continue;
      }
      // Shrink away over the last fifth of life instead of popping out.
      const k = this.age[i] / this.life[i];
      const fade = k > 0.8 ? Math.max(0, (1 - k) / 0.2) : 1;
      const sc = this.scale[i] * fade;
      _q.set(this.qx[i], this.qy[i], this.qz[i], this.qw[i]);
      _m4.compose(_v.set(this.px[i], this.py[i], this.pz[i]), _q, _s.set(sc, sc, sc));
      this.mesh.setMatrixAt(i, _m4);
      heat[i] = this.heat[i];
    }
    this.mesh.count = n;
    this.mesh.instanceMatrix.needsUpdate = true;
    this.heatAttr.needsUpdate = true;
  }
}

export interface ForceField {
  x: number;
  y: number;
  z: number;
  /** Acceleration at the centre in units/s^2; negative pulls inward. */
  strength: number;
  radius: number;
  t0: number;
  t1: number;
}

// ---------------------------------------------------------------------------------------------
// Streaks: camera-facing capsules for laser bolts, torpedo trails and engine plumes
// ---------------------------------------------------------------------------------------------

const STREAK_VERT = /* glsl */ `
  attribute vec3 iHead;
  attribute vec3 iTail;
  attribute vec4 iColor;   // rgb HDR, a = profile (0 bolt, 1 plume)
  attribute float iWidth;
  varying vec2 vLocal;
  varying float vLen;
  varying float vHalf;
  varying vec4 vColor;
  void main() {
    vec3 h = (viewMatrix * vec4(iHead, 1.0)).xyz;
    vec3 t = (viewMatrix * vec4(iTail, 1.0)).xyz;
    vec3 axis = h - t;
    float len = length(axis);
    vec3 ax = len > 1e-5 ? axis / len : vec3(0.0, 0.0, -1.0);
    vec3 p = mix(t, h, position.y);
    vec3 side = cross(ax, normalize(p));
    float sl = length(side);
    side = sl > 1e-3 ? side / sl : vec3(1.0, 0.0, 0.0);
    float halfW = iWidth * 0.5;
    float cap = (position.y * 2.0 - 1.0) * halfW;
    vec3 pos = p + side * position.x * halfW + ax * cap;
    vLocal = vec2(position.x * halfW, position.y * len + cap);
    vLen = len;
    vHalf = halfW;
    vColor = iColor;
    gl_Position = projectionMatrix * vec4(pos, 1.0);
  }
`;

const STREAK_FRAG = /* glsl */ `
  varying vec2 vLocal;
  varying float vLen;
  varying float vHalf;
  varying vec4 vColor;
  void main() {
    float along = clamp(vLocal.y, 0.0, vLen);
    float d = length(vec2(vLocal.x, vLocal.y - along)) / max(vHalf, 1e-5);
    if (d >= 1.0) discard;
    float core = exp(-d * d * 9.0);
    float halo = pow(1.0 - d, 2.0) * 0.38;
    float k = vLen > 1e-5 ? along / vLen : 1.0;
    // Bolts are evenly bright with a slightly hotter head; plumes burn at the head and fade out.
    float profile = mix(0.72 + 0.28 * k, pow(k, 1.6), vColor.a);
    vec3 hot = mix(vColor.rgb, vec3(1.0), core * 0.75);
    gl_FragColor = vec4(hot * (core * 1.6 + halo) * profile, 1.0);
  }
`;

class StreakBatch {
  readonly mesh: THREE.Mesh;
  private readonly geom: THREE.InstancedBufferGeometry;
  private readonly head: THREE.InstancedBufferAttribute;
  private readonly tail: THREE.InstancedBufferAttribute;
  private readonly color: THREE.InstancedBufferAttribute;
  private readonly width: THREE.InstancedBufferAttribute;
  private count = 0;

  constructor(private readonly cap: number, parent: THREE.Object3D) {
    this.geom = new THREE.InstancedBufferGeometry();
    this.geom.setAttribute(
      'position',
      new THREE.BufferAttribute(new Float32Array([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0]), 3)
    );
    this.geom.setIndex([0, 1, 2, 0, 2, 3]);
    this.head = new THREE.InstancedBufferAttribute(new Float32Array(cap * 3), 3);
    this.tail = new THREE.InstancedBufferAttribute(new Float32Array(cap * 3), 3);
    this.color = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4);
    this.width = new THREE.InstancedBufferAttribute(new Float32Array(cap), 1);
    for (const a of [this.head, this.tail, this.color, this.width]) a.setUsage(THREE.DynamicDrawUsage);
    this.geom.setAttribute('iHead', this.head);
    this.geom.setAttribute('iTail', this.tail);
    this.geom.setAttribute('iColor', this.color);
    this.geom.setAttribute('iWidth', this.width);
    const mat = new THREE.ShaderMaterial({
      vertexShader: STREAK_VERT,
      fragmentShader: STREAK_FRAG,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      depthTest: true,
      transparent: true,
      side: THREE.DoubleSide,
      toneMapped: false,
    });
    this.mesh = new THREE.Mesh(this.geom, mat);
    this.mesh.frustumCulled = false;
    this.mesh.userData.noAO = true;
    this.mesh.renderOrder = 20;
    this.mesh.name = 'FilmStreaks';
    parent.add(this.mesh);
  }

  begin(): void {
    this.count = 0;
  }

  push(
    hx: number, hy: number, hz: number,
    tx: number, ty: number, tz: number,
    r: number, g: number, b: number,
    width: number, profile: number
  ): void {
    if (this.count >= this.cap) return;
    const i = this.count++;
    (this.head.array as Float32Array).set([hx, hy, hz], i * 3);
    (this.tail.array as Float32Array).set([tx, ty, tz], i * 3);
    (this.color.array as Float32Array).set([r, g, b, profile], i * 4);
    (this.width.array as Float32Array)[i] = width;
  }

  end(): void {
    this.geom.instanceCount = this.count;
    this.head.needsUpdate = true;
    this.tail.needsUpdate = true;
    this.color.needsUpdate = true;
    this.width.needsUpdate = true;
    this.mesh.visible = this.count > 0;
  }
}

// ---------------------------------------------------------------------------------------------
// Glow billboards: flashes, sparks, embers, engine halos
// ---------------------------------------------------------------------------------------------

const GLOW_VERT = /* glsl */ `
  attribute vec4 iPosSize;  // xyz centre, w size (world diameter)
  attribute vec4 iColor;    // rgb HDR, a = shape (0 soft, 1 hard core, 2 ring)
  varying vec2 vUv;
  varying vec4 vColor;
  void main() {
    vec4 c = viewMatrix * vec4(iPosSize.xyz, 1.0);
    c.xy += position.xy * iPosSize.w * 0.5;
    vUv = position.xy;
    vColor = iColor;
    gl_Position = projectionMatrix * c;
  }
`;

const GLOW_FRAG = /* glsl */ `
  varying vec2 vUv;
  varying vec4 vColor;
  void main() {
    float r = length(vUv);
    if (r >= 1.0) discard;
    float edge = 1.0 - smoothstep(0.82, 1.0, r);
    float soft = exp(-r * r * 4.5) * edge;
    float hard = (exp(-r * r * 22.0) * 1.6 + exp(-r * r * 3.2) * 0.32) * edge;
    float ring = exp(-pow((r - 0.78) / 0.07, 2.0)) * 1.2 + exp(-r * r * 3.0) * 0.08;
    float a = vColor.a < 0.5 ? soft : (vColor.a < 1.5 ? hard : ring);
    gl_FragColor = vec4(vColor.rgb * a, 1.0);
  }
`;

class GlowBatch {
  readonly mesh: THREE.Mesh;
  private readonly geom: THREE.InstancedBufferGeometry;
  private readonly posSize: THREE.InstancedBufferAttribute;
  private readonly color: THREE.InstancedBufferAttribute;
  private count = 0;

  constructor(private readonly cap: number, parent: THREE.Object3D) {
    this.geom = new THREE.InstancedBufferGeometry();
    this.geom.setAttribute(
      'position',
      new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)
    );
    this.geom.setIndex([0, 1, 2, 0, 2, 3]);
    this.posSize = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4);
    this.color = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4);
    this.posSize.setUsage(THREE.DynamicDrawUsage);
    this.color.setUsage(THREE.DynamicDrawUsage);
    this.geom.setAttribute('iPosSize', this.posSize);
    this.geom.setAttribute('iColor', this.color);
    const mat = new THREE.ShaderMaterial({
      vertexShader: GLOW_VERT,
      fragmentShader: GLOW_FRAG,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      depthTest: true,
      transparent: true,
      toneMapped: false,
    });
    this.mesh = new THREE.Mesh(this.geom, mat);
    this.mesh.frustumCulled = false;
    this.mesh.userData.noAO = true;
    this.mesh.renderOrder = 21;
    this.mesh.name = 'FilmGlows';
    parent.add(this.mesh);
  }

  begin(): void {
    this.count = 0;
  }

  push(x: number, y: number, z: number, size: number, r: number, g: number, b: number, shape: number): void {
    if (this.count >= this.cap || size <= 0) return;
    const i = this.count++;
    (this.posSize.array as Float32Array).set([x, y, z, size], i * 4);
    (this.color.array as Float32Array).set([r, g, b, shape], i * 4);
  }

  end(): void {
    this.geom.instanceCount = this.count;
    this.posSize.needsUpdate = true;
    this.color.needsUpdate = true;
    this.mesh.visible = this.count > 0;
  }
}

// ---------------------------------------------------------------------------------------------
// Shock shells
// ---------------------------------------------------------------------------------------------

const SHOCK_VERT = /* glsl */ `
  varying vec3 vN;
  varying vec3 vView;
  void main() {
    vec4 mv = modelViewMatrix * vec4(position, 1.0);
    vN = normalize(normalMatrix * normal);
    vView = normalize(-mv.xyz);
    gl_Position = projectionMatrix * mv;
  }
`;

const SHOCK_FRAG = /* glsl */ `
  uniform vec3 uColor;
  uniform float uIntensity;
  uniform float uSharp;
  varying vec3 vN;
  varying vec3 vView;
  void main() {
    float f = 1.0 - abs(dot(normalize(vN), normalize(vView)));
    float rim = pow(f, uSharp);
    gl_FragColor = vec4(uColor * rim * uIntensity, 1.0);
  }
`;

const RING_VERT = /* glsl */ `
  varying vec2 vUv;
  void main() {
    vUv = position.xy;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`;

// A shockwave ring: a crisp leading edge with light trailing off behind it toward the centre.
const RING_FRAG = /* glsl */ `
  uniform vec3 uColor;
  uniform float uIntensity;
  uniform float uSharp;
  varying vec2 vUv;
  void main() {
    float r = length(vUv);
    if (r >= 1.0) discard;
    float lead = smoothstep(1.0, 0.988, r);
    float edge = exp(-(1.0 - r) * 120.0);
    // A short wake behind the front; nothing reaches the middle of the disc, so the ring never
    // reads as a filled dome.
    float trail = exp(-(1.0 - r) * uSharp) * 0.07 * smoothstep(0.72, 0.96, r);
    gl_FragColor = vec4(uColor * uIntensity * lead * (edge + trail), 1.0);
  }
`;

interface Shock {
  mesh: THREE.Mesh;
  mat: THREE.ShaderMaterial;
  age: number;
  life: number;
  r0: number;
  r1: number;
  intensity: number;
  flat: boolean;
}

interface FlashLight {
  light: THREE.PointLight;
  intensity: number;
  decay: number;
}

interface Bolt {
  x: number;
  y: number;
  z: number;
  dx: number;
  dy: number;
  dz: number;
  speed: number;
  length: number;
  width: number;
  r: number;
  g: number;
  b: number;
  age: number;
  life: number;
  impact: boolean;
  trail: boolean;
}

interface Glow {
  x: number;
  y: number;
  z: number;
  vx: number;
  vy: number;
  vz: number;
  size0: number;
  size1: number;
  r: number;
  g: number;
  b: number;
  age: number;
  life: number;
  shape: number;
  drag: number;
  curve: number;
}

export interface BoltOptions {
  speed: number;
  length: number;
  width: number;
  color: THREE.Color;
  intensity: number;
  life: number;
  /** Spawn an impact burst where the bolt ends its life. */
  impact?: boolean;
  /** Torpedo-style: leaves an ember trail. */
  trail?: boolean;
}

export class FilmFX {
  readonly group = new THREE.Group();
  readonly fields: ForceField[] = [];
  private readonly brickPools: BrickPool[];
  private readonly streaks: StreakBatch;
  private readonly glowBatch: GlowBatch;
  private readonly shocks: Shock[] = [];
  private readonly lights: FlashLight[] = [];
  private readonly bolts: Bolt[] = [];
  private readonly glows: Glow[] = [];
  private readonly brickMat: THREE.MeshStandardMaterial;
  private time = 0;
  rng: Rng;

  constructor(scene: THREE.Scene, rng: Rng, brickCapacity = 15000) {
    this.rng = rng;
    this.group.name = 'FilmFX';
    scene.add(this.group);

    this.brickMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.34, metalness: 0.02 });
    this.brickMat.onBeforeCompile = (shader) => {
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', '#include <common>\nattribute float aHeat;\nvarying float vHeat;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvHeat = aHeat;');
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', '#include <common>\nvarying float vHeat;')
        .replace(
          '#include <emissivemap_fragment>',
          '#include <emissivemap_fragment>\ntotalEmissiveRadiance += vec3(1.0, 0.30, 0.05) * vHeat;'
        );
    };
    const per = Math.floor(brickCapacity / 3);
    this.brickPools = [
      new BrickPool('1x2', per, this.brickMat, this.group),
      new BrickPool('2x2', per, this.brickMat, this.group),
      new BrickPool('plate_1x2', per, this.brickMat, this.group),
    ];

    this.streaks = new StreakBatch(4096, this.group);
    this.glowBatch = new GlowBatch(8192, this.group);

    const sphere = new THREE.IcosahedronGeometry(1, 6);
    const ring = new THREE.PlaneGeometry(2, 2);
    for (let i = 0; i < 9; i++) {
      const flat = i >= 5;
      const mat = new THREE.ShaderMaterial({
        uniforms: { uColor: { value: new THREE.Color() }, uIntensity: { value: 0 }, uSharp: { value: 3 } },
        vertexShader: flat ? RING_VERT : SHOCK_VERT,
        fragmentShader: flat ? RING_FRAG : SHOCK_FRAG,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
        transparent: true,
        side: THREE.DoubleSide,
        toneMapped: false,
      });
      const mesh = new THREE.Mesh(flat ? ring : sphere, mat);
      mesh.visible = false;
      mesh.frustumCulled = false;
      mesh.userData.noAO = true;
      mesh.renderOrder = 19;
      this.group.add(mesh);
      this.shocks.push({ mesh, mat, age: 0, life: 0, r0: 1, r1: 1, intensity: 0, flat });
    }

    for (let i = 0; i < 4; i++) {
      const light = new THREE.PointLight(0xffffff, 0, 0, 2);
      this.group.add(light);
      this.lights.push({ light, intensity: 0, decay: 1 });
    }
  }

  reset(rng: Rng): void {
    this.rng = rng;
    this.time = 0;
    for (const p of this.brickPools) p.reset();
    this.bolts.length = 0;
    this.glows.length = 0;
    this.fields.length = 0;
    for (const s of this.shocks) {
      s.life = 0;
      s.mesh.visible = false;
    }
    for (const l of this.lights) {
      l.intensity = 0;
      l.light.intensity = 0;
    }
  }

  // --- spawners ------------------------------------------------------------------------------

  brick(b: BrickSpawn): void {
    const pool = this.brickPools[this.rng.int(3)];
    pool.spawn(b, this.rng);
  }

  bolt(origin: THREE.Vector3, dir: THREE.Vector3, o: BoltOptions): void {
    this.bolts.push({
      x: origin.x, y: origin.y, z: origin.z,
      dx: dir.x, dy: dir.y, dz: dir.z,
      speed: o.speed, length: o.length, width: o.width,
      r: o.color.r * o.intensity, g: o.color.g * o.intensity, b: o.color.b * o.intensity,
      age: 0, life: o.life, impact: Boolean(o.impact), trail: Boolean(o.trail),
    });
  }

  glow(
    pos: THREE.Vector3, vel: THREE.Vector3 | null,
    size0: number, size1: number,
    color: THREE.Color, intensity: number, life: number,
    shape = 0, drag = 0, curve = 1
  ): void {
    this.glows.push({
      x: pos.x, y: pos.y, z: pos.z,
      vx: vel ? vel.x : 0, vy: vel ? vel.y : 0, vz: vel ? vel.z : 0,
      size0, size1,
      r: color.r * intensity, g: color.g * intensity, b: color.b * intensity,
      age: 0, life, shape, drag, curve,
    });
  }

  /** A burst of small hot sparks flying outward. */
  sparks(pos: THREE.Vector3, baseVel: THREE.Vector3 | null, count: number, speed: number, color: THREE.Color, intensity: number, life: number, size = 0.5): void {
    const dir = { x: 0, y: 0, z: 0 };
    for (let i = 0; i < count; i++) {
      this.rng.unitVector(dir);
      const sp = speed * (0.25 + 0.75 * this.rng.next());
      _v.set(dir.x * sp, dir.y * sp, dir.z * sp);
      if (baseVel) _v.add(baseVel);
      this.glow(pos, _v, size * (0.6 + this.rng.next() * 0.8), 0, color, intensity * (0.5 + this.rng.next()), life * (0.4 + 0.6 * this.rng.next()), 1, 1.4, 1.5);
    }
  }

  shock(pos: THREE.Vector3, r0: number, r1: number, life: number, color: THREE.Color, intensity: number, opts: { flat?: boolean; normal?: THREE.Vector3; sharp?: number } = {}): void {
    const flat = Boolean(opts.flat);
    let best: Shock | null = null;
    for (const s of this.shocks) {
      if (s.flat !== flat) continue;
      if (s.life <= 0) {
        best = s;
        break;
      }
      if (!best || s.age / s.life > best.age / best.life) best = s;
    }
    if (!best) return;
    best.age = 0;
    best.life = life;
    best.r0 = r0;
    best.r1 = r1;
    best.intensity = intensity;
    best.mesh.position.copy(pos);
    best.mat.uniforms.uColor.value.copy(color);
    best.mat.uniforms.uSharp.value = opts.sharp ?? (flat ? 26.0 : 3.0);
    if (flat) {
      const n = opts.normal ?? new THREE.Vector3(0, 1, 0);
      best.mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), n.clone().normalize());
    }
    best.mesh.visible = true;
  }

  light(pos: THREE.Vector3, color: THREE.Color, intensity: number, decay: number, range = 0): void {
    let best = this.lights[0];
    for (const l of this.lights) if (l.intensity < best.intensity) best = l;
    best.light.position.copy(pos);
    best.light.color.copy(color);
    best.light.distance = range;
    best.intensity = intensity;
    best.decay = decay;
    best.light.intensity = intensity;
  }

  field(f: ForceField): void {
    this.fields.push(f);
  }

  // --- simulation ----------------------------------------------------------------------------

  update(dt: number): void {
    this.time += dt;
    for (const p of this.brickPools) p.update(dt, this.fields, this.time);

    for (let i = this.bolts.length - 1; i >= 0; i--) {
      const b = this.bolts[i];
      b.age += dt;
      b.x += b.dx * b.speed * dt;
      b.y += b.dy * b.speed * dt;
      b.z += b.dz * b.speed * dt;
      if (b.trail && this.rng.next() < dt * 140) {
        _v.set(b.x - b.dx * b.length * 0.4, b.y - b.dy * b.length * 0.4, b.z - b.dz * b.length * 0.4);
        const jitter = new THREE.Vector3(this.rng.signed(), this.rng.signed(), this.rng.signed()).multiplyScalar(2.2);
        this.glow(_v, jitter, b.width * 2.2, b.width * 0.4, _c.setRGB(b.r, b.g, b.b), 0.5, 0.42, 0, 0.5, 1.2);
      }
      if (b.age >= b.life) {
        if (b.impact) {
          _v.set(b.x, b.y, b.z);
          _c.setRGB(b.r, b.g, b.b);
          this.glow(_v, null, b.width * 10, b.width * 26, _c, 0.9, 0.16, 1, 0, 0.7);
          this.sparks(_v, null, 7, 34, _c, 0.6, 0.38, b.width * 1.6);
        }
        this.bolts[i] = this.bolts[this.bolts.length - 1];
        this.bolts.pop();
      }
    }

    for (let i = this.glows.length - 1; i >= 0; i--) {
      const g = this.glows[i];
      g.age += dt;
      if (g.age >= g.life) {
        this.glows[i] = this.glows[this.glows.length - 1];
        this.glows.pop();
        continue;
      }
      if (g.drag > 0) {
        const k = Math.exp(-g.drag * dt);
        g.vx *= k;
        g.vy *= k;
        g.vz *= k;
      }
      g.x += g.vx * dt;
      g.y += g.vy * dt;
      g.z += g.vz * dt;
    }

    for (const s of this.shocks) {
      if (s.life <= 0) continue;
      s.age += dt;
      if (s.age >= s.life) {
        s.life = 0;
        s.mesh.visible = false;
        continue;
      }
      const k = s.age / s.life;
      const e = 1 - Math.pow(1 - k, 3);
      const r = s.r0 + (s.r1 - s.r0) * e;
      s.mesh.scale.setScalar(r);
      s.mat.uniforms.uIntensity.value = s.intensity * Math.pow(1 - k, 1.6);
    }

    for (const l of this.lights) {
      if (l.intensity <= 0) continue;
      l.intensity *= Math.exp(-dt / l.decay);
      if (l.intensity < 0.02) l.intensity = 0;
      l.light.intensity = l.intensity;
    }
  }

  // --- rendering -----------------------------------------------------------------------------

  /** Begin collecting this render sample's immediate-mode glows and streaks. */
  beginSample(): void {
    this.streaks.begin();
    this.glowBatch.begin();
  }

  /** Immediate streak for this sample only (engine plumes, beams). */
  streak(head: THREE.Vector3, tail: THREE.Vector3, color: THREE.Color, intensity: number, width: number, profile: number): void {
    this.streaks.push(head.x, head.y, head.z, tail.x, tail.y, tail.z, color.r * intensity, color.g * intensity, color.b * intensity, width, profile);
  }

  /** Immediate glow for this sample only (engine halos, running lights). */
  halo(pos: THREE.Vector3, size: number, color: THREE.Color, intensity: number, shape = 0): void {
    this.glowBatch.push(pos.x, pos.y, pos.z, size, color.r * intensity, color.g * intensity, color.b * intensity, shape);
  }

  /** Upload all pooled state for the render sample about to be taken. */
  endSample(): void {
    for (const p of this.brickPools) p.flush();
    for (const b of this.bolts) {
      // Fade the last few milliseconds so non-impact bolts do not pop.
      const fade = b.impact ? 1 : Math.min(1, (b.life - b.age) / 0.12);
      const grow = Math.min(1, (b.age * b.speed) / b.length + 0.15);
      const len = b.length * grow;
      this.streaks.push(
        b.x, b.y, b.z,
        b.x - b.dx * len, b.y - b.dy * len, b.z - b.dz * len,
        b.r * fade, b.g * fade, b.b * fade, b.width, 0
      );
      this.glowBatch.push(b.x, b.y, b.z, b.width * 3.2, b.r * 0.55 * fade, b.g * 0.55 * fade, b.b * 0.55 * fade, 1);
    }
    for (const g of this.glows) {
      const k = g.age / g.life;
      const size = g.size0 + (g.size1 - g.size0) * (1 - Math.pow(1 - k, 2));
      const a = Math.pow(1 - k, g.curve);
      this.glowBatch.push(g.x, g.y, g.z, size, g.r * a, g.g * a, g.b * a, g.shape);
    }
    this.streaks.end();
    this.glowBatch.end();
  }

  dispose(): void {
    this.group.removeFromParent();
    this.brickMat.dispose();
  }
}
