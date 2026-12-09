import * as THREE from 'three';
import type {
  CapitalShipHandle,
  CombatBattleState,
  CitadelHandle,
  FighterAgent,
  SoundController,
  SubsystemHandle,
} from '../types';
import { BrickExplosionSystem } from './BrickExplosionSystem';
import { ProjectileSystem } from './ProjectileSystem';
import { citadelHalfWidthAt } from './citadelSolid';

interface BroadsideSchedule {
  shipId: string;
  salvoCooldown: number;
  shotsInSalvo: number;
  shotInterval: number;
  muzzleCursor: number;
}

interface TurretFireState {
  cooldown: number;
}

const AURORA_HEAVY_CANNON_RED = 0xff2828;
const AURORA_ION_BLUE = 0x22ccff;
const OBSIDIAN_HEAVY_CANNON_GREEN = 0x24ff55;

/**
 * Drives Dreadnought vs Carrier/Frigate heavy cannon broadsides, restrained anti-fighter flak
 * turrets (on capital ships and the Citadel's step ledges), and persistent fire vents on
 * destroyed subsystems. Tuned per #31 #1 and #32 B3/B4 for clear readability and fair pacing.
 */
export class CapitalShipCombat {
  private readonly broadsides = new Map<string, BroadsideSchedule>();
  private readonly turretStates = new Map<string, TurretFireState>();
  private readonly destroyedSubsystems = new Set<string>();
  private readonly destroyedCapitals = new Set<string>();

  // Scratch vectors (zero GC in hot loop)
  private readonly tmpOrigin = new THREE.Vector3();
  private readonly tmpTargetPos = new THREE.Vector3();
  private readonly tmpDir = new THREE.Vector3();
  private readonly tmpCapPos = new THREE.Vector3();
  private readonly tmpOtherPos = new THREE.Vector3();
  private readonly tmpDsPos = new THREE.Vector3();
  private readonly tmpOutward = new THREE.Vector3();

  constructor(
    private readonly projectiles: ProjectileSystem,
    private readonly explosions: BrickExplosionSystem,
    private readonly sound: SoundController
  ) {}

  initBattle(capitalShips: CapitalShipHandle[], citadel: CitadelHandle): void {
    this.reset();

    for (let i = 0; i < capitalShips.length; i++) {
      const cap = capitalShips[i];
      this.broadsides.set(cap.id, {
        shipId: cap.id,
        salvoCooldown: 1.4 + i * 0.8 + Math.random() * 1.2,
        shotsInSalvo: 0,
        shotInterval: 0,
        muzzleCursor: i * 3,
      });

      for (const sub of cap.subsystems) {
        if (sub.destroyed) {
          this.destroyedSubsystems.add(sub.id);
        } else {
          this.turretStates.set(sub.id, {
            cooldown: 1.2 + Math.random() * 1.8,
          });
        }
      }
      if (cap.destroyed) {
        this.destroyedCapitals.add(cap.id);
      }
    }

    for (const sub of citadel.turretSubsystems) {
      if (sub.destroyed) {
        this.destroyedSubsystems.add(sub.id);
      } else {
        this.turretStates.set(sub.id, {
          cooldown: 1.0 + Math.random() * 2.0,
        });
      }
    }
    for (const node of citadel.defenseNodes) {
      if (node.destroyed) {
        this.destroyedSubsystems.add(node.id);
      }
    }
  }

  reset(): void {
    this.broadsides.clear();
    this.turretStates.clear();
    this.destroyedSubsystems.clear();
    this.destroyedCapitals.clear();
  }

