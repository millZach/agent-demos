// Seeded PRNG. Every piece of geometry draws from its own named stream, so the
// scene is identical on every load.
export function makeRng(seed) {
  let a = seed >>> 0;
  const next = () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  next.range = (lo, hi) => lo + (hi - lo) * next();
  next.sign = () => (next() < 0.5 ? -1 : 1);
  next.pick = (list) => list[Math.floor(next() * list.length) % list.length];
  next.unit = () => {
    const z = next() * 2 - 1;
    const p = next() * Math.PI * 2;
    const r = Math.sqrt(1 - z * z);
    return [r * Math.cos(p), r * Math.sin(p), z];
  };
  return next;
}
