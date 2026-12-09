import * as THREE from 'three';
import { buildCapitalShip } from '../ships/capitalShips';
import { buildCitadel } from '../ships/station/citadel';
import { SHIP_CATALOG } from '../ships/shipCatalog';
import type {
  BattleStats,
  CapitalShipHandle,
  CombatCallbacks,
  CombatSystemApi,
  DamageIndicatorHud,
  DamageWeaponType,
  CitadelHandle,
  Faction,
  FeedMessage,
  FeedTone,
  FighterAgent,
  KillFloaterHud,
  ObjectiveMarkerHud,
  ProjectedTargetHud,
  RadarBlip,
  ShipId,
  ShipModelHandle,
  ShowcaseOptions,
  ShowcasePreset,
  SoundController,
  SiegeBeamPhase,
  TargetInfo,
} from '../types';
import { CollisionSystem } from './CollisionSystem';
import type { FlightController, GamepadAimAssist } from './FlightController';
import type { FlightInputState } from './InputManager';

const RADAR_RANGE = 1350;
const LOCK_RANGE = 1150;
const LOCK_CONE_COS = Math.cos(THREE.MathUtils.degToRad(21));
const AUTO_TARGET_CONE_DEG = 25;
const AUTO_TARGET_CONE_COS = Math.cos(THREE.MathUtils.degToRad(AUTO_TARGET_CONE_DEG));
const AUTO_DROP_CONE_COS = Math.cos(THREE.MathUtils.degToRad(35));
// E4: 12° aim-assist cone for fighters <= 500m (9° beyond), 1.0*w inside 3°
const AIM_ASSIST_CLOSE_COS = Math.cos(THREE.MathUtils.degToRad(12));
const AIM_ASSIST_FAR_COS = Math.cos(THREE.MathUtils.degToRad(9));
const AIM_ASSIST_INNER_COS = Math.cos(THREE.MathUtils.degToRad(3));
const PAD_FRICTION_COS = Math.cos(THREE.MathUtils.degToRad(4.5));

export interface BattleOutcomeEvent {
  type: 'victory' | 'defeat';
  headline: string;
  subtext: string;
}

export interface BattleFrameEvents {
  cameraShake: number;
  bloomPulse: number;
  rumbleWeak: number;
  rumbleStrong: number;
  rumbleMs: number;
  outcome: BattleOutcomeEvent | null;
}

interface InternalDamageIndicator {
  worldOrigin: THREE.Vector3;
  intensity: number;
  isShield: boolean;
}

interface InternalKillFloater {
  id: number;
  text: string;
  worldPos: THREE.Vector3;
  age: number;
  duration: number;
}

function smoothstep(edge0: number, edge1: number, x: number): number {
  const t = THREE.MathUtils.clamp((x - edge0) / Math.max(1e-6, edge1 - edge0), 0, 1);
  return t * t * (3 - 2 * t);
}

/**
 * Round 6 P0: Monotonic damage floor helper — NEVER heals a target already below `floor`!
 */
function applyFlooredDamage(currentHp: number, damage: number, floor: number): number {
  const effectiveFloor = Math.min(currentHp, floor);
  return Math.max(effectiveFloor, currentHp - Math.max(0, damage));
}

/**
 * Orchestrates the full Space Battle space battle for both factions:
 * - Guaranteed >= 95u spawn clearance from every capital ship OBB + fair Dark spawn heading (E5)
 * - 5s spawn/respawn protection + first-launch-only 4s control hint chip
 * - Smart 25° reticle-cone fighter-first auto-targeting + R / D-Pad-Left Target-My-Attacker
 * - Generous 12° continuous smoothstep aim assist (1.0w inside 3°) + passes assisted target ID
 *   to CombatManager for <= 1.5° in-flight bolt magnetism (E4) + gamepad friction/tracking
 */
export class BattleDirector {
  private readonly scene: THREE.Scene;
  private readonly battleGroup = new THREE.Group();
  private readonly collision = new CollisionSystem();

  public capitalShips: CapitalShipHandle[] = [];
  public citadel: CitadelHandle | null = null;

  public faction: Faction = 'light';
  public shipId: ShipId = 'marlin';
  public waveNumber = 1;

  public playerAgent!: FighterAgent;
  public playerAlive = true;
  public respawnTimer = 0;
  public spawnProtectionTimer = 0;
  public launchHintTimer = 0;
  public gamepadFrictionEngaged = false;
  public weaponHeat = 0;
  public weaponOverheated = false;
  public secondaryAmmo = 8;
  public secondaryMaxAmmo = 8;
  public secondaryCooldown = 0;

  public damageFlash = 0;
  public shieldHitFlash = 0;
  public hitMarkerFlash = 0;
  public killMarkerFlash = 0;

  public stats: BattleStats = {
    score: 0,
    kills: 0,
    subsystemsDestroyed: 0,
    capitalShipsDestroyed: 0,
    shotsFired: 0,
    shotsHit: 0,
    deaths: 0,
    elapsedSeconds: 0,
  };

  public feed: FeedMessage[] = [];
  private nextFeedId = 1;
  private hasShownLaunchHint = false;

  // Player timers & smart targeting state
  private primaryFireTimer = 0;
  private muzzleCycleIndex = 0;
  private torpedoMuzzleIndex = 0;
  private shieldRegenDelayTimer = 0;
  private ammoResupplyTimer = 0;
  private waveReinforceTimer = 45;
  private outOfBoundsNoticeCooldown = 0;

  private lockedTargetId: string | null = null;
  private manualLock = false;
  private autoTargetOutsideTime = 0;
  private autoTargetReevalTimer = 0;
  private lockProgress = 0;
  private lockTickTimer = 0;
  private wasFullyLocked = false;

  // Attacker / strictly gated single-attacker "ON YOUR TAIL" state machine (Round 5 P1)
  private lastAttackerId: string | null = null;
  private lastAttackerAtSec = -999;
  private activeAttackerCount = 0;
  private nearestAttackerPos: THREE.Vector3 | null = null;
  private nearestAttackerId: string | null = null;
  private singleRearThreatQualified = false;
  private attackerWarningTimer = 0;
  private attackerWarningCooldown = 0;
  public attackerWarningCount = 0;
  private exhaustBlasterTipCooldown = 0;
  private towerRangeTipCooldown = 0;
  private readonly nodeLastHitSec = new Map<string, number>();
  private readonly nodeShieldPhaseTriggered = new Set<string>();
  private readonly nodeShieldRemaining = new Map<string, number>();
  private readonly nodeShieldTimer = new Map<string, number>();
  public siegeBeamPhase: SiegeBeamPhase = 'idle';
  public siegeBeamChargeRatio = 0;
  public siegeBeamCountdownSec = 42;
  private siegeBeamStatusReceived = false;
  private readonly rawDamageIndicators: InternalDamageIndicator[] = [];
  private readonly rawKillFloaters: InternalKillFloater[] = [];
  private nextFloaterId = 1;

  // Citadel dramatic detonation countdown
  private detonationActive = false;
  private detonationTimer = 0;
  private detonationShakeTimer = 0;
  private pendingOutcome: BattleOutcomeEvent | null = null;

  // Frame event accumulator
  private frameShake = 0;
  private frameBloom = 0;
  private frameRumbleWeak = 0;
  private frameRumbleStrong = 0;
  private frameRumbleMs = 0;

  // Reusable scratch objects
  private readonly tmpVecA = new THREE.Vector3();
  private readonly tmpVecB = new THREE.Vector3();
  private readonly tmpVecC = new THREE.Vector3();
  private readonly tmpVecD = new THREE.Vector3();
  private readonly tmpForward = new THREE.Vector3();
  private readonly tmpRight = new THREE.Vector3();
  private readonly tmpUp = new THREE.Vector3();
  private readonly tmpCamForward = new THREE.Vector3();
  private readonly tmpLeadPos = new THREE.Vector3();
  private readonly tmpBestLeadPos = new THREE.Vector3();
  private readonly tmpNdc = new THREE.Vector3();
  private readonly tmpRay = new THREE.Raycaster();
  private readonly tmpRay2d = new THREE.Vector2();
  private readonly tmpInvMat = new THREE.Matrix4();
  private readonly zeroVelocity = new THREE.Vector3(0, 0, 0);
  private readonly capitalPosScratch: THREE.Vector3[] = [];
  private readonly targetsScratch: TargetInfo[] = [];

  constructor(scene: THREE.Scene) {
    this.scene = scene;
    this.battleGroup.name = 'SpaceBattleArena';
    this.scene.add(this.battleGroup);
  }

  public getArenaRoot(): THREE.Group {
    return this.battleGroup;
  }

  public getCitadelWorldPosition(out: THREE.Vector3): THREE.Vector3 {
    if (this.citadel) {
      return this.citadel.root.getWorldPosition(out);
    }
    return out.set(0, 35, -980);
  }

  public isDetonating(): boolean {
    return this.detonationActive;
  }

  public getAttackerCount(): number {
    return this.activeAttackerCount;
  }

  public isAttackerWarningActive(): boolean {
    return this.attackerWarningTimer > 0 && this.playerAlive;
  }

  public forceLockTarget(targetId: string): void {
    this.lockedTargetId = targetId;
    this.manualLock = true;
    this.lockProgress = 1.0;
    this.wasFullyLocked = true;
  }

  /** QA helper (#88 #4): triggers a clean gated tail alert for deterministic first/repeat proof shots. */
  public triggerGatedTailAlertTest(flight: FlightController): {
    attackerWarning: boolean;
    attackerWarningCount: number;
  } {
    const fwd = flight.getForward(new THREE.Vector3());
    this.nearestAttackerPos = flight.position.clone().addScaledVector(fwd, -160);
    this.attackerWarningCooldown = 0;
    this.attackerWarningTimer = 2.5;
    this.attackerWarningCount += 1;
    return {
      attackerWarning: true,
      attackerWarningCount: this.attackerWarningCount,
    };
  }

  public getMissionTargets(
    flight: FlightController,
    camera: THREE.PerspectiveCamera
  ): Array<{
    id: string;
    name: string;
    kind: TargetInfo['kind'];
    pos: [number, number, number];
    hp: number;
    maxHp: number;
    shields: number;
    maxShields: number;
    invulnerable: boolean;
    destroyed: boolean;
    distance: number;
    screenX: number;
    screenY: number;
    inFront: boolean;
  }> {
    const out: Array<{
      id: string;
      name: string;
      kind: TargetInfo['kind'];
      pos: [number, number, number];
      hp: number;
      maxHp: number;
      shields: number;
      maxShields: number;
      invulnerable: boolean;
      destroyed: boolean;
      distance: number;
      screenX: number;
      screenY: number;
      inFront: boolean;
    }> = [];

    if (this.citadel) {
      for (const n of this.citadel.defenseNodes) {
        const proj = this.projectWorldPoint(n.worldPosition, camera);
        out.push({
          id: n.id,
          name: n.name,
          kind: 'citadel_node',
          pos: [
            Number(n.worldPosition.x.toFixed(1)),
            Number(n.worldPosition.y.toFixed(1)),
            Number(n.worldPosition.z.toFixed(1)),
          ],
          hp: Number(n.hp.toFixed(1)),
          maxHp: n.maxHp,
          shields: 0,
          maxShields: 0,
          invulnerable: Boolean(n.invulnerable),
          destroyed: n.destroyed,
          distance: Number(flight.position.distanceTo(n.worldPosition).toFixed(1)),
          screenX: Number(proj.screenX.toFixed(4)),
          screenY: Number(proj.screenY.toFixed(4)),
          inFront: proj.inFront,
        });
      }
      const ep = this.citadel.reactorCore;
      const epProj = this.projectWorldPoint(ep.worldPosition, camera);
      out.push({
        id: ep.id,
        name: ep.name,
        kind: 'citadel_core',
        pos: [
          Number(ep.worldPosition.x.toFixed(1)),
          Number(ep.worldPosition.y.toFixed(1)),
          Number(ep.worldPosition.z.toFixed(1)),
        ],
        hp: Number(ep.hp.toFixed(1)),
        maxHp: ep.maxHp,
        shields: 0,
        maxShields: 0,
        invulnerable: !this.citadel.coreExposed,
        destroyed: ep.destroyed,
        distance: Number(flight.position.distanceTo(ep.worldPosition).toFixed(1)),
        screenX: Number(epProj.screenX.toFixed(4)),
        screenY: Number(epProj.screenY.toFixed(4)),
        inFront: epProj.inFront,
      });
    }

    for (const cap of this.capitalShips) {
      const p = cap.root.getWorldPosition(new THREE.Vector3());
      const proj = this.projectWorldPoint(p, camera);
      out.push({
        id: cap.id,
        name: cap.name,
        kind: 'capital',
        pos: [Number(p.x.toFixed(1)), Number(p.y.toFixed(1)), Number(p.z.toFixed(1))],
        hp: Number(cap.hp.toFixed(1)),
        maxHp: cap.maxHp,
        shields: Number(cap.shields.toFixed(1)),
        maxShields: cap.maxShields,
        invulnerable: false,
        destroyed: cap.destroyed,
        distance: Number(flight.position.distanceTo(p).toFixed(1)),
        screenX: Number(proj.screenX.toFixed(4)),
        screenY: Number(proj.screenY.toFixed(4)),
        inFront: proj.inFront,
      });
    }

    return out;
  }

  /**
   * QA helper (#72 / #69 probe b): aligns player cleanly along the outward approach vector
   * facing the next living primary objective (Citadel Defense Tower -> Reactor Core on Light;
   * Aurora Carrier on Dark) and locks onto it so real weapons/torpedoes can test end-to-end loops.
   */
  public alignPlayerToObjective(
    flight: FlightController,
    dist = 185
  ): {
    id: string;
    name: string;
    kind: TargetInfo['kind'];
    distance: number;
  } | null {
    const spec = SHIP_CATALOG[this.shipId];
    let targetId = '';
    let targetName = '';
    let targetKind: TargetInfo['kind'] = 'citadel_node';
    const targetPos = new THREE.Vector3();
    const outwardDir = new THREE.Vector3(0, 0, 1);

    if (this.faction === 'light' && this.citadel && !this.citadel.destroyed) {
      const dsCenter = this.getCitadelWorldPosition(new THREE.Vector3());
      const nextNode = this.citadel.defenseNodes.find((n) => !n.destroyed);
      if (nextNode) {
        targetId = nextNode.id;
        targetName = nextNode.name;
        targetKind = 'citadel_node';
        targetPos.copy(nextNode.worldPosition);
        outwardDir.copy(targetPos).sub(dsCenter).normalize();
      } else if (this.citadel.coreExposed && !this.citadel.reactorCore.destroyed) {
        targetId = this.citadel.reactorCore.id;
        targetName = this.citadel.reactorCore.name;
        targetKind = 'citadel_core';
        targetPos.copy(this.citadel.reactorCore.worldPosition);
        outwardDir.copy(targetPos).sub(dsCenter).normalize();
      } else {
        return null;
      }
    } else {
      const nextCarrier = this.capitalShips.find(
        (c) => c.faction === 'light' && c.type === 'carrier' && !c.destroyed
      );
      if (!nextCarrier) return null;
      targetId = nextCarrier.id;
      targetName = nextCarrier.name;
      targetKind = 'capital';
      nextCarrier.root.getWorldPosition(targetPos);
      // Approach cleanly from front-starboard-above outside OBB
      outwardDir.set(0.35, 0.25, -0.9).normalize();
    }

    const safeDist = Math.max(targetKind === 'capital' ? 240 : 140, dist);
    const spawnPos = targetPos.clone().addScaledVector(outwardDir, safeDist);
    flight.reset(spawnPos, targetPos, spec);
    flight.throttle = 0.2;
    flight.speed = spec.minSpeed;

    this.lockedTargetId = targetId;
    this.manualLock = true;
    this.lockProgress = 1.0;
    this.wasFullyLocked = true;
    this.weaponHeat = 0;
    this.weaponOverheated = false;
    this.secondaryAmmo = Math.max(this.secondaryAmmo, 4);

    return {
      id: targetId,
      name: targetName,
      kind: targetKind,
      distance: Number(spawnPos.distanceTo(targetPos).toFixed(1)),
    };
  }