  update(
    dt: number,
    state: CombatBattleState,
    aiFighters: readonly FighterAgent[],
    battleElapsedSec?: number
  ): void {
    const safeDt = Math.min(dt, 0.05);
    const battleTime = battleElapsedSec ?? state.battleElapsedSec ?? state.elapsedTime;
    const capitals = state.capitalShips;
    const ds = state.citadel;
    const camPos = state.camera.position;

    // 1. Watch for subsystem destruction transitions -> attach persistent brick fire vents
    for (let i = 0; i < capitals.length; i++) {
      const cap = capitals[i];

      for (let s = 0; s < cap.subsystems.length; s++) {
        const sub = cap.subsystems[s];
        if (sub.destroyed && !this.destroyedSubsystems.has(sub.id)) {
          this.destroyedSubsystems.add(sub.id);
          this.attachDestroyedFireVent(sub, cap.root);
        }
      }

      if (cap.destroyed && !this.destroyedCapitals.has(cap.id)) {
        this.destroyedCapitals.add(cap.id);
      }
    }

    if (!ds.destroyed) {
      for (const node of ds.defenseNodes) {
        if (node.destroyed && !this.destroyedSubsystems.has(node.id)) {
          this.destroyedSubsystems.add(node.id);
          this.attachDestroyedFireVent(node, ds.root);
        }
      }
      for (const tur of ds.turretSubsystems) {
        if (tur.destroyed && !this.destroyedSubsystems.has(tur.id)) {
          this.destroyedSubsystems.add(tur.id);
          this.attachDestroyedFireVent(tur, ds.root);
        }
      }
    }

    // 2. Restrained Capital Ship vs Capital Ship Heavy Cannon Broadsides (#31 #1, #32 B3)
    for (let i = 0; i < capitals.length; i++) {
      const cap = capitals[i];
      if (cap.destroyed) continue;

      let sched = this.broadsides.get(cap.id);
      if (!sched) {
        sched = {
          shipId: cap.id,
          salvoCooldown: 2.5,
          shotsInSalvo: 0,
          shotInterval: 0,
          muzzleCursor: 0,
        };
        this.broadsides.set(cap.id, sched);
      }

      let totalTurrets = 0;
      let aliveTurrets = 0;
      for (const sub of cap.subsystems) {
        if (sub.kind === 'turret') {
          totalTurrets++;
          if (!sub.destroyed) aliveTurrets++;
        }
      }
      const fireFactor =
        totalTurrets > 0 ? 0.35 + 0.65 * (aliveTurrets / totalTurrets) : 1.0;

      if (sched.shotsInSalvo > 0) {
        sched.shotInterval -= safeDt;
        if (sched.shotInterval <= 0) {
          this.fireBroadsideBolt(cap, sched, capitals, ds, camPos);
          sched.shotsInSalvo--;
          sched.shotInterval = 0.24 + Math.random() * 0.14;
        }
      } else {
        sched.salvoCooldown -= safeDt * fireFactor;
        if (sched.salvoCooldown <= 0) {
          // #32 B3: salvo 3 (Frigate 2), cooldown 3.5-5.0s!
          sched.shotsInSalvo = cap.type === 'frigate' ? 2 : 3;
          sched.shotInterval = 0;
          sched.salvoCooldown = 3.5 + Math.random() * 1.5;
        }
      }

      // 3. Anti-fighter Flak from each living Capital Ship Turret Subsystem
      for (let s = 0; s < cap.subsystems.length; s++) {
        const sub = cap.subsystems[s];
        if (sub.destroyed || sub.kind !== 'turret') continue;
        this.updateAntiFighterTurret(sub, cap.root, safeDt, state, aiFighters, false, battleTime);
      }
    }

    // 4. Citadel Ledge Heavy Cannon Towers
    if (!ds.destroyed) {
      ds.root.getWorldPosition(this.tmpDsPos);
      for (let t = 0; t < ds.turretSubsystems.length; t++) {
        const tur = ds.turretSubsystems[t];
        if (tur.destroyed) continue;
        this.updateAntiFighterTurret(tur, ds.root, safeDt, state, aiFighters, true, battleTime);
      }
    }
  }

  private attachDestroyedFireVent(
    sub: SubsystemHandle,
    parentRoot: THREE.Object3D
  ): void {
    this.explosions.addPersistentFire(
      parentRoot,
      sub.localPosition,
      Math.max(5, sub.radius * 0.75),
      110
    );
  }

