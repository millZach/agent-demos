/* Wool of the sock: the same springs, friction and calming as wool.py / flight.py, in C.
   gcc -O3 -march=native -ffast-math -fPIC -shared -o sock_solver.so sock_solver.c -lm */
#include <math.h>
#include <string.h>
#include <stdlib.h>

/* distance to the fingertip in its own coordinates: grid d[nx][ny][nz], far away = 9 */
typedef struct { const float *d; int n[3]; double lo[3], h; } Grid;
static double at(const Grid *g, const double *p, double *nn) {
    double f[3]; int i[3];
    for (int k = 0; k < 3; k++) {
        double x = (p[k] - g->lo[k]) / g->h;
        if (x < 1 || x > g->n[k] - 3) return 9;
        i[k] = (int)x; f[k] = x - i[k];
    }
    double c[2][2][2];
    for (int a = 0; a < 2; a++) for (int b = 0; b < 2; b++) for (int e = 0; e < 2; e++) {
        c[a][b][e] = g->d[((long)(i[0] + a) * g->n[1] + i[1] + b) * g->n[2] + i[2] + e];
        if (c[a][b][e] > 8) return 9;
    }
#define MIX(a, b, t) ((a) * (1 - (t)) + (b) * (t))
    double x00 = MIX(c[0][0][0], c[1][0][0], f[0]), x01 = MIX(c[0][0][1], c[1][0][1], f[0]), x10 = MIX(c[0][1][0], c[1][1][0], f[0]), x11 = MIX(c[0][1][1], c[1][1][1], f[0]);
    double y0 = MIX(x00, x10, f[1]), y1 = MIX(x01, x11, f[1]);
    if (nn) {
        nn[2] = y1 - y0;
        nn[1] = MIX(x10 - x00, x11 - x01, f[2]);
        double q[2][2];
        for (int b = 0; b < 2; b++) for (int e = 0; e < 2; e++) q[b][e] = c[1][b][e] - c[0][b][e];
        nn[0] = MIX(MIX(q[0][0], q[1][0], f[1]), MIX(q[0][1], q[1][1], f[1]), f[2]);
        double l = sqrt(nn[0] * nn[0] + nn[1] * nn[1] + nn[2] * nn[2]) + 1e-12;
        for (int k = 0; k < 3; k++) nn[k] /= l;
    }
    return MIX(y0, y1, f[2]);
}

void sdf(const float *d, const int *n, const double *lo, double h, int m, const double *P, double *out, double *N) {
    Grid g = {d, {n[0], n[1], n[2]}, {lo[0], lo[1], lo[2]}, h};
    for (int i = 0; i < m; i++) { N[3 * i] = N[3 * i + 1] = N[3 * i + 2] = 0; out[i] = at(&g, P + 3 * i, N + 3 * i); }
}

/* pairs that may touch: closer than r now, and not neighbours in the knit. returns count */
int pairs(int n, const double *P, const double *X, const double *Y, double r, double d0, double part, int *I, int *J, float *D, int cap) {
    int c = 0; double r2 = r * r;
    for (int i = 0; i < n; i++) for (int j = i + 1; j < n; j++) {
        double x = P[3 * i] - P[3 * j]; if (x > r || x < -r) continue;
        double y = P[3 * i + 1] - P[3 * j + 1], z = P[3 * i + 2] - P[3 * j + 2];
        if (x * x + y * y + z * z > r2) continue;
        double a = X[3 * i] - X[3 * j], b = X[3 * i + 1] - X[3 * j + 1], e = X[3 * i + 2] - X[3 * j + 2];
        double q2 = a * a + b * b + e * e;
        a = Y[3 * i] - Y[3 * j]; b = Y[3 * i + 1] - Y[3 * j + 1]; e = Y[3 * i + 2] - Y[3 * j + 2];
        double q3 = a * a + b * b + e * e, q = part * sqrt(q2 < q3 ? q2 : q3);
        if (c < cap) { I[c] = i; J[c] = j; D[c] = q < d0 ? q : d0; c++; }
    }
    return c;
}

