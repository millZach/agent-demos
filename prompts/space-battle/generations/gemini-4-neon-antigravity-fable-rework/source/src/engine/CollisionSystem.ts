import * as THREE from 'three';
import type { CapitalShipHandle, CitadelHandle, FighterAgent } from '../types';
import type { FlightController } from './FlightController';
import {
  citadelSurfaceRelief,
  createCitadelSolidResult,
  queryCitadelSolid,
} from '../combat/citadelSolid';

export interface CollisionImpact {
  collided: boolean;
  damage: number;
  point: THREE.Vector3;
  label: string;
}

/**
 * Fast sphere + OBB collision solver for Space Battle space flight (E9):
 * - Citadel stepped double pyramid with its open, flyable seam (shared `citadelSolid` test)
 * - Capital ship OBB hull grazing with horizon-preserving smooth deflection (NO quaternion roll snap!)
 * - Graze cooldown 1.0s
 * - Exact ballistic lead-point intercept math for arcade-sim HUD pip
 */
export class CollisionSystem {
  private readonly invMat = new THREE.Matrix4();
  private readonly localPos = new THREE.Vector3();
  private readonly clampedPos = new THREE.Vector3();
  private readonly localNormal = new THREE.Vector3();
  private readonly worldNormal = new THREE.Vector3();
  private readonly tmpVec = new THREE.Vector3();
  private readonly tmpFwd = new THREE.Vector3();
  private readonly tmpSlide = new THREE.Vector3();
  private readonly dsPos = new THREE.Vector3();
  private readonly solidHit = createCitadelSolidResult();

  private grazeCooldown = 0;

  public reset(): void {
    this.grazeCooldown = 0;
  }

  public resolvePlayerCollisions(
    dt: number,
    flight: FlightController,
    playerRadius: number,
    capitalShips: CapitalShipHandle[],
    citadel: CitadelHandle | null,
    fighters: FighterAgent[]
  ): CollisionImpact {
    if (this.grazeCooldown > 0) {
      this.grazeCooldown = Math.max(0, this.grazeCooldown - dt);
    }

    const playerPos = flight.position;
    const impact: CollisionImpact = {
      collided: false,
      damage: 0,
      point: new THREE.Vector3(),
      label: '',
    };

    // 1. Citadel stepped pyramids + pylons (the seam gap between the halves stays open)
    if (citadel && !citadel.destroyed && citadel.shape) {
      citadel.root.getWorldPosition(this.dsPos);
      this.tmpVec.copy(playerPos).sub(this.dsPos);
      const margin = playerRadius + citadelSurfaceRelief(citadel.shape);
      const hit = queryCitadelSolid(
        citadel.shape,
        this.tmpVec.x,
        this.tmpVec.y,
        this.tmpVec.z,
        margin,
        this.solidHit
      );

      if (hit.inside) {
        this.worldNormal.copy(hit.normal);
        playerPos.copy(this.dsPos).add(hit.exit).addScaledVector(this.worldNormal, 2.0);
        this.scheduleSlideDeflection(flight, this.worldNormal);

        if (this.grazeCooldown <= 0) {
          this.grazeCooldown = 1.0;
          impact.collided = true;
          impact.damage = 14;
          impact.point.copy(this.dsPos).add(hit.exit).addScaledVector(this.worldNormal, -playerRadius);
          impact.label = 'Citadel Hull';
        }
      }
    }

    // 2. Capital Ship OBB hulls (push out + smooth 0.25s horizon-preserving glide)
    for (let i = 0; i < capitalShips.length; i++) {
      const ship = capitalShips[i];
      if (ship.destroyed) continue;

      ship.root.getWorldPosition(this.tmpVec);
      const broadRadius = ship.boundingRadius + playerRadius + 8;
      if (playerPos.distanceToSquared(this.tmpVec) > broadRadius * broadRadius) {
        continue;
      }

      ship.root.updateMatrixWorld();
      this.invMat.copy(ship.root.matrixWorld).invert();
      this.localPos.copy(playerPos).applyMatrix4(this.invMat);

      const hx = ship.halfExtents.x;
      const hy = ship.halfExtents.y;
      const hz = ship.halfExtents.z;

      this.clampedPos.set(
        THREE.MathUtils.clamp(this.localPos.x, -hx, hx),
        THREE.MathUtils.clamp(this.localPos.y, -hy, hy),
        THREE.MathUtils.clamp(this.localPos.z, -hz, hz)
      );

      this.localNormal.copy(this.localPos).sub(this.clampedPos);
      const distSq = this.localNormal.lengthSq();
      const padRadius = playerRadius + 2.5;

      if (distSq < padRadius * padRadius) {
        if (distSq > 0.0001) {
          this.localNormal.normalize();
        } else {
          const dx = hx - Math.abs(this.localPos.x);
          const dy = hy - Math.abs(this.localPos.y);
          const dz = hz - Math.abs(this.localPos.z);
          if (dy <= dx && dy <= dz) {
            this.localNormal.set(0, this.localPos.y >= 0 ? 1 : -1, 0);
          } else if (dx <= dz) {
            this.localNormal.set(this.localPos.x >= 0 ? 1 : -1, 0, 0);
          } else {
            this.localNormal.set(0, 0, this.localPos.z >= 0 ? 1 : -1);
          }
        }

        this.clampedPos.addScaledVector(this.localNormal, padRadius + 2.5);
        playerPos.copy(this.clampedPos).applyMatrix4(ship.root.matrixWorld);

        this.worldNormal
          .copy(this.localNormal)
          .transformDirection(ship.root.matrixWorld)
          .normalize();
        this.scheduleSlideDeflection(flight, this.worldNormal);

        if (this.grazeCooldown <= 0) {
          this.grazeCooldown = 1.0;
          impact.collided = true;
          impact.damage = 12;
          impact.point.copy(playerPos);
          impact.label = ship.name;
        }
      }
    }

    // 3. Soft separation against AI fighters (zero roll disruption)
    for (let i = 0; i < fighters.length; i++) {
      const f = fighters[i];
      if (!f.alive || f.isPlayer) continue;
      this.tmpVec.copy(playerPos).sub(f.position);
      const minSep = playerRadius + f.boundingRadius;
      const dSq = this.tmpVec.lengthSq();
      if (dSq < minSep * minSep && dSq > 0.0001) {
        const d = Math.sqrt(dSq);
        this.worldNormal.copy(this.tmpVec).divideScalar(d);
        const push = (minSep - d) * 0.65;
        playerPos.addScaledVector(this.worldNormal, push);
        f.position.addScaledVector(this.worldNormal, -push * 0.6);

        if (this.grazeCooldown <= 0) {
          this.grazeCooldown = 1.0;
          impact.collided = true;
          impact.damage = 8;
          impact.point.copy(f.position);
          impact.label = f.name;
        }
      }
    }

    return impact;
  }

