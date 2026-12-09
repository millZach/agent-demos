import * as THREE from 'three';
import type { ExplosionScale } from '../types';
import { BRICK_COLORS } from '../bricks/BrickPalette';
import { buildBrickGeometry } from '../bricks/StudGeometry';

const DEFAULT_BRICK_COLORS: readonly number[] = [
  BRICK_COLORS.LIGHT_BLUISH_GRAY,
  BRICK_COLORS.DARK_BLUISH_GRAY,
  BRICK_COLORS.WHITE,
  BRICK_COLORS.DARK_RED,
  BRICK_COLORS.TAN,
];

const MAX_BRICK_1X2 = 850;
const MAX_BRICK_2X2 = 600;
const MAX_PLATE_1X2 = 550;
const MAX_FIRE_STUDS = 900;
const MAX_FLAME_CONES = 450;
const MAX_FLASHES = 24;
const MAX_RINGS = 18;
const MAX_PERSISTENT_FIRES = 36;

// Fade debris smoothly out within 40u of the camera so bricks never photobomb the lens
const CAMERA_FADE_DIST = 40;
const CAMERA_FADE_DIST_SQ = CAMERA_FADE_DIST * CAMERA_FADE_DIST;

export type StudColorMode = 'fire' | 'cyan' | 'green' | 'smoke';

interface BrickParticlePool {
  readonly mesh: THREE.InstancedMesh;
  readonly capacity: number;
  count: number;
  readonly px: Float32Array;
  readonly py: Float32Array;
  readonly pz: Float32Array;
  readonly vx: Float32Array;
  readonly vy: Float32Array;
  readonly vz: Float32Array;
  readonly rx: Float32Array;
  readonly ry: Float32Array;
  readonly rz: Float32Array;
  readonly avx: Float32Array;
  readonly avy: Float32Array;
  readonly avz: Float32Array;
  readonly baseScale: Float32Array;
  readonly age: Float32Array;
  readonly maxAge: Float32Array;
  readonly drag: Float32Array;
  readonly colorHex: Uint32Array;
  colorDirty: boolean;
}

interface GlowStudPool {
  readonly mesh: THREE.InstancedMesh;
  readonly capacity: number;
  count: number;
  readonly px: Float32Array;
  readonly py: Float32Array;
  readonly pz: Float32Array;
  readonly vx: Float32Array;
  readonly vy: Float32Array;
  readonly vz: Float32Array;
  readonly rx: Float32Array;
  readonly ry: Float32Array;
  readonly rz: Float32Array;
  readonly avx: Float32Array;
  readonly avy: Float32Array;
  readonly avz: Float32Array;
  readonly startScale: Float32Array;
  readonly endScale: Float32Array;
  readonly age: Float32Array;
  readonly maxAge: Float32Array;
  readonly drag: Float32Array;
  /** 0=fire, 1=cyan, 2=green, 3=smoke */
  readonly mode: Uint8Array;
}

interface FlashEffect {
  sprite: THREE.Sprite;
  material: THREE.SpriteMaterial;
  active: boolean;
  age: number;
  duration: number;
  startScale: number;
  endScale: number;
  baseColor: THREE.Color;
  intensity: number;
}

interface RingEffect {
  mesh: THREE.Mesh;
  material: THREE.ShaderMaterial;
  active: boolean;
  age: number;
  duration: number;
  startRadius: number;
  endRadius: number;
  /** Desired total screen-space half-width in CSS pixels (~6.5px -> ~3px bright core + ~9-10px soft halo) */
  halfWidthPx: number;
  baseColor: THREE.Color;
  coreColor: THREE.Color;
  maxOpacity: number;
  hdrBoost: number;
  isRift: boolean;
}

interface ScheduledBlast {
  delay: number;
  position: THREE.Vector3;
  scale: ExplosionScale;
  brickColors: number[];
  sizeMultiplier: number;
}

interface PersistentFireEmitter {
  active: boolean;
  anchor: THREE.Object3D | null;
  localOffset: THREE.Vector3;
  radius: number;
  age: number;
  duration: number;
  accumulator: number;
}

function createSoftGlowTexture(): THREE.CanvasTexture | null {
  if (typeof document === 'undefined') return null;
  const size = 128;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');
  if (!ctx) return null;

  const half = size * 0.5;
  const grad = ctx.createRadialGradient(half, half, 0, half, half, half);
  grad.addColorStop(0.0, 'rgba(255, 255, 255, 1.0)');
  grad.addColorStop(0.2, 'rgba(255, 248, 232, 0.72)');
  grad.addColorStop(0.5, 'rgba(255, 224, 175, 0.24)');
  grad.addColorStop(0.8, 'rgba(255, 190, 130, 0.05)');
  grad.addColorStop(1.0, 'rgba(255, 160, 100, 0.0)');

  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, size, size);

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

/**
 * Exact projective clip-space 3D screen-space ribbon vertex shader (#128 P0):
 * Computes the analytical 2D screen-space tangent via the projective quotient rule and
 * expands every point perpendicular to the projected curve by exact CSS pixels (`uHalfWidthPx`),
 * guaranteeing a uniform ~3px near-white filament core + ~8-10px soft cyan halo around the
 * ENTIRE 28°-tilted 3D ellipse — zero oblique bend widening, zero hairline collapse!
 */
const ADAPTIVE_RING_VERT = /* glsl */ `
  attribute vec3 aTangent;
  attribute float aSide;

  uniform vec2 uResolution;
  uniform float uHalfWidthPx;

  varying float vAcross;
  varying float vCamDist;

  void main() {
    vec4 centerWorld4 = modelMatrix * vec4(position, 1.0);
    vec4 viewPos = viewMatrix * centerWorld4;
    vec3 worldTan = normalize(mat3(modelMatrix) * aTangent);
    vec3 viewTan = normalize(mat3(viewMatrix) * worldTan);

    vec4 clipPos = projectionMatrix * viewPos;
    vec4 clipTan = projectionMatrix * vec4(viewTan, 0.0);

    // Exact 2D projected curve tangent via quotient rule (preserves orientation across w=0)
    float signW = clipPos.w < 0.0 ? -1.0 : 1.0;
    vec2 screenDir = (clipTan.xy * clipPos.w - clipPos.xy * clipTan.w) * uResolution * signW;
    float sLen = length(screenDir);
    vec2 screenNormal = sLen > 0.0001
      ? vec2(-screenDir.y, screenDir.x) / sLen
      : vec2(0.0, 1.0);

    float safeW = max(0.25, clipPos.w);
    vec2 ndcOffset = (screenNormal * (aSide * uHalfWidthPx) * 2.0) / max(vec2(320.0), uResolution);
    clipPos.xy += ndcOffset * safeW;

    vAcross = aSide;
    vCamDist = length(viewPos.xyz);

    gl_Position = clipPos;
  }
`;

const ADAPTIVE_RING_FRAG = /* glsl */ `
  uniform vec3 uColor;
  uniform vec3 uCoreColor;
  uniform float uOpacity;
  uniform float uHdrBoost;
  uniform float uNearFadeStart;
  uniform float uNearFadeEnd;

  varying float vAcross;
  varying float vCamDist;

  void main() {
    float d = abs(vAcross); // 0 at center filament, 1 at outer halo edge
    float edgeMask = 1.0 - smoothstep(0.75, 1.0, d);
    // Razor-crisp luminous white-cyan core + vibrant silky cyan halo (effortless pop on 16:9 & 400px phone feeds!)
    float core = exp(-d * d * 22.0);
    float halo = exp(-d * d * 4.0) * 0.56;
    float shape = (core + halo) * edgeMask;

    float nearFade = smoothstep(uNearFadeStart, uNearFadeEnd, vCamDist);
    float alpha = clamp(shape * uOpacity * nearFade, 0.0, 1.0);
    if (alpha < 0.004) discard;

    vec3 col = mix(uColor, uCoreColor, clamp(core * 1.18, 0.0, 1.0)) * uHdrBoost;
    // AdditiveBlending multiplies SrcRGB by SrcAlpha in hardware, so pass un-premultiplied col
    gl_FragColor = vec4(col, alpha);
  }
`;

