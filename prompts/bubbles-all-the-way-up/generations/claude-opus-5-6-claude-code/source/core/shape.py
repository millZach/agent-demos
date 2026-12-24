"""Turns the movement (sim.py) into surfaces: beads and strands as ONE melting surface (a distance field, meshed), the skins of the twelve balls, the hole in the skin that closes in front of the lens,
and the light every point of a skin gets from the beads inside it. numpy + numba, no Blender.

frame(S, t) -> dict of arrays: honey (hv vertices, hq quads, hvel velocity, hheat, hthick), beads (x y z r), skins (sv, sq, svel, slight = light from inside, light from the neighbours, how murky; srest = where textures hang; sbend = 1 on a skin with two sheets), the roll at the edge of the hole (rv, rq, rvel, rgirth)"""
import math, os, sys
import numpy as np, numba as nb
from sim import *
import cluster as cl
F64 = nb.float64
_j = nb.njit(fastmath=True, cache=True)
@_j
def smin(a, b, k):
    h = max(k - abs(a - b), 0.) / k; return min(a, b) - h * h * h * k / 6.
@_j
def smax(a, b, k): return -smin(-a, -b, k)
@_j
def seg(x, y, z, A, i):
    """distance to a piece of strand between node i and i + 1 (x y z r), and how far along"""
    ax, ay, az, ra = A[i, 0], A[i, 1], A[i, 2], A[i, 3]; bx, by, bz = A[i + 1, 0] - ax, A[i + 1, 1] - ay, A[i + 1, 2] - az; px, py, pz = x - ax, y - ay, z - az; l = bx * bx + by * by + bz * bz + 1e-12; h = min(max((px * bx + py * by + pz * bz) / l, 0.), 1.)
    px -= bx * h; py -= by * h; pz -= bz * h; return math.sqrt(px * px + py * py + pz * pz) - (ra + (A[i + 1, 3] - ra) * h), h
@_j
def strand(x, y, z, A):
    d = 9.; j = 0; hh = 0.
    for i in range(A.shape[0] - 1):
        e, h = seg(x, y, z, A, i)
        if e < d: d = e; j = i; hh = h
    n = A.shape[0]; r0, r1, r2, r3 = A[max(j - 1, 0), 3], A[j, 3], A[j + 1, 3], A[min(j + 2, n - 1), 3]; lin = r1 + (r2 - r1) * hh                         # the thickness must change smoothly, or every node shows as a crease
    return d + lin - .5 * (2 * r1 + (r2 - r0) * hh + (2 * r0 - 5 * r1 + 4 * r2 - r3) * hh * hh + (3 * r1 - r0 - 3 * r2 + r3) * hh * hh * hh), j, hh
@_j
def honey(x, y, z, Q, B, kn):
    """Q[4, n, 4] strands (0a, 1, 2, 0b), B[5, 4] beads, kn (x y z r) the knot"""
    ux, uy, uz = (x - kn[0]) / kn[3], (y - kn[1]) / kn[3], (z - kn[2]) / kn[3]; d = (math.sqrt(ux * ux + uy * uy + uz * uz) - 1) * kn[3]
    if kn[4] > 0 and d < .15: d -= kn[4] * kn[3] * (.20 * math.sin(1.7 * ux + 2.1 * uy + .6) * math.sin(1.9 * uz - 1.1 * ux + 1.3) + .11 * math.sin(3.7 * uy - 2.3 * uz) * math.sin(3.1 * ux + 1.7 * uy + 2.)) * math.exp(-max(d, 0.) / .05)
    for k in range(3): d = smin(d, strand(x, y, z, Q[k])[0], .10)
    d = smin(d, strand(x, y, z, Q[3])[0], .006)
    for j in range(5):
        if B[j, 3] > .0101: d = smin(d, math.sqrt((x - B[j, 0]) ** 2 + (y - B[j, 1]) ** 2 + (z - B[j, 2]) ** 2) - B[j, 3], .55 * B[j, 3])
    return d
@nb.njit(fastmath=True, parallel=True, cache=True)
def fill(nx, ny, nz, lo, h, Q, B, kn):
    F = np.empty((nx, ny, nz), np.float32); S = 6; bx, by, bz = (nx + S - 1) // S, (ny + S - 1) // S, (nz + S - 1) // S; R = h * S * .87
    for q in nb.prange(bx * by * bz):
        i, j, k = q // (by * bz), (q // bz) % by, q % bz; c = honey(lo[0] + h * (i * S + S * .5), lo[1] + h * (j * S + S * .5), lo[2] + h * (k * S + S * .5), Q, B, kn); far = abs(c) > R * 1.15 + h
        for a in range(i * S, min(i * S + S, nx)):
            for b in range(j * S, min(j * S + S, ny)):
                for e in range(k * S, min(k * S + S, nz)): F[a, b, e] = c if far else honey(lo[0] + h * a, lo[1] + h * b, lo[2] + h * e, Q, B, kn)
    return F
