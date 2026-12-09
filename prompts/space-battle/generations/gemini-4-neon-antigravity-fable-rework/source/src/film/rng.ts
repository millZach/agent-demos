/**
 * Seeded randomness for the film. Every scene owns one stream, so a scene renders the same
 * pixels every time it is rendered, no matter which scenes ran before it.
 */
export class Rng {
  private state: number;

  constructor(seed: number) {
    this.state = seed >>> 0 || 0x9e3779b9;
  }

  /** Uniform in [0, 1). */
  next(): number {
    let t = (this.state += 0x6d2b79f5);
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }

  range(min: number, max: number): number {
    return min + (max - min) * this.next();
  }

  /** Uniform in [-1, 1). */
  signed(): number {
    return this.next() * 2 - 1;
  }

  int(maxExclusive: number): number {
    return Math.floor(this.next() * maxExclusive);
  }

  pick<T>(items: readonly T[]): T {
    return items[this.int(items.length)];
  }

  /** Uniform direction on the unit sphere, written into `out` as [x, y, z]. */
  unitVector(out: { x: number; y: number; z: number }): void {
    const u = this.next() * 2 - 1;
    const a = this.next() * Math.PI * 2;
    const r = Math.sqrt(Math.max(0, 1 - u * u));
    out.x = r * Math.cos(a);
    out.y = u;
    out.z = r * Math.sin(a);
  }

  fork(salt: number): Rng {
    return new Rng((this.state ^ Math.imul(salt + 1, 0x85ebca6b)) >>> 0);
  }
}

let installed = false;
const nativeRandom = Math.random;

/**
 * Routes Math.random through a seeded stream. Shared game code (model builders, materials) calls
 * Math.random, and the film must not depend on wall-clock entropy anywhere.
 */
export function installSeededMathRandom(seed: number): void {
  const rng = new Rng(seed);
  Math.random = () => rng.next();
  installed = true;
}

export function restoreMathRandom(): void {
  if (installed) Math.random = nativeRandom;
  installed = false;
}
