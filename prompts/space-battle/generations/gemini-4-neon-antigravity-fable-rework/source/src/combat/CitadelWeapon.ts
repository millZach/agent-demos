import * as THREE from 'three';
import type {
  CapitalShipHandle,
  CombatBattleState,
  CombatCallbacks,
  CitadelHandle,
  Faction,
  FighterAgent,
  SoundController,
  SiegeBeamPhase,
} from '../types';
import { BrickExplosionSystem } from './BrickExplosionSystem';
import type { DamageFighterFn } from './ProjectileSystem';
import { citadelSegmentEntry, citadelSurfaceRelief } from './citadelSolid';

const MAX_TRIBUTARIES = 8;
const BEAM_RING_COUNT = 5;
const LIGHT_CHARGE_DURATION = 4.5;
const DARK_CHARGE_DURATION = 4.0;
const FIRE_DURATION = 2.7;
const COOLDOWN_DURATION = 0.9;

/**
 * Iconic Citadel SiegeBeam:
 * 8 green tributary beams converge from the concave dish rim to the focal apex,
 * igniting a colossal blazing emerald siegeBeam beam across space.
 */
export class CitadelWeapon {
  private readonly root = new THREE.Group();

  // 8 tributary beams (white-hot core + green glow)
  private readonly tribCoreMeshes: THREE.Mesh[] = [];
  private readonly tribGlowMeshes: THREE.Mesh[] = [];
  private readonly tribCoreMat: THREE.MeshBasicMaterial;
  private readonly tribGlowMat: THREE.MeshBasicMaterial;

  // Main colossal siegeBeam beam (3 concentric layers + racing energy rings)
  private readonly mainCoreMesh: THREE.Mesh;
  private readonly mainMidMesh: THREE.Mesh;
  private readonly mainOuterMesh: THREE.Mesh;
  private readonly mainCoreMat: THREE.MeshBasicMaterial;
  private readonly mainMidMat: THREE.MeshBasicMaterial;
  private readonly mainOuterMat: THREE.MeshBasicMaterial;

  // Focal energy sphere & impact flare
  private readonly focalOrbMesh: THREE.Mesh;
  private readonly focalOrbMat: THREE.MeshBasicMaterial;
  private readonly impactFlareMesh: THREE.Mesh;
  private readonly impactFlareMat: THREE.MeshBasicMaterial;

  // Racing energy rings along main beam
  private readonly beamRings: THREE.Mesh[] = [];
  private readonly beamRingMat: THREE.MeshBasicMaterial;

  // Shared geometries
  private readonly unitCylGeom: THREE.CylinderGeometry;
  private readonly unitSphereGeom: THREE.SphereGeometry;
  private readonly ringGeom: THREE.TorusGeometry;

  // Phase state
  private phase: SiegeBeamPhase = 'idle';
  private phaseTimer = 43.5;
  private chargeDuration = LIGHT_CHARGE_DURATION;
  private targetCapitalId: string | null = null;
  private beamLength = 2400;
  private sparkTimer = 0;
  private beamDamageAccum = 0;

  // Scratch vectors (zero GC churn)
  private readonly upAxis = new THREE.Vector3(0, 1, 0);
  private readonly dsWorldPos = new THREE.Vector3();
  private readonly dishWorldPos = new THREE.Vector3();
  private readonly focalWorldPos = new THREE.Vector3();
  private readonly dishNormal = new THREE.Vector3();
  private readonly beamDir = new THREE.Vector3(0, 0, 1);
  /** Untargeted shots head out over the Aurora fleet corridor (+Z), raised to clear the hull. */
  private readonly fallbackBeamDir = new THREE.Vector3(0, 0.35, 1).normalize();
  private readonly impactWorldPos = new THREE.Vector3();
  private readonly tmpRimWorld = new THREE.Vector3();
  private readonly tmpMid = new THREE.Vector3();
  private readonly tmpVec = new THREE.Vector3();
  private readonly tmpQuat = new THREE.Quaternion();