/**
 * Unit circle ribbon geometry in XZ plane with tangent + ribbon-side attributes
 * expanded cleanly in screen space inside ADAPTIVE_RING_VERT.
 */
function createAdaptiveRingGeometry(segments = 192): THREE.BufferGeometry {
  const positions: number[] = [];
  const tangents: number[] = [];
  const sides: number[] = [];
  const indices: number[] = [];

  for (let i = 0; i <= segments; i++) {
    const a = (i / segments) * Math.PI * 2;
    const c = Math.cos(a);
    const s = Math.sin(a);
    const tx = -s;
    const tz = c;

    // -1 side
    positions.push(c, 0, s);
    tangents.push(tx, 0, tz);
    sides.push(-1);

    // +1 side
    positions.push(c, 0, s);
    tangents.push(tx, 0, tz);
    sides.push(1);
  }

  for (let i = 0; i < segments; i++) {
    const a = i * 2;
    const b = a + 1;
    const c = a + 2;
    const d = a + 3;
    indices.push(a, b, c, b, d, c);
  }

  const geom = new THREE.BufferGeometry();
  geom.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geom.setAttribute('aTangent', new THREE.Float32BufferAttribute(tangents, 3));
  geom.setAttribute('aSide', new THREE.Float32BufferAttribute(sides, 1));
  geom.setIndex(indices);
  return geom;
}

function createAdaptiveRingMaterial(): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    vertexShader: ADAPTIVE_RING_VERT,
    fragmentShader: ADAPTIVE_RING_FRAG,
    uniforms: {
      uColor: { value: new THREE.Color(0x2ad8ff) },
      uCoreColor: { value: new THREE.Color(0xecfeff) },
      uOpacity: { value: 0.0 },
      uHdrBoost: { value: 1.46 },
      uResolution: { value: new THREE.Vector2(1280.0, 720.0) },
      uHalfWidthPx: { value: 4.9 },
      uNearFadeStart: { value: 22.0 },
      uNearFadeEnd: { value: 72.0 },
    },
    transparent: true,
    side: THREE.DoubleSide,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    toneMapped: false,
  });
}

function setReadableBrickColor(target: THREE.Color, hex: number): void {
  target.setHex(hex);
  const minLum = 0.16;
  if (target.r < minLum) target.r = minLum + target.r * 0.4;
  if (target.g < minLum) target.g = minLum + target.g * 0.4;
  if (target.b < minLum) target.b = minLum + target.b * 0.45;
}

function createBrickPool(
  geometry: THREE.BufferGeometry,
  material: THREE.Material,
  capacity: number,
  parent: THREE.Object3D
): BrickParticlePool {
  const mesh = new THREE.InstancedMesh(geometry, material, capacity);
  mesh.frustumCulled = false;
  mesh.count = 0;
  mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);

  const initColor = new THREE.Color(0xffffff);
  for (let i = 0; i < capacity; i++) {
    mesh.setColorAt(i, initColor);
  }
  if (mesh.instanceColor) {
    mesh.instanceColor.setUsage(THREE.DynamicDrawUsage);
    mesh.instanceColor.needsUpdate = true;
  }
  parent.add(mesh);

  return {
    mesh,
    capacity,
    count: 0,
    px: new Float32Array(capacity),
    py: new Float32Array(capacity),
    pz: new Float32Array(capacity),
    vx: new Float32Array(capacity),
    vy: new Float32Array(capacity),
    vz: new Float32Array(capacity),
    rx: new Float32Array(capacity),
    ry: new Float32Array(capacity),
    rz: new Float32Array(capacity),
    avx: new Float32Array(capacity),
    avy: new Float32Array(capacity),
    avz: new Float32Array(capacity),
    baseScale: new Float32Array(capacity),
    age: new Float32Array(capacity),
    maxAge: new Float32Array(capacity),
    drag: new Float32Array(capacity),
    colorHex: new Uint32Array(capacity),
    colorDirty: false,
  };
}

function createGlowStudPool(
  geometry: THREE.BufferGeometry,
  material: THREE.Material,
  capacity: number,
  parent: THREE.Object3D
): GlowStudPool {
  const mesh = new THREE.InstancedMesh(geometry, material, capacity);
  mesh.frustumCulled = false;
  mesh.count = 0;
  mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);

  const initColor = new THREE.Color(0xffffff);
  for (let i = 0; i < capacity; i++) {
    mesh.setColorAt(i, initColor);
  }
  if (mesh.instanceColor) {
    mesh.instanceColor.setUsage(THREE.DynamicDrawUsage);
    mesh.instanceColor.needsUpdate = true;
  }
  parent.add(mesh);

  return {
    mesh,
    capacity,
    count: 0,
    px: new Float32Array(capacity),
    py: new Float32Array(capacity),
    pz: new Float32Array(capacity),
    vx: new Float32Array(capacity),
    vy: new Float32Array(capacity),
    vz: new Float32Array(capacity),
    rx: new Float32Array(capacity),
    ry: new Float32Array(capacity),
    rz: new Float32Array(capacity),
    avx: new Float32Array(capacity),
    avy: new Float32Array(capacity),
    avz: new Float32Array(capacity),
    startScale: new Float32Array(capacity),
    endScale: new Float32Array(capacity),
    age: new Float32Array(capacity),
    maxAge: new Float32Array(capacity),
    drag: new Float32Array(capacity),
    mode: new Uint8Array(capacity),
  };
}

function modeToIndex(mode: StudColorMode): number {
  switch (mode) {
    case 'fire':
      return 0;
    case 'cyan':
      return 1;
    case 'green':
      return 2;
    case 'smoke':
      return 3;
  }
}

/**
 * brick Movie-style zero-GC pooled brick-shatter explosion, glowing fire-stud,
 * soft radial-gradient flash billboard, screen-space adaptive tilted Rift Mine
 * sonic wave ring (#104 P0), and Citadel detonation chain-reaction system.
 */
export class BrickExplosionSystem {
  private readonly root = new THREE.Group();
  private readonly brickMat: THREE.MeshStandardMaterial;
  private readonly brick1x2: BrickParticlePool;
  private readonly brick2x2: BrickParticlePool;
  private readonly plate1x2: BrickParticlePool;
  private readonly fireStuds: GlowStudPool;
  private readonly flameCones: GlowStudPool;

  private readonly flashes: FlashEffect[] = [];
  private readonly rings: RingEffect[] = [];
  private readonly scheduledBlasts: ScheduledBlast[] = [];
  private readonly persistentFires: PersistentFireEmitter[] = [];

  private readonly softGlowTex: THREE.CanvasTexture | null;
  private readonly adaptiveRingGeom: THREE.BufferGeometry;
  private readonly fireStudMat: THREE.MeshBasicMaterial;
  private readonly flameConeMat: THREE.MeshBasicMaterial;

  // Scratch math objects (zero per-frame heap allocations)
  private readonly tmpPos = new THREE.Vector3();
  private readonly tmpScale = new THREE.Vector3();
  private readonly tmpEuler = new THREE.Euler();
  private readonly tmpQuat = new THREE.Quaternion();
  private readonly tmpMat = new THREE.Matrix4();
  private readonly tmpColor = new THREE.Color();
  private readonly tmpVecB = new THREE.Vector3();
  private readonly upAxis = new THREE.Vector3(0, 1, 0);
  /** 28-degree tilted rift wave normal so ring sweeps dramatically as a 3D cyan ellipse (#104 P0) */
  private readonly riftTiltAxis = new THREE.Vector3(0.14, 0.883, 0.448).normalize();
  private readonly lastCamPos = new THREE.Vector3(0, 0, 99999);
  private lastViewportWidth = 1280;
  private lastViewportHeight = 720;

