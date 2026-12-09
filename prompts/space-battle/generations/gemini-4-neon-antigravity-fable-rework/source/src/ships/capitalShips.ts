import type { CapitalShipHandle, CapitalShipType } from '../types';
import { buildCarrier } from './capital/carrier';
import { buildDreadnought } from './capital/dreadnought';
import { buildFrigate } from './capital/frigate';

/** Build one of the three capital ships: the Obsidian Dreadnought, or the Aurora Carrier or Frigate. */
export function buildCapitalShip(type: CapitalShipType, id: string, name: string): CapitalShipHandle {
  switch (type) {
    case 'dreadnought':
      return buildDreadnought(id, name);
    case 'carrier':
      return buildCarrier(id, name);
    case 'frigate':
      return buildFrigate(id, name);
  }
}