@nb.njit(cache=True)
def nets(F, lo, h):
    """surface nets: one point per cell the surface runs through, one quad per crossed edge"""
    nx, ny, nz = F.shape; I = np.full((nx - 1, ny - 1, nz - 1), -1, np.int32); V = [];
    for i in range(nx - 1):
        for j in range(ny - 1):
            for k in range(nz - 1):
                s = 0
                for c in range(8):
                    if F[i + (c & 1), j + ((c >> 1) & 1), k + (c >> 2)] < 0: s += 1
                if s == 0 or s == 8: continue
                x = y = z = 0.; n = 0
                for c in range(8):
                    a = F[i + (c & 1), j + ((c >> 1) & 1), k + (c >> 2)]
                    for m in range(3):
                        if c & (1 << m): continue
                        e = c | (1 << m); b = F[i + (e & 1), j + ((e >> 1) & 1), k + (e >> 2)]
                        if (a < 0) != (b < 0): u = a / (a - b); x += (c & 1) + (u if m == 0 else 0.); y += ((c >> 1) & 1) + (u if m == 1 else 0.); z += (c >> 2) + (u if m == 2 else 0.); n += 1
                I[i, j, k] = len(V); V.append((lo[0] + h * (i + x / n), lo[1] + h * (j + y / n), lo[2] + h * (k + z / n)))
    q = []
    for i in range(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                a = F[i, j, k] < 0
                if a != (F[i + 1, j, k] < 0): t = (I[i, j - 1, k - 1], I[i, j, k - 1], I[i, j, k], I[i, j - 1, k]); q.append(t if a else (t[3], t[2], t[1], t[0]))
                if a != (F[i, j + 1, k] < 0): t = (I[i - 1, j, k - 1], I[i - 1, j, k], I[i, j, k], I[i, j, k - 1]); q.append(t if a else (t[3], t[2], t[1], t[0]))
                if a != (F[i, j, k + 1] < 0): t = (I[i - 1, j - 1, k], I[i, j - 1, k], I[i, j, k], I[i - 1, j, k]); q.append(t if a else (t[3], t[2], t[1], t[0]))
    return V, q
@nb.njit(fastmath=True, parallel=True, cache=True)
def finish(V, Q, B, kn, QV, BV, hot):
    """puts the points exactly on the surface and gives them speed, heat and thickness"""
    n = len(V); vel = np.zeros((n, 3), np.float32); heat = np.zeros(n, np.float32); th = np.zeros(n, np.float32); side = np.zeros(n, np.float32); e = 1e-3
    for i in nb.prange(n):
        x, y, z = V[i, 0], V[i, 1], V[i, 2]
        for r in range(3):
            f = honey(x, y, z, Q, B, kn); gx = (honey(x + e, y, z, Q, B, kn) - f) / e; gy = (honey(x, y + e, z, Q, B, kn) - f) / e; gz = (honey(x, y, z + e, Q, B, kn) - f) / e; g = gx * gx + gy * gy + gz * gz + 1e-9; s = max(-.01, min(.01, f)) / g; x -= gx * s; y -= gy * s; z -= gz * s
        V[i, 0] = x; V[i, 1] = y; V[i, 2] = z; W = 0.; cold = 1.; vx = vy = vz = 0.; tt = 0.
        for k in range(4):
            d, j, h = strand(x, y, z, Q[k]); w = math.exp(-max(d, 0.) / .02); W += w; vx += w * (QV[k, j, 0] * (1 - h) + QV[k, j + 1, 0] * h); vy += w * (QV[k, j, 1] * (1 - h) + QV[k, j + 1, 1] * h); vz += w * (QV[k, j, 2] * (1 - h) + QV[k, j + 1, 2] * h); tt += w * (Q[k, j, 3] * (1 - h) + Q[k, j + 1, 3] * h)
        for j in range(5):
            if B[j, 3] > .0101:
                d = math.sqrt((x - B[j, 0]) ** 2 + (y - B[j, 1]) ** 2 + (z - B[j, 2]) ** 2) - B[j, 3]; w = math.exp(-max(d, 0.) / .02); W += w; vx += w * BV[j, 0]; vy += w * BV[j, 1]; vz += w * BV[j, 2]; tt += w * B[j, 3]; cold *= 1 - hot[j] * math.exp(-(max(d, 0.) / .085) ** 1.3)
        W += 1e-9; vel[i, 0] = vx / W; vel[i, 1] = vy / W; vel[i, 2] = vz / W; heat[i] = 1 - cold; th[i] = tt / W
        g = math.sqrt(gx * gx + gy * gy + gz * gz) + 1e-9; s = 0.
        for j in range(5):
            if B[j, 3] > .0101: ax, ay, az = B[j, 0] - x, B[j, 1] - y, B[j, 2] - z; r2 = ax * ax + ay * ay + az * az + 1e-9; s += (B[j, 3] / .21) ** 2 * .030 / (r2 + .02) * max(0., .25 + .75 * (ax * gx + ay * gy + az * gz) / g / math.sqrt(r2))
        side[i] = s
    return vel, heat, th, side

def fine(X, r, n=4):
    """more nodes on a strand, smooth in between"""
    m = len(X); u = np.linspace(0, m - 1, (m - 1) * n + 1); i = np.clip(u.astype(int), 0, m - 2); f = (u - i)[:, None]; P = np.r_[[2 * X[0] - X[1]], X, [2 * X[-1] - X[-2]]]; a, b, c, d = P[i], P[i + 1], P[i + 2], P[i + 3]
    return np.c_[.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3), (lambda R: .5 * (2 * R[i + 1] + (R[i + 2] - R[i]) * f[:, 0] + (2 * R[i] - 5 * R[i + 1] + 4 * R[i + 2] - R[i + 3]) * f[:, 0] ** 2 + (3 * R[i + 1] - R[i] - 3 * R[i + 2] + R[i + 3]) * f[:, 0] ** 3))(np.r_[r[0], r, r[-1]])]
