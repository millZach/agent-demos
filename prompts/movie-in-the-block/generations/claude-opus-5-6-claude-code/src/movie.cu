// Paints slices of the movie. First "rows": every output row belongs to one moment, so the petals are mixed for that moment and the ones this row can meet are listed front to back. Then "paint".
#define NF 28
#define NG 16
#define PI 3.14159265358979f
#define FN __device__ inline
typedef unsigned int u32;
FN float cl(float x) { return x < 0 ? 0.f : x > 1 ? 1.f : x; }
FN float ss(float a, float b, float x) { x = cl((x - a) / (b - a)); return x * x * (3 - 2 * x); }
struct C { float r, g, b; };
FN C mk(float r, float g, float b) { C c; c.r = r; c.g = g; c.b = b; return c; }
FN C mx(C a, C b, float t) { return mk(a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t, a.b + (b.b - a.b) * t); }
FN C mu(C a, float k) { return mk(a.r * k, a.g * k, a.b * k); }
extern "C" __global__ void rows(const float *tab, const int *ord, const float *glob, int M, int n, const float *tau, const float *p0x, const float *p0y, float dx, float dy, float len, int R, float *T, int *lst, float *gr) {      // tau in units of the table
  int r = blockIdx.x * blockDim.x + threadIdx.x; if (r >= R) return; float t = tau[r]; float per = (float)(M - 1); t -= per * floorf(t / per); int a = (int)t; if (a > M - 2) a = M - 2; float f = t - a; const float *A = tab + (size_t)a * n * NF, *B = A + n * NF; float *o = T + (size_t)r * n * NF;
  for (int i = 0; i < n * NF; i++) o[i] = A[i] + (B[i] - A[i]) * f;
  for (int i = 0; i < NG; i++) gr[r * NG + i] = glob[a * NG + i] + (glob[(a + 1) * NG + i] - glob[a * NG + i]) * f;
  int k = 0; const int *od = ord + (size_t)(f < .5f ? a : a + 1) * n; int *l = lst + (size_t)r * (n + 1); float x1 = p0x[r] + dx * len, y1 = p0y[r] + dy * len, ex = dx != 0 ? 1.f : 0.f;
  for (int j = 0; j < n; j++) { int i = od[j]; float *q = o + i * NF; if (q[20] < .02f || q[3] < 1e-4f || q[4] < 1e-5f) continue; float c = cosf(q[2]), s = sinf(q[2]), rad, cx, cy; if (q[21] < .5f) { cx = q[0] + c * q[3] * .5f; cy = q[1] + s * q[3] * .5f; rad = q[3] * .5f + q[4] + fabsf(q[7]) + .006f; } else { cx = q[0]; cy = q[1]; rad = 1.1f * sqrtf(q[3] * q[3] + q[4] * q[4]) + .02f; }
    if (ex > .5f ? fabsf(cy - y1) > rad : fabsf(cx - x1) > rad) continue; q[22] = c; q[23] = s; l[++k] = i; }
  l[0] = k;
}
FN float hwid(float u, float k, float q, float w) { u = u < 1e-4f ? 1e-4f : u > .9999f ? .9999f : u; float s = sinf(PI * powf(u, k)); return w * powf(s < 1e-6f ? 1e-6f : s, q); }
FN C band(int n, float w) {      // colours of the rings behind: dark near the middle, rich at the edges of the block. Every band has one colour of its own
  n = ((n % 10) + 10) % 10; C ink = mk(.0034f, .0125f, .0185f), d, b;
  switch (n) { case 0: d = ink; b = mk(.0044f, .2122f, .2384f); break; case 1: d = mk(.0025f, .030f, .040f); b = mk(.905f, .815f, .645f); break; case 2: d = ink; b = mk(.645f, .029f, .014f); break; case 3: d = mk(.050f, .006f, .009f); b = mk(.153f, .007f, .014f); break; case 4: d = ink; b = mk(.0030f, .061f, .080f); break;
    case 5: d = mk(.0022f, .024f, .032f); b = mk(.150f, .552f, .502f); break; case 6: d = ink; b = mk(.905f, .815f, .645f); break; case 7: d = mk(.040f, .005f, .008f); b = mk(.823f, .145f, .069f); break; case 8: d = ink; b = mk(.0030f, .0103f, .0144f); break; default: d = mk(.0025f, .030f, .040f); b = mk(.847f, .381f, .042f); }
  return mx(d, b, w);
}
FN u32 hashu(u32 x) { x ^= x >> 16; x *= 0x7feb352du; x ^= x >> 15; x *= 0x846ca68bu; x ^= x >> 16; return x; }
FN float h2(int a, int b, int c) { return hashu((u32)a * 374761393u + (u32)b * 668265263u + (u32)c * 2246822519u) * 2.3283064e-10f; }
FN bool dust(float x, float y, float Z) {      // flecks of gold leaf in the black, laid out so that they stream outwards for ever as the zoom goes on
  float r = sqrtf(x * x + y * y); if (r < 1e-5f) return false; const float n = 44, k = n / (2 * PI); float a = (atan2f(y, x) * (.5f / PI) + .5f) * n, b = (logf(r) - logf(Z)) * k; int i = (int)floorf(a), j = (int)floorf(b); float h = h2(i, j, 1); if (h > .34f) return false;
  float sz = .050f + .17f * h2(i, j, 2) * h2(i, j, 3), u = a - i - .5f - .34f * (h2(i, j, 4) * 2 - 1), v = b - j - .5f - .34f * (h2(i, j, 5) * 2 - 1), t = 2 * PI * h2(i, j, 6), c = cosf(t), s = sinf(t), p = u * c + v * s, q = -u * s + v * c, w = .55f + .45f * h2(i, j, 7); return fabsf(p) + fabsf(q) / w + .35f * fabsf(p - q) < sz;
}
FN C winAt(const unsigned char *p, int W, int H, float u, float v) { u = u * W - .5f; v = v * H - .5f; u = u < 0 ? 0 : u > W - 1.001f ? W - 1.001f : u; v = v < 0 ? 0 : v > H - 1.001f ? H - 1.001f : v; int i = (int)u, j = (int)v; float f = u - i, g = v - j, r[3]; for (int k = 0; k < 3; k++) { const unsigned char *q = p + 4 * (j * W + i) + k, *s = q + (j < H - 1 ? 4 * W : 0); int o = i < W - 1 ? 4 : 0; float a = (q[0] * (1 - f) + q[o] * f) * (1 - g) + (s[0] * (1 - f) + s[o] * f) * g; r[k] = (a / 255) * (a / 255); } return mk(r[0], r[1], r[2]); }
extern "C" __global__ void paint(float *out, const float *T, const int *lst, const float *gr, int n, const float *p0x, const float *p0y, float dx, float dy, int W, int H, int SX, int SY, const unsigned char *win, int WW, int WH) {
  int i = blockIdx.x * blockDim.x + threadIdx.x, j = blockIdx.y * blockDim.y + threadIdx.y; if (i >= W || j >= H) return; float R = 0, G = 0, B = 0, A = 0;
  for (int sy = 0; sy < SY; sy++) { int r = j * SY + sy; const float *Q = T + (size_t)r * n * NF, *g = gr + r * NG; const int *l = lst + (size_t)r * (n + 1);
    for (int sx = 0; sx < SX; sx++) { float u0 = i + (sx + .5f) / SX, x = p0x[r] + dx * u0, y = p0y[r] + dy * u0; C c = mk(0, 0, 0); float gold = 0; bool done = false;
      for (int k = 1; k <= l[0] && !done; k++) { const float *q = Q + l[k] * NF; float X = x - q[0], Y = y - q[1], L = q[3], w = q[4], rim = q[14], line = q[15]; C c0 = mk(q[8], q[9], q[10]), c1 = mk(q[11], q[12], q[13]), ink = mk(.0030f, .0085f, .0115f);
        if (q[21] > 2.5f && q[21] < 3.5f) { float ax = fabsf(X), ay = fabsf(Y); if (ax < w && ay < L) { c = q[17] > 0 && WW > 1 ? mx(c0, winAt(win, WW, WH, X / w * .5f + .5f, .5f - Y / L * .5f), q[17]) : c0; done = true; } else if (ax < w + rim && ay < L + rim) { gold = 1; c = mk(1, 1, 1); done = true; } continue; }      // the window
        if (q[21] > .5f) { float d = sqrtf(X * X + Y * Y) - L; if (d > line) continue; done = true; if (d > 0) c = ink; else if (d > -rim) { gold = 1; c = mk(1, 1, 1); } else { c = c0; if (q[21] > 3.5f && g[12] > .5f && dust(x - g[8], y - g[9], g[4])) { gold = 1; c = mk(1, 1, 1); } } continue; }
        float s = X * q[22] + Y * q[23], v = -X * q[23] + Y * q[22], u = s / L; if (u < 0.f || u > 1.f + line / L) continue; v -= q[7] * u * u; float av = fabsf(v); if (av > w + line * 2) continue;
        float kk = -.6931472f / logf(q[5]), h = hwid(u, kk, q[6], w), e = .008f, dh = (hwid(u + e, kk, q[6], w) - hwid(u - e, kk, q[6], w)) / (2 * e * L), d = (av - h) / sqrtf(1 + dh * dh); if (u > 1.f) d = fmaxf(d, (u - 1) * L); if (d > line) continue; done = true;
        if (d > 0) { c = ink; continue; } d = fmaxf(d, (u - 1) * L); if (d > -rim) { gold = 1; c = mk(1, 1, 1); continue; }
        if (q[16] > 0 && av < q[16] * (1.05f - .8f * u) && u < .90f && u > .06f) { gold = 1; c = mk(1, 1, 1); continue; }
        float m = ss(.02f, .80f, u), a = av / (h + 1e-6f); c = mx(c0, c1, m); { float td = (u - q[27] - .55f * (a * a) * (1 - q[27])) * L; if (td > 0) { if (td < .0022f) { gold = 1; c = mk(1, 1, 1); continue; } c = mk(q[24], q[25], q[26]); } } c = mu(c, 1.f - .36f * a * a * a); if (q[17] > 0) { float p = (s - .85f * av) * 300.f; p -= floorf(p); float lw = .5f + .5f * cosf(2 * PI * p); c = mu(c, 1.f + q[17] * .30f * (lw - .55f)); }
        if (q[18] > .05f) { float ex = (u - q[5]) * L, rr = sqrtf(ex * ex * .55f + v * v) / (w * q[18] * .98f); if (rr < .40f) c = ink; else if (rr < .48f) { gold = 1; c = mk(1, 1, 1); } else if (rr < .78f) c = mk(.0044f, .2122f, .2384f); else if (rr < .86f) c = ink; else if (rr < 1.02f) c = mk(.905f, .700f, .300f); }
      }
      if (!done) { float Z = g[4], x_ = (x - g[8]) / Z + g[10], y_ = (y - g[9]) / Z + g[11], lam = .088f, up = g[6], dn = 1 - up, qx = dn * x_, qy = dn * y_ - .8f * up, r1 = sqrtf(qx * qx + qy * qy), r_ = (dn * (x_ * x_ + y_ * y_) - 1.6f * up * y_) / (r1 + .8f * up + 1e-6f), th = atan2f(qy, qx), f1 = r_ - .020f * fabsf(cosf(8 * (th - PI / 2))) * ss(.05f, .45f, r1) * dn * dn * dn, f3 = (sqrtf(x_ * x_ / (.475f * .475f) + y_ * y_ / (.33f * .33f)) - 1) * .32f; int nb; float fr, base = f1 + (f3 - f1) * g[7], ph = base / lam - g[3];
        nb = (int)floorf(ph); fr = ph - nb; float bump = ss(.55f, 1.f, up) * .60f; if (bump > .01f) { for (int o = 1; o >= 0; o--) { int nn = nb + o; float q_ = x_ / .1666667f + .5f * (nn & 1); q_ = (q_ - floorf(q_)) * 2 - 1; float b = bump * sqrtf(fmaxf(0.f, 1 - q_ * q_)); if (ph + b >= nn) { nb = nn; fr = ph + b - nn; break; } } if (nb == (int)floorf(ph) && fr == ph - nb) { } }
        float val = lam * (nb + .5f + g[3]), av_ = fabsf(val), l1 = av_ * (1 - .26f * up), lev = l1 + (av_ + .17f - l1) * g[7], wd = ss(.30f, .60f, lev); c = band(nb, wd); if (fr * lam < .0030f) { gold = 1; c = mk(1, 1, 1); } else if (fr * lam < .0062f) c = mk(.0030f, .0085f, .0115f); else c = mu(c, .86f + .28f * fr); }
      R += c.r; G += c.g; B += c.b; A += gold; } }
  float k = 1.f / (SX * SY); float *o = out + 4 * ((size_t)j * W + i); o[0] = R * k; o[1] = G * k; o[2] = B * k; o[3] = A * k;
}
