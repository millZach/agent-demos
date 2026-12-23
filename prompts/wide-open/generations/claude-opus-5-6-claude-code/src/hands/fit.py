"""Finds how a hand lies on the cup: skin touches wood, nothing goes through it, joints stay natural. Writes hands/grips.json.
  py/bin/python hands/fit.py [cup] [grab]
cup: right hand round the cup, in the cup's frame (the left one is its mirror image with small changes, made in moves.py).
grab: the stranger's right hand round our right hand, in the frame of our hand."""
import json, math, os, sys, time
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
import skel, cupshape

POLE = (.26, -.20, -.95); HERE = os.path.dirname(os.path.abspath(__file__)); FILE = f"{HERE}/grips.json"
J = [("pp2", 0), ("pp2", 1), ("mp2", 0), ("dp2", 0), ("pp3", 0), ("pp3", 1), ("mp3", 0), ("dp3", 0), ("pp4", 0), ("pp4", 1), ("mp4", 0), ("dp4", 0), ("pp5", 0), ("pp5", 1), ("mp5", 0), ("dp5", 0), ("mc5", 0), ("mc4", 0), ("mc1", 0), ("mc1", 1), ("mc1", 2), ("pp1", 0), ("dp1", 0)]


class Skin:
    """A few thousand points of a hand that follow its bones."""

    def __init__(s, name, H, n=1700, seed=1):
        z = np.load(f"{HERE}/tex/{name}.npz"); r = np.random.default_rng(seed); o = r.permutation(np.nonzero(z["v"][:, 1] > -.03)[0]); g = o[(z["isf"][o] > .5) & (z["up"][o] < -.5)]; pick = np.unique(np.concatenate([o[:n], g[:1300]])); s.H = H; s.v = z["v"][pick]; s.n = z["n"][pick]; s.wi, s.wv = z["wi"][pick], z["wv"][pick]; s.f, s.s, s.up, s.isf = z["finger"][pick], z["s"][pick], z["up"][pick], z["isf"][pick]
        R = H.rest(); s.inv = np.stack([np.linalg.inv(R[b]) for b in skel.BONES])

    def pose(s, world):
        M = np.stack([world.get(b, world["hand"] @ np.linalg.inv(np.eye(4)) @ s.H.rest()[b]) for b in skel.BONES]) @ s.inv; m = (M[s.wi] * s.wv[..., None, None]).sum(1)
        p = np.einsum("nij,nj->ni", m[:, :3, :3], s.v) + m[:, :3, 3]; q = np.einsum("nij,nj->ni", m[:, :3, :3], s.n); return p, q / np.linalg.norm(q, axis=1)[:, None]


def unpack(x, base, h0):
    hand = skel.mat(h0[:3, :3] @ rotvec(x[3:6]), h0[:3, 3] + x[:3] * .01); p = {k: list(v) for k, v in base.items()}
    for (j, a), v in zip(J, x[6:]):
        p[j][a] += v * 10
    return hand, p


def rotvec(v):
    a = np.linalg.norm(v); return np.eye(3) if a < 1e-9 else skel.rot(v / a, math.degrees(a))


def pads(S):
    """Where flesh should touch: for each finger the pads of its three bones, the row of pads across the palm, the ball of the thumb."""
    L = {i: [S.H.length[f"{n}{i}"] * 1e3 for n in ("pp", "mp", "dp")] for i in (2, 3, 4, 5)}; out = {}
    for i in (2, 3, 4, 5):
        a, b, c = L[i]; m = (S.f == i - 1) & (S.up < -.62)
        out[f"p{i}"] = m & (S.s > a * .55) & (S.s < a * .9); out[f"m{i}"] = m & (S.s > a + b * .25) & (S.s < a + b * .75); out[f"d{i}"] = m & (S.s > a + b + c * .3) & (S.s < a + b + c * .75)
    e = S.H.length["pp1"] * 1e3; out["d1"] = (S.f == 0) & (S.up < -.55) & (S.s > e + 6) & (S.s < e + 20); out["palm"] = (S.isf < .4) & (S.v[:, 1] > .078) & (S.v[:, 1] < .102) & (S.up < -.7); return out