def parts(S, t):
    q = S.at(t); return np.array([fine(q["string"][k], q["srad"][k]) for k in (0, 1, 2, 3)]), np.c_[q["bead"], q["brad"]], np.r_[q["knot"], .085, float(sm(t, 7.2, 8.0))], q
GIVEN, GONE = 7.13, 8.1                                          # the pair belongs to bubble 1 from GIVEN on (it touches neither at that moment); from GONE on all bubbles are made the same way (core/cluster.py)
def melt(now, before, after, d, h):
    Q, B, kn = now[:3]; QV, BV = (after[0] - before[0])[..., :3] / (2 * d), (after[1] - before[1])[:, :3] / (2 * d); live = B[:, 3] > .0101; al = np.r_[Q.reshape(-1, 4), B[live]]; al = al[al[:, 0] < 40]; lo = (al[:, :3] - al[:, 3:]).min(0) - 5 * h - .03; hi = (al[:, :3] + al[:, 3:]).max(0) + 5 * h + .03; n = np.ceil((hi - lo) / h).astype(int) + 1
    F = fill(*n, lo, h, Q, B, kn); V, q_ = nets(F, lo, h); V32 = np.array(V); vel, heat, th, side = finish(V32, Q, B, kn, QV, BV, np.ones(5)); return V32.astype(np.float32), np.array(q_, np.int32), vel, heat, th, side
def ours(S, t, whole):
    """our own trio, and the pair until bubble 1 has it (whole = the pair still belongs here)"""
    Q, B, kn, q = parts(S, t)
    if not whole: Q[3] = (60, 60, 60, 1e-4); B[[0, 4]] = (0, 0, 0, .01)
    k = float(sm(t, 7.3, 7.9))
    if k > 0:                                                    # between flat walls there is less room: the beads are kept off them, the cords follow
        n, dd, _ = cl.planes(q["ball"], RAD, 0); live = [1, 2, 3]; new = cl.inside(B[live, :3], B[live, 3], n, dd) - B[live, :3]
        for j, m in zip(live, new): u = np.linspace(0, 1, Q.shape[1])[:, None]; B[j, :3] += m * k; Q[{1: 1, 2: 2, 3: 0}[j], :, :3] += m * k * u
    k = float(sm(t, 8.35, 9.15)); m = 1 - .55 * k; Q[:3, :, :3] *= m; B[1:4, :3] *= m; kn = np.r_[kn[:3] * m, kn[3] * (1 - .25 * float(sm(t, 7.4, 8.2))), kn[4]]                # far away the three run together
    return Q, B, kn
def theirs(S, t, i, pair):
    if not pair: return cl.strings(i, t, lambda t: (S.at(t)["ball"], RAD))
    Q, B, _, _ = parts(S, t); return cl.strings(i, t, lambda t: (S.at(t)["ball"], RAD), (B[0], B[4], Q[3]))
