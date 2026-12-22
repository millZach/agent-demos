// Seeded noise shared by the cloud bakes. Everything is a pure function of position.
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
typedef float f32;
static inline uint32_t hs(int x, int y, int z, uint32_t s) { uint32_t h = s * 0x9E3779B1u ^ (uint32_t)x * 0x85EBCA77u ^ (uint32_t)y * 0xC2B2AE3Du ^ (uint32_t)z * 0x27D4EB2Fu; h ^= h >> 15; h *= 0x2C1B3C6Du; h ^= h >> 12; h *= 0x297A2D39u; h ^= h >> 15; return h; }
static inline f32 u01(uint32_t h) { return (h >> 8) * (1.0f / 16777216.0f); }
static inline f32 ss(f32 a, f32 b, f32 x) { x = (x - a) / (b - a); x = x < 0 ? 0 : x > 1 ? 1 : x; return x * x * (3 - 2 * x); }
static inline f32 cl(f32 x, f32 a, f32 b) { return x < a ? a : x > b ? b : x; }
static inline f32 mixf(f32 a, f32 b, f32 t) { return a + (b - a) * t; }
static inline f32 grad(uint32_t h, f32 x, f32 y, f32 z) { switch (h & 15) { case 0: return x + y; case 1: return -x + y; case 2: return x - y; case 3: return -x - y; case 4: return x + z; case 5: return -x + z; case 6: return x - z; case 7: return -x - z; case 8: return y + z; case 9: return -y + z; case 10: return y - z; case 11: return -y - z; case 12: return x + y; case 13: return -y + z; case 14: return -x + y; default: return -y - z; } }
static f32 perlin(f32 x, f32 y, f32 z, uint32_t s) {      // about -1..1
  int i = (int)floorf(x), j = (int)floorf(y), k = (int)floorf(z); x -= i; y -= j; z -= k; f32 u = x * x * x * (x * (x * 6 - 15) + 10), v = y * y * y * (y * (y * 6 - 15) + 10), w = z * z * z * (z * (z * 6 - 15) + 10), c[8];
  for (int q = 0; q < 8; q++) c[q] = grad(hs(i + (q & 1), j + (q >> 1 & 1), k + (q >> 2), s), x - (q & 1), y - (q >> 1 & 1), z - (q >> 2));
  return mixf(mixf(mixf(c[0], c[1], u), mixf(c[2], c[3], u), v), mixf(mixf(c[4], c[5], u), mixf(c[6], c[7], u), v), w); }
static f32 fbm(f32 x, f32 y, f32 z, int o, uint32_t s) { f32 a = 1, t = 0, n = 0; for (int q = 0; q < o; q++) { t += a * perlin(x, y, z, s + q); n += a; a *= .5f; x = x * 2.03f + 7.1f; y = y * 2.03f - 3.7f; z = z * 2.03f + 1.9f; } return t / n * 1.4f; }
// round puff: 1 at the middle of the nearest cell point, falling as a paraboloid. Points of different size, so puffs are not all alike
static f32 puff(f32 x, f32 y, f32 z, uint32_t s) {
  int i = (int)floorf(x), j = (int)floorf(y), k = (int)floorf(z); f32 b = 0;
  for (int c = -1; c < 2; c++) for (int d = -1; d < 2; d++) for (int e = -1; e < 2; e++) { uint32_t h = hs(i + e, j + d, k + c, s), g = h * 2654435761u, q = g * 2654435761u + 77u, r = q * 2246822519u + 5u; f32 dx = i + e + u01(h) - x, dy = j + d + u01(g ^ g >> 13) - y, dz = k + c + u01(q ^ q >> 11) - z, w = .55f + .45f * u01(r ^ r >> 14), v = w - (dx * dx + dy * dy + dz * dz) / w; if (v > b) b = v; }
  return b; }
