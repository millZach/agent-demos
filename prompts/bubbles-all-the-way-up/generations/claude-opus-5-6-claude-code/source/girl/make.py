"""Processor half of the head: form, skin colours, every hair, eyes -> out/girl/head.npz (world metres, she stands in the cabin already).
  bash girl/py.sh girl/make.py [fine .6] [hairs 62000]"""
import os, sys, time
import numpy as np
import shape, paint, hair, inside, place
ROOT = os.environ.get("PLANCK", ".")


def form(fine):
    """the bare form; kept on disk as long as shape.py stays the same"""
    import hashlib, glob
    k = hashlib.md5(open(shape.__file__, "rb").read() + open(shape.__file__.replace("shape.py", "dims.py"), "rb").read() + (str(fine) + os.environ.get("GIRL_EYE", "")).encode()).hexdigest()[:10]; p = f"{ROOT}/out/girl/mesh_{k}.npz"
    if not os.path.exists(p):
        r = shape.mesh(fine); np.savez(p[:-4] + ".tmp.npz", v=r["v"], f=r["f"], sym=r["sym"]); os.replace(p[:-4] + ".tmp.npz", p)
        for q in sorted(glob.glob(f"{ROOT}/out/girl/mesh_*.npz"), key=os.path.getmtime)[:-1 if not os.environ.get("GIRL_EYE") else -9]: os.remove(q)
    r = np.load(p); return r["v"], r["f"], r["sym"]


def main(fine=.6, hairs=62000):
    t0 = time.time(); say = lambda x: print(f"  {time.time() - t0:5.1f} s {x}", flush=True); v, f, S = form(fine); say("form"); N = shape.normals(v, f); T = shape.tab(); near = np.flatnonzero(paint.eye(S)[3] < 21); cave = np.zeros(len(v)); a, b = v[near], N[near]; cave[near] = np.maximum(*(k * np.clip(1 - shape.at(a + b * h, T) / h - lo, 0, 1) for h, k, lo in ((.9, 1.5, .10), (2.4, 1.2, .16)))); C, M, Z, LC, LI, scalp, brow = paint.skin(S, cave); say("skin"); v = v + N * paint.relief(S)[:, None]; N = shape.normals(v, f); W = place.world; D = {}
    D["skin_v"], D["skin_f"], D["skin_c"], D["skin_m"], D["skin_rest"], D["skin_z"], D["skin_lc"], D["skin_l"] = W(v).astype("f4"), f.astype("i4"), C.astype("f4"), M.astype("f4"), v.astype("f4"), Z.astype("f4"), LC.astype("f4"), LI.astype("f4")
    old = os.environ.get("GIRL_HAIR")                                # a finished head: its hair is taken over as it is. The roots are drawn by lot from the points of the mesh, so after a change at the eyes every hair would lie a little differently
    if old: h = np.load(old); sets = {}; [D.update({f"h_{k}_{q}": h[f"h_{k}_{q}"] for q in "prt"}) for k in ("hair", "wisps", "baby", "temple")]
    else: fl, guides = hair.floating(v, f, N, scalp * (S[:, 2] > -50), hairs); say("hair"); sets = dict(hair=fl, wisps=hair.wisps(v, f, N), baby=hair.baby(v, f, N), temple=hair.temple(v, f, N, scalp))
    sets |= dict(brows=hair.brows(v, f, N), lashes=hair.lashes(), down=hair.down(v, f, N, 1 - np.clip(scalp + brow, 0, 1))); say("small hairs")
    for k, s in sets.items(): D[f"h_{k}_p"], D[f"h_{k}_r"], D[f"h_{k}_t"] = W(s["P"].reshape(-1, 3)).reshape(s["P"].shape).astype("f4"), (s["r"] * shape.SCALE * 1e-3).astype("f4"), s["tone"].astype("f4")
    P, fc = inside.ball(); D["ball_v"], D["ball_f"] = P.astype("f4"), fc.astype("i4"); P, fc, val, U = inside.iris(); D["iris_v"], D["iris_f"], D["iris_t"], D["iris_u"] = P.astype("f4"), fc.astype("i4"), val.astype("f4"), U.astype("f4"); P, fc = inside.backing(); D["back_v"], D["back_f"] = P.astype("f4"), fc.astype("i4")
    A = [inside.tears(s) for s in (1, -1)]; P = shape.to_world(np.concatenate([A[0][0], A[1][0]])); D["tears_v"], D["tears_f"] = W(P).astype("f4"), np.concatenate([A[0][1], A[1][1] + len(A[0][0])]).astype("i4"); T_ = inside.teeth()
    for n_, (q_, f_) in zip(("teeth", "tongue"), T_): D[n_ + "_v"], D[n_ + "_f"] = W(shape.to_world(q_)).astype("f4"), f_.astype("i4")
    e_ = []                                                       # the edges of her lids, for the soft shade they lay on the eyeballs (build.py)
    for s in (1, -1):
        x = np.linspace(shape.EX + shape.XI + 1.5, shape.EX + shape.XO - 1.5, 40); u = paint._lids(x)
        for k in (0, 1): z = u[:, k]; q = shape.grow(np.stack([x, np.sqrt(np.maximum(shape.LID_R ** 2 - (x - shape.EX) ** 2 - z ** 2, 1.)), z], 1)); q[:, 0] *= s; e_.append(shape.to_world(q))
    D["lids"] = W(np.concatenate(e_)).reshape(2, 2, 40, 3); D["eyes"] = shape.to_world([[shape.EX, 0, 0], [-shape.EX, 0, 0]]); D["M"] = place.matrix(); out = os.environ.get("GIRL_HEAD", f"{ROOT}/out/girl/head.npz"); np.savez(out[:-4] + ".tmp.npz", **D); os.replace(out[:-4] + ".tmp.npz", out); say(f"saved, {len(v)} skin points, {sum(int(np.prod(s['P'].shape[:2])) for s in sets.values())} hair points")


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else .6, int(sys.argv[2]) if len(sys.argv) > 2 else 62000)
