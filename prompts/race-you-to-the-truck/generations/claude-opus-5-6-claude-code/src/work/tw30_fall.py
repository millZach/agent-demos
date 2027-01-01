"""tw30_fall.py: the windthrown tree over his shortcut, already in world place -> lib/tw30_fall.blend
root plate on the ground at the right carries the thick end, the top lies on the left bank; he runs under it"""
import os; os.environ["FPS"] = "120"
import sys; sys.path.insert(0, "/root/collie/work"); import bpy, math, time, numpy as np, course10 as C
from tw30_lib import *
def build(W):
    z = np.load("/root/collie/cache/tw30_probe.npz"); g = np.random.default_rng(77)
    def gr(x, y): i = np.clip(np.round((np.asarray(x) - z["gx"][0]) / .1).astype(int), 0, len(z["gx"]) - 1); j = np.clip(np.round((np.asarray(y) - z["gy"][0]) / .1).astype(int), 0, len(z["gy"]) - 1); return z["gz"][i, j]
    Apt, Ppt = C.at(C.S_A), C.at(C.S_P); lc = Apt + (Ppt - Apt) * .40; c0 = lc[:2] + [.5, .15]; yaw = math.radians(-79); d3 = np.array([-math.sin(yaw), math.cos(yaw)]); nn = np.array([-d3[1], d3[0]]); LEN, T_R = 7.9, .80; RA, RB = .200, .098
    al = lambda y: T_R - y                                      # place along the old line; y = metres from the root plate
    g0 = float(gr(*(c0 + d3 * T_R))); yb = np.linspace(5.6, LEN, 40); bank = gr(*(c0[:, None] + d3[:, None] * al(yb))); rr = lambda y: np.interp(y, [0, LEN], [RA, RB])
    z0 = g0 + .985; need = (bank + rr(yb) - .035 - z0) / yb; sl = need.max(); sag = lambda y: -.095 * np.sin(np.pi * np.clip(y / 6.6, 0, 1)); axis = lambda y: z0 + sl * y + sag(y)
    yc = T_R + 1.52; print("FALL ground at the plate %.2f, axis %.2f, slope %.3f, at his path: axis %.3f under side %.3f (camera -17.04, before -16.745), touches the bank at y %.1f" % (g0, z0, sl, axis(yc), axis(yc) - rr(yc) * 1.06, yb[need.argmax()]), flush=True)
    ps, (P, N, G) = W.trunk(LEN, RA, RB, 101, bark=.60, bend=.045, endA="none", endB="broken", rot=.22, knots=30, stubs=30, whorl=.62, thick=.020, sink=.0, mossy=.70, n_moss=11000, flake=130, butt=.42, tone=.95)
    back = lambda v: np.c_[v[:, 0], v[:, 1] + LEN / 2, v[:, 2] - np.interp(v[:, 1] + LEN / 2, [0, LEN], [RA, RB])]
    def low(p):          # lift() of trunk() does not touch the parts that are added after it
        q = dict(p); q["v"] = back(p["v"]); return q
    ps = [low(p) for p in ps if p is not None]
    # ------------------------------------------------------------------ root plate: soil cake with moss on its rim, big roots that run out of the foot of the trunk
    rp = W.rootplate(0., .98, 9, -.10); ps += [move(p, None, (0, -.02, 0)) for p in rp]
    for k in range(11):
        a = k / 11 * 2 * math.pi + g.normal(0, .16); n = 30; t = np.linspace(0, 1, n); Lr = g.uniform(.80, 1.22) * (1 - .22 * max(0., math.sin(a))); r_ = .135 + (Lr - .135) * t ** 1.25; y_ = .52 * (1 - t) ** 2.6 + .10 * (1 - t) - .03 * t; wob = np.stack([n1(t * 3, 700 + k * 3 + j, 3) for j in range(3)], -1); wob -= wob[0]; path = np.stack([np.cos(a) * r_, y_, np.sin(a) * r_], -1) + wob * .10 * t[:, None]; r9 = g.uniform(.055, .088) * (1 - .84 * t ** .7) + .004; ps.append(tube(path, r9, 14, 1., np.array([.70, .10 + .3 * max(0, math.sin(a)), .45, 0]), W.WOOD, True, .26, 720 + k, 19.))
        for q in range(3): j = g.integers(12, n - 2); m = 14; t2 = np.linspace(0, 1, m); d = path[j] - path[j - 2]; d = d / np.linalg.norm(d) + g.normal(0, .5, 3); d /= np.linalg.norm(d); w2 = np.stack([n1(t2 * 4, 800 + k * 9 + q * 3 + u, 2) for u in range(3)], -1); w2 -= w2[0]; ps.append(tube(path[j] + d * t2[:, None] * g.uniform(.10, .30) + w2 * .022 + np.array([0, 0, -.10]) * t2[:, None] ** 2, r9[j] * .45 * (1 - .8 * t2) + .0012, 7, 1., np.array([.4, 0, .6, 0]), W.WOOD, True, .15, 850 + q, 40.))
    S = join([p for p in ps if np.all(np.asarray(p["mat"]) == W.SOIL)]); F = np.concatenate([f for f, _ in S["f"]]) if isinstance(S["f"], list) else S["f"]; Ns = normals(S["v"], F); Ns[(Ns[:, 1] * np.sign(S["v"][:, 1] + .02)) < 0] *= -1; w = sm(S["v"][:, 2], .15, .75) * sm(Ns[:, 2] + .9 * np.sign(S["v"][:, 1] + .02) * .5, -.1, .6); ps.append(moss(S["v"], Ns, w, 5200, g, (.014, .042), W.MOSSM, tone=.95)); ps.append(needles(S["v"], Ns, 700, g, W.LIT, w=sm(S["v"][:, 2], -.2, .9) + 1e-6))
    top = S["v"][S["v"][:, 2] > .66]
    for k, nm in enumerate(("fern_02_d", "fern_02_a", "fern_02_d")): p = top[g.integers(0, len(top))]; ps.append(W.fern_at(p - [0, 0, .04], None, g.uniform(.50, .75), g, nm))
    i = np.argmin(np.abs(P[:, 1] + LEN / 2 - 1.55) + np.abs(N[:, 2] - 1)); ps.append(W.fern_at(back(P[i][None])[0] - [0, 0, .02], None, .42, g))
    def world(v):
        y = v[:, 1]; sl_ = sl + np.where((y > 0) & (y < 6.6), -.095 * np.pi / 6.6 * np.cos(np.pi * np.clip(y / 6.6, 0, 1)), 0); y2 = y - v[:, 2] * sl_ * .9; xy = c0 + d3 * al(y2)[:, None] + nn * v[:, :1]; return np.c_[xy, axis(np.clip(y, 0, None)) + v[:, 2]]
    org = np.array([*(c0 + d3 * T_R), g0]); FL = []
    for p in ps:
        if p is None: continue
        p = dict(p); p["v"] = world(p["v"]) - org; FL.append(p)
    W.give("tw30_fall", FL); o = bpy.data.objects["tw30_fall"]; me = o.data; o.location = org; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); zt = v[:, 2] + org[2]; near = np.abs((v[:, :2] + org[:2] - c0) @ d3 + 1.52) < .45
    print("FALL %d polygons, size %s, lowest point above his path %.3f" % (len(me.polygons), np.round(v.max(0) - v.min(0), 2), zt[near].min()), flush=True)
