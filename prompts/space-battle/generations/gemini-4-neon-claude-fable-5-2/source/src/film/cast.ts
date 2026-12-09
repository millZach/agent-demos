import * as THREE from 'three';
import { buildCapitalShip } from '../ships/capitalShips';
import { buildPlayableShip } from '../ships/buildPlayableShip';
import { buildCitadel } from '../ships/station/citadel';
import type { CapitalShipHandle, CapitalShipType, CitadelHandle, CitadelShape, ShipId, ShipModelHandle } from '../types';
import { Actor, findNozzles, samplePointCloud, type Nozzle, type PointCloud } from './FilmActors';
import type { SceneCtx } from './FilmApp';
import { Rng } from './rng';

/** Builds the film's cast from the game's own ship models. */

export const AURORA_ENGINE = 0x52dcff;
export const OBSIDIAN_ENGINE = 0xff5a1e;
export const AURORA_BOLT = new THREE.Color(0x35d4ff);
export const OBSIDIAN_BOLT = new THREE.Color(0xff3a16);

const AURORA: ReadonlySet<string> = new Set(['kestrel', 'marlin', 'dart', 'anvil', 'halberd']);

export const isAurora = (id: ShipId): boolean => AURORA.has(id);

function hash(text: string): number {
  let h = 2166136261;
  for (let i = 0; i < text.length; i++) h = Math.imul(h ^ text.charCodeAt(i), 16777619);
  return h >>> 0;
}

interface Meta {
  nozzles: Nozzle[];
  cloud: PointCloud;
}

function reset(root: THREE.Object3D): void {
  root.visible = true;
  root.position.set(0, 0, 0);
  root.quaternion.identity();
  root.scale.setScalar(1);
  root.updateMatrixWorld(true);
}

export interface FighterActor extends Actor {
  shipId: ShipId;
}

/** A fighter. `key` names this individual so re-renders reuse the same built model. */
export function fighter(ctx: SceneCtx, key: string, id: ShipId, detail: 'hero' | 'ai' = 'ai'): FighterActor {
  const h = ctx.cached<ShipModelHandle>(`ship:${key}`, () => buildPlayableShip(id, { detail }));
  reset(h.root);
  const meta = ctx.cached<Meta>(`meta:${id}:${detail}`, () => ({
    nozzles: findNozzles(h.root, h.engineMeshes, h.boundingRadius),
    cloud: samplePointCloud(h.root, detail === 'hero' ? 1100 : 520, new Rng(hash(id))),
  }));
  const anim = h.updateAnimation;
  const actor = new Actor({
    root: h.root,
    radius: h.boundingRadius,
    muzzles: h.muzzles,
    engineColor: isAurora(id) ? AURORA_ENGINE : OBSIDIAN_ENGINE,
    nozzles: meta.nozzles,
    animate: anim ? (dt, t) => anim(dt, t, { throttle: 1, boosting: false, combatMode: true }) : undefined,
    seed: hash(key) % 997,
  }) as FighterActor;
  actor.cloud = meta.cloud;
  actor.shipId = id;
  ctx.add(actor);
  return actor;
}

export interface CapitalActor extends Actor {
  handle: CapitalShipHandle;
}

export function capital(ctx: SceneCtx, key: string, type: CapitalShipType, name: string, debris = 2600): CapitalActor {
  const h = ctx.cached<CapitalShipHandle>(`cap:${key}`, () => buildCapitalShip(type, key, name));
  reset(h.root);
  const meta = ctx.cached<Meta>(`capmeta:${type}`, () => ({
    nozzles: findNozzles(h.root, h.engineMeshes, h.boundingRadius),
    cloud: samplePointCloud(h.root, debris, new Rng(hash(type))),
  }));
  const anim = h.updateAnimation;
  const actor = new Actor({
    root: h.root,
    radius: h.boundingRadius,
    muzzles: h.turretMuzzles,
    engineColor: type === 'dreadnought' ? OBSIDIAN_ENGINE : AURORA_ENGINE,
    nozzles: meta.nozzles,
    animate: anim ? (dt, t) => anim(dt, t) : undefined,
    seed: hash(key) % 997,
  }) as CapitalActor;
  actor.cloud = meta.cloud;
  actor.handle = h;
  actor.plume = 0.42;
  actor.engineGain = 0.9;
  ctx.add(actor);
  return actor;
}

export interface CitadelActor extends Actor {
  handle: CitadelHandle;
  shape: CitadelShape;
}

/** The Citadel, centred on the origin with its seam in the XZ plane. */
export function citadel(ctx: SceneCtx, radius: number): CitadelActor {
  const h = ctx.cached<CitadelHandle>(`citadel:${radius}`, () => buildCitadel(radius));
  reset(h.root);
  if (!h.shape) throw new Error('The Citadel model did not describe its shape');
  const anim = h.updateAnimation;
  const actor = new Actor({
    root: h.root,
    radius: h.radius,
    nozzles: [],
    animate: anim ? (dt, t) => anim(dt, t) : undefined,
  }) as CitadelActor;
  actor.handle = h;
  actor.shape = h.shape;
  ctx.add(actor);
  return actor;
}