def honey_mesh(S, t, h, others, mesh=True):
    d = 1 / 480; whole = t < GIVEN; pair = GIVEN <= t < GONE; a = ours(S, t, whole); B = np.full((N, 5, 4), .01, np.float32); B[0] = a[1]; T = {i: theirs(S, t, i, pair and i == 1) for i in others}
    for i in others: B[i] = T[i][1]
    if not mesh: return None, B
    b, c = (a if t - d < SNAP <= t + d else ours(S, t - d, whole)), ours(S, t + d, whole); one = lambda x, i, seed, light: (*x, np.full(len(x[0]), i, np.int8), seed, light)                      # do not smear over the snap
    h = min(h, .036); fade = (1 + .15 * float(sm(t, 7.4, 8.2))) * (1 - float(sm(t, 9.65, 9.95))); glow = lambda V, i: (lambda w: (w * cl.breath(i, t)[None]).sum(1) / w.sum(1))(np.exp(-np.maximum(np.linalg.norm(V[:, None] - B[i][None, :, :3], axis=2) - B[i][None, :, 3], 0) / .05) * (B[i][None, :, 3] > .0101) + 1e-9); x = melt(a, b, c, d, h); out = [one(x, 0, np.zeros(len(x[0]), np.float32), (fade * glow(x[0], 0)).astype(np.float32))]                  # far away the beads go over into the soft light of the halo
    for i in others:
        k = cl.wake(i, t)
        if k < .004: continue
        x = melt(T[i], theirs(S, t - d, i, pair and i == 1), theirs(S, t + d, i, pair and i == 1), d, min(max(h * 1.4, .014), .036)); n = len(x[0]); w = np.zeros(n)
        if pair and i == 1: near = lambda js: np.min([np.linalg.norm(x[0] - B[1, j, :3], axis=1) - B[1, j, 3] for j in js], 0); w = 1 - sm(near((0, 4)) - near((1, 2, 3)), -.14, .14)                      # the pair keeps its own streaks and its full light, and hands them over as it melts
        out.append(one(x, i, (i * (1 - w)).astype(np.float32), ((k + (1 - k) * w) * fade * glow(x[0], i)).astype(np.float32)))
    return cl.join(out), B

# ---------------------------------------------------------------- skins
@_j
def leg(l, c): return (1.5 * c * c - .5) if l == 0 else (2.5 * c * c * c - 1.5 * c) if l == 1 else (4.375 * c ** 4 - 3.75 * c * c + .375) if l == 2 else math.exp((c - 1) * 9.)         # 3 = a dent in one place
KIND = np.array([0, 0, 0, 0, 1, 1, 1, 2, 2, 3])
@_j
def skin(x, y, z, c, R, ax, am, kind, bl, k, pl, npl, kp):
    """distance to the skin of one ball: a trembling ball, pushed out by the beads bl (x y z r), pressed flat where it touches another one (planes pl: nx ny nz d)"""
    px, py, pz = x - c[0], y - c[1], z - c[2]; r = math.sqrt(px * px + py * py + pz * pz) + 1e-9; s = 1.
    for m in range(len(kind)): s += am[m] * leg(kind[m], (px * ax[m, 0] + py * ax[m, 1] + pz * ax[m, 2]) / r)
    d = r - R * s
    for i in range(npl): d = smax(d, px * pl[i, 0] + py * pl[i, 1] + pz * pl[i, 2] - pl[i, 3], kp)
    for j in range(bl.shape[0]):
        if bl[j, 3] > 0: d = smin(d, math.sqrt((x - bl[j, 0]) ** 2 + (y - bl[j, 1]) ** 2 + (z - bl[j, 2]) ** 2) - bl[j, 3], k)
    return d
@nb.njit(fastmath=True, parallel=True, cache=True)
def rays(D, iso, c, R, ax, am, kind, bl, k, pl, npl, kp):
    """how far the skin is from the middle, in every direction D"""
    out = np.empty(len(D))
    for i in nb.prange(len(D)):
        r = 1.75
        for q in range(40):
            f = skin(c[0] + D[i, 0] * r, c[1] + D[i, 1] * r, c[2] + D[i, 2] * r, c, R, ax, am, kind, bl, k, pl, npl, kp) + iso; r -= f * .9
            if abs(f) < 1e-5: break
        out[i] = r
    return out
