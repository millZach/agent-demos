import * as THREE from 'three';
import type {
  CapitalShipHandle,
  CombatBattleState,
  CombatCallbacks,
  CombatSystemApi,
  CitadelHandle,
  ExplosionScale,
  Faction,
  FighterAgent,
  SecondaryWeaponType,
  SoundController,
} from '../types';
import { BrickExplosionSystem } from './BrickExplosionSystem';
import { CapitalShipCombat } from './CapitalShipCombat';
import { CitadelWeapon } from './CitadelWeapon';
import { ProjectileSystem } from './ProjectileSystem';
import { SpaceFX } from './SpaceFX';
import { SquadronAI } from './SquadronAI';

/**
 * Unified Combat & FX Orchestrator implementing `CombatSystemApi`.
 * Drives swarm dogfighting squadrons, pooled lasers/ordnance, capital ship heavyCannon
 * broadsides, Citadel siegeBeam, warp/speed FX, and brick Movie brick-shatter explosions.
 */
export class CombatManager implements CombatSystemApi {
  readonly explosions: BrickExplosionSystem;
  readonly spaceFX: SpaceFX;
  readonly projectiles: ProjectileSystem;
  readonly squadronAI: SquadronAI;
  readonly capitalCombat: CapitalShipCombat;
  readonly citadelWeapon: CitadelWeapon;

  private playerTrailTimer = 0;
  private battleElapsedSec = 0;
  private readonly tmpPlayerForward = new THREE.Vector3();
  private readonly tmpPlayerTrailPos = new THREE.Vector3();

  constructor(
    private readonly scene: THREE.Scene,
    private readonly sound: SoundController,
    callbacks: CombatCallbacks
  ) {
    this.explosions = new BrickExplosionSystem(scene);
    this.spaceFX = new SpaceFX(scene);
    this.projectiles = new ProjectileSystem(
      scene,
      this.explosions,
      this.spaceFX,
      sound,
      callbacks
    );
    this.squadronAI = new SquadronAI(
      scene,
      this.projectiles,
      this.explosions,
      this.spaceFX,
      sound,
      callbacks
    );
    this.capitalCombat = new CapitalShipCombat(
      this.projectiles,
      this.explosions,
      sound
    );
    this.citadelWeapon = new CitadelWeapon(
      scene,
      this.explosions,
      sound,
      callbacks
    );
  }

  initBattle(
    playerFaction: Faction,
    capitalShips: CapitalShipHandle[],
    citadel: CitadelHandle
  ): void {
    this.projectiles.reset();
    this.explosions.reset();
    this.spaceFX.reset();
    this.playerTrailTimer = 0;
    this.battleElapsedSec = 0;

    this.syncWorldPositions(capitalShips, citadel);
    this.squadronAI.initBattle(playerFaction, capitalShips, citadel);
    this.capitalCombat.initBattle(capitalShips, citadel);
    this.citadelWeapon.initBattle(playerFaction);
    this.spaceFX.triggerWarpFlash(1.35);
  }

  reset(): void {
    this.battleElapsedSec = 0;
    this.projectiles.reset();
    this.explosions.reset();
    this.spaceFX.reset();
    this.squadronAI.reset();
    this.capitalCombat.reset();
    this.citadelWeapon.reset();
  }

  /**
   * #128 / #141 P0: Toggle all hidden combat pools/meshes visible with `>= 1` instance and
   * `frustumCulled = false` so BOTH `renderer.compile()` AND `postProcessing.prewarm()` (`GTAOPass`
   * overrideMaterial passes) compile every WebGL shader program upfront before combat frame 1!
   */
  setPrewarmState(enable: boolean): void {
    this.explosions.setPrewarmState(enable);
    this.citadelWeapon.setPrewarmState(enable);
    this.projectiles.setPrewarmState(enable);
    this.spaceFX.setPrewarmState(enable);
    this.squadronAI.setPrewarmState(enable);
  }

