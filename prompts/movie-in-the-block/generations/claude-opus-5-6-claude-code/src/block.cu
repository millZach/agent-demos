// A block of layered wax, blades that shave it, and the curls that come off. Path tracer.
// x right, y up, z towards the viewer. The front of the block is z = 0, it is 1 wide and 2*HB tall, and it is pushed towards us as fast as it is shaved off. Blades travel down along -y, tilted a little.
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
FN int imin(int a, int b) { return a < b ? a : b; }
FN int imax(int a, int b) { return a > b ? a : b; }
struct Rng { u32 s; FN float f() { s = s * 747796405u + 2891336453u; u32 w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u; w = (w >> 22u) ^ w; return w * 2.3283064e-10f; } };
FN u32 hashu(u32 x) { x ^= x >> 16; x *= 0x7feb352du; x ^= x >> 15; x *= 0x846ca68bu; x ^= x >> 16; return x; }
FN float h2(int a, int b, int c) { return hashu((u32)a * 374761393u + (u32)b * 668265263u + (u32)c * 2246822519u) * 2.3283064e-10f; }
FN float vn2(float x, float y, int c) { float fx = floorf(x), fy = floorf(y); int a = (int)fx, b = (int)fy; float u = x - fx, v = y - fy; u = u * u * u * (u * (u * 6 - 15) + 10); v = v * v * v * (v * (v * 6 - 15) + 10); return (h2(a, b, c) * (1 - u) + h2(a + 1, b, c) * u) * (1 - v) + (h2(a, b + 1, c) * (1 - u) + h2(a + 1, b + 1, c) * u) * v; }
FN float fbm(float x, float y, int c) { return .5f * vn2(x, y, c) + .28f * vn2(x * 2.13f + 7.1f, y * 2.13f, c + 1) + .15f * vn2(x * 4.41f, y * 4.41f + 3.7f, c + 2) + .07f * vn2(x * 9.2f, y * 9.2f, c + 3); }
__constant__ float al[11] = {.9438743127f, .8908987181f, .8408964153f, .7937005260f, .7491535384f, .7071067812f, .6674199271f, .6299605249f, .5946035575f, .5612310242f, .5297315472f};

// G: 0-2 camera 3-5 right 6-8 up 9-11 forward 12 focal length in pixels 13 lens radius 14 focus distance 15 shutter in seconds 16 speed of the blades 17 feed per second 18 sin 19 cos 20 tan of the tilt 21 half height 22 sin 23 cos of how steep the blade stands 24 blade width 25 blade thickness 26 bevel 27 moment in seconds 28 how fast the camera moves x 29 y 30 z 31 depth pixels per unit of depth
// blade, 16 numbers each: 0 height of the edge at x = 0 1 picture it leaves 2 picture it takes away 3 thickness of the curl 4 inner radius 5 how loosely it is wound 6 straight part before it bends 7 0 cutting, 1 falling 8-9 centre of a falling roll (down, out) 10-11 its speed 12 its turn 13 its turning speed 14 outer radius of a falling roll 15 seed
#define NB 16
struct Sc { const float *G, *B; int nb; const unsigned char *pic; int PW, PH; const unsigned char *side; int SD; float s; const float *E; int ne; };
struct Hit { float t; int id, k; float a, e; float3 n; };      // id: 0 nothing 1 front 2 left 3 right 4 top 5 bottom 6 blade 7 curl outside 8 curl inside 9 curl edge 10 lamp

FN float edgeY(const Sc &c, const float *b) { return b[0] - c.G[16] * c.s * c.G[15]; }
FN int lastBlade(const Sc &c, float x, float y, float &since) {      // which blade passed this place last, and how far away it is by now
  float ty = y - x * c.G[20], best = 1e9f; int k = -1; for (int i = 0; i < c.nb; i++) { float d = ty - edgeY(c, c.B + NB * i); if (d >= 0 && d < best) { best = d; k = i; } } since = best; return k;
}
FN float frontZ(const Sc &c, float x, float y) { float d; int k = lastBlade(c, x, y, d); return k < 0 ? 0.f : c.G[17] * d / c.G[16]; }

