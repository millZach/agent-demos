// Seeded random numbers. The world must be identical on every load, so never use Math.random().

function hashSeed(str) {
  let h = 1779033703 ^ str.length;
  for (let i = 0; i < str.length; i++) {
    h = Math.imul(h ^ str.charCodeAt(i), 3432918353);
    h = (h << 13) | (h >>> 19);
  }
  return () => {
    h = Math.imul(h ^ (h >>> 16), 2246822507);
    h = Math.imul(h ^ (h >>> 13), 3266489909);
    return (h ^= h >>> 16) >>> 0;
  };
}

/** makeRng('city:lots') returns r(); plus r.float(a,b), r.int(a,b), r.pick(list), r.chance(p), r.gauss(), r.sign(), r.fork(label). */
export function makeRng(seed = 'sakura') {
  const s = hashSeed(String(seed));
  let a = s(), b = s(), c = s(), d = s();
  const r = () => {
    a >>>= 0; b >>>= 0; c >>>= 0; d >>>= 0;
    let t = (a + b) | 0;
    a = b ^ (b >>> 9);
    b = (c + (c << 3)) | 0;
    c = (c << 21) | (c >>> 11);
    d = (d + 1) | 0;
    t = (t + d) | 0;
    c = (c + t) | 0;
    return (t >>> 0) / 4294967296;
  };
  for (let i = 0; i < 12; i++) r();
  r.float = (min = 0, max = 1) => min + (max - min) * r();
  r.int = (min, max) => Math.floor(min + (max - min + 1) * r());
  r.pick = (list) => list[Math.floor(r() * list.length)];
  r.chance = (p) => r() < p;
  r.sign = () => (r() < 0.5 ? -1 : 1);
  r.gauss = (mean = 0, sd = 1) => mean + sd * Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(2 * Math.PI * r());
  r.fork = (label) => makeRng(`${seed}:${label}`);
  return r;
}

/** Stateless hash of up to three numbers to [0,1). Useful for per-instance variation as a pure function. */
export function hash01(x, y = 0, z = 0) {
  const n = Math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453123;
  return n - Math.floor(n);
}