  constructor(
    private readonly scene: THREE.Scene,
    private readonly explosions: BrickExplosionSystem,
    private readonly sound: SoundController,
    private readonly callbacks: CombatCallbacks
  ) {
    this.root.name = 'BRICK_CitadelSiegeBeam';
    this.root.visible = false;
    this.scene.add(this.root);

    // Cylinder of height 1 along +Y centered at 0
    this.unitCylGeom = new THREE.CylinderGeometry(1, 1, 1, 12, 1, false);
    this.unitSphereGeom = new THREE.SphereGeometry(1, 16, 12);
    this.ringGeom = new THREE.TorusGeometry(1, 0.16, 8, 24);
    this.ringGeom.rotateX(Math.PI * 0.5);

    this.tribCoreMat = new THREE.MeshBasicMaterial({
      color: new THREE.Color(1.5, 2.1, 1.5),
      transparent: true,
      opacity: 0.9,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      toneMapped: false,
    });
    this.tribGlowMat = new THREE.MeshBasicMaterial({
      color: new THREE.Color(0.2, 1.75, 0.45),
      transparent: true,
      opacity: 0.58,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      toneMapped: false,
    });

    for (let i = 0; i < MAX_TRIBUTARIES; i++) {
      const core = new THREE.Mesh(this.unitCylGeom, this.tribCoreMat);
      core.frustumCulled = false;
      core.visible = false;
      const glow = new THREE.Mesh(this.unitCylGeom, this.tribGlowMat);
      glow.frustumCulled = false;
      glow.visible = false;
      this.root.add(core, glow);
      this.tribCoreMeshes.push(core);
      this.tribGlowMeshes.push(glow);
    }

    this.mainCoreMat = new THREE.MeshBasicMaterial({
      color: new THREE.Color(1.75, 2.25, 1.75),
      transparent: true,
      opacity: 0.95,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      toneMapped: false,
    });
    this.mainMidMat = new THREE.MeshBasicMaterial({
      color: new THREE.Color(0.28, 1.9, 0.5),
      transparent: true,
      opacity: 0.62,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      toneMapped: false,
    });
    this.mainOuterMat = new THREE.MeshBasicMaterial({
      color: new THREE.Color(0.12, 1.3, 0.35),
      transparent: true,
      opacity: 0.25,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      toneMapped: false,
    });

    this.mainCoreMesh = new THREE.Mesh(this.unitCylGeom, this.mainCoreMat);
    this.mainCoreMesh.frustumCulled = false;
    this.mainMidMesh = new THREE.Mesh(this.unitCylGeom, this.mainMidMat);
    this.mainMidMesh.frustumCulled = false;
    this.mainOuterMesh = new THREE.Mesh(this.unitCylGeom, this.mainOuterMat);
    this.mainOuterMesh.frustumCulled = false;
    this.root.add(this.mainCoreMesh, this.mainMidMesh, this.mainOuterMesh);

    this.focalOrbMat = new THREE.MeshBasicMaterial({
      color: new THREE.Color(0.85, 2.0, 0.95),
      transparent: true,
      opacity: 0.82,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      toneMapped: false,
    });
    this.focalOrbMesh = new THREE.Mesh(this.unitSphereGeom, this.focalOrbMat);
    this.focalOrbMesh.frustumCulled = false;
    this.root.add(this.focalOrbMesh);

    this.impactFlareMat = new THREE.MeshBasicMaterial({
      color: new THREE.Color(0.75, 1.95, 0.85),
      transparent: true,
      opacity: 0.78,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      toneMapped: false,
    });
    this.impactFlareMesh = new THREE.Mesh(this.unitSphereGeom, this.impactFlareMat);
    this.impactFlareMesh.frustumCulled = false;
    this.impactFlareMesh.visible = false;
    this.root.add(this.impactFlareMesh);

    this.beamRingMat = new THREE.MeshBasicMaterial({
      color: new THREE.Color(0.55, 2.8, 0.9),
      transparent: true,
      opacity: 0.85,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      toneMapped: false,
    });
    for (let i = 0; i < BEAM_RING_COUNT; i++) {
      const ring = new THREE.Mesh(this.ringGeom, this.beamRingMat);
      ring.frustumCulled = false;
      ring.visible = false;
      this.root.add(ring);
      this.beamRings.push(ring);
    }
  }