// ---- the curl of one blade: a straight piece up the blade, then a spiral. In its own frame: e along the edge, q away from the edge towards the uncut side, z out
FN float wob(const float *b, float a, float e) { return 1.f + .10f * (vn2(a * 9.f, e * 5.f + b[15] * 7.3f, 91) - .5f) + .035f * (vn2(a * 31.f, e * 14.f + b[15] * 3.1f, 92) - .5f); }
struct Roll { float qc, zc, Ro, ae, len, rot; bool ok; };
FN Roll rollAt(const Sc &c, const float *b, float e) {      // size of the roll at this place along the edge
  Roll r; float si = c.G[18], co = c.G[19], yc = edgeY(c, b), sk = c.G[22], ck = c.G[23]; r.len = (c.G[21] - yc - e * si) / co; float full = 2 * c.G[21] / co;
  if (b[7] > .5f) { r.len = full; r.Ro = b[14]; float w = c.s * c.G[15]; r.qc = b[8] + b[10] * w; r.zc = b[9] + b[11] * w; r.rot = b[12] + b[13] * w; r.ok = true; r.ae = full; return r; }
  r.rot = 0; float l = fminf(b[6], fmaxf(r.len, 0.f)); r.ok = r.len > .012f; r.Ro = sqrtf(b[4] * b[4] + fmaxf(r.len - l, 0.f) * b[5] / PI); r.ae = r.len; float lift = fmaxf(l, (r.Ro * (1 - ck) + b[3] * 1.3f) / sk); r.qc = -lift * ck + r.Ro * sk; r.zc = lift * sk + r.Ro * ck; return r;
}
FN float spiralR(const float *b, float Ro, float Ps) { return Ro - b[5] * Ps * (.5f / PI); }
FN float arcOf(const float *b, float l, float Ro, float Ps) { return l + Ro * Ps - b[5] * Ps * Ps * (.25f / PI); }
FN float endE(const Sc &c, const float *b, float a) { return .5f / c.G[19] + .0060f * (vn2(a * 7.f, b[15] * 5.1f, 93) - .5f); }      // the ribbon rolls up straight, like a carpet, with small unevenness at its ends
FN bool onChip(const Sc &c, const float *b, float e, float a) { return fabsf(e) <= endE(c, b, a); }
FN void hitRoll(const Sc &c, int k, float3 o, float3 d, float tmin, Hit &h) {      // o, d in the blade's frame (x = e, y = q, z)
  const float *b = c.B + NB * k; float sk = c.G[22], ck = c.G[23], th = b[3], l0 = b[6]; bool fall = b[7] > .5f; Roll r0 = rollAt(c, b, 0); if (!r0.ok) return;
  float Rb = r0.Ro * 1.12f + .012f, dq = d.y, dz = d.z, oq = o.y - r0.qc, oz = o.z - r0.zc, A = dq * dq + dz * dz; if (A < 1e-9f) return; float iA = 1.f / A, bb = (oq * dq + oz * dz) * iA, cc = (oq * oq + oz * oz - Rb * Rb) * iA, D = bb * bb - cc; if (D < 0) return; D = sqrtf(D); if (-bb + D < tmin || -bb - D > h.t) return;
  int M = imin((int)((r0.Ro - b[4]) / b[5]) + 1, 14);
  for (int m = 0; m < M; m++) for (int in = 0; in < 2; in++) {      // outside of every turn from near, inside of every turn from far
    float t = -1, e = o.x, Rr = r0.Ro - b[5] * (m + .5f), psi = 0, a = 0; bool ok = true; Roll r = r0; float w = 1, oq2 = 0, oz2 = 0;
    for (int it = 0; it < 4; it++) { oq2 = o.y - r.qc; oz2 = o.z - r.zc; float B_ = (oq2 * dq + oz2 * dz) * iA, C_ = (oq2 * oq2 + oz2 * oz2 - Rr * Rr) * iA, S = B_ * B_ - C_; if (S < 0) { ok = false; break; } S = sqrtf(S); t = in ? -B_ + S : -B_ - S; e = o.x + d.x * t; r = rollAt(c, b, clampf(e, -.75f, .75f)); if (!r.ok) { ok = false; break; }
      float q = o.y + dq * t - r.qc, z = o.z + dz * t - r.zc; psi = atan2f(-q * ck + z * sk, -(q * sk + z * ck)) + (fall ? r.rot : 0.f); psi -= 2 * PI * floorf(psi * (.5f / PI)); float Ps = psi + 2 * PI * m, l = fall ? 0.f : l0; a = arcOf(b, l, r.Ro, Ps); w = wob(b, a, e); Rr = spiralR(b, r.Ro, Ps) * (1 + (w - 1) * fminf(1.f, a * 12.f)) - (in ? th : 0.f); if (Rr < b[4] * .6f) { ok = false; break; } }
    if (!ok || t < tmin || t > h.t) continue; float ae = fall ? r.ae : r.len; if (a > ae || !onChip(c, b, e, a)) continue;
    float q = o.y + dq * t - r.qc, z = o.z + dz * t - r.zc, iR = 1.f / sqrtf(q * q + z * z + 1e-12f); float3 n = V(0, q * iR, z * iR); float ea = .004f, ga = (wob(b, a + ea, e) - wob(b, a - ea, e)) / (2 * ea) * Rr, ge = (wob(b, a, e + ea) - wob(b, a, e - ea)) / (2 * ea) * Rr; float3 tg = V(0, -z * iR, q * iR); if (dot(tg, V(0, -ck, sk)) < 0 && false) tg = tg * -1.f; n = norm(n + V(1, 0, 0) * -ge + tg * (ga * -1.f)); if (in) n = n * -1.f;
    h.t = t; h.id = in ? 8 : 7; h.k = k; h.a = a; h.e = e; h.n = n; }
  for (int sd = -1; sd <= 1; sd += 2) if (fabsf(d.x) > 1e-4f) { float a = r0.len * .5f, t = -1, e = 0; Roll r = r0; float bq = 0, bz = 0;      // the cut edges of the ribbon, seen from the side as a spiral
    for (int m = 0; m < M; m++) { a = arcOf(b, fall ? 0.f : l0, r0.Ro, 2 * PI * (m + .5f)); bool in = false; float psi = 0;
      for (int it = 0; it < 4; it++) { e = sd * endE(c, b, a); t = (e - o.x) / d.x; r = rollAt(c, b, clampf(e, -.75f, .75f)); if (!r.ok) break; float q = o.y + dq * t - r.qc, z = o.z + dz * t - r.zc, R = sqrtf(q * q + z * z); psi = atan2f(-q * ck + z * sk, -(q * sk + z * ck)) + (fall ? r.rot : 0.f); psi -= 2 * PI * floorf(psi * (.5f / PI)); float Ps = psi + 2 * PI * m; a = arcOf(b, fall ? 0.f : l0, r.Ro, Ps); float Rs = spiralR(b, r.Ro, Ps) * (1 + (wob(b, a, e) - 1) * fminf(1.f, a * 12.f)); in = R <= Rs && R >= Rs - th && Rs > b[4] * .6f; float uu = (R - Rs + .5f * th) * 2 / th; uu = uu * uu * uu * 1.1f / (R + 1e-6f); bq = q * uu; bz = z * uu; }      // the rims of the cut edge are a little round and catch the light
      if (in && r.ok && t > tmin && t < h.t && a <= (fall ? r.ae : r.len)) { h.t = t; h.id = 9; h.k = k; h.a = a; h.e = e; h.n = norm(V((float)sd, bq, bz)); } } }
  if (!fall) { float dn = dq * sk + dz * ck; if (fabsf(dn) > 1e-5f) for (int in = 0; in < 2; in++) { float off = in ? th : 0.f, t = (off - (o.y * sk + o.z * ck)) / dn; if (t < tmin || t > h.t) continue; float e = o.x + d.x * t, a = -(o.y + dq * t) * ck + (o.z + dz * t) * sk; Roll r = rollAt(c, b, clampf(e, -.75f, .75f)); float lift = fmaxf(l0, (r.Ro * (1 - ck) + th * 1.3f) / sk); if (a < 0 || a > fminf(lift, r.len) || !onChip(c, b, e, a)) continue; h.t = t; h.id = in ? 8 : 7; h.k = k; h.a = a; h.e = e; h.n = V(0, sk, ck) * (in ? 1.f : -1.f); } }
}
FN void hitBlade(const Sc &c, int k, float3 o, float3 d, float tmin, Hit &h) {
  float sk = c.G[22], ck = c.G[23], L = c.G[24], T = c.G[25], bv = c.G[26]; float nq[4], nz[4], w[4];      // rake, back, top, bevel: inside where n.p <= w
  nq[0] = sk; nz[0] = ck; w[0] = 0; nq[1] = -sk; nz[1] = -ck; w[1] = T; nq[2] = -ck; nz[2] = sk; w[2] = L; float bx = T / bv, len = sqrtf(bx * bx + T * T); float gq = -ck * bx - sk * T, gz = sk * bx - ck * T; nq[3] = gz / len; nz[3] = -gq / len; if (nq[3] * (-ck * L) + nz[3] * (sk * L) > 0) { nq[3] = -nq[3]; nz[3] = -nz[3]; } w[3] = 0;
  float t0 = -1e9f, t1 = 1e9f; int f = -1; for (int i = 0; i < 4; i++) { float dn = d.y * nq[i] + d.z * nz[i], on = o.y * nq[i] + o.z * nz[i] - w[i]; if (fabsf(dn) < 1e-7f) { if (on > 0) return; continue; } float t = -on / dn; if (dn < 0) { if (t > t0) { t0 = t; f = i; } } else if (t < t1) t1 = t; }
  if (t0 > t1 || t0 < tmin || t0 > h.t || f < 0) return; h.t = t0; h.id = 6; h.k = k; h.n = V(0, nq[f], nz[f]); h.a = (float)f; h.e = o.x + d.x * t0;
}
FN bool trace(const Sc &c, float3 o, float3 d, float tmin, float tmax, bool lamps, Hit &h) {
  h.t = tmax; h.id = 0; h.k = -1; const float *G = c.G; float hb = G[21];
  if (fabsf(d.z) > 1e-6f) { float t = -o.z / d.z; for (int i = 0; i < 2; i++) { float x = o.x + d.x * t, y = o.y + d.y * t; t = (frontZ(c, clampf(x, -.5f, .5f), clampf(y, -hb, hb)) - o.z) / d.z; } float x = o.x + d.x * t, y = o.y + d.y * t; if (t > tmin && t < h.t && d.z < 0 && fabsf(x) <= .5f && fabsf(y) <= hb) { h.t = t; h.id = 1; h.n = V(0, 0, 1); } }
  for (int s = -1; s <= 1; s += 2) { if (d.x * s < 0) { float t = (s * .5f - o.x) / d.x; if (t > tmin && t < h.t) { float y = o.y + d.y * t, z = o.z + d.z * t; if (fabsf(y) <= hb && z <= frontZ(c, s * .5f, y)) { h.t = t; h.id = s < 0 ? 2 : 3; h.n = V((float)s, 0, 0); } } }
    if (d.y * s < 0) { float t = (s * hb - o.y) / d.y; if (t > tmin && t < h.t) { float x = o.x + d.x * t, z = o.z + d.z * t; if (fabsf(x) <= .5f && z <= frontZ(c, x, s * hb)) { h.t = t; h.id = s < 0 ? 5 : 4; h.n = V(0, (float)s, 0); } } } }
  float si = G[18], co = G[19]; for (int k = 0; k < c.nb; k++) { const float *b = c.B + NB * k; float yc = b[7] > .5f ? 0.f : edgeY(c, b); float3 p = V(o.x, o.y - yc, o.z), lo = V(p.x * co + p.y * si, p.x * si - p.y * co, p.z), ld = V(d.x * co + d.y * si, d.x * si - d.y * co, d.z); int was = h.id, wk = h.k; float wt = h.t; if (b[7] < .5f || true) { if (b[7] < .5f) hitBlade(c, k, lo, ld, tmin, h); hitRoll(c, k, lo, ld, tmin, h); }
    if (h.id != was || h.k != wk || h.t != wt) { float3 n = h.n; h.n = V(n.x * co + n.y * si, n.x * si - n.y * co, n.z); } }
  if (lamps) for (int i = 0; i < c.ne; i++) { const float *E = c.E + 16 * i; float3 n = V(E[9], E[10], E[11]); float dn = dot(d, n); if (dn >= 0) continue; float3 r = V(E[0], E[1], E[2]) - o; float t = dot(r, n) / dn; if (t < tmin || t > h.t) continue; float3 p = d * t - r, u = V(E[3], E[4], E[5]), v = V(E[6], E[7], E[8]); float a = dot(p, u) / dot(u, u), b = dot(p, v) / dot(v, v); if (fabsf(a) > 1 || fabsf(b) > 1) continue; h.t = t; h.id = 10; h.k = i; h.a = a; h.e = b; h.n = n; }
  return h.id != 0;
}
// lamps, 16 numbers: 0-2 centre 3-5 half width 6-8 half height 9-11 the way it faces 12-14 light 15 softness of its edge
FN float3 lampL(const float *E, float a, float b) { float s = E[15], k = (1 - sstep(1 - s, 1.f, fabsf(a))) * (1 - sstep(1 - s, 1.f, fabsf(b))); return V(E[12], E[13], E[14]) * k; }