  private scheduleSlideDeflection(
    flight: FlightController,
    surfaceNormal: THREE.Vector3
  ): void {
    flight.getForward(this.tmpFwd);
    const intoSurface = this.tmpFwd.dot(surfaceNormal);
    if (intoSurface < 0) {
      this.tmpSlide
        .copy(this.tmpFwd)
        .addScaledVector(surfaceNormal, -intoSurface * 1.2 + 0.18)
        .normalize();
      flight.triggerSmoothDeflection(this.tmpSlide);
    }
  }

  /**
   * Computes exact first-order ballistic lead intercept point for HUD targeting pip & aim assist.
   */
  public static computeLeadPoint(
    shooterPos: THREE.Vector3,
    boltSpeed: number,
    targetPos: THREE.Vector3,
    targetVel: THREE.Vector3,
    out: THREE.Vector3
  ): THREE.Vector3 {
    const rx = targetPos.x - shooterPos.x;
    const ry = targetPos.y - shooterPos.y;
    const rz = targetPos.z - shooterPos.z;

    const vx = targetVel.x;
    const vy = targetVel.y;
    const vz = targetVel.z;

    const a = vx * vx + vy * vy + vz * vz - boltSpeed * boltSpeed;
    const b = 2 * (rx * vx + ry * vy + rz * vz);
    const c = rx * rx + ry * ry + rz * rz;

    let t = Math.sqrt(c) / Math.max(1, boltSpeed);
    if (Math.abs(a) < 1e-4) {
      if (Math.abs(b) > 1e-4) {
        const linearT = -c / b;
        if (linearT > 0) t = linearT;
      }
    } else {
      const disc = b * b - 4 * a * c;
      if (disc >= 0) {
        const sqrtDisc = Math.sqrt(disc);
        const t1 = (-b - sqrtDisc) / (2 * a);
        const t2 = (-b + sqrtDisc) / (2 * a);
        if (t1 > 0 && t2 > 0) {
          t = Math.min(t1, t2);
        } else if (t1 > 0) {
          t = t1;
        } else if (t2 > 0) {
          t = t2;
        }
      }
    }

    t = Math.max(0, Math.min(2.6, t));
    return out.set(
      targetPos.x + vx * t,
      targetPos.y + vy * t,
      targetPos.z + vz * t
    );
  }
}