  initBattle(playerFaction: Faction = 'light'): void {
    this.reset();
    // #115 P0: Aurora Fleet ~54s fleet survival clock (Blast #1 @ 48s, #2 @ 102s -> Carrier #1 down,
    // #3 @ 156s -> Carrier #2 battered while skilled Light wins ~155-180s, #4 @ 210s -> Idle Light Defeat ~211s!);
    // Obsidian Armada dramatic showcase starting around 20s!
    this.phase = 'idle';
    this.chargeDuration =
      playerFaction === 'light' ? LIGHT_CHARGE_DURATION : DARK_CHARGE_DURATION;
    this.phaseTimer = playerFaction === 'light' ? 43.5 : 20.0;
    this.callbacks.onSiegeBeamStatus?.('idle', 0, this.phaseTimer, null);
  }

  reset(): void {
    this.phase = 'idle';
    this.phaseTimer = 43.5;
    this.chargeDuration = LIGHT_CHARGE_DURATION;
    this.targetCapitalId = null;
    this.sparkTimer = 0;
    this.beamDamageAccum = 0;
    this.hideAllVisuals();
    this.callbacks.onSiegeBeamStatus?.('idle', 0, 0, null);
  }

  /** Immediately extinguish siegeBeam beams (e.g., when Citadel explodes). */
  stop(): void {
    this.phase = 'idle';
    this.phaseTimer = 9999;
    this.targetCapitalId = null;
    this.hideAllVisuals();
    this.callbacks.onSiegeBeamStatus?.('idle', 0, 0, null);
  }

  private hideAllVisuals(): void {
    this.root.visible = false;
    for (let i = 0; i < MAX_TRIBUTARIES; i++) {
      this.tribCoreMeshes[i].visible = false;
      this.tribGlowMeshes[i].visible = false;
    }
    this.mainCoreMesh.visible = false;
    this.mainMidMesh.visible = false;
    this.mainOuterMesh.visible = false;
    this.focalOrbMesh.visible = false;
    this.impactFlareMesh.visible = false;
    for (const r of this.beamRings) {
      r.visible = false;
    }
  }

  /**
   * Temporarily reveal all siegeBeam beam/ring/orb shaders off-camera for upfront `renderer.compile()`.
   */
  setPrewarmState(enable: boolean): void {
    if (enable) {
      this.root.visible = true;
      const offY = -9999;
      if (this.tribCoreMeshes.length > 0) {
        this.tribCoreMeshes[0].position.set(0, offY, 0);
        this.tribCoreMeshes[0].scale.setScalar(0.0001);
        this.tribCoreMeshes[0].visible = true;
        this.tribGlowMeshes[0].position.set(0, offY, 0);
        this.tribGlowMeshes[0].scale.setScalar(0.0001);
        this.tribGlowMeshes[0].visible = true;
      }
      this.mainCoreMesh.position.set(0, offY, 0);
      this.mainCoreMesh.scale.setScalar(0.0001);
      this.mainCoreMesh.visible = true;
      this.mainMidMesh.position.set(0, offY, 0);
      this.mainMidMesh.scale.setScalar(0.0001);
      this.mainMidMesh.visible = true;
      this.mainOuterMesh.position.set(0, offY, 0);
      this.mainOuterMesh.scale.setScalar(0.0001);
      this.mainOuterMesh.visible = true;
      this.focalOrbMesh.position.set(0, offY, 0);
      this.focalOrbMesh.scale.setScalar(0.0001);
      this.focalOrbMesh.visible = true;
      this.impactFlareMesh.position.set(0, offY, 0);
      this.impactFlareMesh.scale.setScalar(0.0001);
      this.impactFlareMesh.visible = true;
      if (this.beamRings.length > 0) {
        this.beamRings[0].position.set(0, offY, 0);
        this.beamRings[0].scale.setScalar(0.0001);
        this.beamRings[0].visible = true;
      }
    } else if (this.phase === 'idle') {
      this.hideAllVisuals();
    }
  }

