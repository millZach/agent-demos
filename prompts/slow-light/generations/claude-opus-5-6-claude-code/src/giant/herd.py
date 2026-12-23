"""The herds on the far steps, 230 to 800 m away: one light mesh for all, every animal walks, feeds or listens in its own time (what we see of it is one to three minutes old).

    python giant/herd.py          (farm, system Python) finds level places that we can really see and makes the light body  -> giant/cache/herd.npz
    h = herd.Herd(); h.set(t, eye); h.objects()"""
import math, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent
for q in (str(ROOT), str(ROOT / "src"), str(ROOT / "take")):
    if q not in sys.path: sys.path.append(q)
FILE = HERE / "cache" / "herd.npz"; MOVES = ROOT / "designb" / "moves"; DOES = ("far_walk", "far_graze", "far_listen"); PACE = .92
CENTRES = [(-64, 236, 5, 16), (58, 250, 4, 13), (-20, 300, 3, 10), (96, 402, 6, 22), (-86, 455, 5, 20), (30, 520, 4, 18), (-150, 700, 6, 30), (120, 760, 5, 26)]          # as HERDS in src/cast.py: x, y, how many, spread

class Herd:
    def __init__(s, collection=None, make=True):
        s.z = z = dict(np.load(FILE, allow_pickle=True)); s.n = len(z["at"]); s.L = []
        for k in DOES: q = np.load(MOVES / f"{k}.npz", allow_pickle=True); own = [str(b) for b in q["bones"]]; s.L.append((q["M"][:, [own.index(str(b)) for b in z["bones"]]].astype(np.float32), float(q["te"][-1])))
        s.o = None
        if make: s.make(collection)
    def points(s, t, eye):
        """All points in the world, each animal as late as its light."""
        z, out = s.z, []; E = np.asarray(eye, float)
        for i in range(s.n):
            lv = int(z["level"][i]); V, W, w = z[f"V{lv}"], z[f"W{lv}"], z[f"w{lv}"]; k, h = float(z["size"][i]), math.radians(float(z["heading"][i])); go = np.array([math.sin(h), math.cos(h)]); walks = z["does"][i] == 0; p = z["at"][i].astype(float); te = t - np.linalg.norm(p - E) / 4
            for _ in range(4 if walks else 1):
                if walks: d = PACE * k * (te - z["te0"][i]); p = np.array([*(z["at"][i][:2] + go * d), np.interp(d, z["path_d"], z["path_z"][i])])
                te = t - np.linalg.norm(p + (0, 0, 3 * k) - E) / 4
            M, L = s.L[int(z["does"][i])]; x = ((te + z["phase"][i]) % L) / L * (len(M) - 1); j = min(int(x), len(M) - 2); f = x - j; B = M[j] * (1 - f) + M[j + 1] * f; Q = (np.einsum("nkij,nj->nki", B[W], V) + B[W][..., 3]) if 0 else np.einsum("nk,nki->ni", w, np.einsum("nkij,nj->nki", B[W][..., :3], V) + B[W][..., 3]); c, n = math.cos(h), math.sin(h); Q = Q * k
            out.append(np.stack([Q[:, 0] * c + Q[:, 1] * n + p[0], Q[:, 1] * c - Q[:, 0] * n + p[1], Q[:, 2] + p[2]], 1))
        return np.concatenate(out).astype(np.float32)
    def make(s, collection=None):
        import bpy, world
        from designc import hide_mats as mats
        import slowlight as SL
        z = s.z; F, off, ear, A = [], 0, [], {k: [] for k in ("rest", "wrap", "m1", "m2", "m3", "m4", "m5", "fold", "deep")}
        for i in range(s.n): lv = int(z["level"][i]); F.append(z[f"F{lv}"] + off); ear.append(z[f"ear{lv}"]); off += len(z[f"V{lv}"]); [A[k].append(z[f"{k}{lv}"] + (i * 1.7 if k == "rest" else 0)) for k in A]
        F = np.concatenate(F); P = s.points(0.0, world.EYE); me = bpy.data.meshes.new("giant herds far"); me.vertices.add(len(P)); me.vertices.foreach_set("co", P.ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.update(calc_edges=True)
        for k, v in A.items(): v = np.concatenate(v); a = me.attributes.new(k, "FLOAT_VECTOR" if v.shape[1] == 3 else "FLOAT_COLOR", "POINT"); a.data.foreach_set("vector" if v.shape[1] == 3 else "color", v.astype(np.float32).ravel())
        m, k, out = SL.material("giant herds ear"); k.nt.links.new(SL.use(k, (.30, .12, .045, 1), None, mats.NIGHT)["Emission"], out.inputs[0]); me.materials.append(mats.get("hide_far")); me.materials.append(m); me.polygons.foreach_set("material_index", np.concatenate(ear).astype(np.int32)); me.update()
        s.o = bpy.data.objects.new("giant herds far", me); (collection or bpy.context.collection).objects.link(s.o); print(f"giants: {s.n} animals in the far herds, {len(P)} points, {len(F)} triangles", flush=True); return s
    def set(s, t, eye=None):
        import path
        s.o.data.vertices.foreach_set("co", s.points(t, path.eye(t)[0] if eye is None else eye).ravel()); s.o.data.update()
    def objects(s): return [s.o]

# ================================================================ made on the farm
def light_body(cell):
    """The far body with its points drawn together in cells, limb by limb, so that no two legs melt into one."""
    b = np.load(HERE / "cache" / "body_far.npz", allow_pickle=True); q = np.load(HERE / "cache" / "hide_far.npz", allow_pickle=True); nb = len(b["bones"]); V, F, W, w = b["V"].astype(float), b["F"], b["W"].astype(int), b["w"].astype(float); names = [str(n) for n in b["bones"]]; att = {k: q[k].astype(float) for k in ("rest", "wrap", "m1", "m2", "m3", "m4", "m5", "fold", "deep")}; ear = np.zeros(len(F), int)
    for s_ in "LR": n0 = len(V); e = b[f"ear{s_}_V"].astype(float); ew = np.zeros((len(e), W.shape[1])); eW = np.zeros((len(e), W.shape[1]), int); ew[:, :4], eW[:, :4] = b[f"ear{s_}_w"], b[f"ear{s_}_W"]; V = np.concatenate([V, e]); W, w = np.concatenate([W, eW]), np.concatenate([w, ew]); F = np.concatenate([F, b[f"ear{s_}_F"] + n0]); ear = np.concatenate([ear, np.ones(len(b[f"ear{s_}_F"]), int)]); att = {k: np.concatenate([v, np.repeat(v[:1] * 0 + v.mean(0), len(e), 0)]) for k, v in att.items()}
    D = np.zeros((len(V), nb)); [np.add.at(D, (np.arange(len(V)), W[:, c]), w[:, c]) for c in range(W.shape[1])]; limb = np.array([{"F": 1, "H": 2}.get(n[-2:-1], 0) * (1 if n[-1] == "L" else 2) * 10 + (1 if n[:3] == "ear" else 0) * (3 if n[-1] == "L" else 4) + (5 if n in ("head", "jaw") else 0) if n[-2:] in ("FL", "FR", "HL", "HR") or n[:3] == "ear" or n in ("head", "jaw") else 0 for n in names]); L = limb[D.argmax(1)]; small = np.where(L > 0, .62, 1.0)[:, None] * cell; C = np.floor(V / (small * (1, 1, 1.35)) + (.5, .13, .37)).astype(int); key = np.column_stack([L, C]); u, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.reshape(-1); n = np.bincount(inv).astype(float); mean = lambda X: np.stack([np.bincount(inv, X[:, c]) / n for c in range(X.shape[1])], 1)
    V2, D2 = mean(V), mean(D); T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); e2 = np.concatenate([ear, ear]); T = inv[T]; ok = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2]); T, e2 = T[ok], e2[ok]; _, one = np.unique(np.sort(T, 1), axis=0, return_index=True); T, e2 = T[one], e2[one]; o = np.argsort(-D2, 1)[:, :4]; w2 = np.take_along_axis(D2, o, 1); w2 /= w2.sum(1, keepdims=True); print(f"cell {cell}: {len(V2)} points, {len(T)} triangles"); return V2.astype(np.float32), T.astype(np.int32), o.astype(np.int64), w2.astype(np.float32), e2.astype(np.int8), {k: mean(v).astype(np.float32) for k, v in att.items()}
