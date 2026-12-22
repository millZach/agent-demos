// Bakes the sea of clouds near the island into raw float grids: density, sunlight and skylight in every cell.
// sea <out prefix> <x0> <y0> <z0> <nx> <ny> <nz> <cell> <rock map file> [<parent prefix x0 y0 z0 nx ny nz cell>]
#include "noise.h"
static f32 *R; static int rn = 400; static f32 r0 = -800, rs = 4;      // rock map: distance outside the main rock's rim, 4 m cells
static f32 rim(f32 x, f32 y) { f32 u = cl((x - r0) / rs, 0, rn - 1.001f), v = cl((y - r0) / rs, 0, rn - 1.001f); int i = u, j = v; u -= i; v -= j; const f32 *p = R + j * rn + i; return mixf(mixf(p[0], p[1], u), mixf(p[rn], p[rn + 1], u), v); }
f32 top_of(f32 x, f32 y) {      // large shapes of the surface, before puffs
  f32 q = hypotf(x, y), h = -212 + 24 * fbm(x / 1100, y / 1100, .3f, 3, 11) + 14 * fbm(x / 330, y / 330, .7f, 2, 17);
  f32 heads = ss(.10f, .60f, fbm(x / 800 + 3, y / 800, 2.2f, 3, 23)); h += 105 * heads * ss(480, 1300, q); h += 60 * ss(.25f, .6f, fbm(x / 420, y / 420 + 9, 5.1f, 2, 27)) * ss(520, 900, q);      // heaped banks further out
  f32 e = rim(x, y); h += 24 * ss(110, 0, e) * (.5f + .9f * fbm(x / 90, y / 90, 4, 2, 31)); return h; }
// 0..1 density; *deep is set where no ray ever gets to, so those cells need not be stored
f32 dens(f32 x, f32 y, f32 z, f32 cell, int *deep) {
  f32 h = top_of(x, y), s = h - z; *deep = 0; if (s < -130) return 0;
  f32 wx = 26 * perlin(x / 170, y / 170, z / 170, 41), wy = 26 * perlin(x / 170, y / 170, z / 170, 42), wz = 14 * perlin(x / 150, y / 150, z / 150, 43); f32 a = x + wx, b = y + wy, c = z + wz;
  s += 72 * (puff(a / 215, b / 215, c / 185, 51) - .35f); if (s < -62) return 0;
  s += 37 * (puff(a / 92, b / 92, c / 80, 52) - .3f); s += 17 * (puff(a / 41, b / 41, c / 37, 53) - .3f); if (s < -16) return 0;
  s += 8 * (puff(x / 18, y / 18, z / 17, 54) - .3f); if (cell < 5) s += 3.2f * (puff(x / 8, y / 8, z / 8, 55) - .3f);
  f32 soft = 4 + 9 * ss(-.1f, .5f, perlin(x / 120, y / 120, z / 90, 61)); f32 w = fbm(x / 30, y / 30, z / 18, 3, 62); *deep = s > 34 + cell; return ss(0, soft, s + 3.0f * w); }
static f32 BX0 = -1250, BX1 = 700, BY0 = -700, BY1 = 1250;
static f32 inner(f32 x, f32 y) { f32 m = fminf(fminf(x - BX0, BX1 - x), fminf(y - BY0, BY1 - y)); return ss(5, 50, m); }      // share of the fine grid; the coarse one holds the rest. Narrow, because rays pay dearly where two volumes overlap
static f32 wisp(f32 x, f32 y, f32 z) {      // broken veils curling round the hanging rock
  f32 e = rim(x, y); if (e > 130 || e < -190) return 0; f32 up = ss(-215, -165, z) * ss(-46, -120, z + 34 * perlin(x / 140, y / 140, 3, 70)); if (up <= 0) return 0;
  f32 an = atan2f(y * 1.3f, x) * 300, wx = perlin(x / 60, y / 60, z / 45, 73), k = fbm(an / 95 + z / 130 + .5f * wx, e / 48 + .4f * wx, z / 24 + .5f * wx, 5, 71), m = ss(-.05f, .45f, fbm(an / 210, 7, z / 110, 2, 72) + .12f); f32 rock = -150 * ss(0, -190, e), near = ss(105, 15, e + 34 * k + fmaxf(0, rock - z) * .2f); return .30f * near * up * m * ss(.0f, .60f, k); }