  update(
    dt: number,
    state: CombatBattleState,
    aiFighters: readonly FighterAgent[],
    damageFighter: DamageFighterFn
  ): void {
    const safeDt = Math.min(dt, 0.05);
    const ds = state.citadel;

    if (ds.destroyed) {
      if (this.root.visible) this.stop();
      return;
    }

    // Update dish & focal world positions from Citadel matrixWorld
    ds.root.getWorldPosition(this.dsWorldPos);
    this.dishWorldPos
      .copy(ds.siegeBeamDishLocalPos)
      .applyMatrix4(ds.root.matrixWorld);
    this.focalWorldPos
      .copy(ds.siegeBeamFocalLocalPos)
      .applyMatrix4(ds.root.matrixWorld);
    this.dishNormal
      .subVectors(this.focalWorldPos, this.dishWorldPos)
      .normalize();

    if (this.phase === 'idle') {
      this.phaseTimer -= safeDt;
      if (this.phaseTimer <= 0) {
        this.beginCharge(state);
        this.callbacks.onSiegeBeamStatus?.(
          'charging',
          0,
          this.phaseTimer,
          this.targetCapitalId
        );
      } else {
        this.callbacks.onSiegeBeamStatus?.(
          'idle',
          0,
          Math.max(0, this.phaseTimer),
          null
        );
      }
      return;
    }

    this.root.visible = true;

    if (this.phase === 'charging') {
      this.phaseTimer -= safeDt;
      const progress = THREE.MathUtils.clamp(
        1 - this.phaseTimer / Math.max(0.1, this.chargeDuration),
        0,
        1
      );

      this.updateTributaries(ds, progress, state.elapsedTime);

      // Focal energy orb builds up dramatically
      const orbRadius = 4 + progress * 22 + Math.sin(state.elapsedTime * 32) * 1.8;
      this.focalOrbMesh.visible = true;
      this.focalOrbMesh.position.copy(this.focalWorldPos);
      this.focalOrbMesh.scale.setScalar(orbRadius);
      this.focalOrbMat.opacity = 0.4 + 0.6 * progress;

      // Swirling emerald brick energy studs converging onto focal point
      this.sparkTimer -= safeDt;
      if (this.sparkTimer <= 0) {
        this.sparkTimer = 0.045;
        const rimCount = ds.siegeBeamRimLocalPoints.length;
        if (rimCount > 0) {
          const rimPt = ds.siegeBeamRimLocalPoints[Math.floor(Math.random() * rimCount)];
          this.tmpRimWorld.copy(rimPt).applyMatrix4(ds.root.matrixWorld);
          this.tmpVec
            .subVectors(this.focalWorldPos, this.tmpRimWorld)
            .multiplyScalar(1.6);
          this.explosions.emitTrailStud(
            this.tmpRimWorld,
            this.tmpVec,
            'green',
            3.2,
            0.55
          );
        }
      }

      if (this.phaseTimer <= 0) {
        this.beginFire(state);
        this.callbacks.onSiegeBeamStatus?.('firing', 1, 0, this.targetCapitalId);
      } else {
        this.callbacks.onSiegeBeamStatus?.(
          'charging',
          progress,
          Math.max(0, this.phaseTimer),
          this.targetCapitalId
        );
      }
      return;
    }

    if (this.phase === 'firing') {
      this.phaseTimer -= safeDt;
      const elapsedRatio = THREE.MathUtils.clamp(
        1 - this.phaseTimer / FIRE_DURATION,
        0,
        1
      );

      this.updateTributaries(ds, 1.0, state.elapsedTime);
      this.updateMainBeam(safeDt, state, elapsedRatio, aiFighters, damageFighter);

      if (this.phaseTimer <= 0) {
        // Flush any remaining accumulated siegeBeam damage chunk on the target capital
        if (this.beamDamageAccum > 0.5) {
          const targetCap = this.findTargetCapital(state);
          if (targetCap) {
            targetCap.root.getWorldPosition(this.impactWorldPos);
            this.callbacks.onDamageCapital(
              targetCap.id,
              null,
              this.beamDamageAccum,
              this.impactWorldPos.clone(),
              false,
              'siege_beam'
            );
          }
          this.beamDamageAccum = 0;
        }
        this.phase = 'cooldown';
        this.phaseTimer = COOLDOWN_DURATION;
        this.callbacks.onSiegeBeamStatus?.('cooldown', 1, 0, this.targetCapitalId);
      } else {
        this.callbacks.onSiegeBeamStatus?.('firing', 1, 0, this.targetCapitalId);
      }
      return;
    }

    if (this.phase === 'cooldown') {
      this.phaseTimer -= safeDt;
      const fade = THREE.MathUtils.clamp(this.phaseTimer / COOLDOWN_DURATION, 0, 1);

      this.updateTributaries(ds, fade, state.elapsedTime);
      this.focalOrbMesh.visible = true;
      this.focalOrbMesh.position.copy(this.focalWorldPos);
      this.focalOrbMesh.scale.setScalar(Math.max(0.5, 22 * fade));
      this.focalOrbMat.opacity = fade * 0.85;

      this.mainCoreMesh.scale.x = 5.5 * fade;
      this.mainCoreMesh.scale.z = 5.5 * fade;
      this.mainMidMesh.scale.x = 13.0 * fade;
      this.mainMidMesh.scale.z = 13.0 * fade;
      this.mainOuterMesh.scale.x = 22.0 * fade;
      this.mainOuterMesh.scale.z = 22.0 * fade;
      this.mainCoreMat.opacity = fade;
      this.mainMidMat.opacity = 0.72 * fade;
      this.mainOuterMat.opacity = 0.34 * fade;
      this.impactFlareMat.opacity = 0.85 * fade;
      this.beamRingMat.opacity = 0.8 * fade;

      if (this.phaseTimer <= 0) {
        this.hideAllVisuals();
        this.phase = 'idle';
        // #115 P0: Exact 54.0s total cycle on Aurora Fleet (45.9 + 4.5 + 2.7 + 0.9 = 54.0s)
        // so 4 blasts fire at 48s / 102s / 156s / 210s -> Idle Light Defeat @ ~211s!
        this.phaseTimer =
          state.playerFaction === 'light' ? 45.9 : 34.0 + Math.random() * 4.0;
        this.targetCapitalId = null;
        this.callbacks.onSiegeBeamStatus?.('idle', 0, this.phaseTimer, null);
      } else {
        this.callbacks.onSiegeBeamStatus?.('cooldown', fade, 0, this.targetCapitalId);
      }
    }
  }

