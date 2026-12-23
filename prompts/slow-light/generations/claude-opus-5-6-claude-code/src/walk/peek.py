"""A quick look at my meshes from the film's own eye, on the processor, without Blender: sun with shadow, sky from above, plain colours. On the farm:
  python walk/peek.py name t=23 parts=pool,stones,floor,gap [w=1600] [ev=0] [zoom=1] [eye=x,y,z to=x,y,z] [light=1]        writes look/walk/<name>.jpg
light: 1 as in the film, 0 even light from everywhere (to judge shapes that lie in the ledge's shade)."""
import os; os.environ.setdefault("NUMBA_NUM_THREADS", "24")
import math, pathlib, sys, time
import numpy as np, cv2
from numba import njit, prange
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / "src"), str(R / "take")]
SUN = np.array([-.366, -.785, .5]); SUN = SUN / np.linalg.norm(SUN)
def parts(names):
    """All asked parts as one list of points, faces (triangles), colours, wetness."""
    P, F, C, W, n = [], [], [], [], 0
    for name in names:
        z = np.load(R / "out" / "walk" / f"{name[1:]}.npz") if name[0] == "@" else np.load(R / "tex" / f"walk_{name}.npz") if (R / "tex" / f"walk_{name}.npz").exists() else np.load(R / "out" / "walk" / f"walk_{name}.npz")          # @full_pool: the build before it is thinned
        for k in [k[:-3] for k in z.files if k.endswith("/co") and k[:-3] not in ("some", "grit")]:
            p = z[k + "/co"].reshape(-1, 3)
            if k + "/face" in z.files: f = z[k + "/face"]
            else: ok = z[k + "/ok"]; r, c = ok.shape; i = np.arange(r * c, dtype="i4").reshape(r, c); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1)[ok[:-1, :-1] & ok[:-1, 1:] & ok[1:, 1:] & ok[1:, :-1]]
            c = z[k + "/col"].reshape(-1, 3); c = (c / 65535.0) ** 2 if c.dtype == np.uint16 else c; w = z[k + "/wet"].ravel() if k + "/wet" in z.files else np.zeros(len(p)); w = w / 255.0 if w.dtype == np.uint8 else w; t = [f[:, [0, 1, 2]], f[:, [0, 2, 3]]] if f.shape[1] == 4 else [f]
            if k + "/tri" in z.files: t.append(z[k + "/tri"])
            P.append(p); F.append(np.concatenate(t) + n); C.append(c); W.append(w); n += len(p); print(f"  {name}/{k}: {len(p)} points, {sum(len(q) for q in t)} triangles")
    return np.concatenate(P).astype("f8"), np.concatenate(F).astype("i4"), np.concatenate(C).astype("f4"), np.concatenate(W).astype("f4")
@njit(parallel=True, cache=True, fastmath=True)
def draw(S, F, w, h, bands, near):
    """Depth buffer: S = x, y on the picture and depth per point. Returns number of the triangle, its two weights, depth."""
    I = np.full((h, w), -1, np.int32); A = np.zeros((h, w, 2), np.float32); Z = np.full((h, w), 1e9, np.float32)
    for b in prange(bands):
        y0, y1 = h * b // bands, h * (b + 1) // bands
        for t in range(len(F)):
            p, q, r = S[F[t, 0]], S[F[t, 1]], S[F[t, 2]]; lo, hi = min(p[1], q[1], r[1]), max(p[1], q[1], r[1])
            if hi < y0 or lo > y1 or min(p[2], q[2], r[2]) < near: continue
            a, c = min(p[0], q[0], r[0]), max(p[0], q[0], r[0])
            if c < 0 or a > w: continue
            d = (q[0] - p[0]) * (r[1] - p[1]) - (r[0] - p[0]) * (q[1] - p[1])
            if abs(d) < 1e-12: continue
            for j in range(max(y0, int(lo)), min(y1, int(hi) + 2)):
                for i in range(max(0, int(a)), min(w, int(c) + 2)):
                    x, y = i + .5 - p[0], j + .5 - p[1]; u = (x * (r[1] - p[1]) - (r[0] - p[0]) * y) / d; v = ((q[0] - p[0]) * y - x * (q[1] - p[1])) / d
                    if u < -1e-4 or v < -1e-4 or u + v > 1.0001: continue
                    z = 1 / ((1 - u - v) / p[2] + u / q[2] + v / r[2])
                    if z < Z[j, i]: Z[j, i] = z; I[j, i] = t; A[j, i, 0] = u; A[j, i, 1] = v
    return I, A, Z
def normals(P, F): f = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); n = np.stack([sum(np.bincount(F[:, j], f[:, c], len(P)) for j in range(3)) for c in range(3)], -1); return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
def camera(t=None, eye=None, to=None, w=1600, h=900, zoom=1.0):
    """Rows of the turn from world to picture, and the eye."""
    if eye is None:
        import path
        M = np.array(path.matrix(t)); E = M[:3, 3]; T = M[:3, :3].T; return E, T                                                        # Blender looks along -z of its own axes
    E = np.array(eye, float); f = np.array(to, float) - E; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1.0]); r = r / np.linalg.norm(r) if np.linalg.norm(r) > 1e-3 else np.array([1.0, 0, 0]); u = np.cross(r, f); return E, np.stack([r, u, -f])
