"""Which skin does the sun reach between our thighs in the water?   python alien/_lapmap.py out.jpg [t ...]      left: as seen, right: the lit points coloured by their place on the resting body (red: x -20..20, green: y -36..12, blue: z 80..150)
Keeps the resting places of the lit skin in alien/cache/lap_lit.npy and of the hairs that reach into the sun in alien/cache/lap_hair.npy (alien/lap.py darkens both)."""
import multiprocessing as mp, pathlib, sys
import numpy as np
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / "src"), str(R / "take"), str(R / "alien")]
import plan; W0 = plan.WATER; F = list(plan.FEET)
for k, (x, y, c) in zip((-2, -1), ((3.340, 29.474, 4.), (3.040, 29.430, 4.))): F[k] = (F[k][0], x, y); plan.TREADS = [*plan.TREADS, (x, y, W0 + c / 100)]
plan.FEET = F
import path, bones; from kit import Scene, _project, _raster, tris, sheet
def some(T): return np.stack([bones.world_bones(t) for t in T])
def one(t):
    m = np.asarray(B.at(B.moments(t, "mirror")))[order]; H = np.einsum("nk,nkij->nij", w, m[I][:, :, :3, :]); c0 = np.array([3.1, 29.6, W0]) * 100; p = (np.einsum("nij,nj->ni", H[..., :3], V * .01) + H[..., 3]) * 100 - c0; E = np.asarray(path.matrix(t)).astype(float); mir = np.array([1, 1, -1.]); e, rt, up, fw = (E[:3, 3] * 100 - c0) * mir, E[:3, 0] * mir, E[:3, 1] * mir, -E[:3, 2] * mir; cam = dict(eye=e, R=np.stack([rt, up, fw]), k=1.0, ortho=0); D = np.array([-.366, -.785, .5]); D /= np.linalg.norm(D)
    S = Scene([(p, Q, C)], ndir=6, amb=.7); pic = S.view(cam, 3840, 2160, sun=tuple(D), bg=(.05, .1, .2)); x, y, ww = _project(S.V, cam, 3840, 2160); Z, ID, b1, b2 = _raster(x, y, ww, S.F, 3840, 2160, 16); box = (slice(1500, 2160), slice(1560, 2240)); ID, b1, b2 = ID[box], b1[box], b2[box]; g = ID >= 0; T = S.F[ID[g]]; w1, w2 = b1[g][:, None], b2[g][:, None]; mix = lambda q: q[T[:, 0]] * (1 - w1 - w2) + q[T[:, 1]] * w1 + q[T[:, 2]] * w2
    P, N, rest = mix(S.V), mix(S.N), mix(V); N /= np.linalg.norm(N, axis=1, keepdims=True); c, zz = S.depth(D, 1800); px = 2 * S.rad / 1800; sun = np.maximum(N @ D, 0) * S.seen(c, zz, P + N * 1.5 * px, px); lit = sun > .06; k = (rest[:, 2] > 70) & (rest[:, 2] < 156) & (np.abs(rest[:, 0]) < 24); im = pic[box].copy(); o = np.zeros_like(im); q = np.zeros((g.sum(), 3)); q[lit] = np.clip((rest[lit] - np.array([-20, -36, 80])) / np.array([40, 48, 70]), 0, 1) * 215 + 40; o[g] = q[:, ::-1]
    hp = (np.einsum("nij,nj->ni", np.einsum("nk,nkij->nij", hw, m[hi][:, :, :3, :])[..., :3], hv * .01) + np.einsum("nk,nkij->nij", hw, m[hi][:, :, :3, :])[..., 3]) * 100 - c0; hl = S.seen(c, zz, hp + D * 2.0 * px, px) > .5          # hair by hair: which of its three points stands in the sun
    return im, o.astype(np.uint8), np.concatenate([rest, N, sun[:, None]], 1)[lit & k], hv[hl]
if __name__ == "__main__":
    T_ = np.arange(int(18 * 60), int(25.4 * 60) + 1) / 60
    with mp.get_context("fork").Pool(12) as pool: M = np.concatenate(pool.map(some, np.array_split(T_, 24)))
    bones.table = lambda: (T_, M.astype(float)); B = bones.Bones(); z = np.load(R / "alien/cache/toes_v8.npz"); V, Q, I, w = z["body/v"].astype(float), z["body/q"], z["body/i"], z["body/w"].astype(float); order = np.array([bones.NAMES.index(str(n)) for n in z["bones"]]); C = np.full((len(V), 3), (.40, .26, .19)); hv = z["fur_body/v"].astype(float).reshape(-1, 3, 3); hs = (np.abs(hv[:, 0, 0]) < 13.5) & (hv[:, 0, 2] > 74) & (hv[:, 0, 2] < 134); hk = np.repeat(hs, 3); hv = hv[hs].reshape(-1, 3); hi = z["fur_body/i"][hk]; hw = z["fur_body/w"][hk].astype(float); ts = [float(q) for q in sys.argv[2:]] or [22.2, 22.3, 22.4, 22.5]
    with mp.get_context("fork").Pool(4) as pool: r = pool.map(one, ts)
    h = np.concatenate([a[3] for a in r]); np.save(R / "alien/cache/lap_hair.npy", h.astype("f4")); print(f"{len(h):,} hair points in the sun, of {len(hv) * len(ts):,}")
    sheet(sys.argv[1], [q for a in r for q in a[:2]], 4, [s for t in ts for s in (f"{t:g} s", "lit skin by place")]); v = np.concatenate([a[2] for a in r]); np.save(R / "alien/cache/lap_lit.npy", v.astype("f4"))
    print(len(v), "lit picture points; resting x, y, z, 5/25/50/75/95 %:", np.percentile(v[:, :3], [5, 25, 50, 75, 95], axis=0).round(1).T.tolist())