  constructor(private readonly scene: THREE.Scene) {
    this.root.name = 'BRICK_BrickExplosionSystem';
    this.scene.add(this.root);

    this.brickMat = new THREE.MeshStandardMaterial({
      color: 0xffffff,
      roughness: 0.28,
      metalness: 0.04,
      emissive: new THREE.Color(0x1e242c),
      emissiveIntensity: 0.25,
    });

    this.brick1x2 = createBrickPool(
      buildBrickGeometry('1x2'),
      this.brickMat,
      MAX_BRICK_1X2,
      this.root
    );
    this.brick2x2 = createBrickPool(
      buildBrickGeometry('2x2'),
      this.brickMat,
      MAX_BRICK_2X2,
      this.root
    );
    this.plate1x2 = createBrickPool(
      buildBrickGeometry('plate_1x2'),
      this.brickMat,
      MAX_PLATE_1X2,
      this.root
    );

    this.fireStudMat = new THREE.MeshBasicMaterial({
      color: 0xffffff,
      toneMapped: false,
    });
    this.flameConeMat = new THREE.MeshBasicMaterial({
      color: 0xffffff,
      transparent: true,
      opacity: 0.84,
      depthWrite: false,
      toneMapped: false,
    });

    this.fireStuds = createGlowStudPool(
      buildBrickGeometry('stud_1x1'),
      this.fireStudMat,
      MAX_FIRE_STUDS,
      this.root
    );
    this.flameCones = createGlowStudPool(
      buildBrickGeometry('cone_1x1'),
      this.flameConeMat,
      MAX_FLAME_CONES,
      this.root
    );

    // Soft radial-gradient flash billboard sprites
    this.softGlowTex = createSoftGlowTexture();
    for (let i = 0; i < MAX_FLASHES; i++) {
      const material = new THREE.SpriteMaterial({
        map: this.softGlowTex,
        color: 0xffffff,
        transparent: true,
        opacity: 0,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
        toneMapped: false,
      });
      const sprite = new THREE.Sprite(material);
      sprite.visible = false;
      sprite.frustumCulled = false;
      this.root.add(sprite);
      this.flashes.push({
        sprite,
        material,
        active: false,
        age: 0,
        duration: 0.22,
        startScale: 1,
        endScale: 7,
        baseColor: new THREE.Color(1, 0.85, 0.5),
        intensity: 1.4,
      });
    }

    // Screen-space adaptive 3D shockwave / Rift Mine rings (#149 P1: 192 radial segments for silky bends!)
    this.adaptiveRingGeom = createAdaptiveRingGeometry(192);
    for (let i = 0; i < MAX_RINGS; i++) {
      const material = createAdaptiveRingMaterial();
      const mesh = new THREE.Mesh(this.adaptiveRingGeom, material);
      mesh.visible = false;
      mesh.frustumCulled = false;
      this.root.add(mesh);

      this.rings.push({
        mesh,
        material,
        active: false,
        age: 0,
        duration: 0.8,
        startRadius: 2,
        endRadius: 40,
        halfWidthPx: 6.5,
        baseColor: new THREE.Color(1, 0.65, 0.2),
        coreColor: new THREE.Color(1, 0.95, 0.85),
        maxOpacity: 0.72,
        hdrBoost: 1.5,
        isRift: false,
      });
    }

    for (let i = 0; i < MAX_PERSISTENT_FIRES; i++) {
      this.persistentFires.push({
        active: false,
        anchor: null,
        localOffset: new THREE.Vector3(),
        radius: 6,
        age: 0,
        duration: 90,
        accumulator: 0,
      });
    }
  }

  reset(): void {
    this.brick1x2.count = 0;
    this.brick1x2.mesh.count = 0;
    this.brick2x2.count = 0;
    this.brick2x2.mesh.count = 0;
    this.plate1x2.count = 0;
    this.plate1x2.mesh.count = 0;
    this.fireStuds.count = 0;
    this.fireStuds.mesh.count = 0;
    this.flameCones.count = 0;
    this.flameCones.mesh.count = 0;

    for (const f of this.flashes) {
      f.active = false;
      f.sprite.visible = false;
    }
    for (const r of this.rings) {
      r.active = false;
      r.mesh.visible = false;
    }
    this.scheduledBlasts.length = 0;
    for (const e of this.persistentFires) {
      e.active = false;
      e.anchor = null;
    }
  }

  spawnExplosion(
    position: THREE.Vector3,
    scale: ExplosionScale,
    brickColors?: readonly number[],
    sizeMultiplier = 1.0
  ): void {
    const palette =
      brickColors && brickColors.length > 0 ? brickColors : DEFAULT_BRICK_COLORS;
    const nearCamera = position.distanceToSquared(this.lastCamPos) < 120 * 120;

    switch (scale) {
      case 'hit': {
        this.emitBricks(
          position,
          3,
          palette,
          12,
          32,
          0.24 * sizeMultiplier,
          0.40 * sizeMultiplier,
          0.35,
          0.65
        );
        this.emitGlowStuds(
          position,
          4,
          'fire',
          10,
          28,
          0.34 * sizeMultiplier,
          0.08,
          0.18,
          0.36
        );
        this.spawnFlash(
          position,
          0.8 * sizeMultiplier,
          2.5 * sizeMultiplier,
          0.14,
          0xffe29a,
          1.35
        );
        break;
      }

      case 'fighter': {
        this.emitBricks(
          position,
          18,
          palette,
          18,
          62,
          0.35 * sizeMultiplier,
          0.68 * sizeMultiplier,
          0.80,
          1.40
        );
        this.emitGlowStuds(
          position,
          12,
          'fire',
          12,
          48,
          0.68 * sizeMultiplier,
          0.14,
          0.36,
          0.82
        );
        this.emitFlameCones(
          position,
          6,
          'fire',
          14,
          44,
          0.64 * sizeMultiplier,
          0.12,
          0.30,
          0.66
        );
        this.spawnFlash(
          position,
          1.8 * sizeMultiplier,
          7.0 * sizeMultiplier,
          nearCamera ? 0.22 : 0.28,
          0xffcf70,
          1.55
        );
        break;
      }

      case 'subsystem': {
        this.emitBricks(
          position,
          26,
          palette,
          24,
          78,
          0.58 * sizeMultiplier,
          1.15 * sizeMultiplier,
          0.95,
          1.50
        );
        this.emitGlowStuds(
          position,
          18,
          'fire',
          16,
          60,
          1.1 * sizeMultiplier,
          0.22,
          0.42,
          0.95
        );
        this.emitFlameCones(
          position,
          9,
          'fire',
          18,
          55,
          1.05 * sizeMultiplier,
          0.18,
          0.36,
          0.82
        );
        this.spawnFlash(
          position,
          3.5 * sizeMultiplier,
          17 * sizeMultiplier,
          nearCamera ? 0.24 : 0.34,
          0xffcc66,
          1.6
        );
        this.spawnRing(
          position,
          3 * sizeMultiplier,
          34 * sizeMultiplier,
          0.62,
          0xff9d2e,
          0xfff3cc,
          0.55,
          1.4,
          5.5,
          false
        );
        break;
      }

      case 'rift': {
        // #241: Crisp high-contrast cyan-white core detonation flash + bold 192-segment tilted cyan shockwave
        // so both blast center and ring pop effortlessly at desktop & 400px phone-feed scale!
        this.spawnFlash(position, 4.5, 28.0, nearCamera ? 0.30 : 0.36, 0xd8fdff, 2.15);
        this.spawnFlash(position, 8.0, 46.0, nearCamera ? 0.42 : 0.48, 0x22d3ee, 1.75);
        this.spawnRing(
          position,
          4.0,
          162.0,
          0.82,
          0x22d3ee,
          0xf4feff,
          0.94,
          1.68,
          6.4,
          true,
          this.riftTiltAxis
        );
        this.emitGlowStuds(position, 16, 'cyan', 42, 130, 0.55, 0.14, 0.38, 0.76, true);
        this.emitBricks(position, 14, palette, 28, 88, 0.42, 0.72, 0.76, 1.32);
        break;
      }

      case 'capital': {
        this.spawnCapitalChainReaction(position, palette, sizeMultiplier);
        break;
      }

      case 'citadel': {
        this.triggerCitadelDetonation(position, 420 * sizeMultiplier, palette);
        break;
      }
    }
  }

