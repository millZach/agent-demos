/**
 * Official brick / BrickLink ABS Plastic, Metallic, and Translucent Polycarbonate Color Palette
 * plus canonical physical brick System ratios (normalized to 1 stud = 1.0 unit).
 *
 * Physical brick System ratios (from spec/brick_spec.md):
 *   P = 8.0 mm       -> 1.0000 stud units
 *   H_PLATE = 3.2 mm -> 0.4000 stud units
 *   H_BRICK = 9.6 mm -> 1.2000 stud units (3 plates)
 *   STUD_D = 4.8 mm  -> 0.6000 stud units (radius = 0.3000)
 *   STUD_H = 1.7 mm  -> 0.2125 stud units
 */

export const BRICK_STUD_PITCH = 1.0;
export const BRICK_PLATE_HEIGHT = 0.4;
export const BRICK_BRICK_HEIGHT = 1.2;
export const BRICK_STUD_DIAMETER = 0.6;
export const BRICK_STUD_RADIUS = 0.3;
export const BRICK_STUD_HEIGHT = 0.2125;
/** Per-side micro-seam inset (slightly enhanced for crisp WebGL brick silhouette readability). */
export const BRICK_SEAM = 0.015;
/** Outer top edge chamfer width catching specular highlights. */
export const BRICK_BEVEL = 0.032;
/** Top rim chamfer on cylindrical molded studs. */
export const BRICK_STUD_CHAMFER = 0.042;

export const SOLID_COLORS_HEX = {
  LIGHT_BLUISH_GRAY: '#A0A5A9',
  DARK_BLUISH_GRAY: '#6C6E68',
  WHITE: '#F2F3F2',
  BLACK: '#1B2128',
  DARK_RED: '#720E0F',
  RED: '#C91A09',
  TAN: '#E4CD9E',
  DARK_TAN: '#958A73',
  REDDISH_BROWN: '#582A12',
  DARK_BROWN: '#352100',
  DARK_BLUE: '#0A3463',
  BLUE: '#0055BF',
  SAND_BLUE: '#6074A1',
  SAND_GREEN: '#6E8B74',
  DARK_GREEN: '#184632',
  LIGHT_NOUGAT: '#F6D7B3',
  YELLOW: '#F2CD37',
  ORANGE: '#FE8A18',
  BRIGHT_GREEN: '#237841',
  LIGHT_GRAY: '#9BA19D',
  DARK_GRAY: '#54595C',
  DARK_TURQUOISE: '#008F9B',
  MEDIUM_AZURE: '#36AEBF',
  BRIGHT_LIGHT_ORANGE: '#F8BB3D',
  DARK_ORANGE: '#A95500',
  MAGENTA: '#923978',
} as const;

export interface MetallicColorSpec {
  readonly hex: string;
  readonly metalness: number;
  readonly roughness: number;
  readonly clearcoat: number;
}

export const METALLIC_SPECS = {
  GUNMETAL: {
    hex: '#3E4042',
    metalness: 0.72,
    roughness: 0.26,
    clearcoat: 0.20,
  },
  FLAT_SILVER: {
    hex: '#8D9196',
    metalness: 0.78,
    roughness: 0.22,
    clearcoat: 0.25,
  },
  CHROME_SILVER: {
    hex: '#CFD4D8',
    metalness: 0.94,
    roughness: 0.10,
    clearcoat: 0.35,
  },
} as const satisfies Record<string, MetallicColorSpec>;

export interface TransColorSpec {
  readonly hex: string;
  readonly emitHex: string;
  readonly opacity: number;
  readonly roughness: number;
}

