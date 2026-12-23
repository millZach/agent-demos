"""The skin of the giants: for every point of a body what the material needs to know, its relief, and what grows on it.
  python designc/hide.py body=near look=hero          reads giant/cache/body_near.npz (giant/RIG.md), writes giant/cache/hide_near_hero.npz
Same points, same order. The body is posed first, then V = V_posed + N_posed * h[:, None].
How the folds are found: the rig walks and reaches (strain()), the skin that gets squeezed there remembers in which direction, and folds lie across it. Everywhere else the skin is cracked in plates that are longer round a limb than along it.
 h        relief in metres along the normal        rest, wrap    places that stay on the skin; wrap is stretched along limbs and neck, so whatever is drawn in it runs round them
 m1 back, dust, wet, leather     m2 stripe, vein, scar, thin     m3 damp (where the lips meet, nostrils), horn, hollow (0 deep .. 1 proud), pale     m4 rub, mud, open sky, crack     m5 lid, throat and belly, wet rim of the eye, sole
 fold     cos and sin (0..1) of the place across a fold, for a wide and a narrow family of folds: 180 degrees = the bottom. They are smooth numbers, so the material can draw a crease far sharper than the points lie
 deep     how deep the wide and the narrow folds are here, clay in the folds, rust-coloured lichen
 fringe, locks, mane, manelocks, whiskers, crusts, seedlings: tied to point numbers, see hide_grow.py.     eye_*: the balls, see eyes().     face: back of the skull, then the directions across, along the muzzle and up"""
import math, os, pathlib, sys, time
import numba as nb, numpy as np
from scipy.sparse import csr_matrix, diags
from scipy.spatial import cKDTree
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; CACHE = ROOT / "giant" / "cache"
sys.path[:0] = [str(ROOT / "giant"), str(ROOT)]
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
smooth = lambda t: (lambda t: t * t * (3 - 2 * t))(np.clip(t, 0, 1))
step = lambda x, a, b: smooth((x - a) / (b - a))
lerp = lambda a, b, t: a + (b - a) * t
V3 = lambda *a: np.array(a, float)
PART = dict(body=0, neck=1, head=2, stripe=3, lips=4, lids=5, nail=6, sole=7, fan=8, eye=9, foot=10, belly=11, tail=12)
SUN = lambda heading: (245 + heading) % 360      # where the sun stands for an animal with this heading: degrees from its right side, anticlockwise (world.py)
LOOKS = dict(hero=dict(seed=5, age=.45, dust=1.0, mud=1.0, sun=SUN(115)), under=dict(seed=12, age=1.0, dust=.92, mud=1.1, damp=.95), a=dict(seed=23, age=.5, dust=1.05, mud=.9), b=dict(seed=37, age=.75, dust=.85, mud=1.15), c=dict(seed=41, age=.0, dust=.55, mud=.75), far=dict(seed=53, age=.4, dust=1.0, mud=1.0))
# ------------------------------------------------------------ noise and cells, as on the first giants
@nb.njit(parallel=True, fastmath=True, cache=True)
def _noise(P, seed):
    o = np.empty(len(P), np.float32)
    def h(i, j, k):
        n = (i * 374761393 + j * 668265263 + k * 2147483647 + seed * 144269) & 0xFFFFFFFF; n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF; n = ((n ^ (n >> 16)) * 1911520717) & 0xFFFFFFFF; return ((n ^ (n >> 15)) & 0xFFFFFF) / 8388607.5 - 1.0
    for q in nb.prange(len(P)):
        x, y, z = P[q, 0], P[q, 1], P[q, 2]; i, j, k = int(math.floor(x)), int(math.floor(y)), int(math.floor(z)); x -= i; y -= j; z -= k; u, v, w = x * x * x * (x * (x * 6 - 15) + 10), y * y * y * (y * (y * 6 - 15) + 10), z * z * z * (z * (z * 6 - 15) + 10); s = 0.0
        for a in range(2):
            for b in range(2):
                for c in range(2): s += h(i + a, j + b, k + c) * (u if a else 1 - u) * (v if b else 1 - v) * (w if c else 1 - w)
        o[q] = s
    return o
def noise(P, scale, octaves=3, seed=0, rough=.5):
    P = np.asarray(P, float) * scale; r, a, t = np.zeros(len(P), np.float32), 1.0, 0.0
    for i in range(octaves): r += a * _noise(P * 2 ** i + 17.3 * i, seed + 31 * i); t += a; a *= rough
    return r / t * 1.6
@nb.njit(parallel=True, fastmath=True, cache=True)
def _cells(V, A, B, N, e, S, wt, idx):
    n = len(V); d, j1, j2 = np.empty(n, np.float32), np.empty(n, np.int32), np.empty(n, np.int32)
    for i in nb.prange(n):
        b1 = b2 = 1e9; s1 = s2 = -1
        for k in range(idx.shape[1]):
            s = idx[i, k]; x, y, z = V[i, 0] - S[s, 0], V[i, 1] - S[s, 1], V[i, 2] - S[s, 2]; u = (x * A[i, 0] + y * A[i, 1] + z * A[i, 2]) / e[i]; v = x * B[i, 0] + y * B[i, 1] + z * B[i, 2]; w = (x * N[i, 0] + y * N[i, 1] + z * N[i, 2]) * .6; q = math.sqrt(u * u + v * v + w * w) * wt[s]
            if q < b1: b2, s2, b1, s1 = b1, s1, q, s
            elif q < b2: b2, s2 = q, s
        d[i], j1[i], j2[i] = (b2 - b1) * .5, s1, s2
    return d, j1, j2
