import * as THREE from 'three';
import type {
  CapitalShipHandle,
  CombatBattleState,
  CombatCallbacks,
  CitadelHandle,
  Faction,
  FighterAgent,
  ShipId,
  ShipModelHandle,
  SoundController,
} from '../types';
import { SHIP_CATALOG } from '../ships/shipCatalog';
import { buildPlayableShip } from '../ships/buildPlayableShip';
import { BrickExplosionSystem } from './BrickExplosionSystem';
import { ProjectileSystem } from './ProjectileSystem';
import { SpaceFX } from './SpaceFX';
import {
  citadelHalfWidthAt,
  citadelSegmentEntry,
  citadelSurfaceRelief,
  createCitadelSolidResult,
  queryCitadelSolid,
} from './citadelSolid';

type AiState = 'dogfight' | 'attack_run' | 'break_off' | 'evade';

interface AiFighterRecord {
  agent: FighterAgent;
  model: ShipModelHandle;
  aiState: AiState;
  stateTimer: number;
  fireCooldown: number;
  secondaryCooldown: number;
  burstShotsLeft: number;
  burstShotTimer: number;
  shieldRegenDelay: number;
  trailTimer: number;
  retargetTimer: number;
  bankAngle: number;
  jinkSeed: number;
  forward: THREE.Vector3;
  attackTargetPos: THREE.Vector3;
  attackTargetId: string | null;
  breakDir: THREE.Vector3;
  lastPos: THREE.Vector3;
  /** Battle elapsedTime when this AI last fired a primary shot at the player (#69 G2). */
  lastFiredAtPlayerTime: number;
  muzzleCursor: number;
  boosting: boolean;
}

/** 60-degree full rear cone (+/-30 deg around player tail +Z) for ON YOUR TAIL gating (#69 G2). */
const REAR_CONE_60_COS = Math.cos(THREE.MathUtils.degToRad(30));

// Restrained iconic rosters (14 per side pool; opening 10v12 Light / 10v10 Dark per #32 B5)
const LIGHT_ROSTER_TEMPLATE: readonly ShipId[] = [
  'kestrel', 'kestrel', 'kestrel', 'kestrel', 'kestrel', 'kestrel',
  'dart', 'dart', 'dart',
  'anvil', 'anvil', 'anvil',
  'halberd', 'halberd',
];

const DARK_ROSTER_TEMPLATE: readonly ShipId[] = [
  'shrike', 'shrike', 'shrike', 'shrike', 'shrike', 'shrike',
  'talon', 'talon', 'talon', 'talon',
  'breaker', 'breaker', 'breaker',
  'revenant',
];

const LIGHT_CALLSIGNS: Record<string, readonly string[]> = {
  kestrel: ['Dawn 2', 'Dawn 3', 'Dawn 4', 'Dawn 5', 'Lark 2', 'Lark 3'],
  dart: ['Swift 1', 'Swift 2', 'Swift 3'],
  anvil: ['Forge 1', 'Forge 2', 'Forge 3'],
  halberd: ['Pike 1', 'Pike 2'],
};

const DARK_CALLSIGNS: Record<string, readonly string[]> = {
  shrike: ['Ash 2', 'Ash 3', 'Ash 4', 'Cinder 1', 'Cinder 2', 'Cinder 3'],
  talon: ['Razor 1', 'Razor 2', 'Razor 3', 'Razor 4'],
  breaker: ['Sledge 1', 'Sledge 2', 'Sledge 3'],
  revenant: ['Warden 1'],
};

/**
 * Swarm AI Dogfighting & Bombing Squadron Controller.
 * Tuned for readable, thrilling Space Battle dogfighting (10v12 Light / 10v10 Dark),
 * fair 15-20% AI accuracy vs the player, snappy 0.5-1.0s player TTK, and locked 60 FPS.
 */
export class SquadronAI {
  private readonly root = new THREE.Group();
  private readonly records: AiFighterRecord[] = [];
  private readonly agentsList: FighterAgent[] = [];
  private readonly recordById = new Map<string, AiFighterRecord>();

  private initialized = false;
  private currentPlayerFaction: Faction = 'light';
  private playerKillsCount = 0;
  private arenaCenter = new THREE.Vector3(0, 0, -180);
  private lightSpawnAnchor = new THREE.Vector3(0, 35, 420);
  private darkSpawnAnchor = new THREE.Vector3(0, 45, -420);
  private enemyFlybyCooldown = 0;
  private maintenanceTimer = 8.0;

  // Scratch vectors & matrices (zero GC churn inside update)
  private readonly worldUp = new THREE.Vector3(0, 1, 0);
  private readonly fallbackUp = new THREE.Vector3(0, 0, 1);
  private readonly tmpDesired = new THREE.Vector3();
  private readonly tmpAvoid = new THREE.Vector3();
  private readonly tmpTargetPos = new THREE.Vector3();
  private readonly tmpTargetVel = new THREE.Vector3();
  private readonly tmpMuzzleWorld = new THREE.Vector3();
  private readonly tmpFireDir = new THREE.Vector3();
  private readonly tmpBack = new THREE.Vector3();
  private readonly tmpRight0 = new THREE.Vector3();
  private readonly tmpUp0 = new THREE.Vector3();
  private readonly tmpRight = new THREE.Vector3();
  private readonly tmpUp = new THREE.Vector3();
  private readonly tmpBasis = new THREE.Matrix4();
  private readonly tmpTrailPos = new THREE.Vector3();
  private readonly tmpDsPos = new THREE.Vector3();
  private readonly solidHit = createCitadelSolidResult();
  private readonly tmpCapPos = new THREE.Vector3();
  private readonly tmpDiff = new THREE.Vector3();
  private readonly tmpNearestAttackerPos = new THREE.Vector3();
  private readonly tmpPlayerBack = new THREE.Vector3();

  constructor(
    private readonly scene: THREE.Scene,
    private readonly projectiles: ProjectileSystem,
    private readonly explosions: BrickExplosionSystem,
    private readonly spaceFX: SpaceFX,
    private readonly sound: SoundController,
    private readonly callbacks: CombatCallbacks
  ) {
    this.root.name = 'BRICK_SquadronAI';
    this.scene.add(this.root);
  }

  initBattle(
    playerFaction: Faction,
    capitalShips: CapitalShipHandle[],
    citadel: CitadelHandle
  ): void {
    this.ensurePoolCreated();
    this.computeBattleAnchors(capitalShips, citadel);
    this.currentPlayerFaction = playerFaction;
    this.playerKillsCount = 0;

    // #53 B1: Real catalog-proportional durability + allies x1.6 durability vs enemies
    for (const rec of this.records) {
      const agent = rec.agent;
      const spec = SHIP_CATALOG[agent.shipId];
      const baseHpScale = spec.aiRole === 'bomber' ? 0.62 : 0.45;
      const baseShieldScale = spec.aiRole === 'bomber' ? 0.55 : 0.42;
      const allyBonus = agent.faction === playerFaction ? 1.6 : 1.0;

      agent.maxHp = Math.max(42, Math.round(spec.maxHull * baseHpScale * allyBonus));
      agent.maxShields = Math.max(0, Math.round(spec.maxShields * baseShieldScale * allyBonus));
      agent.hp = agent.maxHp;
      agent.shields = agent.maxShields;
      agent.alive = false;
      agent.targetId = null;
      rec.lastFiredAtPlayerTime = -999;
      rec.model.root.visible = false;
    }

    // Readable, restrained opening density (#32 B5): Light 10v12, Dark 10v10
    // On Obsidian Armada, prioritize spawning Aurora bombers so the Citadel faces real bomber runs!
    const initialLight = 10;
    const initialDark = playerFaction === 'light' ? 12 : 10;
    this.activateSquadron('light', initialLight, false, playerFaction === 'dark');
    this.activateSquadron('dark', initialDark, false, false);
    this.enemyFlybyCooldown = 3.0;
    this.maintenanceTimer = 8.0;
  }