  private fireBroadsideBolt(
    shooter: CapitalShipHandle,
    sched: BroadsideSchedule,
    capitals: readonly CapitalShipHandle[],
    citadel: CitadelHandle,
    camPos: THREE.Vector3
  ): void {
    shooter.root.getWorldPosition(this.tmpCapPos);
    let targetCap: CapitalShipHandle | null = null;
    let bestScore = Infinity;

    for (let i = 0; i < capitals.length; i++) {
      const other = capitals[i];
      if (other.destroyed || other.faction === shooter.faction) continue;
      other.root.getWorldPosition(this.tmpOtherPos);
      const dSq = this.tmpCapPos.distanceToSquared(this.tmpOtherPos);
      // #115 P0: Natural nearest-target broadsides so Aurora Frigate frigates screen Carrier flagships
      // early in Aurora Fleet, keeping Aurora Fleet Defeat cleanly driven by the ~210s SiegeBeam clock!
      const score = dSq;
      if (score < bestScore) {
        bestScore = score;
        targetCap = other;
      }
    }

    if (targetCap) {
      targetCap.root.getWorldPosition(this.tmpTargetPos);
      this.tmpTargetPos.x += (Math.random() - 0.5) * targetCap.halfExtents.x * 1.25;
      this.tmpTargetPos.y += (Math.random() - 0.5) * targetCap.halfExtents.y * 1.1;
      this.tmpTargetPos.z += (Math.random() - 0.5) * targetCap.halfExtents.z * 1.25;
    } else if (shooter.faction === 'light' && !citadel.destroyed && citadel.shape) {
      // Aim at a random spot on the pyramid face that looks toward the shooter, above or below
      // the seam, within the same height band as before (+-0.3 of the station's height).
      const shape = citadel.shape;
      citadel.root.getWorldPosition(this.tmpTargetPos);
      const band = Math.max(0, shape.apexHeight * 0.3 - shape.seamHalfHeight);
      const y =
        (Math.random() < 0.5 ? -1 : 1) * (shape.seamHalfHeight + Math.random() * band);
      const hw = citadelHalfWidthAt(shape, y);
      const across = (Math.random() - 0.5) * hw * 1.4;
      const toShooterX = this.tmpCapPos.x - this.tmpTargetPos.x;
      const toShooterZ = this.tmpCapPos.z - this.tmpTargetPos.z;
      this.tmpTargetPos.y += y;
      if (Math.abs(toShooterX) > Math.abs(toShooterZ)) {
        this.tmpTargetPos.x += Math.sign(toShooterX) * hw;
        this.tmpTargetPos.z += across;
      } else {
        this.tmpTargetPos.x += across;
        this.tmpTargetPos.z += (toShooterZ < 0 ? -1 : 1) * hw;
      }
    } else {
      this.tmpTargetPos.set(
        (Math.random() - 0.5) * 420,
        (Math.random() - 0.5) * 120,
        shooter.faction === 'light' ? -580 : 580
      );
    }

    if (shooter.turretMuzzles.length > 0) {
      const localMuzzle =
        shooter.turretMuzzles[sched.muzzleCursor % shooter.turretMuzzles.length];
      sched.muzzleCursor++;
      this.tmpOrigin.copy(localMuzzle).applyMatrix4(shooter.root.matrixWorld);
    } else {
      this.tmpOrigin.copy(this.tmpCapPos);
      this.tmpOrigin.y += shooter.halfExtents.y * 0.6;
    }

    this.tmpDir.subVectors(this.tmpTargetPos, this.tmpOrigin).normalize();
    const spread = 0.028;
    this.tmpDir.x += (Math.random() - 0.5) * spread;
    this.tmpDir.y += (Math.random() - 0.5) * spread;
    this.tmpDir.z += (Math.random() - 0.5) * spread;
    this.tmpDir.normalize();

    const color =
      shooter.faction === 'dark'
        ? OBSIDIAN_HEAVY_CANNON_GREEN
        : Math.random() < 0.22
          ? AURORA_ION_BLUE
          : AURORA_HEAVY_CANNON_RED;

    const damage = shooter.type === 'frigate' ? 14 : 20;

    // #32 B3: Marked isBroadside: true so capital-vs-capital broadsides never snipe the player!
    this.projectiles.fireLaser({
      origin: this.tmpOrigin,
      direction: this.tmpDir,
      faction: shooter.faction,
      damage,
      speed: 440,
      color,
      fromPlayer: false,
      heavy: true,
      isBroadside: true,
      weaponType: 'cannon',
      lifetime: 3.9,
      attackerId: shooter.id,
    });

    const distToCam = camPos.distanceTo(this.tmpOrigin);
    if (distToCam < 340 && Math.random() < 0.3) {
      const vol = Math.max(0.1, 0.38 * (1 - distToCam / 340));
      this.sound.playLaser(shooter.faction, true, vol);
    }
  }