  spawnEnergyImpact(
    position: THREE.Vector3,
    mode: StudColorMode,
    count = 5,
    scale = 0.8
  ): void {
    const clampedCount = Math.min(count, 14);
    this.emitGlowStuds(
      position,
      clampedCount,
      mode,
      12,
      36,
      0.42 * scale,
      0.08,
      0.18,
      0.42
    );
    const hex =
      mode === 'cyan' ? 0x66e6ff : mode === 'green' ? 0x44ff77 : 0xffcc66;
    this.spawnFlash(position, 0.9 * scale, 3.2 * scale, 0.14, hex, 1.3);
  }

  /**
   * #241: Theatrical +55% golden-white impact flash & brick burst when a hero Lance Torpedo
   * or Mag Bomb strikes the Reactor Core, a Defense Tower, or a capital ship subsystem!
   */
  spawnTorpedoImpactBurst(
    position: THREE.Vector3,
    brickColors?: readonly number[]
  ): void {
    const palette =
      brickColors && brickColors.length > 0 ? brickColors : DEFAULT_BRICK_COLORS;
    this.spawnExplosion(position, 'subsystem', palette, 1.55);
    this.spawnFlash(position, 9.0, 46.0, 0.48, 0xfff5d6, 2.25);
    this.spawnFlash(position, 12.0, 62.0, 0.62, 0xffb838, 1.85);
    this.spawnRing(
      position,
      5.0,
      56.0,
      0.56,
      0xffbe3d,
      0xfffce8,
      0.88,
      1.85,
      9.2,
      false
    );
    this.emitGlowStuds(position, 18, 'fire', 22, 95, 1.8, 0.3, 0.35, 0.95);
  }

  emitTrailStud(
    position: THREE.Vector3,
    velocity: THREE.Vector3,
    mode: StudColorMode,
    scale = 0.48,
    lifetime = 0.28
  ): void {
    this.pushGlowStud(
      this.fireStuds,
      position.x,
      position.y,
      position.z,
      velocity.x,
      velocity.y,
      velocity.z,
      scale,
      scale * 0.12,
      lifetime,
      2.2,
      modeToIndex(mode)
    );
  }

  addPersistentFire(
    anchor: THREE.Object3D | null,
    localOffset: THREE.Vector3,
    radius = 6,
    duration = 95
  ): void {
    let slot: PersistentFireEmitter | null = null;
    for (const e of this.persistentFires) {
      if (!e.active) {
        slot = e;
        break;
      }
    }
    if (!slot) {
      slot = this.persistentFires[0];
      for (let i = 1; i < this.persistentFires.length; i++) {
        if (this.persistentFires[i].age > slot.age) {
          slot = this.persistentFires[i];
        }
      }
    }
    slot.active = true;
    slot.anchor = anchor;
    slot.localOffset.copy(localOffset);
    slot.radius = radius;
    slot.age = 0;
    slot.duration = duration;
    slot.accumulator = 0;
  }

  triggerCitadelDetonation(
    position: THREE.Vector3,
    radius: number,
    brickColors?: readonly number[]
  ): void {
    const palette =
      brickColors && brickColors.length > 0
        ? [...brickColors, BRICK_COLORS.ORANGE, BRICK_COLORS.YELLOW]
        : [
            BRICK_COLORS.LIGHT_BLUISH_GRAY,
            BRICK_COLORS.DARK_BLUISH_GRAY,
            BRICK_COLORS.WHITE,
            BRICK_COLORS.FLAT_SILVER,
            BRICK_COLORS.ORANGE,
          ];

    // Clear any stale distant/older shockwave rings so the climax & end card stay pristine!
    this.scheduledBlasts.length = 0;
    for (const r of this.rings) {
      r.active = false;
      r.material.uniforms.uOpacity.value = 0;
      r.mesh.visible = false;
    }

    // #241 CRITICAL: Zero-delay t=0.00s eruption!
    // Fires blinding full-sphere white-to-gold flash, full-volume (0.22r..1.05r) 600px+ brick shatter,
    // and bold golden shockwave ring IMMEDIATELY on the exact detonation tick (zero empty gap!).
    this.executeColossalCitadelBlast(position, palette, radius / 420);

    // Immediately upload GPU matrices/colors on t=0.00s so even same-tick captures show the full blast!
    this.updateBrickPool(this.brick1x2, 0);
    this.updateBrickPool(this.brick2x2, 0);
    this.updateBrickPool(this.plate1x2, 0);
    this.updateGlowStudPool(this.fireStuds, 0);
    this.updateGlowStudPool(this.flameCones, 0);
  }

  private spawnCapitalChainReaction(
    position: THREE.Vector3,
    palette: readonly number[],
    sizeMultiplier: number
  ): void {
    const colorsCopy = [...palette];

    this.emitBricks(
      position,
      38,
      colorsCopy,
      30,
      110,
      1.2 * sizeMultiplier,
      2.6 * sizeMultiplier,
      1.05,
      1.60
    );
    this.emitGlowStuds(
      position,
      28,
      'fire',
      20,
      84,
      2.1 * sizeMultiplier,
      0.45,
      0.6,
      1.35
    );
    this.emitFlameCones(
      position,
      14,
      'fire',
      24,
      78,
      2.0 * sizeMultiplier,
      0.4,
      0.5,
      1.15
    );
    this.spawnFlash(position, 8 * sizeMultiplier, 48 * sizeMultiplier, 0.52, 0xffd278, 1.75);
    this.spawnRing(
      position,
      8 * sizeMultiplier,
      90 * sizeMultiplier,
      0.85,
      0xff9c28,
      0xfff0cc,
      0.62,
      1.45,
      7.5,
      false
    );

    for (let i = 0; i < 4; i++) {
      const delay = 0.28 + i * 0.38;
      const offset = new THREE.Vector3(
        (Math.random() - 0.5) * 56 * sizeMultiplier,
        (Math.random() - 0.5) * 24 * sizeMultiplier,
        (Math.random() - 0.5) * 105 * sizeMultiplier
      ).add(position);

      this.scheduledBlasts.push({
        delay,
        position: offset,
        scale: 'subsystem',
        brickColors: colorsCopy,
        sizeMultiplier: (1.15 + Math.random() * 0.5) * sizeMultiplier,
      });
    }
  }

  private executeColossalCitadelBlast(
    position: THREE.Vector3,
    palette: readonly number[],
    scaleFactor: number
  ): void {
    const r = 420 * scaleFactor;
    // 1. Instant t=0.00s blinding white-to-gold full-scale detonation flash + golden expanding corona
    //    (startScale * 2.1 sprite diameter >= 2.4x Citadel radius -> seamlessly covers transition!)
    this.spawnFlash(position, r * 1.15, r * 2.25, 0.65, 0xfff9e6, 2.45);
    this.spawnFlash(position, r * 1.38, r * 2.85, 1.80, 0xffca54, 1.95);

    // 2. Bold glowing golden shockwave ring expanding right from t=0.00s!
    this.spawnRing(
      position,
      r * 0.42,
      r * 4.6,
      2.6,
      0xffaa30,
      0xfff8de,
      0.94,
      2.05,
      16.5,
      false,
      this.upAxis
    );

    // 3. 480 giant tumbling studded bricks distributed across FULL Citadel volume & shell (0.22r..1.05r)
    //    so the shattering brick cloud immediately spans 650-950px+ across 4:5 & 16:9 frames!
    this.emitBricksInShell(
      position,
      480,
      palette,
      r * 0.22,
      r * 1.05,
      115 * scaleFactor,
      420 * scaleFactor,
      6.8 * scaleFactor,
      15.8 * scaleFactor,
      2.8,
      4.4
    );

    // 4. Full-sphere fiery brick 1x1 glowing studs & flame cones erupting across the shattered hull
    this.emitGlowStudsInShell(
      position,
      220,
      'fire',
      r * 0.15,
      r * 0.92,
      90 * scaleFactor,
      340 * scaleFactor,
      9.0 * scaleFactor,
      2.0 * scaleFactor,
      1.3,
      2.8
    );
    this.emitFlameConesInShell(
      position,
      110,
      'fire',
      r * 0.15,
      r * 0.88,
      100 * scaleFactor,
      320 * scaleFactor,
      9.4 * scaleFactor,
      1.8 * scaleFactor,
      1.1,
      2.4
    );
  }