  /**
   * Round 6/9 QA helper: places player `dist` meters (default 40m) behind-quartering a live AI Shrike
   * fighter, matches speed/heading, and locks it so `ai-02-shrike-40m.png` genuinely shows ~40m!
   * Optional `lateralOffset` (+ = aim player right so target shifts LEFT onto side gauges) and
   * `verticalOffset` (+ = aim player up so target shifts DOWN) enable exact gauge-crossing captures (`play-11`).
   */
  public positionPlayerNearAiFighter(
    flight: FlightController,
    combat: CombatSystemApi,
    dist = 40,
    lateralOffset = 0,
    verticalOffset = 0
  ): { id: string; name: string; distance: number } | null {
    const fighters = combat.getFighters();
    const shrikeCandidates = fighters.filter(
      (f) => f.alive && !f.isPlayer && f.shipId === 'shrike'
    );
    const pool =
      shrikeCandidates.length > 0
        ? shrikeCandidates
        : fighters.filter((f) => f.alive && !f.isPlayer && f.faction === 'dark');
    const finalPool =
      pool.length > 0
        ? pool
        : fighters.filter((f) => f.alive && !f.isPlayer && f.faction !== this.faction);
    if (finalPool.length === 0) return null;

    // Round 11 P1: Score rear-3/4 chase camera azimuths across alive Shrikes so BOTH Shrike solar vanes
    // silhouette against pure dark starfield (zero background Frigate/Carrier/Dreadnought/Citadel clutter!),
    // while keeping strong key-light modeling and exact `dist` + `lateralOffset`/`verticalOffset` geometry.
    const sunDir = new THREE.Vector3(540, 440, 520).normalize();
    const dsPos = this.getCitadelWorldPosition(new THREE.Vector3());
    const dsRadius = (this.citadel?.radius ?? 420) + 180;
    const capObstacles: Array<{ center: THREE.Vector3; radius: number }> = [
      { center: dsPos, radius: dsRadius },
    ];
    for (const cap of this.capitalShips) {
      if (cap.destroyed) continue;
      capObstacles.push({
        center: cap.root.getWorldPosition(new THREE.Vector3()),
        radius: cap.boundingRadius + 150,
      });
    }

    const azimuthCandidates: Array<[number, number, number]> = [
      [-0.90, 0.36, 0.24],
      [-0.90, -0.36, 0.24],
      [-0.84, 0.46, 0.24],
      [-0.84, -0.46, 0.24],
      [-0.78, 0.56, 0.22],
      [-0.78, -0.56, 0.22],
      [-0.70, 0.66, 0.22],
      [-0.70, -0.66, 0.22],
      [-0.84, 0.42, -0.24],
      [-0.84, -0.42, -0.24],
      [-0.74, 0.56, -0.28],
      [-0.74, -0.56, -0.28],
      [-0.82, 0.38, 0.36],
      [-0.82, -0.38, 0.36],
    ];

    const targetDist = Math.max(18, dist);
    const tmpShrikeFwd = new THREE.Vector3();
    const tmpShrikeRight = new THREE.Vector3();
    const tmpShrikeUp = new THREE.Vector3();
    const tmpOffsetDir = new THREE.Vector3();
    const tmpSpawn = new THREE.Vector3();
    const tmpRay = new THREE.Vector3();
    const tmpToObs = new THREE.Vector3();

    let aiCraft = finalPool[0];
    let bestOffsetDir = new THREE.Vector3(0, 0, 1);
    let bestScore = -Infinity;

    for (const cand of finalPool) {
      tmpShrikeFwd.set(0, 0, -1).applyQuaternion(cand.quaternion).normalize();
      tmpShrikeRight.set(1, 0, 0).applyQuaternion(cand.quaternion).normalize();
      tmpShrikeUp.set(0, 1, 0).applyQuaternion(cand.quaternion).normalize();

      for (const [af, ar, au] of azimuthCandidates) {
        tmpOffsetDir
          .set(0, 0, 0)
          .addScaledVector(tmpShrikeFwd, af)
          .addScaledVector(tmpShrikeRight, ar)
          .addScaledVector(tmpShrikeUp, au)
          .normalize();
        // Avoid steep pitch so chase-cam horizon & play-11 lateral/vertical screen projection stay consistent
        if (Math.abs(tmpOffsetDir.y) > 0.48) continue;

        tmpSpawn.copy(cand.position).addScaledVector(tmpOffsetDir, targetDist);
        tmpRay.copy(tmpOffsetDir).negate();

        // Favor well-lit chase angles & classic rear-quarter framing
        let score = tmpOffsetDir.dot(sunDir) * 3.2 + (af <= -0.82 ? 0.6 : 0);

        for (const obs of capObstacles) {
          tmpToObs.copy(obs.center).sub(tmpSpawn);
          const proj = tmpToObs.dot(tmpRay);
          if (proj <= 0) continue;
          const perpDist = Math.sqrt(Math.max(0, tmpToObs.lengthSq() - proj * proj));
          const angularRadius = Math.atan2(obs.radius, Math.max(40, proj));
          const angularSep = Math.atan2(perpDist, Math.max(40, proj));
          const margin = angularSep - angularRadius;
          if (margin < 0.42) {
            score -= (0.42 - margin) * 90;
          }
        }

        // Also avoid another fighter sitting right behind the locked Shrike vanes
        for (const other of fighters) {
          if (!other.alive || other.isPlayer || other.id === cand.id) continue;
          tmpToObs.copy(other.position).sub(tmpSpawn);
          const proj = tmpToObs.dot(tmpRay);
          if (proj <= targetDist * 0.5 || proj > 460) continue;
          const perpDist = Math.sqrt(Math.max(0, tmpToObs.lengthSq() - proj * proj));
          const angularRadius = Math.atan2(other.boundingRadius + 42, Math.max(30, proj));
          const angularSep = Math.atan2(perpDist, Math.max(30, proj));
          const margin = angularSep - angularRadius;
          if (margin < 0.24) {
            score -= (0.24 - margin) * 35;
          }
        }

        if (score > bestScore) {
          bestScore = score;
          aiCraft = cand;
          bestOffsetDir.copy(tmpOffsetDir);
        }
      }
    }

    const spec = SHIP_CATALOG[this.shipId];
    const shrikeFwd = new THREE.Vector3(0, 0, -1).applyQuaternion(aiCraft.quaternion).normalize();
    const spawnPos = aiCraft.position.clone().addScaledVector(bestOffsetDir, targetDist);
    // Align Shrike flight speed & player cruise speed so relative closing rate is ~0 m/s (~40m held cleanly!)
    const cruiseShrikeSpeed = Math.max(44, spec.minSpeed / 0.9 + 4);
    aiCraft.speed = cruiseShrikeSpeed;
    aiCraft.velocity.copy(shrikeFwd).multiplyScalar(cruiseShrikeSpeed);

    const lookAtPos = aiCraft.position.clone();
    if (Math.abs(lateralOffset) > 0.001 || Math.abs(verticalOffset) > 0.001) {
      const toCraft = aiCraft.position.clone().sub(spawnPos).normalize();
      const baseRight = new THREE.Vector3().crossVectors(toCraft, new THREE.Vector3(0, 1, 0));
      if (baseRight.lengthSq() < 0.001) baseRight.set(1, 0, 0);
      else baseRight.normalize();
      const baseUp = new THREE.Vector3().crossVectors(baseRight, toCraft).normalize();
      lookAtPos.addScaledVector(baseRight, lateralOffset).addScaledVector(baseUp, verticalOffset);
    }

    flight.reset(spawnPos, lookAtPos, spec);
    const matchedPlayerSpeed = THREE.MathUtils.clamp(
      cruiseShrikeSpeed * 0.9,
      spec.minSpeed,
      spec.maxSpeed
    );
    flight.speed = matchedPlayerSpeed;
    flight.throttle = THREE.MathUtils.clamp(
      (matchedPlayerSpeed - spec.minSpeed) / Math.max(1, spec.maxSpeed - spec.minSpeed),
      0.05,
      0.85
    );
    flight.getForward(this.tmpForward);
    flight.velocity.copy(this.tmpForward).multiplyScalar(flight.speed);

    this.lockedTargetId = aiCraft.id;
    this.manualLock = true;
    this.lockProgress = 1.0;
    this.wasFullyLocked = true;

    return {
      id: aiCraft.id,
      name: aiCraft.name,
      distance: Number(flight.position.distanceTo(aiCraft.position).toFixed(1)),
    };
  }

  /**
   * Stages crisp real-physics showcase beats for 4:5 trailer capture without faking weapons/FX:
   * - `kestrel_dogfight`: Kestrel lined up ~44m behind a live Shrike with Citadel + Dreadnought looming above.
   * - `marlin_flyby`: Marlin sweeping past sunlit Dreadnought Basalt & Citadel with live dogfight.
   * - `stinger_rift`: Stinger surging toward a tight Aurora trio with Carrier Meridian ahead for Rift Mine drop.
   * - `seam_run`: Kestrel inside the seam (<420m) locked on exposed glowing Reactor Core.
   * - `citadel_detonation`: Triggers real brick Citadel detonation climax!
   */
  public positionPlayerForShowcase(
    preset: ShowcasePreset,
    flight: FlightController,
    combat: CombatSystemApi,
    sound: SoundController,
    opts?: ShowcaseOptions
  ): { targetId: string | null; distance: number | null } {
    const spec = SHIP_CATALOG[this.shipId];
    const fighters = combat.getFighters();

    // Suppress first-launch hint pill & refresh spawn grace/ammo for clean cinematic capture
    this.launchHintTimer = 0;
    this.spawnProtectionTimer = 6.0;
    this.weaponHeat = 0;
    this.weaponOverheated = false;
    this.secondaryAmmo = spec.secondaryAmmo;
    this.secondaryCooldown = 0;
    this.playerAgent.hp = spec.maxHull;
    this.playerAgent.shields = spec.maxShields;
    this.playerAlive = true;

    const placePlayer = (pos: THREE.Vector3, lookAt: THREE.Vector3, speedOverride?: number): void => {
      flight.reset(pos, lookAt, spec);
      const speed = THREE.MathUtils.clamp(
        speedOverride ?? (spec.minSpeed + (spec.maxSpeed - spec.minSpeed) * 0.62),
        spec.minSpeed,
        spec.maxSpeed
      );
      flight.speed = speed;
      flight.throttle = THREE.MathUtils.clamp(
        (speed - spec.minSpeed) / Math.max(1, spec.maxSpeed - spec.minSpeed),
        0.1,
        0.92
      );
      flight.getForward(this.tmpForward);
      flight.velocity.copy(this.tmpForward).multiplyScalar(flight.speed);
    };

    if (preset === 'kestrel_dogfight') {
      // Beat 1 Hook: Large hero Kestrel with Target #1 (52m Shrike) AND Target #2 (158m Talon
      // straight down the flight corridor) so the player scores TWO crisp brick explosions!
      const pPos = opts?.position
        ? new THREE.Vector3(...opts.position)
        : new THREE.Vector3(-125, 58, -58);
      const pLook = opts?.lookAt
        ? new THREE.Vector3(...opts.lookAt)
        : new THREE.Vector3(65, 112, -520);
      placePlayer(pPos, pLook, opts?.speed ?? 64);

      const fwd = flight.getForward(new THREE.Vector3());
      const right = new THREE.Vector3().crossVectors(fwd, new THREE.Vector3(0, 1, 0)).normalize();
      const up = new THREE.Vector3().crossVectors(right, fwd).normalize();

      const darkFighters = fighters.filter((f) => f.alive && !f.isPlayer && f.faction === 'dark');
      const heroTie1 =
        darkFighters.find((f) => f.shipId === 'shrike') ?? darkFighters[0] ?? null;
      // Target #2: Breaker / Shrike (cruises ~56-68 u/s instead of escaping at 103 u/s)
      // engaged on player at 80m down the corridor so boosting past Target #1 closes right to ~48-58m
      // at ~1.8-2.0s -> massive >= 180px brick shatter!
      const heroTie2 =
        darkFighters.find((f) => f !== heroTie1 && f.shipId === 'breaker') ??
        darkFighters.find((f) => f !== heroTie1 && f.shipId === 'shrike') ??
        darkFighters.find((f) => f !== heroTie1) ??
        null;

      let targetId: string | null = null;
      let distance: number | null = null;

      if (heroTie1) {
        // Target #1: 52m dead ahead, angled 22 deg right so both bold 3D solar wings gleam in key light
        heroTie1.position.copy(pPos).addScaledVector(fwd, 52).addScaledVector(up, 2.0);
        const shrikeHeading = fwd.clone().addScaledVector(right, 0.30).addScaledVector(up, 0.06).normalize();
        const shrikeLookMat = new THREE.Matrix4().lookAt(
          heroTie1.position,
          heroTie1.position.clone().add(shrikeHeading),
          new THREE.Vector3(0, 1, 0)
        );
        heroTie1.quaternion.setFromRotationMatrix(shrikeLookMat);
        heroTie1.speed = 54;
        heroTie1.velocity.copy(shrikeHeading).multiplyScalar(heroTie1.speed);
        heroTie1.shields = 0;
        heroTie1.hp = opts?.targetHp ?? 26;
        heroTie1.model?.root.position.copy(heroTie1.position);
        heroTie1.model?.root.quaternion.copy(heroTie1.quaternion);
        this.forceLockTarget(heroTie1.id);
        targetId = heroTie1.id;
        distance = Number(pPos.distanceTo(heroTie1.position).toFixed(1));
      }

      if (heroTie2) {
        heroTie2.position.copy(pPos).addScaledVector(fwd, 78).addScaledVector(right, 5).addScaledVector(up, 3.0);
        const tie2Heading = fwd.clone().addScaledVector(right, -0.06).normalize();
        const m2 = new THREE.Matrix4().lookAt(
          heroTie2.position,
          heroTie2.position.clone().add(tie2Heading),
          new THREE.Vector3(0, 1, 0)
        );
        heroTie2.quaternion.setFromRotationMatrix(m2);
        heroTie2.speed = 32;
        heroTie2.velocity.copy(tie2Heading).multiplyScalar(heroTie2.speed);
        heroTie2.shields = 0;
        heroTie2.hp = 54;
        heroTie2.targetId = 'player';
        heroTie2.model?.root.position.copy(heroTie2.position);
        heroTie2.model?.root.quaternion.copy(heroTie2.quaternion);
      }

      // Position 2 flanking enemy Shrikes cleanly in upper side space for kinetic dogfight depth
      let flankIdx = 0;
      for (const f of darkFighters) {
        if (f === heroTie1 || f === heroTie2) continue;
        if (flankIdx >= 2) break;
        const side = flankIdx === 0 ? -1 : 1;
        f.position
          .copy(pPos)
          .addScaledVector(fwd, 118 + flankIdx * 28)
          .addScaledVector(right, side * (48 + flankIdx * 12))
          .addScaledVector(up, 20 + flankIdx * 12);
        f.model?.root.position.copy(f.position);
        flankIdx++;
      }

      return { targetId, distance };
    }

    if (preset === 'marlin_flyby') {
      // Beat 3: Marlin sweeping slightly UPWARD past Dreadnought Basalt's towering sunlit
      // brick bridge superstructure & twin shield globes (-345, 167, -493) + full wedge hull toward
      // Aurora Carriers & Frigate (fills upper-mid frame richly, Citadel 100% BEHIND camera!) with
      // a close-range live Shrike/Bomber directly in the Marlin's quad-laser lane (~48-58m at ~2.0s -> >= 180px burst!).
      const pPos = opts?.position
        ? new THREE.Vector3(...opts.position)
        : new THREE.Vector3(-442, 120, -645);
      const pLook = opts?.lookAt
        ? new THREE.Vector3(...opts.lookAt)
        : new THREE.Vector3(-205, 126, 155);
      placePlayer(pPos, pLook, opts?.speed ?? 58);

      const fwd = flight.getForward(new THREE.Vector3());
      const right = new THREE.Vector3().crossVectors(fwd, new THREE.Vector3(0, 1, 0)).normalize();
      const up = new THREE.Vector3().crossVectors(right, fwd).normalize();

      const darkFighters = fighters.filter((f) => f.alive && !f.isPlayer && f.faction === 'dark');
      // Pick slower Breaker / Shrike starting slightly starboard (+24u right, 50m ahead) so as it
      // curves left toward the Aurora fleet it crosses DEAD CENTER in the Marlin's quad-laser lane at ~52-62m around t=1.9-2.2s!
      const leadTie =
        darkFighters.find((f) => f.shipId === 'breaker') ??
        darkFighters.find((f) => f.shipId === 'shrike') ??
        darkFighters[0] ??
        null;
      let targetId: string | null = null;
      let distance: number | null = null;
      if (leadTie) {
        leadTie.position
          .copy(pPos)
          .addScaledVector(fwd, 50)
          .addScaledVector(right, 24)
          .addScaledVector(up, 3.0);
        const shrikeHeading = fwd.clone().addScaledVector(right, -0.04).normalize();
        const m = new THREE.Matrix4().lookAt(
          leadTie.position,
          leadTie.position.clone().add(shrikeHeading),
          new THREE.Vector3(0, 1, 0)
        );
        leadTie.quaternion.setFromRotationMatrix(m);
        leadTie.speed = 38;
        leadTie.velocity.copy(shrikeHeading).multiplyScalar(leadTie.speed);
        leadTie.shields = 0;
        leadTie.hp = opts?.targetHp ?? 42;
        leadTie.targetId = null;
        leadTie.model?.root.position.copy(leadTie.position);
        leadTie.model?.root.quaternion.copy(leadTie.quaternion);
        this.forceLockTarget(leadTie.id);
        targetId = leadTie.id;
        distance = Number(pPos.distanceTo(leadTie.position).toFixed(1));
      }
      // Second crossing Shrike flanking past the Dreadnought bow for kinetic scale
      const wingTie = darkFighters.find((f) => f !== leadTie) ?? null;
      if (wingTie) {
        wingTie.position
          .copy(pPos)
          .addScaledVector(fwd, 138)
          .addScaledVector(right, 34)
          .addScaledVector(up, 18);
        wingTie.model?.root.position.copy(wingTie.position);
      }
      return { targetId, distance };
    }

    if (preset === 'stinger_rift') {
      // Beat 4: Stinger from lower heroic chase angle surging SOUTH-EAST toward Aurora Carrier Meridian +
      // Frigate Vigilance + 4 Aurora Kestrel/Anvil fighters (Citadel 100% BEHIND camera!)
      // so the Rift Mine launches & blooms cleanly ABOVE/AHEAD of Stinger's dorsal fin!
      const pPos = opts?.position
        ? new THREE.Vector3(...opts.position)
        : new THREE.Vector3(-34, 18, 12);
      const pLook = opts?.lookAt
        ? new THREE.Vector3(...opts.lookAt)
        : new THREE.Vector3(154, 62, 310);
      placePlayer(pPos, pLook, opts?.speed ?? 66);

      const fwd = flight.getForward(new THREE.Vector3());
      const right = new THREE.Vector3().crossVectors(fwd, new THREE.Vector3(0, 1, 0)).normalize();
      const up = new THREE.Vector3().crossVectors(right, fwd).normalize();

      const auroras = fighters.filter((f) => f.alive && !f.isPlayer && f.faction === 'light');
      const formation: Array<[number, number, number]> = [
        [104, 0, 14],
        [118, -22, 22],
        [116, 24, 10],
        [132, -8, 28],
      ];
      let targetId: string | null = null;
      let distance: number | null = null;

      for (let i = 0; i < Math.min(formation.length, auroras.length); i++) {
        const rf = auroras[i];
        const [df, dr, du] = formation[i];
        rf.position
          .copy(pPos)
          .addScaledVector(fwd, df)
          .addScaledVector(right, dr)
          .addScaledVector(up, du);
        const auroraDir = fwd.clone().multiplyScalar(0.84).addScaledVector(right, (i - 1.5) * 0.22).normalize();
        const m = new THREE.Matrix4().lookAt(
          rf.position,
          rf.position.clone().add(auroraDir),
          new THREE.Vector3(0, 1, 0)
        );
        rf.quaternion.setFromRotationMatrix(m);
        rf.speed = 44;
        rf.velocity.copy(auroraDir).multiplyScalar(rf.speed);
        rf.shields = 0;
        rf.hp = opts?.targetHp ?? 70;
        rf.model?.root.position.copy(rf.position);
        rf.model?.root.quaternion.copy(rf.quaternion);
        if (i === 0) {
          this.forceLockTarget(rf.id);
          targetId = rf.id;
          distance = Number(pPos.distanceTo(rf.position).toFixed(1));
        }
      }

      return { targetId, distance };
    }

    if (preset === 'seam_run') {
      // Beat 5: RUN DOWN THE +Z SEAM LANE toward the Reactor Core at the station's heart!
      // The glowing core sits dead ahead in center-frame (~220m), framed by the seam's ceiling,
      // floor and the pylon colonnades either side of the lane.
      this.exposeCitadelCore();
      const ds = this.citadel;
      if (!ds) return { targetId: null, distance: null };
      const ep = ds.reactorCore.worldPosition.clone();
      // Default 600 HP so a Hero Lance Torpedo slams into the glowing Reactor Core with a huge golden
      // `spawnTorpedoImpactBurst()` without prematurely cutting away to Beat 6 orbit!
      ds.reactorCore.hp = opts?.targetHp ?? 600;
      ds.reactorCore.invulnerable = false;
      ds.reactorCore.destroyed = false;

      // 220m out along the +Z lane (the one facing the Aurora fleet), level with the core, so the
      // straight run to the core stays inside the lane and clear of every pylon.
      const pPos = opts?.position
        ? new THREE.Vector3(...opts.position)
        : new THREE.Vector3(ep.x, ep.y + 3, ep.z + 220);
      const pLook = opts?.lookAt ? new THREE.Vector3(...opts.lookAt) : ep;
      placePlayer(pPos, pLook, opts?.speed ?? 42);
      this.forceLockTarget(ds.reactorCore.id);

      // Place 2 Shrikes in pursuit behind the player, one in the lane and one at the lane mouth
      const darkFighters = fighters.filter((f) => f.alive && !f.isPlayer && f.faction === 'dark');
      for (let i = 0; i < Math.min(2, darkFighters.length); i++) {
        darkFighters[i].position.set(
          ep.x + (i === 0 ? -14 : 16),
          ep.y + (i === 0 ? 8 : -8),
          ep.z + 285 + i * 50
        );
        darkFighters[i].model?.root.position.copy(darkFighters[i].position);
      }

      return {
        targetId: ds.reactorCore.id,
        distance: Number(pPos.distanceTo(ep).toFixed(1)),
      };
    }

    // `citadel_detonation`: when `opts?.detonate === false`, stage the intact solid Citadel
    // on smooth wide victory orbit so caller can fire `triggerCitadelDetonationNow()` right on cue!
    if (opts?.detonate !== false && this.citadel && !this.citadel.destroyed) {
      this.triggerCitadelDestruction(combat, sound, true);
    } else if (opts?.detonate === false && this.citadel) {
      this.exposeCitadelCore();
      this.citadel.root.visible = true;
    }
    return {
      targetId: this.citadel?.reactorCore.id ?? null,
      distance: this.citadel
        ? Number(flight.position.distanceTo(this.getCitadelWorldPosition(this.tmpVecA)).toFixed(1))
        : null,
    };
  }

