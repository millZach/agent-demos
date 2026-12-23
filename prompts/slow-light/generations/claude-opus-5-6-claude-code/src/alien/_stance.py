"""Grey pictures of how we stand at the pool, straight from the film's eye, with our image in the water, for other places of the feet. Processor, half a minute:
  python alien/_stance.py name [--R x,y,cm --L x,y,cm] [--heel] [--shore out/walk/walk_pooln.npz] [--npz low export] [--t 21.0 21.5 ...]
R, L: joint of the toes in the world and height of the sole over the water in cm (default: as in src/plan.py). --heel: the heel knows how deep the foot stands (alien/pose.py from 22 Dec, 19:10 on does that by itself). Writes look/alien/_stance_<name>.jpg and says how far each foot is from where it should stand."""
import argparse, math, multiprocessing as mp, os, pathlib, sys, time
import numpy as np
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / "src"), str(R / "take"), str(R / "alien")]
p = argparse.ArgumentParser(); p.add_argument("name"); p.add_argument("--R"); p.add_argument("--L"); p.add_argument("--heel", action="store_true"); p.add_argument("--pole", type=float, default=1.); p.add_argument("--shore", default="out/walk/walk_pooln.npz"); p.add_argument("--npz", default="alien/cache/listener_low_rest.npz"); p.add_argument("--t", type=float, nargs="+", default=[21.0, 21.4, 21.8, 22.2, 23.0, 24.0]); p.add_argument("--cols", type=int, default=2); p.add_argument("--box", type=int, nargs=4); p.add_argument("--w", type=int, default=960); a = p.parse_args(); t0 = time.time()
import plan; W0 = plan.WATER; F = list(plan.FEET)
for k, q in ((-2, a.R), (-1, a.L)):
    if q: x, y, c = map(float, q.split(",")); F[k] = (F[k][0], x, y); plan.TREADS = [*plan.TREADS, (x, y, W0 + c / 100)]
plan.FEET = F
import path, bones, late
P = bones.P
HEEL = """
def _leg(M, p, sd, n):
    F = A(sd, 1, 1); H = app(M["hips"], HIP * F); toe = TOE * F; m0 = (HOCK - TOE) * F; f_ = np.asarray(p['foot_' + n], float); drop = max(0., HIP[2] - H[2]); tilt = min(38, drop * .62); toe = toe + f_; a, b = np.linalg.norm(KNEE - HIP), np.linalg.norm(HOCK - KNEE)
    long = lambda q: np.linalg.norm(toe + rot(A(1, 0, 0), q) @ m0 - H) - .935 * (a + b); low = min(38, max(0., drop + min(0., f_[2])) * .62)
    if tilt > low and long(tilt) > 0:          # the foot stands so deep that the leg would be too short with the heel down: the heel rises just as far as the leg needs
        lo, hi = low, tilt
        for _ in range(24): mid = (lo + hi) / 2; lo, hi = (lo, mid) if long(mid) > 0 else (mid, hi)
        drop *= (lo / tilt) ** POLE; tilt = lo
    Rm = rot(A(1, 0, 0), tilt); hock = toe + Rm @ m0; K, hk = _two(H, hock, a, b, A(sd * (.12 + .010 * drop), 1, .1)); ax = A(1, 0, 0)
    f = lambda a, b: frame3(b - a, ax); Rt = f(H, K) @ f(HIP * F, KNEE * F).T; Rs = f(K, hk) @ f(KNEE * F, HOCK * F).T; M[f"thigh_{n}"] = m4(Rt, H - Rt @ (HIP * F)); M[f"shank_{n}"] = m4(Rs, K - Rs @ (KNEE * F)); M[f"meta_{n}"] = m4(Rm, toe - Rm @ (TOE * F)); M[f"toes_{n}"] = m4(t=p['foot_' + n])
"""
if a.heel:                                                                        # every copy of pose.py: the one of the bones, the one path.reach asks, the one of the arms
    for S in {id(m): m for m in (P, path.SKEL, getattr(getattr(path.ARMS, "RIM", None), "S", P))}.values(): S.__dict__["POLE"] = a.pole; exec(HEEL, S.__dict__)