  private emitBricksInShell(
    origin: THREE.Vector3,
    totalCount: number,
    palette: readonly number[],
    minRadius: number,
    maxRadius: number,
    minSpeed: number,
    maxSpeed: number,
    minScale: number,
    maxScale: number,
    minLife: number,
    maxLife: number
  ): void {
    const palLen = palette.length;
    for (let i = 0; i < totalCount; i++) {
      const u = Math.random() * 2 - 1;
      const theta = Math.random() * Math.PI * 2;
      const s = Math.sqrt(Math.max(0, 1 - u * u));
      const dx = s * Math.cos(theta);
      const dy = u;
      const dz = s * Math.sin(theta);

      // Weight distribution across full interior volume + rich outer armor shell
      const radialFrac = Math.pow(Math.random(), 0.62);
      const spawnR = minRadius + (maxRadius - minRadius) * radialFrac;
      const speed =
        (minSpeed + Math.random() * (maxSpeed - minSpeed)) *
        (0.75 + 0.45 * radialFrac);
      const scale = minScale + Math.random() * (maxScale - minScale);
      const life = minLife + Math.random() * (maxLife - minLife);
      const hex = palette[i % palLen];

      const px = origin.x + dx * spawnR;
      const py = origin.y + dy * spawnR;
      const pz = origin.z + dz * spawnR;

      const r = Math.random();
      const pool =
        r < 0.42 ? this.brick1x2 : r < 0.72 ? this.brick2x2 : this.plate1x2;

      this.pushBrick(
        pool,
        px,
        py,
        pz,
        dx * speed,
        dy * speed,
        dz * speed,
        scale,
        life,
        0.26 + Math.random() * 0.2,
        hex
      );
    }
  }

  private emitGlowStudsInShell(
    origin: THREE.Vector3,
    count: number,
    mode: StudColorMode,
    minRadius: number,
    maxRadius: number,
    minSpeed: number,
    maxSpeed: number,
    startScale: number,
    endScale: number,
    minLife: number,
    maxLife: number
  ): void {
    const modeIdx = modeToIndex(mode);
    for (let i = 0; i < count; i++) {
      const u = Math.random() * 2 - 1;
      const theta = Math.random() * Math.PI * 2;
      const s = Math.sqrt(Math.max(0, 1 - u * u));
      const dx = s * Math.cos(theta);
      const dy = u;
      const dz = s * Math.sin(theta);

      const spawnR = minRadius + (maxRadius - minRadius) * Math.pow(Math.random(), 0.7);
      const speed = minSpeed + Math.random() * (maxSpeed - minSpeed);
      const s0 = startScale * (0.75 + Math.random() * 0.55);
      const s1 = endScale * (0.75 + Math.random() * 0.5);
      const life = minLife + Math.random() * (maxLife - minLife);

      this.pushGlowStud(
        this.fireStuds,
        origin.x + dx * spawnR,
        origin.y + dy * spawnR,
        origin.z + dz * spawnR,
        dx * speed,
        dy * speed,
        dz * speed,
        s0,
        s1,
        life,
        1.05 + Math.random() * 0.6,
        modeIdx
      );
    }
  }

  private emitFlameConesInShell(
    origin: THREE.Vector3,
    count: number,
    mode: StudColorMode,
    minRadius: number,
    maxRadius: number,
    minSpeed: number,
    maxSpeed: number,
    startScale: number,
    endScale: number,
    minLife: number,
    maxLife: number
  ): void {
    const modeIdx = modeToIndex(mode);
    for (let i = 0; i < count; i++) {
      const u = Math.random() * 2 - 1;
      const theta = Math.random() * Math.PI * 2;
      const s = Math.sqrt(Math.max(0, 1 - u * u));
      const dx = s * Math.cos(theta);
      const dy = u;
      const dz = s * Math.sin(theta);

      const spawnR = minRadius + (maxRadius - minRadius) * Math.pow(Math.random(), 0.7);
      const speed = minSpeed + Math.random() * (maxSpeed - minSpeed);
      const s0 = startScale * (0.75 + Math.random() * 0.55);
      const s1 = endScale * (0.7 + Math.random() * 0.5);
      const life = minLife + Math.random() * (maxLife - minLife);

      this.pushGlowStud(
        this.flameCones,
        origin.x + dx * spawnR,
        origin.y + dy * spawnR,
        origin.z + dz * spawnR,
        dx * speed,
        dy * speed,
        dz * speed,
        s0,
        s1,
        life,
        0.95 + Math.random() * 0.55,
        modeIdx
      );
    }
  }

  private emitBricks(
    origin: THREE.Vector3,
    totalCount: number,
    palette: readonly number[],
    minSpeed: number,
    maxSpeed: number,
    minScale: number,
    maxScale: number,
    minLife: number,
    maxLife: number
  ): void {
    const palLen = palette.length;
    for (let i = 0; i < totalCount; i++) {
      const u = Math.random() * 2 - 1;
      const theta = Math.random() * Math.PI * 2;
      const s = Math.sqrt(Math.max(0, 1 - u * u));
      const dx = s * Math.cos(theta);
      const dy = u;
      const dz = s * Math.sin(theta);

      const speed = minSpeed + Math.random() * (maxSpeed - minSpeed);
      const scale = minScale + Math.random() * (maxScale - minScale);
      const life = minLife + Math.random() * (maxLife - minLife);
      const hex = palette[i % palLen];

      const jitter = scale * 1.1;
      const px = origin.x + dx * jitter;
      const py = origin.y + dy * jitter;
      const pz = origin.z + dz * jitter;

      const r = Math.random();
      const pool =
        r < 0.45 ? this.brick1x2 : r < 0.72 ? this.brick2x2 : this.plate1x2;

      this.pushBrick(
        pool,
        px,
        py,
        pz,
        dx * speed,
        dy * speed,
        dz * speed,
        scale,
        life,
        0.35 + Math.random() * 0.25,
        hex
      );
    }
  }

  private emitGlowStuds(
    origin: THREE.Vector3,
    count: number,
    mode: StudColorMode,
    minSpeed: number,
    maxSpeed: number,
    startScale: number,
    endScale: number,
    minLife: number,
    maxLife: number,
    planarRingBias = false
  ): void {
    const modeIdx = modeToIndex(mode);
    for (let i = 0; i < count; i++) {
      let dx: number;
      let dy: number;
      let dz: number;
      if (planarRingBias) {
        const theta = (i / Math.max(1, count)) * Math.PI * 2 + (Math.random() - 0.5) * 0.35;
        dx = Math.cos(theta);
        dy = (Math.random() - 0.5) * 0.1;
        dz = Math.sin(theta);
        const inv = 1 / Math.hypot(dx, dy, dz);
        dx *= inv;
        dy *= inv;
        dz *= inv;
      } else {
        const u = Math.random() * 2 - 1;
        const theta = Math.random() * Math.PI * 2;
        const s = Math.sqrt(Math.max(0, 1 - u * u));
        dx = s * Math.cos(theta);
        dy = u;
        dz = s * Math.sin(theta);
      }

      const speed = minSpeed + Math.random() * (maxSpeed - minSpeed);
      const s0 = startScale * (0.75 + Math.random() * 0.5);
      const s1 = endScale * (0.75 + Math.random() * 0.5);
      const life = minLife + Math.random() * (maxLife - minLife);

      this.pushGlowStud(
        this.fireStuds,
        origin.x + dx * s0 * 0.5,
        origin.y + dy * s0 * 0.5,
        origin.z + dz * s0 * 0.5,
        dx * speed,
        dy * speed,
        dz * speed,
        s0,
        s1,
        life,
        1.3 + Math.random() * 0.75,
        modeIdx
      );
    }
  }