  /**
   * Round 6 QA helper: applies real damage code paths to verify zero-heal HP floors directly.
   */
  public applyTestDamage(
    target: 'carrier' | 'tower' | 'port' | 'citadel_hull',
    hpBefore: number,
    damage: number,
    fromPlayer: boolean,
    combat: CombatSystemApi,
    sound: SoundController
  ): { before: number; after: number; healed: boolean } | null {
    if (target === 'carrier') {
      const mc = this.capitalShips.find(
        (c) => c.faction === 'light' && c.type === 'carrier' && !c.destroyed
      );
      if (!mc) return null;
      mc.shields = 0;
      mc.hp = hpBefore;
      const before = mc.hp;
      const pos = mc.root.getWorldPosition(new THREE.Vector3());
      this.applyCapitalDamage(mc.id, null, damage, pos, fromPlayer, 'cannon', combat, sound);
      const after = mc.hp;
      return { before, after, healed: after > before };
    }

    const ds = this.citadel;
    if (!ds || ds.destroyed) return null;

    if (target === 'tower') {
      const node = ds.defenseNodes.find((n) => !n.destroyed);
      if (!node) return null;
      this.nodeShieldRemaining.delete(node.id);
      this.nodeShieldTimer.delete(node.id);
      node.hp = hpBefore;
      const before = node.hp;
      this.applyCitadelDamage(
        node.id,
        damage,
        node.worldPosition.clone(),
        fromPlayer,
        'laser',
        combat,
        sound
      );
      const after = node.hp;
      return { before, after, healed: after > before };
    }

    if (target === 'port') {
      const wasExposed = ds.coreExposed;
      if (!wasExposed) {
        ds.coreExposed = true;
        ds.reactorCore.invulnerable = false;
      }
      ds.reactorCore.hp = hpBefore;
      const before = ds.reactorCore.hp;
      this.applyCitadelDamage(
        ds.reactorCore.id,
        damage,
        ds.reactorCore.worldPosition.clone(),
        fromPlayer,
        'lance_torpedo',
        combat,
        sound
      );
      const after = ds.reactorCore.hp;
      if (!wasExposed) {
        ds.coreExposed = false;
        ds.reactorCore.invulnerable = true;
      }
      return { before, after, healed: after > before };
    }

    // citadel_hull: test defense tower destruction while ds.hp is already below 35% floor (e.g. 1000 HP)
    const node = ds.defenseNodes.find((n) => !n.destroyed);
    if (!node) return null;
    ds.hp = hpBefore;
    const before = ds.hp;
    node.hp = 10;
    this.applyCitadelDamage(
      node.id,
      damage,
      node.worldPosition.clone(),
      fromPlayer,
      'lance_torpedo',
      combat,
      sound
    );
    const after = ds.hp;
    return { before, after, healed: after > before };
  }

  /**
   * Round 6 QA helper: non-destructively verifies all 4 HP-floor no-heal invariants through the
   * real damage functions and restores entity HPs cleanly afterward.
   */
  public testNoHealFloors(
    combat: CombatSystemApi,
    sound: SoundController
  ): {
    carrierBefore: number;
    carrierAfter: number;
    towerBefore: number;
    towerAfter: number;
    portBefore: number;
    portAfter: number;
    dsHullBefore: number;
    dsHullAfter: number;
    passed: boolean;
  } {
    const savedFaction = this.faction;
    const mc = this.capitalShips.find((c) => c.faction === 'light' && c.type === 'carrier');
    const ds = this.citadel;
    const node = ds?.defenseNodes[0] ?? null;

    let carrierBefore = 100;
    let carrierAfter = 100;
    let towerBefore = 50;
    let towerAfter = 50;
    let portBefore = 105;
    let portAfter = 105;
    let dsHullBefore = 1000;
    let dsHullAfter = 1000;

    // 1) Carrier @ 100 HP (below 15% Dark floor = 570) hit by AI heavy cannon on Obsidian Armada
    if (mc) {
      const sHp = mc.hp;
      const sSh = mc.shields;
      const sDest = mc.destroyed;
      const sVis = mc.root.visible;
      this.faction = 'dark';
      mc.destroyed = false;
      mc.shields = 0;
      mc.hp = 100;
      carrierBefore = mc.hp;
      this.applyCapitalDamage(
        mc.id,
        null,
        80,
        mc.root.getWorldPosition(new THREE.Vector3()),
        false,
        'cannon',
        combat,
        sound
      );
      carrierAfter = mc.hp;
      mc.hp = sHp;
      mc.shields = sSh;
      mc.destroyed = sDest;
      mc.root.visible = sVis;
    }

    if (ds && node) {
      const sDsHp = ds.hp;
      const sDsDest = ds.destroyed;
      const sCoreExp = ds.coreExposed;
      const sPortHp = ds.reactorCore.hp;
      const sPortDest = ds.reactorCore.destroyed;
      const sPortInv = ds.reactorCore.invulnerable;
      const sNodeHp = node.hp;
      const sNodeDest = node.destroyed;
      const sNodeVis = node.mesh.visible;

      // 2) Defense Tower @ 50 HP (below 15% Light floor = 300) hit by AI laser on Aurora Fleet
      this.faction = 'light';
      ds.destroyed = false;
      node.destroyed = false;
      node.hp = 50;
      towerBefore = node.hp;
      this.applyCitadelDamage(
        node.id,
        40,
        node.worldPosition.clone(),
        false,
        'laser',
        combat,
        sound
      );
      towerAfter = node.hp;

      // 3) Reactor Core @ 105 HP (below 15% Light floor = 270) hit by AI torpedo on Aurora Fleet
      ds.coreExposed = true;
      ds.reactorCore.invulnerable = false;
      ds.reactorCore.destroyed = false;
      ds.reactorCore.hp = 105;
      portBefore = ds.reactorCore.hp;
      this.applyCitadelDamage(
        ds.reactorCore.id,
        60,
        ds.reactorCore.worldPosition.clone(),
        false,
        'lance_torpedo',
        combat,
        sound
      );
      portAfter = ds.reactorCore.hp;

      // 4) Dark Citadel hull @ 1000 HP (below 35% floor = 1890) when defense tower dies
      this.faction = 'dark';
      ds.hp = 1000;
      dsHullBefore = ds.hp;
      node.destroyed = false;
      node.hp = 10;
      this.applyCitadelDamage(
        node.id,
        100,
        node.worldPosition.clone(),
        false,
        'lance_torpedo',
        combat,
        sound
      );
      dsHullAfter = ds.hp;

      // Restore original arena state cleanly
      ds.hp = sDsHp;
      ds.destroyed = sDsDest;
      if (ds.coreExposed !== sCoreExp) {
        ds.setCoreExposed(sCoreExp);
      }
      ds.reactorCore.hp = sPortHp;
      ds.reactorCore.destroyed = sPortDest;
      ds.reactorCore.invulnerable = sPortInv;
      node.hp = sNodeHp;
      node.destroyed = sNodeDest;
      node.mesh.visible = sNodeVis;
    }

    this.faction = savedFaction;

    const passed =
      carrierAfter <= carrierBefore &&
      towerAfter <= towerBefore &&
      portAfter <= portBefore &&
      dsHullAfter <= dsHullBefore;

    return {
      carrierBefore,
      carrierAfter,
      towerBefore,
      towerAfter,
      portBefore,
      portAfter,
      dsHullBefore,
      dsHullAfter,
      passed,
    };
  }

  public getSpawnProtectionRatio(): number {
    return THREE.MathUtils.clamp(this.spawnProtectionTimer / 5.0, 0, 1);
  }

  /**
   * E5: Enforces >= minClearance (default 95u) from EVERY capital ship OBB so the player
   * NEVER spawns clipping or crowding near Frigate / Carrier / Dreadnought hulls or engines.
   */
  private ensureSpawnClearance(pos: THREE.Vector3, minClearance = 95): THREE.Vector3 {
    for (let pass = 0; pass < 3; pass++) {
      for (let i = 0; i < this.capitalShips.length; i++) {
        const cap = this.capitalShips[i];
        if (cap.destroyed) continue;
        cap.root.updateMatrixWorld();
        this.tmpInvMat.copy(cap.root.matrixWorld).invert();
        const local = this.tmpVecA.copy(pos).applyMatrix4(this.tmpInvMat);
        const hx = cap.halfExtents.x;
        const hy = cap.halfExtents.y;
        const hz = cap.halfExtents.z;

        const clamped = this.tmpVecB.set(
          THREE.MathUtils.clamp(local.x, -hx, hx),
          THREE.MathUtils.clamp(local.y, -hy, hy),
          THREE.MathUtils.clamp(local.z, -hz, hz)
        );
        const diff = this.tmpVecC.copy(local).sub(clamped);
        const dist = diff.length();

        if (dist < minClearance) {
          if (dist > 0.001) {
            diff.divideScalar(dist);
          } else {
            diff.set(0, 1, 0);
          }
          clamped.addScaledVector(diff, minClearance + 10);
          pos.copy(clamped).applyMatrix4(cap.root.matrixWorld);
        }
      }
    }
    return pos;
  }

