import * as THREE from 'three';
import type {
  CombatBattleState,
  CombatCallbacks,
  DamageWeaponType,
  Faction,
  FighterAgent,
  SecondaryWeaponType,
  SoundController,
} from '../types';
import { BrickExplosionSystem } from './BrickExplosionSystem';
import { SpaceFX } from './SpaceFX';
import { citadelSegmentEntry, citadelSurfaceRelief } from './citadelSolid';

const MAX_LASERS = 300;
const MAX_AI_LASERS = 115;
const MAX_ORDNANCE = 56;
const MAX_RIFT_VISUALS = 6;
const AI_GLOW_MAX_DIST_SQ = 300 * 300;
/** #53 E4: hard total in-flight magnetism cap (1.5 deg) for player bolts <= 600m */
const PLAYER_BOLT_MAG_RAD = THREE.MathUtils.degToRad(1.5);
const PLAYER_BOLT_MAG_RANGE_SQ = 600 * 600;
const PLAYER_BOLT_MAG_CONE_COS = Math.cos(THREE.MathUtils.degToRad(6.5));

/**
 * #249: Sleek Space Battle Lance Torpedo tapered plasma comet-tail shader (zero hard edges,
 * silky axial & Fresnel radial falloff, instanced per torpedo for zero GC churn!).
 */
const TORPEDO_TAIL_VERT = /* glsl */ `
  varying float vAlong;
  varying vec3 vViewNormal;
  varying vec3 vViewPos;
  varying vec3 vColor;

  void main() {
    vAlong = clamp(-position.y, 0.0, 1.0);
    // Pure radial vector (y=0) stays invariant under huge axial length scaling (16-22u)!
    vec3 radialN = normalize(vec3(position.x, 0.0, position.z) + vec3(0.0001, 0.0, 0.0));
    #ifdef USE_INSTANCING
      vec4 worldPos = modelMatrix * instanceMatrix * vec4(position, 1.0);
      vec3 worldN = normalize(mat3(modelMatrix) * mat3(instanceMatrix) * radialN);
    #else
      vec4 worldPos = modelMatrix * vec4(position, 1.0);
      vec3 worldN = normalize(mat3(modelMatrix) * radialN);
    #endif
    #ifdef USE_INSTANCING_COLOR
      vColor = instanceColor;
    #else
      vColor = vec3(1.0, 0.6, 1.0);
    #endif
    vec4 viewPos = viewMatrix * worldPos;
    vViewPos = viewPos.xyz;
    vViewNormal = normalize(mat3(viewMatrix) * worldN);
    gl_Position = projectionMatrix * viewPos;
  }
`;

const TORPEDO_TAIL_FRAG = /* glsl */ `
  uniform float uOpacity;
  uniform float uCoreMix;

  varying float vAlong;
  varying vec3 vViewNormal;
  varying vec3 vViewPos;
  varying vec3 vColor;

  void main() {
    float axial = pow(max(0.0, 1.0 - vAlong), 1.5);
    float ndv = abs(dot(normalize(vViewNormal), normalize(-vViewPos)));
    // Soft silky radial silhouette falloff from the side while staying vivid when viewed from behind!
    float edgeSoft = mix(0.28, 1.0, pow(ndv, 1.25));
    float alpha = clamp(axial * edgeSoft * uOpacity, 0.0, 1.0);
    if (alpha < 0.004) discard;
    vec3 headWhite = vec3(2.0, 2.05, 2.2);
    vec3 col = mix(vColor, headWhite, pow(max(0.0, 1.0 - vAlong), 2.8) * uCoreMix);
    gl_FragColor = vec4(col, alpha);
  }
`;

export interface LaserFireParams {
  origin: THREE.Vector3;
  direction: THREE.Vector3;
  faction: Faction;
  damage: number;
  speed: number;
  color: number;
  fromPlayer: boolean;
  heavy?: boolean;
  /** True for capital-to-capital broadsides (excluded from player hit-test per #32 B3). */
  isBroadside?: boolean;
  weaponType?: DamageWeaponType;
  lifetime?: number;
  attackerId?: string | null;
  /** Best in-cone assisted fighter target ID from BattleDirector (#53 E4). */
  assistedTargetId?: string | null;
}

export interface SecondaryFireParams {
  origin: THREE.Vector3;
  direction: THREE.Vector3;
  faction: Faction;
  weaponType: SecondaryWeaponType;
  damage: number;
  speed: number;
  targetId: string | null;
  fromPlayer: boolean;
  attackerId?: string | null;
}

export interface DamageFighterFn {
  (
    fighterId: string,
    damage: number,
    hitPoint: THREE.Vector3,
    fromPlayer: boolean
  ): boolean;
}

interface LaserPool {
  count: number;
  readonly px: Float32Array;
  readonly py: Float32Array;
  readonly pz: Float32Array;
  readonly prevX: Float32Array;
  readonly prevY: Float32Array;
  readonly prevZ: Float32Array;
  readonly originX: Float32Array;
  readonly originY: Float32Array;
  readonly originZ: Float32Array;
  readonly vx: Float32Array;
  readonly vy: Float32Array;
  readonly vz: Float32Array;
  readonly damage: Float32Array;
  readonly age: Float32Array;
  readonly maxAge: Float32Array;
  readonly length: Float32Array;
  readonly radiusScale: Float32Array;
  readonly colorHex: Uint32Array;
  /** 0 = light, 1 = dark */
  readonly faction: Uint8Array;
  /** 0 = ai, 1 = player */
  readonly fromPlayer: Uint8Array;
  /** 0 = laser, 1 = heavyCannon */
  readonly isHeavy: Uint8Array;
  /** 0 = normal, 1 = capital-to-capital broadside */
  readonly isBroadside: Uint8Array;
  readonly attackerIds: (string | null)[];
  /** Remaining angular magnetism budget in radians (<= 1.5 deg, player bolts only) */
  readonly magBudget: Float32Array;
  readonly assistedTargetIds: (string | null)[];
}

interface OrdnanceItem {
  active: boolean;
  type: SecondaryWeaponType;
  faction: Faction;
  fromPlayer: boolean;
  attackerId: string | null;
  spawnOrigin: THREE.Vector3;
  damage: number;
  speed: number;
  targetId: string | null;
  position: THREE.Vector3;
  prevPosition: THREE.Vector3;
  velocity: THREE.Vector3;
  direction: THREE.Vector3;
  age: number;
  maxAge: number;
  trailTimer: number;
  riftArmTimer: number;
  riftVisualIdx: number;
}

interface RiftVisual {
  group: THREE.Group;
  ringMesh: THREE.Mesh;
  ringMat: THREE.MeshBasicMaterial;
  coreMat: THREE.MeshBasicMaterial;
  inUse: boolean;
}

function distSqPointToSegment(
  px: number,
  py: number,
  pz: number,
  ax: number,
  ay: number,
  az: number,
  bx: number,
  by: number,
  bz: number,
  outClosest: THREE.Vector3
): number {
  const abx = bx - ax;
  const aby = by - ay;
  const abz = bz - az;
  const apx = px - ax;
  const apy = py - ay;
  const apz = pz - az;
  const abLenSq = abx * abx + aby * aby + abz * abz;
  let t = 0;
  if (abLenSq > 1e-8) {
    t = (apx * abx + apy * aby + apz * abz) / abLenSq;
    if (t < 0) t = 0;
    else if (t > 1) t = 1;
  }
  const cx = ax + abx * t;
  const cy = ay + aby * t;
  const cz = az + abz * t;
  outClosest.set(cx, cy, cz);
  const dx = px - cx;
  const dy = py - cy;
  const dz = pz - cz;
  return dx * dx + dy * dy + dz * dz;
}

function segmentIntersectsLocalBox(
  ax: number,
  ay: number,
  az: number,
  bx: number,
  by: number,
  bz: number,
  hx: number,
  hy: number,
  hz: number,
  outLocalHit: THREE.Vector3
): boolean {
  const dx = bx - ax;
  const dy = by - ay;
  const dz = bz - az;
  let tmin = 0;
  let tmax = 1;

  if (Math.abs(dx) < 1e-8) {
    if (ax < -hx || ax > hx) return false;
  } else {
    const inv = 1 / dx;
    let t1 = (-hx - ax) * inv;
    let t2 = (hx - ax) * inv;
    if (t1 > t2) {
      const tmp = t1;
      t1 = t2;
      t2 = tmp;
    }
    if (t1 > tmin) tmin = t1;
    if (t2 < tmax) tmax = t2;
    if (tmin > tmax) return false;
  }

  if (Math.abs(dy) < 1e-8) {
    if (ay < -hy || ay > hy) return false;
  } else {
    const inv = 1 / dy;
    let t1 = (-hy - ay) * inv;
    let t2 = (hy - ay) * inv;
    if (t1 > t2) {
      const tmp = t1;
      t1 = t2;
      t2 = tmp;
    }
    if (t1 > tmin) tmin = t1;
    if (t2 < tmax) tmax = t2;
    if (tmin > tmax) return false;
  }

  if (Math.abs(dz) < 1e-8) {
    if (az < -hz || az > hz) return false;
  } else {
    const inv = 1 / dz;
    let t1 = (-hz - az) * inv;
    let t2 = (hz - az) * inv;
    if (t1 > t2) {
      const tmp = t1;
      t1 = t2;
      t2 = tmp;
    }
    if (t1 > tmin) tmin = t1;
    if (t2 < tmax) tmax = t2;
    if (tmin > tmax) return false;
  }

  outLocalHit.set(ax + dx * tmin, ay + dy * tmin, az + dz * tmin);
  return true;
}

/**
 * Zero-GC pooled sleek laser bolts, capital heavy cannon bolts, homing Lance Torpedoes,
 * Hornet Missiles, Mag Bombs, and Stinger Rift Mines.
 */
export class ProjectileSystem {
  private readonly root = new THREE.Group();

  // Crisp layered instanced laser bolts (#31 #1)
  private readonly coreGeom: THREE.CapsuleGeometry;
  private readonly glowGeom: THREE.CapsuleGeometry;
  private readonly coreMat: THREE.MeshBasicMaterial;
  private readonly glowMat: THREE.MeshBasicMaterial;
  private readonly laserCoreMesh: THREE.InstancedMesh;
  private readonly laserGlowMesh: THREE.InstancedMesh;
  private readonly lasers: LaserPool;

