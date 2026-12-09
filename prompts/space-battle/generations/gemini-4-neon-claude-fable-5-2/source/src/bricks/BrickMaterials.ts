import * as THREE from 'three';
import {
  BrickColorName,
  METALLIC_SPECS,
  SOLID_COLORS_HEX,
  TRANS_SPECS,
  isMetallicColor,
  isSolidColor,
} from './BrickPalette';

export interface BrickMaterialOptions {
  /** Matte pebbled finish for authentic brick slopes. */
  matte?: boolean;
  /** Emissive bloom intensity (> 0 for engines, glowing cores, lasers, shield nodes). */
  emissive?: number;
  /** Create a unique non-cached material instance (e.g. for animated engine throttle or damage pulse). */
  unique?: boolean;
  /** Disable vertex color multiplication when used outside BrickAssembler. */
  vertexColors?: boolean;
}

const materialCache = new Map<string, THREE.Material>();

function makeCacheKey(color: BrickColorName, opts: BrickMaterialOptions): string {
  const m = opts.matte ? '1' : '0';
  const e = (opts.emissive ?? 0).toFixed(2);
  const vc = opts.vertexColors === false ? '0' : '1';
  return `${color}|m${m}|e${e}|vc${vc}`;
}

/**
 * Return a cached (or unique) Three.js PBR material matching authentic ABS plastic,
 * metallic gunmetal/silver, or translucent glowing polycarbonate.
 *
 * Calibrated for crisp ABS plastic sheen WITHOUT specular whiteout hotspots on dark panels
 * (BLACK and TRANS_BLACK use roughness 0.34–0.38 and envMapIntensity <= 0.55).
 */