  private beginCharge(state: CombatBattleState): void {
    this.phase = 'charging';
    this.chargeDuration =
      state.playerFaction === 'light' ? LIGHT_CHARGE_DURATION : DARK_CHARGE_DURATION;
    this.phaseTimer = this.chargeDuration;
    this.targetCapitalId = this.chooseSiegeBeamTarget(state);
    this.mainCoreMesh.visible = false;
    this.mainMidMesh.visible = false;
    this.mainOuterMesh.visible = false;
    this.impactFlareMesh.visible = false;
    for (const r of this.beamRings) r.visible = false;

    this.sound.playSiegeBeamCharge();
    const targetCap = this.findTargetCapital(state);
    this.callbacks.onFeedMessage(
      targetCap && state.playerFaction === 'light'
        ? `WARNING: Siege beam charging — targeting ${targetCap.name}!`
        : 'WARNING: Citadel siege beam charging!',
      'warning'
    );
  }

  private beginFire(state: CombatBattleState): void {
    this.phase = 'firing';
    this.phaseTimer = FIRE_DURATION;
    this.beamDamageAccum = 0;

    // Lock beam direction toward chosen Aurora capital ship (if still alive & clear of the hull)
    const targetCap = this.findTargetCapital(state);
    let locked = false;
    if (targetCap) {
      targetCap.root.getWorldPosition(this.impactWorldPos);
      this.beamDir.subVectors(this.impactWorldPos, this.focalWorldPos);
      this.beamLength = this.beamDir.length();
      this.beamDir.normalize();
      locked = this.beamClearsHull(state.citadel, this.beamDir);
      if (!locked) {
        // Fallback so beam never shoots through the Citadel hull
        this.targetCapitalId = null;
      }
    }
    if (!locked) {
      // Fire out over the Aurora fleet corridor (+Z) with a slight random offset
      this.beamDir.copy(this.fallbackBeamDir);
      this.beamDir.x += (Math.random() - 0.5) * 0.25;
      this.beamDir.y += (Math.random() - 0.5) * 0.14;
      this.beamDir.normalize();
      this.beamLength = 2500;
    }

    this.sound.playSiegeBeamFire();
    this.callbacks.onSiegeBeamFire?.(this.targetCapitalId);

    // Burst green sparks right out of the focal apex!
    this.explosions.spawnEnergyImpact(this.focalWorldPos, 'green', 24, 3.8);
  }