  // Instanced ordnance dart heads + tight sheaths + sleek tapered plasma comet tails (#249)
  private readonly ordCoreGeom: THREE.SphereGeometry;
  private readonly ordHaloGeom: THREE.SphereGeometry;
  private readonly ordCoreMat: THREE.MeshBasicMaterial;
  private readonly ordHaloMat: THREE.MeshBasicMaterial;
  private readonly ordCoreMesh: THREE.InstancedMesh;
  private readonly ordHaloMesh: THREE.InstancedMesh;
  private readonly torpedoTailGeom: THREE.CylinderGeometry;
  private readonly torpedoTailCoreMat: THREE.ShaderMaterial;
  private readonly torpedoTailGlowMat: THREE.ShaderMaterial;
  private readonly torpedoTailCoreMesh: THREE.InstancedMesh;
  private readonly torpedoTailGlowMesh: THREE.InstancedMesh;
  private readonly ordnance: OrdnanceItem[] = [];

  // Dedicated spinning brick canister visuals for Stinger Rift Mines
  private readonly riftVisuals: RiftVisual[] = [];
  private readonly riftBodyGeom: THREE.CylinderGeometry;
  private readonly riftRingGeom: THREE.TorusGeometry;
  private readonly riftBodyMat: THREE.MeshStandardMaterial;

  // Scratch vectors & matrices (zero per-frame allocations)
  private readonly upAxis = new THREE.Vector3(0, 1, 0);
  private readonly tmpPos = new THREE.Vector3();
  private readonly tmpDir = new THREE.Vector3();
  private readonly tmpDesired = new THREE.Vector3();
  private readonly tmpScale = new THREE.Vector3();
  private readonly tmpQuat = new THREE.Quaternion();
  private readonly tmpMat = new THREE.Matrix4();
  private readonly tmpInvMat = new THREE.Matrix4();
  private readonly tmpColor = new THREE.Color();
  private readonly tmpHit = new THREE.Vector3();
  private readonly tmpAttackerOrigin = new THREE.Vector3();
  private readonly tmpLocalA = new THREE.Vector3();
  private readonly tmpLocalB = new THREE.Vector3();
  private readonly tmpLocalHit = new THREE.Vector3();
  private readonly tmpTargetPos = new THREE.Vector3();
  private readonly tmpTargetVel = new THREE.Vector3();
  private readonly tmpCapWorldPos = new THREE.Vector3();
  private readonly tmpDsWorldPos = new THREE.Vector3();

  constructor(
    private readonly scene: THREE.Scene,
    private readonly explosions: BrickExplosionSystem,
    private readonly spaceFX: SpaceFX,
    private readonly sound: SoundController,
    private readonly callbacks: CombatCallbacks
  ) {
    this.root.name = 'BRICK_ProjectileSystem';
    this.scene.add(this.root);

    // --- Crisp restrained Space Battle laser bolt geometry (#31 #1) ---
    this.coreGeom = new THREE.CapsuleGeometry(0.12, 1.0, 4, 6);
    this.glowGeom = new THREE.CapsuleGeometry(0.30, 1.06, 4, 6);

    this.coreMat = new THREE.MeshBasicMaterial({
      color: new THREE.Color(1.65, 1.65, 1.65),
      toneMapped: false,
    });
    this.glowMat = new THREE.MeshBasicMaterial({
      color: 0xffffff,
      transparent: true,
      opacity: 0.45,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      toneMapped: false,
    });

    this.laserCoreMesh = new THREE.InstancedMesh(
      this.coreGeom,
      this.coreMat,
      MAX_LASERS
    );
    this.laserCoreMesh.frustumCulled = false;
    this.laserCoreMesh.count = 0;
    this.laserCoreMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);

    this.laserGlowMesh = new THREE.InstancedMesh(
      this.glowGeom,
      this.glowMat,
      MAX_LASERS
    );
    this.laserGlowMesh.frustumCulled = false;
    this.laserGlowMesh.count = 0;
    this.laserGlowMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    const white = new THREE.Color(0xffffff);
    for (let i = 0; i < MAX_LASERS; i++) {
      this.laserGlowMesh.setColorAt(i, white);
    }
    if (this.laserGlowMesh.instanceColor) {
      this.laserGlowMesh.instanceColor.setUsage(THREE.DynamicDrawUsage);
      this.laserGlowMesh.instanceColor.needsUpdate = true;
    }

    this.root.add(this.laserCoreMesh);
    this.root.add(this.laserGlowMesh);

    this.lasers = {
      count: 0,
      px: new Float32Array(MAX_LASERS),
      py: new Float32Array(MAX_LASERS),
      pz: new Float32Array(MAX_LASERS),
      prevX: new Float32Array(MAX_LASERS),
      prevY: new Float32Array(MAX_LASERS),
      prevZ: new Float32Array(MAX_LASERS),
      originX: new Float32Array(MAX_LASERS),
      originY: new Float32Array(MAX_LASERS),
      originZ: new Float32Array(MAX_LASERS),
      vx: new Float32Array(MAX_LASERS),
      vy: new Float32Array(MAX_LASERS),
      vz: new Float32Array(MAX_LASERS),
      damage: new Float32Array(MAX_LASERS),
      age: new Float32Array(MAX_LASERS),
      maxAge: new Float32Array(MAX_LASERS),
      length: new Float32Array(MAX_LASERS),
      radiusScale: new Float32Array(MAX_LASERS),
      colorHex: new Uint32Array(MAX_LASERS),
      faction: new Uint8Array(MAX_LASERS),
      fromPlayer: new Uint8Array(MAX_LASERS),
      isHeavy: new Uint8Array(MAX_LASERS),
      isBroadside: new Uint8Array(MAX_LASERS),
      attackerIds: new Array<string | null>(MAX_LASERS).fill(null),
      magBudget: new Float32Array(MAX_LASERS),
      assistedTargetIds: new Array<string | null>(MAX_LASERS).fill(null),
    };

    // --- Ordnance InstancedMeshes ---
    this.ordCoreGeom = new THREE.SphereGeometry(0.8, 10, 8);
    this.ordHaloGeom = new THREE.SphereGeometry(1.75, 10, 8);
    this.ordCoreMat = new THREE.MeshBasicMaterial({
      color: 0xffffff,
      toneMapped: false,
    });
    this.ordHaloMat = new THREE.MeshBasicMaterial({
      color: 0xffffff,
      transparent: true,
      opacity: 0.34,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      toneMapped: false,
    });