  private updateAntiFighterTurret(
    sub: SubsystemHandle,
    parentRoot: THREE.Object3D,
    dt: number,
    state: CombatBattleState,
    aiFighters: readonly FighterAgent[],
    isCitadelTurret: boolean,
    battleTime: number
  ): void {
    let tState = this.turretStates.get(sub.id);
    if (!tState) {
      tState = { cooldown: 1.4 + Math.random() * 1.2 };
      this.turretStates.set(sub.id, tState);
    }

    tState.cooldown -= dt;
    if (tState.cooldown > 0) return;

    // #121 + #128 P0: Menacing cinematic Space Battle flak (<=380m / 430m seam) strictly gated by battleTime!
    const seamClimax =
      isCitadelTurret && state.citadel.coreExposed && state.playerFaction === 'light';
    const playerRange = seamClimax ? 430 : 380;
    const playerRangeSq = playerRange * playerRange;
    const aiRangeSq = 450 * 450;
    const origin = sub.worldPosition;

    if (isCitadelTurret) {
      this.tmpOutward.subVectors(origin, this.tmpDsPos).normalize();
    }

    let targetPos: THREE.Vector3 | null = null;
    let targetVel: THREE.Vector3 | null = null;
    let targetingPlayer = false;
    let bestDistSq = aiRangeSq;

    if (state.player.alive && state.player.faction !== sub.faction && battleTime > 5.0) {
      const dSq = origin.distanceToSquared(state.player.position);
      if (dSq < playerRangeSq) {
        if (
          !isCitadelTurret ||
          this.tmpDir.subVectors(state.player.position, origin).dot(this.tmpOutward) > 0.1
        ) {
          bestDistSq = dSq * 0.9;
          targetPos = state.player.position;
          targetVel = state.player.velocity;
          targetingPlayer = true;
        }
      }
    }

    for (let i = 0; i < aiFighters.length; i++) {
      const f = aiFighters[i];
      if (!f.alive || f.faction === sub.faction) continue;
      const dSq = origin.distanceToSquared(f.position);
      if (dSq < bestDistSq) {
        if (
          !isCitadelTurret ||
          this.tmpDir.subVectors(f.position, origin).dot(this.tmpOutward) > 0.1
        ) {
          bestDistSq = dSq;
          targetPos = f.position;
          targetVel = f.velocity;
          targetingPlayer = false;
        }
      }
    }

    if (!targetPos || !targetVel) {
      tState.cooldown = 0.8 + Math.random() * 0.6;
      return;
    }

    const boltSpeed = 460;
    const dist = origin.distanceTo(targetPos);
    const lead =
      Math.min(0.8, dist / boltSpeed) *
      (targetingPlayer ? 0.65 : 0.9);

    if (sub.muzzleOffset) {
      this.tmpOrigin
        .copy(sub.localPosition)
        .add(sub.muzzleOffset)
        .applyMatrix4(parentRoot.matrixWorld);
    } else {
      this.tmpOrigin.copy(origin);
    }

    this.tmpDir
      .copy(targetPos)
      .addScaledVector(targetVel, lead)
      .sub(this.tmpOrigin)
      .normalize();

    // Cinematic Space Battle surface flak spread (0.095 / 0.08 seam) — thrilling close-in fire without 3.5s deletion!
    const spread = targetingPlayer ? (seamClimax ? 0.08 : 0.095) : 0.06;
    this.tmpDir.x += (Math.random() - 0.5) * spread;
    this.tmpDir.y += (Math.random() - 0.5) * spread;
    this.tmpDir.z += (Math.random() - 0.5) * spread;
    this.tmpDir.normalize();

    const earlyGrace = targetingPlayer && battleTime < 15 && !seamClimax;
    const turretDamage = isCitadelTurret
      ? seamClimax ? 5 : earlyGrace ? 4 : 5
      : earlyGrace ? 5 : 6;

    this.projectiles.fireLaser({
      origin: this.tmpOrigin,
      direction: this.tmpDir,
      faction: sub.faction,
      damage: turretDamage,
      speed: boltSpeed,
      color: sub.faction === 'dark' ? OBSIDIAN_HEAVY_CANNON_GREEN : AURORA_HEAVY_CANNON_RED,
      fromPlayer: false,
      heavy: false,
      weaponType: 'cannon',
      lifetime: 2.0,
      attackerId: sub.id,
    });

    tState.cooldown = seamClimax
      ? 1.55 + Math.random() * 0.75
      : earlyGrace
        ? 2.1 + Math.random() * 0.9
        : 1.9 + Math.random() * 0.9;
  }
}
