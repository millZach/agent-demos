"""The mat of moss is cut into pieces and torn by the rising hand. Own solver, numbers only (no Blender).
    venv/bin/python heron_tear_sim.py dump.npz tear.npz [quick]
Each piece ('cell', 5 to 15 cm) is a stiff cluster of small balls. Cells hang together in clods by many short bonds that
stretch a little and break; other bonds hold them to the steel and to the soil below. The hand is moved by heron_move.
Everything that moves afterwards (roots, grit) is worked out from this result in heron_tear_fine.py."""
import json, math, os, sys, time
import numpy as np, numba as nb
from scipy.spatial import cKDTree
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), 'move'))
import heron_move as hm
T00 = time.time()
nb.set_num_threads(min(12, nb.config.NUMBA_NUM_THREADS))
say = lambda *a: print(f'[tear {time.time() - T00:5.1f}s]', *a, flush=True)
F0, F1, SUB = 1201, 1500, 16                                      # pictures, steps per picture
START, TEAR = 20.12, 20.75
CX, CY = -22., -22.
rows = lambda N: N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)

_r = np.random.default_rng(5); _perm = _r.permutation(256); _perm = np.concatenate([_perm] * 3); _val = _r.uniform(-1, 1, 256)


def noise(P, f, s=0):
    """Smooth random numbers -1..1 at points (..., 3) or (..., 2), f = waves per metre."""
    P = np.asarray(P, float)
    if P.shape[-1] == 2:
        P = np.concatenate([P, np.zeros(P.shape[:-1] + (1,))], -1)
    Q = P * f + 700. + s * 19.7
    i = np.floor(Q).astype(int); t = Q - i; t = t * t * (3 - 2 * t); i &= 255; o = 0.
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (t[..., 0] if a else 1 - t[..., 0]) * (t[..., 1] if b else 1 - t[..., 1]) * (t[..., 2] if c else 1 - t[..., 2])
                o = o + w * _val[_perm[_perm[_perm[i[..., 0] + a] + i[..., 1] + b] + i[..., 2] + c]]
    return o


# ================================================================================================
# solids as distance fields
# ================================================================================================
def surface(P, F, step):
    """Points on triangles about 'step' apart with their normals."""
    T = P[F].astype(float)
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); a = np.linalg.norm(n, axis=1); n = n / np.maximum(a, 1e-12)[:, None]
    e = np.max([np.linalg.norm(T[:, i] - T[:, (i + 1) % 3], axis=1) for i in range(3)], 0)
    k = np.clip(np.ceil(e / step).astype(int), 1, 400)
    out, nn = [], []
    for q in np.unique(k):
        i = np.flatnonzero(k == q)
        u, v = np.meshgrid(np.arange(q + 1), np.arange(q + 1), indexing='ij'); m = u + v <= q
        u, v = (u[m] / q)[None, :, None], (v[m] / q)[None, :, None]
        for b in range(0, len(i), 20000):
            t = T[i[b:b + 20000]]
            out.append((t[:, None, 0] + (t[:, None, 1] - t[:, None, 0]) * u + (t[:, None, 2] - t[:, None, 0]) * v).reshape(-1, 3))
            nn.append(np.repeat(n[i[b:b + 20000]], u.shape[1], 0))
    return np.concatenate(out), np.concatenate(nn)


def field(P, F, h, pad=.12, lo=None, hi=None, core=None):
    """Signed distance on a grid: positive outside. Everything the outside cannot reach counts as solid."""
    lo = P.min(0) - pad if lo is None else np.array(lo, float)
    hi = P.max(0) + pad if hi is None else np.array(hi, float)
    n = np.ceil((hi - lo) / h).astype(int) + 1
    S, N = surface(P, F, h * .6)
    k = ((S > lo - h) & (S < hi + h)).all(1); S, N = S[k], N[k]
    g = np.round((S - lo) / h).astype(int); k = ((g >= 0) & (g < n)).all(1); g = g[k]
    shell = np.zeros(n, bool); shell[tuple(g.T)] = True
    lab, _ = ndimage.label(~shell)
    edge = np.unique(np.concatenate([lab[0].ravel(), lab[-1].ravel(), lab[:, 0].ravel(), lab[:, -1].ravel(), lab[:, :, -1].ravel()]))
    out = np.isin(lab, edge[edge > 0])
    if core is not None:                                            # the heart of the wall, which has no surface of its own
        out &= ~core(*np.meshgrid(*(lo[k] + np.arange(n[k]) * h for k in range(3)), indexing='ij'))
    D = np.where(out, 1., -1.) * ndimage.distance_transform_edt(~shell) * h
    band = np.argwhere(np.abs(D) < 2.5 * h)
    p = lo + band * h
    d, i = cKDTree(S).query(p, workers=-1)
    s = np.where(out[tuple(band.T)], 1., -1.)
    sh = shell[tuple(band.T)]
    touch = ndimage.binary_dilation(out)[tuple(band.T)]
    s = np.where(sh, np.where(touch & (((p - S[i]) * N[i]).sum(1) > 0), 1., -1.), s)
    D[tuple(band.T)] = s * d
    return D.astype('f4'), lo, h


# ================================================================================================
# numba kernels
# ================================================================================================
jit = nb.njit(cache=True, fastmath=True)


@jit
def look(D, o, lo, h, dim, x, y, z):
    """Distance and gradient in a packed grid (value outside of it: 9)."""
    fx, fy, fz = (x - lo[0]) / h, (y - lo[1]) / h, (z - lo[2]) / h
    if fx < 0 or fy < 0 or fz < 0 or fx >= dim[0] - 1 or fy >= dim[1] - 1 or fz >= dim[2] - 1:
        return 9., 0., 0., 1.
    i, j, k = int(fx), int(fy), int(fz)
    u, v, w = fx - i, fy - j, fz - k
    ny, nz = dim[1], dim[2]
    a = o + (i * ny + j) * nz + k
    b = a + ny * nz
    c000, c001, c010, c011 = D[a], D[a + 1], D[a + nz], D[a + nz + 1]
    c100, c101, c110, c111 = D[b], D[b + 1], D[b + nz], D[b + nz + 1]
    c00, c01, c10, c11 = c000 + (c100 - c000) * u, c001 + (c101 - c001) * u, c010 + (c110 - c010) * u, c011 + (c111 - c011) * u
    c0, c1 = c00 + (c10 - c00) * v, c01 + (c11 - c01) * v
    d = c0 + (c1 - c0) * w
    gz = c1 - c0
    gy = (c10 - c00) * (1 - w) + (c11 - c01) * w
    gx = ((c100 - c000) * (1 - v) + (c110 - c010) * v) * (1 - w) + ((c101 - c001) * (1 - v) + (c111 - c011) * v) * w
    n = math.sqrt(gx * gx + gy * gy + gz * gz) + 1e-9
    return d, gx / n, gy / n, gz / n