export const TRANS_SPECS = {
  TRANS_CLEAR: {
    hex: '#E6F0FA',
    emitHex: '#FFFFFF',
    opacity: 0.52,
    roughness: 0.05,
  },
  TRANS_LIGHT_BLUE: {
    hex: '#62C2EB',
    emitHex: '#12A8FF',
    opacity: 0.78,
    roughness: 0.06,
  },
  TRANS_DARK_BLUE: {
    hex: '#0B46C8',
    emitHex: '#1A6BFF',
    opacity: 0.80,
    roughness: 0.06,
  },
  TRANS_RED: {
    hex: '#DF1F26',
    emitHex: '#FF2020',
    opacity: 0.82,
    roughness: 0.06,
  },
  TRANS_BRIGHT_GREEN: {
    hex: '#35DF58',
    emitHex: '#1AFF45',
    opacity: 0.82,
    roughness: 0.06,
  },
  TRANS_ORANGE: {
    hex: '#FA7A14',
    emitHex: '#FF6A00',
    opacity: 0.82,
    roughness: 0.06,
  },
  TRANS_YELLOW: {
    hex: '#F9DA24',
    emitHex: '#FFD60A',
    opacity: 0.80,
    roughness: 0.06,
  },
  TRANS_PINK: {
    hex: '#F45C96',
    emitHex: '#FF3888',
    opacity: 0.82,
    roughness: 0.06,
  },
  TRANS_BLACK: {
    hex: '#28303A',
    emitHex: '#5A6D82',
    opacity: 0.74,
    roughness: 0.05,
  },
} as const satisfies Record<string, TransColorSpec>;

export type SolidBrickColor = keyof typeof SOLID_COLORS_HEX;
export type MetallicBrickColor = keyof typeof METALLIC_SPECS;
export type TransBrickColor = keyof typeof TRANS_SPECS;
export type BrickColorName = SolidBrickColor | MetallicBrickColor | TransBrickColor;

export const BRICK_COLORS: Record<BrickColorName, number> = {
  LIGHT_BLUISH_GRAY: 0xa0a5a9,
  DARK_BLUISH_GRAY: 0x6c6e68,
  WHITE: 0xf2f3f2,
  BLACK: 0x1b2128,
  DARK_RED: 0x720e0f,
  RED: 0xc91a09,
  TAN: 0xe4cd9e,
  DARK_TAN: 0x958a73,
  REDDISH_BROWN: 0x582a12,
  DARK_BROWN: 0x352100,
  DARK_BLUE: 0x0a3463,
  BLUE: 0x0055bf,
  SAND_BLUE: 0x6074a1,
  SAND_GREEN: 0x6e8b74,
  DARK_GREEN: 0x184632,
  LIGHT_NOUGAT: 0xf6d7b3,
  YELLOW: 0xf2cd37,
  ORANGE: 0xfe8a18,
  BRIGHT_GREEN: 0x237841,
  LIGHT_GRAY: 0x9ba19d,
  DARK_GRAY: 0x54595c,
  DARK_TURQUOISE: 0x008f9b,
  MEDIUM_AZURE: 0x36aebf,
  BRIGHT_LIGHT_ORANGE: 0xf8bb3d,
  DARK_ORANGE: 0xa95500,
  MAGENTA: 0x923978,
  GUNMETAL: 0x3e4042,
  FLAT_SILVER: 0x8d9196,
  CHROME_SILVER: 0xcfd4d8,
  TRANS_CLEAR: 0xe6f0fa,
  TRANS_LIGHT_BLUE: 0x62c2eb,
  TRANS_DARK_BLUE: 0x0b46c8,
  TRANS_RED: 0xdf1f26,
  TRANS_BRIGHT_GREEN: 0x35df58,
  TRANS_ORANGE: 0xfa7a14,
  TRANS_YELLOW: 0xf9da24,
  TRANS_PINK: 0xf45c96,
  TRANS_BLACK: 0x28303a,
};

export function isSolidColor(c: BrickColorName): c is SolidBrickColor {
  return c in SOLID_COLORS_HEX;
}

export function isMetallicColor(c: BrickColorName): c is MetallicBrickColor {
  return c in METALLIC_SPECS;
}

export function isTransColor(c: BrickColorName): c is TransBrickColor {
  return c in TRANS_SPECS;
}

export function getBrickHex(color: BrickColorName): number {
  return BRICK_COLORS[color];
}

export function getBrickHexString(color: BrickColorName): string {
  if (isSolidColor(color)) return SOLID_COLORS_HEX[color];
  if (isMetallicColor(color)) return METALLIC_SPECS[color].hex;
  return TRANS_SPECS[color].hex;
}

export function getTransEmitHex(color: TransBrickColor): string {
  return TRANS_SPECS[color].emitHex;
}