def cup(name="R", thumb=-58, tz=-.001, dz=0.0, seed=1, far=75, rim=False, over=None):
    t0 = time.time(); wide = far > 85; H = skel.Hand(); S = Skin(name, H, seed=seed); P = pads(S); print({k: int(v.sum()) for k, v in P.items()})
    base = {k: list(v) for k, v in skel.REST.items()}; base.update(pp2=[30, 5, 0], mp2=[34, 0, 0], dp2=[14, 0, 0], pp3=[32, 0, 0], mp3=[36, 0, 0], dp3=[16, 0, 0], pp4=[34, -3, 0], mp4=[38, 0, 0], dp4=[17, 0, 0], pp5=[34, -9, 0], mp5=[34, 0, 0], dp5=[15, 0, 0], mc1=[-4, 6, 0], pp1=[8, 0, 0], dp1=[10, 0, 0], mc4=[2, 0, 0], mc5=[5, 0, 0])
    y = skel.unit((-.26, .86, .43)); h0 = skel.mat(skel.frame(y, (.80, -.25, -.50)), (.092, -.088, -.050)); sho = np.array([.185, -.03, .575]); spot = [np.array([0, .245, .565]), np.array([0, .355, .5])]
    want = {"d1": (tz, .75), "d2": (-.007 + dz, 1.5), "d3": (-.019 + dz, 1.6), "d4": (-.031 + dz, 1.5), "d5": (-.043, 1.3)}

    if rim:                                                                # fingertips stand a little over the rim, as seen from inside the cup
        want.update(d2=(.010 + dz, 4), d3=(.0105 + dz, 4), d4=(.007 + dz, 4), d5=(-.004 + dz, 3), d1=(.010, 2))

    if over:                                                               # the other hand is there already: its fingers are in the way
        g = json.load(open(FILE))[over]; Lh = skel.Hand(1, .985); o = Skin("L", Lh, 40000); ww = Lh.fingers({k: tuple(v) for k, v in g["pose"].items()}, np.array(g["hand"])); ww.update({b: np.array(g["hand"]) @ Lh.rest()[b] for b in ("fore2", "fore", "upper")}); op, on = o.pose(ww); m = (o.f > 0) & (o.isf > .3); op, on = op[m] * [-1, 1, 1], on[m] * [-1, 1, 1]; tree = cKDTree(op); base = {k: [v[0] - (11 if k[:2] == "pp" and k != "pp1" else 3 if k[:2] == "mp" else 0), v[1], v[2]] for k, v in g["pose"].items()}; h0 = np.array(g["hand"]); h0[:3, 3] += skel.unit(h0[:3, 3] * [1, 1, 0]) * .003      # start as its mirror image, fingers opened so that they clear the others

    def dist(q):
        d = cupshape.outside(q) * 1e3
        if over:
            r, i = tree.query(q, k=4, distance_upper_bound=.03, workers=2); i = np.minimum(i, len(op) - 1); w = 1 / (r + 1e-4); v = ((q[:, None] - op[i]) * on[i]).sum(-1); s_ = (v * w).sum(1) / np.maximum(w.sum(1), 1e-9); s_ = np.where(r[:, 0] < .006, s_, np.where(np.isfinite(r[:, 0]), np.where(s_ < 0, -.010, r[:, 0]), .1)); d = np.minimum(d, s_ * 1e3)
        return d

    def err(x, full=False):
        hand, p = unpack(x, base, h0); w = H.fingers(p, hand); w.update({b: hand @ H.rest()[b] for b in ("fore2", "fore", "upper")}); q, _ = S.pose(w); d = dist(q); e = [np.minimum(d + .7, 0) * .55]; over = np.where(S.f > 0, cupshape.column(q) * 1e3, 9.0); e.append(np.minimum(over, 0) * .35)
        for k, m in P.items():
            v = d[m]; near = np.sort(v)[:max(3, len(v) // 3)].mean(); e.append([(near + .4) * {"p": .35, "m": .7, "d": 1.3}[k[0]] * (.5 if k == "palm" else 1)])
        for k, (z, g) in want.items():
            c = q[P[k]].mean(0); e.append([(c[2] - z) * 1e3 * (.12 if k == 'd1' else .28 if rim else .045)])
        c = q[P["d1"]].mean(0); a = math.atan2(c[1], c[0]); e.append([(a - math.radians(thumb)) * 3.0, max(0, .0585 - math.hypot(c[0], c[1])) * 1e3 * .5]); n = w["dp1"][:3, 2]; e.append([(n[2] - .62) * 3.0])                        # thumb along the rim on our side, its nail towards us
        for k in ("d2", "d3", "d4", "d5"):                                 # each hand keeps to its own half of the cup
            c = q[P[k]].mean(0); a = math.degrees(math.atan2(c[1], c[0])); e.append([max(0, a - far) * .30, max(0, far - (34 if not wide else {"d2": 22, "d3": 10, "d4": 8, "d5": 12}[k]) - a) * (.12 if wide else .03)])
        for c in spot:                                                     # the forearm must be able to get there
            A, turn = H.arm(skel.mat(hand[:3, :3], hand[:3, 3] + c), sho, POLE); f = A["fore"][:3, 1]; loc = hand[:3, :3].T @ f; bend = math.degrees(math.acos(min(1, loc[1]))); e.append([(hand[2, 2] - .12) * 7 * (c is spot[0] and not rim)]); e.append([max(0, bend - 40) * .14, max(0, abs(turn - 85) - 55) * .05])
        tips = [w[f"dp{i}"][:3, 3] + w[f"dp{i}"][:3, 1] * .012 for i in (2, 3, 4, 5)]
        for a, b, m in zip(tips, tips[1:], (16.5, 16, 14.5)):                # fingers lie side by side, not through each other
            e.append([max(0, m - np.linalg.norm(a - b) * 1e3) * .5, max(0, np.linalg.norm(a - b) * 1e3 - m - 5) * .12])
        for a, b, m in (("mp2", "mp3", 18), ("mp3", "mp4", 17.5), ("mp4", "mp5", 16)):
            e.append([max(0, m - np.linalg.norm(w[a][:3, 3] - w[b][:3, 3]) * 1e3) * .5])
        r = x[6:] * 10; e.append(r * .055); lim = [p[j][a] for j, a in J]; e.append([max(0, 4 - v) * .15 for (j, a), v in zip(J, lim) if a == 0 and j[:2] in ("mp", "dp")]); e.append(x[:6] * .12)
        for (j, a), v in zip(J, lim):                                        # no joint past what a hand can do
            lo, hi = {"mc4": (0, 5), "mc5": (0, 11), "mc1": ((-14, 14), (-14, 20), (-12, 14))[a], "pp1": (-4, 34), "dp1": (-8, 55)}.get(j, ((6, 70) if j[:2] == "pp" else (6, 85) if j[:2] == "mp" else (3, 55)) if a == 0 else (base[j][1] - 8, base[j][1] + 8)); e.append([(max(0, lo - v) + max(0, v - hi)) * .5])
        for i in (2, 3, 4, 5):                                               # the last two joints of a finger share a tendon
            e.append([(p[f"dp{i}"][0] - .5 * p[f"mp{i}"][0]) * .05])
        if full:
            return hand, p, d, q, w
        return np.concatenate([np.ravel(v) for v in e])
    x = np.zeros(6 + len(J)); r = least_squares(err, x, method="trf", x_scale=1.0, max_nfev=45); hand, p, d, q, w = err(r.x, True); print(f"cup grip: cost {r.cost:.2f}, {r.nfev} rounds, {time.time() - t0:.0f} s; deepest {d.min():.2f} mm; pads", {k: round(float(np.sort(d[m])[:4].mean()), 1) for k, m in P.items()})
    print("hand at", np.round(hand[:3, 3] * 1e3, 1), "y", np.round(hand[:3, 1], 2), "back", np.round(hand[:3, 2], 2)); print({k: [round(a, 1) for a in v] for k, v in p.items()})
    for c in spot:
        A, turn = H.arm(skel.mat(hand[:3, :3], hand[:3, 3] + c), sho, POLE); print("wrist bend", round(math.degrees(math.acos(min(1, hand[:3, 1] @ A["fore"][:3, 1])))), "turn", round(turn), "elbow", np.round(A["fore"][:3, 3], 2))
    return dict(hand=hand.tolist(), pose={k: [float(a) for a in v] for k, v in p.items()})


def grab():
    """Solved in the mirror: his left hand is worked out as a right one, our right hand lies there as a left one. Our hand: palm down, fingers ahead; his comes from the little finger side, palm on the back of ours."""
    t0 = time.time(); Ho = skel.Hand(); us = Skin("R", Ho, 30000); ours = {k: list(v) for k, v in skel.REST.items()}
    for i, (a, b, c) in {2: (16, 20, 10), 3: (20, 24, 12), 4: (24, 27, 13), 5: (26, 28, 13)}.items():
        ours[f"pp{i}"][0], ours[f"mp{i}"][0], ours[f"dp{i}"][0] = a, b, c; ours[f"pp{i}"][1] *= .7
    ours.update(mc1=[7, -9, -6], pp1=[16, 0, 0], dp1=[14, 0, 0], mc5=[6, 0, 0], mc4=[3, 0, 0]); w = Ho.fingers(ours); w.update({b: Ho.rest()[b] for b in ("fore2", "fore", "upper")}); op, on = us.pose(w); op, on = op * [-1, 1, 1], on * [-1, 1, 1]; tree = cKDTree(op)

    def dist(q):
        d, i = tree.query(q, k=4); w = 1 / (d + 1e-4); v = ((q[:, None] - op[i]) * on[i]).sum(-1); s = (v * w).sum(1) / w.sum(1); return np.where(d[:, 0] < .006, s, np.sign(s) * d[:, 0]) * 1e3
    H = skel.Hand(1.065, 1.12); S = Skin("S", H, 900); P = pads(S); base = {k: list(v) for k, v in skel.REST.items()}; base.update(pp2=[22, 4, 0], mp2=[58, 0, 0], dp2=[30, 0, 0], pp3=[24, 0, 0], mp3=[62, 0, 0], dp3=[32, 0, 0], pp4=[26, -3, 0], mp4=[62, 0, 0], dp4=[32, 0, 0], pp5=[26, -8, 0], mp5=[56, 0, 0], dp5=[28, 0, 0], mc1=[14, 4, 4], pp1=[16, 0, 0], dp1=[24, 0, 0], mc5=[8, 0, 0], mc4=[3, 0, 0]); h0 = skel.mat(skel.frame((1, -.06, -.02), (.02, 0, 1)), (-.086, .070, .041)); aim = dict(d2=(48, 98, -10), d3=(50, 79, -14), d4=(46, 60, -16), d5=(38, 42, -16), d1=(-22, 100, -20))

    def err(x, full=False):
        hand, p = unpack(x, base, h0); w = H.fingers(p, hand); R = H.rest(); w.update({b: hand @ R[b] for b in ("fore2", "fore", "upper")}); q, _ = S.pose(w); d = dist(q); e = [np.minimum(d + .7, 0) * .5, np.minimum(d + 2.2, 0) * 1.6]
        for k, m in P.items():
            v = np.sort(d[m]); e.append([(v[:max(3, len(v) // 3)].mean() + .8) * ({"p": .4, "m": .6, "d": .9}[k[0]] if k != "palm" else .9)])
        for k, c in aim.items():
            e.append((q[P[k]].mean(0) * 1e3 - c) * .045)
        for a, b, m in (("mp2", "mp3", 20), ("mp3", "mp4", 19.5), ("mp4", "mp5", 18), ("dp2", "dp3", 18), ("dp3", "dp4", 18), ("dp4", "dp5", 16.5)):
            g = np.linalg.norm(w[a][:3, 3] - w[b][:3, 3]) * 1e3; e.append([max(0, m - g) * .5, max(0, g - m - 5) * .15])
        e.append(x[6:] * .5); e.append(x[:6] * .15); e.append([(hand[0, 1] - .98) * 9, (hand[2, 2] - .97) * 9])
        for i in (2, 3, 4, 5):
            e.append([(p[f"dp{i}"][0] - .5 * p[f"mp{i}"][0]) * .05])
        lim = [p[j][a] for j, a in J]
        for (j, a), v in zip(J, lim):
            lo, hi = {"mc4": (0, 6), "mc5": (0, 13), "mc1": ((-14, 18), (-14, 24), (-14, 16))[a], "pp1": (-4, 45), "dp1": (-8, 65)}.get(j, ((6, 85) if j[:2] == "pp" else (6, 100) if j[:2] == "mp" else (3, 60)) if a == 0 else (base[j][1] - 8, base[j][1] + 8)); e.append([(max(0, lo - v) + max(0, v - hi)) * .5])
        return (hand, p, d) if full else np.concatenate([np.ravel(v) for v in e])
    r = least_squares(err, np.zeros(6 + len(J)), max_nfev=45); hand, p, d = err(r.x, True); print(f"grab: cost {r.cost:.2f}, {r.nfev} rounds, {time.time() - t0:.0f} s; deepest {d.min():.2f} mm; pads", {k: round(float(np.sort(d[m])[:4].mean()), 1) for k, m in P.items()}); print({k: [round(float(a), 1) for a in v] for k, v in p.items()}, np.round(hand, 3).tolist())
    return dict(hand=skel.mirror(hand).tolist(), pose={k: [float(a) for a in v] for k, v in p.items()}, ours={k: [float(a) for a in v] for k, v in ours.items()})


def rim():
    return cup("R", -56, .010, 0.0, 1, 76, True)


def rim_left():
    return cup("L", -66, .010, -.002, 2, 72, True)


def left():
    """The left hand, solved in the mirror: a little lower, its thumb further round."""
    return cup("L", -58, .001, -.004, 2, 104)


def right():
    """The right hand for our own view, over the left one's fingertips."""
    return cup("R", -48, .001, .000, 1, 104, over="left")


if __name__ == "__main__":
    g = json.load(open(FILE)) if os.path.exists(FILE) else {}; a = sys.argv[1:] or ["cup"]
    for k in a:
        g[k] = globals()[k]()                                              # "right" is what moves.py uses for our right hand; "cup" is the older, narrower one
    import fcntl
    with open(FILE + ".lock", "w") as l:                                   # several may finish at once
        fcntl.flock(l, fcntl.LOCK_EX); old = json.load(open(FILE)) if os.path.exists(FILE) else {}; old.update({k: g[k] for k in a}); json.dump(old, open(FILE + ".new", "w"), indent=1); os.replace(FILE + ".new", FILE)