// ---- materials
struct Mat { float3 c; float a, f0; bool metal, wax, thin; };
FN float4 tex(const unsigned char *p, int W, int H, float u, float v) { u = clampf(u * W - .5f, 0.f, W - 1.001f); v = clampf(v * H - .5f, 0.f, H - 1.001f); int i = (int)u, j = (int)v; float f = u - i, g = v - j; const unsigned char *q = p + 4 * ((size_t)j * W + i); float4 r; float w0 = (1 - f) * (1 - g), w1 = f * (1 - g), w2 = (1 - f) * g, w3 = f * g; const unsigned char *k = q + 4 * (size_t)W;
  r.x = q[0] * w0 + q[4] * w1 + k[0] * w2 + k[4] * w3; r.y = q[1] * w0 + q[5] * w1 + k[1] * w2 + k[5] * w3; r.z = q[2] * w0 + q[6] * w1 + k[2] * w2 + k[6] * w3; r.w = q[3] * w0 + q[7] * w1 + k[3] * w2 + k[7] * w3; r.x = (r.x / 255) * (r.x / 255); r.y = (r.y / 255) * (r.y / 255); r.z = (r.z / 255) * (r.z / 255); r.w /= 255; return r; }      // colours are stored as their square root
FN float4 facePic(const Sc &c, int slot, float x, float y) { return tex(c.pic + (size_t)slot * c.PW * c.PH * 4, c.PW, c.PH, x + .5f, .5f - y / (2 * c.G[21])); }
FN float4 sidePic(const Sc &c, int id, float x, float y, float z) {      // time runs into the depth: what lies at depth z will be cut -z / feed seconds from now
  float t = c.G[27] + c.s * c.G[15] - z / c.G[17]; float D_ = c.G[35]; if (t >= D_) t -= D_ * floorf(t / D_); t = (t + c.G[34]) / (D_ + c.G[34]); int w = c.PH; const unsigned char *p = c.side + (size_t)(id - 2) * w * c.SD * 4; float u = id <= 3 ? .5f - y / (2 * c.G[21]) : x + .5f; return tex(p, w, c.SD, u, t);
}
FN float bub(float x, float y, int sd) {      // tiny air bubbles
  x *= 80; y *= 80; int i = (int)floorf(x), j = (int)floorf(y); if (h2(i, j, sd) > .10f) return 0; float cx = .2f + .6f * h2(i, j, sd + 1), cy = .2f + .6f * h2(i, j, sd + 2), r = h2(i, j, sd + 3), dx = x - i - cx, dy = y - j - cy; r = .045f + .085f * r * r; float d = (dx * dx + dy * dy) / (r * r); return d > 1 ? 0.f : d > .4f ? 1.f : .35f;
}
FN Mat waxOf(float4 t, float x, float y, int sd, Rng &g, int cut = 0) {
  Mat m; m.thin = false; m.f0 = .040f; m.metal = g.f() < t.w; m.wax = !m.metal; m.a = .30f; m.c = V(t.x, t.y, t.z);
  if (m.metal) { float leaf = fbm(x * 60, y * 60, sd + 70); m.c = V(1.f, .72f, .33f) * (.80f + .36f * leaf); m.a = .46f + .20f * leaf; m.f0 = 1; return m; }
  if (t.w > 0) m.c = m.c * (1.f / fmaxf(1 - t.w, .1f)); float n1 = fbm(x * 7, y * 7, sd), n2 = vn2(x * 90, y * 90, sd + 5), sp = bub(x, y, sd * 40 + cut); m.c = m.c * (.93f + .14f * n1) * (1.f - .05f * n2) * (1.f - .30f * sp); m.c = m.c + V(.0045f, .0040f, .0035f); m.a = .34f + .14f * n1 + .05f * n2; return m;
}
FN float3 toW(float3 n, float3 v) { float s = n.z >= 0 ? 1.f : -1.f, a = -1.f / (s + n.z), b = n.x * n.y * a; float3 t = V(1 + s * n.x * n.x * a, s * b, -s * n.x), k = V(b, s + n.y * n.y * a, -n.y); return t * v.x + k * v.y + n * v.z; }
FN float3 toL(float3 n, float3 w) { float s = n.z >= 0 ? 1.f : -1.f, a = -1.f / (s + n.z), b = n.x * n.y * a; float3 t = V(1 + s * n.x * n.x * a, s * b, -s * n.x), k = V(b, s + n.y * n.y * a, -n.y); return V(dot(w, t), dot(w, k), dot(w, n)); }
FN float schl(float f0, float c) { float x = 1 - clampf(c, 0.f, 1.f), x2 = x * x; return f0 + (1 - f0) * x2 * x2 * x; }
FN float ggxD(float a, float c) { float a2 = a * a, q = c * c * (a2 - 1) + 1; return a2 / (PI * q * q); }
FN float lam(float a, float c) { float c2 = c * c; return .5f * (sqrtf(1 + a * a * (1 - c2) / fmaxf(c2, 1e-8f)) - 1); }
FN float specP(const Mat &m, float no) { if (m.metal) return 1.f; float f = schl(m.f0, no); return clampf(f / (f + (1 - f) * lum(m.c) + 1e-4f), .15f, .85f); }
FN float3 bsdf(const Mat &m, float3 o, float3 i, float &pdf) {      // times the cosine; the wax part without its colour travelling sideways, that happens in the main loop
  pdf = 0; if (o.z <= 0 || i.z <= 0) return V(0, 0, 0); float3 h = norm(o + i); float a = m.a * m.a, D = ggxD(a, h.z), lo = lam(a, o.z), li = lam(a, i.z), oh = fmaxf(dot(o, h), 1e-5f), ps = specP(m, o.z), sp = D / ((1 + lo + li) * 4 * o.z);
  pdf = ps * D * oh / ((1 + lo) * o.z) / (4 * oh); if (m.metal) { float x = 1 - oh, x5 = x * x; x5 = x5 * x5 * x; return (m.c * (1 - x5) + V(1, 1, 1) * x5) * sp; }
  float f = schl(m.f0, oh); pdf += (1 - ps) * i.z / PI; return V(f, f, f) * sp + m.c * ((1 - schl(m.f0, o.z)) * (1 - schl(m.f0, i.z)) * 1.04f * i.z / PI);
}
FN float3 pick(const Mat &m, float3 o, float u0, float u1, float u2) {
  if (u2 >= specP(m, o.z)) { float r = sqrtf(u0), a, b; sincosf(2 * PI * u1, &b, &a); return V(r * a, r * b, sqrtf(fmaxf(0.f, 1 - u0))); }
  float al = m.a * m.a; float3 vh = norm(V(al * o.x, al * o.y, o.z)); float l2 = vh.x * vh.x + vh.y * vh.y; float3 T1 = l2 > 0 ? V(-vh.y, vh.x, 0) * (1 / sqrtf(l2)) : V(1, 0, 0), T2 = cross(vh, T1); float r = sqrtf(u0), a, b; sincosf(2 * PI * u1, &b, &a); float t1 = r * a, t2 = r * b, s = .5f * (1 + vh.z); t2 = (1 - s) * sqrtf(fmaxf(0.f, 1 - t1 * t1)) + s * t2;
  float3 nh = T1 * t1 + T2 * t2 + vh * sqrtf(fmaxf(0.f, 1 - t1 * t1 - t2 * t2)), h = norm(V(al * nh.x, al * nh.y, fmaxf(1e-6f, nh.z))); return h * (2 * dot(o, h)) - o;
}
FN float burley(float d, float r) { return (expf(-r / d) + expf(-r / (3 * d))) / (8 * PI * d * fmaxf(r, 1e-5f)); }