  private emitFlameCones(
    origin: THREE.Vector3,
    count: number,
    mode: StudColorMode,
    minSpeed: number,
    maxSpeed: number,
    startScale: number,
    endScale: number,
    minLife: number,
    maxLife: number
  ): void {
    const modeIdx = modeToIndex(mode);
    for (let i = 0; i < count; i++) {
      const u = Math.random() * 2 - 1;
      const theta = Math.random() * Math.PI * 2;
      const s = Math.sqrt(Math.max(0, 1 - u * u));
      const dx = s * Math.cos(theta);
      const dy = u;
      const dz = s * Math.sin(theta);

      const speed = minSpeed + Math.random() * (maxSpeed - minSpeed);
      const s0 = startScale * (0.75 + Math.random() * 0.5);
      const s1 = endScale * (0.7 + Math.random() * 0.5);
      const life = minLife + Math.random() * (maxLife - minLife);

      this.pushGlowStud(
        this.flameCones,
        origin.x + dx * s0 * 0.5,
        origin.y + dy * s0 * 0.5,
        origin.z + dz * s0 * 0.5,
        dx * speed,
        dy * speed,
        dz * speed,
        s0,
        s1,
        life,
        1.1 + Math.random() * 0.65,
        modeIdx
      );
    }
  }

  private pushBrick(
    pool: BrickParticlePool,
    px: number,
    py: number,
    pz: number,
    vx: number,
    vy: number,
    vz: number,
    scale: number,
    maxAge: number,
    drag: number,
    colorHex: number
  ): void {
    let idx: number;
    if (pool.count < pool.capacity) {
      idx = pool.count++;
    } else {
      idx = 0;
      let oldest = -1;
      for (let i = 0; i < pool.capacity; i++) {
        const ratio = pool.age[i] / pool.maxAge[i];
        if (ratio > oldest) {
          oldest = ratio;
          idx = i;
        }
      }
    }

    pool.px[idx] = px;
    pool.py[idx] = py;
    pool.pz[idx] = pz;
    pool.vx[idx] = vx;
    pool.vy[idx] = vy;
    pool.vz[idx] = vz;
    pool.rx[idx] = Math.random() * Math.PI * 2;
    pool.ry[idx] = Math.random() * Math.PI * 2;
    pool.rz[idx] = Math.random() * Math.PI * 2;
    pool.avx[idx] = (Math.random() - 0.5) * 12;
    pool.avy[idx] = (Math.random() - 0.5) * 12;
    pool.avz[idx] = (Math.random() - 0.5) * 12;
    pool.baseScale[idx] = scale;
    pool.age[idx] = 0;
    pool.maxAge[idx] = maxAge;
    pool.drag[idx] = drag;
    pool.colorHex[idx] = colorHex;

    setReadableBrickColor(this.tmpColor, colorHex);
    pool.mesh.setColorAt(idx, this.tmpColor);
    pool.colorDirty = true;
  }

  private pushGlowStud(
    pool: GlowStudPool,
    px: number,
    py: number,
    pz: number,
    vx: number,
    vy: number,
    vz: number,
    startScale: number,
    endScale: number,
    maxAge: number,
    drag: number,
    modeIdx: number
  ): void {
    let idx: number;
    if (pool.count < pool.capacity) {
      idx = pool.count++;
    } else {
      idx = Math.floor(Math.random() * pool.capacity);
    }

    pool.px[idx] = px;
    pool.py[idx] = py;
    pool.pz[idx] = pz;
    pool.vx[idx] = vx;
    pool.vy[idx] = vy;
    pool.vz[idx] = vz;
    pool.rx[idx] = Math.random() * Math.PI * 2;
    pool.ry[idx] = Math.random() * Math.PI * 2;
    pool.rz[idx] = Math.random() * Math.PI * 2;
    pool.avx[idx] = (Math.random() - 0.5) * 10;
    pool.avy[idx] = (Math.random() - 0.5) * 10;
    pool.avz[idx] = (Math.random() - 0.5) * 10;
    pool.startScale[idx] = startScale;
    pool.endScale[idx] = endScale;
    pool.age[idx] = 0;
    pool.maxAge[idx] = maxAge;
    pool.drag[idx] = drag;
    pool.mode[idx] = modeIdx;
  }

  private spawnFlash(
    position: THREE.Vector3,
    startScale: number,
    endScale: number,
    duration: number,
    hex: number,
    intensity: number
  ): void {
    let slot: FlashEffect | null = null;
    for (const f of this.flashes) {
      if (!f.active) {
        slot = f;
        break;
      }
    }
    if (!slot) {
      slot = this.flashes[0];
      for (let i = 1; i < this.flashes.length; i++) {
        if (this.flashes[i].age > slot.age) slot = this.flashes[i];
      }
    }
    slot.active = true;
    slot.age = 0;
    slot.duration = duration;
    slot.startScale = startScale * 2.1;
    slot.endScale = endScale * 2.1;
    slot.baseColor.setHex(hex);
    slot.intensity = intensity;
    slot.sprite.position.copy(position);
    slot.sprite.scale.setScalar(slot.startScale);
    slot.material.color.copy(slot.baseColor).multiplyScalar(intensity);
    slot.material.opacity = intensity >= 2.0 ? 0.98 : 0.85;
    slot.sprite.visible = true;
  }

  private spawnRing(
    position: THREE.Vector3,
    startRadius: number,
    endRadius: number,
    duration: number,
    hex: number,
    coreHex: number,
    maxOpacity: number,
    hdrBoost: number,
    halfWidthPx: number,
    isRift: boolean,
    normalAxis?: THREE.Vector3
  ): void {
    let slot: RingEffect | null = null;
    for (const r of this.rings) {
      if (!r.active) {
        slot = r;
        break;
      }
    }
    if (!slot) {
      slot = this.rings[0];
      for (let i = 1; i < this.rings.length; i++) {
        if (this.rings[i].age > slot.age) slot = this.rings[i];
      }
    }

    slot.active = true;
    slot.age = 0;
    slot.duration = duration;
    slot.startRadius = startRadius;
    slot.endRadius = endRadius;
    slot.halfWidthPx = halfWidthPx;
    slot.baseColor.setHex(hex);
    slot.coreColor.setHex(coreHex);
    slot.maxOpacity = maxOpacity;
    slot.hdrBoost = hdrBoost;
    slot.isRift = isRift;

    slot.mesh.position.copy(position);
    if (normalAxis) {
      slot.mesh.quaternion.setFromUnitVectors(this.upAxis, normalAxis);
    } else {
      this.tmpVecB
        .set(Math.random() - 0.5, 0.5 + Math.random(), Math.random() - 0.5)
        .normalize();
      slot.mesh.quaternion.setFromUnitVectors(this.upAxis, this.tmpVecB);
    }
    slot.mesh.scale.setScalar(startRadius);
    slot.material.uniforms.uColor.value.copy(slot.baseColor);
    slot.material.uniforms.uCoreColor.value.copy(slot.coreColor);
    slot.material.uniforms.uResolution.value.set(
      this.lastViewportWidth,
      this.lastViewportHeight
    );
    slot.material.uniforms.uHalfWidthPx.value = halfWidthPx;
    slot.material.uniforms.uOpacity.value = isRift ? 0.0 : maxOpacity;
    slot.mesh.visible = true;
  }

  /**
   * Toggle all explosion pools/shaders visible with >= 1 hidden zero-scale instance for
   * upfront WebGL shader compilation (`renderer.compile`), then restore exact state cleanly.
   */
  setPrewarmState(enable: boolean): void {
    const pools = [
      this.brick1x2,
      this.brick2x2,
      this.plate1x2,
      this.fireStuds,
      this.flameCones,
    ];
    if (enable) {
      this.tmpPos.set(0, -9999, 0);
      this.tmpQuat.identity();
      this.tmpScale.setScalar(0.0001);
      this.tmpMat.compose(this.tmpPos, this.tmpQuat, this.tmpScale);
      for (const p of pools) {
        if (p.mesh.count === 0) {
          p.mesh.setMatrixAt(0, this.tmpMat);
          p.mesh.instanceMatrix.needsUpdate = true;
          p.mesh.count = 1;
        }
        p.mesh.visible = true;
      }
      if (this.flashes.length > 0 && !this.flashes[0].active) {
        this.flashes[0].sprite.position.set(0, -9999, 0);
        this.flashes[0].sprite.scale.setScalar(0.0001);
        this.flashes[0].material.opacity = 0.001;
        this.flashes[0].sprite.visible = true;
      }
      if (this.rings.length > 0 && !this.rings[0].active) {
        this.rings[0].mesh.position.set(0, -9999, 0);
        this.rings[0].mesh.scale.setScalar(0.0001);
        this.rings[0].material.uniforms.uOpacity.value = 0.01;
        this.rings[0].mesh.visible = true;
      }
    } else {
      for (const p of pools) {
        p.mesh.count = p.count;
      }
      for (const f of this.flashes) {
        if (!f.active) {
          f.material.opacity = 0;
          f.sprite.visible = false;
        }
      }
      for (const r of this.rings) {
        if (!r.active) {
          r.material.uniforms.uOpacity.value = 0;
          r.mesh.visible = false;
        }
      }
    }
  }