@jit
def height(A, x0, y0, h, x, y):
    fx, fy = (x - x0) / h, (y - y0) / h
    if fx < 0 or fy < 0 or fx >= A.shape[0] - 1 or fy >= A.shape[1] - 1:
        return -9., 0., 0., 1.
    i, j = int(fx), int(fy); u, v = fx - i, fy - j
    a, b, c, d = A[i, j], A[i + 1, j], A[i, j + 1], A[i + 1, j + 1]
    z = (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v
    gx, gy = ((b - a) * (1 - v) + (d - c) * v) / h, ((c - a) * (1 - u) + (d - b) * u) / h
    n = 1 / math.sqrt(1 + gx * gx + gy * gy)
    return z, -gx * n, -gy * n, n


@jit
def push(p, q, i, r, sx, sy, sz, d, dp, nx, ny, nz, mu, creep):
    """Bring ball i out of a solid whose own movement in this step was s. d, dp = distance now and before."""
    want = min(r, dp + creep)
    c = want - d
    if c <= 0:
        return 0.
    c = min(c, math.sqrt((p[i, 0] - q[i, 0] - sx) ** 2 + (p[i, 1] - q[i, 1] - sy) ** 2 + (p[i, 2] - q[i, 2] - sz) ** 2) + creep)      # never further than it has come in this step: nothing is shot away
    p[i, 0] += nx * c; p[i, 1] += ny * c; p[i, 2] += nz * c
    tx, ty, tz = p[i, 0] - q[i, 0] - sx, p[i, 1] - q[i, 1] - sy, p[i, 2] - q[i, 2] - sz
    k = tx * nx + ty * ny + tz * nz
    tx -= nx * k; ty -= ny * k; tz -= nz * k
    l = math.sqrt(tx * tx + ty * ty + tz * tz)
    if l > 1e-9:
        f = min(1., mu * c / l + .015)
        p[i, 0] -= tx * f; p[i, 1] -= ty * f; p[i, 2] -= tz * f
    return c


@nb.njit(cache=True, fastmath=True, parallel=True)
def hits(p, q, r, act, M, Mq, D, Do, Dl, Dh, Dn, box, BZ, bx, by, bh, GZ, gx, gy, gh, mu, creep):
    """Balls against the hand (one field per joint), the tower, the soil bed and the ground."""
    nj = len(M)
    for i in nb.prange(len(p)):
        if not act[i]:
            continue
        x, y, z = p[i, 0], p[i, 1], p[i, 2]
        for j in range(nj + 1):
            if j < nj:
                R = M[j]
                dx, dy, dz = x - R[0, 3], y - R[1, 3], z - R[2, 3]
                a, b, c = R[0, 0] * dx + R[1, 0] * dy + R[2, 0] * dz, R[0, 1] * dx + R[1, 1] * dy + R[2, 1] * dz, R[0, 2] * dx + R[1, 2] * dy + R[2, 2] * dz
            else:
                a, b, c = x, y, z
            if a < box[j, 0] or b < box[j, 1] or c < box[j, 2] or a > box[j, 3] or b > box[j, 4] or c > box[j, 5]:
                continue
            d, u, v, w = look(D, Do[j], Dl[j], Dh[j], Dn[j], a, b, c)
            if d >= r[i]:
                continue
            if j < nj:
                Q = Mq[j]
                ex, ey, ez = q[i, 0] - Q[0, 3], q[i, 1] - Q[1, 3], q[i, 2] - Q[2, 3]
                a2, b2, c2 = Q[0, 0] * ex + Q[1, 0] * ey + Q[2, 0] * ez, Q[0, 1] * ex + Q[1, 1] * ey + Q[2, 1] * ez, Q[0, 2] * ex + Q[1, 2] * ey + Q[2, 2] * ez
                dp = look(D, Do[j], Dl[j], Dh[j], Dn[j], a2, b2, c2)[0]
                sx = R[0, 0] * a + R[0, 1] * b + R[0, 2] * c + R[0, 3] - (Q[0, 0] * a + Q[0, 1] * b + Q[0, 2] * c + Q[0, 3])
                sy = R[1, 0] * a + R[1, 1] * b + R[1, 2] * c + R[1, 3] - (Q[1, 0] * a + Q[1, 1] * b + Q[1, 2] * c + Q[1, 3])
                sz = R[2, 0] * a + R[2, 1] * b + R[2, 2] * c + R[2, 3] - (Q[2, 0] * a + Q[2, 1] * b + Q[2, 2] * c + Q[2, 3])
                nx, ny, nz = R[0, 0] * u + R[0, 1] * v + R[0, 2] * w, R[1, 0] * u + R[1, 1] * v + R[1, 2] * w, R[2, 0] * u + R[2, 1] * v + R[2, 2] * w
                push(p, q, i, r[i], sx, sy, sz, d, dp, nx, ny, nz, mu, creep)
            else:
                dp = look(D, Do[j], Dl[j], Dh[j], Dn[j], q[i, 0], q[i, 1], q[i, 2])[0]
                push(p, q, i, r[i], 0., 0., 0., d, dp, u, v, w, mu, creep)
            x, y, z = p[i, 0], p[i, 1], p[i, 2]
        g, nx, ny, nz = height(BZ, bx, by, bh, x, y)
        if g > 0:
            d = (z - g) * nz
            if d < r[i] and d > -.25:
                g2, _, _, n2 = height(BZ, bx, by, bh, q[i, 0], q[i, 1])
                push(p, q, i, r[i], 0., 0., 0., d, (q[i, 2] - g2) * nz if g2 > 0 else d, nx, ny, nz, mu, creep)
        if z < 1.2:
            g, nx, ny, nz = height(GZ, gx, gy, gh, x, y)
            if g < -1:
                g, nx, ny, nz = 0., 0., 0., 1.
            d = (z - g) * nz
            if d < r[i]:
                push(p, q, i, r[i], 0., 0., 0., d, (q[i, 2] - g) * nz, nx, ny, nz, .9, creep)      # wet earth does not bounce


@jit
def spread(p, h, lo, dim):
    """Sort balls into boxes."""
    n = len(p)
    key = np.empty(n, np.int64)
    m = dim[0] * dim[1] * dim[2]
    cnt = np.zeros(m + 1, np.int64)
    for i in range(n):
        a = int((p[i, 0] - lo[0]) / h) % dim[0]; b = int((p[i, 1] - lo[1]) / h) % dim[1]; c = int((p[i, 2] - lo[2]) / h) % dim[2]      # the boxes repeat every few metres
        key[i] = (a * dim[1] + b) * dim[2] + c
        cnt[key[i] + 1] += 1
    for i in range(m):
        cnt[i + 1] += cnt[i]
    at = cnt.copy(); order = np.empty(n, np.int64)
    for i in range(n):
        order[at[key[i]]] = i; at[key[i]] += 1
    return key, cnt, order


@jit
def pairs(p, r, body, free, h, lo, dim, reach, out):
    key, cnt, order = spread(p, h, lo, dim)
    n = 0
    for i in range(len(p)):
        a, b, c = key[i] // (dim[1] * dim[2]), (key[i] // dim[2]) % dim[1], key[i] % dim[2]
        for u in range(a - 1, a + 2):
            for v in range(b - 1, b + 2):
                for w in range(c - 1, c + 2):
                    k = ((u % dim[0]) * dim[1] + v % dim[1]) * dim[2] + w % dim[2]
                    for s in range(cnt[k], cnt[k + 1]):
                        j = order[s]
                        if j <= i or body[i] == body[j] or not (free[body[i]] or free[body[j]]):
                            continue
                        d = (p[i, 0] - p[j, 0]) ** 2 + (p[i, 1] - p[j, 1]) ** 2 + (p[i, 2] - p[j, 2]) ** 2
                        if d < (r[i] + r[j] + reach) ** 2 and n < len(out):
                            out[n, 0] = i; out[n, 1] = j; n += 1
    return n


@jit
def knock(p, q, r, wt, P, n, creep, mu):
    """Balls of different cells against each other."""
    for s in range(n):
        i, j = P[s, 0], P[s, 1]
        w = wt[i] + wt[j]
        if w == 0:
            continue
        x, y, z = p[i, 0] - p[j, 0], p[i, 1] - p[j, 1], p[i, 2] - p[j, 2]
        L = r[i] + r[j]
        d2 = x * x + y * y + z * z
        if d2 >= L * L or d2 < 1e-12:
            continue
        d = math.sqrt(d2)
        a, b, c = q[i, 0] - q[j, 0], q[i, 1] - q[j, 1], q[i, 2] - q[j, 2]
        g = min(L, math.sqrt(a * a + b * b + c * c) + creep) - d
        if g <= 0:
            continue
        x /= d; y /= d; z /= d
        u, v, t = p[i, 0] - q[i, 0] - p[j, 0] + q[j, 0], p[i, 1] - q[i, 1] - p[j, 1] + q[j, 1], p[i, 2] - q[i, 2] - p[j, 2] + q[j, 2]
        k = u * x + v * y + t * z
        u -= k * x; v -= k * y; t -= k * z
        l = math.sqrt(u * u + v * v + t * t)
        f = min(1., mu * g / l) if l > 1e-9 else 0.
        a, b = wt[i] / w, wt[j] / w
        p[i, 0] += (x * g - u * f) * a; p[i, 1] += (y * g - v * f) * a; p[i, 2] += (z * g - t * f) * a
        p[j, 0] -= (x * g - u * f) * b; p[j, 1] -= (y * g - v * f) * b; p[j, 2] -= (z * g - t * f) * b


@jit
def bonds(p, wt, I, J, L0, K, B, on, dt, t, TB, when):
    """Short elastic links between cells; each breaks when it is stretched by more than B."""
    for s in range(len(I)):
        if not on[s]:
            continue
        i, j = I[s], J[s]
        w = wt[i] + wt[j]
        x, y, z = p[i, 0] - p[j, 0], p[i, 1] - p[j, 1], p[i, 2] - p[j, 2]
        d = math.sqrt(x * x + y * y + z * z) + 1e-12
        c = d - L0[s]
        if c > B[s] or t > TB[s]:
            on[s] = False; when[s] = t
            continue
        if w == 0:
            continue
        g = c / (w + 1. / (K[s] * dt * dt)) / d
        p[i, 0] -= x * g * wt[i]; p[i, 1] -= y * g * wt[i]; p[i, 2] -= z * g * wt[i]
        p[j, 0] += x * g * wt[j]; p[j, 1] += y * g * wt[j]; p[j, 2] += z * g * wt[j]


@jit
def holds(p, I, jo, A, M, K, B, on, dt, t, TR, when):
    """Links to steel (jo = joint) or to the soil (jo = -1, A in the world)."""
    for s in range(len(I)):
        if not on[s]:
            continue
        i = I[s]
        if jo[s] >= 0:
            R = M[jo[s]]
            a, b, c = R[0, 0] * A[s, 0] + R[0, 1] * A[s, 1] + R[0, 2] * A[s, 2] + R[0, 3], R[1, 0] * A[s, 0] + R[1, 1] * A[s, 1] + R[1, 2] * A[s, 2] + R[1, 3], R[2, 0] * A[s, 0] + R[2, 1] * A[s, 1] + R[2, 2] * A[s, 2] + R[2, 3]
        else:
            a, b, c = A[s, 0], A[s, 1], A[s, 2]
        x, y, z = p[i, 0] - a, p[i, 1] - b, p[i, 2] - c
        if math.sqrt(x * x + y * y + z * z) > B[s] or t > TR[s]:
            on[s] = False; when[s] = t
            continue
        g = 1. / (1. + 1. / (K[s] * dt * dt))
        p[i, 0] -= x * g; p[i, 1] -= y * g; p[i, 2] -= z * g


@jit
def stiff(p, r0, st, en, C, Q, free):
    """Every cell keeps its shape: best place and turn for its balls."""
    for b in range(len(st)):
        if not free[b]:
            continue
        n = en[b] - st[b]
        cx = cy = cz = 0.
        for i in range(st[b], en[b]):
            cx += p[i, 0]; cy += p[i, 1]; cz += p[i, 2]
        cx /= n; cy /= n; cz /= n
        A = np.zeros((3, 3))
        for i in range(st[b], en[b]):
            x, y, z = p[i, 0] - cx, p[i, 1] - cy, p[i, 2] - cz
            for k in range(3):
                A[0, k] += x * r0[i, k]; A[1, k] += y * r0[i, k]; A[2, k] += z * r0[i, k]
        w, x, y, z = Q[b, 0], Q[b, 1], Q[b, 2], Q[b, 3]
        for it in range(5):
            R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
            ox = oy = oz = dd = 0.
            for k in range(3):
                ox += R[1, k] * A[2, k] - R[2, k] * A[1, k]; oy += R[2, k] * A[0, k] - R[0, k] * A[2, k]; oz += R[0, k] * A[1, k] - R[1, k] * A[0, k]
                dd += R[0, k] * A[0, k] + R[1, k] * A[1, k] + R[2, k] * A[2, k]
            s = 1. / (abs(dd) + 1e-10)
            ox *= s; oy *= s; oz *= s
            a = math.sqrt(ox * ox + oy * oy + oz * oz)
            if a < 1e-9:
                break
            h = math.sin(a / 2) / a; c = math.cos(a / 2)
            ex, ey, ez = ox * h, oy * h, oz * h
            w, x, y, z = c * w - ex * x - ey * y - ez * z, c * x + ex * w + ey * z - ez * y, c * y - ex * z + ey * w + ez * x, c * z + ex * y - ey * x + ez * w
            m = 1 / math.sqrt(w * w + x * x + y * y + z * z)
            w *= m; x *= m; y *= m; z *= m
        Q[b, 0] = w; Q[b, 1] = x; Q[b, 2] = y; Q[b, 3] = z
        R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
        C[b, 0] = cx; C[b, 1] = cy; C[b, 2] = cz
        for i in range(st[b], en[b]):
            for k in range(3):
                p[i, k] = C[b, k] + R[k, 0] * r0[i, 0] + R[k, 1] * r0[i, 1] + R[k, 2] * r0[i, 2]


@jit
def forward(p, q, v, dt, act, vt, loose):
    for i in range(len(p)):
        for k in range(3):
            q[i, k] = p[i, k]
        if not act[i]:
            continue
        v[i, 2] -= 9.81 * dt
        if loose[i] and v[i, 2] > 1.2:                              # the hand leaves them behind: torn clods must not sail up to the face
            v[i, 2] -= (v[i, 2] - 1.2) * min(1., 9. * dt)
        s = math.sqrt(v[i, 0] ** 2 + v[i, 1] ** 2 + v[i, 2] ** 2)
        f = 1 / (1 + 9.81 / vt ** 2 * s * dt)
        for k in range(3):
            v[i, k] *= f
            p[i, k] += v[i, k] * dt


@jit
def speeds(p, q, v, dt, act, damp):
    for i in range(len(p)):
        if act[i]:
            s = 0.
            for k in range(3):
                v[i, k] = (p[i, k] - q[i, k]) / dt
                s += v[i, k] ** 2
            f = damp if s < .06 ** 2 else min(1., 12.5 / math.sqrt(s))
            for k in range(3):
                v[i, k] *= f


# ================================================================================================
def joints(ts):
    names = [n for n in (str(k) for k in JN) if n in hm.PARENT]
    return names, np.array([[hm.fk(hm.state(t)['joints'], names)[n] for n in names] for t in ts])


def solids(Z):
    """All distance fields in one packed array: the joints of the hand, then the tower. Kept in a file, they never change."""
    f = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), 'fields.npz')
    if os.path.exists(f) and os.path.getmtime(f) > max(os.path.getmtime(sys.argv[1]), os.path.getmtime(os.path.abspath(__file__)) if 'fields' in sys.argv else 0):
        q = np.load(f); return {k: q[k] for k in q.files}
    D, o, lo, hh, n = [], [0], [], [], []
    for j in NAMES + ['tower']:
        if j == 'tower':
            T, tx, ty = np.where(Z['T'] < 6, 0, Z['T']), Z['hx'], Z['hy']
            def core(x, y, z):
                r_ = np.hypot(x[..., 0] - CX, y[..., 0] - CY); c = ndimage.map_coordinates(ndimage.minimum_filter(T, 5), [(x[..., 0] - tx[0]) / (tx[1] - tx[0]), (y[..., 0] - ty[0]) / (ty[1] - ty[0])], order=1, cval=0.)
                return ((r_ > 2.54) & (r_ < 3.26))[..., None] & (z < c[..., None] - .10)
            d, l, h = field(Z['tP'], Z['tF'], .035, lo=(-26.1, -26.1, 3.), hi=(-17.9, -17.9, 8.7), core=core)
        else:
            P = Z['hP_' + j]
            d, l, h = field(P, Z['hF_' + j], .03 if j.startswith('wrist') else .018)
        D.append(d.ravel()); o.append(o[-1] + d.size); lo.append(l); hh.append(h); n.append(d.shape)
        say('field', j, d.shape, 'solid', round(float((d < 0).mean()), 3))
    lo, hh, n = np.array(lo), np.array(hh, float), np.array(n)
    O = dict(D=np.concatenate(D), Do=np.array(o[:-1]), Dl=lo, Dh=hh, Dn=n, box=np.concatenate([lo, lo + (n - 1) * hh[:, None]], 1))
    np.savez(f, **O)
    return O


