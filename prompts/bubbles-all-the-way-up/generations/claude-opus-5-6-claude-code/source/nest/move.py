"""nest, round 2: what moves in the large foam. PYTHONPATH=lib py/bin/python nest/move.py [its=4] [keep=.92]     after nest/big.py -> out/nest/move.npz (processor, under a minute)
From 60.2 s the bubbles round the origin swell a little; at JOIN the wall between two large ones opens and they become one; at POP a front bubble bursts and its neighbours spring into the gap. The wall at the origin, on which the suds of the place foam lie, keeps still until 60.9 s.
Saved: ids (points that move), t (seconds), D (where they are then, minus where they rest; 16-bit, times scale), off (per point: when the seam there stops being one), gone (per wall point: when that bit of wall is gone; 1e6 = never)."""
import sys, time, numpy as np
sys.path[:0] = ["nest", "src"]
from soap import pull, corners, volumes
from scipy.spatial import cKDTree
from events import WHEN
kw = dict(x.split("=") for x in sys.argv[1:]); ITS, KEEP = int(kw.get("its", 4)), float(kw.get("keep", .92)); JOIN, POP = WHEN["nest_join"] + 57.6, WHEN["nest_pop"] + 57.6; TA, TB, RATE = 60.2, 62.4, 30; OPEN = .15; t0 = time.time(); say = lambda *a: print(f"{time.time() - t0:5.1f}s", *a, flush=True)
ease = lambda u: (lambda c: c * c * (3 - 2 * c))(np.clip(u, 0, 1)); z = np.load("out/nest/foam.npz"); B_, k = z["frame"], float(z["k"]); X0 = z["X"].astype(np.float64) @ B_; vi, F, wq_ = z["vi"].astype(np.int64), z["F"].astype(np.int64), z["wall"]; Q = vi[F]; w = wq_[F[:, 0]]; A, B = z["WA"][w].astype(np.int64), z["WB"][w].astype(np.int64); seam = z["seam"].astype(np.int64); NB = len(z["R"]) + 1
J, O = (A == 2) & (B == 3), (A == 0) & (B == 6); say("wall that opens", J.sum(), "quads, skin that bursts", O.sum(), "skin at the origin", ((A == 0) & (B == 1)).sum()); cj, co = X0[np.unique(Q[J])].mean(0), X0[np.unique(Q[O])].mean(0); say("they stand at", cj.round(3), co.round(3))
free = np.maximum(ease((.66 - np.linalg.norm(X0 - cj, axis=1)) / .28), ease((.60 - np.linalg.norm(X0 - co, axis=1)) / .26))
S = np.zeros(NB, bool); f = free[Q].max(1) > 0; S[A[f]] = S[B[f]] = True; S[0] = False; act = S[A] | S[B]; pts, inv = np.unique(Q[act], return_inverse=True); q = inv.reshape(-1, 4).astype(np.int64); a, b = A[act], B[act]; new = np.full(len(X0), -1, np.int64); new[pts] = np.arange(len(pts)); m = (new[seam] >= 0).all(1); sm = new[seam[m]]
W0 = X0[pts] * k; fr = free[pts]; mid = np.unique(q[(a == 0) & (b == 1)]); r = np.hypot(*(X0[pts[mid]][:, [0, 2]].T)); held = np.zeros(len(pts)); held[mid] = ease((.19 - r) / .06); near = cKDTree(W0[mid] / k).query(W0 / k, distance_upper_bound=.06)[0]; held = np.maximum(held, np.where(np.isfinite(near) & (np.hypot(W0[:, 0], W0[:, 2]) / k < .13), 1., 0.)); vol0 = volumes(W0, q, a, b, NB); vol0[~S] = 0; assert (vol0[S] > 0).all(); P = z["P"].astype(np.float64); cs, cq = corners(q, len(pts)); say("moving", len(pts), "points", len(q), "quads", S.sum(), "bubbles")
def hole(on, at):
    """for the points of a wall: 0 where the hole begins, 1 at its farthest edge; 9 elsewhere"""
    h = np.full(len(pts), 9.); p = np.unique(q[on]); x = W0[p] / k; c = x[np.argmin(((x - at) ** 2).sum(1))]; d = np.linalg.norm(x - c, axis=1); d = d * (1 + .10 * np.sin(23 * x[:, 0] + 5) + .08 * np.sin(31 * x[:, 2] + 1) + .06 * np.sin(47 * x[:, 1])); h[p] = (d / d.max()).clip(0, 1); return h