  public createCombatCallbacks(
    getCombat: () => CombatSystemApi,
    sound: SoundController
  ): CombatCallbacks {
    return {
      onDamagePlayer: (damage, hitPoint, weaponType, attackerOrigin, attackerId) => {
        this.applyPlayerDamage(
          damage,
          hitPoint,
          weaponType,
          getCombat(),
          sound,
          attackerOrigin,
          attackerId
        );
      },
      onDamageCapital: (shipId, subsystemId, damage, hitPoint, fromPlayer, weaponType) => {
        this.applyCapitalDamage(
          shipId,
          subsystemId,
          damage,
          hitPoint,
          fromPlayer,
          weaponType,
          getCombat(),
          sound
        );
      },
      onDamageCitadel: (subsystemId, damage, hitPoint, fromPlayer, weaponType, shotOrigin) => {
        this.applyCitadelDamage(
          subsystemId,
          damage,
          hitPoint,
          fromPlayer,
          weaponType,
          getCombat(),
          sound,
          shotOrigin
        );
      },
      onFighterDestroyed: (fighter, byPlayer) => {
        if (byPlayer) {
          const pts = fighter.role === 'bomber' ? 200 : 125;
          this.stats.kills += 1;
          this.stats.score += pts;
          this.killMarkerFlash = 1.0;
          this.hitMarkerFlash = 1.0;
          sound.playHitTick?.(true);
          this.addRumble(0.24, 0.36, 110);
          this.spawnKillFloater(`+${pts}`, fighter.position);
          this.pushFeed(`Destroyed ${fighter.name} (+${pts})`, 'kill');
        }
      },
      onPlayerHitConfirm: (killed) => {
        this.stats.shotsHit += 1;
        this.hitMarkerFlash = 1.0;
        sound.playHitTick?.(killed);
        if (killed) {
          this.killMarkerFlash = 1.0;
        }
      },
      onTargetShieldBreak: () => {
        sound.playShieldBreak?.();
      },
      onAttackerStatus: (
        count,
        nearestPos,
        nearestId,
        firedRecently,
        dist,
        inRearCone
      ) => {
        this.activeAttackerCount = count;
        this.nearestAttackerPos = nearestPos ? nearestPos.clone() : null;
        this.nearestAttackerId = nearestId;
        // Single-attacker simultaneous qualification reported directly by SquadronAI:
        // ONE fighter is <= 300m, inside 30 deg half-angle (60 deg total) rear cone, AND fired <= 1.5s ago
        this.singleRearThreatQualified = Boolean(
          firedRecently && inRearCone && typeof dist === 'number' && dist <= 300
        );
      },
      onFeedMessage: (text, tone) => {
        this.pushFeed(text, tone);
      },
      onSiegeBeamFire: () => {
        this.frameShake = Math.max(this.frameShake, 0.25);
        this.frameBloom = Math.max(this.frameBloom, 0.32);
        this.addRumble(0.4, 0.65, 320);
        this.pushFeed('Citadel siege beam fired!', 'warning');
        if (!this.siegeBeamStatusReceived) {
          this.siegeBeamPhase = 'firing';
          this.siegeBeamChargeRatio = 1;
          this.siegeBeamCountdownSec = 2.7;
        }
      },
      onSiegeBeamStatus: (phase, chargeRatio, countdownSec) => {
        this.siegeBeamStatusReceived = true;
        this.siegeBeamPhase = phase;
        this.siegeBeamChargeRatio = THREE.MathUtils.clamp(chargeRatio, 0, 1);
        this.siegeBeamCountdownSec = Math.max(0, countdownSec);
      },
    };
  }

  public startBattle(
    faction: Faction,
    shipId: ShipId,
    playerModel: ShipModelHandle,
    flight: FlightController,
    combat: CombatSystemApi,
    sound: SoundController
  ): void {
    this.clearArena();

    this.faction = faction;
    this.shipId = shipId;
    this.waveNumber = 1;
    this.collision.reset();

    const spec = SHIP_CATALOG[shipId];

    this.stats = {
      score: 0,
      kills: 0,
      subsystemsDestroyed: 0,
      capitalShipsDestroyed: 0,
      shotsFired: 0,
      shotsHit: 0,
      deaths: 0,
      elapsedSeconds: 0,
    };
    this.feed = [];
    this.rawDamageIndicators.length = 0;
    this.rawKillFloaters.length = 0;

    this.playerAlive = true;
    this.respawnTimer = 0;
    this.spawnProtectionTimer = 5.0;
    // Show hint chip ONLY on the player's very first launch (#52 #9)
    if (!this.hasShownLaunchHint) {
      this.hasShownLaunchHint = true;
      this.launchHintTimer = 4.0;
    } else {
      this.launchHintTimer = 0;
    }
    this.gamepadFrictionEngaged = false;
    this.weaponHeat = 0;
    this.weaponOverheated = false;
    this.secondaryAmmo = spec.secondaryAmmo;
    this.secondaryMaxAmmo = spec.secondaryAmmo;
    this.secondaryCooldown = 0;
    this.primaryFireTimer = 0;
    this.shieldRegenDelayTimer = 0;
    this.ammoResupplyTimer = 0;
    this.waveReinforceTimer = 45;
    this.damageFlash = 0;
    this.shieldHitFlash = 0;
    this.hitMarkerFlash = 0;
    this.killMarkerFlash = 0;
    this.lockedTargetId = null;
    this.manualLock = false;
    this.autoTargetOutsideTime = 0;
    this.autoTargetReevalTimer = 0;
    this.lockProgress = 0;
    this.wasFullyLocked = false;
    this.lastAttackerId = null;
    this.lastAttackerAtSec = -999;
    this.activeAttackerCount = 0;
    this.nearestAttackerPos = null;
    this.nearestAttackerId = null;
    this.singleRearThreatQualified = false;
    this.attackerWarningTimer = 0;
    this.attackerWarningCooldown = 0;
    this.attackerWarningCount = 0;
    this.exhaustBlasterTipCooldown = 0;
    this.towerRangeTipCooldown = 0;
    this.nodeLastHitSec.clear();
    this.nodeShieldPhaseTriggered.clear();
    this.nodeShieldRemaining.clear();
    this.nodeShieldTimer.clear();
    this.siegeBeamPhase = 'idle';
    this.siegeBeamChargeRatio = 0;
    this.siegeBeamCountdownSec = 42;
    this.siegeBeamStatusReceived = false;
    this.detonationActive = false;
    this.detonationTimer = 0;
    this.detonationShakeTimer = 0;
    this.pendingOutcome = null;

    // 1. Build Colossal brick Citadel & tune mission pacing per faction (Round 6 P0)
    const citadel = buildCitadel(420);
    citadel.root.position.set(0, 35, -980);
    citadel.root.updateMatrixWorld(true);
    if (faction === 'light') {
      // Aurora Fleet authentic ~2.5-3.5 min arc: 2000-HP Defense Towers (w/ 50% shield surge + >520m falloff)
      // + 1800-HP Reactor Core requiring close seam approach (<=420m, |y-dsY|<110) + torpedoes!
      for (const node of citadel.defenseNodes) {
        node.maxHp = 2000;
        node.hp = 2000;
      }
      citadel.reactorCore.maxHp = 1800;
      citadel.reactorCore.hp = 1800;
      citadel.maxHp = 6000;
      citadel.hp = 6000;
    } else {
      // Obsidian Armada urgency (Round 10 P1): +20% Citadel durability so idle Dark reliably loses in
      // a fair ~105-130s window (never dipping down to 80s) while giving active players fair margin!
      for (const node of citadel.defenseNodes) {
        node.maxHp = 1250;
        node.hp = 1250;
      }
      citadel.reactorCore.maxHp = 1850;
      citadel.reactorCore.hp = 1850;
      citadel.maxHp = 6600;
      citadel.hp = 6600;
    }
    this.battleGroup.add(citadel.root);
    this.citadel = citadel;

    // 2. Build Obsidian Dreadnoughts flanking the Citadel
    const dread1 = buildCapitalShip('dreadnought', 'dread_basalt', 'Dreadnought Basalt');
    dread1.root.position.set(-325, 95, -405);
    dread1.root.rotation.set(0.04, Math.PI - 0.22, -0.04);
    dread1.root.updateMatrixWorld(true);

    const dread2 = buildCapitalShip('dreadnought', 'dread_cinder', 'Dreadnought Cinder');
    dread2.root.position.set(340, -45, -430);
    dread2.root.rotation.set(-0.03, Math.PI + 0.24, 0.05);
    dread2.root.updateMatrixWorld(true);

    const dread3 = buildCapitalShip('dreadnought', 'dread_onyx', 'Dreadnought Onyx');
    dread3.root.position.set(20, 235, -515);
    dread3.root.rotation.set(0.08, Math.PI + 0.04, 0);
    dread3.root.updateMatrixWorld(true);

    // 3. Build Advancing Aurora Fleet (2 Carriers + 2 Frigates)
    const mc1 = buildCapitalShip('carrier', 'carrier_dawnbreaker', 'Carrier Dawnbreaker');
    mc1.root.position.set(-225, -20, 315);
    mc1.root.rotation.set(0.02, -0.16, 0.03);
    mc1.root.updateMatrixWorld(true);

    const mc2 = buildCapitalShip('carrier', 'carrier_meridian', 'Carrier Meridian');
    mc2.root.position.set(250, 65, 340);
    mc2.root.rotation.set(-0.02, 0.18, -0.03);
    mc2.root.updateMatrixWorld(true);

    const neb1 = buildCapitalShip('frigate', 'neb_redemption', 'Frigate Redemption');
    neb1.root.position.set(-75, -110, 175);
    neb1.root.rotation.set(0.04, -0.08, 0.02);
    neb1.root.updateMatrixWorld(true);

    const neb2 = buildCapitalShip('frigate', 'neb_vigilance', 'Frigate Vigilance');
    neb2.root.position.set(155, -80, 205);
    neb2.root.rotation.set(-0.02, 0.12, -0.02);
    neb2.root.updateMatrixWorld(true);

    this.capitalShips = [dread1, dread2, dread3, mc1, mc2, neb1, neb2];
    for (const cap of this.capitalShips) {
      this.battleGroup.add(cap.root);
    }

    this.syncSubsystemWorldPositions();

    // 4. Safe majestic overwatch spawns with guaranteed >= 95u clearance from every capital OBB (E5)
    // Dark spawn heads toward the central dogfight anchor (not straight into Carrier turret range — B2)
    const rawSpawnPos =
      faction === 'light'
        ? new THREE.Vector3(0, 96, 615)
        : new THREE.Vector3(15, 112, -610);
    const spawnPos = this.ensureSpawnClearance(rawSpawnPos, 95);

    const lookTarget =
      faction === 'light'
        ? new THREE.Vector3(0, 35, -980)
        : new THREE.Vector3(0, 55, -120);

    flight.reset(spawnPos, lookTarget, spec);

    this.playerAgent = {
      id: 'player',
      name: spec.name,
      shipId,
      faction,
      role: spec.aiRole,
      isPlayer: true,
      alive: true,
      position: flight.position,
      velocity: flight.velocity,
      quaternion: flight.quaternion,
      speed: flight.speed,
      hp: spec.maxHull,
      maxHp: spec.maxHull,
      shields: spec.maxShields,
      maxShields: spec.maxShields,
      boundingRadius: Math.max(4.5, playerModel.boundingRadius * 0.85),
      brickColors: playerModel.brickColors,
      model: playerModel,
      targetId: null,
    };

    combat.initBattle(faction, this.capitalShips, citadel);
    combat.triggerWarpFlash(0.6);
    sound.playWarp();

    if (faction === 'light') {
      this.pushFeed('Destroy the 4 Citadel defense towers to expose the core.', 'aurora');
    } else {
      this.pushFeed('Intercept Aurora bombers and destroy the Aurora flagships.', 'obsidian');
    }
  }

  public clearArena(): void {
    for (const cap of this.capitalShips) {
      this.battleGroup.remove(cap.root);
      cap.dispose?.();
    }
    this.capitalShips = [];

    if (this.citadel) {
      this.battleGroup.remove(this.citadel.root);
      this.citadel.dispose?.();
      this.citadel = null;
    }
  }

  public pushFeed(text: string, tone: FeedTone): void {
    this.feed.unshift({
      id: this.nextFeedId++,
      text,
      tone,
      timestamp: performance.now(),
    });
    if (this.feed.length > 2) {
      this.feed.length = 2;
    }
  }

  private spawnKillFloater(text: string, worldPos: THREE.Vector3): void {
    this.rawKillFloaters.push({
      id: this.nextFloaterId++,
      text,
      worldPos: worldPos.clone(),
      age: 0,
      duration: 1.0,
    });
    if (this.rawKillFloaters.length > 4) {
      this.rawKillFloaters.shift();
    }
  }

  private addRumble(weak: number, strong: number, ms: number): void {
    this.frameRumbleWeak = Math.max(this.frameRumbleWeak, weak);
    this.frameRumbleStrong = Math.max(this.frameRumbleStrong, strong);
    this.frameRumbleMs = Math.max(this.frameRumbleMs, ms);
  }

  private syncSubsystemWorldPositions(): void {
    for (let i = 0; i < this.capitalShips.length; i++) {
      const cap = this.capitalShips[i];
      if (cap.destroyed) continue;
      cap.root.updateMatrixWorld();
      for (let j = 0; j < cap.subsystems.length; j++) {
        const sub = cap.subsystems[j];
        sub.worldPosition.copy(sub.localPosition).applyMatrix4(cap.root.matrixWorld);
      }
    }
    if (this.citadel && !this.citadel.destroyed) {
      this.citadel.root.updateMatrixWorld();
      const mat = this.citadel.root.matrixWorld;
      for (const n of this.citadel.defenseNodes) {
        n.worldPosition.copy(n.localPosition).applyMatrix4(mat);
      }
      this.citadel.reactorCore.worldPosition
        .copy(this.citadel.reactorCore.localPosition)
        .applyMatrix4(mat);
      for (const t of this.citadel.turretSubsystems) {
        t.worldPosition.copy(t.localPosition).applyMatrix4(mat);
      }
    }
  }