def picture(P, F, C, W, E, T, w=1600, h=900, zoom=1.0, ev=0.0, light=1.0, water=-6.5, back=False):
    q = (P - E) @ T.T; f = w / 2 * zoom; z = -q[:, 2]; s = np.where(z > 1e-3, z, 1e-3); S = np.stack([w / 2 + f * q[:, 0] / s, h / 2 - f * q[:, 1] / s, z], -1); I, A, Z = draw(S, F, w, h, 16, .02); hit = I >= 0; t = F[np.maximum(I, 0)]; a = np.concatenate([1 - A.sum(-1, keepdims=True), A], -1); N = normals(P, F); g = lambda V: (V[t] * a[..., None]).sum(-2) if V.ndim == 2 else (V[t] * a).sum(-1)
    n = g(N); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9; p = g(P); c = g(C); wet = g(W)
    m = np.linalg.norm(p - E, axis=-1)[hit]; lo, hi = np.percentile(p[hit], 1, 0), np.percentile(p[hit], 99, 0); u = np.cross(SUN, [0, 0, 1.0]); u /= np.linalg.norm(u); v = np.cross(u, SUN); mid = (lo + hi) / 2; ext = min(float(np.linalg.norm(hi - lo)) * .62 + .6, 9.0); m_ = 4096; k = m_ / 2 / ext; d = P - mid; SS = np.stack([m_ / 2 + k * d @ u, m_ / 2 + k * d @ v, 100 - d @ SUN], -1); _, _, ZS = draw(SS, F, m_, m_, 16, 0)
    e = p - mid + n * .004; sx, sy, sz = (m_ / 2 + k * e @ u).astype("f4"), (m_ / 2 + k * e @ v).astype("f4"), 100 - e @ SUN; dep = cv2.remap(ZS, sx, sy, cv2.INTER_LINEAR, borderValue=1e9); lit = (dep > sz - .012) * 1.0; sun = np.clip(n @ SUN, 0, 1) * lit * light; view = (E - p); view /= np.linalg.norm(view, axis=-1, keepdims=True) + 1e-9; half = view + SUN; half /= np.linalg.norm(half, axis=-1, keepdims=True); gloss = np.clip((n * half).sum(-1), 0, 1) ** 60 * lit * light * wet * .5
    sky = np.array([.10, .13, .20]) * (.35 + (1.6 if light < .5 else .25)); up = (.5 + .5 * n[..., 2:3]); col = c * (sun[..., None] * np.array([3.2, 2.9, 2.5]) + sky * up * 2.2 + np.array([.10, .08, .06]) * (1 - up)) + gloss[..., None]
    x, y = np.meshgrid(np.arange(w) + .5, np.arange(h) + .5); D = np.stack([(x - w / 2) / f, (h / 2 - y) / f, -np.ones_like(x)], -1) @ T; tw = np.where(D[..., 2] < -1e-6, (water - E[2]) / np.minimum(D[..., 2], -1e-6), 1e9) if water is not None else np.full(x.shape, 1e9); under = (tw < Z) & (tw < 60) & (np.hypot(E[0] + D[..., 0] * tw - 4, E[1] + D[..., 1] * tw - 35) < 6.6); deep = np.where(hit, (Z - tw) * np.abs(D[..., 2]), 9).clip(0, 9)[..., None]; k = np.exp(-deep * np.array([14., 11., 9.])); mir = .05 + .70 * np.clip(deep / .015, 0, 1); col = np.where(hit[..., None], col, np.array([.02, .03, .05])); col = np.where(under[..., None], col * k * (1 - mir) + mir * np.array([.05, .10, .18]), col)
    if back: f3 = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); red = hit & ((f3[np.maximum(I, 0)] * (p - E)).sum(-1) > 0); col = np.where(red[..., None], col * .3 + np.array([1.2, .02, .02]), col)          # faces seen from behind in red
    col = col * 2 ** ev; return (np.clip(col * (2.51 * col + .03) / (col * (2.43 * col + .59) + .14), 0, 1) ** (1 / 2.2) * 255).astype("u1")[..., ::-1]
if __name__ == "__main__":
    t0 = time.time(); name = sys.argv[1]; a = dict(x.split("=", 1) for x in sys.argv[2:]); w = int(a.get("w", 1600)); h = w * 9 // 16; xyz = lambda k: [float(v) for v in a[k].split(",")]; P, F, C, W = parts(a.get("parts", "pool,stones").split(",")); E, T = camera(float(a["t"])) if "t" in a else camera(None, xyz("eye"), xyz("to")); im = picture(P, F, C, W, E, T, w, h, float(a.get("zoom", 1)), float(a.get("ev", 0)), float(a.get("light", 1)), back="back" in a)
    (R / "look/walk").mkdir(parents=True, exist_ok=True); cv2.imwrite(str(R / f"look/walk/{name}.jpg"), im, [1, 92]); print(f"{name}.jpg, eye {np.round(E, 2)}, {time.time() - t0:.0f} s")