def cells(V, A, B, N, area, size, stretch, seed, warp=.28, spread=.16):
    """Skin divided like dried mud. Distance to the nearest crack, and one steady random number for the crack and one for the plate. size: width of a plate in metres at each point; stretch: how much longer plates are along A than along B."""
    r = np.random.default_rng(seed); W = V + np.stack([noise(V, 1.3 / float(np.median(size)), 2, seed + i) for i in range(3)], 1) * (size * warp)[:, None]; p = area / (size ** 2 * stretch); m = min(max(int(p.sum() * 1.15), 40), len(V) // 3); pick = r.choice(len(V), m, replace=False, p=p / p.sum()); S = W[pick]
    j = cKDTree(S).query(W, 1, workers=WORK)[1]; w = area; c = np.stack([np.bincount(j, w * W[:, k], m) for k in range(3)], 1) / np.maximum(np.bincount(j, w, m), 1e-12)[:, None]; S = np.where(np.bincount(j, minlength=m)[:, None] > 0, lerp(S, c, .8), S); wt = np.exp(r.normal(0, spread, m)); idx = cKDTree(S).query(W, 18, workers=WORK)[1].astype(np.int32)
    d, a, b = _cells(W, A, B, N, stretch, S, wt, idx); lo, hi = np.minimum(a, b).astype(np.int64), np.maximum(a, b).astype(np.int64); h = ((lo * 7919 + hi * 104729) % 10007) / 10007.0; q = r.random(m); return d.astype(float), h, q[a]
WORK = int(os.environ.get("SL_THREADS", 8))
# ------------------------------------------------------------ folds: trains of waves that follow a direction, join and part like real creases
@nb.njit(parallel=True, fastmath=True, cache=True)
def _waves(V, N, S, SN, D, lam, sa, sb, ph, idx):
    n = len(V); C, Q = np.empty(n), np.empty(n)
    for i in nb.prange(n):
        c = s = 0.0
        for k in range(idx.shape[1]):
            j = idx[i, k]; f = N[i, 0] * SN[j, 0] + N[i, 1] * SN[j, 1] + N[i, 2] * SN[j, 2]
            if f <= .05: continue
            x, y, z = V[i, 0] - S[j, 0], V[i, 1] - S[j, 1], V[i, 2] - S[j, 2]; b = x * D[j, 0] + y * D[j, 1] + z * D[j, 2]; r = x * x + y * y + z * z - b * b; g = f * math.exp(-.5 * (r / (sa[j] * sa[j]) + b * b / (sb[j] * sb[j]))); p = 6.283185307 * b / lam[j] + ph[j]; c += g * math.cos(p); s += g * math.sin(p)
        C[i], Q[i] = c, s
    return C, Q
def folds(V, N, B, area, lam, seed, long=1.9, wide=.72, wander=.20, calm=5, K=28):
    """Folds a distance lam apart, lying across B. Returns cos and sin of the place across the fold (the bottom is at 180 degrees) and how orderly they lie (about 1; 0 where two trains meet)."""
    r = np.random.default_rng(seed); p = area * 3.4 / (lam ** 2 * long); m = min(max(int(p.sum()), 60), len(V) // 3); pick = r.choice(len(V), m, replace=False, p=p / p.sum()); S, SN = V[pick], N[pick]; D = unit(B[pick] + r.normal(0, wander, (m, 3))); D = unit(D - SN * (D * SN).sum(1)[:, None]); L = lam[pick] * np.exp(r.normal(0, .17, m)); sb = wide * L; sa = sb * long; ph = r.uniform(0, 6.283185, m); T = cKDTree(S); idx = T.query(S, K, workers=WORK)[1]
    for _ in range(calm): c, s = _waves(S, SN, S, SN, D, L, sa, sb, ph, idx); ph = np.arctan2(s, c)      # neighbours agree on where the folds lie, so creases grow long
    c, s = _waves(V, N, S, SN, D, L, sa, sb, ph, T.query(V, K, workers=WORK)[1]); q = np.hypot(c, s); return c / np.maximum(q, 1e-9), s / np.maximum(q, 1e-9), np.clip(q / np.median(q), 0, 2)
# ------------------------------------------------------------ the surface
class Mesh:
    """soft(x, s): x averaged over the skin within about s metres. broad(x, r): the same for wide r, through a thinned cloud."""
    def __init__(s, V, F, N):
        s.V, s.F, s.N, s.n = V.astype(float), F, N.astype(float), len(V); a, b, c, d = (s.V[F[:, i]] for i in range(4)); s.fa = np.linalg.norm(np.cross(c - a, d - b), axis=1) / 2; s.area = sum(np.bincount(F[:, i], s.fa / 4, s.n) for i in range(4)) + 1e-12
        E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); M = csr_matrix((np.ones(2 * len(E), np.float32), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (s.n, s.n)); M.data[:] = 1; s.M = (diags((1 / np.maximum(np.asarray(M.sum(1)).ravel(), 1)).astype(np.float32)) @ M).tocsr().astype(np.float32); s.h2 = np.maximum((s.M @ (s.V ** 2).sum(1)) - 2 * (s.V * (s.M @ s.V)).sum(1) + (s.V ** 2).sum(1), 1e-8); s.gap = float(np.sqrt(np.median(s.h2))); s.h2low = float(np.percentile(s.h2, 4))
    def soft(s, x, sigma):
        x = np.asarray(x, np.float32); n = max(int(math.ceil(2 * sigma ** 2 / (.8 * s.h2low))), 1)
        if n > 90 and s.n > 2e4: return s.broad(x, sigma).astype(np.float32)
        k = np.clip(2 * sigma ** 2 / (n * s.h2), 0, .85).astype(np.float32); k = k if x.ndim == 1 else k[:, None]
        for _ in range(n): x = x + ((s.M @ x) - x) * k
        return x
    def broad(s, x, r):
        x = np.asarray(x, float); one = x.ndim == 1; x = x[:, None] if one else x; g = np.floor(s.V / (r * .7)).astype(np.int64); ax = np.abs(s.N).argmax(1); sg = (s.N[np.arange(s.n), ax] > 0); key = ((g[:, 0] + 4096) * 8192 + g[:, 1] + 4096) * 8192 + g[:, 2] + 4096; key = key * 8 + ax * 2 + sg; _, j = np.unique(key, return_inverse=True); j = j.ravel(); m = j.max() + 1; w = np.bincount(j, s.area, m); av = lambda q: np.stack([np.bincount(j, s.area * q[:, c], m) for c in range(q.shape[1])], 1) / w[:, None]; C, CN, X = av(s.V), unit(av(s.N)), av(x)
        d, i = cKDTree(C).query(s.V, min(14, m), workers=WORK); k = np.exp(-.5 * (d / r) ** 2) * np.maximum((CN[i] * s.N[:, None]).sum(2), .02) * w[i]; k /= np.maximum(k.sum(1, keepdims=True), 1e-12); o = (X[i] * k[..., None]).sum(1); return o[:, 0] if one else o
def normals(V, F): n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); return unit(np.stack([np.bincount(F.ravel(), np.repeat(n[:, c], 4), len(V)) for c in range(3)], 1))
def near(line, V, limit=np.inf): d, i = cKDTree(line).query(V, workers=WORK, distance_upper_bound=limit); return d, np.minimum(i, len(line) - 1)
# ------------------------------------------------------------ where the skin is squeezed
def strain(z, R, m):
    """Swing the legs and the neck through their usual ways and measure on every quad how much and in which direction the skin is pressed together. Returns a tensor per point: squeeze x direction x direction."""
    keep = HERE / "cache" / f"squeeze_{m.n}_{abs(hash((float(z['w'].sum()), float(m.V.sum())))) % 10 ** 9}.npy"
    if keep.exists(): return np.load(keep)
    names = list(getattr(R, "names", R.rig.b)); V, F = m.V, m.F; W, w = z["W"].astype(int), z["w"].astype(float); w = w / np.maximum(w.sum(1, keepdims=True), 1e-9); H = np.c_[V, np.ones(m.n)]; feet = lambda a, b, c, d: dict(FL=a, FR=b, HL=c, HR=d); up, fw, bk = (0, -.35, .75), (0, .95, .0), (0, -.95, .06)
    todo = [(feet(fw, bk, bk, fw), (0, 3.75, 6.3), (0, .8, -.62)), (feet(bk, fw, fw, bk), (1.5, 3.1, 7.5), (.75, .62, -.15)), (feet(up, up, up, up), (-1.5, 3.1, 7.5), (-.75, .62, -.15)), (feet(up, fw, up, bk), (0, 2.55, 8.55), (0, .95, .25))]; K = np.zeros((m.n, 6))
    a, b, c, d = (F[:, i] for i in range(4)); e = lambda X: ((X[b] - X[a] + X[c] - X[d]) / 2, (X[d] - X[a] + X[c] - X[b]) / 2); p, q = e(V); t1 = unit(p); n = unit(np.cross(p, q)); t2 = np.cross(n, t1); p1 = (p * t1).sum(1); q1, q2 = (q * t1).sum(1), (q * t2).sum(1); q2 = np.where(np.abs(q2) < 1e-7, 1e-7, q2)
    for ft, poll, look in todo:
        try: P = R.stand(ft); R.reach(P, poll, look); P.rest()
        except Exception as x: print("a pose was left out:", x, flush=True); continue
        D = np.stack([P.D[k][:3] for k in names]); X = sum(np.einsum("nij,nj->ni", D[W[:, k]], H) * w[:, k:k + 1] for k in range(W.shape[1])); u, v = e(X); g11, g12, g22 = (u * u).sum(1), (u * v).sum(1), (v * v).sum(1); i1 = 1 / p1; s = -q1 / (p1 * q2); i2 = 1 / q2      # inverse of [[p1, q1], [0, q2]]
        c11 = g11 * i1 * i1; c12 = i1 * (g11 * s + g12 * i2); c22 = s * s * g11 + 2 * s * i2 * g12 + i2 * i2 * g22; mid, dif = (c11 + c22) / 2, np.hypot((c11 - c22) / 2, c12); lo = np.sqrt(np.maximum(mid - dif, 1e-6)); th = .5 * np.arctan2(2 * c12, c11 - c22) + math.pi / 2; dr = np.cos(th)[:, None] * t1 + np.sin(th)[:, None] * t2; k = np.clip(1 - lo, 0, .7) * m.fa
        for j, (x, y) in enumerate(((0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2))): K[:, j] += sum(np.bincount(F[:, i], k * dr[:, x] * dr[:, y], m.n) for i in range(4)) / (4 * m.area)
    keep.parent.mkdir(exist_ok=True); np.save(keep, K); return K
def across(K, N, along):
    """Main direction of the tensor within the skin, pointing the way `along` points; how strong, and how clear it is."""
    a = unit(np.cross(N, np.where(np.abs(N[:, 2:]) < .9, V3(0, 0, 1), V3(1, 0, 0)))); b = np.cross(N, a); xx, yy, zz, xy, xz, yz = K.T; f = lambda p, q: p[:, 0] * q[:, 0] * xx + p[:, 1] * q[:, 1] * yy + p[:, 2] * q[:, 2] * zz + (p[:, 0] * q[:, 1] + p[:, 1] * q[:, 0]) * xy + (p[:, 0] * q[:, 2] + p[:, 2] * q[:, 0]) * xz + (p[:, 1] * q[:, 2] + p[:, 2] * q[:, 1]) * yz; aa, bb, ab = f(a, a), f(b, b), f(a, b); th = .5 * np.arctan2(2 * ab, aa - bb); B = np.cos(th)[:, None] * a + np.sin(th)[:, None] * b; r = np.hypot((aa - bb) / 2, ab); s = (aa + bb) / 2; B = B * np.where((B * along).sum(1) < 0, -1.0, 1.0)[:, None]; return B, s + r, r / np.maximum(s, 1e-9)
tensor = lambda v, k: np.stack([v[:, 0] ** 2, v[:, 1] ** 2, v[:, 2] ** 2, v[:, 0] * v[:, 1], v[:, 0] * v[:, 2], v[:, 1] * v[:, 2]], 1) * np.asarray(k)[..., None]
# ------------------------------------------------------------ the whole skin
def build(z, look, say=True):
    import reacher as rc
    t0 = time.time(); tell = lambda *a: say and print(f"{time.time() - t0:5.0f} s", *a, flush=True); L = LOOKS[look]; sd, age = L["seed"], L["age"]; rng = np.random.default_rng(sd * 31); R = rc.Reacher(); V, F = z["V"].astype(float), z["F"].astype(np.int64); N = z["N"].astype(float) if "N" in z else normals(V, F); m = Mesh(V, F, N); n = m.n; part = z["part"].astype(int); is_ = lambda *k: np.isin(part, [PART[q] for q in k]).astype(float)
    if "mask" in z: MN = [str(q) for q in z["masks"]]; MK = z["mask"].astype(np.float32) / 255; ALIAS = dict(stripe="bare", lids="lid", fan="ear"); is_ = lambda *k: np.clip(sum(MK[:, MN.index(ALIAS.get(q, q))] for q in k), 0, 1).astype(float)
    soft, broad = m.soft, m.broad; fine = float(np.clip(m.gap / .012, 1, 6))
    loose, bony, sky = (np.asarray(z[k], float).ravel() for k in ("loose", "bony", "sky")); along = unit(z["along"].astype(float)); H = R.rig.head("head") if hasattr(R.rig, "head") else rc.POLL; q = V - rc.POLL; hx, hf, hu = q[:, 0], q @ rc.FH, q @ rc.UH; head = broad(is_("head", "stripe", "lips", "lids"), .13); head = step(head + .10 * noise(V, 3.0, 2, 181 + sd), .12, .92); height = V[:, 2]
    tell(f"{n} points, {m.gap * 100:.1f} cm apart, {m.area.sum():.0f} square metres")
    # ---- which limb, and how far along it
    leg, far_ = np.full(n, -1), np.zeros((n, 3)); best = np.full(n, .62)
    for li, (k, sx) in enumerate((k, sx) for k in "FH" for sx in (-1, 1)):
        g = rc.LEGS[k]; h_, k_, a_ = (V3(*g[j]) * V3(sx, 1, 1) for j in ("hip", "knee", "ankle")); Q = np.vstack([lerp(h_, k_, np.linspace(0, 1, 60)[:, None]), lerp(k_, a_, np.linspace(0, 1, 60)[1:, None]), lerp(a_, a_ * V3(1, 1, 0), np.linspace(0, 1, 40)[1:, None])]); T = unit(np.gradient(Q, axis=0)); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; O = np.cumsum(T * np.gradient(s)[:, None] * (1.5 * step(s, 0, .5))[:, None], axis=0); d, i = near(Q, V); ok = (d < best) & ((V[:, 0] * sx) > .05) & (s[i] > .05); best[ok] = d[ok]; leg[ok] = li; far_[ok] = O[i[ok]]
    from sculpt import spline
    Q = spline(rc.NECK, 200); T = unit(np.gradient(Q, axis=0)); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; O = np.cumsum(T * np.gradient(s)[:, None] * (1.3 * step(s, .5, 1.4))[:, None], axis=0); d, i = near(Q, V); ok = (leg < 0) & (is_("neck", "head", "stripe", "lips", "lids") > .3); far_[ok] = O[i[ok]]; neckness = broad(np.where(ok, step(s[i], .3, 1.2), 0), .10) * (1 - head); wrap = V + soft(far_, .05); legs = soft((leg >= 0) * 1.0, .05); wrap = wrap + (V - rc.POLL) * (.55 * head)[:, None]
    # ---- the direction in which the skin is pressed, from the moving rig, the limb and the face
    K = tensor(along, .10); squeeze = np.zeros(n)
    if "W" in z and hasattr(R, "names"): S = broad(strain(z, R, m), .045); squeeze = np.clip(S[:, :3].sum(1), 0, 1.5); K = K + S * 1.0
    ey = z["eyes"].astype(float) if "eyes" in z else np.array([[*(rc.POLL + rc.X * sx * .150 + rc.FH * .555 + rc.UH * .085), rc.EYE, sx * .86, .5, 0] for sx in (-1, 1)]); eyed = np.full(n, 9.0)
    for e in ey: r_ = V - e[:3]; dd = np.linalg.norm(r_, axis=1); eyed = np.minimum(eyed, dd / e[3]); o = unit(r_ - N * (r_ * N).sum(1)[:, None]); K = K + tensor(o, 1.2 * step(dd / e[3], 2.6, 1.3) * head)
    K = broad(K, .05) if n > 2e4 else K; B, press, clear = across(K, N, along); A = np.cross(B, N); tell(f"squeezed most {np.percentile(squeeze, 99):.2f}, folds follow the movement")
    # ---- places: open back, rubbed spots, soft parts
    stripe, lip, lid, nail, sole = (soft(is_(k), .008 if k != "sole" else .02) for k in ("stripe", "lips", "lids", "nail", "sole")); stripe = np.clip(soft(np.asarray(z["bare"], float).ravel(), .006) if "bare" in z else stripe * 1.05, 0, 1); lid = step(eyed + .07 * noise(V, 7.0, 3, 161 + sd), 1.56, 1.30) * head; belly = soft(is_("belly"), .06); foot = soft(is_("foot", "nail", "sole"), .03); low = ((V - soft(V, .05)) * N).sum(1); wide_ = ((V - broad(V, .16)) * N).sum(1)
    top = step(broad(N[:, 2], .05), -.15, .55); damp = damp_line(rc, R, V, N, part, z.get("slit")); tips = lip * step(hf, 1.52, 1.68)
    back = np.clip(top * step(height, 2.9, 4.0) * (1 - head) + .55 * (1 - legs) * (1 - neckness) * step(height, 2.6, 3.4), 0, 1) * (1 - .55 * neckness * (1 - top)); back = soft(back, .06); knees = np.zeros(n)
    for k in "FH":
        for sx in (-1, 1):
            g = rc.LEGS[k]; kn = V3(*g["knee"]) * V3(sx, 1, 1); an = V3(*g["ankle"]) * V3(sx, 1, 1); w = (V[:, 0] * sx > 0) * (leg >= 0); knees = np.maximum(knees, w * np.exp(-((height - kn[2]) / .34) ** 2)); knees = np.maximum(knees, .85 * w * np.exp(-((height - an[2]) / .22) ** 2))
    out_ = step(low, .001, .012) + .8 * step(wide_, .01, .05); rub = np.clip(knees * step(wide_, .0, .05) * .9 + belly * .55 * step(N[:, 2], -.5, -.9) + .45 * bony * step(wide_, .01, .05) * (1 - back), 0, 1); rub = soft(np.maximum(rub, .9 * tips), .02); work = np.clip(1.5 * squeeze + .75 * loose + .45 * knees, 0, 1.3) * (1 - .55 * bony); work = soft(work, .03); leather = np.clip(work + .45 * neckness + .35 * legs, 0, 1)
    # ---- plates, as on the first giants: wide on the open back, small on the face, drawn out round the limbs
    size = lerp(.135, .215, back) * (1 - .30 * np.clip(knees, 0, 1)) * (1 - .22 * neckness); size = lerp(size, .062, head); size = lerp(size, .085, foot * (1 - head)); size = np.maximum(size * (1 - .30 * bony), 3.6 * m.gap); st = 1.12 + 2.1 * leather * np.clip(clear, 0, 1) + .7 * legs + .4 * neckness; size, st = soft(size, .04).astype(float), np.clip(soft(st, .05), 1, 4.4).astype(float); d1, h1, q1 = cells(V, A, B, N, m.area, size, st, 11 + sd); small = np.maximum(size * .40, 3.0 * m.gap); d2, h2, q2 = cells(V, A, B, N, m.area, small, np.clip(st * 1.1, 1, 4.6), 57 + sd)
    calm = np.clip(1 - .93 * stripe, 0, 1) * (1 - nail) * (1 - .35 * lip) * (1 - .7 * lid) * (1 - .55 * sole) * step(eyed, 1.22, 1.75); rim = step(eyed, 1.20, 1.07) * head; w1 = np.clip(lerp(.017, .012, leather) * (1 - .55 * head), 1.15 * m.gap, None); s1 = np.clip(.30 + 1.0 * h1, 0, 1) ** 1.3; s2 = np.clip(1.35 * h2 - .25, 0, 1); c1 = np.exp(-(d1 / w1) ** 2) * s1; c2 = np.exp(-(d2 / (.62 * w1)) ** 2) * s2; tell("plates")
    slack = np.clip(.60 + .85 * noise(V, .75, 2, 91 + sd) + .4 * knees, .15, 1.25); dep1 = (.0092 * back + .0058 * (1 - back) + .0035 * leather) * (1 + .35 * age) * slack * (1 - .55 * head) * (1 - .35 * work); dep2 = (.0042 * back + .0036 * (1 - back)) * slack * (1 - .4 * head); dome = np.minimum(d1 / (size * .5), 1) ** .6; curl = np.exp(-((d1 - 2.3 * w1) / (1.1 * w1)) ** 2) * back * s1
    h = calm * (-dep1 * c1 - dep2 * c2 + (.0046 * leather + .0015) * slack * (1 - .6 * head) * (dome - .5) + .0024 * curl * slack + .0034 * back * (q1 - .5))
    # ---- folds across the squeeze: a wide family that is cut into the body, a narrow one the material draws
    lam1 = lerp(.120, .078, np.clip(bony + .5 * head, 0, 1)) * lerp(1.0, 1.30, np.clip(loose, 0, 1)) * (1 - .30 * neckness * (1 - loose)); lam1 = lerp(lam1 * np.exp(.55 * noise(V, 1.05, 2, 127 + sd)), .050, head); lam1 = np.maximum(soft(lam1 * (1 - .35 * lip), .03), 5.0 * m.gap).astype(float); C1, S1, o1 = folds(V, N, B, m.area, lam1, 101 + sd, long=2.7, wide=.66, wander=.15, calm=8); lam2 = np.maximum(lam1 * .40, 3.6 * m.gap).astype(float); C2, S2, o2 = folds(V, N, B, m.area, lam2, 207 + sd, long=1.7, wander=.30); pt = lambda c, s: 1 - np.abs(np.arctan2(s, c)) / math.pi; f1, f2 = pt(C1, S1), pt(C2, S2); C3, S3, o3 = folds(V, N, B, m.area, (lam1 * 2.7).astype(float), 303 + sd, long=2.6, wide=.7, wander=.12, calm=8); chief = step(pt(C3, S3), .62, .10) * np.clip(o3 * 1.4, 0, 1)
    here = np.clip(.62 + 1.1 * noise(V, 1.15, 3, 131 + sd), .05, 1.25); deep1 = np.clip(work * 1.05 + .30 * neckness + .16 * legs + .10 * head + .10, 0, 1.15) * here * np.clip(o1 * 1.3, 0, 1); deep1 = np.clip(deep1 * (1 - .75 * back * (1 - .5 * work)) * lerp(.26, 1.12, chief) * lerp(np.clip(.95 + 1.5 * noise(V, 2.7, 2, 133 + sd), .12, 1.15), 1, .35 * chief), 0, 1); deep2 = np.clip(.25 + .65 * lip + .75 * work + .35 * bony + .25 * neckness + .2 * head, 0, 1) * np.clip(.55 + 1.2 * noise(V, 1.9, 3, 137 + sd), 0, 1) * np.clip(o2 * 1.3, 0, 1)
    dep = np.clip(.088 * lam1, .003, .0125); narrow = np.clip(.115 + .10 * noise(V, 3.3, 2, 139 + sd), .05, .2); h += calm * deep1 * dep * (1.05 * f1 ** .42 - .74 - .60 * np.exp(-(f1 / narrow) ** 2)); h += calm * deep2 * np.clip(.07 * lam2, .001, .004) * (f2 ** .7 - .6) * (m.gap < .016); tell(f"folds {np.median(lam1) * 100:.0f} and {np.median(lam2) * 100:.1f} cm apart")
    # ---- warts and grains, vessels under thin skin, scars
    w3 = noise(V, 9.0, 2, 5 + sd); h += calm * (.0024 * np.clip(w3 - .25, 0, 1) * 2 + .0028 * noise(V, 2.1, 3, 9 + sd)) * (1 - .6 * head); fv = np.abs(noise(V * (1, 1, .55), 1.9, 2, 77 + sd)); vein = np.exp(-(fv / .035) ** 2) * step(noise(V, .8, 2, 78 + sd), -.05, .25) * (1 - back) * (1 - head) * step(height, 1.1, 1.6) * np.clip(.4 + legs + neckness, 0, 1); vein = soft(vein, .010); h += .008 * vein * calm; scar = np.zeros(n)
    for Q, r_, amp in scars(rc, sd, age): Q = spline(np.array(Q), 90); Q = V[cKDTree(V).query(Q)[1]]; Q = np.stack([np.convolve(np.pad(Q[:, c], 6, mode="edge"), np.ones(13) / 13, "valid") for c in range(3)], 1); d, i = near(Q, V, .25); u = i / 89; r2 = max(r_, 1.3 * m.gap); pr = np.where(np.isfinite(d), np.exp(-(np.minimum(d, 9) / (r2 * (.30 + .55 * np.sin(np.pi * np.clip(u, .02, .98)) ** .5) * (1 + .45 * noise(V, 13.0, 2, 171 + sd)))) ** 2), 0) * np.clip(.85 + .5 * noise(V, 6.0, 2, 173 + sd), .3, 1); on = (N * N[cKDTree(V).query(Q)[1]][i]).sum(1) > .2; scar = np.maximum(scar, pr * on * amp); h += on * np.where(np.isfinite(d), .010 * pr - .018 * np.exp(-(np.minimum(d, 9) / (r2 * .32)) ** 2), 0) * amp
    crest = step(np.abs(V[:, 0]), .11, .035) * step(N[:, 2] * .7 - N[:, 1] * .7, .20, .62) * np.maximum(neckness, step(V[:, 1], .7, 1.3) * step(V[:, 2], 4.5, 4.9)) * (1 - step(hf, .02, .16)) * np.clip(.75 + .8 * noise(V, 2.3, 2, 73 + sd), .1, 1)   # where the hair stands on the ridge of the neck; bodies without hair get a dark, slightly ragged line there
    lim_ = .0016 + .028 * step(eyed, 1.38, 2.1); h = np.clip(h, -np.minimum(.028, lim_), np.minimum(.022, lim_)); h = h * step(eyed, 1.0, 1.25) * (1 - .62 * soft(foot * step(low, .0005, -.007), .012)) + (m.gap > .016) * crest * np.clip(.010 + .034 * noise(V, 6.0, 2, 75 + sd), -.004, .026); V2 = V + N * h[:, None]; tell("relief"); gap_ = foot * step(low, -.001, -.012); knob = step(low, -.001, .010)
    # ---- what lies on it
    lap = ((V2 - soft(V2, 2.4 * m.gap)) * N).sum(1); lap2 = ((V2 - soft(V2, 7 * m.gap)) * N).sum(1); hollow = np.clip(.5 + lap / (.010 * fine) + lap2 / (.045 * fine), 0, 1); N2 = normals(V2, F); big, mid = noise(V, .45, 3, 21 + sd), noise(V, 1.7, 4, 22 + sd); line = 1.02 + .22 * noise(V * (1, 1, .30), .9, 3, 23 + sd) + .10 * noise(V * (1, 1, .2), 5.0, 2, 24 + sd); on_leg = ((leg >= 0) | (foot > .3)) * 1.0; wet = np.clip((.40 + .45 * (line - 1.02) + .22 * noise(V, 2.6, 3, 175 + sd) - height) / .16, 0, 1) * on_leg; dry = step(height, 1.05, .35) * np.clip(.26 + .60 * np.clip(N2[:, 2], 0, 1) + .35 * knob + .95 * noise(V, 1.9, 3, 177 + sd) - .9 * gap_, 0, 1); edge_ = step(height, .13, .03) * on_leg; wet = np.maximum(wet * (1 - .5 * dry) * L.get("damp", 0), np.maximum(.62 * gap_ * step(height, .9, .5), .55 * edge_ * np.clip(.8 + 1.2 * noise(V, 3.0, 2, 181 + sd), 0, 1))); mud = (step(height, 3.0, 1.2) * on_leg + .35 * step(height, 3.0, 2.3) * belly) * L["mud"]
    N3 = normals(V + N * (2.4 * h)[:, None], F); streak = noise(V * (2.3, 2.3, .42), 1.0, 3, 29 + sd); rubbed = np.clip(work, 0, 1) * (1 - .65 * back); up_ = .30 * N3[:, 2] + .70 * broad(N[:, 2], .10); dust = step(up_, .02, .78) * (.35 + .65 * sky) * step(height, 2.3, 3.9); dust = np.clip(dust * (.84 + .80 * big + .60 * mid + .30 * streak) * (1 - .6 * rubbed), 0, 1) * (1 - .55 * head); run = step(noise(V * (3.2, 3.2, .30), 1.0, 3, 25 + sd), .20, .60) * step(height, 2.3, 3.5) * .46 * (1 - .5 * rubbed); coat = step(height, 2.35, 4.75) * (.30 + .70 * step(broad(N[:, 2], .12), -.35, .60)) * (1 - .75 * neckness * (1 - top)) * (1 - head) * (1 - .9 * belly) * (1 - .8 * legs * step(height, 3.7, 3.0)) + .55 * big + .42 * mid + .34 * streak * step(height, 4.6, 3.4); cover = step(coat + .24 * (q1 - .5) + .08 * (q2 - .5), .52, 1.40) * (1 - head) * step(height, 2.1, 2.8); near_ground = on_leg * step(height, 1.55, .10) * np.clip(.42 + .40 * np.clip(N3[:, 2], 0, 1) + .25 * knob + .9 * noise(V, 1.3, 3, 179 + sd), 0, 1) * (1 - gap_)
    dust = np.clip(np.maximum.reduce([dust, run * sky * step(up_, -.30, .15) * (1 - head), cover * (.62 + .25 * mid), .80 * dry, .80 * near_ground]) * L["dust"], 0, 1) * (1 - .9 * stripe) * (1 - lid) * (1 - damp)
    fill = np.maximum(step(coat, .02, .44) * np.clip(.75 + .9 * noise(V, 1.4, 3, 141 + sd), 0, 1), .80 * np.clip(-.02 + 1.5 * noise(V, .62, 3, 145 + sd), 0, 1) * step(height, 1.9, 2.8)) * (1 - head) * (1 - .8 * belly) * (1 - .7 * neckness * step(height, 6.2, 5.0)) * (1 - .75 * legs * step(height, 2.8, 2.0)) * step(height, 1.8, 2.5) * L["dust"]                                                       # dry clay that stayed in the folds
    pale = np.zeros(n); thin = np.clip(squeeze * .5 + .7 * step(loose, .55, 1.0) * (1 - back), 0, 1) * (1 - head)
    for e in ey:                                                                                                       # a pale patch round each eye, drawn out backwards and down the cheek
        o = V - e[:3]; f, u = o @ rc.FH / e[3], o @ rc.UH / e[3]; sidew = np.sign(V[:, 0]) == np.sign(e[0]); r_ = np.hypot(np.where(f > 0, f / 2.0, f / 2.9), np.where(u > 0, u / 1.75, u / 2.5) + .10 * f); wob = .16 * noise(V, 9.0, 3, 151 + sd); pale = np.maximum(pale, sidew * step(r_ + wob, 1.04, .80) * step(eyed, 1.18, 1.42))
    pale = np.maximum(pale, .8 * step(hf, 1.02, 1.30) * step(np.abs(hx), .045, .085) * step(hu, -.03, -.10) * head * step(noise(V, 7, 3, 155 + sd), -.35, .2)); pale = pale * (1 - stripe) * (1 - .6 * lip) * (1 - lid) * (1 - damp); tell("dust, wet, marks")
    pack = lambda *c: np.stack([np.clip(np.broadcast_to(x, n), 0, 1) for x in c], 1).astype(np.float32); o = dict(h=h.astype(np.float32), rest=V.astype(np.float32), wrap=wrap.astype(np.float32), m1=pack(back, dust, wet, leather), m2=pack(stripe, vein, scar, thin), m3=pack(damp, nail, hollow, pale), m4=pack(rub, mud, sky, np.maximum(c1, .6 * c2) * calm), m5=pack(lid, np.maximum(belly, step(loose, .4, .9) * neckness), rim, np.maximum(sole, crest * (.95 if m.gap > .016 else .60))), fold=pack(*(.5 + .5 * q for q in (C1, S1, C2, S2))), deep=pack(deep1 * calm, deep2 * calm, fill, 0))
    grow(o, z, m, rc, L, dict(back=back, neckness=neckness, head=head, legs=legs, leg=leg, belly=belly, loose=loose, stripe=stripe, lip=lip, lid=lid, hx=hx, hf=hf, hu=hu, eyed=eyed, foot=foot, rub=rub, sky=sky, dust=dust, B=B, A=A)); o.update(eyes(ey, rc)); o.update(fans(z, sd, age)); o["face"] = np.stack([rc.POLL, rc.X, rc.FH, rc.UH]).astype(np.float32); tell("done"); return o
def damp_line(rc, R, V, N, part, slit=None):
    """1 where the lips meet and inside the nostrils, 0 a finger's width beside it."""
    from sculpt import spline
    o = np.zeros(len(V)); k = np.flatnonzero(np.isin(part, (2, 3, 4)))
    if slit is not None: o = np.clip(np.asarray(slit, float).ravel(), 0, 1); lines = []
    else:
     try: S = R.sculpt(R.stand()); lines = rc.mouth(R.stand(), S)
     except Exception as x: print("no mouth line from the body:", x); lines = [np.array([rc.H(a * sx, b, c) for a, b, c in spline(np.array([(.090, 1.46, -.140), (.125, 1.30, -.136), (.145, 1.06, -.138), (.165, .84, -.126), (.190, .64, -.104)]), 120)]) for sx in (-1, 1)]
    for q in lines: d, i = near(np.asarray(q, float), V[k], .08); e = np.interp(i, [0, .7 * len(q), len(q) - 1], [1, .8, 0]); o[k] = np.maximum(o[k], e * np.where(np.isfinite(d), np.exp(-(np.minimum(d, 1) / .0125) ** 2), 0))
    for sx in (-1, 1): d, i = near(np.array([rc.H(a * sx, b, c) for a, b, c in spline(np.array([(.055, 1.46, .055), (.082, 1.55, .040), (.104, 1.61, -.010)]), 40)]), V[k], .08); o[k] = np.maximum(o[k], np.where(np.isfinite(d), np.exp(-(np.minimum(d, 1) / .016) ** 2), 0))
    return o
def scars(rc, sd, age):
    """Long healed rakes on flank and shoulder, short nicks on the neck; more on the old ones. Points near the skin; they snap to it."""
    r = np.random.default_rng(sd * 5 + 1); o = []; sx = r.choice([-1, 1])
    for i in range(int(round(5 * age))): x = i * .15; o.append(([(sx * 1.1, -.10 - x, 3.75), (sx * 1.15, -.42 - .9 * x, 3.45), (sx * 1.1, -.80 - .8 * x, 3.22), (sx * 1.0, -1.18 - .7 * x, 3.06)], .030 * r.uniform(.7, 1.15), r.uniform(.55, 1)))
    for i in range(int(round(3 * age))): x = i * .12; o.append(([(-sx * 1.05, 1.30 - x, 4.25), (-sx * 1.1, 1.42 - x, 3.85), (-sx * 1.05, 1.36 - x, 3.45)], .024 * r.uniform(.8, 1.2), r.uniform(.5, .95)))
    for i in range(int(round(7 * age))): y = r.uniform(1.9, 3.1); s = r.choice([-1, 1]); zc = np.interp(y, [1.9, 2.7, 3.1], [4.7, 5.8, 7.0]) + r.uniform(-.2, .3); a = r.uniform(-.6, .6); l = r.uniform(.08, .26); o.append(([(s * .6, y - l * math.sin(a), zc - l * math.cos(a)), (s * .62, y + .02, zc), (s * .6, y + l * math.sin(a), zc + l * math.cos(a))], .016 * r.uniform(.7, 1.3), r.uniform(.4, .8)))
    return o
# ------------------------------------------------------------ what grows on it, tied to point numbers
def pick(r, w, k):
    """Up to k different points, drawn with the weights w."""
    k = min(int(k), int((w > 0).sum())); return r.choice(len(w), k, replace=False, p=w / w.sum()) if k > 0 else np.zeros(0, int)
def grow(o, z, m, rc, L, a):
    """fringe: coarse hair in locks under breast and belly and behind the upper legs; mane: thin short hair along the ridge of the neck. Rows: point, lock, length, three random numbers; locks: the middle point of each lock.
    whiskers: point, length, direction in the skin's own frame (out, along the muzzle's way on the skin, across it), thickness, bend.     crusts: point, radius, turn, height, two shifts.     seedlings: point, height, turn, lean, opening, dead (0 or 1); they stand in clumps"""
    V, N = m.V, m.N; sd, age = L["seed"], L["age"]; r = np.random.default_rng(sd * 3 + 1); z_, y, x = V[:, 2], V[:, 1], V[:, 0]; n = m.n; tree = None; under = step(N[:, 2], -.30, -.78)
    want = (z["part"] == PART["tail"]) * step(z_, 2.35, 1.85) * step(np.abs(x) + .02 * noise(V, 9, 2, 71 + sd), .015, .05); ridge = step(np.abs(x), .10, .03) * step(N[:, 2] * .7 - N[:, 1] * .7, .25, .7) * np.maximum(a["neckness"], step(y, .7, 1.3) * step(z_, 4.5, 4.9)) * (1 - step(a["hf"], .02, .16)); ridge = ridge * np.clip(.7 + .8 * noise(V, 2.3, 2, 73 + sd), .1, 1)
    def hairs(want, many, most, lo, hi, reach, per):
        w = want * m.area; k = int(min(w.sum() * many, most)); live = np.flatnonzero(want > .05)
        if k < 1 or len(live) < 10: return np.zeros((0, 8), np.float32), np.zeros(0, np.int32)
        lk = pick(r, w, k); T = cKDTree(V[live]); rows = []
        for li, c in enumerate(lk):
            q = r.integers(*per); nb_ = live[np.atleast_1d(T.query(V[c], q * 3, distance_upper_bound=reach)[1]).clip(0, len(live) - 1)]; nb_ = nb_[np.linalg.norm(V[nb_] - V[c], axis=1) < reach]; ln = r.uniform(lo, hi) * (.55 + .6 * want[c]) * r.choice([1, 1, 1, 1.5])
            for j in r.choice(nb_ if len(nb_) else [c], q): rows.append((j, li, ln * r.uniform(.55, 1.08), *r.normal(0, 1, 3), V[j, 0], V[j, 1]))
        return np.array(rows, np.float32), lk.astype(np.int32)
    o["fringe"], o["locks"] = hairs(want, 420, 160, .10, .26, .05, (4, 10)); o["mane"], o["manelocks"] = hairs(ridge, 1500, 900, .045, .115, .045, (7, 16))
    # whiskers: long ones in rows along the upper lip, short ones under the jaw, a few over the eye
    T = cKDTree(V); rows = []; X, FH, UH = rc.X, rc.FH, rc.UH; at = lambda sx, f, u, w: rc.POLL + X * sx * w + FH * f + UH * u
    def put(p, d, l, thick, bend):
        i = int(T.query(p)[1]); nn = N[i]; t = unit(FH - nn * (FH @ nn)); b = np.cross(nn, t); d = unit(d); d = unit(d + nn * max(0, .35 - d @ nn)); rows.append((i, l, d @ nn, d @ t, d @ b, thick, bend))
    for sx in (-1, 1):
        for j in range(18): c = j % 3; f = 1.00 + .025 * j + r.normal(0, .012); put(at(sx, f, -.030 - .036 * c + r.normal(0, .006), .11), X * sx * 1.0 + FH * (.10 - .55 * c / 2 + r.normal(0, .12)) + UH * (.10 - .16 * c + r.normal(0, .07)), r.uniform(.30, .72) * (1 - .15 * c), r.uniform(.0018, .0028), r.uniform(.02, .10))
        for j in range(12): f = .80 + .045 * j + r.normal(0, .015); put(at(sx, f, -.27, .06), X * sx * r.uniform(.2, .8) - UH * 1.0 + FH * r.uniform(-.2, .3), r.uniform(.10, .30), r.uniform(.0013, .0020), r.uniform(.02, .15))
        for j in range(7): put(at(sx, .42 + .045 * j, .245, .15), X * sx * r.uniform(.3, .7) + UH * .9 - FH * r.uniform(-.1, .5), r.uniform(.14, .40), r.uniform(.0015, .0023), r.uniform(.05, .2))
        for j in range(5): put(at(sx, 1.52 + .03 * j, -.10 - .02 * j, .14), X * sx * r.uniform(.6, 1) + FH * r.uniform(.2, .8) + UH * r.uniform(-.5, .3), r.uniform(.05, .15), r.uniform(.0011, .0017), .1)
    o["whiskers"] = np.array(rows, np.float32)
    # limpets in close patches, many small ones round a few old ones, on the back and high flanks; young sails on the ridge of the back
    want = np.clip(noise(V, 1.1, 2, 81 + sd) - .34 + .12 * age, 0, 1) * (1 - a["head"]) * step(z_, 1.7, 2.6) * (1 - a["belly"]) * (.25 + .75 * a["back"]) * (1 - a["rub"]); w = want * m.area; keep, got = [], np.zeros((0, 3)); heart = []                                          # none: the lead does not want small bright things on the hide, and large ones look stamped
    for c in heart:
        size = r.uniform(.09, .24); q = np.array(T.query_ball_point(V[c], size * 1.6)); q = q[(N[q] @ N[c]) > .5]; a1 = unit(np.cross(N[c], [.31, .77, .55])); b1 = np.cross(N[c], a1)
        for _ in range(int(r.integers(6, 20) * (size / .14))):
            g = r.normal(0, size * .55, 2); p = V[c] + a1 * g[0] + b1 * g[1]; i = int(q[np.argmin(((V[q] - p) ** 2).sum(1))]); rad = float(np.clip(np.exp(r.normal(math.log(.028), .26)) * (1.2 if np.hypot(*g) < size * .35 else .9), .0225, .046))
            if len(got) == 0 or np.linalg.norm(got - V[i], axis=1).min() > rad * 1.25: keep.append((i, rad, r.uniform(0, 6.283), r.uniform(.24, .50), r.normal(0, .003), r.normal(0, .003))); got = np.vstack([got, V[i]])
    nx = np.zeros(n, np.int64); F_ = m.F; nx[F_[:, 0]], nx[F_[:, 1]], nx[F_[:, 2]], nx[F_[:, 3]] = F_[:, 1], F_[:, 2], F_[:, 3], F_[:, 0]; q = np.array(keep, np.float32).reshape(-1, 6); o["crusts"] = np.c_[q, nx[q[:, 0].astype(int)]].astype(np.float32); up = N[:, 2] * (1 - a["legs"]) * (1 - a["neckness"]) * (1 - a["head"]) * step(z_, 3.6, 4.1) * step(np.abs(x), .60, .2); w = np.clip(up, 0, 1) ** 2 * m.area * (a["dust"] > .25); s_ = []
    w = w * step(N[:, 2], .72, .93) * np.clip(.2 + noise(V, 1.5, 2, 191 + sd), 0, 1); mat = np.zeros(n); seats = []
    if w.sum() > 0 and L["seed"] != 41:                                                                      # small leaves, a hand high, in loose clumps where the dust lies thickest, rust-coloured lichen round their feet
        for c in pick(r, w, 300):
            if len(seats) >= 4 + int(9 * age) or any(np.linalg.norm(V[c] - V[q]) < .42 for q in seats): continue
            seats.append(c); wide = r.uniform(.07, .17); d = np.linalg.norm(V - V[c], axis=1); mat = np.maximum(mat, step(d / wide + .55 * noise(V, 9.0, 3, 193 + sd) + .25 * noise(V, 31.0, 2, 195 + sd), 1.75, 1.15) * (N[:, 2] > .3)); near_ = np.flatnonzero((d < wide * 1.5) & (N[:, 2] > .4)); p = np.exp(-(d[near_] / wide) ** 2); a0 = math.radians(L.get("sun", 200)) + r.normal(0, .45)
            for i in r.choice(near_, min(int(r.integers(8, 21)), len(near_)), replace=False, p=p / p.sum()): s_.append((i, float(np.clip(r.lognormal(math.log(.105), .38), .04, .22)), a0 + r.normal(0, .55), r.uniform(.05, .55), r.choice([.15, .45, .7, .85, .95]), float(r.random() < .14)))
        for c in pick(r, w, 5 + 8 * age): d = np.linalg.norm(V - V[c], axis=1) / r.uniform(.03, .09); mat = np.maximum(mat, .9 * step(d + .55 * noise(V, 13.0, 3, 197 + sd), 1.6, 1.1))          # and small patches of it alone
    o["deep"][:, 3] = np.clip(mat, 0, 1); q = np.array(s_, np.float32).reshape(-1, 6); i = q[:, 0].astype(int); d = V[nx[i]] - V[i]; o["seedlings"] = np.c_[q, nx[i], np.arctan2(d[:, 1], d[:, 0])].astype(np.float32); print(f"{len(o['fringe'])} + {len(o['mane'])} hairs, {len(rows)} whiskers, {len(keep)} limpets, {len(s_)} small leaves in {len(seats)} clumps", flush=True); return o
# ------------------------------------------------------------ the fans: thin fields between strong ribs, a thin worn edge with nicks
def fans(z, sd, age):
    """earL_d, earR_d: shift of every fan point in the standing pose, to be added to earL_V before posing."""
    o = {}
    for s in "LR":
        if f"ear{s}_V" not in z: continue
        V = z[f"ear{s}_V"].astype(float); r, c = (int(q) for q in np.asarray(z[f"ear{s}_grid"]).ravel()[:2]); k = r * c; A, B = V[:k].reshape(r, c, 3), V[k:2 * k].reshape(r, c, 3); mid, t = (A + B) / 2, (A - B) / 2; rib = z[f"ear{s}_rib"][:k].reshape(r, c); q = z[f"ear{s}_place"][:k].reshape(r, c); g = np.random.default_rng(sd * 13 + (s == "R")); j = np.arange(c); line = lambda f, e: noise(np.stack([j * f, 0 * j + e, 0 * j + sd], 1), 1.0, 3, 9 + (s == "R"))
        cut = np.clip(.020 + .022 * line(.09, 1.3) + .012 * line(.41, 4.7), 0, .08)
        for _ in range(int(3 + 6 * age)): w = g.uniform(1.6, 5.0) * c / 279; cut = np.maximum(cut, g.uniform(.05, .10 + .11 * age) * np.clip(1 - np.abs(j - g.uniform(.05, .95) * c) / w, 0, 1) ** .8)
        i = np.arange(r)[:, None] * (1 - cut)[None]; i0 = np.minimum(i.astype(int), r - 2); f = (i - i0)[..., None]; J = np.broadcast_to(j, (r, c)); at = lambda X: X[i0, J] * (1 - f) + X[i0 + 1, J] * f; near_ = np.abs(rib - np.round(rib)) * 2; R = np.linalg.norm(mid - mid[0].mean(0), axis=2); strong = np.exp(-(near_ * .185 * R / .030) ** 2); thin = lerp(.24, 1.0, strong) * lerp(1.0, lerp(.16, .40, strong), step(q, .35, 1.0)); M, T = at(mid), t * thin[..., None]; o[f"ear{s}_d"] = np.concatenate([(M + T).reshape(-1, 3), (M - T).reshape(-1, 3), V[2 * k:]]).astype(np.float32) - z[f"ear{s}_V"]
    return o
# ------------------------------------------------------------ the eyes: a dark ball with a dished iris behind a clear wet front
def eyes(ey, rc):
    """eye_V, eye_F, eye_at (place in the eye's own frame / radius: along the bar, up, out), eye_side (0 left, 1 right), eye_mat of each quad (0 ball and iris, 1 the clear front). All rigid with the bones eyeL and eyeR."""
    Vs, Fs, At, Sd, Mt = [], [], [], [], []; k = 0
    for side, e in enumerate(ey):
        g = unit(e[4:7]); w = unit(rc.FH * .96 + rc.UH * .26); w = unit(w - g * (w @ g)); u = np.cross(g, w); u = u if u @ rc.UH > 0 else -u; na = 128
        # profile of the ball from the middle of the front: the dished iris, its rim under the clear front, then the ball itself
        ang = np.radians(np.r_[np.linspace(0, 46, 40), np.linspace(47, 178, 50)]); rad = np.sin(ang); out = np.cos(ang); lim = math.radians(46); t = np.clip(ang / lim, 0, 1); dish = ang <= lim; out = np.where(dish, .60 + .085 * t ** 2, out); ph = np.linspace(0, 2 * np.pi, na, endpoint=False)
        ang2 = np.radians(np.linspace(0, 54, 36)); bul = 1.0 + .075 * smooth((math.radians(52) - ang2) / math.radians(30)); r2, o2 = np.sin(ang2) * bul * 1.002, np.cos(ang2) * bul * 1.002
        for rr, oo, mt in ((rad, out, 0), (r2, o2, 1)):
            l = np.stack([rr[:, None] * np.cos(ph), rr[:, None] * np.sin(ph), np.repeat(oo[:, None], na, 1)], -1); q = len(rr); i, j = np.meshgrid(np.arange(q - 1), np.arange(na), indexing="ij"); j2 = (j + 1) % na; f = np.stack([i * na + j, (i + 1) * na + j, (i + 1) * na + j2, i * na + j2], -1).reshape(-1, 4); l = l.reshape(-1, 3); P = e[:3] + e[3] * (l[:, :1] * w + l[:, 1:2] * u + l[:, 2:] * g); nn = np.cross(P[f[:, 2]] - P[f[:, 0]], P[f[:, 3]] - P[f[:, 1]]); f = f if (nn * (P[f].mean(1) - e[:3])).sum() > 0 else f[:, ::-1]; Vs.append(P); Fs.append(f + k); At.append(l); Sd.append(np.full(len(P), side)); Mt.append(np.full(len(f), mt)); k += len(P)
    return dict(eye_V=np.concatenate(Vs).astype(np.float32), eye_F=np.concatenate(Fs).astype(np.int32), eye_at=np.concatenate(At).astype(np.float32), eye_side=np.concatenate(Sd).astype(np.int8), eye_mat=np.concatenate(Mt).astype(np.int8))
def main(**a):
    b, lk = a.get("body", "near"), a.get("look", "hero"); f = pathlib.Path(a["file"]) if "file" in a else CACHE / f"body_{b}.npz"; q = np.load(f, allow_pickle=True); o = build({k: q[k] for k in q.files}, lk); out = CACHE / f"hide_{b}{'' if b == lk else '_' + lk}.npz"; tmp = out.with_name(f'tmp_{out.name}'); np.savez(tmp, **o); tmp.replace(out); print("kept", out.name, f"{out.stat().st_size / 1e6:.0f} MB", flush=True)
if __name__ == "__main__": nb.set_num_threads(min(WORK, nb.config.NUMBA_NUM_THREADS)); main(**dict(x.split("=", 1) for x in sys.argv[1:]))
