"""Sketch: proton, nucleus. Unit = radius of a proton"""
from simple import *
PLACE = "core"; SPP = 24
def packed(n=12):
    rng = np.random.default_rng(2); P = np.r_[[[0, 0, 0]], rng.standard_normal((n - 1, 3)) * 2]
    for i in range(900):
        P -= P * .03; d = P[:, None] - P[None]; l = np.linalg.norm(d, axis=2) + np.eye(n) * 9; f = np.clip(1.86 - l, 0, None)[:, :, None] * d / l[:, :, None]; P += f.sum(1) * .3
    return P - P[0]
def build(st, **kw):
    sky((.02, .02, .025)); sun(3., (-.6, -1, .8), (1, .8, .6)); P = packed()
    a, b, bead, coal = skin("skin", (.9, .45, .25)), mat("skins", (.42, .08, .05)), mat("bead", (1., .45, .16), 3.), None
    for i, p in enumerate(P):
        o = ball(1., p, a if i == 0 else b); s = float(i); st.key(o, "location", lambda t, p=Vector(p), s=s: p + Vector((math.sin(9 * t + s), math.sin(11 * t + 2 * s), math.sin(10 * t + 3 * s))) * .035)
        if i == 0: st.key(o, "scale", lambda t: (1 + .05 * math.sin(7 * t), 1 + .05 * math.sin(8.3 * t + 1), 1 + .05 * math.sin(6.1 * t + 2)))
    for k in range(3):
        o = ball(.24, (0, 0, 0), bead); f = 2 * math.pi * k / 3; st.key(o, "location", lambda t, f=f: Vector((math.cos(4.2 * t + f), .5 * math.sin(3.1 * t + 2 * f), math.sin(4.2 * t + f))) * (.5 + .08 * math.sin(5 * t + 3 * f)))