  public update(
    dt: number,
    elapsedTime: number,
    input: FlightInputState,
    flight: FlightController,
    camera: THREE.PerspectiveCamera,
    playerModel: ShipModelHandle,
    combat: CombatSystemApi,
    sound: SoundController,
    invertY: boolean
  ): BattleFrameEvents {
    this.frameShake = 0;
    this.frameBloom = 0;
    this.frameRumbleWeak = 0;
    this.frameRumbleStrong = 0;
    this.frameRumbleMs = 0;

    this.stats.elapsedSeconds += dt;

    if (this.spawnProtectionTimer > 0) {
      this.spawnProtectionTimer = Math.max(0, this.spawnProtectionTimer - dt);
    }
    if (this.launchHintTimer > 0) {
      this.launchHintTimer = Math.max(0, this.launchHintTimer - dt);
    }

    this.damageFlash = Math.max(0, this.damageFlash - dt * 2.4);
    this.shieldHitFlash = Math.max(0, this.shieldHitFlash - dt * 2.6);
    this.hitMarkerFlash = Math.max(0, this.hitMarkerFlash - dt * 4.2);
    this.killMarkerFlash = Math.max(0, this.killMarkerFlash - dt * 2.2);
    if (this.outOfBoundsNoticeCooldown > 0) {
      this.outOfBoundsNoticeCooldown = Math.max(0, this.outOfBoundsNoticeCooldown - dt);
    }
    if (this.exhaustBlasterTipCooldown > 0) {
      this.exhaustBlasterTipCooldown = Math.max(0, this.exhaustBlasterTipCooldown - dt);
    }
    if (this.towerRangeTipCooldown > 0) {
      this.towerRangeTipCooldown = Math.max(0, this.towerRangeTipCooldown - dt);
    }

    // Fallback siegeBeam countdown ticker if CitadelWeapon hasn't reported live status yet
    if (!this.siegeBeamStatusReceived && this.citadel && !this.citadel.destroyed) {
      this.siegeBeamCountdownSec = Math.max(0, this.siegeBeamCountdownSec - dt);
      if (this.siegeBeamPhase === 'firing' && this.siegeBeamCountdownSec <= 0) {
        this.siegeBeamPhase = 'idle';
        this.siegeBeamChargeRatio = 0;
        this.siegeBeamCountdownSec = 42;
      }
    }

    // Tick Aurora Fleet Defense Tower 50%-HP emergency shield barriers & conservative untouched regen
    if (this.faction === 'light' && this.citadel && !this.citadel.destroyed) {
      for (const node of this.citadel.defenseNodes) {
        if (node.destroyed) {
          this.nodeShieldRemaining.delete(node.id);
          this.nodeShieldTimer.delete(node.id);
          continue;
        }
        const tRem = this.nodeShieldTimer.get(node.id) ?? 0;
        if (tRem > 0) {
          const nextT = tRem - dt;
          if (nextT <= 0) {
            this.nodeShieldTimer.delete(node.id);
            this.nodeShieldRemaining.delete(node.id);
          } else {
            this.nodeShieldTimer.set(node.id, nextT);
          }
        }
        if (node.hp < node.maxHp && node.hp > node.maxHp * 0.25) {
          const lastHit = this.nodeLastHitSec.get(node.id) ?? -999;
          if (this.stats.elapsedSeconds > 15 && this.stats.elapsedSeconds - lastHit >= 12.0) {
            node.hp = Math.min(node.maxHp, node.hp + 20 * dt);
          }
        }
      }
    }

    for (let i = this.rawDamageIndicators.length - 1; i >= 0; i--) {
      this.rawDamageIndicators[i].intensity -= dt * 0.95;
      if (this.rawDamageIndicators[i].intensity <= 0) {
        this.rawDamageIndicators.splice(i, 1);
      }
    }
    for (let i = this.rawKillFloaters.length - 1; i >= 0; i--) {
      this.rawKillFloaters[i].age += dt;
      if (this.rawKillFloaters[i].age >= this.rawKillFloaters[i].duration) {
        this.rawKillFloaters.splice(i, 1);
      }
    }

    const nowMs = performance.now();
    while (this.feed.length > 0 && nowMs - this.feed[this.feed.length - 1].timestamp > 4000) {
      this.feed.pop();
    }

    for (const cap of this.capitalShips) {
      if (!cap.destroyed) {
        cap.updateAnimation?.(dt, elapsedTime);
      }
    }
    if (this.citadel && !this.citadel.destroyed) {
      this.citadel.updateAnimation?.(dt, elapsedTime);
    }
    this.syncSubsystemWorldPositions();

    if (this.detonationActive) {
      this.detonationTimer -= dt;
      if (this.detonationShakeTimer > 0) {
        this.detonationShakeTimer = Math.max(0, this.detonationShakeTimer - dt);
        this.frameShake = Math.max(this.frameShake, 0.6);
      }
      if (this.detonationTimer <= 0 && this.pendingOutcome) {
        const outcome = this.pendingOutcome;
        this.pendingOutcome = null;
        this.detonationActive = false;
        return {
          cameraShake: this.frameShake,
          bloomPulse: this.frameBloom,
          rumbleWeak: this.frameRumbleWeak,
          rumbleStrong: this.frameRumbleStrong,
          rumbleMs: this.frameRumbleMs,
          outcome,
        };
      }
    }

    const spec = SHIP_CATALOG[this.shipId];

    this.waveReinforceTimer -= dt;
    if (this.waveReinforceTimer <= 0 && !this.detonationActive) {
      this.waveNumber += 1;
      this.waveReinforceTimer = 45;
      combat.spawnWaveReinforcements(this.waveNumber, this.faction);
      this.pushFeed(
        this.faction === 'light'
          ? `Wave ${this.waveNumber}: Reinforcements entering the sector.`
          : `Wave ${this.waveNumber}: Incoming Aurora bomber wing detected.`,
        'info'
      );
    }

    this.refreshAttackerStatusFromFighters(dt, flight, combat);

    if (!this.playerAlive) {
      this.respawnTimer -= dt;
      this.gamepadFrictionEngaged = false;
      playerModel.root.visible = false;
      if (this.respawnTimer <= 0 && !this.detonationActive) {
        this.respawnPlayer(flight, playerModel, sound);
      }
    } else {
      playerModel.root.visible = true;

      const gamepadAssist = this.computeGamepadAimAssist(flight, combat, spec);
      this.gamepadFrictionEngaged = input.usingGamepad && gamepadAssist.engaged;

      const { boostStarted, outOfBoundsWarning } = flight.update(
        dt,
        input,
        spec,
        invertY,
        input.usingGamepad ? gamepadAssist : undefined
      );
      if (boostStarted) {
        sound.playBoost();
        this.frameBloom = Math.max(this.frameBloom, 0.12);
        this.addRumble(0.22, 0.3, 140);
      }
      if (outOfBoundsWarning && this.outOfBoundsNoticeCooldown <= 0) {
        this.outOfBoundsNoticeCooldown = 5.0;
        this.pushFeed('Returning to battle sector.', 'warning');
      }

      const impact = this.collision.resolvePlayerCollisions(
        dt,
        flight,
        this.playerAgent.boundingRadius,
        this.capitalShips,
        this.citadel,
        combat.getFighters()
      );
      if (impact.collided) {
        this.applyPlayerDamage(impact.damage, impact.point, 'laser', combat, sound, impact.point);
      }

      this.playerAgent.speed = flight.speed;
      this.playerAgent.alive = this.playerAlive;
      this.playerAgent.targetId = this.lockedTargetId;

      playerModel.root.position.copy(flight.position);
      playerModel.root.quaternion.copy(flight.quaternion);
      playerModel.root.rotateZ(flight.visualBank);
      playerModel.updateAnimation?.(dt, elapsedTime, {
        throttle: flight.throttle,
        boosting: flight.boosting,
        combatMode: true,
        bankAngle: flight.visualBank,
      });

      const targetEngineEmissive = flight.boosting ? 2.1 : 1.1 + flight.throttle * 0.55;
      for (let i = 0; i < playerModel.engineMeshes.length; i++) {
        const mat = playerModel.engineMeshes[i].material;
        if (mat && 'emissiveIntensity' in mat) {
          (mat as THREE.MeshStandardMaterial).emissiveIntensity = targetEngineEmissive;
        }
      }

      if (this.shieldRegenDelayTimer > 0) {
        this.shieldRegenDelayTimer = Math.max(0, this.shieldRegenDelayTimer - dt);
      } else if (this.playerAgent.shields < this.playerAgent.maxShields) {
        this.playerAgent.shields = Math.min(
          this.playerAgent.maxShields,
          this.playerAgent.shields + spec.shieldRegenRate * dt
        );
      }

      this.primaryFireTimer = Math.max(0, this.primaryFireTimer - dt);
      this.secondaryCooldown = Math.max(0, this.secondaryCooldown - dt);

      const coolRate = this.weaponOverheated ? 0.58 : input.firePrimary ? 0.16 : 0.44;
      this.weaponHeat = Math.max(0, this.weaponHeat - dt * coolRate);
      if (this.weaponOverheated && this.weaponHeat <= 0.15) {
        this.weaponOverheated = false;
      }

      if (this.secondaryAmmo < this.secondaryMaxAmmo) {
        this.ammoResupplyTimer += dt;
        if (this.ammoResupplyTimer >= 9.0) {
          this.ammoResupplyTimer = 0;
          this.secondaryAmmo += 1;
        }
      } else {
        this.ammoResupplyTimer = 0;
      }

      this.updateTargetingAndLock(dt, input, flight, camera, combat, sound, spec);

      if (input.firePrimary && !this.weaponOverheated && this.primaryFireTimer <= 0) {
        this.firePrimaryVolley(input, flight, camera, playerModel, combat, sound, spec);
      }
    }

    const immediateOutcome = this.checkBattleOutcome();

    return {
      cameraShake: this.frameShake,
      bloomPulse: this.frameBloom,
      rumbleWeak: this.frameRumbleWeak,
      rumbleStrong: this.frameRumbleStrong,
      rumbleMs: this.frameRumbleMs,
      outcome: immediateOutcome,
    };
  }

  /**
   * Round 5 P1 Strictly Gated Single-Attacker "ON YOUR TAIL" State Machine:
   * Requires ONE SINGLE enemy fighter to simultaneously satisfy:
   *   1. dist <= 300m
   *   2. Inside 30 deg half-angle (60 deg total) rear cone (`cos(30 deg) = 0.866`)
   *   3. Fired at the player within the last 1.5s
   * Shows for at most 2.5s followed by a mandatory 15.0s cooldown (strictly <= 3 triggers/min!).
   */
  private refreshAttackerStatusFromFighters(
    dt: number,
    flight: FlightController,
    combat: CombatSystemApi
  ): void {
    const fighters = combat.getFighters();
    flight.getForward(this.tmpForward);

    let count = 0;
    let nearestDist = Infinity;
    let nearestPos: THREE.Vector3 | null = null;
    let nearestId: string | null = null;
    let singleFighterFallbackQualified = false;
    // 30 deg half-angle = 60 deg total rear cone (matches SquadronAI.ts!)
    const rearHalfAngleCos = Math.cos(THREE.MathUtils.degToRad(30));

    for (let i = 0; i < fighters.length; i++) {
      const f = fighters[i];
      if (!f.alive || f.isPlayer || f.faction === this.faction) continue;
      if (f.targetId === 'player') {
        count += 1;
        this.tmpVecA.copy(f.position).sub(flight.position);
        const dist = this.tmpVecA.length();
        if (dist < nearestDist) {
          nearestDist = dist;
          nearestPos = f.position;
          nearestId = f.id;
        }
        // Fallback single-attacker qualification if this exact fighter recently hit us
        if (
          dist <= 300 &&
          dist > 1 &&
          f.id === this.lastAttackerId &&
          this.stats.elapsedSeconds - this.lastAttackerAtSec <= 1.5
        ) {
          const rearDot = -this.tmpVecA.divideScalar(dist).dot(this.tmpForward);
          if (rearDot >= rearHalfAngleCos) {
            singleFighterFallbackQualified = true;
          }
        }
      }
    }

    this.activeAttackerCount = count;
    if (nearestPos && !this.singleRearThreatQualified) {
      this.nearestAttackerPos = nearestPos.clone();
      this.nearestAttackerId = nearestId;
    } else if (count === 0) {
      this.nearestAttackerPos = null;
      this.nearestAttackerId = null;
    }

    const qualified =
      this.singleRearThreatQualified || singleFighterFallbackQualified;

    if (this.attackerWarningTimer > 0) {
      this.attackerWarningTimer -= dt;
      if (this.attackerWarningTimer <= 0) {
        this.attackerWarningTimer = 0;
        this.attackerWarningCooldown = 15.0; // Strictly <= 3/min!
      }
    } else if (this.attackerWarningCooldown > 0) {
      this.attackerWarningCooldown = Math.max(0, this.attackerWarningCooldown - dt);
    } else if (this.playerAlive && count > 0 && qualified) {
      this.attackerWarningTimer = 2.5;
      this.attackerWarningCount += 1;
    }
  }

  private computeGamepadAimAssist(
    flight: FlightController,
    combat: CombatSystemApi,
    spec: (typeof SHIP_CATALOG)[ShipId]
  ): GamepadAimAssist {
    const result: GamepadAimAssist = {
      frictionScale: 1.0,
      trackYawVel: 0,
      trackPitchVel: 0,
      engaged: false,
    };

    const fighters = combat.getFighters();
    flight.getForward(this.tmpForward);
    flight.getRight(this.tmpRight);
    flight.getUp(this.tmpUp);

    let bestDot = PAD_FRICTION_COS;
    let bestFighter: FighterAgent | null = null;

    for (let i = 0; i < fighters.length; i++) {
      const f = fighters[i];
      if (!f.alive || f.isPlayer || f.faction === this.faction) continue;
      const dist = flight.position.distanceTo(f.position);
      if (dist > 550 || dist < 12) continue;

      CollisionSystem.computeLeadPoint(
        flight.position,
        spec.primaryBoltSpeed,
        f.position,
        f.velocity,
        this.tmpLeadPos
      );
      this.tmpVecA.copy(this.tmpLeadPos).sub(flight.position).normalize();
      const dot = this.tmpVecA.dot(this.tmpForward);
      if (dot > bestDot) {
        bestDot = dot;
        bestFighter = f;
      }
    }

    if (bestFighter) {
      result.engaged = true;
      result.frictionScale = 0.55;
      const dist = Math.max(25, flight.position.distanceTo(bestFighter.position));
      this.tmpVecB.copy(bestFighter.velocity).sub(flight.velocity);
      const angRight = this.tmpVecB.dot(this.tmpRight) / dist;
      const angUp = this.tmpVecB.dot(this.tmpUp) / dist;
      result.trackYawVel = THREE.MathUtils.clamp(-angRight * 0.35, -0.45, 0.45);
      result.trackPitchVel = THREE.MathUtils.clamp(angUp * 0.35, -0.45, 0.45);
    }

    return result;
  }

  /** Respects legal fire-rate cooldown & weapon overheat (used by both live fire and QA hooks). */
  public tryFirePrimaryVolley(
    input: FlightInputState,
    flight: FlightController,
    camera: THREE.PerspectiveCamera,
    playerModel: ShipModelHandle,
    combat: CombatSystemApi,
    sound: SoundController,
    spec = SHIP_CATALOG[this.shipId]
  ): boolean {
    if (!this.playerAlive || this.weaponOverheated || this.primaryFireTimer > 0) {
      return false;
    }
    this.firePrimaryVolley(input, flight, camera, playerModel, combat, sound, spec);
    return true;
  }

  public firePrimaryVolley(
    input: FlightInputState,
    flight: FlightController,
    camera: THREE.PerspectiveCamera,
    playerModel: ShipModelHandle,
    combat: CombatSystemApi,
    sound: SoundController,
    spec = SHIP_CATALOG[this.shipId]
  ): void {
    if (!this.playerAlive || this.weaponOverheated) return;

    this.primaryFireTimer = 1 / spec.primaryFireRate;
    this.weaponHeat = Math.min(1, this.weaponHeat + spec.primaryHeatPerShot);
    if (this.weaponHeat >= 0.995) {
      this.weaponOverheated = true;
      this.pushFeed('Weapons overheated — venting heat.', 'warning');
    }

    const { point: aimPoint, assistedTargetId } = this.computePlayerAimPoint(
      input,
      flight,
      camera,
      combat,
      spec
    );

    const muzzles = playerModel.muzzles;
    const count = Math.max(1, Math.min(spec.primaryBarrelsPerVolley, muzzles.length || 1));

    playerModel.root.updateMatrixWorld();
    for (let i = 0; i < count; i++) {
      if (muzzles.length > 0) {
        const idx = (this.muzzleCycleIndex + i) % muzzles.length;
        this.tmpVecA.copy(muzzles[idx]).applyMatrix4(playerModel.root.matrixWorld);
      } else {
        flight.getForward(this.tmpVecA).multiplyScalar(6).add(flight.position);
      }
      this.tmpVecB.copy(aimPoint).sub(this.tmpVecA).normalize();
      combat.firePlayerPrimary(
        this.tmpVecA,
        this.tmpVecB,
        this.faction,
        spec.primaryDamage,
        spec.primaryBoltSpeed,
        spec.primaryBoltColor,
        assistedTargetId
      );
      this.stats.shotsFired += 1;
    }
    this.muzzleCycleIndex =
      muzzles.length > 0 ? (this.muzzleCycleIndex + count) % muzzles.length : 0;

    sound.playLaser(this.faction, spec.primaryDamage >= 25, 0.68);
    this.addRumble(0.12, 0.06, 40);
  }

  public tryFireSecondary(
    flight: FlightController,
    playerModel: ShipModelHandle,
    combat: CombatSystemApi,
    sound: SoundController
  ): boolean {
    if (!this.playerAlive || this.secondaryAmmo <= 0 || this.secondaryCooldown > 0) {
      return false;
    }

    const spec = SHIP_CATALOG[this.shipId];
    this.secondaryAmmo -= 1;
    this.secondaryCooldown = spec.secondaryCooldown;

    playerModel.root.updateMatrixWorld();
    const muzzles = playerModel.torpedoMuzzles.length
      ? playerModel.torpedoMuzzles
      : playerModel.muzzles;

    if (muzzles.length > 0) {
      const idx = this.torpedoMuzzleIndex % muzzles.length;
      this.torpedoMuzzleIndex = (this.torpedoMuzzleIndex + 1) % muzzles.length;
      this.tmpVecA.copy(muzzles[idx]).applyMatrix4(playerModel.root.matrixWorld);
    } else {
      flight.getForward(this.tmpVecA).multiplyScalar(5).add(flight.position);
    }

    flight.getForward(this.tmpForward);

    const homingTargetId = this.lockProgress >= 0.45 ? this.lockedTargetId : null;

    combat.firePlayerSecondary(
      this.tmpVecA,
      this.tmpForward,
      this.faction,
      spec.secondaryWeapon,
      spec.secondaryDamage,
      spec.secondarySpeed,
      homingTargetId
    );
    this.stats.shotsFired += 1;
    sound.playSecondaryFire(spec.secondaryWeapon);
    this.frameShake = Math.max(this.frameShake, 0.14);
    this.addRumble(0.28, 0.42, 150);
    return true;
  }