@nb.njit(fastmath=True, parallel=True, cache=True)
def fill_skin(nx, ny, nz, lo, h, c, R, ax, am, kind, bl, k, pl, npl, kp):
    F = np.empty((nx, ny, nz), np.float32)
    for i in nb.prange(nx):
        for j in range(ny):
            for q in range(nz): F[i, j, q] = skin(lo[0] + h * i, lo[1] + h * j, lo[2] + h * q, c, R, ax, am, kind, bl, k, pl, npl, kp)
    return F
@nb.njit(fastmath=True, parallel=True, cache=True)
def onto(V, iso, c, R, ax, am, kind, bl, k, pl, npl, kp):
    e = 2e-3
    for i in nb.prange(len(V)):
        for r in range(4):
            x, y, z = V[i]; f = skin(x, y, z, c, R, ax, am, kind, bl, k, pl, npl, kp); gx = (skin(x + e, y, z, c, R, ax, am, kind, bl, k, pl, npl, kp) - f) / e; gy = (skin(x, y + e, z, c, R, ax, am, kind, bl, k, pl, npl, kp) - f) / e; gz = (skin(x, y, z + e, c, R, ax, am, kind, bl, k, pl, npl, kp) - f) / e; s = max(-.02, min(.02, f + iso)) / (gx * gx + gy * gy + gz * gz + 1e-9); V[i, 0] -= gx * s; V[i, 1] -= gy * s; V[i, 2] -= gz * s

def ball_grid(axis, nu, nv, a=0., t=0.):
    """directions on a ball, pole on `axis`, with a hole of angular radius a there, a little uneven like the edge of a torn film"""
    w = nrm(np.asarray(axis, float)); e = nrm(np.cross(w, [.3, .2, .9])); g = np.cross(w, e); th = a + (math.pi - a) * np.linspace(0, 1, nv + 1); ph = 2 * np.pi * np.arange(nu) / nu; torn = .15 * np.sin(2 * ph + 1.1 + 2.3 * t) + .09 * np.sin(3 * ph - 3.1 * t) + .018 * np.sin(7 * ph + 5 * t); T_ = th[:, None] + (a * torn[None] * np.exp(-(th[:, None] - a) / .10) if a > 2e-3 else 0.); T_ = np.broadcast_to(T_, (nv + 1, nu))[:, :, None]; D = np.sin(T_) * (np.cos(ph)[None, :, None] * e + np.sin(ph)[None, :, None] * g) + np.cos(T_) * w
    i, j = np.meshgrid(np.arange(nv), np.arange(nu), indexing="ij"); q = np.stack([i * nu + j, (i + 1) * nu + j, (i + 1) * nu + (j + 1) % nu, i * nu + (j + 1) % nu], -1).reshape(-1, 4); return D.reshape(-1, 3), q.astype(np.int32), np.repeat(th, nu)

def light(P, N, lamps):
    """light that comes through the skin at P from the lamps (x y z strength) behind it"""
    L = np.zeros(len(P))
    for x, y, z, s in lamps: d = P - (x, y, z); r2 = (d ** 2).sum(1); L += s * np.clip(((d * N).sum(1) / np.sqrt(r2 + 1e-9)) * .85 + .15, 0, None) / (r2 + .045)
    return L

def _pass():
    a, b = 4., 5.2
    for _ in range(40): m = (a + b) / 2; a, b = (m, b) if path.distance("core", m) < 1 else (a, m)
    return a
PASS = _pass()                                                   # the moment the lens goes through the skin (about 4.52 s)
FILM = curve([(-.10, 2.2), (-.02, 1.65), (.02, 1.36), (.05, 1.17), (.10, .96), (.15, .79), (.20, .64), (.25, .50), (.30, .37), (.35, .25), (.40, .14), (.44, .055), (.475, .0), (9, 0)])         # where the edge of the skin stands in the picture (1 = at the side, 1.15 = in the corner): it comes in from all round and closes evenly
GAP = curve([(-.12, -.13), (-.05, -.045), (-.015, -.010), (.0, .001), (.03, .010), (.06, .018), (.09, .030), (.11, .050)])                           # how far the edge is from the lens while the wet skin still clings to it
BACK = curve([(.11, float(path.distance("core", PASS + .11) - 1 - GAP(.11))), (.145, .0), (.185, -.105), (.225, -.125), (.30, -.080), (.42, -.012), (.54, .032), (.66, .017), (.79, -.010), (.93, .004), (1.1, 0), (9, 0)])         # then it lets go, springs back and swings out
WET = curve([(-1, 1.), (.21, 1.), (.26, .72), (.31, .30), (.345, .08), (.37, .02), (.40, .0), (9, .0)])                           # the wet edge thins out and is gone before the hole is small, or it looks like a scab on the knot
def hole(t):
    """the hole the lens leaves in our skin: angular radius (0 = closed), how far its edge is drawn out (+) or sprung back (-), how thick the edge is"""
    u = t - PASS
    if u < -.12 or u > .475: return (0. if u > 0 else .10), (float(BACK(u)) if u > 0 else 0.), .0004
    # the first part of q is the opening of the lens itself (4.2 as in place.py): the film may only touch its rim
    D, w = path.distance("core", t), path.width("core", t); out = D - 1 - float(GAP(u)) if u < .11 else float(BACK(u)); g = max(D - 1 - out, 0.)
    thick = (min(.0085 * g, .005) + .0004) * WET(u); q = (path.aperture(t) * w / 2 / 4.2 * 1.15 + thick * 1.6) * float(1 - sm(u, .15, .40)) + float(FILM(u)) * w / 2 / D * g; return q, out, thick * float(.15 + .85 * sm(q, 0., .02))