  private chooseSiegeBeamTarget(state: CombatBattleState): string | null {
    const carriers: CapitalShipHandle[] = [];
    const escorts: CapitalShipHandle[] = [];
    for (const cap of state.capitalShips) {
      if (cap.destroyed || cap.faction !== 'light') continue;
      cap.root.getWorldPosition(this.tmpVec);
      this.tmpVec.sub(this.focalWorldPos).normalize();
      if (this.beamClearsHull(state.citadel, this.tmpVec)) {
        if (cap.type === 'carrier') carriers.push(cap);
        else escorts.push(cap);
      }
    }

    // #104 P0: On Aurora Fleet, strictly focus-fire Aurora Carrier Flagships (lowest EHP first)
    // so 2 blasts reliably sink Dawnbreaker / Meridian for a genuine ~3-minute fleet survival clock!
    if (state.playerFaction === 'light' && carriers.length > 0) {
      carriers.sort((a, b) => a.hp + a.shields - (b.hp + b.shields));
      return carriers[0].id;
    }

    const pool = carriers.length > 0 ? carriers : escorts;
    if (pool.length === 0) return null;
    const chosen = pool[Math.floor(Math.random() * pool.length)];
    return chosen.id;
  }

  /**
   * Whether a beam leaving the focal point along `dir` (world space) stays clear of the station.
   * The emitter crowns the top pyramid, so it can fire anywhere above the stepped faces.
   */
  private beamClearsHull(ds: CitadelHandle, dir: THREE.Vector3): boolean {
    const shape = ds.shape;
    if (!shape) return dir.dot(this.dishNormal) > 0.15;
    const f = ds.siegeBeamFocalLocalPos;
    const reach = ds.radius * 2.5;
    return (
      citadelSegmentEntry(
        shape,
        f.x,
        f.y,
        f.z,
        f.x + dir.x * reach,
        f.y + dir.y * reach,
        f.z + dir.z * reach,
        citadelSurfaceRelief(shape)
      ) < 0
    );
  }

  private findTargetCapital(state: CombatBattleState): CapitalShipHandle | null {
    if (!this.targetCapitalId) return null;
    for (const cap of state.capitalShips) {
      if (cap.id === this.targetCapitalId && !cap.destroyed) return cap;
    }
    return null;
  }