  /**
   * E4 Enhanced Continuous Arcade Aim-Assist:
   * - 12° cone for enemy fighters <= 500m (9° beyond 500m)
   * - Full 1.0*w blend onto lead point inside 3° (smoothstepped cleanly from outer cone -> 3°)
   * - Also returns `assistedTargetId` for subtle <= 1.5° in-flight bolt magnetism (<= 600m)
   */
  private computePlayerAimPoint(
    input: FlightInputState,
    flight: FlightController,
    camera: THREE.PerspectiveCamera,
    combat: CombatSystemApi,
    spec: (typeof SHIP_CATALOG)[ShipId]
  ): { point: THREE.Vector3; assistedTargetId: string | null } {
    const ndcX = input.reticleX * 2 - 1;
    const ndcY = -(input.reticleY * 2 - 1);
    this.tmpRay2d.set(ndcX, ndcY);
    this.tmpRay.setFromCamera(this.tmpRay2d, camera);

    const rayOrigin = this.tmpRay.ray.origin;
    const rayDir = this.tmpRay.ray.direction;

    const locked = this.findTargetById(this.lockedTargetId, combat);
    const convergenceDist = locked
      ? THREE.MathUtils.clamp(flight.position.distanceTo(locked.position), 150, 700)
      : 420;

    this.tmpVecC.copy(rayOrigin).addScaledVector(rayDir, convergenceDist);

    const targets = this.collectEnemyTargets(combat);
    let bestDot = -1;
    let bestOuterCos = AIM_ASSIST_FAR_COS;
    let bestTargetId: string | null = null;
    let foundFighter = false;
    let bestTargetDist = convergenceDist;

    for (let i = 0; i < targets.length; i++) {
      const t = targets[i];
      if (t.invulnerable) continue;
      if (foundFighter && t.kind !== 'fighter') continue;

      const dist = flight.position.distanceTo(t.position);
      if (dist > 1050 || dist < 10) continue;

      const isFighter = t.kind === 'fighter';
      const outerCos = isFighter && dist <= 500 ? AIM_ASSIST_CLOSE_COS : AIM_ASSIST_FAR_COS;

      CollisionSystem.computeLeadPoint(
        flight.position,
        spec.primaryBoltSpeed,
        t.position,
        t.velocity,
        this.tmpLeadPos
      );
      this.tmpVecD.copy(this.tmpLeadPos).sub(rayOrigin).normalize();
      const dot = rayDir.dot(this.tmpVecD);

      if (dot > outerCos) {
        if ((isFighter && !foundFighter) || dot > bestDot) {
          foundFighter = isFighter || foundFighter;
          bestDot = dot;
          bestOuterCos = outerCos;
          bestTargetId = t.id;
          this.tmpBestLeadPos.copy(this.tmpLeadPos);
          bestTargetDist = dist;
        }
      }
    }

    if (bestTargetId !== null) {
      const w = smoothstep(bestOuterCos, AIM_ASSIST_INNER_COS, bestDot);
      const baseAtRange = this.tmpVecC
        .copy(rayOrigin)
        .addScaledVector(rayDir, THREE.MathUtils.clamp(bestTargetDist, 55, 950));
      // Full 1.0*w blend inside 3° cone (E4)
      baseAtRange.lerp(this.tmpBestLeadPos, w);
      return { point: baseAtRange, assistedTargetId: bestTargetId };
    }

    return { point: this.tmpVecC, assistedTargetId: null };
  }

  private respawnPlayer(
    flight: FlightController,
    playerModel: ShipModelHandle,
    sound: SoundController
  ): void {
    const spec = SHIP_CATALOG[this.shipId];
    const rawSpawn =
      this.faction === 'light'
        ? new THREE.Vector3((Math.random() - 0.5) * 140, 96, 615)
        : new THREE.Vector3((Math.random() - 0.5) * 140, 112, -610);
    const spawnPos = this.ensureSpawnClearance(rawSpawn, 95);
    const lookTarget =
      this.faction === 'light'
        ? new THREE.Vector3(0, 35, -980)
        : new THREE.Vector3(0, 55, -120);

    flight.reset(spawnPos, lookTarget, spec);
    this.playerAlive = true;
    this.playerAgent.alive = true;
    this.playerAgent.hp = spec.maxHull;
    this.playerAgent.shields = spec.maxShields;
    this.spawnProtectionTimer = 5.0;
    this.weaponHeat = 0;
    this.weaponOverheated = false;
    this.secondaryAmmo = spec.secondaryAmmo;
    this.secondaryCooldown = 0;
    this.shieldRegenDelayTimer = 0;
    playerModel.root.visible = true;
    sound.playWarp();
    this.pushFeed('Reinforcement launched — back in the fight.', 'info');
  }

  private applyPlayerDamage(
    damage: number,
    hitPoint: THREE.Vector3,
    _weaponType: DamageWeaponType,
    combat: CombatSystemApi,
    sound: SoundController,
    attackerOrigin?: THREE.Vector3 | null,
    attackerId?: string | null
  ): void {
    if (!this.playerAlive || this.detonationActive) return;

    const protectedDmg = this.spawnProtectionTimer > 0 ? damage * 0.2 : damage;

    const spec = SHIP_CATALOG[this.shipId];
    this.shieldRegenDelayTimer = spec.shieldRegenDelay;

    let remaining = protectedDmg;
    let hitShield = false;
    if (this.playerAgent.shields > 0) {
      hitShield = true;
      const absorbed = Math.min(this.playerAgent.shields, remaining);
      this.playerAgent.shields -= absorbed;
      remaining -= absorbed;
      this.shieldHitFlash = Math.min(1, this.shieldHitFlash + 0.55);
    }

    if (remaining > 0) {
      this.playerAgent.hp = Math.max(0, this.playerAgent.hp - remaining);
      this.damageFlash = Math.min(1, this.damageFlash + 0.7);
    }

    const dirOrigin = attackerOrigin ?? hitPoint;
    if (dirOrigin) {
      this.rawDamageIndicators.push({
        worldOrigin: dirOrigin.clone(),
        intensity: 1.0,
        isShield: hitShield && remaining <= 0,
      });
      if (this.rawDamageIndicators.length > 5) {
        this.rawDamageIndicators.shift();
      }
    }
    if (attackerId) {
      this.lastAttackerId = attackerId;
      this.lastAttackerAtSec = this.stats.elapsedSeconds;
    }

    sound.playHit(hitShield && remaining <= 0);
    this.frameShake = Math.max(this.frameShake, remaining > 0 ? 0.2 : 0.1);
    this.addRumble(0.28, remaining > 0 ? 0.55 : 0.25, 130);

    if (this.playerAgent.hp <= 0) {
      this.playerAlive = false;
      this.playerAgent.alive = false;
      this.respawnTimer = 3.0;
      this.stats.deaths += 1;
      combat.spawnExplosion(this.playerAgent.position, 'fighter', this.playerAgent.brickColors);
      sound.playExplosion('fighter', 0);
      sound.playBrickShatter(1.0);
      this.frameShake = 0.55;
      this.frameBloom = Math.max(this.frameBloom, 0.28);
      this.addRumble(0.65, 0.9, 340);
      this.pushFeed(`${spec.name} shattered — respawning in 3s.`, 'warning');
    } else if (remaining > 0 && hitPoint) {
      combat.spawnExplosion(hitPoint, 'hit', this.playerAgent.brickColors);
    }
  }

  private applyCapitalDamage(
    shipId: string,
    subsystemId: string | null,
    damage: number,
    hitPoint: THREE.Vector3,
    fromPlayer: boolean,
    weaponType: DamageWeaponType,
    combat: CombatSystemApi,
    sound: SoundController
  ): void {
    const cap = this.capitalShips.find((c) => c.id === shipId);
    if (!cap || cap.destroyed) return;

    const isHeavyOrdnance =
      weaponType === 'lance_torpedo' ||
      weaponType === 'mag_bomb' ||
      weaponType === 'rift_mine';
    const mult = isHeavyOrdnance ? 1.35 : 1.0;
    const totalDmg = damage * mult;

    // Round 6 P0: Apply 15% Carrier AI floor ONLY on Obsidian Armada (idle Dark MUST lose while
    // Aurora Fleet Aurora Carriers CAN genuinely be destroyed by SiegeBeam + Dreadnoughts -> Light Defeat!).
    const aiCarrierFloor =
      !fromPlayer &&
      this.faction === 'dark' &&
      cap.faction === 'light' &&
      cap.type === 'carrier'
        ? cap.maxHp * 0.15
        : 0;

    if (subsystemId) {
      const sub = cap.subsystems.find((s) => s.id === subsystemId);
      if (sub && !sub.destroyed) {
        sub.hp = Math.max(0, sub.hp - totalDmg);
        if (fromPlayer) {
          this.stats.shotsHit += 1;
          this.hitMarkerFlash = 1.0;
          sound.playHitTick?.(sub.hp <= 0);
        }
        if (sub.hp <= 0) {
          sub.destroyed = true;
          sub.mesh.visible = false;
          combat.spawnExplosion(sub.worldPosition, 'subsystem', sub.brickColors);
          sound.playExplosion('subsystem', this.playerAgent.position.distanceTo(sub.worldPosition));
          sound.playBrickShatter(0.9);
          if (sub.kind === 'shield_dome') {
            cap.shields = Math.max(0, cap.shields - cap.maxShields * 0.52);
          } else {
            cap.hp = applyFlooredDamage(cap.hp, cap.maxHp * 0.14, aiCarrierFloor);
          }
          if (fromPlayer) {
            this.stats.subsystemsDestroyed += 1;
            this.stats.score += 350;
            this.killMarkerFlash = 1.0;
            this.spawnKillFloater('+350', sub.worldPosition);
            this.addRumble(0.4, 0.65, 200);
          }
          const subLabel = sub.name.startsWith(cap.name)
            ? sub.name
            : `${cap.name}: ${sub.name}`;
          this.pushFeed(`${subLabel} destroyed.`, 'objective');
        }
      }
    } else {
      let rem = totalDmg;
      const hadShields = cap.shields > 0;
      if (cap.shields > 0) {
        const abs = Math.min(cap.shields, rem);
        cap.shields -= abs;
        rem -= abs;
        if (hadShields && cap.shields <= 0 && fromPlayer) {
          sound.playShieldBreak?.();
        }
      }
      if (rem > 0) {
        cap.hp = applyFlooredDamage(cap.hp, rem, aiCarrierFloor);
      }
      if (fromPlayer) {
        this.stats.shotsHit += 1;
        this.hitMarkerFlash = 1.0;
        sound.playHitTick?.(cap.hp <= 0);
      }
    }

    if (cap.hp <= 0 && !cap.destroyed) {
      cap.destroyed = true;
      cap.root.visible = false;
      const worldPos = cap.root.getWorldPosition(this.tmpVecA);
      combat.spawnExplosion(worldPos, 'capital', cap.brickColors);
      sound.playExplosion('capital', this.playerAgent.position.distanceTo(worldPos));
      sound.playBrickShatter(1.0);
      this.frameShake = Math.max(this.frameShake, 0.38);
      this.frameBloom = Math.max(this.frameBloom, 0.32);
      this.addRumble(0.55, 0.85, 320);

      if (fromPlayer) {
        this.stats.capitalShipsDestroyed += 1;
        this.stats.score += 1500;
        this.killMarkerFlash = 1.0;
        this.spawnKillFloater('+1500', worldPos);
      }
      this.pushFeed(
        `${cap.name} destroyed!`,
        cap.faction === 'dark' ? 'aurora' : 'obsidian'
      );
    } else if (hitPoint && Math.random() < 0.35) {
      combat.spawnExplosion(hitPoint, 'hit', cap.brickColors);
    }
  }

  private applyCitadelDamage(
    subsystemId: string | null,
    damage: number,
    hitPoint: THREE.Vector3,
    fromPlayer: boolean,
    weaponType: DamageWeaponType,
    combat: CombatSystemApi,
    sound: SoundController,
    shotOrigin?: THREE.Vector3
  ): void {
    const ds = this.citadel;
    if (!ds || ds.destroyed) return;

    const isOrdnance =
      weaponType === 'lance_torpedo' ||
      weaponType === 'mag_bomb' ||
      weaponType === 'hornet_missile' ||
      weaponType === 'rift_mine';

    // P0: Prevent Aurora AI from auto-finishing Citadel objectives when player is idle on Aurora Fleet!
    const aiLightFloorRatio = !fromPlayer && this.faction === 'light' ? 0.15 : 0;

    if (subsystemId) {
      const node = ds.defenseNodes.find((n) => n.id === subsystemId);
      if (node && !node.destroyed) {
        this.nodeLastHitSec.set(node.id, this.stats.elapsedSeconds);

        // Round 6 P0: Distance falloff beyond 520m on Aurora Fleet Defense Towers (prevents spawn-sniping!)
        let rangeMult = 1.0;
        if (fromPlayer && this.faction === 'light') {
          const shooterPos = shotOrigin ?? this.playerAgent.position;
          const distToNode = shooterPos.distanceTo(node.worldPosition);
          if (distToNode > 520) {
            rangeMult = THREE.MathUtils.clamp(1 - (distToNode - 520) / 480, 0.2, 1.0);
            if (this.towerRangeTipCooldown <= 0) {
              this.towerRangeTipCooldown = 5.5;
              this.pushFeed('Close within 520m for full weapon impact on Defense Towers!', 'objective');
            }
          }
        }

        let nodeDmg = damage * (isOrdnance ? 1.45 : 1.0) * rangeMult;

        // Absorb damage with active 50%-HP emergency deflector barrier first (never increases node.hp!)
        const activeShield = this.nodeShieldRemaining.get(node.id) ?? 0;
        if (activeShield > 0 && nodeDmg > 0) {
          const absorbed = Math.min(activeShield, nodeDmg);
          const nextShield = activeShield - absorbed;
          nodeDmg -= absorbed;
          if (nextShield <= 0.1) {
            this.nodeShieldRemaining.delete(node.id);
            this.nodeShieldTimer.delete(node.id);
            if (fromPlayer) {
              sound.playShieldBreak?.();
            }
          } else {
            this.nodeShieldRemaining.set(node.id, nextShield);
          }
        }

        const prevNodeHp = node.hp;
        node.hp = applyFlooredDamage(node.hp, nodeDmg, node.maxHp * aiLightFloorRatio);

        // Round 6 P0: One-time 50%-HP emergency shield surge on Aurora Fleet Defense Towers (player hits only)
        if (
          fromPlayer &&
          this.faction === 'light' &&
          prevNodeHp > node.maxHp * 0.5 &&
          node.hp <= node.maxHp * 0.5 &&
          node.hp > 0 &&
          !this.nodeShieldPhaseTriggered.has(node.id)
        ) {
          this.nodeShieldPhaseTriggered.add(node.id);
          this.nodeShieldRemaining.set(node.id, 450);
          this.nodeShieldTimer.set(node.id, 10.0);
          this.pushFeed(`${node.name} emergency shield surge active!`, 'warning');
        }

        if (fromPlayer) {
          this.stats.shotsHit += 1;
          this.hitMarkerFlash = 1.0;
          sound.playHitTick?.(node.hp <= 0);
        }
        if (node.hp <= 0) {
          node.destroyed = true;
          node.mesh.visible = false;
          this.nodeShieldRemaining.delete(node.id);
          this.nodeShieldTimer.delete(node.id);
          combat.spawnExplosion(node.worldPosition, 'subsystem', node.brickColors);
          sound.playExplosion('subsystem', this.playerAgent.position.distanceTo(node.worldPosition));
          sound.playBrickShatter(0.95);
          // Round 6 P0: Monotonic floor — NEVER heals Citadel hull if already below 35%!
          ds.hp = applyFlooredDamage(ds.hp, ds.maxHp * 0.12, ds.maxHp * 0.35);
          this.frameShake = Math.max(this.frameShake, 0.32);
          this.addRumble(0.4, 0.65, 220);

          if (fromPlayer) {
            this.stats.subsystemsDestroyed += 1;
            this.stats.score += 500;
            this.killMarkerFlash = 1.0;
            this.spawnKillFloater('+500', node.worldPosition);
          }

          const remaining = ds.defenseNodes.filter((n) => !n.destroyed).length;
          if (remaining === 0) {
            this.exposeCitadelCore();
          } else {
            this.pushFeed(
              `Defense tower destroyed — ${remaining} remaining.`,
              'objective'
            );
          }
        }
        return;
      }

      if (subsystemId === ds.reactorCore.id) {
        if (!ds.coreExposed) {
          if (fromPlayer) {
            this.pushFeed('Reactor core shielded — destroy the 4 defense towers first.', 'warning');
          }
          combat.spawnExplosion(hitPoint, 'hit', ds.brickColors);
          return;
        }

        // Round 6 P0: Require close seam approach (<=420m, |y - dsY| < 110) + torpedoes
        // for full 1.75x damage on the 1800-HP Reactor Core (0.15x outside seam/range or with blasters!)
        let coreMult = 1.0;
        if (fromPlayer) {
          const shooterPos = shotOrigin ?? this.playerAgent.position;
          const dsCenter = this.getCitadelWorldPosition(this.tmpVecD);
          const distToPort = shooterPos.distanceTo(ds.reactorCore.worldPosition);
          const inSeamApproach =
            distToPort <= 420 && Math.abs(shooterPos.y - dsCenter.y) < 110;

          if (isOrdnance && inSeamApproach) {
            coreMult = 1.75;
          } else {
            coreMult = 0.15;
            if (this.exhaustBlasterTipCooldown <= 0) {
              this.exhaustBlasterTipCooldown = 5.0;
              this.pushFeed(
                !inSeamApproach
                  ? 'Dive into the seam (<420m) for a clean reactor core shot!'
                  : 'Fire torpedoes / ordnance (RMB / Space) inside the seam to breach the core!',
                'objective'
              );
            }
          }
        } else if (this.faction === 'dark') {
          coreMult = isOrdnance ? 1.6 : 1.0;
        }

        const coreDmg = damage * coreMult;
        ds.reactorCore.hp = applyFlooredDamage(
          ds.reactorCore.hp,
          coreDmg,
          ds.reactorCore.maxHp * aiLightFloorRatio
        );
        ds.hp = applyFlooredDamage(ds.hp, coreDmg * 1.4, ds.maxHp * aiLightFloorRatio);
        if (fromPlayer) {
          this.stats.shotsHit += 1;
          this.hitMarkerFlash = 1.0;
          sound.playHitTick?.(ds.reactorCore.hp <= 0);
          this.stats.score += isOrdnance ? 80 : 15;
        }
        combat.spawnExplosion(hitPoint, 'hit', [0xfa7a14, 0xf9da24, 0xdf1f26]);

        if (ds.reactorCore.hp <= 0 || ds.hp <= 0) {
          this.triggerCitadelDestruction(combat, sound, fromPlayer);
        }
        return;
      }

      const turret = ds.turretSubsystems.find((t) => t.id === subsystemId);
      if (turret && !turret.destroyed) {
        turret.hp = Math.max(0, turret.hp - damage);
        if (fromPlayer) {
          this.stats.shotsHit += 1;
          this.hitMarkerFlash = 1.0;
          sound.playHitTick?.(turret.hp <= 0);
        }
        if (turret.hp <= 0) {
          turret.destroyed = true;
          turret.mesh.visible = false;
          combat.spawnExplosion(turret.worldPosition, 'subsystem', turret.brickColors);
          sound.playExplosion('subsystem', this.playerAgent.position.distanceTo(turret.worldPosition));
          if (fromPlayer) {
            this.stats.subsystemsDestroyed += 1;
            this.stats.score += 250;
            this.killMarkerFlash = 1.0;
            this.spawnKillFloater('+250', turret.worldPosition);
          }
        }
        return;
      }
    }

    // Obsidian Armada Aurora bomber pressure steadily degrades Citadel integrity (idle Dark loses in ~2-2.7 min!)
    if (!fromPlayer && this.faction === 'dark') {
      const hullDmg = damage * (ds.coreExposed ? 1.35 : 0.92);
      ds.hp = Math.max(0, ds.hp - hullDmg);
      if (ds.hp <= 0) {
        this.triggerCitadelDestruction(combat, sound, false);
      }
    } else if (fromPlayer && this.faction === 'light') {
      const hullDmg = damage * (ds.coreExposed ? 0.25 : 0.12);
      ds.hp = applyFlooredDamage(ds.hp, hullDmg, ds.maxHp * 0.2);
    }
  }