/* outward normals of the tube, length 1 (sg = +1 or -1 turns them outwards) */
static void normals(int rs, int cs, const double *P, double sg, double *N) {
    for (int r = 0; r < rs; r++) for (int j = 0; j < cs; j++) {
        const double *a = P + 3 * (r * cs + (j + 1) % cs), *b = P + 3 * (r * cs + (j + cs - 1) % cs), *u = P + 3 * ((r ? r - 1 : 0) * cs + j), *d = P + 3 * ((r < rs - 1 ? r + 1 : r) * cs + j);
        double x[3], y[3], *n = N + 3 * (r * cs + j);
        for (int k = 0; k < 3; k++) { x[k] = a[k] - b[k]; y[k] = d[k] - u[k]; }
        n[0] = x[1] * y[2] - x[2] * y[1]; n[1] = x[2] * y[0] - x[0] * y[2]; n[2] = x[0] * y[1] - x[1] * y[0];
        double l = sg / (sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]) + 1e-15);
        for (int k = 0; k < 3; k++) n[k] *= l;
    }
}

/* for every point the nearest one on the other wall of the tube (same height of the sock, turned the other way), or -1 */
void opposite(int rs, int cs, const double *P, const double *X, double sg, double reach, double gap, int *O, double *G) {
    static double N[3 * 8192];
    normals(rs, cs, P, sg, N);
    for (int r = 0; r < rs; r++) for (int j = 0; j < cs; j++) {
        int i = r * cs + j, m = -1; double b = reach * reach;
        for (int q = (r > 4 ? r - 4 : 0); q <= r + 4 && q < rs; q++) for (int c = 2; c <= cs - 2; c++) {
            int e = q * cs + (j + c) % cs; double x = P[3 * i] - P[3 * e], y = P[3 * i + 1] - P[3 * e + 1], z = P[3 * i + 2] - P[3 * e + 2], l = x * x + y * y + z * z;
            if (l >= b || N[3 * i] * N[3 * e] + N[3 * i + 1] * N[3 * e + 1] + N[3 * i + 2] * N[3 * e + 2] > -.25) continue;
            b = l; m = e;
        }
        O[i] = m; G[i] = 0;
        if (m >= 0) { double x = X[3 * i] - X[3 * m], y = X[3 * i + 1] - X[3 * m + 1], z = X[3 * i + 2] - X[3 * m + 2], l = .25 * sqrt(x * x + y * y + z * z); G[i] = l < gap ? l : gap; }
    }
}

static double FILM = 0, WET = 0;
static int EDGES = 0;
static const double *SLACK = 0;
void slack(const double *a) { SLACK = a; }               /* per spring: how much of its push is left when it is shorter than at rest (thin wool buckles instead of pushing), or 0 = all */
void ropes(double v, int e) { WET = v; EDGES = e; }     /* the same between wool and rope; e = 1: the threads between two points touch the rope too */
void film(double v) { FILM = v; }                       /* water between wool and rubber: this share of the sliding is taken away in every step (a slow creep) */

/* one small step. acc: accelerations; w: 1 free, 0 led; lead: where led points go.
   springs (si, sj, rest, comp) in order; pad: M1, M0 = its place now and one step ago (row major 4x4), Mi = inverse of M1;
   hold (n): 0..1 how strongly a point is stuck to its place `anch` on the rubber;
   rope: x0, y0, dy/dx, z0, dz/dx, radius, friction, own speed along x, (8) on/off; out[0] deepest pad step, out[1] deepest rope step, out[2] pull on led points */