  reset(): void {
    for (const rec of this.records) {
      rec.agent.alive = false;
      rec.agent.targetId = null;
      rec.lastFiredAtPlayerTime = -999;
      rec.model.root.visible = false;
    }
  }

  private readonly prewarmFrustumSaved = new Map<THREE.Object3D, boolean>();

  /**
   * Ensure all 28 AI fighter models are created, visible, and non-frustum-culled for upfront
   * `renderer.compile()` + `GTAOPass` pre-warm so wave reinforcements never trigger lazy compiles!
   */
  setPrewarmState(enable: boolean): void {
    this.ensurePoolCreated();
    if (enable) {
      this.prewarmFrustumSaved.clear();
      for (let i = 0; i < this.records.length; i++) {
        const rec = this.records[i];
        if (!rec.agent.alive) {
          rec.model.root.position.set(0, -9999, 0);
          rec.model.root.scale.setScalar(0.0001);
        }
        rec.model.root.traverse((obj) => {
          this.prewarmFrustumSaved.set(obj, obj.frustumCulled);
          obj.frustumCulled = false;
        });
        rec.model.root.visible = true;
      }
    } else {
      for (const [obj, prev] of this.prewarmFrustumSaved) {
        obj.frustumCulled = prev;
      }
      this.prewarmFrustumSaved.clear();
      for (let i = 0; i < this.records.length; i++) {
        const rec = this.records[i];
        rec.model.root.scale.setScalar(1);
        rec.model.root.visible = rec.agent.alive;
        if (rec.agent.alive) {
          rec.model.root.position.copy(rec.agent.position);
        }
      }
    }
  }

  getFighters(): FighterAgent[] {
    return this.agentsList;
  }

  getAliveCounts(): { light: number; dark: number } {
    let light = 0;
    let dark = 0;
    for (let i = 0; i < this.records.length; i++) {
      const a = this.records[i].agent;
      if (!a.alive) continue;
      if (a.faction === 'light') light++;
      else dark++;
    }
    return { light, dark };
  }

  /**
   * Reinforce depleted squadrons for an escalating wave (+1 enemy/wave, hard cap 14 per #32 B5).
   */
  spawnWaveReinforcements(waveNumber: number, playerFaction: Faction): void {
    const counts = this.getAliveCounts();
    const enemyFaction: Faction = playerFaction === 'light' ? 'dark' : 'light';
    const baseEnemy = playerFaction === 'light' ? 12 : 10;
    const desiredEnemy = Math.min(14, baseEnemy + Math.max(0, waveNumber - 1));
    const desiredAlly = 10;

    const currentEnemy = enemyFaction === 'light' ? counts.light : counts.dark;
    const currentAlly = playerFaction === 'light' ? counts.light : counts.dark;

    const addEnemy = Math.max(0, desiredEnemy - currentEnemy);
    const addAlly = Math.max(0, desiredAlly - currentAlly);

    if (addEnemy > 0) {
      this.activateSquadron(enemyFaction, addEnemy, true, playerFaction === 'dark');
    }
    if (addAlly > 0) {
      this.activateSquadron(playerFaction, addAlly, true, false);
    }
  }

  /**
   * Apply damage to an AI fighter by ID. Returns true if the fighter was destroyed.
   */
  damageFighter(
    fighterId: string,
    damage: number,
    hitPoint: THREE.Vector3,
    fromPlayer: boolean
  ): boolean {
    const rec = this.recordById.get(fighterId);
    if (!rec || !rec.agent.alive) return false;

    const agent = rec.agent;
    rec.shieldRegenDelay = SHIP_CATALOG[agent.shipId].shieldRegenDelay;

    // On Obsidian Armada, Aurora bombers resist Obsidian AI fire slightly so the Dark player must intercept them!
    const effectiveDamage =
      !fromPlayer &&
      this.currentPlayerFaction === 'dark' &&
      agent.faction === 'light' &&
      agent.role === 'bomber'
        ? damage * 0.68
        : damage;

    let remaining = effectiveDamage;
    const hadShields = agent.shields > 0;
    if (agent.shields > 0) {
      const absorbed = Math.min(agent.shields, remaining);
      agent.shields -= absorbed;
      remaining -= absorbed;
    }
    const shieldBrokeNow = hadShields && agent.shields <= 0;

    if (remaining > 0) {
      agent.hp -= remaining;
    }

    if (agent.hp <= 0) {
      agent.hp = 0;
      agent.shields = 0;
      agent.alive = false;
      agent.targetId = null;
      rec.lastFiredAtPlayerTime = -999;
      rec.model.root.visible = false;

      if (fromPlayer) {
        this.playerKillsCount += 1;
      }

      this.explosions.spawnExplosion(agent.position, 'fighter', agent.brickColors);
      if (fromPlayer) {
        this.sound.playExplosion('fighter', 0);
        this.sound.playBrickShatter(0.95);
      } else {
        this.sound.playExplosion('fighter', 240);
      }
      this.callbacks.onFighterDestroyed(agent, fromPlayer);
      return true;
    }

    // Non-lethal hit feedback + shield break cue (#38 U4)
    if (fromPlayer) {
      if (shieldBrokeNow) {
        this.callbacks.onTargetShieldBreak?.(agent.id, agent.position.clone());
        this.sound.playShieldBreak?.();
      }
      this.sound.playHit(hadShields && remaining <= 0);
    }
    if (hadShields && remaining <= 0) {
      this.explosions.spawnEnergyImpact(hitPoint, 'cyan', 4, 0.65);
    } else {
      this.explosions.spawnExplosion(hitPoint, 'hit', agent.brickColors, 0.75);
    }

    // Restrained evade (#32 B6): 30% chance, ONLY once shields are down, 0.9-1.4s @ 1.05*maxSpeed!
    if (
      agent.shields <= 0 &&
      rec.aiState !== 'evade' &&
      Math.random() < 0.30
    ) {
      rec.aiState = 'evade';
      rec.stateTimer = 0.9 + Math.random() * 0.5;
      rec.boosting = false;
      rec.jinkSeed = Math.random() * Math.PI * 2;
    }

    return false;
  }