oj, op = (a == 2) & (b == 3), (a == 0) & (b == 6); hj, hp = hole(oj, cj + [.02, -.02, .015]), hole(op, co + [.012, -.05, -.015]); tg = np.minimum(JOIN + OPEN * hj, POP + OPEN * .7 * hp); tg[(hj > 1) & (hp > 1)] = 1e6                                      # when a point of an opening wall is gone
tq = np.where(oj, JOIN + OPEN * hj[q].clip(0, 1).mean(1), np.where(op, POP + OPEN * .7 * hp[q].clip(0, 1).mean(1), 1e6)); ej, ep = (hj[sm] <= 1).all(1), (hp[sm] <= 1).all(1); te = np.where(ej, JOIN + OPEN * hj[sm].mean(1), np.where(ep, POP + OPEN * .7 * hp[sm].mean(1), 1e6)); cnt = np.bincount(sm.ravel(), minlength=len(pts)); hit = np.bincount(sm[te < 1e5].ravel(), minlength=len(pts)); off = np.where((hit > 0) & (hit == cnt), np.where(tg < 1e5, tg, 1e6), 1e6)
grow = np.random.default_rng(5).uniform(0, 1, NB) ** 1.5 * .5; grow[:8] = [0, .05, .8, .5, .4, .5, .9, .6]; full = np.zeros(NB); d = np.linalg.norm(z["C"] @ B_ - (cj + co) / 2, axis=1); full[1:] = ease((.62 - d) / .3); grow *= full
steps = TA + np.arange(int(round((TB - TA) * RATE)) + 1) / RATE; D = np.zeros((len(steps), len(pts), 3), np.float32); V, U, grp = W0.copy(), np.zeros_like(W0), np.arange(NB); most = []
for s, t in enumerate(steps):
    v = vol0 * (1 + .30 * grow * (t - TA) / (TB - TA)); g = fr * (1 - held * (1 - .25 * ease((t - 60.9) / .8)))
    if t >= JOIN:
        if grp[3] != 2: grp[3] = 2; P[2] = (P[2] + P[3]) / 2
        v[2] += v[3]; v[3] = 0
    if t >= POP: grp[6] = 0; v[6] = 0
    if s: pull(V, P, q, a, b, 1 - ease((t - tq + .02) / .05), grp, v, g, ITS, .5, .30, sm, 1 - .999 * ease((t - te) / .12), .25, cs, cq, U, KEEP)
    D[s] = (V - W0) / k; most.append(np.linalg.norm(D[s], axis=1).max())
    if s % 11 == 0: say(f"{t:.2f}", "moved at most", most[-1].round(4), "a tenth of a percent more than", np.percentile(np.linalg.norm(D[s], axis=1), 99.9).round(4))
# what already moves at the start would be a jerk: the first moments are eased in
jump = np.linalg.norm(np.diff(D, axis=0), axis=2); say("largest step between two pictures", jump.max().round(4), "at", steps[jump.max(1).argmax() + 1].round(2)); mv = np.linalg.norm(D, axis=2).max(0) > 1.5e-4; scale = np.abs(D).max() / 32000
gone = np.full(len(vi), 1e6, np.float32); sel = np.isin(wq_, np.unique(w[J | O])); gone[sel] = np.where(new[vi[sel]] >= 0, tg[new[vi[sel]]], 1e6); lost = np.nonzero(off < 1e5)[0]
np.savez("out/nest/move.npz", ids=pts[mv].astype(np.int32), t=steps, D=(D[:, mv] @ B_.T / scale).round().clip(-32767, 32767).astype(np.int16), scale=scale, off_ids=pts[lost].astype(np.int32), off=off[lost].astype(np.float32), gone=gone); say("saved", mv.sum(), "moving points,", len(lost), "seam points that melt,", (gone < 1e5).sum(), "wall points that go")