void step(int n, int rs, int cs, double *P, double *V, const double *acc, const double *w, const double *lead, double h,
          int ns, const int *si, const int *sj, const double *rest, const double *comp,
          int pad, const float *gd, const int *gn, const double *glo, double gh, const double *M1, const double *M0, const double *Mi, double thick, double grip,
          const double *hold, const double *anch,
          const double *rope, int np, const int *pi, const int *pj, const float *pd, double soft, double vmax, double calm, double *out,
          const int *opp, const double *ogap, double ocap, double sg) {
    static double old[3 * 8192], vq[3 * 8192];
    out[0] = out[1] = 0; out[2] = out[3] = out[4] = 0;
    for (int i = 0; i < n; i++) for (int k = 0; k < 3; k++) {
        int a = 3 * i + k;
        old[a] = P[a];
        if (w[i] > 0) { V[a] += h * acc[a]; P[a] += V[a] * h; } else P[a] = lead[a];
    }
    for (int s = 0; s < ns; s++) {
        int a = 3 * si[s], b = 3 * sj[s];
        double wi = w[si[s]], wj = w[sj[s]], ws = wi + wj;
        if (ws <= 0) continue;
        double x = P[a] - P[b], y = P[a + 1] - P[b + 1], z = P[a + 2] - P[b + 2], l = sqrt(x * x + y * y + z * z) + 1e-9;
        double q = (l - rest[s]) / (ws + comp[s] + 1e-12) / l;
        if (SLACK && q < 0) q *= SLACK[s];
        x *= q; y *= q; z *= q;
        P[a] -= x * wi; P[a + 1] -= y * wi; P[a + 2] -= z * wi;
        P[b] += x * wj; P[b + 1] += y * wj; P[b + 2] += z * wj;
        if (wi == 0) { out[2] -= x; out[3] -= y; out[4] -= z; }
        if (wj == 0) { out[2] += x; out[3] += y; out[4] += z; }
    }
    static double N[3 * 8192];
    if (ocap > 0) normals(rs, cs, P, sg, N);
    for (int s = 0; s < np; s++) {                       /* the wool does not go through itself */
        int a = 3 * pi[s], b = 3 * pj[s];
        if (ocap > 0) {                                  /* two walls that have changed sides: do not push them further apart that way */
            int dr = pi[s] / cs - pj[s] / cs, dc = abs(pi[s] % cs - pj[s] % cs); if (dc > cs / 2) dc = cs - dc;
            if (dr <= 4 && dr >= -4 && dc >= 2 && N[a] * N[b] + N[a + 1] * N[b + 1] + N[a + 2] * N[b + 2] < -.25
                && (P[a] - P[b]) * (N[b] - N[a]) + (P[a + 1] - P[b + 1]) * (N[b + 1] - N[a + 1]) + (P[a + 2] - P[b + 2]) * (N[b + 2] - N[a + 2]) > 0) continue;
        }
        double x = P[a] - P[b], y = P[a + 1] - P[b + 1], z = P[a + 2] - P[b + 2], l2 = x * x + y * y + z * z, d = pd[s];
        if (l2 >= d * d) continue;
        double wi = w[pi[s]], wj = w[pj[s]], ws = wi + wj;
        if (ws <= 0) continue;
        double l = sqrt(l2) + 1e-9, q = (d - l) / ws / l * soft;
        P[a] += x * q * wi; P[a + 1] += y * q * wi; P[a + 2] += z * q * wi;
        P[b] -= x * q * wj; P[b + 1] -= y * q * wj; P[b + 2] -= z * q * wj;
    }
    if (ocap > 0) for (int i = 0; i < n; i++) if (opp[i] >= 0) {     /* the front wall stays in front of the back wall */
        int a = 3 * i, b = 3 * opp[i]; double m[3], l = 0, q = 0;
        for (int k = 0; k < 3; k++) { m[k] = N[b + k] - N[a + k]; l += m[k] * m[k]; }
        l = sqrt(l) + 1e-12;
        for (int k = 0; k < 3; k++) { m[k] /= l; q += (P[a + k] - P[b + k]) * m[k]; }
        q += ogap[i]; if (q <= 0) continue;
        double wi = w[i], wj = w[opp[i]], ws = wi + wj; if (ws <= 0) continue;
        q *= .35; if (q > ocap) q = ocap;
        for (int k = 0; k < 3; k++) { P[a + k] -= m[k] * q * wi / ws; P[b + k] += m[k] * q * wj / ws; }
    }
    if (rope[8] > 0 && EDGES) for (int m = 0; m < 3; m++) for (int r = 0; r < rs - (m > 0); r++) for (int j = 0; j < cs; j++) {      /* the threads between the points do not let the rope through either */
        int i = r * cs + j, e = m == 0 ? r * cs + (j + 1) % cs : m == 1 ? i + cs : (r + 1) * cs + (j + 1) % cs;
        double wi = w[i], we = w[e], ws = wi + we; if (ws <= 0) continue;
        double *p = P + 3 * i, *q = P + 3 * e, dx = .5 * (p[0] + q[0]) - rope[0], y = .5 * (p[1] + q[1]) - rope[1] - rope[2] * dx, z = .5 * (p[2] + q[2]) - rope[3] - rope[4] * dx, l = sqrt(y * y + z * z), R = rope[5] - .0004;
        if (l >= R) continue;
        double k = (R - l) / (l + 1e-9) * (ws > 1.5 ? 1. : 2.);
        p[1] += y * k * wi; p[2] += z * k * wi; q[1] += y * k * we; q[2] += z * k * we;
    }
    if (rope[8] > 0) for (int i = 0; i < n; i++) if (w[i] > 0) {
        double *p = P + 3 * i, dx = p[0] - rope[0], y = p[1] - rope[1] - rope[2] * dx, z = p[2] - rope[3] - rope[4] * dx, l = sqrt(y * y + z * z), r = rope[5];
        if (l >= r) continue;
        if (l < r - out[1]) out[1] = r - l;
        double q = (r - l) / (l + 1e-9), ny = y / (l + 1e-9), nz = z / (l + 1e-9);
        p[1] += y * q; p[2] += z * q;
        double mx = p[0] - old[3 * i] - rope[7] * h, my = p[1] - old[3 * i + 1] - rope[9] * h, mz = p[2] - old[3 * i + 2] - rope[10] * h, mn = my * ny + mz * nz;
        my -= mn * ny; mz -= mn * nz;
        double lt = sqrt(mx * mx + my * my + mz * mz) + 1e-12, f = rope[6] * ((r - l) + 9.81 * h * h * 3) / lt;
        if (f < WET) f = WET;
        if (f > 1) f = 1;
        p[0] -= mx * f; p[1] -= my * f; p[2] -= mz * f;
    }
    if (pad) {
        Grid g = {gd, {gn[0], gn[1], gn[2]}, {glo[0], glo[1], glo[2]}, gh};
        for (int i = 0; i < n; i++) if (w[i] > 0) {
            double *p = P + 3 * i, L[3], N[3], A[3];
            if (hold && hold[i] > 0) for (int k = 0; k < 3; k++) {
                const double *a = anch + 3 * i;
                double q = M1[4 * k] * a[0] + M1[4 * k + 1] * a[1] + M1[4 * k + 2] * a[2] + M1[4 * k + 3];
                p[k] += (q - p[k]) * hold[i];
            }
            for (int k = 0; k < 3; k++) L[k] = Mi[4 * k] * p[0] + Mi[4 * k + 1] * p[1] + Mi[4 * k + 2] * p[2] + Mi[4 * k + 3];
            double d = at(&g, L, N) - thick;
            if (d >= 0) continue;
            if (-d > out[0]) out[0] = -d;
            for (int k = 0; k < 3; k++) A[k] = M1[4 * k] * N[0] + M1[4 * k + 1] * N[1] + M1[4 * k + 2] * N[2];
            for (int k = 0; k < 3; k++) p[k] -= d * A[k];
            /* where the rubber has carried the old place of this point */
            double o[3], q[3], mv[3], mn = 0, lt = 0;
            for (int k = 0; k < 3; k++) L[k] = Mi[4 * k] * p[0] + Mi[4 * k + 1] * p[1] + Mi[4 * k + 2] * p[2] + Mi[4 * k + 3];
            for (int k = 0; k < 3; k++) q[k] = M0[4 * k] * L[0] + M0[4 * k + 1] * L[1] + M0[4 * k + 2] * L[2] + M0[4 * k + 3];   /* this rubber point one step ago */
            for (int k = 0; k < 3; k++) { o[k] = old[3 * i + k] + (p[k] - q[k]); mv[k] = p[k] - o[k]; mn += mv[k] * A[k]; }
            for (int k = 0; k < 3; k++) { mv[k] -= mn * A[k]; lt += mv[k] * mv[k]; }
            lt = sqrt(lt) + 1e-12;
            double f = grip * (-d + 9.81 * h * h * 3) / lt;
            if (f < FILM) f = FILM;
            if (f > 1) f = 1;
            for (int k = 0; k < 3; k++) p[k] -= mv[k] * f;
        }
    }
    double c[3] = {0, 0, 0};
    for (int i = 0; i < n; i++) for (int k = 0; k < 3; k++) { V[3 * i + k] = (P[3 * i + k] - old[3 * i + k]) / h; c[k] += V[3 * i + k] / n; }
    for (int i = 0; i < n; i++) {
        double s = 0; for (int k = 0; k < 3; k++) { double q = V[3 * i + k] - c[k]; s += q * q; }
        s = sqrt(s);
        if (s > vmax) for (int k = 0; k < 3; k++) V[3 * i + k] = c[k] + (V[3 * i + k] - c[k]) * vmax / s;
    }
    memcpy(vq, V, sizeof(double) * 3 * n);
    for (int r = 0; r < rs; r++) for (int j = 0; j < cs; j++) {
        int i = r * cs + j, a = r * cs + (j + 1) % cs, b = r * cs + (j + cs - 1) % cs, u = (r ? r - 1 : 0) * cs + j, d = (r < rs - 1 ? r + 1 : r) * cs + j;
        if (w[i] <= 0) continue;
        for (int k = 0; k < 3; k++) V[3 * i + k] += ((vq[3 * a + k] + vq[3 * b + k] + vq[3 * u + k] + vq[3 * d + k]) * .25 - vq[3 * i + k]) * calm;
    }
}