  update(dt: number, state: CombatBattleState, battleElapsedSec?: number): void {
    const safeDt = Math.min(dt, 0.05);
    const battleTime = battleElapsedSec ?? state.battleElapsedSec ?? state.elapsedTime;
    if (this.enemyFlybyCooldown > 0) this.enemyFlybyCooldown -= safeDt;

    // Restrained maintenance every 8s (#32 B5 + #53 B1):
    // Enemies +3 when < 7 (cap 14); allies maintain floor >= 6 (+2 every 8s, cap 10)!
    this.maintenanceTimer -= safeDt;
    if (this.maintenanceTimer <= 0) {
      this.maintenanceTimer = 8.0;
      const counts = this.getAliveCounts();
      const enemyFaction: Faction = state.playerFaction === 'light' ? 'dark' : 'light';
      const allyFaction: Faction = state.playerFaction;
      const enemyAlive = enemyFaction === 'light' ? counts.light : counts.dark;
      const allyAlive = allyFaction === 'light' ? counts.light : counts.dark;

      if (enemyAlive < 7) {
        this.activateSquadron(
          enemyFaction,
          Math.min(3, 14 - enemyAlive),
          true,
          state.playerFaction === 'dark'
        );
      } else if (state.playerFaction === 'dark') {
        // Ensure Aurora Citadel bomber threat stays alive if Dark player isn't intercepting
        let auroraBombersAlive = 0;
        for (let i = 0; i < this.records.length; i++) {
          const a = this.records[i].agent;
          if (a.alive && a.faction === 'light' && a.role === 'bomber') auroraBombersAlive++;
        }
        if (auroraBombersAlive < 3 && enemyAlive < 14) {
          this.activateSquadron('light', Math.min(2, 14 - enemyAlive), true, true);
        }
      }
      if (allyAlive < 6) {
        this.activateSquadron(allyFaction, Math.min(Math.max(2, 6 - allyAlive), 10 - allyAlive), true, false);
      } else if (allyAlive < 8) {
        this.activateSquadron(allyFaction, Math.min(2, 10 - allyAlive), true, false);
      }
    }

    state.citadel.root.getWorldPosition(this.tmpDsPos);

    // #85 P1: Escalating threat across waves, kills, and seam-run climax
    const escalation = THREE.MathUtils.clamp(
      (state.waveNumber - 1) * 0.35 +
        Math.min(0.45, this.playerKillsCount * 0.05) +
        (state.citadel.coreExposed ? 0.55 : 0),
      0,
      1
    );

    // Count active enemy attackers targeting the player & compute strict G2 rear-threat status:
    // ON YOUR TAIL triggers ONLY when within 300m, inside 60 deg rear cone, AND fired within 1.5s!
    const maxPlayerAttackers = escalation >= 0.5 ? 3 : 2;
    let playerAttackers = 0;

    // Player nose points -Z, so tail / rear axis is local +Z
    this.tmpPlayerBack
      .set(0, 0, 1)
      .applyQuaternion(state.player.quaternion)
      .normalize();

    let bestQualifyingDist = Infinity;
    let bestQualifyingId: string | null = null;
    let hasQualifying = false;

    let nearestDist = Infinity;
    let nearestId: string | null = null;
    let nearestFiredRecently = false;
    let nearestInRearCone = false;
    let hasNearest = false;

    for (let i = 0; i < this.records.length; i++) {
      const rec = this.records[i];
      const a = rec.agent;
      if (!a.alive || a.faction === state.player.faction || a.targetId !== state.player.id) {
        continue;
      }
      playerAttackers++;

      const dist = a.position.distanceTo(state.player.position);
      const firedRecently = battleTime - rec.lastFiredAtPlayerTime <= 1.5;
      let inRearCone = false;
      if (dist > 0.1) {
        this.tmpDiff
          .subVectors(a.position, state.player.position)
          .divideScalar(dist);
        inRearCone = this.tmpDiff.dot(this.tmpPlayerBack) >= REAR_CONE_60_COS;
      }

      if (dist <= 300 && inRearCone && firedRecently && dist < bestQualifyingDist) {
        bestQualifyingDist = dist;
        bestQualifyingId = a.id;
        this.tmpNearestAttackerPos.copy(a.position);
        hasQualifying = true;
      }

      if (dist < nearestDist) {
        nearestDist = dist;
        nearestId = a.id;
        nearestFiredRecently = firedRecently;
        nearestInRearCone = inRearCone;
        if (!hasQualifying) {
          this.tmpNearestAttackerPos.copy(a.position);
        }
        hasNearest = true;
      }
    }

    if (hasQualifying) {
      this.callbacks.onAttackerStatus?.(
        playerAttackers,
        this.tmpNearestAttackerPos,
        bestQualifyingId,
        true,
        bestQualifyingDist,
        true
      );
    } else {
      this.callbacks.onAttackerStatus?.(
        playerAttackers,
        hasNearest ? this.tmpNearestAttackerPos : null,
        nearestId,
        nearestFiredRecently,
        hasNearest ? nearestDist : Infinity,
        nearestInRearCone
      );
    }

    for (let i = 0; i < this.records.length; i++) {
      const rec = this.records[i];
      const agent = rec.agent;
      if (!agent.alive) continue;

      const spec = SHIP_CATALOG[agent.shipId];

      // If externally repositioned (e.g. QA spawnCrossingFighter()), sync internal heading cleanly
      if (agent.position.distanceToSquared(rec.lastPos) > 45 * 45) {
        if (agent.velocity.lengthSq() > 1) {
          rec.forward.copy(agent.velocity).normalize();
          agent.speed = agent.velocity.length();
        }
        rec.aiState = 'dogfight';
        rec.retargetTimer = 2.0;
      }

      // Shield regeneration
      if (rec.shieldRegenDelay > 0) {
        rec.shieldRegenDelay -= safeDt;
      } else if (agent.shields < agent.maxShields) {
        agent.shields = Math.min(
          agent.maxShields,
          agent.shields + spec.shieldRegenRate * 0.45 * safeDt
        );
      }

      // Periodic target selection & role assignment
      rec.stateTimer -= safeDt;
      rec.retargetTimer -= safeDt;
      if (rec.retargetTimer <= 0) {
        rec.retargetTimer = 1.8 + Math.random() * 1.6;
        playerAttackers = this.pickTargetForFighter(
          rec,
          state,
          playerAttackers,
          maxPlayerAttackers,
          battleTime
        );
      }

      // Compute desired flight direction from AI state
      this.computeDesiredDirection(rec, state, battleTime);

      // Smooth obstacle avoidance & arena containment
      this.applyObstacleAvoidance(rec, state, i);

      // Turn fighter smoothly toward desired direction & compute banking angle
      this.tmpDesired.normalize();

      this.tmpBack.copy(rec.forward).negate();
      const upRef = Math.abs(this.tmpBack.y) > 0.94 ? this.fallbackUp : this.worldUp;
      this.tmpRight0.crossVectors(upRef, this.tmpBack).normalize();

      const lateralTurn = THREE.MathUtils.clamp(
        this.tmpRight0.dot(this.tmpDesired),
        -1,
        1
      );
      const targetBank = -lateralTurn * (rec.aiState === 'evade' ? 0.95 : 0.85);
      rec.bankAngle = THREE.MathUtils.lerp(
        rec.bankAngle,
        targetBank,
        Math.min(1, safeDt * 4.2)
      );

      // #85 P2: AI turn rate margin (0.70 * min(pitch, yaw), x1.08 evading) so players out-turn same-class & Interceptors
      const turnRate =
        0.70 * Math.min(spec.pitchRate, spec.yawRate) * (rec.aiState === 'evade' ? 1.08 : 1.0);
      const maxAngle = turnRate * safeDt;
      const dot = THREE.MathUtils.clamp(rec.forward.dot(this.tmpDesired), -1, 1);
      const angle = Math.acos(dot);
      if (angle > 0.001) {
        const blend = Math.min(1, maxAngle / angle);
        rec.forward.lerp(this.tmpDesired, blend).normalize();
      }

      // Speed control (#32 B6 + #115 P1: pursuers match player cruise cleanly at 80-220m instead of overshooting!)
      let targetSpeed =
        rec.aiState === 'evade'
          ? spec.maxSpeed * 1.05
          : rec.boosting
            ? spec.maxSpeed * 1.15
            : rec.aiState === 'attack_run'
              ? spec.maxSpeed * 0.88
              : spec.maxSpeed * (0.74 + 0.2 * Math.max(0, dot));
      if (
        rec.aiState === 'dogfight' &&
        agent.targetId === state.player.id &&
        state.player.alive
      ) {
        const distToPlayer = agent.position.distanceTo(state.player.position);
        if (distToPlayer < 210 && distToPlayer > 55) {
          targetSpeed = Math.min(
            targetSpeed,
            Math.max(spec.minSpeed + 10, state.player.speed * 1.08)
          );
        }
      }
      agent.speed = THREE.MathUtils.lerp(
        agent.speed,
        targetSpeed,
        Math.min(1, safeDt * 2.5)
      );

      agent.velocity.copy(rec.forward).multiplyScalar(agent.speed);
      agent.position.addScaledVector(agent.velocity, safeDt);
      rec.lastPos.copy(agent.position);

      // Update right-handed orientation quaternion (-Z forward, Y up, banked into turn)
      this.tmpBack.copy(rec.forward).negate();
      const upVec = Math.abs(this.tmpBack.y) > 0.95 ? this.fallbackUp : this.worldUp;
      this.tmpRight0.crossVectors(upVec, this.tmpBack).normalize();
      this.tmpUp0.crossVectors(this.tmpBack, this.tmpRight0).normalize();

      const cb = Math.cos(rec.bankAngle);
      const sb = Math.sin(rec.bankAngle);
      this.tmpRight.copy(this.tmpRight0).multiplyScalar(cb).addScaledVector(this.tmpUp0, sb);
      this.tmpUp.copy(this.tmpUp0).multiplyScalar(cb).addScaledVector(this.tmpRight0, -sb);

      this.tmpBasis.makeBasis(this.tmpRight, this.tmpUp, this.tmpBack);
      agent.quaternion.setFromRotationMatrix(this.tmpBasis);

      rec.model.root.position.copy(agent.position);
      rec.model.root.quaternion.copy(agent.quaternion);

      if (rec.model.updateAnimation) {
        rec.model.updateAnimation(safeDt, battleTime, {
          combatMode: true,
          throttle: agent.speed / spec.maxSpeed,
          boosting: rec.boosting,
          bankAngle: rec.bankAngle,
        });
      }

      // Weapons firing logic (scales smoothly with escalation)
      this.updateWeapons(rec, state, safeDt, escalation, battleTime);

      // Subtle sleek engine exhaust contrails (#31 #5: Shrikes use faint ice-blue 0x9fd8ff, NEVER green!)
      rec.trailTimer -= safeDt;
      if (rec.trailTimer <= 0) {
        rec.trailTimer = 0.085 + Math.random() * 0.035;
        this.tmpTrailPos
          .copy(agent.position)
          .addScaledVector(rec.forward, -agent.boundingRadius * 0.9);
        const trailHex =
          agent.faction === 'light'
            ? agent.shipId === 'anvil' || agent.shipId === 'halberd'
              ? 0xffaa66
              : 0xff7b60
            : 0x9fd8ff;
        this.spaceFX.emitTrail(
          this.tmpTrailPos,
          rec.forward,
          trailHex,
          agent.role === 'bomber' ? 0.42 : 0.35,
          3.0,
          0.22,
          0.9
        );
      }

      // Iconic Shrike scream flyby audio when an Obsidian fighter zips past the camera
      if (
        agent.faction === 'dark' &&
        this.enemyFlybyCooldown <= 0 &&
        agent.position.distanceToSquared(state.camera.position) < 88 * 88
      ) {
        this.enemyFlybyCooldown = 5.5 + Math.random() * 2.5;
        this.sound.playEnemyFlyby();
      }
    }
  }