static int LOOSE = 0;      // seed of a free-floating shred of cloud, when that is what we bake
static f32 shred(f32 x, f32 y, f32 z) {
  f32 s = LOOSE * 31.7f, w = perlin(x / 50 + s, y / 50, z / 40, 81), a = x + 14 * w, b = y + 12 * perlin(x / 44, y / 44 + s, z / 36, 82), c = z + 5 * w; f32 q = sqrtf(a * a / (112 * 112) + b * b / (46 * 46) + (c + 3) * (c + 3) / (15.f * 15.f));
  f32 body = 1 - q + .55f * fbm(a / 60 + s, b / 34, c / 20, 5, 83) + .28f * (puff(a / 30 + s, b / 26, c / 18, 84) - .35f); return .26f * ss(.05f, .95f, body) * (.55f + .45f * ss(-.2f, .5f, fbm(x / 26 + s, y / 22, z / 10, 4, 85))); }
static void wr(const char *p, const char *s, const f32 *a, size_t n) { char b[512]; snprintf(b, 512, "%s_%s.raw", p, s); FILE *f = fopen(b, "wb"); fwrite(a, 4, n, f); fclose(f); }
int main(int c, char **v) {
  if (v[9][0] == '=') { LOOSE = atoi(v[9] + 1); BX0 = BY0 = -1e6f; BX1 = BY1 = 1e6f; }
  const char *out = v[1]; f32 X = atof(v[2]), Y = atof(v[3]), Z = atof(v[4]); int nx = atoi(v[5]), ny = atoi(v[6]), nz = atoi(v[7]); f32 h = atof(v[8]); FILE *f = fopen(LOOSE ? "/dev/zero" : v[9], "rb"); R = malloc(rn * rn * 4); if (fread(R, 4, rn * rn, f) != (size_t)rn * rn) return 2; fclose(f);
  size_t N = (size_t)nx * ny * nz; f32 *D = malloc(N * 4), *T = malloc(N * 4), *S = malloc(N * 4), *A = calloc(N, 4); uint8_t *K = calloc(N, 1); int fine = h < 5; double t0 = omp_get_wtime();
#define I(i, j, k) ((size_t)(i) * ny * nz + (size_t)(j) * nz + (k))
#pragma omp parallel for collapse(2) schedule(dynamic, 64)
  for (int i = 0; i < nx; i++) for (int j = 0; j < ny; j++) for (int k = 0; k < nz; k++) { f32 x = X + i * h, y = Y + j * h, z = Z + k * h, d; int dp = 0; d = LOOSE ? shred(x, y, z) : dens(x, y, z, h, &dp); K[I(i, j, k)] = dp; if (d < 1 && fine && !LOOSE) d = d + (1 - d) * wisp(x, y, z); D[I(i, j, k)] = d; }
  printf("density %.1fs\n", omp_get_wtime() - t0);
  const f32 sig = .11f, sx = -.9069f, sy = -.3664f, sz = .2079f; f32 ds = h / -sx, oy = sy * ds / h, oz = sz * ds / h;      // sun sweep, from the sunny side
  f32 *P = 0; f32 px, py, pz, ph; int pn[3]; if (c > 10) { char b[512]; snprintf(b, 512, "%s_tau.raw", v[10]); px = atof(v[11]); py = atof(v[12]); pz = atof(v[13]); pn[0] = atoi(v[14]); pn[1] = atoi(v[15]); pn[2] = atoi(v[16]); ph = atof(v[17]); size_t n = (size_t)pn[0] * pn[1] * pn[2]; P = malloc(n * 4); f = fopen(b, "rb"); if (fread(P, 4, n, f) != n) return 3; fclose(f); }
#define PT(i, j, k) P[((size_t)cl(i, 0, pn[0] - 1) * pn[1] + (size_t)cl(j, 0, pn[1] - 1)) * pn[2] + (size_t)cl(k, 0, pn[2] - 1)]
  for (int i = 0; i < nx; i++)
#pragma omp parallel for schedule(static)
    for (int j = 0; j < ny; j++) for (int k = 0; k < nz; k++) { f32 fj = j + oy, fk = k + oz, t = 0; int a = floorf(fj), b = floorf(fk); f32 u = fj - a, w = fk - b;
      if (i > 0 && a >= 0) { size_t q = I(i - 1, a, b); f32 t00 = T[q], t01 = b + 1 < nz ? T[q + 1] : 0, t10 = a + 1 < ny ? T[q + nz] : t00, t11 = a + 1 < ny && b + 1 < nz ? T[q + nz + 1] : 0; t = mixf(mixf(t00, t01, w), mixf(t10, t11, w), u); }
      else if (P) t = PT((X + (i - 1) * h - px) / ph + .5f, (Y + fj * h - py) / ph + .5f, (Z + fk * h - pz) / ph + .5f);
      T[I(i, j, k)] = t + sig * ds * D[I(i, j, k)]; }
#pragma omp parallel for
  for (size_t q = 0; q < N; q++) { f32 t = T[q]; S[q] = (expf(-t) + .42f * expf(-.40f * t) + .18f * expf(-.16f * t) + .06f * expf(-.05f * t)) / 1.66f; }
  wr(out, "tau", T, N); f32 *B = malloc((size_t)nx * ny * 4), *E = malloc((size_t)nx * ny * 4); f32 wsum = 0;      // skylight: straight up and two rings of slanted directions
  for (int d = 0; d < 13; d++) { f32 el = d == 0 ? 90 : d < 7 ? 52 : 24, az = d < 7 ? d * 60 : d * 60 + 30, w = d == 0 ? 1.0f : d < 7 ? .8f : .45f; el *= .0174533f; az *= .0174533f; f32 L = h / sinf(el), oxx = cosf(el) * cosf(az) * L / h, oyy = cosf(el) * sinf(az) * L / h; wsum += w; memset(B, 0, (size_t)nx * ny * 4);
    for (int k = nz - 1; k >= 0; k--) {
#pragma omp parallel for schedule(static)
      for (int i = 0; i < nx; i++) for (int j = 0; j < ny; j++) { f32 fi = cl(i + oxx, 0, nx - 1.001f), fj = cl(j + oyy, 0, ny - 1.001f); int a = fi, b = fj; f32 u = fi - a, q = fj - b; const f32 *p = B + (size_t)a * ny + b; f32 t = mixf(mixf(p[0], p[1], q), mixf(p[ny], p[ny + 1], q), u) + sig * L * D[I(i, j, k)]; E[(size_t)i * ny + j] = t; A[I(i, j, k)] += w * (.5f * expf(-.45f * t) + .5f * expf(-.10f * t)); }
      f32 *x = B; B = E; E = x; } }
#pragma omp parallel for
  for (size_t q = 0; q < N; q++) A[q] /= wsum;
#pragma omp parallel for
  for (int i = 0; i < nx; i++) for (int j = 0; j < ny; j++) { f32 w = inner(X + i * h, Y + j * h); if (!fine) w = 1 - w; for (int k = 0; k < nz; k++) { size_t q = I(i, j, k); D[q] = K[q] ? 0 : D[q] * w; } }
  wr(out, "d", D, N); wr(out, "s", S, N); wr(out, "a", A, N); size_t on = 0; for (size_t q = 0; q < N; q++) on += D[q] > .004f; printf("done %.1fs, %.1f of %.1f M cells hold cloud\n", omp_get_wtime() - t0, on / 1e6, N / 1e6); return 0; }
