// Into the Ink: a small path tracer for a stack of thick wet sheets of ink, each with a hole whose outline is pure maths.
// z points down into the well, the camera sits at the origin and looks along +z. Units: 1 = the usual radius of the well.
#define NP 52
#define PI 3.14159265358979f
typedef unsigned int u32;
#define FN __device__ inline
FN float3 V(float x, float y, float z) { float3 r; r.x = x; r.y = y; r.z = z; return r; }
FN float3 operator+(float3 a, float3 b) { return V(a.x + b.x, a.y + b.y, a.z + b.z); }
FN float3 operator-(float3 a, float3 b) { return V(a.x - b.x, a.y - b.y, a.z - b.z); }
FN float3 operator*(float3 a, float3 b) { return V(a.x * b.x, a.y * b.y, a.z * b.z); }
FN float3 operator*(float3 a, float b) { return V(a.x * b, a.y * b, a.z * b); }
FN float dot(float3 a, float3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
FN float3 cross(float3 a, float3 b) { return V(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
FN float3 norm(float3 a) { return a * (1.f / sqrtf(dot(a, a) + 1e-20f)); }
FN float3 mix3(float3 a, float3 b, float t) { return a * (1.f - t) + b * t; }
FN float lum(float3 a) { return .2126f * a.x + .7152f * a.y + .0722f * a.z; }
FN float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
FN float sstep(float a, float b, float x) { x = clampf((x - a) / (b - a), 0.f, 1.f); return x * x * (3.f - 2.f * x); }
__constant__ float al[11] = {.9438743127f, .8908987181f, .8408964153f, .7937005260f, .7491535384f, .7071067812f, .6674199271f, .6299605249f, .5946035575f, .5612310242f, .5297315472f};
FN int imin(int a, int b) { return a < b ? a : b; }
FN int imax(int a, int b) { return a > b ? a : b; }
struct Rng { u32 s; FN float f() { s = s * 747796405u + 2891336453u; u32 w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u; w = (w >> 22u) ^ w; return w * 2.3283064e-10f; } };
FN u32 hashu(u32 x) { x ^= x >> 16; x *= 0x7feb352du; x ^= x >> 15; x *= 0x846ca68bu; x ^= x >> 16; return x; }
FN float h2(int a, int b, int c) { return hashu((u32)a * 374761393u + (u32)b * 668265263u + (u32)c * 2246822519u) * 2.3283064e-10f; }
FN float vn2(float x, float y, int c) { float fx = floorf(x), fy = floorf(y); int a = (int)fx, b = (int)fy; float u = x - fx, v = y - fy; u = u * u * u * (u * (u * 6 - 15) + 10); v = v * v * v * (v * (v * 6 - 15) + 10);
  return (h2(a, b, c) * (1 - u) + h2(a + 1, b, c) * u) * (1 - v) + (h2(a, b + 1, c) * (1 - u) + h2(a + 1, b + 1, c) * u) * v; }
FN float fbm(float x, float y, int c) { return .5f * vn2(x, y, c) + .28f * vn2(x * 2.13f + 7.1f, y * 2.13f, c + 1) + .15f * vn2(x * 4.41f, y * 4.41f + 3.7f, c + 2) + .07f * vn2(x * 9.2f, y * 9.2f, c + 3); }
FN float ring1(float u, int n, int c) { u = u - floorf(u); float x = u * n, f = floorf(x); int a = (int)f; float w = x - f; w = w * w * (3 - 2 * w); return h2(a % n, 0, c) * (1 - w) + h2((a + 1) % n, 0, c) * w; }   // smooth noise around a circle

struct Ctx { float s, up; const float *G, *rip; int nr; };
// one layer = 52 numbers: 0 z 1 dz 2 h 3 R 4 dR 5 phi 6 dphi 7 pour 8 pour length 9 m drops 10 their distance from the middle 11 size 12 middle hole 13 how much they melt 14 star 15 its sharpness 16 almond 17 half width 18 half height 19 fibre 20 fibre count
// 21 rmin 22 rmax 23 colour 24 tone 25 gold 26 presence 27 seed 28 rough 29 slab margin 30 undulation 31 veins 32 iris gold 33 wobble 34 ripples 35 star tips 36 light 37 hairline 38 in how many steps the ring opens 39 scale 40 winding 41-42 47-50 sines and cosines 43 star rounding 44 every second hole bigger 45 age 46 time between steps 51 how far gold can run
FN float smin(float a, float b, float k) { float h = fmaxf(k - fabsf(a - b), 0.f) / k; return fminf(a, b) - h * h * k * .25f; }
FN float spring(float a) { a *= 13.3f; return a <= 0.f ? 0.f : 1.f - expf(-a * sqrtf(a)); }      // a hole springs open
FN float ringF(const float *l, float r, float b, float R) {      // a ring that is still opening, hole after hole: every hole counts, and one that no drop has reached yet stays shut
  int m = (int)(l[9] + .5f); float D = l[10] * R, k = l[13] * R + 1e-4f, Q = l[38], F = 1e3f, cu, su; sincosf(b, &su, &cu); float X = r * cu, Y = r * su;
  for (int i = 0; i < m; i++) { float a = l[45] - (i - Q * floorf(i / Q)) * l[46], s = l[11] * ((i & 1) ? 1.f - l[44] : 1.f + l[44]) * spring(a) - .35f * (1.f - sstep(0.f, .04f, a)), dx = X - D; F = smin(F, sqrtf(dx * dx + Y * Y) - s * R, k); float T = X * l[47] + Y * l[48]; Y = Y * l[47] - X * l[48]; X = T; }
  return F;
}
FN float holeF(const float *l, float x, float y, float s) {      // distance to the edge of the hole: below 0 in the hole, above 0 in the ink
  float R = l[3] + l[4] * s, r = sqrtf(x * x + y * y) + 1e-6f, e = l[16], Fp = 0.f, Fa = 0.f;
  if (e < .9999f) {
    float m = l[9], th = 0.f; if (l[19] > 0.f || l[33] != 0.f || m > .5f) th = atan2f(y, x);
    if (R < 2e-3f || m < .5f) Fp = r - R;      // no hole yet, or a plain circle
    else {      // m round holes on a ring that melt into each other and into one in the middle, or a star, or something in between; the whole thing can be wound up like a spiral
      float q = fminf(r / R, 2.2f), a = (th - (l[5] + l[6] * s) - l[40] * (q - 1.f)) * m * (.5f / PI), n = floorf(a + .5f), u = (a - n) * (2 * PI / m), cu, su; sincosf(fabsf(u), &su, &cu); float px = r * cu, py = r * su, w = l[14], Ff = 0.f, Fs = 0.f;
      if (w < .9999f) {
        float k = l[13] * R + 1e-4f;
        if (l[46] > 0.f && l[45] < l[38] * l[46] + .30f) Ff = ringF(l, r, a * (2 * PI / m), R);      // the ring opens in l[38] steps, evenly around
        else { float sa = l[11], sb = l[11]; if (l[44] != 0.f) { float al = ((int)n & 1) ? -l[44] : l[44]; sa *= 1 + al; sb *= 1 - al; } float D = l[10] * R, dx = px - D, ex = px - D * l[47], ey = py - D * l[48]; Ff = smin(sqrtf(dx * dx + py * py) - sa * R, sqrtf(ex * ex + ey * ey) - sb * R, k); }
        if (l[12] > 0.f) Ff = smin(Ff, r - l[12] * R, k);
      }
      if (w > 1e-4f) { float r0 = l[35] * R, sx = l[41] * px + l[42] * py - r0 * l[41], sy = l[42] * px - l[41] * py - r0 * l[42], h = clampf(-(sx * l[49] + sy * l[50]), 0.f, r0 * l[42] / l[50]); sx += l[49] * h; sy += l[50] * h; Fs = copysignf(sqrtf(sx * sx + sy * sy), sx) - l[43] * R; }
      Fp = w <= 1e-4f ? Ff : w >= .9999f ? Fs : Ff * (1 - w) + Fs * w; if (l[40] != 0.f) { float g = l[40] * q; Fp /= sqrtf(1.f + g * g); }
    }
    if (l[33] != 0.f && R > 0.f) Fp += l[33] * R * sinf(3 * th + l[27]);
    if (l[19] > 0.f) Fp -= R * l[19] * (ring1(th * (.5f / PI) + .5f, (int)l[20], (int)l[27]) * 1.4f + ring1(th * (.5f / PI) + .5f, (int)l[20] * 3, (int)l[27] + 9) * .6f - 1.f);
  }
  if (e > 1e-4f) {
    float w = l[17] * R, q = l[18] * R, Rv = (w * w + q * q) / (2 * q), dv = Rv - q, X = x, Y = y;
    float a = sqrtf(X * X + (Y - dv) * (Y - dv)) - Rv, b = sqrtf(X * X + (Y + dv) * (Y + dv)) - Rv; Fa = -smin(-a, -b, .10f * q);
  }
  return Fp * (1 - e) + Fa * e;
}
FN float swell(const Ctx &c, float x, float y) {      // the water: a slow breathing surface plus the rings of every drop that landed
  float z = 0.f; const float *G = c.G; float t = G[10] + c.s * G[11];
  z += .0022f * sinf(2.1f * x + 1.3f * y + 2 * PI * 5 * t / 30.f) + .0018f * sinf(-1.4f * x + 2.6f * y + 2 * PI * 7 * t / 30.f) + .0010f * sinf(4.6f * x - 3.7f * y + 2 * PI * 11 * t / 30.f);

  for (int i = 0; i < c.nr; i++) { const float *q = c.rip + 6 * i; float a = q[0] + c.s * G[11]; if (a <= 0) continue; float X = x - q[4], Y = y - q[5], r = sqrtf(X * X + Y * Y), u = r - q[1] * a, w = q[2] * (.5f + .6f * a); z += q[3] * expf(-a * 1.5f) * expf(-u * u / (w * w)) * cosf(u * (2 * PI / q[2])) / (1.f + 1.2f * r); }
  return z * G[12];
}
FN float thread(float x, float y) { float u = atan2f(y, x) * (.5f / PI) + .5f, r = sqrtf(x * x + y * y); return u + .010f * (ring1(u + r * .35f, 24, 31) - .5f) + .0035f * (ring1(u - r * .9f, 60, 32) - .5f); }      // the threads of the iris wander a little
FN float mid(const float *l, const Ctx &c, float x, float y, float F) {      // height of the middle of the sheet
  float z = l[0] + l[1] * c.s + l[7] * expf(-fmaxf(F, 0.f) / l[8]);
  if (l[30] != 0.f) z += l[30] * (vn2(x * 2.1f / l[39] + l[27], y * 2.1f / l[39], 5) - .5f);
  if (l[19] > 0.f) { float u = thread(x, y); z -= .024f * (ring1(u, 96, 21) - .5f) + .013f * (ring1(u, 290, 22) - .5f); }
  if (l[34] > 0.f) z += l[34] * swell(c, x, y);
  return z;
}
FN float sheetD(const float *l, const Ctx &c, float3 p, float &F) { F = holeF(l, p.x, p.y, c.s); float dz = p.z - mid(l, c, p.x, p.y, F), h = l[2], g = fmaxf(h - F, 0.f); return sqrtf(g * g + dz * dz) - h; }
FN bool hitLayer(const float *l, const Ctx &c, float3 o, float3 d, float tmin, float tmax, float &th) {
  float h = l[2], H = l[7], z0 = l[0] + l[1] * c.s, za = z0 + fminf(H, 0.f) - h - l[29], zb = z0 + fmaxf(H, 0.f) + h + l[29], inv = 1.f / d.z, ta = (za - o.z) * inv, tb = (zb - o.z) * inv, t0 = fmaxf(fminf(ta, tb), tmin), t1 = fminf(fmaxf(ta, tb), tmax);
  if (t0 >= t1) return false;
  float x0 = o.x + d.x * t0, y0 = o.y + d.y * t0, x1 = o.x + d.x * t1, y1 = o.y + d.y * t1, ra = x0 * x0 + y0 * y0, rb = x1 * x1 + y1 * y1, rmin = l[21], rmax = l[22];
  if (rmin > 0 && fmaxf(ra, rb) < rmin * rmin) return false;
  float dd = d.x * d.x + d.y * d.y, tc = clampf(-(o.x * d.x + o.y * d.y) / (dd + 1e-9f), t0, t1), xc = o.x + d.x * tc, yc = o.y + d.y * tc;
  if (xc * xc + yc * yc > rmax * rmax) {      // far from the hole: a plain sheet
    float t = ((d.z > 0 ? z0 - h : z0 + h) - o.z) * inv;
    if (l[34] > 0.f || l[30] != 0.f) for (int i = 0; i < 2; i++) { float x = o.x + d.x * t, y = o.y + d.y * t; float zz = mid(l, c, x, y, 1e3f) + (d.z > 0 ? -h : h); t = (zz - o.z) * inv; }
    if (t > tmin && t < tmax) { th = t; return true; } return false;
  }
  float k = .92f / sqrtf(1.f + (H / l[8]) * (H / l[8])), t = t0, F, D = 0;
  for (int i = 0; i < 64; i++) { float eps = 1.2e-4f * (1.f + t); D = sheetD(l, c, o + d * t, F); if (D < eps) { th = t; return true; } t += fmaxf(D * k, eps); if (t > t1) return false; }
  if (D < 2e-3f) { th = t; return true; } return false;
}
FN float3 sheetN(const float *l, const Ctx &c, float3 p) { float e = 6e-4f * (1.f + .3f * fabsf(p.z)), F; float a = sheetD(l, c, p + V(e, -e, -e), F), b = sheetD(l, c, p + V(-e, -e, e), F), g = sheetD(l, c, p + V(-e, e, -e), F), q = sheetD(l, c, p + V(e, e, e), F); return norm(V(a - b - g + q, -a - b + g + q, -a + b - g + q)); }

// ---------- light: soft boxes far above, tied to the camera. E: 0-2 zenith, 3-5 horizon, 6 number, then 16 each: centre, right, up, half sizes, colour, softness, pad
FN float3 envL(const float *E, float3 d) {
  float up = -d.z; if (up <= 0) return V(E[3], E[4], E[5]) * .25f; float u = up * up; float3 c = V(E[3] + (E[0] - E[3]) * u, E[4] + (E[1] - E[4]) * u, E[5] + (E[2] - E[5]) * u); int n = (int)E[6];
  for (int i = 0; i < n; i++) { const float *b = E + 8 + 16 * i; float w = d.x * b[0] + d.y * b[1] + d.z * b[2]; if (w < .02f) continue; float p = (d.x * b[3] + d.y * b[4] + d.z * b[5]) / (w * b[9]), q = (d.x * b[6] + d.y * b[7] + d.z * b[8]) / (w * b[10]), sf = b[14]; float k = (1 - sstep(1 - sf, 1 + sf, fabsf(p))) * (1 - sstep(1 - sf, 1 + sf, fabsf(q))); if (k > 0) c = c + V(b[11], b[12], b[13]) * (k * (1.f - .25f * (p * p + q * q) * .5f)); }
  return c;
}
#define EU 256
#define EV 128
FN float3 envDir(float u, float v) { float up = v, r = sqrtf(fmaxf(0.f, 1 - v * v)), a, b; sincosf(2 * PI * u, &b, &a); return V(r * a, r * b, -up); }
extern "C" __global__ void envtable(float *out, const float *E) { int i = blockIdx.x * blockDim.x + threadIdx.x; if (i >= EU * EV) return; int a = i % EU, b = i / EU; float s = 0; for (int j = 0; j < 4; j++) for (int k = 0; k < 4; k++) s += lum(envL(E, envDir((a + (j + .5f) / 4) / EU, (b + (k + .5f) / 4) / EV))); out[i] = s / 16 + 1e-3f; }
FN float3 envPick(const float *cdf, Rng &g, float u0, float u1, float &pdf) { int lo = 0, hi = EU * EV - 1; while (lo < hi) { int m = (lo + hi) >> 1; if (cdf[m] < u0) lo = m + 1; else hi = m; } float p = cdf[lo] - (lo ? cdf[lo - 1] : 0.f), w = p > 0 ? (u0 - (lo ? cdf[lo - 1] : 0.f)) / p : .5f; pdf = p * EU * EV / (2 * PI); return envDir((lo % EU + clampf(w, 0.f, .9999f)) / EU, (lo / EU + u1) / EV); }
FN float envPdf(const float *cdf, float3 d) { if (d.z >= 0) return 0.f; float u = atan2f(d.y, d.x) * (.5f / PI); u -= floorf(u); int a = imin((int)(u * EU), EU - 1), b = imin((int)(-d.z * EV), EV - 1), i = b * EU + a; return (cdf[i] - (i ? cdf[i - 1] : 0.f)) * EU * EV / (2 * PI); }

// ---------- surfaces: wet paint (colour under a clear coat) or gold
struct Mat { float3 c; float a; bool metal; float f0; };
FN float3 pal(int i) { switch (i) { case 0: return V(.0022f, .0085f, .0115f); case 1: return V(.98f, .66f, .27f); case 2: return V(.84f, .77f, .62f); case 3: return V(.60f, .040f, .016f); case 4: return V(.008f, .150f, .165f); default: return V(.02f, .02f, .02f); } }
FN Mat matOf(const float *l, float3 p, float F, const Ctx &c, Rng &g) {
  Mat m; int col = (int)l[23], sd = (int)l[27] * 17; float sc = 1.f / l[39], n1 = fbm(p.x * 1.9f * sc + l[27] * 3.1f, p.y * 1.9f * sc, sd), st = vn2(F * 30.f * sc + 5.f * n1, l[27] * 1.7f + n1 * 2.f, sd + 40), fine = vn2(F * 95.f * sc + 9.f * n1, n1 * 3.f, sd + 50), v = l[31];
  float gold = l[25]; m.metal = col == 1; m.c = pal(col) * l[24]; m.f0 = .042f; m.a = l[28];
  if (!m.metal) { float k = 1.f + v * (.55f * (st - .5f) + .30f * (fine - .5f) + .5f * (n1 - .5f)); m.c = m.c * fmaxf(k, .1f); }
  if (l[19] > 0.f && col != 0) { float u = thread(p.x, p.y), a = ring1(u, 96, 21), b = ring1(u, 290, 22), e = ring1(u, 40, 23); m.c = m.c * (.16f + 1.5f * a * a + .9f * b * b); float gs = l[32] + (l[32] > 0.f ? .42f * expf(-F * F / .0196f) : 0.f); if (!m.metal && g.f() < clampf((e * .35f + b * .65f - 1.f + gs) * 5.f, 0.f, 1.f)) m.metal = true; }
  float hw = l[37]; if (hw > 0 && !m.metal) { float q = fabsf(F - (.060f + .030f * (n1 - .5f)) * l[39] * 1.6f); if (q < hw) m.metal = true; }
  if (!m.metal && gold > .03f && F < (gold * 1.15f - .03f) * l[51] * (1.f + .5f * (n1 - .5f))) m.metal = true;      // the gold wave: gold runs out from the edge of the hole and draws back again
  if (m.metal) { float leaf = fbm(p.x * 11 * sc, p.y * 11 * sc, sd + 70); m.c = pal(1) * (.86f + .28f * leaf); m.a = clampf(.045f + .10f * leaf * leaf + .05f * fine, .03f, .4f); if (col == 1) m.c = m.c * l[24]; }
  return m;
}
FN float3 toW(float3 n, float3 v) { float s = n.z >= 0 ? 1.f : -1.f, a = -1.f / (s + n.z), b = n.x * n.y * a; float3 t = V(1 + s * n.x * n.x * a, s * b, -s * n.x), k = V(b, s + n.y * n.y * a, -n.y); return t * v.x + k * v.y + n * v.z; }
FN float3 toL(float3 n, float3 w) { float s = n.z >= 0 ? 1.f : -1.f, a = -1.f / (s + n.z), b = n.x * n.y * a; float3 t = V(1 + s * n.x * n.x * a, s * b, -s * n.x), k = V(b, s + n.y * n.y * a, -n.y); return V(dot(w, t), dot(w, k), dot(w, n)); }
FN float schl(float f0, float c) { float x = 1 - clampf(c, 0.f, 1.f), x2 = x * x; return f0 + (1 - f0) * x2 * x2 * x; }
FN float ggxD(float a, float c) { float a2 = a * a, q = c * c * (a2 - 1) + 1; return a2 / (PI * q * q); }
FN float lam(float a, float c) { float c2 = c * c; return .5f * (sqrtf(1 + a * a * (1 - c2) / fmaxf(c2, 1e-8f)) - 1); }
FN float specP(const Mat &m, float no) { if (m.metal) return 1.f; float f = schl(m.f0, no); return clampf(f / (f + (1 - f) * lum(m.c) + 1e-4f), .12f, .9f); }
FN float3 bsdf(const Mat &m, float3 o, float3 i, float &pdf) {      // times the cosine
  pdf = 0; if (o.z <= 0 || i.z <= 0) return V(0, 0, 0); float3 h = norm(o + i); float a = m.a, D = ggxD(a, h.z), lo = lam(a, o.z), li = lam(a, i.z), oh = fmaxf(dot(o, h), 1e-5f), ps = specP(m, o.z), sp = D / ((1 + lo + li) * 4 * o.z);
  pdf = ps * D * fmaxf(oh, 0.f) / ((1 + lo) * o.z) / (4 * oh);
  if (m.metal) { float x = 1 - oh, x5 = x * x; x5 = x5 * x5 * x; return (m.c * (1 - x5) + V(1, 1, 1) * x5) * sp; }
  float f = schl(m.f0, oh); pdf += (1 - ps) * i.z / PI; return V(f, f, f) * sp + m.c * ((1 - schl(m.f0, o.z)) * (1 - schl(m.f0, i.z)) * 1.04f * i.z / PI);
}
FN float3 pick(const Mat &m, float3 o, float u0, float u1, float u2) {
  if (u2 >= specP(m, o.z)) { float r = sqrtf(u0), a, b; sincosf(2 * PI * u1, &b, &a); return V(r * a, r * b, sqrtf(fmaxf(0.f, 1 - u0))); }
  float al = m.a; float3 vh = norm(V(al * o.x, al * o.y, o.z)); float l2 = vh.x * vh.x + vh.y * vh.y; float3 T1 = l2 > 0 ? V(-vh.y, vh.x, 0) * (1 / sqrtf(l2)) : V(1, 0, 0), T2 = cross(vh, T1); float r = sqrtf(u0), a, b; sincosf(2 * PI * u1, &b, &a); float t1 = r * a, t2 = r * b, s = .5f * (1 + vh.z); t2 = (1 - s) * sqrtf(fmaxf(0.f, 1 - t1 * t1)) + s * t2;
  float3 nh = T1 * t1 + T2 * t2 + vh * sqrtf(fmaxf(0.f, 1 - t1 * t1 - t2 * t2)), h = norm(V(al * nh.x, al * nh.y, fmaxf(1e-6f, nh.z))); return h * (2 * dot(o, h)) - o;
}
// ---------- everything a ray can meet. Drops: 10 numbers each: centre, movement, radius, stretch, colour, depth fade
struct Hit { float t; int id; };
FN bool hitDrop(const float *q, float s, float3 o, float3 d, float &t) { float3 c = V(q[0] + q[3] * s, q[1] + q[4] * s, q[2] + q[5] * s), e = o - c, k = d; float st = 1.f / q[7]; e.z *= st; k.z *= st; float a = dot(k, k), b = dot(e, k), g = dot(e, e) - q[6] * q[6], D = b * b - a * g; if (D < 0) return false; D = sqrtf(D); float x = (-b - D) / a; if (x < 1e-4f) return false; if (x < t) { t = x; return true; } return false; }
FN bool trace(const float *L, int n, const float *dr, int nd, const Ctx &c, float3 o, float3 d, bool prim, int start, Hit &h) {
  h.t = 1e9f; h.id = -1; if (fabsf(d.z) < 1e-4f) d.z = d.z < 0 ? -1e-4f : 1e-4f; float t;
  for (int i = 0; i < nd; i++) { t = h.t; if (hitDrop(dr + 10 * i, c.s, o, d, t)) { h.t = t; h.id = -2 - i; } }
  if (d.z > 0) { for (int i = start; i < n; i++) { const float *l = L + i * NP; float z0 = l[0] + l[1] * c.s, za = z0 + fminf(l[7], 0.f) - l[2] - l[29]; if (o.z + d.z * h.t < za) break; if (z0 + fmaxf(l[7], 0.f) + l[2] + l[29] < o.z) continue; if (!prim && l[26] < c.up) continue; if (hitLayer(l, c, o, d, prim ? 2e-3f : 0.f, h.t, t)) { h.t = t; h.id = i; } } }
  else { float far = c.G[6]; for (int i = start; i >= 0; i--) { const float *l = L + i * NP; float z0 = l[0] + l[1] * c.s, zb = z0 + fmaxf(l[7], 0.f) + l[2] + l[29]; if (o.z + d.z * h.t > zb) break; if (o.z - zb > far) break; if (z0 + fminf(l[7], 0.f) - l[2] - l[29] > o.z) continue; if (l[26] < c.up) continue; if (hitLayer(l, c, o, d, 0.f, h.t, t)) { h.t = t; h.id = i; } } }
  return h.id != -1;
}
// G: 0 focal length in pixels 1 lens radius 2 focus 3 fade length 4 fade power 5 light gain with depth 6 how far up a ray looks 7 brightness 8-9 centre shift 10 time 11 shutter 12 water strength 13-15 colour of the deep
extern "C" __global__ void render(float *out, const float *L, int n, int n0, const float *G, const float *dr, int nd, const float *rip, int nr, const float *E, const float *cdf, int W, int H, int spp, int first, u32 seed, float scale) {
  int px = blockIdx.x * blockDim.x + threadIdx.x, py = blockIdx.y * blockDim.y + threadIdx.y; if (px >= W || py >= H) return; int ip = py * W + px; u32 h0 = hashu(ip * 7919u + hashu(seed)); Rng g; g.s = h0; float off[11]; for (int i = 0; i < 11; i++) off[i] = g.f();

  float3 S = V(0, 0, 0), A = V(0, 0, 0), N = V(0, 0, 0);
  for (int k = 0; k < spp; k++) {
    int j = first + k; float q[11]; for (int i = 0; i < 11; i++) { float x = off[i] + j * al[i]; q[i] = x - floorf(x); } g.s = hashu(h0 + j * 9781u);
    Ctx c; c.G = G; c.rip = rip; c.nr = nr; c.s = q[2] - .5f; c.up = g.f();
    float tx = q[0] < .5f ? sqrtf(2 * q[0]) - 1 : 1 - sqrtf(2 - 2 * q[0]), ty = q[1] < .5f ? sqrtf(2 * q[1]) - 1 : 1 - sqrtf(2 - 2 * q[1]);
    float3 d = V((px + .5f + tx - W * .5f) * scale / G[0] + G[8], -(py + .5f + ty - H * .5f) * scale / G[0] + G[9], 1.f), o = V(0, 0, 0);
    if (G[1] > 0) { float r = G[1] * sqrtf(q[3]), a, b; sincosf(2 * PI * q[4], &b, &a); float3 f = d * G[2]; o = V(r * a, r * b, 0); d = f - o; } d = norm(d);
    float3 thr = V(1, 1, 1), Lo = V(0, 0, 0); float pb = 0; int start = n0; bool prim = true;
    for (int b = 0; b < 5; b++) {
      Hit h; if (!trace(L, n, dr, nd, c, o, d, prim, start, h)) { float w = 1.f; if (!prim) { float pe = envPdf(cdf, d); w = pb * pb / (pb * pb + pe * pe + 1e-12f); } float3 e = envL(E, d); Lo = Lo + thr * e * w; break; }
      if (b == 0 && G[18] > 0.f) { float3 cc = V(0, 0, G[16]), oc = o - cc; float bq = dot(d, oc), D = bq * bq - dot(oc, oc) + G[17] * G[17]; if (D > 0) { float td = -bq - sqrtf(D); if (td > 0 && td < h.t) { float3 nq = (oc + d * td) * (1.f / G[17]); float3 rr = d - nq * (2 * dot(nq, d)); float f = schl(.045f, -dot(nq, d)) * G[18]; Lo = Lo + envL(E, rr) * (f * (1.f - sstep(.74f, .92f, -rr.z))); thr = thr * (1 - f); } } }      // the wet front of the eye
      float3 p = o + d * h.t, nn; Mat m; float light = 1.f;
      if (h.id >= 0) { const float *l = L + h.id * NP; float F; sheetD(l, c, p, F); nn = sheetN(l, c, p); m = matOf(l, p, F, c, g); light = l[36]; start = d.z > 0 ? imin(h.id + 3, n - 1) : imax(h.id - 3, 0); }
      else { const float *e = dr + 10 * (-2 - h.id); float3 cc = V(e[0] + e[3] * c.s, e[1] + e[4] * c.s, e[2] + e[5] * c.s); nn = p - cc; nn.z /= e[7] * e[7]; nn = norm(nn); m.c = pal((int)e[8]); m.metal = (int)e[8] == 1; m.a = m.metal ? .035f : .03f; m.f0 = .045f; light = e[9]; start = 0; for (int i = 0; i < n; i++) if (L[i * NP] < p.z + .3f) start = i; }
      if (dot(nn, d) > 0) nn = nn - d * (1.02f * dot(nn, d)), nn = norm(nn);
      if (b == 0) { float f = expf(-powf(fmaxf(p.z, 0.f) / G[3], G[4])) * light * (1.f + G[5] * p.z); thr = thr * f; Lo = Lo + V(G[13], G[14], G[15]) * (1 - fminf(f, 1.f)); A = A + m.c * fminf(1.f, f) + V(.02f, .02f, .02f); N = N + nn; }
      float3 wo = toL(nn, d * -1.f); if (wo.z < 1e-3f) wo.z = 1e-3f; float3 po = p + nn * (4e-4f * (1.f + .3f * p.z)); int up = imin(h.id >= 0 ? h.id + 3 : start, n - 1);
      { float pe, pd, u0 = b == 0 ? q[5] : g.f(), u1 = b == 0 ? q[6] : g.f(); float3 e = envPick(cdf, g, u0, u1, pe), wi = toL(nn, e); if (wi.z > 0 && pe > 0) { float3 f = bsdf(m, wo, wi, pd); if (lum(f) > 1e-6f) { Hit s; if (!trace(L, n, dr, nd, c, po, e, false, up, s)) { float w = pe * pe / (pe * pe + pd * pd); float3 v = thr * f * envL(E, e) * (w / pe); float mx = b ? 6.f : 40.f, y = lum(v); if (y > mx) v = v * (mx / y); Lo = Lo + v; } } } }
      float u0 = b == 0 ? q[7] : g.f(), u1 = b == 0 ? q[8] : g.f(), u2 = b == 0 ? q[9] : g.f(); float3 wi = pick(m, wo, u0, u1, u2); float pd; float3 f = bsdf(m, wo, wi, pd); if (pd <= 1e-7f) break; thr = thr * f * (1.f / pd); pb = pd; d = norm(toW(nn, wi)); o = po; prim = false; start = d.z < 0 ? up : imax(h.id >= 0 ? h.id - 2 : 0, 0);
      float y = fmaxf(thr.x, fmaxf(thr.y, thr.z)); if (b >= 1) { float pr = fminf(.95f, y * 1.5f); if (g.f() > pr) break; thr = thr * (1 / pr); }
    }
    float y = lum(Lo); if (!(y < 1e6f)) continue; if (y > 30) Lo = Lo * (30 / y); S = S + Lo;
  }
  float *q = out + 9 * ip; q[0] += S.x; q[1] += S.y; q[2] += S.z; q[3] += A.x; q[4] += A.y; q[5] += A.z; q[6] += N.x; q[7] += N.y; q[8] += N.z;
}