  private ensurePoolCreated(): void {
    if (this.initialized) return;
    this.initialized = true;

    const counters: Record<string, number> = {};
    const createPoolForRoster = (roster: readonly ShipId[], faction: Faction): void => {
      const callsignMap = faction === 'light' ? LIGHT_CALLSIGNS : DARK_CALLSIGNS;
      for (let i = 0; i < roster.length; i++) {
        const shipId = roster[i];
        const idx = counters[shipId] ?? 0;
        counters[shipId] = idx + 1;

        const spec = SHIP_CATALOG[shipId];
        const model = buildPlayableShip(shipId, { detail: 'ai' });
        model.root.visible = false;
        this.root.add(model.root);

        const names = callsignMap[shipId];
        const callsign = names ? names[idx % names.length] : `${spec.name} ${idx + 1}`;
        const id = `ai_${faction}_${shipId}_${idx}`;

        // #53 B1: Base catalog-proportional durability (allies get x1.6 in initBattle)
        const aiHpScale = spec.aiRole === 'bomber' ? 0.62 : 0.45;
        const aiShieldScale = spec.aiRole === 'bomber' ? 0.55 : 0.42;

        const agent: FighterAgent = {
          id,
          name: `${callsign} (${spec.name})`,
          shipId,
          faction,
          role: spec.aiRole,
          isPlayer: false,
          alive: false,
          position: new THREE.Vector3(),
          velocity: new THREE.Vector3(),
          quaternion: new THREE.Quaternion(),
          speed: spec.maxSpeed * 0.8,
          hp: Math.max(42, Math.round(spec.maxHull * aiHpScale)),
          maxHp: Math.max(42, Math.round(spec.maxHull * aiHpScale)),
          shields: Math.max(0, Math.round(spec.maxShields * aiShieldScale)),
          maxShields: Math.max(0, Math.round(spec.maxShields * aiShieldScale)),
          boundingRadius: Math.max(5.5, model.boundingRadius),
          brickColors: model.brickColors,
          model,
          targetId: null,
        };

        const rec: AiFighterRecord = {
          agent,
          model,
          aiState: spec.aiRole === 'bomber' ? 'attack_run' : 'dogfight',
          stateTimer: 2 + Math.random() * 4,
          fireCooldown: 1.2 + Math.random() * 1.8,
          secondaryCooldown: 7 + Math.random() * 8,
          burstShotsLeft: 0,
          burstShotTimer: 0,
          shieldRegenDelay: 0,
          trailTimer: Math.random() * 0.08,
          retargetTimer: 1.5 + Math.random() * 1.5,
          bankAngle: 0,
          jinkSeed: Math.random() * Math.PI * 2,
          forward: new THREE.Vector3(0, 0, faction === 'light' ? -1 : 1),
          attackTargetPos: new THREE.Vector3(),
          attackTargetId: null,
          breakDir: new THREE.Vector3(0, 1, 0),
          lastPos: new THREE.Vector3(),
          lastFiredAtPlayerTime: -999,
          muzzleCursor: 0,
          boosting: false,
        };

        this.records.push(rec);
        this.agentsList.push(agent);
        this.recordById.set(id, rec);
      }
    };

    createPoolForRoster(LIGHT_ROSTER_TEMPLATE, 'light');
    createPoolForRoster(DARK_ROSTER_TEMPLATE, 'dark');
  }