  update(dt: number, cameraOrPos?: THREE.Camera | THREE.Vector3): void {
    const safeDt = Math.min(dt, 0.05);
    if (cameraOrPos) {
      if ('isCamera' in cameraOrPos && cameraOrPos.isCamera) {
        this.lastCamPos.copy(cameraOrPos.position);
        if (typeof window !== 'undefined' && window.innerHeight > 0 && window.innerWidth > 0) {
          this.lastViewportWidth = window.innerWidth;
          this.lastViewportHeight = window.innerHeight;
        } else {
          const persp = cameraOrPos as THREE.PerspectiveCamera;
          if (typeof persp.aspect === 'number' && persp.aspect > 0) {
            this.lastViewportWidth = Math.round(this.lastViewportHeight * persp.aspect);
          }
        }
      } else {
        this.lastCamPos.copy(cameraOrPos as THREE.Vector3);
      }
    }

    // 1. Scheduled multi-stage chain reactions
    for (let i = this.scheduledBlasts.length - 1; i >= 0; i--) {
      const blast = this.scheduledBlasts[i];
      blast.delay -= safeDt;
      if (blast.delay <= 0) {
        this.scheduledBlasts.splice(i, 1);
        if (blast.scale === 'citadel') {
          this.executeColossalCitadelBlast(
            blast.position,
            blast.brickColors,
            blast.sizeMultiplier
          );
        } else {
          this.spawnExplosion(
            blast.position,
            blast.scale,
            blast.brickColors,
            blast.sizeMultiplier
          );
        }
      }
    }

    // 2. Persistent subsystem fire & smoke stud emitters
    for (const emitter of this.persistentFires) {
      if (!emitter.active) continue;
      emitter.age += safeDt;
      if (emitter.age >= emitter.duration) {
        emitter.active = false;
        emitter.anchor = null;
        continue;
      }

      emitter.accumulator += safeDt;
      const interval = 0.14;
      while (emitter.accumulator >= interval) {
        emitter.accumulator -= interval;
        if (emitter.anchor) {
          this.tmpPos.copy(emitter.localOffset).applyMatrix4(emitter.anchor.matrixWorld);
        } else {
          this.tmpPos.copy(emitter.localOffset);
        }
        const jitter = emitter.radius * 0.4;
        const px = this.tmpPos.x + (Math.random() - 0.5) * jitter;
        const py = this.tmpPos.y + (Math.random() - 0.5) * jitter;
        const pz = this.tmpPos.z + (Math.random() - 0.5) * jitter;
        const vx = (Math.random() - 0.5) * 10;
        const vy = 6 + Math.random() * 14;
        const vz = (Math.random() - 0.5) * 10;
        const isSmoke = Math.random() < 0.4;
        this.pushGlowStud(
          this.fireStuds,
          px,
          py,
          pz,
          vx,
          vy,
          vz,
          isSmoke ? 0.9 : 0.72,
          isSmoke ? 1.5 : 0.16,
          isSmoke ? 1.0 : 0.58,
          0.7,
          isSmoke ? 3 : 0
        );
      }
    }

    // 3. Tumbling studded brick pools (with 40u near-camera fade/cull)
    this.updateBrickPool(this.brick1x2, safeDt);
    this.updateBrickPool(this.brick2x2, safeDt);
    this.updateBrickPool(this.plate1x2, safeDt);

    // 4. Glowing brick 1x1 fire studs & flame cones
    this.updateGlowStudPool(this.fireStuds, safeDt);
    this.updateGlowStudPool(this.flameCones, safeDt);

    // 5. Soft radial-gradient flash billboards
    for (const f of this.flashes) {
      if (!f.active) continue;
      f.age += safeDt;
      const t = f.age / f.duration;
      if (t >= 1) {
        f.active = false;
        f.sprite.visible = false;
        continue;
      }
      const easeOut = 1 - (1 - t) * (1 - t) * (1 - t);
      const scale = f.startScale + (f.endScale - f.startScale) * easeOut;
      f.sprite.scale.setScalar(scale);

      const dSq = f.sprite.position.distanceToSquared(this.lastCamPos);
      const camAtten = dSq < CAMERA_FADE_DIST_SQ ? 0.25 + 0.75 * (Math.sqrt(dSq) / CAMERA_FADE_DIST) : 1.0;

      const fade = (1 - t) * (1 - t);
      const brightness = f.intensity * (0.45 + 0.55 * fade) * camAtten;
      f.material.color.copy(f.baseColor).multiplyScalar(brightness);
      const maxOp = f.intensity >= 2.0 ? 0.98 : 0.85;
      f.material.opacity = Math.min(maxOp, fade * (maxOp + 0.1) * camAtten);
    }

    // 6. Projective clip-space tilted Rift Mine & shockwave rings (#128 P0)
    for (const r of this.rings) {
      if (!r.active) continue;
      r.age += safeDt;
      const t = r.age / r.duration;
      if (t >= 1) {
        r.active = false;
        r.material.uniforms.uOpacity.value = 0;
        r.mesh.visible = false;
        continue;
      }
      const ease = r.isRift ? 1 - Math.pow(1 - t, 2.05) : 1 - Math.pow(1 - t, 3);
      const radius = r.startRadius + (r.endRadius - r.startRadius) * ease;
      r.mesh.scale.setScalar(radius);

      let fade: number;
      let widthScale: number;
      if (r.isRift) {
        // Hold razor-sharp full brightness across 100ms & 250ms, clearly dim by 450ms (~48%),
        // and extinguish completely to 0.0 by 800ms!
        const rampIn = t < 0.05 ? t / 0.05 : 1.0;
        const tailFade =
          t > 0.34 ? Math.pow(Math.max(0, (1 - t) / 0.66), 1.75) : 1.0;
        fade = rampIn * tailFade;
        widthScale = 0.78 + 0.22 * tailFade;
      } else {
        fade = (1 - t) * (1 - t);
        widthScale = 0.8 + 0.2 * (1 - t);
      }

      const u = r.material.uniforms;
      u.uOpacity.value = Math.min(r.maxOpacity, fade * r.maxOpacity);
      u.uHdrBoost.value = r.hdrBoost * (0.52 + 0.48 * fade);
      u.uResolution.value.set(this.lastViewportWidth, this.lastViewportHeight);
      u.uHalfWidthPx.value = r.halfWidthPx * widthScale;
    }
  }