def steel(S, M, X):
    """Distance of points to the hand in one attitude, and which joint is nearest."""
    d, j = np.full(len(X), 9.), np.zeros(len(X), int)
    for k in range(len(M)):
        q = (X - M[k][:3, 3]) @ M[k][:3, :3]
        e = _many(S['D'], S['Do'][k], S['Dl'][k], S['Dh'][k], S['Dn'][k], q)
        j[e < d] = k; d = np.minimum(d, e)
    return d, j


@jit
def _many(D, o, lo, h, dim, q):
    e = np.empty(len(q))
    for i in range(len(q)):
        e[i] = look(D, o, lo, h, dim, q[i, 0], q[i, 1], q[i, 2])[0]
    return e


# ================================================================================================
def cut(Z, S, M0):
    """The approved mat, unchanged on top, as pieces. Returns grids and per-triangle numbers of the cells."""
    h0, m = .035, 4
    P, F = Z['mP'].astype(float), Z['mF']
    x0, y0 = -24.2, -26.2
    nx, ny = len(np.arange(-24.2, -17.6, h0)), len(np.arange(-26.2, -20.4, h0))
    i, j = np.round((P[:, 0] - x0) / h0).astype(int), np.round((P[:, 1] - y0) / h0).astype(int)
    A = np.zeros((nx, ny, 4)); A[i, j, 0] = P[:, 2]; A[i, j, 1:] = Z['mN']
    c = P[F].mean(1); q = np.zeros((nx, ny), int)
    np.add.at(q, (np.floor((c[:, 0] - x0) / h0 + 1e-3).astype(int), np.floor((c[:, 1] - y0) / h0 + 1e-3).astype(int)), 1)
    quad = q[:-1, :-1] == 2
    # fine grid, flat inside the old triangles (corner a to corner c)
    f = np.arange((nx - 1) * m + 1) / m; g = np.arange((ny - 1) * m + 1) / m
    ii, jj = np.minimum(f.astype(int), nx - 2), np.minimum(g.astype(int), ny - 2)
    u, v = (f - ii)[:, None, None], (g - jj)[None, :, None]
    a, b, cc, d = A[ii][:, jj], A[ii + 1][:, jj], A[ii + 1][:, jj + 1], A[ii][:, jj + 1]
    Y = np.where(u >= v, a + (b - a) * u + (cc - b) * v, a + (d - a) * v + (cc - d) * u)
    top, nor = Y[..., 0], rows(Y[..., 1:])
    fq = np.repeat(np.repeat(quad, m, 0), m, 1)
    X, Yy = np.meshgrid(x0 + f * h0, y0 + g * h0, indexing='ij')
    return X, Yy, top, nor, fq, h0 / m