  private computeBattleAnchors(
    capitalShips: CapitalShipHandle[],
    citadel: CitadelHandle
  ): void {
    const lightAvg = new THREE.Vector3();
    let lightN = 0;
    const darkAvg = new THREE.Vector3();
    let darkN = 0;

    for (const cap of capitalShips) {
      cap.root.getWorldPosition(this.tmpCapPos);
      if (cap.faction === 'light') {
        lightAvg.add(this.tmpCapPos);
        lightN++;
      } else {
        darkAvg.add(this.tmpCapPos);
        darkN++;
      }
    }

    citadel.root.getWorldPosition(this.tmpDsPos);

    if (lightN > 0) {
      lightAvg.divideScalar(lightN);
      this.lightSpawnAnchor.copy(lightAvg).add(new THREE.Vector3(0, 45, -70));
    } else {
      this.lightSpawnAnchor.set(0, 35, 420);
    }

    if (darkN > 0) {
      darkAvg.divideScalar(darkN);
      this.darkSpawnAnchor.copy(darkAvg).add(new THREE.Vector3(0, 45, 95));
    } else {
      // 170 clear of the station's +Z face at this height.
      const faceZ = citadel.shape ? citadelHalfWidthAt(citadel.shape, 45) : citadel.radius;
      this.darkSpawnAnchor
        .copy(this.tmpDsPos)
        .add(new THREE.Vector3(0, 45, faceZ + 170));
    }

    this.arenaCenter.addVectors(this.lightSpawnAnchor, this.darkSpawnAnchor).multiplyScalar(0.5);
  }

  private activateSquadron(
    faction: Faction,
    countToSpawn: number,
    isReinforcement: boolean,
    prioritizeBombers = false
  ): void {
    const anchor = faction === 'light' ? this.lightSpawnAnchor : this.darkSpawnAnchor;
    const dirZ = faction === 'light' ? -1 : 1;
    let spawned = 0;

    // Two passes when prioritizeBombers=true: spawn bombers first so Obsidian Armada faces real Citadel raids!
    const passes = prioritizeBombers ? 2 : 1;
    for (let pass = 0; pass < passes && spawned < countToSpawn; pass++) {
      for (let i = 0; i < this.records.length && spawned < countToSpawn; i++) {
        const rec = this.records[i];
        if (rec.agent.faction !== faction || rec.agent.alive) continue;
        if (prioritizeBombers && pass === 0 && rec.agent.role !== 'bomber') continue;

        const agent = rec.agent;
        const spec = SHIP_CATALOG[agent.shipId];
        agent.alive = true;
        agent.hp = agent.maxHp;
        agent.shields = agent.maxShields;
        agent.targetId = null;

        const spreadX = (Math.random() - 0.5) * (isReinforcement ? 560 : 520);
        const spreadY = (Math.random() - 0.5) * 200;
        const spreadZ = isReinforcement
          ? (faction === 'light' ? 90 : -90) + (Math.random() - 0.5) * 160
          : (Math.random() - 0.5) * 260;

        agent.position.set(
          anchor.x + spreadX,
          anchor.y + spreadY,
          anchor.z + spreadZ
        );
        rec.forward
          .set((Math.random() - 0.5) * 0.25, (Math.random() - 0.5) * 0.14, dirZ)
          .normalize();
        agent.speed = spec.maxSpeed * 0.8;
        agent.velocity.copy(rec.forward).multiplyScalar(agent.speed);
        rec.aiState = agent.role === 'bomber' ? 'attack_run' : 'dogfight';
        rec.stateTimer = 3 + Math.random() * 4;
        rec.retargetTimer = isReinforcement
          ? 0.5 + Math.random() * 0.9
          : prioritizeBombers && agent.role === 'bomber'
            ? 0.4 + Math.random() * 0.8
            : 2.0 + Math.random() * 2.0;
        rec.fireCooldown = 1.4 + Math.random() * 1.8;
        rec.secondaryCooldown =
          prioritizeBombers && agent.role === 'bomber'
            ? 5.0 + Math.random() * 3.5
            : 7 + Math.random() * 7;
        rec.burstShotsLeft = 0;
        rec.bankAngle = 0;
        rec.boosting = false;
        rec.lastFiredAtPlayerTime = -999;

        rec.model.root.position.copy(agent.position);
        rec.lastPos.copy(agent.position);
        rec.model.root.visible = true;

        if (isReinforcement) {
          this.explosions.spawnEnergyImpact(agent.position, 'cyan', 3, 0.9);
        }

        spawned++;
      }
    }
  }

