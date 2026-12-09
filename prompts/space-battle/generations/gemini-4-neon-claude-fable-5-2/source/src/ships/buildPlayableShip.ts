import * as THREE from 'three';
import type { ShipBuildOptions, ShipId, ShipModelHandle } from '../types';
import { DetailLevel } from '../bricks/BrickBuilder';
import { buildAnvil } from './aurora/anvil';
import { buildDart } from './aurora/dart';
import { buildHalberd } from './aurora/halberd';
import { buildKestrel } from './aurora/kestrel';
import { buildMarlin } from './aurora/marlin';
import { buildBreaker } from './obsidian/breaker';
import { buildRevenant } from './obsidian/revenant';
import { buildShrike } from './obsidian/shrike';
import { buildStinger } from './obsidian/stinger';
import { buildTalon } from './obsidian/talon';

const aiPrototypeCache = new Map<ShipId, ShipModelHandle>();

function buildRawShip(id: ShipId, detail: DetailLevel): ShipModelHandle {
  switch (id) {
    case 'marlin':
      return buildMarlin(detail);
    case 'kestrel':
      return buildKestrel(detail);
    case 'dart':
      return buildDart(detail);
    case 'anvil':
      return buildAnvil(detail);
    case 'halberd':
      return buildHalberd(detail);
    case 'shrike':
      return buildShrike(detail);
    case 'talon':
      return buildTalon(detail);
    case 'revenant':
      return buildRevenant(detail);
    case 'breaker':
      return buildBreaker(detail);
    case 'stinger':
      return buildStinger(detail);
  }
}

/**
 * Clone a cached AI-detail prototype so dozens of dogfighting AI starfighters
 * share GPU BufferGeometries and PBR Materials with near-zero spawn cost.
 */
function cloneAiHandle(proto: ShipModelHandle): ShipModelHandle {
  const clonedRoot = proto.root.clone(true);
  const engineMeshes: THREE.Mesh[] = [];
  clonedRoot.traverse((obj) => {
    if (obj instanceof THREE.Mesh && obj.name.includes('|eng')) {
      engineMeshes.push(obj);
    }
  });

  return {
    id: proto.id,
    root: clonedRoot,
    muzzles: proto.muzzles.map((v) => v.clone()),
    torpedoMuzzles: proto.torpedoMuzzles.map((v) => v.clone()),
    engineMeshes,
    cockpitOffset: proto.cockpitOffset.clone(),
    boundingRadius: proto.boundingRadius,
    brickColors: [...proto.brickColors],
    // AI instances share cached prototype geometries/materials; dispose is a clean no-op
    dispose: () => {
      clonedRoot.clear();
    },
  };
}

/**
 * Build any of the 10 playable Space Battle starfighters (5 Aurora Fleet, 5 Obsidian Armada).
 *
 * - `detail: 'hero'` (default): full brick micro-bevels, dense molded studs, printed brick
 *   cockpit decals, unique throttle-modulated engine glow, and animated pivots (wings, turrets).
 * - `detail: 'ai'`: unmistakable brick silhouette with cached shared BufferGeometries so 40+
 *   dogfighting AI starfighters lock smoothly at 60 fps.
 */
export function buildPlayableShip(
  id: ShipId,
  opts: ShipBuildOptions = {},
): ShipModelHandle {
  const detail: DetailLevel = opts.detail ?? 'hero';
  if (detail === 'ai') {
    let proto = aiPrototypeCache.get(id);
    if (!proto) {
      proto = buildRawShip(id, 'ai');
      aiPrototypeCache.set(id, proto);
    }
    return cloneAiHandle(proto);
  }
  return buildRawShip(id, 'hero');
}