  private updateBrickPool(pool: BrickParticlePool, dt: number): void {
    const cx = this.lastCamPos.x;
    const cy = this.lastCamPos.y;
    const cz = this.lastCamPos.z;

    let i = 0;
    while (i < pool.count) {
      const nextAge = pool.age[i] + dt;
      const maxAge = pool.maxAge[i];
      if (nextAge >= maxAge) {
        const last = pool.count - 1;
        if (i !== last) {
          pool.px[i] = pool.px[last];
          pool.py[i] = pool.py[last];
          pool.pz[i] = pool.pz[last];
          pool.vx[i] = pool.vx[last];
          pool.vy[i] = pool.vy[last];
          pool.vz[i] = pool.vz[last];
          pool.rx[i] = pool.rx[last];
          pool.ry[i] = pool.ry[last];
          pool.rz[i] = pool.rz[last];
          pool.avx[i] = pool.avx[last];
          pool.avy[i] = pool.avy[last];
          pool.avz[i] = pool.avz[last];
          pool.baseScale[i] = pool.baseScale[last];
          pool.age[i] = pool.age[last];
          pool.maxAge[i] = pool.maxAge[last];
          pool.drag[i] = pool.drag[last];
          pool.colorHex[i] = pool.colorHex[last];

          setReadableBrickColor(this.tmpColor, pool.colorHex[i]);
          pool.mesh.setColorAt(i, this.tmpColor);
          pool.colorDirty = true;
        }
        pool.count = last;
        continue;
      }

      pool.age[i] = nextAge;
      const damp = Math.exp(-pool.drag[i] * dt);
      pool.vx[i] *= damp;
      pool.vy[i] *= damp;
      pool.vz[i] *= damp;

      const px = (pool.px[i] += pool.vx[i] * dt);
      const py = (pool.py[i] += pool.vy[i] * dt);
      const pz = (pool.pz[i] += pool.vz[i] * dt);

      pool.rx[i] += pool.avx[i] * dt;
      pool.ry[i] += pool.avy[i] * dt;
      pool.rz[i] += pool.avz[i] * dt;

      const lifeRatio = nextAge / maxAge;
      const shrink = lifeRatio > 0.65 ? 1 - (lifeRatio - 0.65) / 0.35 : 1;

      const dx = px - cx;
      const dy = py - cy;
      const dz = pz - cz;
      const dSq = dx * dx + dy * dy + dz * dz;
      const camScale =
        dSq < CAMERA_FADE_DIST_SQ
          ? THREE.MathUtils.clamp((Math.sqrt(dSq) - 18) / (CAMERA_FADE_DIST - 18), 0.001, 1.0)
          : 1.0;

      const s = pool.baseScale[i] * Math.max(0.001, shrink * camScale);

      this.tmpPos.set(px, py, pz);
      this.tmpEuler.set(pool.rx[i], pool.ry[i], pool.rz[i]);
      this.tmpQuat.setFromEuler(this.tmpEuler);
      this.tmpScale.set(s, s, s);
      this.tmpMat.compose(this.tmpPos, this.tmpQuat, this.tmpScale);
      pool.mesh.setMatrixAt(i, this.tmpMat);

      i++;
    }

    pool.mesh.count = pool.count;
    if (pool.count > 0) {
      pool.mesh.instanceMatrix.needsUpdate = true;
    }
    if (pool.colorDirty && pool.mesh.instanceColor) {
      pool.mesh.instanceColor.needsUpdate = true;
      pool.colorDirty = false;
    }
  }

  private updateGlowStudPool(pool: GlowStudPool, dt: number): void {
    const cx = this.lastCamPos.x;
    const cy = this.lastCamPos.y;
    const cz = this.lastCamPos.z;

    let i = 0;
    while (i < pool.count) {
      const nextAge = pool.age[i] + dt;
      const maxAge = pool.maxAge[i];
      if (nextAge >= maxAge) {
        const last = pool.count - 1;
        if (i !== last) {
          pool.px[i] = pool.px[last];
          pool.py[i] = pool.py[last];
          pool.pz[i] = pool.pz[last];
          pool.vx[i] = pool.vx[last];
          pool.vy[i] = pool.vy[last];
          pool.vz[i] = pool.vz[last];
          pool.rx[i] = pool.rx[last];
          pool.ry[i] = pool.ry[last];
          pool.rz[i] = pool.rz[last];
          pool.avx[i] = pool.avx[last];
          pool.avy[i] = pool.avy[last];
          pool.avz[i] = pool.avz[last];
          pool.startScale[i] = pool.startScale[last];
          pool.endScale[i] = pool.endScale[last];
          pool.age[i] = pool.age[last];
          pool.maxAge[i] = pool.maxAge[last];
          pool.drag[i] = pool.drag[last];
          pool.mode[i] = pool.mode[last];
        }
        pool.count = last;
        continue;
      }

      pool.age[i] = nextAge;
      const damp = Math.exp(-pool.drag[i] * dt);
      pool.vx[i] *= damp;
      pool.vy[i] *= damp;
      pool.vz[i] *= damp;

      const px = (pool.px[i] += pool.vx[i] * dt);
      const py = (pool.py[i] += pool.vy[i] * dt);
      const pz = (pool.pz[i] += pool.vz[i] * dt);

      pool.rx[i] += pool.avx[i] * dt;
      pool.ry[i] += pool.avy[i] * dt;
      pool.rz[i] += pool.avz[i] * dt;

      const t = nextAge / maxAge;
      const dx = px - cx;
      const dy = py - cy;
      const dz = pz - cz;
      const dSq = dx * dx + dy * dy + dz * dz;
      const camAtten =
        dSq < CAMERA_FADE_DIST_SQ
          ? 0.22 + 0.78 * (Math.sqrt(dSq) / CAMERA_FADE_DIST)
          : 1.0;

      const s =
        (pool.startScale[i] + (pool.endScale[i] - pool.startScale[i]) * t) *
        (dSq < CAMERA_FADE_DIST_SQ ? 0.45 + 0.55 * (Math.sqrt(dSq) / CAMERA_FADE_DIST) : 1.0);

      this.tmpPos.set(px, py, pz);
      this.tmpEuler.set(pool.rx[i], pool.ry[i], pool.rz[i]);
      this.tmpQuat.setFromEuler(this.tmpEuler);
      this.tmpScale.set(s, s, s);
      this.tmpMat.compose(this.tmpPos, this.tmpQuat, this.tmpScale);
      pool.mesh.setMatrixAt(i, this.tmpMat);

      const mode = pool.mode[i];
      if (mode === 0) {
        if (t < 0.2) {
          const k = t / 0.2;
          this.tmpColor.setRGB(
            (1.9 - 0.1 * k) * camAtten,
            (1.65 - 0.3 * k) * camAtten,
            (1.05 - 0.8 * k) * camAtten
          );
        } else if (t < 0.58) {
          const k = (t - 0.2) / 0.38;
          this.tmpColor.setRGB(
            (1.8 - 0.15 * k) * camAtten,
            (1.35 - 0.75 * k) * camAtten,
            (0.25 - 0.15 * k) * camAtten
          );
        } else {
          const k = (t - 0.58) / 0.42;
          this.tmpColor.setRGB(
            1.65 * (1 - 0.7 * k) * camAtten,
            0.6 * (1 - 0.85 * k) * camAtten,
            0.1 * (1 - k) * camAtten
          );
        }
      } else if (mode === 1) {
        const fade = (1 - t) * camAtten;
        this.tmpColor.setRGB(0.28 * fade, 1.15 * fade, 1.65 * fade);
      } else if (mode === 2) {
        const fade = (1 - t) * camAtten;
        this.tmpColor.setRGB(0.28 * fade, 1.75 * fade, 0.42 * fade);
      } else {
        const v = 0.28 * (1 - t * 0.65) * camAtten;
        this.tmpColor.setRGB(v, v * 1.02, v * 1.06);
      }
      pool.mesh.setColorAt(i, this.tmpColor);

      i++;
    }

    pool.mesh.count = pool.count;
    if (pool.count > 0) {
      pool.mesh.instanceMatrix.needsUpdate = true;
      if (pool.mesh.instanceColor) {
        pool.mesh.instanceColor.needsUpdate = true;
      }
    }
  }

  dispose(): void {
    this.reset();
    this.scene.remove(this.root);

    this.brick1x2.mesh.dispose();
    this.brick2x2.mesh.dispose();
    this.plate1x2.mesh.dispose();
    this.fireStuds.mesh.dispose();
    this.flameCones.mesh.dispose();

    this.brickMat.dispose();
    this.fireStudMat.dispose();
    this.flameConeMat.dispose();
    this.softGlowTex?.dispose();
    this.adaptiveRingGeom.dispose();

    for (const f of this.flashes) {
      f.material.dispose();
    }
    for (const r of this.rings) {
      r.material.dispose();
    }
  }
}