  private pickTargetForFighter(
    rec: AiFighterRecord,
    state: CombatBattleState,
    playerAttackers: number,
    maxPlayerAttackers: number,
    battleTime: number
  ): number {
    const agent = rec.agent;

    // Bombers prefer strategic capital ships & Citadel targets
    if (agent.role === 'bomber' && rec.aiState !== 'evade') {
      if (agent.faction === 'light') {
        const ds = state.citadel;
        // #85 P0: On Obsidian Armada, Aurora bombers aggressively assault Citadel towers & core (92%!)
        // On Aurora Fleet, they mostly attack Dreadnoughts so idle Light never auto-wins!
        const prioritizeCitadel =
          !ds.destroyed && (state.playerFaction === 'dark' ? Math.random() < 0.92 : Math.random() < 0.35);

        if (prioritizeCitadel) {
          if (ds.coreExposed && !ds.reactorCore.destroyed) {
            rec.attackTargetId = ds.reactorCore.id;
            rec.attackTargetPos.copy(ds.reactorCore.worldPosition);
            agent.targetId = ds.reactorCore.id;
            rec.aiState = 'attack_run';
            return playerAttackers;
          }
          let aliveNodeCount = 0;
          for (let nIdx = 0; nIdx < ds.defenseNodes.length; nIdx++) {
            if (!ds.defenseNodes[nIdx].destroyed) aliveNodeCount++;
          }
          if (aliveNodeCount > 0) {
            let pickIdx = Math.floor(Math.random() * aliveNodeCount);
            for (let nIdx = 0; nIdx < ds.defenseNodes.length; nIdx++) {
              const node = ds.defenseNodes[nIdx];
              if (node.destroyed) continue;
              if (pickIdx-- === 0) {
                rec.attackTargetId = node.id;
                rec.attackTargetPos.copy(node.worldPosition);
                agent.targetId = node.id;
                rec.aiState = 'attack_run';
                return playerAttackers;
              }
            }
          }
        }
      }

      let bestCap: CapitalShipHandle | null = null;
      let bestDistSq = Infinity;
      for (const cap of state.capitalShips) {
        if (cap.destroyed || cap.faction === agent.faction) continue;
        cap.root.getWorldPosition(this.tmpCapPos);
        const dSq = agent.position.distanceToSquared(this.tmpCapPos);
        if (dSq < bestDistSq) {
          bestDistSq = dSq;
          bestCap = cap;
        }
      }
      if (bestCap) {
        let aliveSubCount = 0;
        for (let sIdx = 0; sIdx < bestCap.subsystems.length; sIdx++) {
          if (!bestCap.subsystems[sIdx].destroyed) aliveSubCount++;
        }
        if (aliveSubCount > 0 && Math.random() < 0.65) {
          let pickIdx = Math.floor(Math.random() * aliveSubCount);
          for (let sIdx = 0; sIdx < bestCap.subsystems.length; sIdx++) {
            const sub = bestCap.subsystems[sIdx];
            if (sub.destroyed) continue;
            if (pickIdx-- === 0) {
              rec.attackTargetId = sub.id;
              rec.attackTargetPos.copy(sub.worldPosition);
              agent.targetId = sub.id;
              break;
            }
          }
        } else {
          bestCap.root.getWorldPosition(rec.attackTargetPos);
          rec.attackTargetId = bestCap.id;
          agent.targetId = bestCap.id;
        }
        rec.aiState = 'attack_run';
        return playerAttackers;
      }
    }

    // Keep current player lock if still valid and within range (up to attacker cap)
    if (
      agent.targetId === state.player.id &&
      state.player.alive &&
      agent.position.distanceTo(state.player.position) < 2200 &&
      playerAttackers <= maxPlayerAttackers
    ) {
      return playerAttackers;
    }

    // Fighters / Interceptors / Escorts hunt opposing starfighters
    // On Obsidian Armada, Obsidian AI leaves Aurora bombers primarily for the Dark player to intercept!
    let bestFighterId: string | null = null;
    let bestScore = Infinity;

    for (let i = 0; i < this.records.length; i++) {
      const other = this.records[i].agent;
      if (!other.alive || other.faction === agent.faction) continue;
      const d = agent.position.distanceTo(other.position);
      const bomberWeight =
        state.playerFaction === 'dark' && agent.faction === 'dark' && other.role === 'bomber'
          ? 2.1
          : other.role === 'bomber'
            ? 0.68
            : 1.0;
      const score = d * bomberWeight;
      if (score < bestScore) {
        bestScore = score;
        bestFighterId = other.id;
      }
    }

    // #115 P1 + #128 P0: Reliable 1-2 interceptor pursuit strictly after 5s per-battle spawn grace!
    if (
      battleTime > 5.0 &&
      state.player.alive &&
      state.player.faction !== agent.faction &&
      playerAttackers < maxPlayerAttackers &&
      agent.targetId !== state.player.id
    ) {
      const distPlayer = agent.position.distanceTo(state.player.position);
      const engageRange = playerAttackers === 0 ? 2000 : 1600;
      const engageProb = playerAttackers === 0 ? 0.55 : 0.28;
      if (distPlayer < engageRange && Math.random() < engageProb) {
        bestFighterId = state.player.id;
        playerAttackers++;
      }
    }

    if (agent.targetId === state.player.id && bestFighterId !== state.player.id) {
      playerAttackers = Math.max(0, playerAttackers - 1);
    }

    agent.targetId = bestFighterId;
    if (rec.aiState !== 'evade' && rec.aiState !== 'break_off') {
      rec.aiState = 'dogfight';
    }
    return playerAttackers;
  }

  private computeDesiredDirection(
    rec: AiFighterRecord,
    state: CombatBattleState,
    battleTime: number
  ): void {
    const agent = rec.agent;

    if (rec.aiState === 'evade') {
      if (rec.stateTimer <= 0) {
        rec.aiState = agent.role === 'bomber' ? 'attack_run' : 'dogfight';
        rec.boosting = false;
      } else {
        const t = battleTime * 2.8 + rec.jinkSeed;
        this.tmpDesired
          .copy(rec.forward)
          .add(
            this.tmpDiff.set(
              Math.cos(t) * 0.78,
              Math.sin(t * 1.2) * 0.52,
              Math.sin(t * 0.7) * 0.35
            )
          );
        return;
      }
    }

    if (rec.aiState === 'break_off') {
      if (rec.stateTimer <= 0) {
        rec.aiState = 'attack_run';
        rec.boosting = false;
      } else {
        this.tmpDesired.copy(rec.breakDir);
        return;
      }
    }

    if (rec.aiState === 'attack_run' && rec.attackTargetId) {
      const valid = this.refreshStrategicTargetPos(rec.attackTargetId, state, this.tmpTargetPos);
      if (!valid) {
        rec.attackTargetId = null;
        rec.retargetTimer = 0;
        rec.aiState = 'dogfight';
      } else {
        rec.attackTargetPos.copy(this.tmpTargetPos);
        this.tmpDesired.subVectors(this.tmpTargetPos, agent.position);
        const dist = this.tmpDesired.length();
        if (dist < 145) {
          rec.aiState = 'break_off';
          rec.stateTimer = 2.6 + Math.random() * 1.4;
          rec.boosting = false;
          rec.breakDir
            .subVectors(agent.position, this.tmpTargetPos)
            .normalize()
            .add(
              this.tmpDiff.set(
                (Math.random() - 0.5) * 1.2,
                0.85,
                (Math.random() - 0.5) * 1.2
              )
            )
            .normalize();
          this.tmpDesired.copy(rec.breakDir);
        } else if (rec.attackTargetId.startsWith('citadel_')) {
          this.steerAroundCitadel(agent.position, state);
        }
        return;
      }
    }

    const hasEnemy = this.resolveFighterTarget(
      agent.targetId ?? null,
      state,
      this.tmpTargetPos,
      this.tmpTargetVel
    );

    if (hasEnemy) {
      const spec = SHIP_CATALOG[agent.shipId];
      const dist = agent.position.distanceTo(this.tmpTargetPos);
      const breakDist = agent.targetId === state.player.id ? 40 : 56;
      if (dist < breakDist) {
        rec.aiState = 'evade';
        rec.stateTimer = agent.targetId === state.player.id ? 0.65 : 1.0;
        rec.jinkSeed = Math.random() * Math.PI * 2;
      }
      const leadTime = Math.min(0.85, dist / spec.primaryBoltSpeed);
      this.tmpDesired
        .copy(this.tmpTargetPos)
        .addScaledVector(this.tmpTargetVel, leadTime)
        .sub(agent.position);
      rec.boosting =
        agent.targetId === state.player.id
          ? dist > 230
          : dist > 520 && dist < 900;
      return;
    }

    const orbitAngle = battleTime * 0.25 + rec.jinkSeed;
    this.tmpDesired.set(
      this.arenaCenter.x + Math.cos(orbitAngle) * 320 - agent.position.x,
      this.arenaCenter.y + Math.sin(orbitAngle * 1.7) * 100 - agent.position.y,
      this.arenaCenter.z + Math.sin(orbitAngle) * 320 - agent.position.z
    );
  }