  /**
   * Pre-compile every combat WebGL shader & instanced pool upfront.
   * Accepts an optional `renderPrewarmPass` callback (e.g., `postProcessing.prewarm()`) that runs
   * while all combat pools are visible and non-culled so `GTAOPass` override shaders compile too!
   */
  prewarm(
    renderer: THREE.WebGLRenderer,
    camera: THREE.Camera,
    renderPrewarmPass?: () => void
  ): void {
    this.setPrewarmState(true);
    try {
      renderer.compile(this.scene, camera);
      renderPrewarmPass?.();
    } finally {
      this.setPrewarmState(false);
    }
  }

  update(dt: number, state: CombatBattleState): void {
    const safeDt = Math.min(dt, 0.05);
    this.battleElapsedSec += safeDt;
    const battleTime = state.battleElapsedSec ?? this.battleElapsedSec;

    // Ensure capital & Citadel subsystem world positions stay synced every frame
    this.syncWorldPositions(state.capitalShips, state.citadel);

    const aiFighters = this.squadronAI.getFighters();
    const damageFighterBound = (
      fighterId: string,
      damage: number,
      hitPoint: THREE.Vector3,
      fromPlayer: boolean
    ): boolean => this.squadronAI.damageFighter(fighterId, damage, hitPoint, fromPlayer);

    this.squadronAI.update(safeDt, state, battleTime);
    this.capitalCombat.update(safeDt, state, aiFighters, battleTime);
    this.citadelWeapon.update(safeDt, state, aiFighters, damageFighterBound);
    this.projectiles.update(safeDt, state, aiFighters, damageFighterBound);

    // Emit clean slender player contrails ONLY while boosting (keeps cruise rear silhouette tack-sharp!)
    if (
      state.player.alive &&
      state.playerBoosting &&
      state.camera.position.distanceToSquared(state.player.position) > 64
    ) {
      this.playerTrailTimer -= safeDt;
      if (this.playerTrailTimer <= 0) {
        this.playerTrailTimer = 0.04;
        this.tmpPlayerForward
          .set(0, 0, -1)
          .applyQuaternion(state.player.quaternion)
          .normalize();
        const trailHex =
          state.player.shipId === 'marlin'
            ? 0x66ccff
            : state.player.faction === 'light'
              ? 0xff8844
              : 0x9fd8ff;
        const engines = state.player.model?.engineMeshes;
        if (engines && engines.length > 0) {
          const step = engines.length > 4 ? 2 : 1;
          for (let eIdx = 0; eIdx < engines.length; eIdx += step) {
            engines[eIdx].getWorldPosition(this.tmpPlayerTrailPos);
            this.tmpPlayerTrailPos.addScaledVector(this.tmpPlayerForward, -1.8);
            this.spaceFX.emitTrail(
              this.tmpPlayerTrailPos,
              this.tmpPlayerForward,
              trailHex,
              0.38,
              4.2,
              0.18,
              1.05
            );
          }
        } else {
          this.tmpPlayerTrailPos
            .copy(state.player.position)
            .addScaledVector(this.tmpPlayerForward, -state.player.boundingRadius * 0.96);
          this.spaceFX.emitTrail(
            this.tmpPlayerTrailPos,
            this.tmpPlayerForward,
            trailHex,
            0.42,
            4.5,
            0.18,
            1.05
          );
        }
      }
    }

    this.explosions.update(safeDt, state.camera);
    // Keep Citadel detonation & Victory Orbit / End Card free of stray horizontal speed streaks!
    if (state.citadel.destroyed) {
      this.spaceFX.setSpaceDustVisible(false);
    }
    this.spaceFX.update(
      safeDt,
      state.camera,
      state.cameraVelocity,
      state.playerBoosting
    );
  }