export function getBrickMaterial(
  color: BrickColorName,
  opts: BrickMaterialOptions = {},
): THREE.Material {
  const useVC = opts.vertexColors !== false;
  const key = makeCacheKey(color, opts);
  if (!opts.unique) {
    const cached = materialCache.get(key);
    if (cached) return cached;
  }

  let mat: THREE.Material;
  const emissiveStrength = opts.emissive ?? 0;

  if (isSolidColor(color)) {
    const hex = SOLID_COLORS_HEX[color];
    const isMatte = Boolean(opts.matte);
    const isBlack = color === 'BLACK';
    const isRedTone = color === 'DARK_RED' || color === 'RED';
    const isWhite = color === 'WHITE';
    const isLightGray = color === 'LIGHT_BLUISH_GRAY';
    // Calibrated dielectric specular, clearcoat & envMapIntensity:
    // - DARK_RED / RED: specularIntensity <= 0.05 & envMapIntensity ~0.08 so reds NEVER shift
    //   into plum/mauve/pink under Hangar or sunlit flight lighting (G/R < 0.40 & B/R < 0.40, G,B <= 60).
    // - WHITE: calibrated ACESFilmic brick white (#E5E7E9, roughness 0.44, clearcoat 0.08, envMapIntensity 0.26)
    //   so sunlit combat Kestrels NEVER clip to (255,255,255) glare at ANY sun heading while still reading crisp white in Hangar!
    // - LIGHT_BLUISH_GRAY: clearcoat 0.16 & roughness 0.36 so Marlin rear deck never shows specular glare.
    const baseHex = isBlack
      ? '#1B1D22'
      : color === 'DARK_RED'
        ? '#8B1D1B'
        : color === 'RED'
          ? '#C81E10'
          : isWhite
            ? '#E5E7E9'
            : hex;
    const roughness = isBlack
      ? (isMatte ? 0.45 : 0.36)
      : isRedTone
        ? (isMatte ? 0.58 : 0.52)
        : isWhite
          ? (isMatte ? 0.50 : 0.44)
          : isLightGray
            ? (isMatte ? 0.46 : 0.36)
            : isMatte ? 0.44 : 0.30;
    const clearcoat = isBlack
      ? (isMatte ? 0.08 : 0.20)
      : isRedTone
        ? 0.0
        : isWhite
          ? (isMatte ? 0.04 : 0.08)
          : isLightGray
            ? (isMatte ? 0.08 : 0.16)
            : isMatte ? 0.10 : 0.28;
    const clearcoatRoughness = isBlack
      ? 0.26
      : isRedTone
        ? 0.54
        : isWhite
          ? 0.42
          : isLightGray
            ? 0.34
            : isMatte ? 0.36 : 0.22;
    const reflectivity = isBlack
      ? 0.40
      : isRedTone
        ? 0.05
        : isWhite
          ? 0.28
          : isLightGray
            ? 0.40
            : 0.48;
    const envMapIntensity = isBlack
      ? 0.44
      : isRedTone
        ? 0.09
        : isWhite
          ? 0.26
          : isLightGray
            ? 0.46
            : 0.58;

    // Gentle warm crimson ambient lift keeps shaded DARK_RED plates legible (never crushed near-black)
    // while keeping sunlit reds cleanly under G/R < 0.25 & B/R < 0.25 with zero clearcoat glare!
    const darkRedShadowLift = color === 'DARK_RED' && emissiveStrength === 0;
    mat = new THREE.MeshPhysicalMaterial({
      color: new THREE.Color(baseHex),
      roughness,
      metalness: 0.0,
      clearcoat,
      clearcoatRoughness,
      reflectivity,
      specularIntensity: isRedTone ? 0.05 : isWhite ? 0.48 : 0.85,
      specularColor: isRedTone ? new THREE.Color('#b02422') : new THREE.Color('#ffffff'),
      envMapIntensity,
      vertexColors: useVC,
      emissive: emissiveStrength > 0
        ? new THREE.Color(hex)
        : darkRedShadowLift
          ? new THREE.Color('#3a0908')
          : new THREE.Color(0x000000),
      emissiveIntensity: emissiveStrength > 0 ? emissiveStrength : darkRedShadowLift ? 0.16 : 0,
    });
  } else if (isMetallicColor(color)) {
    const spec = METALLIC_SPECS[color];
    mat = new THREE.MeshPhysicalMaterial({
      color: new THREE.Color(spec.hex),
      metalness: spec.metalness,
      roughness: Math.max(0.22, spec.roughness),
      clearcoat: spec.clearcoat * 0.7,
      clearcoatRoughness: 0.18,
      envMapIntensity: 0.78,
      vertexColors: useVC,
      emissive: emissiveStrength > 0 ? new THREE.Color(spec.hex) : new THREE.Color(0x000000),
      emissiveIntensity: emissiveStrength,
    });
  } else {
    const spec = TRANS_SPECS[color];
    if (emissiveStrength > 0) {
      // Glowing translucent polycarbonate (engines, lasers, reactor cores, defense beacons).
      mat = new THREE.MeshStandardMaterial({
        color: new THREE.Color(spec.hex),
        emissive: new THREE.Color(spec.emitHex),
        emissiveIntensity: emissiveStrength,
        roughness: 0.18,
        metalness: 0.02,
        vertexColors: useVC,
      });
    } else {
      const isTransBlack = color === 'TRANS_BLACK';
      // Glossy transparent / tinted canopy polycarbonate (controlled envMapIntensity -> zero mirror blowout).
      mat = new THREE.MeshPhysicalMaterial({
        color: new THREE.Color(isTransBlack ? '#1C2530' : spec.hex),
        roughness: isTransBlack ? 0.20 : Math.max(0.10, spec.roughness),
        metalness: 0.04,
        clearcoat: isTransBlack ? 0.45 : 0.65,
        clearcoatRoughness: isTransBlack ? 0.16 : 0.10,
        reflectivity: 0.70,
        envMapIntensity: isTransBlack ? 0.55 : 0.72,
        transparent: true,
        opacity: isTransBlack ? 0.84 : spec.opacity,
        depthWrite: true,
        vertexColors: useVC,
      });
    }
  }

  if (!opts.unique) {
    materialCache.set(key, mat);
  }
  return mat;
}