  /**
   * Attack run on a station subsystem (`tmpTargetPos`): while the hull blocks the line of fire,
   * circle the station toward the subsystem's side instead of flying into the hull. Each leg
   * turns at most 45 degrees round the station at a radius that clears the pyramid corners.
   * The reactor core is approached down the nearest lane, level with the seam.
   */
  private steerAroundCitadel(pos: THREE.Vector3, state: CombatBattleState): void {
    const ds = state.citadel;
    const shape = ds.shape;
    if (!shape || ds.destroyed) return;
    const o = this.tmpDsPos;
    const px = pos.x - o.x;
    const py = pos.y - o.y;
    const pz = pos.z - o.z;
    const tx = this.tmpTargetPos.x - o.x;
    const ty = this.tmpTargetPos.y - o.y;
    const tz = this.tmpTargetPos.z - o.z;
    const dx = tx - px;
    const dy = ty - py;
    const dz = tz - pz;
    const len = Math.sqrt(dx * dx + dy * dy + dz * dz);
    if (len < 1) return;
    // Test the line of fire to a little short of the target, which is mounted on the hull.
    const relief = citadelSurfaceRelief(shape);
    const t = Math.max(0, len - relief * 5) / len;
    if (citadelSegmentEntry(shape, px, py, pz, px + dx * t, py + dy * t, pz + dz * t, relief) < 0) {
      return;
    }

    const quarter = Math.PI / 2;
    const fromAng = Math.atan2(px, pz);
    const onCore = Math.hypot(tx, tz) < shape.coreRadius * 2;
    const toAng = onCore ? Math.round(fromAng / quarter) * quarter : Math.atan2(tx, tz);
    let turn = toAng - fromAng;
    while (turn > Math.PI) turn -= Math.PI * 2;
    while (turn < -Math.PI) turn += Math.PI * 2;
    const legAng = fromAng + THREE.MathUtils.clamp(turn, -quarter / 2, quarter / 2);
    const ring = (shape.baseHalfWidth * Math.SQRT2 + 80) / Math.cos(quarter / 4);
    this.tmpDesired.set(
      o.x + Math.sin(legAng) * ring - pos.x,
      o.y + (onCore ? 0 : ty) - pos.y,
      o.z + Math.cos(legAng) * ring - pos.z
    );
  }

  private applyObstacleAvoidance(
    rec: AiFighterRecord,
    state: CombatBattleState,
    selfIndex: number
  ): void {
    const pos = rec.agent.position;
    this.tmpAvoid.set(0, 0, 0);

    const ds = state.citadel;
    if (!ds.destroyed && ds.shape) {
      this.tmpDiff.subVectors(pos, this.tmpDsPos);
      const safeClearance =
        rec.aiState === 'attack_run' && rec.agent.faction === 'light' ? 38 : 80;
      const hull = queryCitadelSolid(
        ds.shape,
        this.tmpDiff.x,
        this.tmpDiff.y,
        this.tmpDiff.z,
        safeClearance,
        this.solidHit
      );
      if (hull.inside) {
        const push = hull.depth / 48;
        this.tmpAvoid.addScaledVector(hull.normal, push * 3.2);
      }
    }

    for (let i = 0; i < state.capitalShips.length; i++) {
      const cap = state.capitalShips[i];
      if (cap.destroyed) continue;
      cap.root.getWorldPosition(this.tmpCapPos);
      this.tmpDiff.subVectors(pos, this.tmpCapPos);
      const distCap = this.tmpDiff.length();
      const clearR = cap.boundingRadius * 0.68 + 40;
      if (distCap < clearR && distCap > 0.1) {
        const push = (clearR - distCap) / 45;
        this.tmpAvoid.addScaledVector(this.tmpDiff, (push * 2.4) / distCap);
      }
    }

    const isHuntingPlayer = rec.agent.targetId === state.player.id;
    this.tmpDiff.subVectors(this.arenaCenter, pos);
    const arenaDist = this.tmpDiff.length();
    const arenaLimit = isHuntingPlayer
      ? Math.max(1800, state.player.position.distanceTo(this.arenaCenter) + 350)
      : 880;
    if (arenaDist > arenaLimit) {
      const pull = (arenaDist - arenaLimit) / 260;
      this.tmpAvoid.addScaledVector(this.tmpDiff, (pull * 1.9) / arenaDist);
    }

    const yLimit = isHuntingPlayer
      ? Math.max(320, Math.abs(state.player.position.y) + 220)
      : 320;
    if (Math.abs(pos.y) > yLimit) {
      this.tmpAvoid.y -= Math.sign(pos.y) * ((Math.abs(pos.y) - yLimit) / 130);
    }

    const n = this.records.length;
    for (let k = 1; k <= 4; k++) {
      const other = this.records[(selfIndex + k * 5) % n].agent;
      if (!other.alive) continue;
      this.tmpDiff.subVectors(pos, other.position);
      const dSq = this.tmpDiff.lengthSq();
      if (dSq > 0.01 && dSq < 36 * 36) {
        const d = Math.sqrt(dSq);
        this.tmpAvoid.addScaledVector(this.tmpDiff, ((36 - d) / 36) * 1.35 / d);
      }
    }

    if (this.tmpDesired.lengthSq() > 0.001) {
      this.tmpDesired.normalize();
    }
    this.tmpDesired.add(this.tmpAvoid);
  }

  private updateWeapons(
    rec: AiFighterRecord,
    state: CombatBattleState,
    dt: number,
    escalation: number,
    battleTime: number
  ): void {
    const agent = rec.agent;
    const spec = SHIP_CATALOG[agent.shipId];

    if (rec.fireCooldown > 0) rec.fireCooldown -= dt;
    if (rec.secondaryCooldown > 0) rec.secondaryCooldown -= dt;

    let hasTarget = false;
    let targetingPlayer = false;
    let attackingCitadelOnDark = false;
    if (rec.aiState === 'attack_run' && rec.attackTargetId) {
      this.tmpTargetPos.copy(rec.attackTargetPos);
      this.tmpTargetVel.set(0, 0, 0);
      hasTarget = true;
      attackingCitadelOnDark =
        state.playerFaction === 'dark' &&
        agent.faction === 'light' &&
        (rec.attackTargetId.startsWith('citadel_') || rec.attackTargetId === state.citadel.id);
    } else if (agent.targetId) {
      targetingPlayer = agent.targetId === state.player.id;
      hasTarget = this.resolveFighterTarget(
        agent.targetId,
        state,
        this.tmpTargetPos,
        this.tmpTargetVel
      );
    }

    if (!hasTarget) return;

    const dist = agent.position.distanceTo(this.tmpTargetPos);
    const maxFireRange = attackingCitadelOnDark
      ? 580
      : rec.aiState === 'attack_run'
        ? 490
        : targetingPlayer
          ? 500
          : 420;
    if (dist > maxFireRange || dist < 32) return;

    const rawLead = Math.min(0.92, dist / spec.primaryBoltSpeed);
    const leadError = targetingPlayer ? 0.94 + Math.random() * 0.12 : 0.94;
    this.tmpFireDir
      .copy(this.tmpTargetPos)
      .addScaledVector(this.tmpTargetVel, rawLead * leadError)
      .sub(agent.position)
      .normalize();

    const aimDot = rec.forward.dot(this.tmpFireDir);

    const requiredAimDot = targetingPlayer ? 0.965 : attackingCitadelOnDark ? 0.93 : 0.96;

    if (rec.burstShotsLeft > 0) {
      rec.burstShotTimer -= dt;
      if (rec.burstShotTimer <= 0 && aimDot > requiredAimDot) {
        this.fireAiPrimaryShot(
          rec,
          spec,
          targetingPlayer,
          battleTime,
          escalation,
          attackingCitadelOnDark
        );
        rec.burstShotsLeft--;
        rec.burstShotTimer = targetingPlayer ? 0.16 : 0.14;
      }
    } else if (rec.fireCooldown <= 0 && aimDot > requiredAimDot) {
      rec.burstShotsLeft = targetingPlayer
        ? escalation > 0.55 ? 4 : 3
        : attackingCitadelOnDark
          ? 3
          : agent.role === 'interceptor'
            ? 3
            : 2;
      rec.burstShotTimer = 0;
      // #115 P1: Faster than shield regen delay (1.45-2.1s -> 1.05-1.65s) with accurate linear lead
      // so maneuvering players evade naturally while an idle straight-cruising ship takes sustained fire!
      const playerCdMin = THREE.MathUtils.lerp(1.45, 1.05, escalation);
      const playerCdSpread = THREE.MathUtils.lerp(0.65, 0.6, escalation);
      rec.fireCooldown = targetingPlayer
        ? playerCdMin + Math.random() * playerCdSpread
        : attackingCitadelOnDark
          ? 1.8 + Math.random() * 1.1
          : 1.7 + Math.random() * 1.5;
    }

    // Secondary ordnance (steady Aurora bomber runs on Citadel when player is Obsidian Armada -> ~2-3 min idle defeat!)
    const secDot = attackingCitadelOnDark ? 0.94 : 0.97;
    if (rec.secondaryCooldown <= 0 && aimDot > secDot && !targetingPlayer) {
      if (attackingCitadelOnDark && dist < 540 && dist > 110) {
        this.fireAiSecondary(rec, spec, 0.58);
        rec.secondaryCooldown = 7.5 + Math.random() * 3.5;
      } else if (rec.aiState === 'attack_run' && dist < 400 && dist > 110) {
        this.fireAiSecondary(rec, spec, 0.55);
        rec.secondaryCooldown = 8.5 + Math.random() * 5.0;
      } else if (
        agent.role !== 'bomber' &&
        dist < 340 &&
        dist > 140 &&
        Math.random() < 0.22
      ) {
        this.fireAiSecondary(rec, spec, 0.55);
        rec.secondaryCooldown = 13.0 + Math.random() * 7.0;
      }
    }
  }

