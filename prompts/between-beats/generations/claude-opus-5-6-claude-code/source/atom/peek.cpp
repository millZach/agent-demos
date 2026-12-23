// reads the OSL fields as C++: small pictures for judging a look without waiting for a card. Built by peek.py
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <algorithm>
#include <thread>
#include <vector>
#include <atomic>
#define PEEK
struct V { float x[3]; V() {} V(float a) : x{a, a, a} {} V(int a) : x{(float)a, (float)a, (float)a} {} V(float a, float b, float c) : x{a, b, c} {} float &operator[](int i) { return x[i]; } float operator[](int i) const { return x[i]; } };
#define OP(o) inline V operator o(V a, V b) { return V(a[0] o b[0], a[1] o b[1], a[2] o b[2]); } inline V operator o(V a, float b) { return V(a[0] o b, a[1] o b, a[2] o b); } inline V operator o(float a, V b) { return V(a o b[0], a o b[1], a o b[2]); } inline V operator o(V a, int b) { return a o (float)b; }
OP(+) OP(-) OP(*) OP(/)
inline V operator-(V a) { return V(-a[0], -a[1], -a[2]); } inline V &operator+=(V &a, V b) { a = a + b; return a; } inline V &operator*=(V &a, float b) { a = a * b; return a; } inline V &operator*=(V &a, V b) { a = a * b; return a; }
typedef V point, vector, color;
inline float dot(V a, V b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; } inline V cross(V a, V b) { return V(a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]); }
inline float length(V a) { return sqrtf(dot(a, a)); } inline float distance(V a, V b) { return length(a - b); } inline V normalize(V a) { float l = length(a); return l > 0 ? a / l : V(0.f); }
#define F1(n) inline float n##_(float a) { return n##f(a); }
F1(sin) F1(asin) F1(cos) F1(exp) F1(log) F1(log2) F1(sqrt) F1(floor) F1(fabs)
inline float pow_(float a, float b) { return powf(a, b); } inline V exp_(V a) { return V(expf(a[0]), expf(a[1]), expf(a[2])); } inline float atan2_(float a, float b) { return atan2f(a, b); } inline float hypot_(float a, float b) { return sqrtf(a * a + b * b); }
inline float min_(float a, float b) { return a < b ? a : b; } inline float max_(float a, float b) { return a > b ? a : b; } inline float clamp_(float a, float b, float c) { return a < b ? b : a > c ? c : a; }
template <class T> inline T mix(T a, T b, float f) { return a * (1 - f) + b * f; } inline float mix(float a, float b, float f) { return a + (b - a) * f; } inline float mix(int a, float b, float f) { return a + (b - a) * f; } inline float mix(float a, int b, float f) { return a + (b - a) * f; } inline float mix(int a, int b, float f) { return a + (b - a) * f; }
static void seedn() {}
inline float gr(uint32_t h, float x, float y, float z) { h &= 15; float u = h < 8 ? x : y, v = h < 4 ? y : h == 12 || h == 14 ? x : z; return ((h & 1) ? -u : u) + ((h & 2) ? -v : v); }
inline uint32_t rl(uint32_t x, int k) { return (x << k) | (x >> (32 - k)); }
inline uint32_t ih(int x, int y, int z) { uint32_t s = 0xdeadbeefu + (3u << 2) + 13u, a = s + (uint32_t)x, b = s + (uint32_t)y, c = s + (uint32_t)z; c ^= b; c -= rl(b, 14); a ^= c; a -= rl(c, 11); b ^= a; b -= rl(a, 25); c ^= b; c -= rl(b, 16); a ^= c; a -= rl(c, 4); b ^= a; b -= rl(a, 14); c ^= b; c -= rl(b, 24); return c; }
inline float snoise(V p) { float X = floorf(p[0]), Y = floorf(p[1]), Z = floorf(p[2]), x = p[0] - X, y = p[1] - Y, z = p[2] - Z; int i = (int)X, j = (int)Y, k = (int)Z; auto f = [](float t) { return t * t * t * (t * (t * 6 - 15) + 10); }; float u = f(x), v = f(y), w = f(z), r = 0;
  for (int q = 0; q < 8; q++) { int a = q & 1, b = (q >> 1) & 1, c = q >> 2; r += (a ? u : 1 - u) * (b ? v : 1 - v) * (c ? w : 1 - w) * gr(ih(i + a, j + b, k + c), x - a, y - b, z - c); } return .982f * r; }