def bilin(A, x0, y0, h, x, y):
    fx, fy = np.clip((x - x0) / h, 0, A.shape[0] - 1.001), np.clip((y - y0) / h, 0, A.shape[1] - 1.001)
    i, j = fx.astype(int), fy.astype(int); u, v = fx - i, fy - j
    return (A[i, j] * (1 - u) + A[i + 1, j] * u) * (1 - v) + (A[i, j + 1] * (1 - u) + A[i + 1, j + 1] * u) * v


def darts(rng, X, space, tries=60000):
    """Points at least space(x) apart, chosen from candidates X."""
    got, sp = [], []
    grid = {}
    H = .5
    for x, s in zip(X[:tries], space[:tries]):
        k = (int(x[0] // H), int(x[1] // H)); ok = True
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for n in grid.get((k[0] + a, k[1] + b), ()):
                    if (got[n][0] - x[0]) ** 2 + (got[n][1] - x[1]) ** 2 < (.5 * (s + sp[n])) ** 2:
                        ok = False; break
                if not ok: break
            if not ok: break
        if ok:
            grid.setdefault(k, []).append(len(got)); got.append(x); sp.append(s)
    return np.array(got)


def onto(S, M0, j, P, n, goal, lim=.22):
    """Moves points along n until they are 'goal' away from joint j (or the tower, j = -1)."""
    s = np.zeros(len(P))
    if j >= 0:
        R = M0[j]; f = lambda W: _many(S['D'], S['Do'][j], S['Dl'][j], S['Dh'][j], S['Dn'][j], (W - R[:3, 3]) @ R[:3, :3])
    else:
        f = lambda W: _many(S['D'], S['Do'][-1], S['Dl'][-1], S['Dh'][-1], S['Dn'][-1], W)
    for _ in range(12):
        s = np.clip(s - .85 * (np.minimum(f(P + n * s[:, None]), .3) - goal), -lim, lim)
    return P + n * s[:, None]


def pad_edge(a, seed):
    """How far a pad reaches in direction a: torn, never round."""
    c = np.stack([np.cos(a), np.sin(a)], -1)
    return np.clip(1 + .42 * noise(c, 1.1, 50 + seed) + .22 * noise(c, 2.9, 90 + seed) + .15 * noise(c, 7., 130 + seed), .42, 1.6)


def pads(Z, S, M0, p, rng):
    """Lumps of moss and earth that have grown between the fingers and the face of the wall. kind 0 hangs on the steel, 1 on the wall."""
    out, pts, rad, tree = [], [], [], cKDTree(p)
    side = [j for j, n in enumerate(NAMES) if n[-1] in '123' and n[:-2] in ('index', 'middle', 'ring', 'little')] + [j for j, n in enumerate(NAMES) if n in ('thumb_1', 'thumb_2')]
    tw = lambda W: _many(S['D'], S['Do'][-1], S['Dl'][-1], S['Dh'][-1], S['Dn'][-1], W)
    C = []
    for j in side:
        W, N = surface(Z['hP_' + NAMES[j]].astype(float), Z['hF_' + NAMES[j]], .05); k = rng.permutation(len(W))[:5000]
        W, N = W[k] @ M0[j][:3, :3].T + M0[j][:3, 3], N[k] @ M0[j][:3, :3].T
        rd = rows((W - (CX, CY, 0)) * (1, 1, 0)); f = -(rd * N).sum(1); d = tw(W)
        ok = (d < .62) & (d > .10) & ((f > .30) | (rng.uniform(size=len(W)) < .34) & (f > -.45)) & (W[:, 2] > 5.3)
        C.append((np.full(ok.sum(), j), W[ok], N[ok], d[ok]))
    cj, cW, cN, cd = (np.concatenate([c[k] for c in C]) for k in range(4))
    want = {0: 128, 1: 78}
    for kind in (0, 1):
        n = 0
        for i in rng.permutation(len(cW)):
            if n >= want[kind]:
                break
            W, N, j = cW[i], cN[i], int(cj[i])
            a = rng.uniform(.08, .23) if kind == 0 else rng.uniform(.09, .26); b = a * rng.uniform(.5, .9)
            if kind:                                                # the same place on the wall, some way aside
                r_ = rows((W - (CX, CY, 0)) * (1, 1, 0)); t_ = np.array([-r_[1], r_[0], 0]); W = W + t_ * rng.normal(0, .22) + np.array([0, 0, rng.normal(0, .2)])
                N = rows((W - (CX, CY, 0)) * (1, 1, 0)); k = np.arange(3.9, 2.9, -.02); Q = np.array([CX, CY, W[2]]) + N * k[:, None]; hit = tw(Q) < .02
                if not hit.any() or W[2] < 5.2:
                    continue
                W = Q[np.argmax(hit)]; j = -1
            c_ = W + N * .05
            if any(np.linalg.norm(c_ - q[0]) < .62 * (a + q[1]) for q in out):
                continue
            up = np.array([0, 0, 1.]) + rng.normal(0, .5, 3); x = rows(np.cross(N, up)); y = np.cross(N, x)
            if rng.uniform() < .6:
                a, b = b, a                                         # most are longer than wide, hanging down
            th = rng.uniform(.06, .17) if kind == 0 else rng.uniform(.05, .13)
            sd = len(out); u, v = np.meshgrid(np.arange(-1.6, 1.61, .042 / a), np.arange(-1.6, 1.61, .042 / b)); u, v = u.ravel(), v.ravel(); ro = np.hypot(u, v) / pad_edge(np.arctan2(v, u), sd); k = ro < .93
            u, v, ro = u[k], v[k], ro[k]
            if len(u) < 4:
                continue
            I = onto(S, M0, j, W + np.outer(u * a, x) + np.outer(v * b, y), N, .008)
            t = th * (.25 + .75 * np.sqrt(1 - ro ** 3)); r = np.minimum(.022, t / 2); lay = np.maximum(1, np.round(t / .045).astype(int)); P, R_ = [], []
            for l in range(lay.max()):
                m = lay > l; P.append(I[m] + N * (r[m] + (t[m] - 2 * r[m]) * (l / np.maximum(lay[m] - 1, 1)))[:, None]); R_.append(r[m])
            P, R_ = np.concatenate(P), np.concatenate(R_)
            d = np.minimum(steel(S, M0, P)[0], tw(P)); ok = (d > .5 * R_) & (tree.query(P)[0] > .036)
            if pts:
                ok &= cKDTree(np.concatenate(pts)).query(P)[0] > .034
            if ok.mean() < .7 or ok.sum() < 5:
                continue
            P, R_ = P[ok], np.minimum(R_[ok], np.maximum(d[ok], .006)); n += 1
            out.append((c_, a, b, W, N, x, y, th, j, kind)); pts.append(P); rad.append(R_)
        say('pads', ('on the steel', 'on the wall')[kind], n)
    return out, pts, rad


# ================================================================================================
def main():
    global JN, NAMES
    Z = np.load(sys.argv[1]); out = sys.argv[2]
    rng = np.random.default_rng(1983)
    JN = [k[3:] for k in Z.files if k.startswith('hP_')]
    NAMES = [n for n in JN if n in hm.PARENT and not n.startswith('wristram')]
    JN = NAMES
    S = solids(Z)
    dt = 1 / 60 / SUB
    f_start = int(math.floor(START * 60 + 1))
    ts = (f_start - 1) / 60 + np.arange((F1 + 5 - f_start) * SUB + 1) * dt
    names, M = joints(ts[::4]); assert names == NAMES
    # between the solved times: straight lines, axes made square again
    k = np.arange(len(ts)) / 4; a = np.minimum(k.astype(int), len(M) - 2); w = (k - a)[:, None, None, None]
    M = M[a] * (1 - w) + M[a + 1] * w
    x = rows(M[..., :3, 0]); y = M[..., :3, 1]; y = rows(y - x * (x * y).sum(-1, keepdims=True)); M[..., :3, 0] = x; M[..., :3, 1] = y; M[..., :3, 2] = np.cross(x, y)
    M0 = M[0]
    say('hand', M.shape, 'moves', np.linalg.norm(M[-1, :, :3, 3] - M0[:, :3, 3], axis=1).round(2))

    # ---- pieces
    X, Y, top, nor, fq, h = cut(Z, S, M0)
    XY = np.stack([X, Y], -1)
    hx0, hy0, hh = Z['hx'][0], Z['hy'][0], Z['hx'][1] - Z['hx'][0]
    stone = bilin(np.where(Z['T'] < 6, 6., Z['T']), hx0, hy0, hh, X, Y)
    low = Z['L'].copy(); low[low > 20] = 20.
    low = bilin(ndimage.minimum_filter(low, 2), hx0, hy0, hh, X, Y)
    under = low < 12.
    # Under the fingers, where nobody sees it, forty years of moss have filled the gap up to the steel. Outside the hand's shadow the approved surface stays.
    gap = np.where(under & (top > 7), low - top, 0.)
    inn = ndimage.distance_transform_edt(under) * h
    sm = lambda q: np.clip(q, 0, 1) ** 2 * (3 - 2 * np.clip(q, 0, 1))
    raise_ = np.minimum(np.clip(gap, 0, None), 1.05 * np.maximum(inn - .01, 0) * (1 + .25 * noise(XY, 7., 31))) * sm((.52 - gap) / .16)
    top_ = np.where(gap < 0, low - .004, np.minimum(top + raise_, np.where(under & (top > 7), low - .004, 99.)))
    filled = raise_ > .015
    far = np.full(top.shape, 9.); jn = np.zeros(top.shape, int)
    k = np.zeros(top.shape, bool); k[:-1, :-1] |= fq; k[1:, 1:] |= fq; k[1:, :-1] |= fq; k[:-1, 1:] |= fq
    d, j = steel(S, M0, np.stack([X[k], Y[k], top_[k]], 1)); far[k] = d; jn[k] = j
    say('mat to steel, percentiles', np.percentile(d, [1, 5, 10, 25, 50, 75, 95]).round(3))
    n2 = noise(XY, 2.1, 1); n5 = noise(XY, 5.5, 2); n20 = noise(XY, 22., 3)
    # how deep it tears: thick where it was pressed against the fingers, thin at the rim
    deep = (.075 + .035 * n2 + .025 * n5 + .008 * n20 + .05 * np.exp(-np.maximum(far, 0) / .10)) * np.clip(.35 + 1.0 * np.clip(top_ - stone, 0, .3) / .22, .35, 1.2)
    deep = np.clip(deep, .018, .17)
    gx_, gy_ = np.gradient(ndimage.gaussian_filter(np.where(top > 7, top_, ndimage.maximum_filter(top_ * (top > 7), 9)), 3), h)
    deep = deep * np.sqrt(1 + np.minimum(gx_ ** 2 + gy_ ** 2, 1.5))                                   # as thick across a slope as on the flat
    m_ = (top > 7).astype(float); bot = ndimage.gaussian_filter((top_ - deep) * m_, 4) / np.maximum(ndimage.gaussian_filter(m_, 4), 1e-6)      # lumps, not shells
    bot = np.maximum(np.minimum(bot, top_ - .02), stone - .012)
    hid = top_ < stone + .008                                      # the mat lies under a stone here
    # cells
    cand = np.argwhere(k & ~hid); rng.shuffle(cand)
    C = np.stack([X[tuple(cand.T)], Y[tuple(cand.T)]], 1); fr = far[tuple(cand.T)]
    var = noise(C, 1.9, 7)
    seeds = darts(rng, C, np.clip(.088 + .05 * np.clip(fr / .35, 0, 1) + .022 * var, .062, .16))
    big = darts(rng, C, np.clip(.29 + .12 * noise(C, 1.4, 8), .17, .44))
    warp = lambda P: P + .030 * np.stack([noise(P, 9., 11), noise(P, 9., 12)], -1) + .013 * np.stack([noise(P, 30., 13), noise(P, 30., 14)], -1) + .006 * np.stack([noise(P, 90., 15), noise(P, 90., 16)], -1)
    wb = lambda P: P + .07 * np.stack([noise(P, 3.5, 17), noise(P, 3.5, 18)], -1)
    clod = cKDTree(big).query(wb(seeds))[1]
    # triangles of the fine grid
    a, b = np.nonzero(fq); ny = X.shape[1]
    v00, v10, v11, v01 = a * ny + b, (a + 1) * ny + b, (a + 1) * ny + b + 1, a * ny + b + 1
    TR = np.concatenate([np.stack([v00, v10, v11], 1), np.stack([v00, v11, v01], 1)])
    ctr = XY.reshape(-1, 2)[TR].mean(1)
    cell = cKDTree(seeds).query(warp(ctr), workers=-1)[1]
    buried = hid.ravel()[TR].all(1)
    cell[buried] = -1
    area = np.bincount(cell[cell >= 0], minlength=len(seeds)) * h * h / 2
    say('mat', round(len(TR) * h * h / 2, 2), 'm2,', len(seeds), 'cells in', len(big), 'clods, cell area median', np.median(area).round(4), 'thickness', np.percentile((top_ - bot)[k & ~hid], [5, 50, 95]).round(3))

    # ---- balls
    st, en, PP, RR, own = [], [], [], [], []
    s = .042
    order = np.argsort(cell, kind='stable'); cs = np.searchsorted(cell[order], np.arange(len(seeds) + 1))
    topf, botf = top_.ravel(), bot.ravel()
    for c in range(len(seeds)):
        t = order[cs[c]:cs[c + 1]]
        q = ctr[t]
        st.append(sum(map(len, PP)) if False else (en[-1] if en else 0))
        if not len(q):
            q = seeds[c:c + 1]; zt = zb = np.array([7.9])
        else:
            zt, zb = topf[TR[t]].mean(1), botf[TR[t]].mean(1)
        g = np.floor(q / s + .5 * (c % 2)).astype(int)
        _, inv = np.unique(g, axis=0, return_inverse=True); inv = inv.ravel()
        cnt = np.bincount(inv); w = cnt > .3 * s * s / (h * h / 2)
        if not w.any():
            w = cnt == cnt.max()
        qx, qy = np.bincount(inv, q[:, 0]) / cnt, np.bincount(inv, q[:, 1]) / cnt
        zt, zb = np.bincount(inv, zt) / cnt, np.bincount(inv, zb) / cnt
        pts, rr = [], []
        for x_, y_, a_, b_ in zip(qx[w], qy[w], zt[w], zb[w]):
            th = max(a_ - b_, .012); r = min(.021, th / 2); lay = max(1, int(round(th / (2.1 * r))))
            for l in range(lay):
                pts.append((x_, y_, b_ + r + (th - 2 * r) * (l / (lay - 1) if lay > 1 else .5))); rr.append(r)
        PP.append(np.array(pts)); RR.append(np.array(rr)); own.append(np.full(len(pts), c)); en.append(st[-1] + len(pts))
    p = np.concatenate(PP); r = np.concatenate(RR); own = np.concatenate(own); st, en = np.array(st), np.array(en)
    nc = len(st)
    # balls near the border of a cell are small enough not to press on the neighbour at rest
    pr = cKDTree(p).query_pairs(.046, output_type='ndarray'); pr = pr[own[pr[:, 0]] != own[pr[:, 1]]]
    dd = np.linalg.norm(p[pr[:, 0]] - p[pr[:, 1]], axis=1); near = np.full(len(p), 9.); np.minimum.at(near, pr[:, 0], dd); np.minimum.at(near, pr[:, 1], dd)
    rk = np.maximum(np.minimum(r, near * .5), .007)
    say('balls', len(p), 'per cell', np.percentile(en - st, [5, 50, 95]))
    C0 = np.array([p[a:b].mean(0) for a, b in zip(st, en)]); r0 = p - C0[own]

    # ---- links
    D0, J0 = steel(S, M0, p)
    grip = noise(C0[:, :2], 1.6, 21) + .55 * noise(C0[:, :2], 4.5, 22)                              # what comes along, what stays
    cg = np.bincount(clod, np.bincount(own, np.exp(-np.maximum(D0, 0) / .07), nc) / (en - st), len(big)) / np.maximum(np.bincount(clod, minlength=len(big)), 1)
    gc = np.bincount(clod, grip, len(big)) / np.maximum(np.bincount(clod, minlength=len(big)), 1)
    come = np.clip(.74 + 1.0 * gc[clod] + .22 * grip, 0, 1)                                          # per cell
    say('clods near steel', (cg > .1).sum(), 'come', np.percentile(come, [10, 50, 90]).round(2))
    late = np.where(rng.uniform(size=len(big)) < .20, rng.uniform(21.9, 23.3, len(big)), 21.02 + rng.gamma(1.9, .27, len(big)))
    near = np.flatnonzero(D0 < .095)
    TRs = late[clod[own[near]]] + rng.uniform(-.09, .09, len(near)) + .06 * noise(p[near], 9., 25)
    R = M0[J0[near]]
    Al = np.einsum('nji,nj->ni', R[:, :3, :3], p[near] - R[:, :3, 3])
    wk = np.exp(-np.maximum(D0[near], 0) / .05)
    Bs = (.006 + .075 * come[own[near]]) * rng.uniform(.6, 1.4, len(near)) * (.35 + .65 * wk)
    bm = np.flatnonzero(p[:, 2] - r < np.array([(botf[TR[order[cs[c]:cs[c + 1]]]].mean() if cs[c + 1] > cs[c] else 7.9) for c in range(nc)])[own] + .02)
    # the mat round the fingers is one carpet of roots: it peels off the stones with them, up to about a metre away, and tears in the air
    touch = np.flatnonzero(np.bincount(own[near], minlength=nc) >= 4)
    dz = cKDTree(C0[touch, :2]).query(C0[:, :2])[0]
    reach = .82 + .36 * noise(C0[:, :2], 1.3, 33) + .18 * noise(C0[:, :2], 4., 34)
    zone = np.clip((reach - dz) / .22, 0, 1)
    say('cells that touch steel', len(touch), 'in the carpet', (zone > .5).sum())
    fb = 1 - zone[own[bm]]
    Bb = (.0050 + .008 * (1 - come[own[bm]]) ** 1.5 * (1 - zone[own[bm]]) + .020 * fb) * rng.uniform(.5, 1.5, len(bm)) * (1 + .5 * noise(p[bm], 6., 26))
    HI = np.concatenate([near, bm]); HJ = np.concatenate([J0[near], np.full(len(bm), -1)]); HA = np.concatenate([Al, p[bm]])
    HK = np.concatenate([np.full(len(near), 1.5e5), 2.2e4 + 6e3 * fb]); HB = np.concatenate([Bs, Bb]); HT = np.concatenate([TRs, np.full(len(bm), 99.)])
    pr = cKDTree(p).query_pairs(.062, output_type='ndarray'); pr = pr[own[pr[:, 0]] != own[pr[:, 1]]]
    same = clod[own[pr[:, 0]]] == clod[own[pr[:, 1]]]
    mid = (p[pr[:, 0]] + p[pr[:, 1]]) / 2
    BB = np.where(same, .024, .0034) * rng.uniform(.5, 1.5, len(pr)) * (1 + .6 * noise(mid, 5., 27))
    tough = rng.uniform(size=len(big))[clod[own[pr[:, 0]]]]
    BB[same] *= (.55 + 1.5 * tough[same] ** 2)
    zp = np.minimum(zone[own[pr[:, 0]]], zone[own[pr[:, 1]]]); ck = np.sort(np.stack([clod[own[pr[:, 0]]], clod[own[pr[:, 1]]]], 1), 1)
    seam = np.random.default_rng(8).uniform(size=(len(big), len(big)))[ck[:, 0], ck[:, 1]]                       # every seam between two clods has its own strength and moment
    BB = np.where(same, BB, BB + .026 * zp * seam ** 1.5)
    BK = np.where(same, 1.2e5, 3e4 + 5e4 * zp); L0 = np.linalg.norm(p[pr[:, 0]] - p[pr[:, 1]], axis=1); BT = np.where(~same & (zp > .1), np.where(seam < .34, 20.24 + 1.4 * seam, 20.72 + .40 * seam) + rng.uniform(-.03, .03, len(pr)), 99.)
    say('links: steel', len(near), 'soil', len(bm), 'cells', len(pr))

    # ---- lumps between the fingers and the wall
    PD, pp_, pr_ = pads(Z, S, M0, p, np.random.default_rng(1944)); g2 = np.random.default_rng(45); hold = [[], [], [], [], [], []]
    for i, (q, P, R_) in enumerate(zip(PD, pp_, pr_)):
        c = nc + i; j, kind, nm = q[8], q[9], NAMES[q[8]] if q[8] >= 0 else ''
        ids = len(p) + sum(map(len, pp_[:i])) + np.arange(len(P))
        if kind == 0:
            w = g2.uniform()
            t = g2.uniform(20.74, 21.06) if w < .34 else (21.0 + g2.gamma(2., .27) if w < .82 else g2.uniform(21.8, 22.9))
            t = min(t, 22.4 if nm.startswith('index') else 23.2); k_ = _many(S['D'], S['Do'][j], S['Dl'][j], S['Dh'][j], S['Dn'][j], (P - M0[j][:3, 3]) @ M0[j][:3, :3]) < .075
            A, K_, B_ = (P[k_] - M0[j][:3, 3]) @ M0[j][:3, :3], 1.5e5, g2.uniform(.02, .06)
        else:
            w = g2.uniform(); t = 99. if w < .42 else (g2.uniform(20.26, 20.74) if w < .60 else g2.uniform(20.76, 21.5))
            k_ = _many(S['D'], S['Do'][-1], S['Dl'][-1], S['Dh'][-1], S['Dn'][-1], P) < .055; A, K_, B_ = P[k_], 6e4, .04
        n_ = k_.sum(); low_ = (P[k_, 2] - P[:, 2].min()) / max(np.ptp(P[:, 2]), .01)                     # it peels: one end first
        for l_, v_ in zip(hold, (ids[k_], np.full(n_, j), A, np.full(n_, K_), B_ * g2.uniform(.6, 1.4, n_), t + (.16 * low_ + g2.uniform(-.02, .02, n_) if t < 50 else np.zeros(n_)))):
            l_.append(v_)
    HI, HJ, HA, HK, HB, HT = (np.concatenate([a_, *b_]) for a_, b_ in zip((HI, HJ, HA, HK, HB, HT), hold))
    # clods at the front edge of the mat, in full view: the jerks of the finger break them off one by one, they tip over the edge
    g5 = np.random.default_rng(611); ce = np.array([C0[clod == k].mean(0) if (clod == k).any() else (CX, CY, 0) for k in range(len(big))]); ra_ = np.hypot(ce[:, 0] - CX, ce[:, 1] - CY); az_ = np.degrees(np.arctan2(ce[:, 1] - CY, ce[:, 0] - CX)) + 28
    glued = np.bincount(clod[own[near]], minlength=len(big)) > 6; k_ = np.flatnonzero((ra_ > 3.0) & (np.abs(az_) < 78) & ~glued); g5.shuffle(k_); k_ = k_[:int(.70 * len(k_)) + 1]; k_ = k_[np.argsort(np.abs(az_[k_] - 14) + g5.uniform(0, 16, len(k_)))]      # those in full view go first, while it strains
    tk_ = np.where(np.arange(len(k_)) < .45 * len(k_), np.array([20.27, 20.50, 20.67])[np.arange(len(k_)) % 3] + g5.uniform(0, .07, len(k_)), g5.uniform(20.82, 21.55, len(k_))); KICK = []
    for c, t in zip(k_, tk_):
        ids = np.flatnonzero(clod[own] == c); HTm = np.isin(HI, ids); HT[HTm] = np.minimum(HT[HTm], t + g5.uniform(-.03, .03, HTm.sum()))
        a_, b_ = clod[own[pr[:, 0]]] == c, clod[own[pr[:, 1]]] == c; m = a_ ^ b_; BT[m] = np.minimum(BT[m], t + g5.uniform(-.03, .02, m.sum()))
        ou = rows((ce[c] - (CX, CY, 0)) * (1, 1, 0)); KICK.append((int((t + .03 - ts[0]) / dt), ids, ou * g5.uniform(.45, 1.05) + np.array([*g5.normal(0, .12, 2), g5.uniform(.1, .55)]), np.cross([0, 0, 1.], ou) * g5.uniform(1., 4.) + g5.normal(0, .8, 3)))
    say('clods that tip over the front edge', len(k_), 'before the tear', (tk_ < 20.75).sum(), 'sizes', [int((clod == c).sum()) for c in k_])
    npd = len(PD); lens = np.array([len(P) for P in pp_]); st = np.concatenate([st, len(p) + np.cumsum(lens) - lens]); en = np.concatenate([en, len(p) + np.cumsum(lens)])
    own = np.concatenate([own, nc + np.repeat(np.arange(npd), lens)]); p = np.concatenate([p, *pp_]); r = np.concatenate([r, *pr_]); rk = np.concatenate([rk, *pr_])
    clod = np.concatenate([clod, len(big) + np.arange(npd)]); nc0, nc = nc, nc + npd
    C0 = np.array([p[a:b].mean(0) for a, b in zip(st, en)]); r0 = p - C0[own]

    # ---- run
    m_ = (k & ~hid).astype(float); soft = ndimage.gaussian_filter(np.where(m_ > 0, bot, 0.), 10) / np.maximum(ndimage.gaussian_filter(m_, 10), 1e-6)
    rad = np.hypot(X - CX, Y - CY); n9 = noise(XY, 4., 35) * .05
    BZ = np.where((m_ > 0) & (rad > 2.45 + n9) & (rad < 3.33 + n9), np.minimum(bot - .006, soft - .004 - .016 * (1 + noise(XY, 9., 36)) - .008 * (1 + noise(XY, 26., 37))), 0.)      # soil lies on the wall only, the stones of its face are bare
    BZ = ndimage.minimum_filter(BZ, 3) * (BZ > 0)                   # no drop at the edge of the bed
    q, v = p.copy(), np.zeros_like(p); wt = np.ones(len(p)); act = np.ones(len(p), bool); free = np.ones(nc, bool)
    Q = np.zeros((nc, 4)); Q[:, 0] = 1; Cc = C0.copy()
    on, wen = np.ones(len(HI), bool), np.full(len(HI), 99.); bon, bwen = np.ones(len(pr), bool), np.full(len(pr), 99.)
    lo, dim = np.array([-40., -40., -20.]), np.array([64, 64, 16]); hb = .046
    buf = np.empty((600000, 2), np.int64); npair = 0
    nf = F1 + 5 - f_start
    KC, KQ = np.zeros((nf + 1, nc, 3)), np.zeros((nf + 1, nc, 4)); KC[0], KQ[0] = Cc, Q
    I_, J_ = pr[:, 0].astype(np.int64), pr[:, 1].astype(np.int64)
    G = Z['G'].astype(float)
    ar = (S['D'], S['Do'], S['Dl'], S['Dh'], S['Dn'], S['box'], BZ, X[0, 0], Y[0, 0], h, G, Z['gx'][0], Z['gy'][0], Z['gx'][1] - Z['gx'][0])
    age = np.zeros(nc); loose = np.zeros(len(p), bool)
    for f in range(nf):
        for s_ in range(SUB):
            n = f * SUB + s_ + 1
            for t_, ids, V_, W_ in KICK:
                if t_ == n:
                    v[ids] += V_ + np.cross(W_, p[ids] - p[ids].mean(0))
            forward(p, q, v, dt, act, 16., loose)
            if s_ % 4 == 0:
                npair = pairs(p, r, own, free, hb, lo, dim, .004, buf)
            holds(p, HI, HJ, HA, M[n], HK, HB, on, dt, ts[n], HT, wen)
            bonds(p, wt, I_, J_, L0, BK, BB, bon, dt, ts[n], BT, bwen)
            stiff(p, r0, st, en, Cc, Q, free)
            knock(p, q, rk, wt, buf, npair, 2.5e-4, .5)
            hits(p, q, r, act, M[n], M[n - 1], *ar, .7, 3e-4)
            stiff(p, r0, st, en, Cc, Q, free)
            speeds(p, q, v, dt, act, .97)
        KC[f + 1], KQ[f + 1] = Cc, Q
        # clods that hang free or fall come apart by and by
        held = np.zeros(nc, bool); held[own[HI[on]]] = True
        b_ = np.flatnonzero(bon); co = connected_components(coo_matrix((np.ones(len(b_)), (own[I_[b_]], own[J_[b_]])), shape=(nc, nc)), False)[1]; loose = ~np.isin(co, np.unique(co[own[HI[on & (HJ >= 0)]]]))[own]
        new = ~held & (age == 0) & (np.linalg.norm(Cc - C0, axis=1) > .05)
        age[new] = ts[n]
        nb_ = np.flatnonzero(new)
        if len(nb_):
            m_ = np.isin(own[I_], nb_) & bon & same & (rng.uniform(size=len(I_)) < .8)
            cc = own[I_][m_]
            BT[m_] = ts[n] + .10 + .5 * np.random.default_rng(3).uniform(size=nc)[clod[cc]] + .25 * rng.uniform(size=nc)[cc]
        if f % 30 == 0:
            say('picture', f_start + f + 1, 'links steel', on[:len(near)].sum(), 'soil', on[len(near):].sum(), 'cells', bon.sum(), 'pairs', npair, 'moved', (np.linalg.norm(Cc - C0, axis=1) > .02).sum())
    # hemisphere
    s_ = np.sign((KQ[1:] * KQ[:-1]).sum(-1)); s_[s_ == 0] = 1
    KQ[1:] *= np.cumprod(s_, 0)[..., None]
    move = np.linalg.norm(KC - C0, axis=2).max(0)
    np.savez(out, f_start=f_start, KC=KC.astype('f4'), KQ=KQ.astype('f4'), C0=C0, move=move, cell=cell, TR=TR, X=X.astype('f4'), Y=Y.astype('f4'), top=top.astype('f4'), top_=top_.astype('f4'), bot=bot.astype('f4'),
             nor=nor.astype('f4'), BZ=BZ.astype('f4'), stone=stone.astype('f4'), far=far.astype('f4'), clod=clod, h=h, p0=C0[own] + r0, r=r, own=own, rk=rk, st=st, en=en, HI=HI, HJ=HJ, HA=HA, Hw=wen, bI=I_, bJ=J_, bw=bwen,
             ts=ts[::SUB], M=M[::SUB], Mall=M[::4], names=NAMES, age=age, come=come, zone=zone, late=late, filled=filled, under=under, low=low.astype('f4'), hid=hid, seeds=seeds, nc0=nc0,
             pdA=np.array([[q[1], q[2], q[7]] for q in PD]), pdV=np.array([[q[3], q[4], q[5], q[6]] for q in PD]), pdJ=np.array([[q[8], q[9]] for q in PD]))
    say('cells that move', (move > .002).sum(), 'of', nc)


if __name__ == '__main__':
    main()