def places(seed=12):
    """Level ground that we see from the ledge, from the floor or both."""
    import time, path
    sys.path[:0] = [str(ROOT / "land")]; import shape as S
    H = lambda x, y: S.height(np.ravel(x), np.ravel(y)).reshape(np.shape(x)); r = np.random.default_rng(seed); eyes = [np.asarray(path.eye(t)[0], float) for t in (1.0, 7.8, 12.0, 15.0)]; out = []; t0 = time.time()
    for j, (cx, cy, n, sp) in enumerate(CENTRES):
        sp = sp * 1.5 + 8; g = np.arange(-sp, sp + .1, 3.0); X, Y = np.meshgrid(cx + g, cy + g * 1.2, indexing="ij"); Z = H(X, Y); sl = np.hypot(np.gradient(Z, 3.0, axis=0), np.gradient(Z, 3.6, axis=1)); P = np.stack([X, Y, Z], -1).reshape(-1, 3); ok = np.flatnonzero(sl.ravel() < .20); see = np.zeros((len(ok), len(eyes)), bool)
        for e, E in enumerate(eyes): Q = P[ok] + (0, 0, 2.2); u = np.concatenate([np.linspace(.03, .9, 40), np.linspace(.905, .985, 16)]); R = E + (Q[:, None] - E) * u[None, :, None]; see[:, e] = (H(R[..., 0], R[..., 1]) < R[..., 2]).all(1)
        q = see.sum(1); print(f"herd {j} at ({cx}, {cy}): {len(ok)} level places of {len(P)}, seen from the ledge {see[:, 0].sum()}, at the jump {see[:, 1].sum()}, from the floor {see[:, 2].sum()} {see[:, 3].sum()}, ground {np.median(P[ok, 2]) if len(ok) else 0:.1f}  ({time.time() - t0:.0f} s)", flush=True); ok, q = ok[q > 0], q[q > 0]; got = []; main = r.choice([-1, 1]) * 90 + r.uniform(-25, 25)
        for i in np.argsort(-(q + r.uniform(0, 1.4, len(q)))):
            p = P[ok[i]] + (*r.uniform(-1, 1, 2), 0)
            if len(got) >= n: break
            if any(np.hypot(*(p[:2] - o_[0][:2])) < 8.5 for o_ in got): continue
            does = int(r.choice([0, 1, 1, 2])); k = float(r.uniform(.86, 1.06) if len(got) or n < 4 else 1.0) * (.55 if len(got) == n - 1 and n > 4 else 1.0); hd = main + r.normal(0, 16 if does == 0 else 38); go = np.array([math.sin(math.radians(hd)), math.cos(math.radians(hd))]); d = np.arange(-4, 27, 1.0); line = p[:2] + go * d[:, None]; z = H(line[:, 0], line[:, 1])
            if does == 0 and np.abs(np.diff(z)).max() > .28: does = 1
            if does: d0 = np.array([(a, b) for a in (-1.6, 1.6) for b in (-.8, .8)]) * k; z0 = H(p[0] + d0[:, 0] * go[0] + d0[:, 1] * go[1], p[1] + d0[:, 0] * go[1] - d0[:, 1] * go[0]); p[2] = z0.mean() - .06
            else: p[2] = z[4]
            got.append((p, hd, k, does, z - .05, j))
        out += got; print("   ", len(got), "animals:", [(round(float(o_[0][0])), round(float(o_[0][1])), ("walks", "feeds", "listens")[o_[3]]) for o_ in got])
    at = np.array([o_[0] for o_ in out]); E = eyes[0]; dist = np.linalg.norm(at - E, axis=1); return dict(at=at.astype(np.float64), heading=np.array([o_[1] for o_ in out]), size=np.array([o_[2] for o_ in out]), does=np.array([o_[3] for o_ in out]), path_d=np.arange(-4, 27, 1.0), path_z=np.array([o_[4] for o_ in out]), herd=np.array([o_[5] for o_ in out]), te0=-dist / 4, phase=np.random.default_rng(5).uniform(0, 8, len(out)), level=(dist > 330).astype(int))
