"""rd30_leg.py [mm] : where his thigh comes through the shorts (seen or not), how deep; with a number: his legs under the shorts are drawn in by that much (stage3/rd30_man.npz), nothing within 3 cm of the hem"""
import sys, os; sys.argv = [sys.argv[0], "man", "20"] + sys.argv[1:]; mm = float(sys.argv[3]) if len(sys.argv) > 3 else 0; src = open("/root/collie/work/rd30_vis.py").read(); i = src.index("z_ = np.load(L"); open("/root/collie/work/rd30_vish.py", "w").write(src[:i]); sys.path.insert(0, "/root/collie/work"); from rd30_vish import *; from rd30_vish import np; q = np.unique(cov["legs", "shorts"]); lg = me.p["legs"]; v = me.v[lg]; S = "/root/collie/cache/rd30/stage3/rd30_man.npz"
sh = me.v[me.p["shorts"]]; print("LEG shorts z %.3f to %.3f" % (sh[:, 2].min(), sh[:, 2].max()), "covered leg points", len(q), "z", v[q][:, 2].min().round(3), v[q][:, 2].max().round(3))
def test(tag):
    w = {}
    for k in (20, 400, 1040, 2000, 3120, 4000, 4020, 4040, 4080, 4180, 4360):
        a, X = me.at(k); G["shorts"]["m"].points.assign(X["shorts"].astype(np.float32)); G["shorts"]["m"].refit(); d, f = run(q1, X["legs"][q], G["shorts"]["m"], .035); o = (d > .0004) & (d < .02); w[k] = (int(o.sum()), round(float(np.percentile(d[o], 90)) * 1000, 1) if o.any() else 0, np.round(np.median(v[q][o], 0), 2).tolist() if o.any() else None)
    print("LEG", tag, w)
test("as it is")
if mm:
    z = dict(np.load(S)); L_ = np.load("/root/collie/lib/rd30_body_man.npz"); f4 = None; ax = np.zeros_like(v)
    for sd in (1, -1):
        s_ = (v[:, 0] > 0) == (sd > 0); a_, b_ = me.B.J("upperleg01.R") * [sd, 1, 1], me.B.J("lowerleg01.R") * [sd, 1, 1]; t = np.clip(((v - a_) @ (b_ - a_)) / ((b_ - a_) @ (b_ - a_)), 0, 1.15); r = v - (a_ + t[:, None] * (b_ - a_)); ax[s_] = (r / np.maximum(np.linalg.norm(r, axis=1)[:, None], 1e-6))[s_]
    zh = sh[:, 2].min(); u = np.clip((v[:, 2] - zh - .005) / .035, 0, 1); u = u * u * (3 - 2 * u); p = v - ax * (mm / 1000 * u)[:, None]; full = z["v"]; dt = full.dtype; full[lg] = p.astype(dt); me.v[lg] = p; v = p; test("drawn in %.0f mm" % mm); np.savez(S[:-4] + "_new.npz", **z); print("LEG written", S[:-4] + "_new.npz")