extern "C" __global__ void render(float *out, const float *G, const float *Bl, int nb, const float *E, int ne, const unsigned char *pic, int PW, int PH, const unsigned char *side, int SD, int W, int H, int spp, int first, u32 seed, const float *live) {
  int px = blockIdx.x * blockDim.x + threadIdx.x, py = blockIdx.y * blockDim.y + threadIdx.y; if (px >= W || py >= H) return; int ip = py * W + px; u32 h0 = hashu(ip * 7919u + hashu(seed)); Rng g; g.s = h0; float off[11]; for (int i = 0; i < 11; i++) off[i] = g.f();
  Sc c; c.G = G; c.B = Bl; c.nb = nb; c.pic = pic; c.PW = PW; c.PH = PH; c.side = side; c.SD = SD; c.E = E; c.ne = ne; float3 S = V(0, 0, 0), A = V(0, 0, 0), N = V(0, 0, 0); float mask = 0; float3 cx = V(G[3], G[4], G[5]), cy = V(G[6], G[7], G[8]), cz = V(G[9], G[10], G[11]); float hb = G[21];
  for (int k = 0; k < spp; k++) {
    int j = first + k; float q[11]; for (int i = 0; i < 11; i++) { float x = off[i] + j * al[i]; q[i] = x - floorf(x); } g.s = hashu(h0 + j * 9781u); c.s = q[2] - .5f;
    float tx = q[0] < .5f ? sqrtf(2 * q[0]) - 1 : 1 - sqrtf(2 - 2 * q[0]), ty = q[1] < .5f ? sqrtf(2 * q[1]) - 1 : 1 - sqrtf(2 - 2 * q[1]);
    float3 o = V(G[0], G[1], G[2]) + V(G[28], G[29], G[30]) * (c.s * G[15]), d = cz + cx * ((px + .5f + tx - W * .5f) / G[12]) - cy * ((py + .5f + ty - H * .5f) / G[12]); { float r = G[13] * sqrtf(q[3]), a, b; sincosf(2 * PI * q[4], &b, &a); float3 f = o + d * G[14]; o = o + cx * (r * a) + cy * (r * b); d = norm(f - o); }
    float3 thr = V(1, 1, 1), Lo = V(0, 0, 0); float pb = 0; bool seen = true;
    for (int b = 0; b < 6; b++) {
      Hit h; if (!trace(c, o, d, 1e-4f, 1e6f, b > 0, h)) { if (b == 0) { A = A + V(.02f, .02f, .02f); } else { float w = sstep(-.35f, .75f, d.z) * (.72f + .28f * d.y); Lo = Lo + thr * V(1.f, .965f, .91f) * (G[31] * w); } break; }      // the room in front of the block gives a little light; behind it everything is black
      if (h.id == 10) { const float *e = E + 16 * h.k; float3 u = V(e[3], e[4], e[5]), v = V(e[6], e[7], e[8]); float area = 4 * sqrtf(dot(u, u) * dot(v, v)), pl = h.t * h.t / (fmaxf(-dot(d, h.n), 1e-4f) * area * ne), w = seen ? 1.f : pb * pb / (pb * pb + pl * pl); Lo = Lo + thr * lampL(e, h.a, h.e) * w; break; }
      float3 p = o + d * h.t, n = h.n, ng = h.n; Mat m; float drk = 1.f;
      if (h.id == 1 && G[32] > -.5f) { float dd; if (lastBlade(c, p.x, p.y, dd) == (int)(G[32] + .5f)) {      // behind the last blade of the film there is no wax any more but the real block
        if (b == 0) { mask += 1; N = N + V(0, 0, 1); } else { int lx = imax(0, imin(W - 1, (int)((p.x / G[33] + .5f) * W))), ly = imax(0, imin(H - 1, (int)((.5f - p.y / (2 * hb * G[33])) * H))); const float *l = live + 3 * ((size_t)ly * W + lx); Lo = Lo + thr * V(l[0], l[1], l[2]); } break; } }
      if (h.id == 1) { float dd; int kb = lastBlade(c, p.x, p.y, dd); int sl = kb < 0 ? 0 : (int)Bl[NB * kb + 1]; m = waxOf(facePic(c, sl, p.x, p.y), p.x, p.y, 3, g, 7 + sl);
        float ln = vn2(p.x * 420.f, sl * 3.7f, 21), l2 = vn2(p.x * 1300.f, sl * 1.3f, 22), l3 = vn2(p.x * 60.f, p.y * 1.5f + sl, 23); n = norm(n + V((ln - .5f) * .050f + (l2 - .5f) * .035f + (l3 - .5f) * .03f, (vn2(p.x * 14.f, p.y * 14.f, 24 + sl) - .5f) * .022f, 0));      // fine lines the blade leaves behind
        if (m.metal) n = norm(n + V(vn2(p.x * 150.f, p.y * 150.f, 25 + sl) - .5f, vn2(p.x * 150.f, p.y * 150.f, 45 + sl) - .5f, 0) * .55f);      // leaf is never flat
        float ex = .5f - fabsf(p.x), ey = hb - fabsf(p.y), re = .011f; if (ex < re) { float f = 1 - ex / re; n = norm(n + V(p.x > 0 ? 1.f : -1.f, 0, 0) * (f * f * 1.2f)); } if (ey < re) { float f = 1 - ey / re; n = norm(n + V(0, p.y > 0 ? 1.f : -1.f, 0) * (f * f * 1.2f)); } }
      else if (h.id <= 5) { m = waxOf(sidePic(c, h.id, p.x, p.y, p.z), h.id <= 3 ? p.y : p.x, p.z, 30 + h.id, g); m.a = fminf(m.a + .10f, 1.f); float u = h.id <= 3 ? p.y : p.x; float3 w = h.id <= 3 ? V(0, 1, 0) : V(1, 0, 0); n = norm(n + w * ((vn2(u * 25, p.z * 25, 41) - .5f) * .10f) + V(0, 0, 1) * ((vn2(u * 11, p.z * 60, 42) - .5f) * .12f)); float ez = frontZ(c, clampf(p.x, -.5f, .5f), clampf(p.y, -hb, hb)) - p.z, re = .011f; if (ez < re) { float f = 1 - ez / re; n = norm(n + V(0, 0, 1) * (f * f * 1.2f)); } drk = expf(-fmaxf(-p.z - .25f, 0.f) * 1.5f); }
      else if (h.id == 6) { m.metal = true; m.wax = m.thin = false; m.f0 = 1; float r1 = vn2(h.e * 2.f, h.t * 0 + p.z * 900.f + (p.y - edgeY(c, Bl + NB * h.k)) * 700.f, 51), r2 = fbm(h.e * 9, p.z * 30 + p.y * 5, 52); m.c = V(.60f, .61f, .63f) * (.86f + .22f * r2); m.a = h.a > 2.5f ? .10f + .06f * r2 : .19f + .10f * r2; n = norm(n + V(0, .7071f, .7071f) * ((r1 - .5f) * (h.a > 2.5f ? .03f : .07f))); }
      else { const float *q_ = Bl + NB * h.k; float si = G[18], co = G[19], yc = q_[7] > .5f ? -hb : edgeY(c, q_), x = h.e * co - h.a * si * (1.f - fminf(1.f, fabsf(h.e) * 2.f)), y = yc + h.e * si + h.a * co; bool outer = h.id == 7; int sl = (int)(outer ? q_[1] : q_[2]); m = waxOf(facePic(c, sl, clampf(x, -.5f, .5f), clampf(y, -hb, hb)), x, y, 3, g); m.thin = true; m.a = fminf(m.a + (outer ? .04f : .16f), 1.f);
        float cr = vn2(h.e * 38.f, h.a * 210.f, 61 + h.k), fi = vn2(x * 420.f, 7.7f, 62); float3 al_ = V(co, si, 0); n = norm(n + al_ * ((fi - .5f) * .06f + (vn2(x * 40, y * 40, 63) - .5f) * .10f) + cross(al_, n) * ((cr - .5f) * (outer ? .10f : .26f))); }
      if (dot(n, d) > -1e-3f) { n = norm(n - d * (dot(n, d) + .02f)); }
      if (b == 0) { A = A + m.c * drk + V(.01f, .01f, .01f); N = N + n; }
      thr = thr * drk; float3 wo = toL(n, d * -1.f); wo.z = fmaxf(wo.z, 1e-3f); float ps = specP(m, wo.z), us = b == 0 ? q[9] : g.f(); bool spec = us < ps; float3 pe = p + ng * 2e-4f, nn = n; bool through = false; float bw = 1.f;
      if (!spec && m.wax) {      // light enters the wax, wanders, and leaves somewhere near
        bw = 1.f / (1 - ps); if (m.thin && g.f() < .34f) { through = true; nn = n * -1.f; pe = p - ng * (Bl[NB * h.k + 3] * 1.05f + 2e-4f); float3 tk = m.c; m.c = V(sqrtf(tk.x), sqrtf(tk.y), sqrtf(tk.z)) * tk * .92f; }
        else if (h.id <= 5) { float dm[3] = {.0190f, .0105f, .0068f}; float u = g.f() * 3; int ch = imin((int)u, 2); u -= ch; float rr = -logf(fmaxf(1 - g.f() * .9995f, 1e-6f)) * (u < .25f ? dm[ch] : 3 * dm[ch]), fi = 2 * PI * g.f(), ca, sa; sincosf(fi, &sa, &ca); float R0 = burley(dm[0], rr), R1 = burley(dm[1], rr), R2 = burley(dm[2], rr), pm = (R0 + R1 + R2) / 3 + 1e-9f; float3 q2 = p; int id = h.id; float du = rr * ca, dv = rr * sa;
          if (id == 1) { q2.x += du; q2.y += dv; float ox = fabsf(q2.x) - .5f, oy = fabsf(q2.y) - hb; if (ox > 0 && ox > oy) { float s_ = q2.x > 0 ? 1.f : -1.f; q2.x = s_ * .5f; q2.z -= ox; id = s_ < 0 ? 2 : 3; } else if (oy > 0) { float s_ = q2.y > 0 ? 1.f : -1.f; q2.y = s_ * hb; q2.z -= oy; id = s_ < 0 ? 5 : 4; } }
          else if (id <= 3) { q2.y = clampf(q2.y + du, -hb, hb); q2.z += dv; float zf = frontZ(c, q2.x, q2.y); if (q2.z > zf) { float o_ = q2.z - zf; q2.z = zf; q2.x -= (id == 3 ? o_ : -o_); id = 1; } }
          else { q2.x = clampf(q2.x + du, -.5f, .5f); q2.z += dv; float zf = frontZ(c, q2.x, q2.y); if (q2.z > zf) { float o_ = q2.z - zf; q2.z = zf; q2.y -= (id == 4 ? o_ : -o_); id = 1; } }
          float4 t2; if (id == 1) { float dd; int kb = lastBlade(c, q2.x, q2.y, dd); q2.z = kb < 0 ? 0 : G[17] * dd / G[16]; t2 = facePic(c, kb < 0 ? 0 : (int)Bl[NB * kb + 1], q2.x, q2.y); nn = V(0, 0, 1); } else { t2 = sidePic(c, id, q2.x, q2.y, q2.z); nn = id == 2 ? V(-1, 0, 0) : id == 3 ? V(1, 0, 0) : id == 4 ? V(0, 1, 0) : V(0, -1, 0); }
          float3 c2 = V(t2.x, t2.y, t2.z) + V(.0045f, .0040f, .0035f), cc = V(sqrtf(m.c.x * c2.x), sqrtf(m.c.y * c2.y), sqrtf(m.c.z * c2.z)); m.c = cc * V(R0 / pm, R1 / pm, R2 / pm); if (id == h.id) nn = norm(nn + (n - ng) * .7f); pe = q2 + (id == h.id ? ng : nn) * 2e-4f; } }
      // straight to a lamp
      { int i = imin((int)((b == 0 ? q[7] : g.f()) * ne), ne - 1); const float *e = E + 16 * i; float ua = (b == 0 ? q[5] : g.f()) * 2 - 1, ub = (b == 0 ? q[6] : g.f()) * 2 - 1; float3 u = V(e[3], e[4], e[5]), v = V(e[6], e[7], e[8]), lp = V(e[0], e[1], e[2]) + u * ua + v * ub, dl = lp - pe; float d2 = dot(dl, dl), dist = sqrtf(d2); dl = dl * (1 / dist); float cl = -dot(dl, V(e[9], e[10], e[11])), cs = dot(dl, nn), area = 4 * sqrtf(dot(u, u) * dot(v, v));
        if (cl > 0 && cs > 0) { float pl = d2 / (cl * area * ne), pd = 0; float3 f; if (spec) { float pq; float3 wi = toL(n, dl); f = V(0, 0, 0); if (wi.z > 0) { float3 h_ = norm(wo + wi); float a_ = m.a * m.a, D = ggxD(a_, h_.z), lo = lam(a_, wo.z), li = lam(a_, wi.z), oh = fmaxf(dot(wo, h_), 1e-5f), sp = D / ((1 + lo + li) * 4 * wo.z); pq = D * oh / ((1 + lo) * wo.z) / (4 * oh); float x5 = powf(1 - oh, 5); f = (m.metal ? m.c * (1 - x5) + V(x5, x5, x5) : V(1, 1, 1) * schl(m.f0, oh)) * (sp / ps); pd = pq; } } else { f = m.c * (cs / PI * bw * (1 - schl(m.f0, wo.z))); pd = cs / PI; if (!m.wax) f = V(0, 0, 0); }
          float3 v_ = thr * f * lampL(e, ua, ub) * (1.f / pl); if (lum(v_) > 1e-7f) { Hit s_; if (!trace(c, pe, dl, 1e-4f, dist - 1e-3f, false, s_)) { v_ = v_ * (pl * pl / (pl * pl + pd * pd)); float y = lum(v_), mx = b ? 6.f : 30.f; if (y > mx) v_ = v_ * (mx / y); Lo = Lo + v_; } } } }
      if (spec) { float3 wi; { float u0 = b == 0 ? q[8] : g.f(), u1 = b == 0 ? q[10] : g.f(); wi = pick(m, wo, u0, u1, -1.f); } if (wi.z <= 0) break; float3 h_ = norm(wo + wi); float a_ = m.a * m.a, lo = lam(a_, wo.z), li = lam(a_, wi.z), oh = fmaxf(dot(wo, h_), 1e-5f), x5 = powf(1 - oh, 5); float3 F = m.metal ? m.c * (1 - x5) + V(x5, x5, x5) : V(1, 1, 1) * schl(m.f0, oh); thr = thr * F * ((1 + lo) / (1 + lo + li) / ps); pb = ggxD(a_, h_.z) / ((1 + lo) * wo.z) / 4; d = norm(toW(n, wi)); if (dot(d, ng) <= 0) break; o = pe; }
      else { if (!m.wax) break; float u0 = b == 0 ? q[8] : g.f(), u1 = b == 0 ? q[10] : g.f(), r = sqrtf(u0), a, s_; sincosf(2 * PI * u1, &s_, &a); float cz_ = sqrtf(fmaxf(0.f, 1 - u0)); d = norm(toW(nn, V(r * a, r * s_, cz_))); thr = thr * m.c * (bw * (1 - schl(m.f0, wo.z))); pb = cz_ / PI; o = pe; }
      seen = false; float y = fmaxf(thr.x, fmaxf(thr.y, thr.z)); if (b >= 1) { float pr = fminf(.95f, y * 1.4f); if (g.f() > pr) break; thr = thr * (1 / pr); }
    }
    float y = lum(Lo); if (!(y < 1e6f)) continue; if (y > 25) Lo = Lo * (25 / y); S = S + Lo;
  }
  float *q = out + 10 * ip; q[9] += mask; q[0] += S.x; q[1] += S.y; q[2] += S.z; q[3] += A.x; q[4] += A.y; q[5] += A.z; q[6] += N.x; q[7] += N.y; q[8] += N.z;
}