  public exposeCitadelCore(): void {
    if (!this.citadel || this.citadel.coreExposed) return;
    for (const node of this.citadel.defenseNodes) {
      if (!node.destroyed) {
        node.destroyed = true;
        node.hp = 0;
        node.mesh.visible = false;
      }
    }
    this.citadel.setCoreExposed(true);
    this.citadel.reactorCore.invulnerable = false;
    this.lockedTargetId = this.citadel.reactorCore.id;
    this.manualLock = true;
    this.lockProgress = 0;

    this.pushFeed('Shield towers down — Reactor Core exposed!', 'objective');
  }

  public triggerCitadelDestruction(
    combat: CombatSystemApi,
    sound: SoundController,
    byPlayer = true
  ): void {
    const ds = this.citadel;
    if (!ds || this.detonationActive) return;

    ds.destroyed = true;
    ds.hp = 0;
    ds.reactorCore.hp = 0;
    ds.reactorCore.destroyed = true;

    const worldPos = this.getCitadelWorldPosition(this.tmpVecA);
    // Zero-gap detonation (#241/#242): erupt t=0 full-scale white-gold flash + 600px+ brick burst FIRST,
    // then hide solid Citadel on the exact same frame so ZERO dark/empty transition frames ever occur!
    combat.triggerCitadelDetonation(worldPos, ds.radius, ds.brickColors);
    ds.root.visible = false;
    sound.playExplosion('citadel', 0);
    sound.playBrickShatter(1.0);

    this.frameShake = 0.6;
    this.detonationShakeTimer = 0.35;
    this.frameBloom = 0.35;
    this.addRumble(0.9, 1.0, 650);

    if (byPlayer && this.faction === 'light') {
      this.stats.score += 5000;
    }

    this.detonationActive = true;
    this.detonationTimer = 3.5;

    if (this.faction === 'light') {
      this.pushFeed('Direct hit on the core. Everybody out, now!', 'aurora');
      this.pendingOutcome = {
        type: 'victory',
        headline: 'THE CITADEL HAS BEEN DESTROYED!',
        subtext:
          'A direct hit to the Reactor Core triggered a catastrophic brick chain reaction across the Obsidian battle station.',
      };
    } else {
      this.pushFeed('Critical reactor failure — abandon station!', 'warning');
      this.pendingOutcome = {
        type: 'defeat',
        headline: 'THE CITADEL HAS BEEN LOST!',
        subtext:
          'Aurora strike craft breached the defense grid and detonated the main reactor core.',
      };
    }
  }

  private checkBattleOutcome(): BattleOutcomeEvent | null {
    if (this.detonationActive) return null;

    const auroraCarrierAlive = this.capitalShips.filter(
      (c) => c.faction === 'light' && c.type === 'carrier' && !c.destroyed
    ).length;

    if (this.faction === 'light') {
      if (auroraCarrierAlive === 0) {
        return {
          type: 'defeat',
          headline: 'THE AURORA FLAGSHIPS HAVE FALLEN!',
          subtext:
            'The Citadel siege beam and Obsidian Dreadnoughts destroyed both Aurora carriers before the reactor core could be breached.',
        };
      }
    } else {
      if (auroraCarrierAlive === 0) {
        return {
          type: 'victory',
          headline: 'THE AURORA ASSAULT HAS BEEN CRUSHED!',
          subtext:
            'Both Aurora carriers have been reduced to drifting bricks. The Citadel stands supreme.',
        };
      }
    }

    return null;
  }

  private collectEnemyTargets(combat: CombatSystemApi): TargetInfo[] {
    const out = this.targetsScratch;
    out.length = 0;

    const fighters = combat.getFighters();
    for (let i = 0; i < fighters.length; i++) {
      const f = fighters[i];
      if (!f.alive || f.isPlayer || f.faction === this.faction) continue;
      out.push({
        id: f.id,
        name: f.name,
        kind: 'fighter',
        faction: f.faction,
        position: f.position,
        velocity: f.velocity,
        radius: f.boundingRadius,
        hp: f.hp,
        maxHp: f.maxHp,
        shields: f.shields,
        maxShields: f.maxShields,
        priority: f.role === 'bomber' ? 3 : 2,
      });
    }

    for (let i = 0; i < this.capitalShips.length; i++) {
      const cap = this.capitalShips[i];
      if (cap.destroyed || cap.faction === this.faction) continue;
      let capPos = this.capitalPosScratch[i];
      if (!capPos) {
        capPos = new THREE.Vector3();
        this.capitalPosScratch[i] = capPos;
      }
      cap.root.getWorldPosition(capPos);
      out.push({
        id: cap.id,
        name: cap.name,
        kind: 'capital',
        faction: cap.faction,
        position: capPos,
        velocity: this.zeroVelocity,
        radius: cap.boundingRadius * 0.55,
        hp: cap.hp,
        maxHp: cap.maxHp,
        shields: cap.shields,
        maxShields: cap.maxShields,
        priority: cap.type === 'carrier' ? 5 : 3,
      });

      for (const sub of cap.subsystems) {
        if (sub.destroyed) continue;
        out.push({
          id: sub.id,
          name: `${cap.name} — ${sub.name}`,
          kind: 'subsystem',
          faction: cap.faction,
          position: sub.worldPosition,
          velocity: this.zeroVelocity,
          radius: sub.radius,
          hp: sub.hp,
          maxHp: sub.maxHp,
          priority: sub.kind === 'shield_dome' ? 4 : 2,
        });
      }
    }

    if (this.faction === 'light' && this.citadel && !this.citadel.destroyed) {
      if (this.citadel.coreExposed && !this.citadel.reactorCore.destroyed) {
        const ep = this.citadel.reactorCore;
        out.push({
          id: ep.id,
          name: 'Reactor Core',
          kind: 'citadel_core',
          faction: 'dark',
          position: ep.worldPosition,
          velocity: this.zeroVelocity,
          radius: ep.radius,
          hp: ep.hp,
          maxHp: ep.maxHp,
          invulnerable: false,
          priority: 10,
        });
      } else {
        for (const node of this.citadel.defenseNodes) {
          if (node.destroyed) continue;
          out.push({
            id: node.id,
            name: node.name,
            kind: 'citadel_node',
            faction: 'dark',
            position: node.worldPosition,
            velocity: this.zeroVelocity,
            radius: node.radius,
            hp: node.hp,
            maxHp: node.maxHp,
            priority: 8,
          });
        }
      }
    }

    return out;
  }

  private findTargetById(id: string | null, combat: CombatSystemApi): TargetInfo | null {
    if (!id) return null;
    const all = this.collectEnemyTargets(combat);
    for (let i = 0; i < all.length; i++) {
      if (all[i].id === id) return all[i];
    }
    return null;
  }

  public cycleTarget(flight: FlightController, combat: CombatSystemApi, sound: SoundController): void {
    const targets = this.collectEnemyTargets(combat);
    if (targets.length === 0) {
      this.lockedTargetId = null;
      this.manualLock = false;
      this.lockProgress = 0;
      return;
    }

    flight.getForward(this.tmpForward);

    const scored = targets
      .map((t) => {
        const toT = this.tmpVecA.copy(t.position).sub(flight.position);
        const dist = toT.length();
        const dot = dist > 0.001 ? toT.divideScalar(dist).dot(this.tmpForward) : 1;
        const fighterBonus = t.kind === 'fighter' ? 0.85 : 0;
        const score = dot * 3.0 - dist / 950 + fighterBonus + (t.priority ?? 1) * 0.12;
        return { t, score };
      })
      .sort((a, b) => b.score - a.score);

    const curIdx = scored.findIndex((s) => s.t.id === this.lockedTargetId);
    const next = scored[(curIdx + 1) % Math.min(scored.length, 10)];
    this.lockedTargetId = next.t.id;
    this.manualLock = true;
    this.lockProgress = 0;
    this.wasFullyLocked = false;
    sound.playUiClick();
  }

  /**
   * Round 5 P1 Target-My-Attacker (`R` / D-Pad Left):
   * - Expires `lastAttackerId` after 4.0s
   * - Always prefers enemy FIGHTERS over capital turrets/subsystems!
   */
  public targetMyAttacker(
    flight: FlightController,
    combat: CombatSystemApi,
    sound: SoundController
  ): boolean {
    const recentValid =
      Boolean(this.lastAttackerId) &&
      this.stats.elapsedSeconds - this.lastAttackerAtSec <= 4.0;

    // 1. Recent attacker IF it is an enemy fighter
    if (recentValid && this.lastAttackerId) {
      const found = this.findTargetById(this.lastAttackerId, combat);
      if (found && found.kind === 'fighter') {
        this.lockedTargetId = found.id;
        this.manualLock = true;
        this.lockProgress = 0;
        this.wasFullyLocked = false;
        sound.playUiClick();
        this.pushFeed(`Locked attacker: ${found.name}`, 'info');
        return true;
      }
    }

    // 2. Nearest enemy fighter actively pursuing the player
    if (this.nearestAttackerId) {
      const pursuing = this.findTargetById(this.nearestAttackerId, combat);
      if (pursuing && pursuing.kind === 'fighter') {
        this.lockedTargetId = pursuing.id;
        this.manualLock = true;
        this.lockProgress = 0;
        this.wasFullyLocked = false;
        sound.playUiClick();
        this.pushFeed(`Locked pursuer: ${pursuing.name}`, 'info');
        return true;
      }
    }

    // 3. Closest living enemy fighter
    const fighters = combat.getFighters();
    let bestId: string | null = null;
    let bestName = '';
    let bestDistSq = Infinity;
    for (let i = 0; i < fighters.length; i++) {
      const f = fighters[i];
      if (!f.alive || f.isPlayer || f.faction === this.faction) continue;
      const dSq = f.position.distanceToSquared(flight.position);
      if (dSq < bestDistSq) {
        bestDistSq = dSq;
        bestId = f.id;
        bestName = f.name;
      }
    }
    if (bestId) {
      this.lockedTargetId = bestId;
      this.manualLock = true;
      this.lockProgress = 0;
      this.wasFullyLocked = false;
      sound.playUiClick();
      this.pushFeed(`Locked nearest fighter: ${bestName}`, 'info');
      return true;
    }

    // 4. Fallback to recent turret/subsystem ONLY if zero enemy fighters exist
    if (recentValid && this.lastAttackerId) {
      const fallback = this.findTargetById(this.lastAttackerId, combat);
      if (fallback) {
        this.lockedTargetId = fallback.id;
        this.manualLock = true;
        this.lockProgress = 0;
        this.wasFullyLocked = false;
        sound.playUiClick();
        this.pushFeed(`Locked attacker: ${fallback.name}`, 'info');
        return true;
      }
    }
    return false;
  }

  private pickBestAutoTarget(
    targets: TargetInfo[],
    rayOrigin: THREE.Vector3,
    rayDir: THREE.Vector3
  ): TargetInfo | null {
    let bestFighter: TargetInfo | null = null;
    let bestFighterScore = -Infinity;
    let bestObjective: TargetInfo | null = null;
    let bestObjectiveScore = -Infinity;

    for (let i = 0; i < targets.length; i++) {
      const t = targets[i];
      if (t.invulnerable) continue;
      this.tmpVecA.copy(t.position).sub(rayOrigin);
      const dist = this.tmpVecA.length();
      if (dist < 8 || dist > LOCK_RANGE) continue;

      const dot = this.tmpVecA.divideScalar(dist).dot(rayDir);
      if (dot < AUTO_TARGET_CONE_COS) continue;

      const angleDeg = THREE.MathUtils.radToDeg(Math.acos(THREE.MathUtils.clamp(dot, -1, 1)));
      const score =
        3.0 * (1 - angleDeg / AUTO_TARGET_CONE_DEG) +
        (1 - dist / LOCK_RANGE) +
        (t.kind === 'fighter' ? 0.8 : 0);

      if (t.kind === 'fighter') {
        if (score > bestFighterScore) {
          bestFighterScore = score;
          bestFighter = t;
        }
      } else if (score > bestObjectiveScore) {
        bestObjectiveScore = score;
        bestObjective = t;
      }
    }

    return bestFighter ?? bestObjective;
  }