inline V hash3(float a, float b, float c) { uint32_t h = (int)floorf(a) * 374761393u + (int)floorf(b) * 668265263u + (int)floorf(c) * 1440662683u; V r; for (int i = 0; i < 3; i++) { h = (h ^ (h >> 13)) * 1274126177u + i; h ^= h >> 16; r[i] = (h & 0xffffff) / 16777216.f; } return r; }
#define sin sin_
#define asin asin_
#define cos cos_
#define exp exp_
#define log log_
#define log2 log2_
#define sqrt sqrt_
#define floor floor_
#define fabs fabs_
#define pow pow_
#define atan2 atan2_
#define hypot hypot_
#define min min_
#define max max_
#define clamp clamp_
#define OUT(T) T &
#define OUTA(T) T
#include "peek_field.inc"
#undef sqrt
#undef floor
#undef min
#undef max
// peek W H SPP threads out.raw  t dist lens lensradius  m00..m33 (camera, row by row)
int main(int n, char **a) { seedn(); int W = atoi(a[1]), H = atoi(a[2]), S = atoi(a[3]), TH = atoi(a[4]); float t = atof(a[6]), D = atof(a[7]), L = atof(a[8]), ap = atof(a[9]); float m[16]; for (int i = 0; i < 16; i++) m[i] = atof(a[10 + i]);
  int X0 = 0, Y0 = 0, FW = W, FH = H; if (n > 26) { X0 = atoi(a[26]); Y0 = atoi(a[27]); FW = atoi(a[28]); FH = atoi(a[29]); } std::vector<float> im(W * H * 4); std::atomic<int> row(0); std::vector<std::thread> th; auto rot = [&](V v) { return V(m[0] * v[0] + m[1] * v[1] + m[2] * v[2], m[4] * v[0] + m[5] * v[1] + m[6] * v[2], m[8] * v[0] + m[9] * v[1] + m[10] * v[2]); }; V cam(m[3], m[7], m[11]);
  for (int q = 0; q < TH; q++) th.emplace_back([&] { int y; while ((y = row++) < H) { uint32_t h = y * 9781u + 77; auto rn = [&] { h = h * 1664525u + 1013904223u; uint32_t v = h; v ^= v >> 15; v *= 0x2c1b3c6du; v ^= v >> 12; return (v >> 8) / 16777216.f; };
    for (int x = 0; x < W; x++) { V c(0.f); float al = 0; for (int k = 0; k < S; k++) { float px = ((X0 + x + rn()) / FW - .5f) * 36 / L, py = (.5f - (Y0 + y + rn()) / FH) * 36 / L * FH / FW, r = ap * sqrtf(rn()), b = 6.2831853f * rn(); V l(r * cosf(b), r * sinf(b), 0), f(px * D, py * D, -D), d = normalize(rot(f - l)), o = cam + rot(l) + d * (.02f * D); V cc(0.f); float T = 1; shade(o, d, t, D, rn(), cc, T); c += cc; al += 1 - T; }
      float *o = &im[(y * W + x) * 4]; o[0] = c[0] / S; o[1] = c[1] / S; o[2] = c[2] / S; o[3] = al / S; } } }); for (auto &q : th) q.join(); FILE *f = fopen(a[5], "wb"); fwrite(im.data(), 4, im.size(), f); fclose(f); }