  firePlayerPrimary(
    origin: THREE.Vector3,
    direction: THREE.Vector3,
    faction: Faction,
    damage: number,
    boltSpeed: number,
    boltColor: number,
    assistedTargetId?: string | null
  ): void {
    this.projectiles.fireLaser({
      origin,
      direction,
      faction,
      damage,
      speed: boltSpeed,
      color: boltColor,
      fromPlayer: true,
      heavy: false,
      weaponType: 'laser',
      assistedTargetId: assistedTargetId ?? null,
    });
  }

  firePlayerSecondary(
    origin: THREE.Vector3,
    direction: THREE.Vector3,
    faction: Faction,
    weaponType: SecondaryWeaponType,
    damage: number,
    speed: number,
    targetId: string | null
  ): void {
    this.projectiles.fireSecondary({
      origin,
      direction,
      faction,
      weaponType,
      damage,
      speed,
      targetId,
      fromPlayer: true,
    });
  }

  spawnExplosion(
    position: THREE.Vector3,
    scale: ExplosionScale,
    brickColors?: number[]
  ): void {
    this.explosions.spawnExplosion(position, scale, brickColors);
  }

  triggerWarpFlash(duration?: number): void {
    this.spaceFX.triggerWarpFlash(duration);
  }

  triggerCitadelDetonation(
    position: THREE.Vector3,
    radius: number,
    brickColors?: number[]
  ): void {
    this.citadelWeapon.stop();
    this.spaceFX.setSpaceDustVisible(false);
    this.explosions.triggerCitadelDetonation(position, radius, brickColors);
  }

  setSpaceDustVisible(visible: boolean): void {
    this.spaceFX.setSpaceDustVisible(visible);
  }

  spawnWaveReinforcements(waveNumber: number, playerFaction: Faction): void {
    this.squadronAI.spawnWaveReinforcements(waveNumber, playerFaction);
  }

  getFighters(): FighterAgent[] {
    return this.squadronAI.getFighters();
  }

  getActiveCounts(): {
    lightFighters: number;
    darkFighters: number;
    projectiles: number;
  } {
    const counts = this.squadronAI.getAliveCounts();
    return {
      lightFighters: counts.light,
      darkFighters: counts.dark,
      projectiles: this.projectiles.getActiveCount(),
    };
  }

  damageFighter(
    fighterId: string,
    damage: number,
    hitPoint: THREE.Vector3,
    fromPlayer: boolean
  ): boolean {
    return this.squadronAI.damageFighter(fighterId, damage, hitPoint, fromPlayer);
  }

  dispose(): void {
    this.squadronAI.dispose();
    this.projectiles.dispose();
    this.citadelWeapon.dispose();
    this.explosions.dispose();
    this.spaceFX.dispose();
  }

  private syncWorldPositions(
    capitalShips: CapitalShipHandle[],
    citadel: CitadelHandle
  ): void {
    for (let i = 0; i < capitalShips.length; i++) {
      const cap = capitalShips[i];
      cap.root.updateMatrixWorld(false);
      for (let s = 0; s < cap.subsystems.length; s++) {
        const sub = cap.subsystems[s];
        sub.worldPosition
          .copy(sub.localPosition)
          .applyMatrix4(cap.root.matrixWorld);
      }
    }

    citadel.root.updateMatrixWorld(false);
    citadel.reactorCore.worldPosition
      .copy(citadel.reactorCore.localPosition)
      .applyMatrix4(citadel.root.matrixWorld);

    for (let i = 0; i < citadel.defenseNodes.length; i++) {
      const node = citadel.defenseNodes[i];
      node.worldPosition
        .copy(node.localPosition)
        .applyMatrix4(citadel.root.matrixWorld);
    }
    for (let i = 0; i < citadel.turretSubsystems.length; i++) {
      const tur = citadel.turretSubsystems[i];
      tur.worldPosition
        .copy(tur.localPosition)
        .applyMatrix4(citadel.root.matrixWorld);
    }
  }
}
