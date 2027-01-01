"""rd30.py: the two riders, bodies, clothes and all their movement.
  import rd30;  r = rd30.Rider("woman" | "man", col);  r.pose(j, k)          j = instant 0, 1, 2 (shown at scene frame j), k = step of the film's clock; everything else comes from ride.args(who, k)
  H, N = r.head(k)          world matrices for hd30.Head(who, col).pose(j, k, H, N)
Needs lib/rd30_<who>.blend, .npz, lib/rd30_body_<who>.npz, lib/rd30_cloth_<who>_jacket.npy, _shorts.npy, work/rd30_kin.py, work/ride.py.  r.pre: 4x4 put in front of the world (tests only)."""
import sys, os, bpy, numpy as np; sys.path.insert(0, "/root/collie/work"); from mathutils import Matrix; os.environ.get("KIN") and sys.path.insert(0, os.environ["KIN"]); import ride, rd30_kin as K
FINE = np.float32(1e-4); LIB = "/root/collie/lib/"; NEW = os.environ.get("RD30_NEW", LIB)      # RD30_NEW: a trial build (tests only)
def _curves(idb): ad = idb.animation_data; return ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
class Rider:
    def __init__(s, who, col, drops=True):
        s.who = who; s.B = K.Body(who); s.pre = np.eye(4); z = np.load(NEW + "rd30_%s.npz" % who); names = [str(n) for n in z["names"]]; kind = [str(q) for q in z["kind"]]; st = z["start"]
        with bpy.data.libraries.load(NEW + "rd30_%s.blend" % who, link=False) as (a, b): b.objects = [n for n in a.objects if n in names and (drops or not n.endswith("drops"))]
        for im in bpy.data.images:                                             # the picture of the skin, wherever the file was built
            p = LIB + os.path.basename(im.filepath.replace("\\", "/"))
            if im.source == "FILE" and not im.packed_file and "hd30_" in p and os.path.exists(p) and bpy.path.abspath(im.filepath, library=im.library) != p: im.filepath = p
        got = {o.name.split(".")[0]: o for o in b.objects if o}; s.ob = {}; s.sl = {}; keep = []; n = 0
        for i, nm in enumerate(names):
            if nm not in got: continue
            o = got[nm]; col.objects.link(o); short = nm.split("_", 2)[2]; s.ob[short] = o; o.rotation_mode = "QUATERNION"; kb = o.data.shape_keys.key_blocks
            for f in range(3):
                for q in range(3): kb["t%d" % q].value = float(q == f); kb["t%d" % q].keyframe_insert("value", frame=f)
                o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f)
            for c in list(_curves(o)) + list(_curves(o.data.shape_keys)):
                for p in c.keyframe_points: p.interpolation = "LINEAR"
            if kind[i] not in ("drops", "zip"): keep.append(np.arange(st[i], st[i + 1])); s.sl[short] = slice(n, n + len(keep[-1])); n += len(keep[-1])
        ix = np.concatenate(keep); s.v = z["v"][ix].astype(np.float32); wi, ww = z["wi"][ix], z["ww"][ix]; s.W = np.zeros((n, s.B.nb), np.float32); [np.add.at(s.W, (np.arange(n), wi[:, c]), ww[:, c]) for c in range(6)]; s.dr = (z["dr_tri"], z["dr_uv"], z["dr_loc"]) if "drops" in s.ob else None
        s.zp = (z["zp_tri"], z["zp_uv"], z["zp_loc"][:, None]) if "zip" in s.ob else None; here = lambda f: (NEW if os.path.exists(NEW + f) else LIB) + f; s.cl = {g: np.load(here("rd30_cloth_%s_%s.npy" % (who, g)), mmap_mode="r") for g in ("jacket", "shorts")}; s.oc = {k: {(c.data_path, c.array_index): c for c in _curves(o)} for k, o in s.ob.items()}; s.last = None; s._c = {}
        s.fj = None; s.nj = np.arange(n)
        if "jk_v" in z.files:                                                  # the jacket in two layers: simulated points, and four times as many that carry the small folds
            m = len(z["jk_v"]); Wj = np.zeros((m, s.B.nb), np.float32); [np.add.at(Wj, (np.arange(m), z["jk_wi"][:, c]), z["jk_ww"][:, c]) for c in range(6)]; ix_, wt_ = z["jk_idx"], z["jk_wt"]; f = z["jk_f4"]; cols = []
            for c in range(ix_.shape[1]): r = np.where(wt_[:, c] != 0)[0]; len(r) and cols.append((None if len(r) == len(ix_) else r, ix_[r, c], wt_[r, c][:, None]))
            s.fj = dict(v=z["jk_v"].astype(np.float32), W=Wj, cols=cols, f=f, fl=f.T.ravel(), n=len(ix_), sg=float(z["jk_sg"])); s.cl["fine"] = np.load(here("rd30_fine_%s.npy" % who), mmap_mode="r"); j_ = s.sl["jacket"]; s.nj = np.r_[np.arange(0, j_.start), np.arange(j_.stop, n)]
        s.Wn = s.W[s.nj]; s.vn = s.v[s.nj]; s.kn = None
        if "kn_dv" in z.files and "legs" in s.sl: q = s.sl["legs"]; s.kn = (z["kn_dv"], s.v[q][:, 0] > 0)      # kneecap and tendon stand out more when the knee is bent
        s.li = z["leg_in"] if "leg_in" in z.files and "legs" in s.sl else None      # his thighs under the loose trouser legs are drawn in while they ride
        s.cr = {}
        for g, t in (("jacket", "_jacket"), ("shorts", "_shorts"), ("jacket", "")):
            if "cr_pair" + t in z.files: e = z["cr_edge" + t]; m = len(z["cr_len" + t][0]); s.cr[g] = (z["cr_pair" + t], z["cr_len" + t], np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]], 1 / (np.bincount(np.r_[e[:, 0], e[:, 1]], minlength=m) + 1e-6))
    def press(s, x, g="jacket"):
        """0..1 for every point of the jacket and four directions: how much shorter 7 cm of cloth have become there"""
        P, L, a, b, d = s.cr[g]; r = np.linalg.norm(x[P[:, 0]] - x[P[:, 1]], axis=2) / np.maximum(L, 1e-6); q = np.where(L > .035, np.clip((1 - r - .02) / .20, 0, 1), 0.0)
        for _ in range(2): q = .4 * q + .6 * np.stack([np.bincount(a, c[b], len(c)) * d for c in q])
        return q.T.astype(np.float32)
    def solve(s, k):
        k = min(max(int(k), 0), ride.N - 1)
        if k not in s._c:
            if len(s._c) > 8: s._c.clear()
            a = ride.args(s.who, k); s._c[k] = (a, s.B.solve(a))
        return s._c[k]
    def head(s, k): a, P = s.solve(k); M = s.pre @ a["M"]; return M @ P["H"], M @ P["N"]
    def cloth(s, g, tau):
        """offsets of the simulated cloth at this moment (smooth curve through four neighbours)"""
        c = s.cl[g]; f = tau * 30; i = int(np.floor(f)); u = np.float32(f - i); q = [c[min(max(i + d, 0), len(c) - 1)].astype(np.float32) for d in (-1, 0, 1, 2)]; return (q[1] + .5 * u * (q[2] - q[0] + u * (2 * q[0] - 5 * q[1] + 4 * q[2] - q[3] + u * (3 * (q[1] - q[2]) + q[3] - q[0])))) * (FINE if g == "fine" else np.float32(1 / 200000))
    def points(s, k):
        """all points in the bike frame, and the drops"""
        a, P = s.solve(k); off = (P["p"] - np.einsum("bij,bj->bi", P["R"], s.B.h)).astype(np.float32); R9 = P["R"].reshape(-1, 9).astype(np.float32); x = np.empty((len(s.v), 3), np.float32); v = s.v.copy(); q = s.sl["shorts"]; v[q] += s.cloth("shorts", a["tau"])
        if s.fj is None: q = s.sl["jacket"]; v[q] += s.cloth("jacket", a["tau"])
        if s.kn is not None: b_ = [min(max((180 - P["ck"]["knee_" + q_] - 22) / 75, 0), 1) for q_ in "RL"]; b_ = [t * t * (3 - 2 * t) for t in b_]; v[s.sl["legs"]] += s.kn[0] * np.where(s.kn[1], np.float32(b_[0]), np.float32(b_[1]))[:, None]
        if s.li is not None and P["g"].get("N_", 0) > 0: v[s.sl["legs"]] += s.li * np.float32(P["g"]["N_"])
        x[s.nj] = np.einsum("nij,nj->ni", (s.Wn @ R9).reshape(-1, 3, 3), v[s.nj]) + s.Wn @ off
        if s.fj is not None:
            J = s.fj; y = np.einsum("nij,nj->ni", (J["W"] @ R9).reshape(-1, 3, 3), J["v"] + s.cloth("jacket", a["tau"])) + J["W"] @ off; o = np.zeros((J["n"], 3), np.float32)
            for r, i, w in J["cols"]:
                if r is None: o += w * y[i]
                else: o[r] += w * y[i]
            f = J["f"]; c = np.cross(o[f[:, 2]] - o[f[:, 0]], o[f[:, 3]] - o[f[:, 1]]); nn = np.stack([np.bincount(J["fl"], np.tile(c[:, i], 4), J["n"]) for i in range(3)], 1); nn *= J["sg"] / (np.linalg.norm(nn, axis=1)[:, None] + 1e-12); x[s.sl["jacket"]] = o + (nn * s.cloth("fine", a["tau"])[:, None]).astype(np.float32)
        ex = {}
        for nm, st in (("drops", s.dr), ("zip", s.zp)):
            if st is None: continue
            t, uv, lo = st; j = x[s.sl["jacket"]]; p0, p1, p2 = j[t[:, 0]], j[t[:, 1]], j[t[:, 2]]; e1, e2 = p1 - p0, p2 - p0; nn = np.cross(e1, e2); nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-12; t1 = e1 / (np.linalg.norm(e1, axis=1)[:, None] + 1e-12); t2 = np.cross(nn, t1); c = p0 + uv[:, :1] * e1 + uv[:, 1:] * e2; ex[nm] = (c[:, None] + lo[..., :1] * t1[:, None] + lo[..., 1:2] * t2[:, None] + lo[..., 2:] * nn[:, None]).reshape(-1, 3)
        return a, x, ex
    def pose(s, j, k):
        a, x, ex = s.points(k); M = Matrix((s.pre @ a["M"]).tolist()); lo, q = M.to_translation(), M.to_quaternion()
        if s.last is not None and q.dot(s.last) < 0: q = -q
        if j == 0 or s.last is None: s.last = q.copy()
        for nm, o in s.ob.items():
            co = ex[nm] if nm in ex else x[s.sl[nm]]; key = o.data.shape_keys; key.key_blocks["t%d" % j].data.foreach_set("co", np.ascontiguousarray(co, np.float32).ravel()); c = s.oc[nm]
            for i in range(3): c[("location", i)].keyframe_points[j].co = (j, lo[i])
            for i in range(4): c[("rotation_quaternion", i)].keyframe_points[j].co = (j, q[i])
            if j == 1 and nm in s.cr and "cr" in o.data.attributes: o.data.attributes["cr"].data.foreach_set("color", np.ascontiguousarray(s.press(co, nm)).ravel())
            if j == 2:
                for f in c.values(): f.update()
            key.update_tag(); o.data.update_tag(); o.update_tag()
        return a