  private updateTributaries(
    ds: CitadelHandle,
    intensity: number,
    elapsedTime: number
  ): void {
    const rimPoints = ds.siegeBeamRimLocalPoints;
    const count = Math.min(MAX_TRIBUTARIES, rimPoints.length);
    const pulse = 1 + 0.16 * Math.sin(elapsedTime * 36);
    const coreRadius = (0.8 + 1.8 * intensity) * pulse;
    const glowRadius = (2.1 + 4.4 * intensity) * pulse;

    this.tribCoreMat.opacity = Math.min(1, 0.35 + 0.65 * intensity);
    this.tribGlowMat.opacity = Math.min(0.85, 0.2 + 0.65 * intensity);

    for (let i = 0; i < MAX_TRIBUTARIES; i++) {
      const coreMesh = this.tribCoreMeshes[i];
      const glowMesh = this.tribGlowMeshes[i];
      if (i >= count) {
        coreMesh.visible = false;
        glowMesh.visible = false;
        continue;
      }

      this.tmpRimWorld.copy(rimPoints[i]).applyMatrix4(ds.root.matrixWorld);
      this.tmpVec.subVectors(this.focalWorldPos, this.tmpRimWorld);
      const len = this.tmpVec.length();
      if (len < 0.01) {
        coreMesh.visible = false;
        glowMesh.visible = false;
        continue;
      }
      this.tmpVec.divideScalar(len);
      this.tmpMid
        .addVectors(this.tmpRimWorld, this.focalWorldPos)
        .multiplyScalar(0.5);

      if (this.tmpVec.y < -0.9999) {
        this.tmpQuat.set(1, 0, 0, 0);
      } else {
        this.tmpQuat.setFromUnitVectors(this.upAxis, this.tmpVec);
      }

      coreMesh.visible = true;
      coreMesh.position.copy(this.tmpMid);
      coreMesh.quaternion.copy(this.tmpQuat);
      coreMesh.scale.set(coreRadius, len, coreRadius);

      glowMesh.visible = true;
      glowMesh.position.copy(this.tmpMid);
      glowMesh.quaternion.copy(this.tmpQuat);
      glowMesh.scale.set(glowRadius, len, glowRadius);
    }
  }