  private fireAiPrimaryShot(
    rec: AiFighterRecord,
    spec: (typeof SHIP_CATALOG)[ShipId],
    targetingPlayer: boolean,
    elapsedTime: number,
    escalation: number,
    attackingCitadelOnDark: boolean
  ): void {
    if (targetingPlayer) {
      rec.lastFiredAtPlayerTime = elapsedTime;
    }
    const muzzles = rec.model.muzzles;
    const count = targetingPlayer ? 1 : Math.min(2, muzzles.length || 1);
    // #115 P1: Meaningful per-bolt damage (0.38x -> 0.48x) paired with accurate linear lead
    const playerDmgScale = THREE.MathUtils.lerp(0.38, 0.48, escalation);
    const aiDamage =
      spec.primaryDamage *
      (targetingPlayer ? playerDmgScale : attackingCitadelOnDark ? 0.42 : 0.24);

    for (let k = 0; k < count; k++) {
      if (muzzles.length > 0) {
        const localMuzzle = muzzles[rec.muzzleCursor % muzzles.length];
        rec.muzzleCursor++;
        this.tmpMuzzleWorld
          .copy(localMuzzle)
          .applyQuaternion(rec.agent.quaternion)
          .add(rec.agent.position);
      } else {
        this.tmpMuzzleWorld
          .copy(rec.agent.position)
          .addScaledVector(rec.forward, rec.agent.boundingRadius);
      }

      // True linear lead (0.92 blend) + crisp 0.024 spread: turning players dodge bolts naturally,
      // while an idle straight-line flyer genuinely takes sustained shield & hull hits!
      const spread = targetingPlayer ? 0.024 : 0.032;
      const dir = this.tmpDiff.copy(rec.forward);
      if (targetingPlayer) {
        dir.lerp(this.tmpFireDir, 0.92).normalize();
      } else {
        dir.copy(this.tmpFireDir);
      }
      dir
        .add(
          this.tmpAvoid.set(
            (Math.random() - 0.5) * spread,
            (Math.random() - 0.5) * spread,
            (Math.random() - 0.5) * spread
          )
        )
        .normalize();

      this.projectiles.fireLaser({
        origin: this.tmpMuzzleWorld,
        direction: dir,
        faction: rec.agent.faction,
        damage: aiDamage,
        speed: spec.primaryBoltSpeed * 0.88,
        color: spec.primaryBoltColor,
        fromPlayer: false,
        heavy: false,
        attackerId: rec.agent.id,
      });
    }
  }

  private fireAiSecondary(
    rec: AiFighterRecord,
    spec: (typeof SHIP_CATALOG)[ShipId],
    damageMultiplier = 0.55
  ): void {
    const tMuzzles = rec.model.torpedoMuzzles;
    if (tMuzzles.length > 0) {
      this.tmpMuzzleWorld
        .copy(tMuzzles[0])
        .applyQuaternion(rec.agent.quaternion)
        .add(rec.agent.position);
    } else {
      this.tmpMuzzleWorld
        .copy(rec.agent.position)
        .addScaledVector(rec.forward, rec.agent.boundingRadius);
    }

    const weaponType =
      spec.secondaryWeapon === 'rift_mine'
        ? 'hornet_missile'
        : spec.secondaryWeapon;

    this.projectiles.fireSecondary({
      origin: this.tmpMuzzleWorld,
      direction: this.tmpFireDir,
      faction: rec.agent.faction,
      weaponType,
      damage: spec.secondaryDamage * damageMultiplier,
      speed: spec.secondarySpeed * 0.85,
      targetId: rec.attackTargetId ?? rec.agent.targetId ?? null,
      fromPlayer: false,
      attackerId: rec.agent.id,
    });
  }

  private resolveFighterTarget(
    targetId: string | null,
    state: CombatBattleState,
    outPos: THREE.Vector3,
    outVel: THREE.Vector3
  ): boolean {
    if (!targetId) return false;
    if (targetId === state.player.id) {
      if (!state.player.alive) return false;
      outPos.copy(state.player.position);
      outVel.copy(state.player.velocity);
      return true;
    }
    const rec = this.recordById.get(targetId);
    if (!rec || !rec.agent.alive) return false;
    outPos.copy(rec.agent.position);
    outVel.copy(rec.agent.velocity);
    return true;
  }

  private refreshStrategicTargetPos(
    targetId: string,
    state: CombatBattleState,
    outPos: THREE.Vector3
  ): boolean {
    const ds = state.citadel;
    if (!ds.destroyed) {
      if (ds.reactorCore.id === targetId && !ds.reactorCore.destroyed && ds.coreExposed) {
        outPos.copy(ds.reactorCore.worldPosition);
        return true;
      }
      for (const n of ds.defenseNodes) {
        if (n.id === targetId && !n.destroyed) {
          outPos.copy(n.worldPosition);
          return true;
        }
      }
    }
    for (const cap of state.capitalShips) {
      if (cap.destroyed) continue;
      if (cap.id === targetId) {
        cap.root.getWorldPosition(outPos);
        return true;
      }
      for (const sub of cap.subsystems) {
        if (sub.id === targetId && !sub.destroyed) {
          outPos.copy(sub.worldPosition);
          return true;
        }
      }
    }
    return false;
  }

  dispose(): void {
    this.reset();
    for (const rec of this.records) {
      rec.model.dispose?.();
    }
    this.records.length = 0;
    this.agentsList.length = 0;
    this.recordById.clear();
    this.initialized = false;
    this.scene.remove(this.root);
  }
}