CALM = ((7.2, 7.75), (7.75, 8.08))                                # when the trembling of our skin and of bubble 1 dies away: pressed together they tremble as one (cluster.warp)
def calm(i, t): return 1 - float(sm(t, *(CALM[i] if i < 2 else (7.2, 8.0))))
DENT = curve([(-1, 0), (.02, 0), (.10, .055), (.17, .105), (.26, .060), (.35, -.022), (.45, .010), (.56, 0), (9, 0)])      # behind the swallowed pair the skin falls in, closes and swings out
ENTRY = {}
def pieces(S, i, t):
    """everything that shapes the skin of our bubble (0) or of the one that swallows (1)"""
    q = S.at(t); given = t >= GIVEN; pl = np.zeros((N - 1, 4)); n = 0; c = q["ball"]
    for j in range(N):
        if j == i: continue
        v = c[j] - c[i]; l = np.linalg.norm(v)
        if l < RAD[i] + RAD[j] + .25: pl[n] = (*(v / l), (l * l + RAD[i] ** 2 - RAD[j] ** 2) / (2 * l) - .002); n += 1
    m = .058; B, rb = q["bead"], q["brad"]; bl = np.zeros((9, 4)); am = np.r_[q["mode"][i] * calm(i, t), 0.]; ax = np.r_[S.axes[i], [OUT]]
    if i == 1 and given: B, rb = (lambda x: (x[:, :3], x[:, 3]))(theirs(S, t, 1, True)[1])
    pair = np.array([(*(B[0] * (1 - w) + B[4] * w), (rb[0] * (1 - w) + max(rb[4], .06) * w) + m) for w in (0, .5, 1)])
    if i == 0:
        live = [1, 2, 3] if t >= SNAP else [0, 1, 2]; soft = 1 - .9 * float(sm(t, 7.3, 7.9))
        for k in live: bl[k] = (*B[k], (rb[k] + m) * soft) if rb[k] > .05 else (0, 0, 0, 0)
        if SNAP <= t and not given:
            bl[4:7] = pair; bl[5, 3] = min(pair[0, 3], pair[2, 3]) * .97
            nk = float(curve([(6.3, 0), (6.62, .02), (6.78, .125), (6.88, .080), (6.96, .022), (7.0, 0.), (12, 0)])(t))                         # the little neck while it slips out
            if nk > .004: e = B[4] - OUT * .10; bl[7] = (*(OUT * (.45 * np.linalg.norm(e) + .55)), nk); bl[8] = (*(OUT * (.75 * np.linalg.norm(e) + .25)), nk * .9)
    elif given:
        bl[4:7] = pair; bl[:, 3] *= float(1 - sm(t, SWALLOW + .10, SWALLOW + .30) * .9)
        if not ENTRY: x = S.at(SWALLOW); ENTRY[1] = nrm((x["bead"][0] + x["bead"][4]) / 2 - x["ball"][1])
        ax[9] = ENTRY[1]; am[9] = -float(DENT(t - SWALLOW))
    return dict(c=c[i].copy(), R=float(RAD[i]), ax=ax, am=am, kind=KIND, bl=bl, k=.20, pl=pl, npl=n, kp=.16 - .14 * float(sm(t, *((7.2, 7.9) if i == 0 else (7.45, 8.0)))))
def wobble(S):
    def f(i, D, t):
        k = calm(i, t); m = S.at(t)["mode"][i]; c = D @ S.axes[i].T; return k * ((1.5 * c[:, :4] ** 2 - .5) @ m[:4] + (2.5 * c[:, 4:7] ** 3 - 1.5 * c[:, 4:7]) @ m[4:7] + (4.375 * c[:, 7:] ** 4 - 3.75 * c[:, 7:] ** 2 + .375) @ m[7:]) if k > 0 else 0.
    return f