  private updateTargetingAndLock(
    dt: number,
    input: FlightInputState,
    flight: FlightController,
    camera: THREE.PerspectiveCamera,
    combat: CombatSystemApi,
    sound: SoundController,
    spec: (typeof SHIP_CATALOG)[ShipId]
  ): void {
    const targets = this.collectEnemyTargets(combat);
    let current = targets.find((t) => t.id === this.lockedTargetId) ?? null;

    if (!current) {
      this.lockedTargetId = null;
      this.manualLock = false;
      this.autoTargetOutsideTime = 0;
    }

    this.tmpRay2d.set(input.reticleX * 2 - 1, -(input.reticleY * 2 - 1));
    this.tmpRay.setFromCamera(this.tmpRay2d, camera);
    const rayOrigin = this.tmpRay.ray.origin;
    const rayDir = this.tmpRay.ray.direction;

    if (!this.manualLock) {
      if (!current) {
        const candidate = this.pickBestAutoTarget(targets, rayOrigin, rayDir);
        if (candidate) {
          this.lockedTargetId = candidate.id;
          current = candidate;
          this.lockProgress = 0;
          this.wasFullyLocked = false;
          this.autoTargetOutsideTime = 0;
        }
      } else {
        this.tmpVecA.copy(current.position).sub(rayOrigin);
        const curDist = this.tmpVecA.length();
        const curDot = curDist > 0.001 ? this.tmpVecA.divideScalar(curDist).dot(rayDir) : 1;

        if (curDot < AUTO_DROP_CONE_COS || curDist > LOCK_RANGE) {
          this.autoTargetOutsideTime += dt;
        } else {
          this.autoTargetOutsideTime = 0;
        }

        this.autoTargetReevalTimer -= dt;
        if (this.autoTargetReevalTimer <= 0) {
          this.autoTargetReevalTimer = 0.5;

          const shouldReeval =
            this.autoTargetOutsideTime > 1.0 || current.kind !== 'fighter';
          if (shouldReeval) {
            const candidate = this.pickBestAutoTarget(targets, rayOrigin, rayDir);
            if (
              candidate &&
              (this.autoTargetOutsideTime > 1.0 || candidate.kind === 'fighter') &&
              candidate.id !== current.id
            ) {
              this.lockedTargetId = candidate.id;
              current = candidate;
              this.lockProgress = 0;
              this.wasFullyLocked = false;
              this.autoTargetOutsideTime = 0;
            } else if (!candidate && this.autoTargetOutsideTime > 1.0) {
              this.lockedTargetId = null;
              current = null;
              this.lockProgress = 0;
              this.wasFullyLocked = false;
              this.autoTargetOutsideTime = 0;
            }
          }
        }
      }
    }

    if (!current || current.invulnerable) {
      this.lockProgress = Math.max(0, this.lockProgress - dt * 1.4);
      this.wasFullyLocked = false;
      return;
    }

    flight.getForward(this.tmpForward);
    this.tmpVecA.copy(current.position).sub(flight.position);
    const dist = this.tmpVecA.length();
    const dot = dist > 0.001 ? this.tmpVecA.divideScalar(dist).dot(this.tmpForward) : 1;

    if (dist <= LOCK_RANGE && dot >= LOCK_CONE_COS) {
      this.lockProgress = Math.min(1, this.lockProgress + dt / Math.max(0.25, spec.lockTime));
      this.lockTickTimer -= dt;
      if (this.lockProgress >= 1) {
        if (!this.wasFullyLocked) {
          this.wasFullyLocked = true;
          sound.playLockTick(true);
        }
      } else if (this.lockTickTimer <= 0) {
        this.lockTickTimer = 0.22;
        sound.playLockTick(false);
      }
    } else {
      this.lockProgress = Math.max(0, this.lockProgress - dt * 1.15);
      if (this.lockProgress < 0.85) {
        this.wasFullyLocked = false;
      }
    }
  }

  private projectWorldPoint(
    worldPos: THREE.Vector3,
    camera: THREE.PerspectiveCamera
  ): {
    screenX: number;
    screenY: number;
    inFront: boolean;
    onScreen: boolean;
    edgeAngle: number;
  } {
    this.tmpCamForward.set(0, 0, -1).applyQuaternion(camera.quaternion);
    this.tmpVecA.copy(worldPos).sub(camera.position);
    const inFront = this.tmpVecA.dot(this.tmpCamForward) > 0;

    this.tmpNdc.copy(worldPos).project(camera);

    let sx = (this.tmpNdc.x + 1) * 0.5;
    let sy = (1 - this.tmpNdc.y) * 0.5;

    if (!inFront) {
      sx = 1 - sx;
      sy = 1 - sy;
    }

    const onScreen = inFront && sx >= 0.04 && sx <= 0.96 && sy >= 0.05 && sy <= 0.95;
    const dx = sx - 0.5;
    const dy = sy - 0.5;
    const edgeAngle = Math.atan2(dy, dx);

    if (!onScreen) {
      const len = Math.hypot(dx, dy) || 1;
      const ux = dx / len;
      const uy = dy / len;
      const maxX = 0.44;
      const maxY = 0.42;
      const scale = Math.min(
        Math.abs(ux) > 0.001 ? maxX / Math.abs(ux) : 999,
        Math.abs(uy) > 0.001 ? maxY / Math.abs(uy) : 999
      );
      sx = 0.5 + ux * scale;
      sy = 0.5 + uy * scale;
    }

    return { screenX: sx, screenY: sy, inFront, onScreen, edgeAngle };
  }

  private computeScreenDirectionAngle(
    worldPos: THREE.Vector3,
    camera: THREE.PerspectiveCamera
  ): number {
    this.tmpVecA.copy(worldPos).sub(camera.position);
    const camRight = this.tmpVecB.set(1, 0, 0).applyQuaternion(camera.quaternion);
    const camUp = this.tmpVecC.set(0, 1, 0).applyQuaternion(camera.quaternion);
    const x = this.tmpVecA.dot(camRight);
    const y = -this.tmpVecA.dot(camUp);
    return Math.atan2(y, x);
  }

  public buildHudProjections(
    flight: FlightController,
    camera: THREE.PerspectiveCamera,
    combat: CombatSystemApi
  ): {
    boresightX: number;
    boresightY: number;
    lockedTarget: ProjectedTargetHud | null;
    objectiveMarker: ObjectiveMarkerHud | null;
    damageIndicators: DamageIndicatorHud[];
    attackerWarning: boolean;
    attackerAngle: number;
    killFloaters: KillFloaterHud[];
    radarBlips: RadarBlip[];
    objectiveTitle: string;
    objectiveDetail: string;
    citadelIntegrity: number;
    citadelDefenseNodesAlive: number;
    citadelDefenseNodesTotal: number;
    citadelCoreExposed: boolean;
    auroraCapitalAlive: number;
    auroraCapitalTotal: number;
    auroraFlagshipsAlive: number;
    auroraFlagshipsTotal: number;
    obsidianCapitalAlive: number;
    obsidianCapitalTotal: number;
    siegeBeamPhase: SiegeBeamPhase;
    siegeBeamCharging: boolean;
    siegeBeamFiring: boolean;
    siegeBeamChargeRatio: number;
    siegeBeamCountdownSec: number;
    allyFightersAlive: number;
    enemyFightersAlive: number;
  } {
    const spec = SHIP_CATALOG[this.shipId];

    flight.getForward(this.tmpForward);
    this.tmpVecB.copy(flight.position).addScaledVector(this.tmpForward, 400);
    const boreProj = this.projectWorldPoint(this.tmpVecB, camera);
    const boresightX = boreProj.inFront ? THREE.MathUtils.clamp(boreProj.screenX, 0.2, 0.8) : 0.5;
    const boresightY = boreProj.inFront ? THREE.MathUtils.clamp(boreProj.screenY, 0.2, 0.8) : 0.5;

    const target = this.findTargetById(this.lockedTargetId, combat);

    let lockedTargetHud: ProjectedTargetHud | null = null;
    if (target) {
      const proj = this.projectWorldPoint(target.position, camera);
      const distance = flight.position.distanceTo(target.position);

      CollisionSystem.computeLeadPoint(
        flight.position,
        spec.primaryBoltSpeed,
        target.position,
        target.velocity,
        this.tmpLeadPos
      );
      const leadProj = this.projectWorldPoint(this.tmpLeadPos, camera);

      // Dynamic projected screen radius in CSS pixels for close-range target bracket scaling (#67 #2 / #69 G5)
      const camDist = Math.max(8, camera.position.distanceTo(target.position));
      const halfViewHeightAtDist =
        camDist * Math.tan(THREE.MathUtils.degToRad(camera.fov * 0.5));
      const projectedRadiusPx =
        (target.radius / Math.max(1, halfViewHeightAtDist)) * (window.innerHeight * 0.5);

      lockedTargetHud = {
        id: target.id,
        name: target.name,
        kind: target.kind,
        faction: target.faction,
        screenX: proj.screenX,
        screenY: proj.screenY,
        inFront: proj.inFront,
        onScreen: proj.onScreen,
        edgeAngle: proj.edgeAngle,
        distance,
        projectedRadiusPx,
        hpRatio: target.maxHp > 0 ? Math.max(0, target.hp / target.maxHp) : 0,
        shieldRatio:
          target.maxShields && target.maxShields > 0
            ? Math.max(0, (target.shields ?? 0) / target.maxShields)
            : 0,
        leadScreenX: leadProj.screenX,
        leadScreenY: leadProj.screenY,
        leadVisible: leadProj.onScreen && target.kind === 'fighter' && distance < 950,
        lockProgress: this.lockProgress,
        locked: this.lockProgress >= 0.99,
        invulnerable: target.invulnerable,
      };
    }

    const damageIndicators: DamageIndicatorHud[] = this.rawDamageIndicators.map((ind) => ({
      angle: this.computeScreenDirectionAngle(ind.worldOrigin, camera),
      intensity: THREE.MathUtils.clamp(ind.intensity, 0, 1),
      isShield: ind.isShield,
    }));

    const attackerWarning = this.attackerWarningTimer > 0 && this.playerAlive;
    const attackerAngle = this.nearestAttackerPos
      ? this.computeScreenDirectionAngle(this.nearestAttackerPos, camera)
      : Math.PI / 2;

    const killFloaters: KillFloaterHud[] = [];
    for (let i = 0; i < this.rawKillFloaters.length; i++) {
      const kf = this.rawKillFloaters[i];
      const kp = this.projectWorldPoint(kf.worldPos, camera);
      if (kp.inFront) {
        killFloaters.push({
          id: kf.id,
          text: kf.text,
          screenX: THREE.MathUtils.clamp(kp.screenX, 0.08, 0.92),
          screenY: THREE.MathUtils.clamp(kp.screenY, 0.08, 0.88),
          progress: THREE.MathUtils.clamp(kf.age / kf.duration, 0, 1),
        });
      }
    }

    let objectivePos: THREE.Vector3 | null = null;
    let objectiveLabel = '';
    let objectiveTitle = '';
    let objectiveDetail = '';

    const ds = this.citadel;
    const nodesTotal = ds ? ds.defenseNodes.length : 4;
    const nodesAlive = ds ? ds.defenseNodes.filter((n) => !n.destroyed).length : 0;
    const coreExposed = Boolean(ds?.coreExposed);
    const dsIntegrity = ds && ds.maxHp > 0 ? Math.max(0, ds.hp / ds.maxHp) : 0;

    const auroraCaps = this.capitalShips.filter((c) => c.faction === 'light');
    const impCaps = this.capitalShips.filter((c) => c.faction === 'dark');
    const auroraCapsAlive = auroraCaps.filter((c) => !c.destroyed).length;
    const auroraFlagships = auroraCaps.filter((c) => c.type === 'carrier');
    const auroraFlagshipsAlive = auroraFlagships.filter((c) => !c.destroyed).length;
    const impCapsAlive = impCaps.filter((c) => !c.destroyed).length;

    if (this.faction === 'light') {
      objectiveTitle = 'DESTROY THE CITADEL';
      if (coreExposed && ds && !ds.reactorCore.destroyed) {
        const dsCenter = this.getCitadelWorldPosition(this.tmpVecD);
        const distToPort = flight.position.distanceTo(ds.reactorCore.worldPosition);
        const inSeamApproach =
          distToPort <= 420 && Math.abs(flight.position.y - dsCenter.y) < 110;
        objectiveDetail = inSeamApproach
          ? 'IN THE SEAM (<420M) · FIRE TORPEDOES INTO REACTOR CORE NOW!'
          : 'FLY INTO THE SEAM (<420M) · FIRE TORPEDOES INTO REACTOR CORE';
        objectivePos = ds.reactorCore.worldPosition;
        objectiveLabel = 'REACTOR CORE';
      } else if (ds) {
        objectiveDetail = `DEFENSE TOWERS (${nodesTotal - nodesAlive}/${nodesTotal})`;
        let nearestDist = Infinity;
        for (const n of ds.defenseNodes) {
          if (n.destroyed) continue;
          const d = flight.position.distanceTo(n.worldPosition);
          if (d < nearestDist) {
            nearestDist = d;
            objectivePos = n.worldPosition;
            objectiveLabel = n.name.toUpperCase();
          }
        }
      }
    } else {
      const auroraCarriers = auroraCaps.filter((c) => c.type === 'carrier' && !c.destroyed);
      objectiveTitle = 'DEFEND THE CITADEL';
      objectiveDetail = `AURORA FLAGSHIPS (${2 - auroraCarriers.length}/2) — INTERCEPT BOMBERS`;
      if (auroraCarriers.length > 0) {
        let nearestDist = Infinity;
        for (const mc of auroraCarriers) {
          mc.root.getWorldPosition(this.tmpVecB);
          const d = flight.position.distanceTo(this.tmpVecB);
          if (d < nearestDist) {
            nearestDist = d;
            objectivePos = this.tmpVecB.clone();
            objectiveLabel = mc.name.toUpperCase();
          }
        }
      }
    }

    let objectiveMarker: ObjectiveMarkerHud | null = null;
    if (objectivePos) {
      const p = this.projectWorldPoint(objectivePos, camera);
      objectiveMarker = {
        label: objectiveLabel,
        screenX: p.screenX,
        screenY: p.screenY,
        inFront: p.inFront,
        onScreen: p.onScreen,
        edgeAngle: p.edgeAngle,
        distance: flight.position.distanceTo(objectivePos),
      };
    }

    const radarBlips: RadarBlip[] = [];
    flight.getRight(this.tmpRight);
    flight.getForward(this.tmpForward);

    const projectRadar = (worldPos: THREE.Vector3): { x: number; z: number } => {
      this.tmpVecA.copy(worldPos).sub(flight.position);
      const rx = THREE.MathUtils.clamp(this.tmpVecA.dot(this.tmpRight) / RADAR_RANGE, -1, 1);
      const rz = THREE.MathUtils.clamp(-this.tmpVecA.dot(this.tmpForward) / RADAR_RANGE, -1, 1);
      return { x: rx, z: rz };
    };

    if (ds && !ds.destroyed) {
      const dsPos = this.getCitadelWorldPosition(this.tmpVecB);
      const rp = projectRadar(dsPos);
      radarBlips.push({
        id: ds.id,
        x: rp.x,
        z: rp.z,
        kind: 'citadel',
        radius: ds.radius / RADAR_RANGE,
      });
    }

    for (const cap of this.capitalShips) {
      if (cap.destroyed) continue;
      cap.root.getWorldPosition(this.tmpVecB);
      const rp = projectRadar(this.tmpVecB);
      radarBlips.push({
        id: cap.id,
        x: rp.x,
        z: rp.z,
        kind: cap.faction === this.faction ? 'ally_capital' : 'enemy_capital',
        isLocked: cap.id === this.lockedTargetId,
      });
    }

    let allyFightersAlive = this.playerAlive ? 1 : 0;
    let enemyFightersAlive = 0;
    const fighters = combat.getFighters();
    for (let i = 0; i < fighters.length; i++) {
      const f = fighters[i];
      if (!f.alive || f.isPlayer) continue;
      const isAlly = f.faction === this.faction;
      if (isAlly) allyFightersAlive += 1;
      else enemyFightersAlive += 1;

      const rp = projectRadar(f.position);
      radarBlips.push({
        id: f.id,
        x: rp.x,
        z: rp.z,
        kind: isAlly ? 'ally_fighter' : 'enemy_fighter',
        isLocked: f.id === this.lockedTargetId,
      });
    }

    if (objectivePos) {
      const rp = projectRadar(objectivePos);
      radarBlips.push({
        id: 'primary_objective',
        x: rp.x,
        z: rp.z,
        kind: 'objective',
      });
    }

    return {
      boresightX,
      boresightY,
      lockedTarget: lockedTargetHud,
      objectiveMarker,
      damageIndicators,
      attackerWarning,
      attackerAngle,
      killFloaters,
      radarBlips,
      objectiveTitle,
      objectiveDetail,
      citadelIntegrity: dsIntegrity,
      citadelDefenseNodesAlive: nodesAlive,
      citadelDefenseNodesTotal: nodesTotal,
      citadelCoreExposed: coreExposed,
      auroraCapitalAlive: auroraCapsAlive,
      auroraCapitalTotal: auroraCaps.length,
      auroraFlagshipsAlive,
      auroraFlagshipsTotal: Math.max(2, auroraFlagships.length),
      obsidianCapitalAlive: impCapsAlive,
      obsidianCapitalTotal: impCaps.length,
      siegeBeamPhase: this.siegeBeamPhase,
      siegeBeamCharging: this.siegeBeamPhase === 'charging',
      siegeBeamFiring: this.siegeBeamPhase === 'firing',
      siegeBeamChargeRatio: this.siegeBeamChargeRatio,
      siegeBeamCountdownSec: this.siegeBeamCountdownSec,
      allyFightersAlive,
      enemyFightersAlive,
    };
  }

  public dispose(): void {
    this.clearArena();
    this.scene.remove(this.battleGroup);
  }
}