  private updateMainBeam(
    dt: number,
    state: CombatBattleState,
    elapsedRatio: number,
    aiFighters: readonly FighterAgent[],
    damageFighter: DamageFighterFn
  ): void {
    const targetCap = this.findTargetCapital(state);
    let hitCapital = false;
    if (targetCap) {
      targetCap.root.getWorldPosition(this.impactWorldPos);
      this.beamDir.subVectors(this.impactWorldPos, this.focalWorldPos);
      this.beamLength = Math.max(40, this.beamDir.length());
      this.beamDir.normalize();
      hitCapital = true;
    } else {
      this.beamLength = 2500;
      this.impactWorldPos
        .copy(this.focalWorldPos)
        .addScaledVector(this.beamDir, this.beamLength);
    }

    const pulse = 1 + 0.14 * Math.sin(state.elapsedTime * 42);
    const coreR = 5.6 * pulse;
    const midR = 13.5 * pulse;
    const outerR = 23.0 * pulse;

    this.tmpMid
      .copy(this.focalWorldPos)
      .addScaledVector(this.beamDir, this.beamLength * 0.5);
    if (this.beamDir.y < -0.9999) {
      this.tmpQuat.set(1, 0, 0, 0);
    } else {
      this.tmpQuat.setFromUnitVectors(this.upAxis, this.beamDir);
    }

    this.mainCoreMesh.visible = true;
    this.mainCoreMesh.position.copy(this.tmpMid);
    this.mainCoreMesh.quaternion.copy(this.tmpQuat);
    this.mainCoreMesh.scale.set(coreR, this.beamLength, coreR);
    this.mainCoreMat.opacity = 0.98;

    this.mainMidMesh.visible = true;
    this.mainMidMesh.position.copy(this.tmpMid);
    this.mainMidMesh.quaternion.copy(this.tmpQuat);
    this.mainMidMesh.scale.set(midR, this.beamLength, midR);
    this.mainMidMat.opacity = 0.76;

    this.mainOuterMesh.visible = true;
    this.mainOuterMesh.position.copy(this.tmpMid);
    this.mainOuterMesh.quaternion.copy(this.tmpQuat);
    this.mainOuterMesh.scale.set(outerR, this.beamLength, outerR);
    this.mainOuterMat.opacity = 0.36;

    // Blazing focal orb
    this.focalOrbMesh.visible = true;
    this.focalOrbMesh.position.copy(this.focalWorldPos);
    this.focalOrbMesh.scale.setScalar(26 * pulse);
    this.focalOrbMat.opacity = 0.95;

    // Racing shock rings down the beam
    this.beamRingMat.opacity = 0.82;
    for (let i = 0; i < BEAM_RING_COUNT; i++) {
      const ring = this.beamRings[i];
      ring.visible = true;
      const frac = ((elapsedRatio * 3.8 + i / BEAM_RING_COUNT) % 1);
      const distAlong = frac * this.beamLength;
      ring.position
        .copy(this.focalWorldPos)
        .addScaledVector(this.beamDir, distAlong);
      ring.quaternion.copy(this.tmpQuat);
      const rScale = 16 + 18 * Math.sin(frac * Math.PI);
      ring.scale.setScalar(rScale);
    }

    // Capital ship impact flare & sustained siegeBeam damage
    if (hitCapital && targetCap) {
      this.impactFlareMesh.visible = true;
      this.impactFlareMesh.position.copy(this.impactWorldPos);
      this.impactFlareMesh.scale.setScalar(34 * pulse);
      this.impactFlareMat.opacity = 0.92;

      // #115 P0: On Aurora Fleet, deliver ~51% of Carrier total EHP per SiegeBeam blast
      // (2 blasts = 102% EHP guaranteed per flagship -> 4 blasts at 48/102/156/210s => ~211s Idle Defeat);
      // on Obsidian Armada, keep ~22% dramatic damage (respecting BattleDirector's 15% Carrier floor).
      const beamDmgRatio = state.playerFaction === 'light' ? 0.51 : 0.22;
      const totalBeamDamage = (targetCap.maxHp + targetCap.maxShields) * beamDmgRatio;
      const dps = totalBeamDamage / FIRE_DURATION;
      this.beamDamageAccum += dps * dt;
      if (this.beamDamageAccum >= 32) {
        const chunk = this.beamDamageAccum;
        this.beamDamageAccum = 0;
        this.callbacks.onDamageCapital(
          targetCap.id,
          null,
          chunk,
          this.impactWorldPos.clone(),
          false,
          'siege_beam'
        );
        this.explosions.spawnEnergyImpact(this.impactWorldPos, 'green', 8, 2.4);
      }
    } else {
      this.impactFlareMesh.visible = false;
    }

    // Vaporize any unlucky fighter that crosses right inside the colossal beam cylinder!
    const beamHitR = 24;
    const beamHitRSq = beamHitR * beamHitR;
    for (let i = 0; i < aiFighters.length; i++) {
      const f = aiFighters[i];
      if (!f.alive) continue;
      this.tmpVec.subVectors(f.position, this.focalWorldPos);
      const proj = this.tmpVec.dot(this.beamDir);
      if (proj < 0 || proj > this.beamLength) continue;
      this.tmpMid.copy(this.focalWorldPos).addScaledVector(this.beamDir, proj);
      if (f.position.distanceToSquared(this.tmpMid) <= beamHitRSq) {
        damageFighter(f.id, 600 * dt, f.position, false);
      }
    }

    if (state.player.alive) {
      this.tmpVec.subVectors(state.player.position, this.focalWorldPos);
      const proj = this.tmpVec.dot(this.beamDir);
      if (proj > 0 && proj < this.beamLength) {
        this.tmpMid.copy(this.focalWorldPos).addScaledVector(this.beamDir, proj);
        if (state.player.position.distanceToSquared(this.tmpMid) <= beamHitRSq) {
          this.callbacks.onDamagePlayer(
            140 * dt,
            state.player.position.clone(),
            'siege_beam',
            this.focalWorldPos.clone(),
            state.citadel.id
          );
        }
      }
    }
  }

  dispose(): void {
    this.reset();
    this.scene.remove(this.root);
    this.unitCylGeom.dispose();
    this.unitSphereGeom.dispose();
    this.ringGeom.dispose();
    this.tribCoreMat.dispose();
    this.tribGlowMat.dispose();
    this.mainCoreMat.dispose();
    this.mainMidMat.dispose();
    this.mainOuterMat.dispose();
    this.focalOrbMat.dispose();
    this.impactFlareMat.dispose();
    this.beamRingMat.dispose();
  }
}