def walls(V, i, C):
    """how far each point lies on a flat wall, how near to a seam, and which neighbour is behind it"""
    n, dd, j = cl.planes(C, RAD, i)
    if not len(j): return np.zeros(len(V)), np.zeros(len(V)), np.full(len(V), -1)
    e = (V - C[i]) @ n.T - dd; k = e.argmax(1); e = e.max(1); f = sm(e, -.030, -.006); return f, np.exp(-((e - (np.linalg.norm(V - C[i], axis=1) - RAD[i])) / .045) ** 2), np.where(f > .5, j[k], -1)
def meshed(A, A0, A1, iso=0., h=.030):
    """a skin with a neck: meshed like the honey"""
    al = np.r_[[(*A["c"], A["R"] * 1.14)], A["bl"][A["bl"][:, 3] > 0]]; lo = (al[:, :3] - al[:, 3:]).min(0) - 3 * h; hi = (al[:, :3] + al[:, 3:]).max(0) + 3 * h; n = np.ceil((hi - lo) / h).astype(int) + 1; V, Q = nets(fill_skin(*n, lo, h, *A.values()) + np.float32(iso), lo, h); V = np.array(V); onto(V, iso, *A.values())
    V0, V1 = V.copy(), V.copy(); onto(V0, iso, *A0.values()); onto(V1, iso, *A1.values()); return V, np.array(Q, np.int32), V0, V1
def swallower(S, t, lamp):
    """bubble 1 while it takes the pair in, as a skin for cluster.frame"""
    d = 1 / 480; C = S.at(t)["ball"]; V, Q, V0, V1 = meshed(*(pieces(S, 1, x) for x in (t, t - d, t + d))); f, e, j = walls(V, 1, C); Q = Q[~(j[Q] == 0).all(1)]; return V, Q, (V1 - V0) / (2 * d), np.c_[cl.lamps(V, lamp), f, e], cl.rest(1, nrm(V - C[1]), t), np.repeat(cl.TILT[1][None], len(V), 0), np.full(len(V), cl.GLINT[1])