    this.ordCoreMesh = new THREE.InstancedMesh(
      this.ordCoreGeom,
      this.ordCoreMat,
      MAX_ORDNANCE
    );
    this.ordCoreMesh.frustumCulled = false;
    this.ordCoreMesh.count = 0;
    this.ordCoreMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);

    this.ordHaloMesh = new THREE.InstancedMesh(
      this.ordHaloGeom,
      this.ordHaloMat,
      MAX_ORDNANCE
    );
    this.ordHaloMesh.frustumCulled = false;
    this.ordHaloMesh.count = 0;
    this.ordHaloMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);

    // Tapered plasma comet tail extending from y=0 (dart head) back to y=-1 (tip)
    this.torpedoTailGeom = new THREE.CylinderGeometry(1.0, 0.04, 1.0, 12, 1, true);
    this.torpedoTailGeom.translate(0, -0.5, 0);
    this.torpedoTailCoreMat = new THREE.ShaderMaterial({
      vertexShader: TORPEDO_TAIL_VERT,
      fragmentShader: TORPEDO_TAIL_FRAG,
      uniforms: {
        uOpacity: { value: 0.92 },
        uCoreMix: { value: 0.82 },
      },
      transparent: true,
      side: THREE.DoubleSide,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      toneMapped: false,
    });
    this.torpedoTailGlowMat = new THREE.ShaderMaterial({
      vertexShader: TORPEDO_TAIL_VERT,
      fragmentShader: TORPEDO_TAIL_FRAG,
      uniforms: {
        uOpacity: { value: 0.60 },
        uCoreMix: { value: 0.42 },
      },
      transparent: true,
      side: THREE.DoubleSide,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      toneMapped: false,
    });
    this.torpedoTailCoreMesh = new THREE.InstancedMesh(
      this.torpedoTailGeom,
      this.torpedoTailCoreMat,
      MAX_ORDNANCE
    );
    this.torpedoTailCoreMesh.frustumCulled = false;
    this.torpedoTailCoreMesh.count = 0;
    this.torpedoTailCoreMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);

    this.torpedoTailGlowMesh = new THREE.InstancedMesh(
      this.torpedoTailGeom,
      this.torpedoTailGlowMat,
      MAX_ORDNANCE
    );
    this.torpedoTailGlowMesh.frustumCulled = false;
    this.torpedoTailGlowMesh.count = 0;
    this.torpedoTailGlowMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);

    for (let i = 0; i < MAX_ORDNANCE; i++) {
      this.ordCoreMesh.setColorAt(i, white);
      this.ordHaloMesh.setColorAt(i, white);
      this.torpedoTailCoreMesh.setColorAt(i, white);
      this.torpedoTailGlowMesh.setColorAt(i, white);
      this.ordnance.push({
        active: false,
        type: 'lance_torpedo',
        faction: 'light',
        fromPlayer: false,
        attackerId: null,
        spawnOrigin: new THREE.Vector3(),
        damage: 150,
        speed: 250,
        targetId: null,
        position: new THREE.Vector3(),
        prevPosition: new THREE.Vector3(),
        velocity: new THREE.Vector3(),
        direction: new THREE.Vector3(0, 0, -1),
        age: 0,
        maxAge: 6,
        trailTimer: 0,
        riftArmTimer: 0,
        riftVisualIdx: -1,
      });
    }
    if (this.ordCoreMesh.instanceColor) {
      this.ordCoreMesh.instanceColor.setUsage(THREE.DynamicDrawUsage);
      this.ordCoreMesh.instanceColor.needsUpdate = true;
    }
    if (this.ordHaloMesh.instanceColor) {
      this.ordHaloMesh.instanceColor.setUsage(THREE.DynamicDrawUsage);
      this.ordHaloMesh.instanceColor.needsUpdate = true;
    }
    if (this.torpedoTailCoreMesh.instanceColor) {
      this.torpedoTailCoreMesh.instanceColor.setUsage(THREE.DynamicDrawUsage);
      this.torpedoTailCoreMesh.instanceColor.needsUpdate = true;
    }
    if (this.torpedoTailGlowMesh.instanceColor) {
      this.torpedoTailGlowMesh.instanceColor.setUsage(THREE.DynamicDrawUsage);
      this.torpedoTailGlowMesh.instanceColor.needsUpdate = true;
    }
    this.root.add(this.ordCoreMesh);
    this.root.add(this.ordHaloMesh);
    this.root.add(this.torpedoTailCoreMesh);
    this.root.add(this.torpedoTailGlowMesh);

    // --- Rift Mine Canister Visual Pool (#104 P0: crisp open-space arming silhouette) ---
    this.riftBodyGeom = new THREE.CylinderGeometry(1.5, 1.5, 2.1, 16);
    this.riftRingGeom = new THREE.TorusGeometry(2.3, 0.22, 10, 28);
    this.riftRingGeom.rotateX(Math.PI * 0.5);
    this.riftBodyMat = new THREE.MeshStandardMaterial({
      color: 0x7b8188,
      metalness: 0.62,
      roughness: 0.26,
    });

    for (let i = 0; i < MAX_RIFT_VISUALS; i++) {
      const group = new THREE.Group();
      group.visible = false;
      const body = new THREE.Mesh(this.riftBodyGeom, this.riftBodyMat);
      const coreMat = new THREE.MeshBasicMaterial({
        color: new THREE.Color(0.55, 1.75, 2.2),
        toneMapped: false,
      });
      const core = new THREE.Mesh(this.ordCoreGeom, coreMat);
      core.scale.setScalar(1.25);
      const ringMat = new THREE.MeshBasicMaterial({
        color: new THREE.Color(0.45, 1.65, 2.2),
        transparent: true,
        opacity: 0.85,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
        toneMapped: false,
      });
      const ringMesh = new THREE.Mesh(this.riftRingGeom, ringMat);
      group.add(body, core, ringMesh);
      this.root.add(group);
      this.riftVisuals.push({
        group,
        ringMesh,
        ringMat,
        coreMat,
        inUse: false,
      });
    }
  }

  reset(): void {
    this.lasers.count = 0;
    this.laserCoreMesh.count = 0;
    this.laserGlowMesh.count = 0;
    this.ordCoreMesh.count = 0;
    this.ordHaloMesh.count = 0;
    this.torpedoTailCoreMesh.count = 0;
    this.torpedoTailGlowMesh.count = 0;
    for (const o of this.ordnance) {
      o.active = false;
      o.riftVisualIdx = -1;
    }
    for (const s of this.riftVisuals) {
      s.inUse = false;
      s.group.visible = false;
    }
  }

  /**
   * Temporarily mark all laser, ordnance, comet-tail, and rift canister pools with >=1 off-camera
   * instance so upfront `renderer.compile()` compiles every shader before combat frame 1!
   */
  setPrewarmState(enable: boolean): void {
    const meshes = [
      this.laserCoreMesh,
      this.laserGlowMesh,
      this.ordCoreMesh,
      this.ordHaloMesh,
      this.torpedoTailCoreMesh,
      this.torpedoTailGlowMesh,
    ];
    if (enable) {
      this.tmpPos.set(0, -9999, 0);
      this.tmpQuat.identity();
      this.tmpScale.setScalar(0.0001);
      this.tmpMat.compose(this.tmpPos, this.tmpQuat, this.tmpScale);
      for (const m of meshes) {
        if (m.count === 0) {
          m.setMatrixAt(0, this.tmpMat);
          m.instanceMatrix.needsUpdate = true;
          m.count = 1;
        }
        m.visible = true;
      }
      if (this.riftVisuals.length > 0 && !this.riftVisuals[0].inUse) {
        const g = this.riftVisuals[0].group;
        g.position.set(0, -9999, 0);
        g.scale.setScalar(0.0001);
        g.traverse((o) => {
          o.frustumCulled = false;
        });
        g.visible = true;
      }
    } else {
      this.laserCoreMesh.count = this.lasers.count;
      this.laserGlowMesh.count = Math.min(this.laserGlowMesh.count, this.lasers.count);
      let activeOrd = 0;
      let activeTorp = 0;
      for (const o of this.ordnance) {
        if (o.active && o.type !== 'rift_mine') {
          activeOrd++;
          if (o.type === 'lance_torpedo' || o.type === 'hornet_missile') activeTorp++;
        }
      }
      this.ordCoreMesh.count = activeOrd;
      this.ordHaloMesh.count = activeOrd;
      this.torpedoTailCoreMesh.count = activeTorp;
      this.torpedoTailGlowMesh.count = activeTorp;
      for (const s of this.riftVisuals) {
        if (!s.inUse) {
          s.group.visible = false;
          s.group.scale.setScalar(1);
          s.group.traverse((o) => {
            o.frustumCulled = true;
          });
        }
      }
    }
  }

  getActiveCount(): number {
    let ordCount = 0;
    for (const o of this.ordnance) {
      if (o.active) ordCount++;
    }
    return this.lasers.count + ordCount;
  }

  /**
   * Fire a primary laser or heavy capital heavy cannon bolt.
   */
  fireLaser(params: LaserFireParams): void {
    const l = this.lasers;

    // Enforce restrained live AI bolt budget (#31 #1, #32 B5) so space never turns into laser spaghetti
    if (!params.fromPlayer) {
      let aiBolts = 0;
      for (let i = 0; i < l.count; i++) {
        if (l.fromPlayer[i] === 0) aiBolts++;
      }
      if (aiBolts >= MAX_AI_LASERS) return;
    }

    let idx: number;
    if (l.count < MAX_LASERS) {
      idx = l.count++;
    } else {
      // Recycle oldest non-player bolt
      idx = 0;
      let oldest = -1;
      for (let i = 0; i < MAX_LASERS; i++) {
        if (l.fromPlayer[i] === 0 && l.age[i] > oldest) {
          oldest = l.age[i];
          idx = i;
        }
      }
    }

    const len = params.direction.length() || 1;
    const dx = params.direction.x / len;
    const dy = params.direction.y / len;
    const dz = params.direction.z / len;

    // Player bolts spawn >=4.5u ahead of the muzzle (#31 #1) so cockpit view stays crystal clear!
    const forwardLead = params.fromPlayer ? 4.5 : 0;
    const sx = params.origin.x + dx * forwardLead;
    const sy = params.origin.y + dy * forwardLead;
    const sz = params.origin.z + dz * forwardLead;

    l.px[idx] = sx;
    l.py[idx] = sy;
    l.pz[idx] = sz;
    l.prevX[idx] = params.origin.x;
    l.prevY[idx] = params.origin.y;
    l.prevZ[idx] = params.origin.z;
    l.originX[idx] = params.origin.x;
    l.originY[idx] = params.origin.y;
    l.originZ[idx] = params.origin.z;

    l.vx[idx] = dx * params.speed;
    l.vy[idx] = dy * params.speed;
    l.vz[idx] = dz * params.speed;

    l.damage[idx] = params.damage;
    l.age[idx] = 0;
    l.maxAge[idx] = params.lifetime ?? (params.heavy ? 3.8 : 2.1);
    l.length[idx] = params.heavy ? 26.0 : 7.0;
    l.radiusScale[idx] = params.heavy ? 2.0 : 1.0;
    l.colorHex[idx] = params.color;
    l.faction[idx] = params.faction === 'light' ? 0 : 1;
    l.fromPlayer[idx] = params.fromPlayer ? 1 : 0;
    l.isHeavy[idx] = params.heavy ? 1 : 0;
    l.isBroadside[idx] = params.isBroadside ? 1 : 0;
    l.attackerIds[idx] = params.attackerId ?? null;
    l.magBudget[idx] = params.fromPlayer ? PLAYER_BOLT_MAG_RAD : 0;
    l.assistedTargetIds[idx] = params.fromPlayer ? (params.assistedTargetId ?? null) : null;
  }

  /**
   * Fire secondary lock-on ordnance (Lance Torpedo, Hornet Missile, Mag Bomb, or Rift Mine).
   */
  fireSecondary(params: SecondaryFireParams): void {
    let slot: OrdnanceItem | null = null;
    for (const o of this.ordnance) {
      if (!o.active) {
        slot = o;
        break;
      }
    }
    if (!slot) {
      slot = this.ordnance[0];
      for (let i = 1; i < this.ordnance.length; i++) {
        if (this.ordnance[i].age > slot.age) slot = this.ordnance[i];
      }
      this.releaseRiftVisual(slot);
    }

    slot.active = true;
    slot.type = params.weaponType;
    slot.faction = params.faction;
    slot.fromPlayer = params.fromPlayer;
    slot.attackerId = params.attackerId ?? null;
    slot.spawnOrigin.copy(params.origin);
    slot.damage = params.damage;
    slot.speed = params.speed;
    slot.targetId = params.targetId;
    slot.position.copy(params.origin);
    slot.prevPosition.copy(params.origin);
    slot.direction.copy(params.direction).normalize();
    slot.velocity.copy(slot.direction).multiplyScalar(params.speed);
    slot.age = 0;
    slot.trailTimer = 0;
    slot.riftArmTimer = 0;
    slot.riftVisualIdx = -1;

    switch (params.weaponType) {
      case 'lance_torpedo':
        slot.maxAge = 6.2;
        break;
      case 'hornet_missile':
        slot.maxAge = 5.2;
        break;
      case 'mag_bomb':
        slot.maxAge = 6.5;
        break;
      case 'rift_mine':
        // #104 P0: Launch clear ahead/below Stinger (+18u forward off lower bay) at >=168 u/s
        // so the pulsing Rift Mine always arms cleanly in open space and never clips the hull!
        slot.position.addScaledVector(slot.direction, 18.0);
        slot.prevPosition.copy(slot.position);
        slot.speed = Math.max(params.speed, 168);
        slot.velocity.copy(slot.direction).multiplyScalar(slot.speed);
        slot.maxAge = 3.8;
        slot.riftVisualIdx = this.acquireRiftVisual(slot.position);
        break;
    }
  }

  update(
    dt: number,
    state: CombatBattleState,
    aiFighters: readonly FighterAgent[],
    damageFighter: DamageFighterFn
  ): void {
    const safeDt = Math.min(dt, 0.05);
    this.updateLasers(safeDt, state, aiFighters, damageFighter);
    this.updateOrdnance(safeDt, state, aiFighters, damageFighter);
  }

  private updateLasers(
    dt: number,
    state: CombatBattleState,
    aiFighters: readonly FighterAgent[],
    damageFighter: DamageFighterFn
  ): void {
    const l = this.lasers;
    const player = state.player;
    const capitals = state.capitalShips;
    const citadel = state.citadel;
    const camPos = state.camera.position;
    citadel.root.getWorldPosition(this.tmpDsWorldPos);

    let glowCount = 0;
    let i = 0;
    while (i < l.count) {
      const nextAge = l.age[i] + dt;
      if (nextAge >= l.maxAge[i]) {
        this.removeLaserAt(i);
        continue;
      }

      l.age[i] = nextAge;
      const ax = l.px[i];
      const ay = l.py[i];
      const az = l.pz[i];
      l.prevX[i] = ax;
      l.prevY[i] = ay;
      l.prevZ[i] = az;

      const faction: Faction = l.faction[i] === 0 ? 'light' : 'dark';
      const fromPlayer = l.fromPlayer[i] === 1;

      // #53 E4: Subtle in-flight magnetism <= 1.5 deg total (player bolts only, <= 600m)
      if (fromPlayer && l.magBudget[i] > 0.0002) {
        const travX = ax - l.originX[i];
        const travY = ay - l.originY[i];
        const travZ = az - l.originZ[i];
        if (travX * travX + travY * travY + travZ * travZ <= PLAYER_BOLT_MAG_RANGE_SQ) {
          this.applyPlayerBoltMagnetism(i, ax, ay, az, faction, dt, aiFighters);
        }
      }

      const bx = ax + l.vx[i] * dt;
      const by = ay + l.vy[i] * dt;
      const bz = az + l.vz[i] * dt;
      l.px[i] = bx;
      l.py[i] = by;
      l.pz[i] = bz;

      const isHeavy = l.isHeavy[i] === 1;
      const isBroadside = l.isBroadside[i] === 1;
      const weaponType: DamageWeaponType = isHeavy ? 'cannon' : 'laser';
      const damage = l.damage[i];

      let hit = false;

      // 1. Check against Player Fighter (skip capital-to-capital broadsides per #32 B3!)
      if (!isBroadside && player.alive && player.faction !== faction) {
        const hitR = player.boundingRadius + (isHeavy ? 0.5 : 0.6);
        const dSq = distSqPointToSegment(
          player.position.x,
          player.position.y,
          player.position.z,
          ax,
          ay,
          az,
          bx,
          by,
          bz,
          this.tmpHit
        );
        if (dSq <= hitR * hitR) {
          this.tmpAttackerOrigin.set(l.originX[i], l.originY[i], l.originZ[i]);
          this.callbacks.onDamagePlayer(
            damage,
            this.tmpHit.clone(),
            weaponType,
            this.tmpAttackerOrigin.clone(),
            l.attackerIds[i]
          );
          // Subtle cyan shield shimmer only while shielded — no brick clutter (#32 B8)
          if (player.shields > 0) {
            this.explosions.spawnEnergyImpact(this.tmpHit, 'cyan', 3, 0.5);
          }
          hit = true;
        }
      }

      // 2. Check against AI Fighters (generous 4.0u player-bolt assist per #32 E6; skip capital broadsides!)
      if (!hit && !isBroadside) {
        const assist = fromPlayer ? 4.0 : isHeavy ? 2.5 : 0.85;
        for (let fIdx = 0; fIdx < aiFighters.length; fIdx++) {
          const f = aiFighters[fIdx];
          if (!f.alive || f.faction === faction) continue;

          const hitR = f.boundingRadius + assist;
          const midX = (ax + bx) * 0.5;
          const midY = (ay + by) * 0.5;
          const midZ = (az + bz) * 0.5;
          const halfSpan = hitR + 36;
          if (
            Math.abs(f.position.x - midX) > halfSpan ||
            Math.abs(f.position.y - midY) > halfSpan ||
            Math.abs(f.position.z - midZ) > halfSpan
          ) {
            continue;
          }

          const dSq = distSqPointToSegment(
            f.position.x,
            f.position.y,
            f.position.z,
            ax,
            ay,
            az,
            bx,
            by,
            bz,
            this.tmpHit
          );
          if (dSq <= hitR * hitR) {
            const killed = damageFighter(f.id, damage, this.tmpHit, fromPlayer);
            if (fromPlayer) {
              this.callbacks.onPlayerHitConfirm(killed);
            }
            hit = true;
            break;
          }
        }
      }

      // 3. Check against Capital Ships (Subsystems FIRST, then Hull OBB)
      if (!hit) {
        for (let cIdx = 0; cIdx < capitals.length; cIdx++) {
          const cap = capitals[cIdx];
          if (cap.destroyed || cap.faction === faction) continue;

          cap.root.getWorldPosition(this.tmpCapWorldPos);
          const broadR = cap.boundingRadius + 40;
          const bDx = bx - this.tmpCapWorldPos.x;
          const bDy = by - this.tmpCapWorldPos.y;
          const bDz = bz - this.tmpCapWorldPos.z;
          if (bDx * bDx + bDy * bDy + bDz * bDz > broadR * broadR) {
            continue;
          }

          // 3a. Living subsystems
          let subHit = false;
          for (let sIdx = 0; sIdx < cap.subsystems.length; sIdx++) {
            const sub = cap.subsystems[sIdx];
            if (sub.destroyed) continue;
            const subR = sub.radius + (fromPlayer ? 4.2 : isHeavy ? 3.5 : 1.0);
            const dSq = distSqPointToSegment(
              sub.worldPosition.x,
              sub.worldPosition.y,
              sub.worldPosition.z,
              ax,
              ay,
              az,
              bx,
              by,
              bz,
              this.tmpHit
            );
            if (dSq <= subR * subR) {
              this.callbacks.onDamageCapital(
                cap.id,
                sub.id,
                damage,
                this.tmpHit.clone(),
                fromPlayer,
                weaponType
              );
              if (fromPlayer) {
                this.sound.playHit(false);
              }
              this.explosions.spawnExplosion(this.tmpHit, 'hit', sub.brickColors, isHeavy ? 1.4 : 0.9);
              subHit = true;
              hit = true;
              break;
            }
          }
          if (subHit) break;

          // 3b. Capital ship hull OBB
          this.tmpInvMat.copy(cap.root.matrixWorld).invert();
          this.tmpLocalA.set(ax, ay, az).applyMatrix4(this.tmpInvMat);
          this.tmpLocalB.set(bx, by, bz).applyMatrix4(this.tmpInvMat);
          if (
            segmentIntersectsLocalBox(
              this.tmpLocalA.x,
              this.tmpLocalA.y,
              this.tmpLocalA.z,
              this.tmpLocalB.x,
              this.tmpLocalB.y,
              this.tmpLocalB.z,
              cap.halfExtents.x,
              cap.halfExtents.y,
              cap.halfExtents.z,
              this.tmpLocalHit
            )
          ) {
            this.tmpHit.copy(this.tmpLocalHit).applyMatrix4(cap.root.matrixWorld);
            this.callbacks.onDamageCapital(
              cap.id,
              null,
              damage,
              this.tmpHit.clone(),
              fromPlayer,
              weaponType
            );
            if (fromPlayer) {
              this.sound.playHit(cap.shields > 0);
            }
            if (cap.shields > 0) {
              this.explosions.spawnEnergyImpact(this.tmpHit, 'cyan', isHeavy ? 6 : 4, isHeavy ? 1.4 : 0.75);
            } else {
              this.explosions.spawnExplosion(this.tmpHit, 'hit', cap.brickColors, isHeavy ? 1.4 : 0.85);
            }
            hit = true;
            break;
          }
        }
      }

      // 4. Check against Citadel (Reactor Core, Defense Nodes, Turrets, Hull)
      if (!hit && !citadel.destroyed) {
        const dxDs = bx - this.tmpDsWorldPos.x;
        const dyDs = by - this.tmpDsWorldPos.y;
        const dzDs = bz - this.tmpDsWorldPos.z;
        const dsDistSq = dxDs * dxDs + dyDs * dyDs + dzDs * dzDs;
        const dsBroadR = citadel.radius + 95;

        if (dsDistSq <= dsBroadR * dsBroadR) {
          if (faction === 'light') {
            // 4a. Reactor Core / Reactor Core
            const port = citadel.reactorCore;
            if (!port.destroyed) {
              const portR = port.radius + (fromPlayer ? 6.5 : 2.0);
              const dSq = distSqPointToSegment(
                port.worldPosition.x,
                port.worldPosition.y,
                port.worldPosition.z,
                ax,
                ay,
                az,
                bx,
                by,
                bz,
                this.tmpHit
              );
              if (dSq <= portR * portR) {
                this.callbacks.onDamageCitadel(
                  port.id,
                  damage,
                  this.tmpHit.clone(),
                  fromPlayer,
                  weaponType,
                  new THREE.Vector3(l.originX[i], l.originY[i], l.originZ[i])
                );
                if (fromPlayer) {
                  this.sound.playHit(!citadel.coreExposed);
                }
                if (citadel.coreExposed) {
                  this.explosions.spawnExplosion(this.tmpHit, 'hit', port.brickColors, 1.1);
                } else {
                  this.explosions.spawnEnergyImpact(this.tmpHit, 'cyan', 5, 0.9);
                }
                hit = true;
              }
            }

            // 4b. 4 Defense / Shield Towers
            if (!hit) {
              for (let nIdx = 0; nIdx < citadel.defenseNodes.length; nIdx++) {
                const node = citadel.defenseNodes[nIdx];
                if (node.destroyed) continue;
                const nodeR = node.radius + (fromPlayer ? 5.5 : 2.0);
                const dSq = distSqPointToSegment(
                  node.worldPosition.x,
                  node.worldPosition.y,
                  node.worldPosition.z,
                  ax,
                  ay,
                  az,
                  bx,
                  by,
                  bz,
                  this.tmpHit
                );
                if (dSq <= nodeR * nodeR) {
                  this.callbacks.onDamageCitadel(
                    node.id,
                    damage,
                    this.tmpHit.clone(),
                    fromPlayer,
                    weaponType,
                    new THREE.Vector3(l.originX[i], l.originY[i], l.originZ[i])
                  );
                  if (fromPlayer) {
                    this.sound.playHit(false);
                  }
                  this.explosions.spawnExplosion(this.tmpHit, 'hit', node.brickColors, 1.05);
                  hit = true;
                  break;
                }
              }
            }

            // 4c. Citadel Surface Turrets
            if (!hit) {
              for (let tIdx = 0; tIdx < citadel.turretSubsystems.length; tIdx++) {
                const tur = citadel.turretSubsystems[tIdx];
                if (tur.destroyed) continue;
                const turR = tur.radius + (fromPlayer ? 4.2 : 1.0);
                const dSq = distSqPointToSegment(
                  tur.worldPosition.x,
                  tur.worldPosition.y,
                  tur.worldPosition.z,
                  ax,
                  ay,
                  az,
                  bx,
                  by,
                  bz,
                  this.tmpHit
                );
                if (dSq <= turR * turR) {
                  this.callbacks.onDamageCitadel(
                    tur.id,
                    damage,
                    this.tmpHit.clone(),
                    fromPlayer,
                    weaponType,
                    new THREE.Vector3(l.originX[i], l.originY[i], l.originZ[i])
                  );
                  if (fromPlayer) {
                    this.sound.playHit(false);
                  }
                  this.explosions.spawnExplosion(this.tmpHit, 'hit', tur.brickColors, 0.95);
                  hit = true;
                  break;
                }
              }
            }
          }

          // 4d. Citadel hull: stepped pyramids and pylons (the seam gap stays open)
          const hullT =
            !hit && citadel.shape
              ? citadelSegmentEntry(
                  citadel.shape,
                  ax - this.tmpDsWorldPos.x,
                  ay - this.tmpDsWorldPos.y,
                  az - this.tmpDsWorldPos.z,
                  dxDs,
                  dyDs,
                  dzDs,
                  citadelSurfaceRelief(citadel.shape)
                )
              : -1;
          if (hullT >= 0) {
            this.tmpHit.set(ax + (bx - ax) * hullT, ay + (by - ay) * hullT, az + (bz - az) * hullT);
            if (faction === 'light') {
              this.callbacks.onDamageCitadel(
                null,
                damage * 0.15,
                this.tmpHit.clone(),
                fromPlayer,
                weaponType,
                new THREE.Vector3(l.originX[i], l.originY[i], l.originZ[i])
              );
            }
            this.explosions.spawnExplosion(this.tmpHit, 'hit', citadel.brickColors, isHeavy ? 1.3 : 0.8);
            hit = true;
          }
        }
      }

      if (hit) {
        this.removeLaserAt(i);
        continue;
      }

      // Render transform for live bolt
      const vx = l.vx[i];
      const vy = l.vy[i];
      const vz = l.vz[i];
      const vLen = Math.hypot(vx, vy, vz) || 1;
      this.tmpDir.set(vx / vLen, vy / vLen, vz / vLen);

      if (this.tmpDir.y < -0.9999) {
        this.tmpQuat.set(1, 0, 0, 0);
      } else {
        this.tmpQuat.setFromUnitVectors(this.upAxis, this.tmpDir);
      }

      // Smooth 0.05s fade/scale-in for player bolts so cockpit shots stay razor-sharp (#31 #1)
      const fadeIn = fromPlayer ? Math.min(1, nextAge / 0.05) : 1.0;
      const bLen = l.length[i] * (0.45 + 0.55 * fadeIn);
      const rScale = l.radiusScale[i] * (0.35 + 0.65 * fadeIn);

      this.tmpPos.set(
        bx - this.tmpDir.x * bLen * 0.45,
        by - this.tmpDir.y * bLen * 0.45,
        bz - this.tmpDir.z * bLen * 0.45
      );

      this.tmpScale.set(rScale, bLen, rScale);
      this.tmpMat.compose(this.tmpPos, this.tmpQuat, this.tmpScale);
      this.laserCoreMesh.setMatrixAt(i, this.tmpMat);

      // Drop outer glow jacket for distant AI bolts (> 300m from camera) per #31 #1!
      const dxCam = bx - camPos.x;
      const dyCam = by - camPos.y;
      const dzCam = bz - camPos.z;
      const distCamSq = dxCam * dxCam + dyCam * dyCam + dzCam * dzCam;
      if (fromPlayer || isHeavy || distCamSq <= AI_GLOW_MAX_DIST_SQ) {
        this.laserGlowMesh.setMatrixAt(glowCount, this.tmpMat);
        this.tmpColor.setHex(l.colorHex[i]).multiplyScalar(1.2 * fadeIn);
        this.laserGlowMesh.setColorAt(glowCount, this.tmpColor);
        glowCount++;
      }

      i++;
    }

    this.laserCoreMesh.count = l.count;
    this.laserGlowMesh.count = glowCount;
    if (l.count > 0) {
      this.laserCoreMesh.instanceMatrix.needsUpdate = true;
    }
    if (glowCount > 0) {
      this.laserGlowMesh.instanceMatrix.needsUpdate = true;
      if (this.laserGlowMesh.instanceColor) {
        this.laserGlowMesh.instanceColor.needsUpdate = true;
      }
    }
  }

  private applyPlayerBoltMagnetism(
    idx: number,
    ax: number,
    ay: number,
    az: number,
    faction: Faction,
    dt: number,
    aiFighters: readonly FighterAgent[]
  ): void {
    const l = this.lasers;
    const vx = l.vx[idx];
    const vy = l.vy[idx];
    const vz = l.vz[idx];
    const speed = Math.hypot(vx, vy, vz);
    if (speed < 1) return;

    this.tmpDir.set(vx / speed, vy / speed, vz / speed);

    // Prefer explicit assistedTargetId if alive; else best enemy fighter inside tight 6.5 deg cone <= 600m
    let target: FighterAgent | null = null;
    const assistedId = l.assistedTargetIds[idx];
    if (assistedId) {
      for (let fIdx = 0; fIdx < aiFighters.length; fIdx++) {
        const f = aiFighters[fIdx];
        if (f.id === assistedId && f.alive && f.faction !== faction) {
          target = f;
          break;
        }
      }
    }

    if (!target) {
      let bestDot = PLAYER_BOLT_MAG_CONE_COS;
      for (let fIdx = 0; fIdx < aiFighters.length; fIdx++) {
        const f = aiFighters[fIdx];
        if (!f.alive || f.faction === faction) continue;
        const dx = f.position.x - ax;
        const dy = f.position.y - ay;
        const dz = f.position.z - az;
        const dSq = dx * dx + dy * dy + dz * dz;
        if (dSq < 100 || dSq > PLAYER_BOLT_MAG_RANGE_SQ) continue;
        const invD = 1 / Math.sqrt(dSq);
        const dot = (dx * this.tmpDir.x + dy * this.tmpDir.y + dz * this.tmpDir.z) * invD;
        if (dot > bestDot) {
          bestDot = dot;
          target = f;
        }
      }
      if (target) {
        l.assistedTargetIds[idx] = target.id;
      }
    }

    if (!target) return;

    const dx = target.position.x - ax;
    const dy = target.position.y - ay;
    const dz = target.position.z - az;
    const dist = Math.hypot(dx, dy, dz);
    if (dist < 8 || dist > 600) return;

    const leadTime = Math.min(0.8, dist / speed);
    this.tmpDesired.set(
      dx + target.velocity.x * leadTime,
      dy + target.velocity.y * leadTime,
      dz + target.velocity.z * leadTime
    );
    const desLen = this.tmpDesired.length();
    if (desLen < 0.01) return;
    this.tmpDesired.divideScalar(desLen);

    const dot = THREE.MathUtils.clamp(this.tmpDir.dot(this.tmpDesired), -1, 1);
    const ang = Math.acos(dot);
    // Only engage subtle nudging within ~8 deg cone; strictly bounded by <= 1.5 deg total budget!
    if (ang > 0.0004 && ang <= 0.14) {
      const step = Math.min(ang, l.magBudget[idx], 0.22 * dt);
      if (step > 0) {
        this.tmpDir.lerp(this.tmpDesired, step / ang).normalize();
        l.vx[idx] = this.tmpDir.x * speed;
        l.vy[idx] = this.tmpDir.y * speed;
        l.vz[idx] = this.tmpDir.z * speed;
        l.magBudget[idx] = Math.max(0, l.magBudget[idx] - step);
      }
    }
  }

  private removeLaserAt(idx: number): void {
    const l = this.lasers;
    const last = l.count - 1;
    if (idx !== last) {
      l.px[idx] = l.px[last];
      l.py[idx] = l.py[last];
      l.pz[idx] = l.pz[last];
      l.prevX[idx] = l.prevX[last];
      l.prevY[idx] = l.prevY[last];
      l.prevZ[idx] = l.prevZ[last];
      l.originX[idx] = l.originX[last];
      l.originY[idx] = l.originY[last];
      l.originZ[idx] = l.originZ[last];
      l.vx[idx] = l.vx[last];
      l.vy[idx] = l.vy[last];
      l.vz[idx] = l.vz[last];
      l.damage[idx] = l.damage[last];
      l.age[idx] = l.age[last];
      l.maxAge[idx] = l.maxAge[last];
      l.length[idx] = l.length[last];
      l.radiusScale[idx] = l.radiusScale[last];
      l.colorHex[idx] = l.colorHex[last];
      l.faction[idx] = l.faction[last];
      l.fromPlayer[idx] = l.fromPlayer[last];
      l.isHeavy[idx] = l.isHeavy[last];
      l.isBroadside[idx] = l.isBroadside[last];
      l.attackerIds[idx] = l.attackerIds[last];
      l.magBudget[idx] = l.magBudget[last];
      l.assistedTargetIds[idx] = l.assistedTargetIds[last];
    }
    l.attackerIds[last] = null;
    l.assistedTargetIds[last] = null;
    l.count = last;
  }

  private updateOrdnance(
    dt: number,
    state: CombatBattleState,
    aiFighters: readonly FighterAgent[],
    damageFighter: DamageFighterFn
  ): void {
    let visibleCount = 0;
    let tailCount = 0;
    const citadel = state.citadel;
    citadel.root.getWorldPosition(this.tmpDsWorldPos);

    for (let i = 0; i < this.ordnance.length; i++) {
      const o = this.ordnance[i];
      if (!o.active) continue;

      o.age += dt;
      if (o.age >= o.maxAge) {
        if (o.type === 'rift_mine') {
          this.detonateRiftMine(o, state, aiFighters, damageFighter);
        } else {
          this.explosions.spawnExplosion(o.position, 'hit');
        }
        this.deactivateOrdnance(o);
        continue;
      }

      o.prevPosition.copy(o.position);

      if (o.type === 'rift_mine') {
        this.updateRiftMine(o, dt, state, aiFighters, damageFighter);
        continue;
      }

      // --- Homing Guidance ---
      let hasTarget = this.resolveTargetPosition(
        o.targetId,
        o.faction,
        state,
        aiFighters,
        this.tmpTargetPos,
        this.tmpTargetVel
      );

      // Iconic Citadel Reactor Core Seam Magnetism for Aurora torpedoes/bombs (#85 P0 + #104 P0)
      let seamMagnetActive = false;
      if (
        o.faction === 'light' &&
        !citadel.destroyed &&
        citadel.coreExposed &&
        !citadel.reactorCore.destroyed
      ) {
        const distToPort = o.position.distanceTo(citadel.reactorCore.worldPosition);
        // Only pull ordnance that is level with the open seam; above or below it the pyramid
        // faces stand between the torpedo and the core.
        const seamCorridorHalfHeight = citadel.shape ? citadel.shape.seamHalfHeight : 120;
        const inSeamCorridor =
          Math.abs(o.position.y - this.tmpDsWorldPos.y) < seamCorridorHalfHeight;
        if (distToPort < 340 && inSeamCorridor) {
          this.tmpTargetPos.copy(citadel.reactorCore.worldPosition);
          this.tmpTargetVel.set(0, 0, 0);
          hasTarget = true;
          seamMagnetActive = true;
        }
      }

      if (hasTarget) {
        const dist = o.position.distanceTo(this.tmpTargetPos);
        const leadTime = Math.min(1.0, dist / Math.max(80, o.speed));
        this.tmpDesired
          .copy(this.tmpTargetPos)
          .addScaledVector(this.tmpTargetVel, leadTime)
          .sub(o.position);
        if (this.tmpDesired.lengthSq() > 0.01) {
          this.tmpDesired.normalize();
          const turnRate = seamMagnetActive
            ? 4.4
            : o.type === 'hornet_missile'
              ? 4.2
              : o.type === 'lance_torpedo'
                ? 3.3
                : 1.8;
          const blend = Math.min(1, turnRate * dt);
          o.direction.lerp(this.tmpDesired, blend).normalize();
        }
      }

      o.velocity.copy(o.direction).multiplyScalar(o.speed);
      o.position.addScaledVector(o.velocity, dt);

      // Sleek sparking micro-trails complementing the tapered comet tail (#249)
      o.trailTimer += dt;
      const trailStep = o.type === 'lance_torpedo' ? 0.018 : 0.032;
      if (o.trailTimer >= trailStep) {
        o.trailTimer = 0;
        if (o.type === 'lance_torpedo') {
          this.spaceFX.emitTrail(
            o.position,
            o.direction,
            o.faction === 'light' ? 0xff78e4 : 0x62ffaa,
            0.44,
            7.2,
            0.36,
            1.65
          );
          this.spaceFX.emitTrail(
            o.position,
            o.direction,
            o.faction === 'light' ? 0x9cf6ff : 0xc8ffde,
            0.24,
            5.8,
            0.24,
            1.85
          );
          this.explosions.emitTrailStud(
            o.position,
            this.tmpDesired.set(
              (Math.random() - 0.5) * 10,
              (Math.random() - 0.5) * 10,
              (Math.random() - 0.5) * 10
            ),
            o.faction === 'light' ? 'cyan' : 'green',
            0.34,
            0.24
          );
        } else if (o.type === 'hornet_missile') {
          this.spaceFX.emitTrail(o.position, o.direction, 0xff9224, 0.48, 4.8, 0.28, 1.25);
          this.explosions.emitTrailStud(
            o.position,
            this.tmpDesired.set(
              (Math.random() - 0.5) * 8,
              (Math.random() - 0.5) * 8,
              (Math.random() - 0.5) * 8
            ),
            'fire',
            0.34,
            0.22
          );
        } else {
          this.spaceFX.emitTrail(o.position, o.direction, 0x38d9ff, 0.72, 4.2, 0.34, 1.35);
          this.explosions.emitTrailStud(
            o.position,
            this.tmpDesired.set(0, 0, 0),
            'cyan',
            0.46,
            0.28
          );
        }
      }

      const hitTarget = this.checkOrdnanceCollision(o, state, aiFighters, damageFighter);
      if (hitTarget) {
        this.deactivateOrdnance(o);
        continue;
      }

      const pulse = 1 + 0.12 * Math.sin(o.age * 28);
      if (o.direction.y < -0.9999) {
        this.tmpQuat.set(1, 0, 0, 0);
      } else {
        this.tmpQuat.setFromUnitVectors(this.upAxis, o.direction);
      }

      if (o.type === 'lance_torpedo') {
        // #249: Crisp elongated white-hot torpedo dart + tight glowing plasma sheath (ZERO giant pink bubble!)
        this.tmpScale.set(0.68 * pulse, 1.48 * pulse, 0.68 * pulse);
        this.tmpMat.compose(o.position, this.tmpQuat, this.tmpScale);
        this.ordCoreMesh.setMatrixAt(visibleCount, this.tmpMat);

        this.tmpScale.set(0.44 * pulse, 0.96 * pulse, 0.44 * pulse);
        this.tmpMat.compose(o.position, this.tmpQuat, this.tmpScale);
        this.ordHaloMesh.setMatrixAt(visibleCount, this.tmpMat);

        this.tmpColor.setRGB(2.25, 2.15, 2.35);
        this.ordCoreMesh.setColorAt(visibleCount, this.tmpColor);
        if (o.faction === 'light') {
          this.tmpColor.setRGB(2.05, 0.65, 1.95);
        } else {
          this.tmpColor.setRGB(0.5, 2.05, 0.95);
        }
        this.ordHaloMesh.setColorAt(visibleCount, this.tmpColor);

        // Long luminous tapered plasma comet tail (16-22u trailing cleanly behind dart, never behind ship nose!)
        const distTraveled = o.position.distanceTo(o.spawnOrigin);
        const tailLen = Math.min(21.0, Math.max(5.5, distTraveled * 0.92));

        this.tmpScale.set(0.36 * pulse, tailLen * 0.88, 0.36 * pulse);
        this.tmpMat.compose(o.position, this.tmpQuat, this.tmpScale);
        this.torpedoTailCoreMesh.setMatrixAt(tailCount, this.tmpMat);
        if (o.faction === 'light') {
          this.tmpColor.setRGB(1.85, 1.55, 2.35);
        } else {
          this.tmpColor.setRGB(1.45, 2.3, 1.75);
        }
        this.torpedoTailCoreMesh.setColorAt(tailCount, this.tmpColor);

        this.tmpScale.set(0.92 * pulse, tailLen, 0.92 * pulse);
        this.tmpMat.compose(o.position, this.tmpQuat, this.tmpScale);
        this.torpedoTailGlowMesh.setMatrixAt(tailCount, this.tmpMat);
        if (o.faction === 'light') {
          this.tmpColor.setRGB(2.15, 0.58, 1.95);
        } else {
          this.tmpColor.setRGB(0.45, 2.05, 0.92);
        }
        this.torpedoTailGlowMesh.setColorAt(tailCount, this.tmpColor);
        tailCount++;
      } else if (o.type === 'hornet_missile') {
        this.tmpScale.set(0.58, 1.15, 0.58);
        this.tmpMat.compose(o.position, this.tmpQuat, this.tmpScale);
        this.ordCoreMesh.setMatrixAt(visibleCount, this.tmpMat);

        this.tmpScale.set(0.40, 0.72, 0.40);
        this.tmpMat.compose(o.position, this.tmpQuat, this.tmpScale);
        this.ordHaloMesh.setMatrixAt(visibleCount, this.tmpMat);

        this.tmpColor.setRGB(1.9, 1.6, 0.95);
        this.ordCoreMesh.setColorAt(visibleCount, this.tmpColor);
        this.tmpColor.setRGB(1.7, 0.7, 0.18);
        this.ordHaloMesh.setColorAt(visibleCount, this.tmpColor);

        const distTraveled = o.position.distanceTo(o.spawnOrigin);
        const tailLen = Math.min(12.5, Math.max(4.0, distTraveled * 0.85));
        this.tmpScale.set(0.28, tailLen * 0.82, 0.28);
        this.tmpMat.compose(o.position, this.tmpQuat, this.tmpScale);
        this.torpedoTailCoreMesh.setMatrixAt(tailCount, this.tmpMat);
        this.tmpColor.setRGB(2.1, 1.65, 0.85);
        this.torpedoTailCoreMesh.setColorAt(tailCount, this.tmpColor);

        this.tmpScale.set(0.68, tailLen, 0.68);
        this.tmpMat.compose(o.position, this.tmpQuat, this.tmpScale);
        this.torpedoTailGlowMesh.setMatrixAt(tailCount, this.tmpMat);
        this.tmpColor.setRGB(1.85, 0.72, 0.16);
        this.torpedoTailGlowMesh.setColorAt(tailCount, this.tmpColor);
        tailCount++;
      } else {
        // Mag Bomb: crisp glowing cyan core
        const bombCore = 1.25 * pulse;
        this.tmpQuat.identity();
        this.tmpScale.setScalar(bombCore);
        this.tmpMat.compose(o.position, this.tmpQuat, this.tmpScale);
        this.ordCoreMesh.setMatrixAt(visibleCount, this.tmpMat);

        this.tmpScale.setScalar(bombCore * 0.76);
        this.tmpMat.compose(o.position, this.tmpQuat, this.tmpScale);
        this.ordHaloMesh.setMatrixAt(visibleCount, this.tmpMat);

        this.tmpColor.setRGB(1.5, 1.95, 2.15);
        this.ordCoreMesh.setColorAt(visibleCount, this.tmpColor);
        this.tmpColor.setRGB(0.32, 1.45, 2.0);
        this.ordHaloMesh.setColorAt(visibleCount, this.tmpColor);
      }

      visibleCount++;
    }

    this.ordCoreMesh.count = visibleCount;
    this.ordHaloMesh.count = visibleCount;
    this.torpedoTailCoreMesh.count = tailCount;
    this.torpedoTailGlowMesh.count = tailCount;
    if (visibleCount > 0) {
      this.ordCoreMesh.instanceMatrix.needsUpdate = true;
      this.ordHaloMesh.instanceMatrix.needsUpdate = true;
      if (this.ordCoreMesh.instanceColor) this.ordCoreMesh.instanceColor.needsUpdate = true;
      if (this.ordHaloMesh.instanceColor) this.ordHaloMesh.instanceColor.needsUpdate = true;
    }
    if (tailCount > 0) {
      this.torpedoTailCoreMesh.instanceMatrix.needsUpdate = true;
      this.torpedoTailGlowMesh.instanceMatrix.needsUpdate = true;
      if (this.torpedoTailCoreMesh.instanceColor) {
        this.torpedoTailCoreMesh.instanceColor.needsUpdate = true;
      }
      if (this.torpedoTailGlowMesh.instanceColor) {
        this.torpedoTailGlowMesh.instanceColor.needsUpdate = true;
      }
    }
  }

  private updateRiftMine(
    o: OrdnanceItem,
    dt: number,
    state: CombatBattleState,
    aiFighters: readonly FighterAgent[],
    damageFighter: DamageFighterFn
  ): void {
    if (o.riftArmTimer <= 0) {
      const damp = Math.exp(-1.12 * dt);
      o.velocity.multiplyScalar(damp);
      o.position.addScaledVector(o.velocity, dt);

      let proximityTrigger = o.age >= 1.1;
      if (!proximityTrigger) {
        for (let fIdx = 0; fIdx < aiFighters.length; fIdx++) {
          const f = aiFighters[fIdx];
          if (f.alive && f.faction !== o.faction && f.position.distanceToSquared(o.position) < 55 * 55) {
            proximityTrigger = true;
            break;
          }
        }
      }
      if (!proximityTrigger) {
        for (let cIdx = 0; cIdx < state.capitalShips.length; cIdx++) {
          const c = state.capitalShips[cIdx];
          if (!c.destroyed && c.faction !== o.faction) {
            c.root.getWorldPosition(this.tmpCapWorldPos);
            if (this.tmpCapWorldPos.distanceToSquared(o.position) < (c.boundingRadius + 30) ** 2) {
              proximityTrigger = true;
              break;
            }
          }
        }
      }

      if (proximityTrigger) {
        o.riftArmTimer = 0.42;
        o.velocity.multiplyScalar(0.32);
      }
    } else {
      o.position.addScaledVector(o.velocity, dt);
      o.riftArmTimer -= dt;
      if (o.riftArmTimer <= 0) {
        this.detonateRiftMine(o, state, aiFighters, damageFighter);
        this.deactivateOrdnance(o);
        return;
      }
    }

    if (o.riftVisualIdx >= 0) {
      const vis = this.riftVisuals[o.riftVisualIdx];
      vis.group.position.copy(o.position);
      vis.group.rotation.y += dt * (o.riftArmTimer > 0 ? 13 : 4.8);
      vis.group.rotation.x += dt * 2.1;
      const armProgress = o.riftArmTimer > 0 ? 1 - o.riftArmTimer / 0.42 : 0;
      const pulse =
        o.riftArmTimer > 0
          ? 1.25 + 1.1 * armProgress
          : 1.05 + 0.18 * Math.sin(o.age * 16);
      vis.ringMesh.scale.setScalar(pulse);
      vis.ringMat.color.setRGB(0.38 * pulse, 1.35 * pulse, 1.85 * pulse);
      vis.coreMat.color.setRGB(0.55 * pulse, 1.55 * pulse, 2.0 * pulse);
    }

    o.trailTimer += dt;
    const trailCadence = o.riftArmTimer > 0 ? 0.055 : 0.08;
    if (o.trailTimer >= trailCadence) {
      o.trailTimer = 0;
      this.explosions.emitTrailStud(
        o.position,
        this.tmpDesired.set(0, 0, 0),
        'cyan',
        o.riftArmTimer > 0 ? 0.72 : 0.42,
        0.26
      );
    }
  }

  private detonateRiftMine(
    o: OrdnanceItem,
    state: CombatBattleState,
    aiFighters: readonly FighterAgent[],
    damageFighter: DamageFighterFn
  ): void {
    const blastPos = o.position;
    const blastRadius = 160;
    const blastRadiusSq = blastRadius * blastRadius;

    this.sound.playRiftDetonation();
    this.explosions.spawnExplosion(blastPos, 'rift');

    let anyHit = false;
    let anyKill = false;

    for (let i = 0; i < aiFighters.length; i++) {
      const f = aiFighters[i];
      if (!f.alive || f.faction === o.faction) continue;
      const dSq = f.position.distanceToSquared(blastPos);
      if (dSq <= blastRadiusSq) {
        const falloff = 1 - 0.45 * (Math.sqrt(dSq) / blastRadius);
        const killed = damageFighter(
          f.id,
          o.damage * falloff,
          f.position,
          o.fromPlayer
        );
        anyHit = true;
        if (killed) anyKill = true;
      }
    }

    if (
      state.player.alive &&
      state.player.faction !== o.faction &&
      state.player.position.distanceToSquared(blastPos) <= blastRadiusSq
    ) {
      const d = state.player.position.distanceTo(blastPos);
      const falloff = 1 - 0.5 * (d / blastRadius);
      this.callbacks.onDamagePlayer(
        o.damage * 0.35 * falloff,
        state.player.position.clone(),
        'rift_mine',
        blastPos.clone(),
        o.attackerId
      );
    }

    for (let cIdx = 0; cIdx < state.capitalShips.length; cIdx++) {
      const cap = state.capitalShips[cIdx];
      if (cap.destroyed || cap.faction === o.faction) continue;
      cap.root.getWorldPosition(this.tmpCapWorldPos);
      if (this.tmpCapWorldPos.distanceTo(blastPos) > cap.boundingRadius + blastRadius) {
        continue;
      }
      for (const sub of cap.subsystems) {
        if (sub.destroyed) continue;
        if (sub.worldPosition.distanceToSquared(blastPos) <= (blastRadius + sub.radius) ** 2) {
          this.callbacks.onDamageCapital(
            cap.id,
            sub.id,
            o.damage * 0.85,
            sub.worldPosition.clone(),
            o.fromPlayer,
            'rift_mine'
          );
          anyHit = true;
        }
      }
      if (this.tmpCapWorldPos.distanceTo(blastPos) <= cap.boundingRadius + blastRadius * 0.65) {
        this.callbacks.onDamageCapital(
          cap.id,
          null,
          o.damage * 0.7,
          blastPos.clone(),
          o.fromPlayer,
          'rift_mine'
        );
        anyHit = true;
      }
    }

    if (o.fromPlayer && anyHit) {
      this.callbacks.onPlayerHitConfirm(anyKill);
    }
  }

  private checkOrdnanceCollision(
    o: OrdnanceItem,
    state: CombatBattleState,
    aiFighters: readonly FighterAgent[],
    damageFighter: DamageFighterFn
  ): boolean {
    const ax = o.prevPosition.x;
    const ay = o.prevPosition.y;
    const az = o.prevPosition.z;
    const bx = o.position.x;
    const by = o.position.y;
    const bz = o.position.z;
    const splashRadius = o.type === 'mag_bomb' ? 38 : 22;

    // 1. Player
    if (state.player.alive && state.player.faction !== o.faction) {
      const r = state.player.boundingRadius + 2.2;
      const dSq = distSqPointToSegment(
        state.player.position.x,
        state.player.position.y,
        state.player.position.z,
        ax,
        ay,
        az,
        bx,
        by,
        bz,
        this.tmpHit
      );
      if (dSq <= r * r) {
        this.callbacks.onDamagePlayer(
          o.damage * 0.42,
          this.tmpHit.clone(),
          o.type,
          o.spawnOrigin.clone(),
          o.attackerId
        );
        this.explosions.spawnExplosion(this.tmpHit, 'hit');
        this.sound.playExplosion('hit', 0);
        return true;
      }
    }

    // 2. AI Fighters
    for (let i = 0; i < aiFighters.length; i++) {
      const f = aiFighters[i];
      if (!f.alive || f.faction === o.faction) continue;
      const r = f.boundingRadius + (o.fromPlayer ? 6.0 : 2.8);
      const dSq = distSqPointToSegment(
        f.position.x,
        f.position.y,
        f.position.z,
        ax,
        ay,
        az,
        bx,
        by,
        bz,
        this.tmpHit
      );
      if (dSq <= r * r) {
        const killed = damageFighter(f.id, o.damage, this.tmpHit, o.fromPlayer);
        if (o.fromPlayer) {
          this.callbacks.onPlayerHitConfirm(killed);
        }
        this.applyOrdnanceSplash(
          this.tmpHit,
          splashRadius,
          o.damage * 0.45,
          o.faction,
          o.fromPlayer,
          f.id,
          aiFighters,
          damageFighter
        );
        if (!killed) {
          this.explosions.spawnExplosion(this.tmpHit, 'fighter', f.brickColors);
          this.sound.playExplosion('fighter', state.camera.position.distanceTo(this.tmpHit));
        }
        return true;
      }
    }

    // 3. Capital Ships (Subsystems first, then Hull)
    for (let cIdx = 0; cIdx < state.capitalShips.length; cIdx++) {
      const cap = state.capitalShips[cIdx];
      if (cap.destroyed || cap.faction === o.faction) continue;
      cap.root.getWorldPosition(this.tmpCapWorldPos);
      if (this.tmpCapWorldPos.distanceTo(o.position) > cap.boundingRadius + 45) continue;

      for (const sub of cap.subsystems) {
        if (sub.destroyed) continue;
        const r = sub.radius + (o.fromPlayer ? 7.5 : 4.0);
        const dSq = distSqPointToSegment(
          sub.worldPosition.x,
          sub.worldPosition.y,
          sub.worldPosition.z,
          ax,
          ay,
          az,
          bx,
          by,
          bz,
          this.tmpHit
        );
        if (dSq <= r * r) {
          this.callbacks.onDamageCapital(
            cap.id,
            sub.id,
            o.damage,
            this.tmpHit.clone(),
            o.fromPlayer,
            o.type
          );
          if (o.type === 'lance_torpedo' || o.type === 'mag_bomb') {
            this.explosions.spawnTorpedoImpactBurst(this.tmpHit, sub.brickColors);
          } else {
            this.explosions.spawnExplosion(this.tmpHit, 'fighter', sub.brickColors);
          }
          this.sound.playExplosion('subsystem', state.camera.position.distanceTo(this.tmpHit));
          return true;
        }
      }

      this.tmpInvMat.copy(cap.root.matrixWorld).invert();
      this.tmpLocalA.set(ax, ay, az).applyMatrix4(this.tmpInvMat);
      this.tmpLocalB.set(bx, by, bz).applyMatrix4(this.tmpInvMat);
      if (
        segmentIntersectsLocalBox(
          this.tmpLocalA.x,
          this.tmpLocalA.y,
          this.tmpLocalA.z,
          this.tmpLocalB.x,
          this.tmpLocalB.y,
          this.tmpLocalB.z,
          cap.halfExtents.x + 3,
          cap.halfExtents.y + 3,
          cap.halfExtents.z + 3,
          this.tmpLocalHit
        )
      ) {
        this.tmpHit.copy(this.tmpLocalHit).applyMatrix4(cap.root.matrixWorld);
        this.callbacks.onDamageCapital(
          cap.id,
          null,
          o.damage,
          this.tmpHit.clone(),
          o.fromPlayer,
          o.type
        );
        this.explosions.spawnExplosion(
          this.tmpHit,
          o.type === 'mag_bomb' ? 'subsystem' : 'fighter',
          cap.brickColors
        );
        this.sound.playExplosion('fighter', state.camera.position.distanceTo(this.tmpHit));
        return true;
      }
    }

    // 4. Citadel (Reactor Core, Defense Nodes, Turrets, Hull)
    const ds = state.citadel;
    if (!ds.destroyed) {
      const distDs = o.position.distanceTo(this.tmpDsWorldPos);
      if (distDs <= ds.radius + 95) {
        if (o.faction === 'light') {
          const port = ds.reactorCore;
          if (!port.destroyed) {
            const portR = port.radius + (o.fromPlayer ? 12.0 : 5.5);
            const dSq = distSqPointToSegment(
              port.worldPosition.x,
              port.worldPosition.y,
              port.worldPosition.z,
              ax,
              ay,
              az,
              bx,
              by,
              bz,
              this.tmpHit
            );
            if (dSq <= portR * portR) {
              this.callbacks.onDamageCitadel(
                port.id,
                o.damage * (o.type === 'lance_torpedo' ? 1.35 : 1.0),
                this.tmpHit.clone(),
                o.fromPlayer,
                o.type,
                o.spawnOrigin.clone()
              );
              if (!ds.destroyed) {
                this.explosions.spawnTorpedoImpactBurst(this.tmpHit, port.brickColors);
                this.sound.playExplosion('subsystem', state.camera.position.distanceTo(this.tmpHit));
              }
              return true;
            }
          }

          for (const node of ds.defenseNodes) {
            if (node.destroyed) continue;
            const nodeR = node.radius + (o.fromPlayer ? 9.0 : 4.5);
            const dSq = distSqPointToSegment(
              node.worldPosition.x,
              node.worldPosition.y,
              node.worldPosition.z,
              ax,
              ay,
              az,
              bx,
              by,
              bz,
              this.tmpHit
            );
            if (dSq <= nodeR * nodeR) {
              this.callbacks.onDamageCitadel(
                node.id,
                o.damage,
                this.tmpHit.clone(),
                o.fromPlayer,
                o.type,
                o.spawnOrigin.clone()
              );
              this.explosions.spawnTorpedoImpactBurst(this.tmpHit, node.brickColors);
              this.sound.playExplosion('subsystem', state.camera.position.distanceTo(this.tmpHit));
              return true;
            }
          }

          for (const tur of ds.turretSubsystems) {
            if (tur.destroyed) continue;
            const turR = tur.radius + 5.0;
            const dSq = distSqPointToSegment(
              tur.worldPosition.x,
              tur.worldPosition.y,
              tur.worldPosition.z,
              ax,
              ay,
              az,
              bx,
              by,
              bz,
              this.tmpHit
            );
            if (dSq <= turR * turR) {
              this.callbacks.onDamageCitadel(
                tur.id,
                o.damage,
                this.tmpHit.clone(),
                o.fromPlayer,
                o.type,
                o.spawnOrigin.clone()
              );
              this.explosions.spawnExplosion(this.tmpHit, 'fighter', tur.brickColors);
              return true;
            }
          }
        }

        // Hull: stepped pyramids and pylons (the seam gap stays open)
        const hullT = ds.shape
          ? citadelSegmentEntry(
              ds.shape,
              ax - this.tmpDsWorldPos.x,
              ay - this.tmpDsWorldPos.y,
              az - this.tmpDsWorldPos.z,
              bx - this.tmpDsWorldPos.x,
              by - this.tmpDsWorldPos.y,
              bz - this.tmpDsWorldPos.z,
              citadelSurfaceRelief(ds.shape)
            )
          : -1;
        if (hullT >= 0) {
          this.tmpHit.set(ax + (bx - ax) * hullT, ay + (by - ay) * hullT, az + (bz - az) * hullT);
          if (o.faction === 'light') {
            this.callbacks.onDamageCitadel(
              null,
              o.damage * 0.2,
              this.tmpHit.clone(),
              o.fromPlayer,
              o.type,
              o.spawnOrigin.clone()
            );
          }
          this.explosions.spawnExplosion(this.tmpHit, 'fighter', ds.brickColors);
          this.sound.playExplosion('fighter', state.camera.position.distanceTo(this.tmpHit));
          return true;
        }
      }
    }

    return false;
  }

  private applyOrdnanceSplash(
    center: THREE.Vector3,
    radius: number,
    damage: number,
    faction: Faction,
    fromPlayer: boolean,
    excludeId: string,
    aiFighters: readonly FighterAgent[],
    damageFighter: DamageFighterFn
  ): void {
    const rSq = radius * radius;
    for (let i = 0; i < aiFighters.length; i++) {
      const f = aiFighters[i];
      if (!f.alive || f.faction === faction || f.id === excludeId) continue;
      if (f.position.distanceToSquared(center) <= rSq) {
        const killed = damageFighter(f.id, damage, f.position, fromPlayer);
        if (fromPlayer && killed) {
          this.callbacks.onPlayerHitConfirm(true);
        }
      }
    }
  }

  private resolveTargetPosition(
    targetId: string | null,
    ordnanceFaction: Faction,
    state: CombatBattleState,
    aiFighters: readonly FighterAgent[],
    outPos: THREE.Vector3,
    outVel: THREE.Vector3
  ): boolean {
    if (!targetId) return false;

    if (state.player.id === targetId && state.player.alive) {
      outPos.copy(state.player.position);
      outVel.copy(state.player.velocity);
      return true;
    }

    for (let i = 0; i < aiFighters.length; i++) {
      const f = aiFighters[i];
      if (f.id === targetId && f.alive) {
        outPos.copy(f.position);
        outVel.copy(f.velocity);
        return true;
      }
    }

    for (let i = 0; i < state.capitalShips.length; i++) {
      const cap = state.capitalShips[i];
      if (cap.destroyed) continue;
      if (cap.id === targetId) {
        cap.root.getWorldPosition(outPos);
        outVel.set(0, 0, 0);
        return true;
      }
      for (const sub of cap.subsystems) {
        if (sub.id === targetId && !sub.destroyed) {
          outPos.copy(sub.worldPosition);
          outVel.set(0, 0, 0);
          return true;
        }
      }
    }

    const ds = state.citadel;
    if (!ds.destroyed && ordnanceFaction === 'light') {
      if (ds.reactorCore.id === targetId && !ds.reactorCore.destroyed) {
        outPos.copy(ds.reactorCore.worldPosition);
        outVel.set(0, 0, 0);
        return true;
      }
      for (const node of ds.defenseNodes) {
        if (node.id === targetId && !node.destroyed) {
          outPos.copy(node.worldPosition);
          outVel.set(0, 0, 0);
          return true;
        }
      }
      for (const tur of ds.turretSubsystems) {
        if (tur.id === targetId && !tur.destroyed) {
          outPos.copy(tur.worldPosition);
          outVel.set(0, 0, 0);
          return true;
        }
      }
      if (ds.id === targetId) {
        ds.root.getWorldPosition(outPos);
        outVel.set(0, 0, 0);
        return true;
      }
    }

    return false;
  }

  private acquireRiftVisual(position: THREE.Vector3): number {
    for (let i = 0; i < this.riftVisuals.length; i++) {
      if (!this.riftVisuals[i].inUse) {
        const vis = this.riftVisuals[i];
        vis.inUse = true;
        vis.group.position.copy(position);
        vis.group.visible = true;
        return i;
      }
    }
    return -1;
  }

  private releaseRiftVisual(o: OrdnanceItem): void {
    if (o.riftVisualIdx >= 0) {
      const vis = this.riftVisuals[o.riftVisualIdx];
      vis.inUse = false;
      vis.group.visible = false;
      o.riftVisualIdx = -1;
    }
  }

  private deactivateOrdnance(o: OrdnanceItem): void {
    this.releaseRiftVisual(o);
    o.active = false;
  }

  dispose(): void {
    this.reset();
    this.scene.remove(this.root);
    this.coreGeom.dispose();
    this.glowGeom.dispose();
    this.coreMat.dispose();
    this.glowMat.dispose();
    this.laserCoreMesh.dispose();
    this.laserGlowMesh.dispose();
    this.ordCoreGeom.dispose();
    this.ordHaloGeom.dispose();
    this.ordCoreMat.dispose();
    this.ordHaloMat.dispose();
    this.ordCoreMesh.dispose();
    this.ordHaloMesh.dispose();
    this.torpedoTailGeom.dispose();
    this.torpedoTailCoreMat.dispose();
    this.torpedoTailGlowMat.dispose();
    this.torpedoTailCoreMesh.dispose();
    this.torpedoTailGlowMesh.dispose();
    this.riftBodyGeom.dispose();
    this.riftRingGeom.dispose();
    this.riftBodyMat.dispose();
    for (const s of this.riftVisuals) {
      s.ringMat.dispose();
      s.coreMat.dispose();
    }
  }
}