if __name__ == "__main__":
    d = places(); b = np.load(HERE / "cache" / "body_far.npz", allow_pickle=True); d["bones"] = b["bones"]
    for lv, cell in enumerate((.36, .56)):
        V, T, W, w, e, a = light_body(cell); d.update({f"V{lv}": V, f"F{lv}": T, f"W{lv}": W, f"w{lv}": w, f"ear{lv}": e}); d.update({f"{k}{lv}": v for k, v in a.items()})
    np.savez(FILE, **d); s = Herd(make=False); import path, time
    n = sum(len(d[f"F{int(v)}"]) for v in d["level"]); t0 = time.time(); print(len(d["at"]), "animals,", n, "triangles in all")
    from giant.views import project
    for t in (0, 2.7, 5, 7, 9, 12, 15): P = s.points(t, path.eye(t)[0]); x, y, z = project(P, t); i = np.repeat(np.arange(s.n), [len(d[f"V{int(v)}"]) for v in d["level"]]); print(f"{t} s: " + "  ".join(f"{a}:{np.median(x[i == a]):.0f},{np.median(y[i == a]):.0f}" for a in range(s.n) if (z[i == a] > 0).all() and 0 < np.median(x[i == a]) < 1920 and 0 < np.median(y[i == a]) < 1080))
    print(f"{(time.time() - t0) / 7:.2f} s a frame")