def skins(S, t, lamp, roll=None):
    """our own skin until GONE: one sheet, from 5.6 s two that bend the light"""
    q = S.at(t); d = 1 / 480; a = screen(t)[2]; out = []; C = q["ball"]; given = t >= GIVEN; A, A0, A1 = (pieces(S, 0, x) for x in (t, t - d, t + d)); busy = 6.45 < t < GIVEN; hk = hole(t)[0]
    for sheet in ((0, 1) if t >= SHELL else (0,)):
        iso = THICK * sheet
        if busy: V, Q, V0, V1 = meshed(A, A0, A1, iso); th = np.ones(len(V))
        else:
            hl, fl, ed = hole(t); nu, nv = 224, 144; D, Q, th = ball_grid(-a, nu, nv, max(hl, 1e-3), t); f = lambda A, s, e: A["c"] + D * (rays(D, iso, *A.values()) + e * np.exp(-(s / .30) ** 2))[:, None]
            hl0, fl0, _ = hole(t - d); hl1, fl1, _ = hole(t + d); V, V0, V1 = f(A, th, fl), f(A0, th, fl0), f(A1, th, fl1); lat = (hl1 - hl0) * np.exp(-(th / .5) ** 2) / 2; side = nrm(D + a * (D @ a)[:, None] + 1e-9); V0 -= side * lat[:, None]; V1 += side * lat[:, None]
            if hl > 0 and roll is not None:                      # the wet edge of the hole: a thick roll of glass with drops running round in it
                nr = 20; ring = V[:nu]; o = nrm(ring - V[nu:2 * nu]); up = nrm(ring); w = np.linspace(0, 2 * np.pi, nr, endpoint=False); x = np.arange(nu) / nu * 2 * np.pi; fat = lambda t: 1 + .34 * np.sin(3 * x + 1 + 3 * t) * np.sin(2 * x - 2.1 * t) + .30 * np.sin(5 * x - 4 * t) ** 3
                tube = lambda r0, e, t: np.concatenate([r0 + (o * math.cos(y) + up * math.sin(y)) * (e * fat(t))[:, None] for y in w]); gi, gj = np.meshgrid(np.arange(nr), np.arange(nu), indexing="ij"); QT = np.stack([gi * nu + gj, gi * nu + (gj + 1) % nu, ((gi + 1) % nr) * nu + (gj + 1) % nu, ((gi + 1) % nr) * nu + gj], -1).reshape(-1, 4).astype(np.int32)
                T = tube(ring, ed, t); fn = np.cross(T[QT[:, 2]] - T[QT[:, 0]], T[QT[:, 3]] - T[QT[:, 1]]); QT = QT if (fn * (T[QT].mean(1) - np.tile(ring, (nr, 1))[QT[:, 0]])).sum() > 0 else QT[:, ::-1]; roll.update(rv=T.astype(np.float32), rq=QT.astype(np.int32), rvel=((tube(V1[:nu], hole(t + d)[2], t + d) - tube(V0[:nu], hole(t - d)[2], t - d)) / (2 * d)).astype(np.float32), rgirth=np.tile(ed * fat(t), nr).astype(np.float32))
        N_ = np.zeros_like(V); fn = np.cross(V[Q[:, 2]] - V[Q[:, 0]], V[Q[:, 3]] - V[Q[:, 1]]); [np.add.at(N_, Q[:, k], fn) for k in range(4)]; N_ = nrm(N_); s_ = np.sign(((V - A["c"]) * N_).sum(1).mean()); N_ *= s_                  # N_ points outwards on both sheets
        if (s_ < 0) != (sheet == 1): Q = Q[:, ::-1]
        lamps = [(*q["bead"][k], .085 * (q["brad"][k] / .23) ** 2) for k in range(5) if q["brad"][k] > .0101 and not (given and k in (0, 4))]; L = light(V, N_, lamps); near = [(*C[j], .10 * cl.wake(j, t)) for j in range(1, N)]; E = light(V, -N_, near); murk = np.zeros(len(V))
        if hk > 0: wet = float(WET(t - PASS)); murk = np.maximum(murk, .16 * wet * np.exp(-np.clip(th - hk, 0, None) / .16)); L = L + .10 * wet * np.exp(-np.clip(th - hk, 0, None) / .12)                          # light runs along inside the wet edge
        fl, ed_, _ = walls(V, 0, C) if t > 7. else (np.zeros(len(V)),) * 3; out.append((V, Q, (V1 - V0) / (2 * d), np.c_[L, E, murk], cl.rest(0, nrm(V - A["c"]), t), np.full(len(V), 1. if t >= SHELL else 0.), np.c_[cl.lamps(V, lamp), fl, ed_], np.full(len(V), float(sheet))))
    return cl.join(out)
SHELL, THICK = 5.6, .045                                         # from when on our skin has two sheets (before that nest lies between our layers and nothing may bend), and how thick it is

def frame(S, t):
    w = path.width("core", t); h = max(.0085 * min(1., max(w / 1.1, .42) ** .5), w / 2560 * 5); r = {}; roll = {}; at = lambda t: (S.at(t)["ball"], RAD); swallows = GIVEN <= t < GONE; put = lambda names, x: r.update(zip(names, x))
    m, r["beads"] = honey_mesh(S, t, h, range(1, N) if t > 6.1 else [], w < 190); lamp = cl.beads(r["beads"], t)
    if m: put(("hv", "hq", "hvel", "hheat", "hthick", "hside", "hball", "hseed", "hwake"), m)
    if t < GONE: put(("sv", "sq", "svel", "slight", "srest", "sbend", "sfilm", "sinner"), skins(S, t, lamp, roll)); r.update(roll)
    if w < 1900: r.update(cl.frame(at, t, w, range(N) if t >= GONE else range(2 if swallows else 1, N), r["beads"], screen(t)[2], wobble(S), [swallower(S, t, lamp)] if swallows else []))
    return {k: (v.astype(np.float32) if v.dtype == np.float64 else v) for k, v in r.items()}

if __name__ == "__main__":
    """python shape.py <folder> <frames a second> <how many files may wait there> frame frame ...      writes <folder>/<frame>.npz and stays only a few pictures ahead of the one who reads and deletes them; ends when that one ends"""
    import glob, keep, time; o, fps, ahead, fr = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), [int(x) for x in sys.argv[4:]]; S = Sim(); boss = os.getppid()
    for f in fr:
        while len(glob.glob(f"{o}/*.npz")) >= ahead:
            if os.getppid() != boss: sys.exit()
            time.sleep(.1)
        t_ = time.time(); r = frame(S, f / fps); n = keep.save(f"{o}/{f:05d}.npz", r); print(f"shape {f} {time.time() - t_:.2f} s, honey {len(r.get('hv', []))}, skins {len(r.get('sv', []))}, {n / 1e6:.2f} MB", flush=True)