def some(T): return np.stack([bones.world_bones(t) for t in T])
if __name__ == "__main__":
    T = np.arange(int(18 * 60), int(25.4 * 60) + 1) / 60
    with mp.get_context("fork").Pool(12) as pool: M = np.concatenate(pool.map(some, np.array_split(T, 24)))
    bones.table = lambda: (T, M.astype(float)); B = bones.Bones(); print(f"bones {time.time() - t0:.0f} s", flush=True)
    from kit import Scene, sheet, tris; import kit
    z = np.load(R / a.npz); V, Q, I, w = z["body/v"].astype(float) * .01, z["body/q"], z["body/i"], z["body/w"].astype(float); names = [str(n) for n in z["bones"]]; order = np.array([bones.NAMES.index(n) for n in names]); extra = [k[:-2] for k in z.files if k.endswith("/v") and not k.startswith("body/") and k[:-1] + "i" in z.files]
    def skin(t, what): m = np.asarray(B.at(B.moments(t, what)))[order]; H = np.einsum("nk,nkij->nij", w, m[I][:, :, :3, :]); return np.einsum("nij,nj->ni", H[..., :3], V) + H[..., 3]
    s = np.load(R / a.shore); G, C, X, o = [], [], [], 0
    for n in sorted({k.split("/")[0] for k in s.files if "rim" in k}):
        g = s[n + "/co"].reshape(-1, 3).astype(float); f = np.concatenate([s[n + "/tri"]] + [s[n + "/face"][:, [0, 1, 2]], s[n + "/face"][:, [0, 2, 3]]]); ok = ((g[:, 0] > 2.3) & (g[:, 0] < 4.1) & (g[:, 1] > 28.7) & (g[:, 1] < 30.9)); f = f[ok[f].all(1)]; f = f[(g[f][..., 2] > W0 + .001).any(1)]; u = np.unique(f); re = np.full(len(g), -1); re[u] = np.arange(len(u)); G.append(g[u]); X.append(re[f] + o); o += len(u); c = s[n + "/col"][u].astype(float) / 65535; wet = s[n + "/wet"][u][:, None] / 255.; C.append(np.clip(c, .02, 1) * (.62 - .42 * wet))
    G, X, C = np.concatenate(G), np.concatenate(X), np.concatenate(C); print(f"stones {len(X):,} faces, colour {C.mean(0).round(2)}", flush=True); st = np.load(R / "tex" / "walk_stones.npz"); hs = []
    for n in ("stone_hand_left", "stone_hand_right"):
        if n + "/co" in st.files: g = st[n + "/co"].reshape(-1, 3).astype(float); f = [st[n + "/tri"]] if n + "/tri" in st.files else []; q = st[n + "/face"] if n + "/face" in st.files else None; f = np.concatenate(f + ([q[:, [0, 1, 2]], q[:, [0, 2, 3]]] if q is not None else [])); hs.append((g * 100, f, (.30, .28, .26)))
    c0 = np.array([3.1, 29.6, W0]) * 100; H0 = a.w * 9 // 16; pics = []; far_ = []
    for t in a.t:
        E = np.asarray(path.matrix(t)).astype(float); e, rt, up, fw = E[:3, 3] * 100 - c0, E[:3, 0], E[:3, 1], -E[:3, 2]; cam = dict(eye=e, R=np.stack([rt, up, fw]), k=1.0, ortho=0); mir = np.array([1, 1, -1.]); cam2 = dict(eye=e * mir, R=np.stack([rt * mir, up * mir, fw * mir]), k=1.0, ortho=0); sun = (-.366, -.785, .5)
        S1 = Scene([(G * 100 - c0, X, C)] + [(g - c0, f, c) for g, f, c in hs] + [(skin(t, "seen") * 100 - c0, Q, (.42, .27, .19))], ndir=14, amb=.45); d = S1.view(cam, a.w, H0, sun=sun, bg=(0, 0, 0)); hit = S1.view(cam, a.w, H0, black=True)[..., 0] == 0; S2 = Scene([(skin(t, "mirror") * 100 - c0, Q, (.40, .26, .19))], ndir=14, amb=.7); m = S2.view(cam2, a.w, H0, sun=sun, bg=(.10, .20, .36)); im = np.where(hit[..., None], d, (m * .75).astype("u1")); im = im if not a.box else im[a.box[1]:a.box[3], a.box[0]:a.box[2]]; pics.append(im)
        for n in "RL": f, lift = path.foot(n, t); j = np.asarray(B.at(B.moments(t, "seen")))[bones.NAMES.index("toes_" + n)]; q = j[:3, :3] @ np.array([.134 if n == "R" else -.134, -.125, 0]) + j[:3, 3]; far_.append(f"{t:g} {n} {np.linalg.norm(q - f) * 100:.1f}")
    print("foot from its place, cm:", ", ".join(far_)); f = f"look/alien/_stance_{a.name}.jpg"; sheet(f, pics, a.cols, [f"{a.name.split(chr(95))[0]} {t:g} s" for t in a.t]); print(f"{f}, landing {[round(x, 3) for x in path.LAND[-3:]]}, {time.time() - t0:.0f} s")
