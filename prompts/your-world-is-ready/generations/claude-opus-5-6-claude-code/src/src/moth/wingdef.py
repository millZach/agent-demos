"""Shape of the moth's wings in their own flat plane. x: from the root outwards, y: towards the leading edge. Metres. numpy only.
F = forewing, H = hindwing. The right wing; the left one is its mirror image."""
import numpy as np

BOX = {"F": (-.06, 1.86, -.62, .28), "H": (-.06, 1.22, -.74, .38)}      # x0 x1 y0 y1 of the pictures

OUT = {
    "F": dict(costa=[(0, .055), (.12, .095), (.35, .150), (.70, .196), (1.05, .200), (1.38, .150), (1.62, .055), (1.735, -.030)],
              outer=[(1.765, -.085), (1.735, -.150), (1.650, -.230), (1.560, -.335), (1.475, -.450), (1.375, -.575), (1.260, -.690)],
              hind=[(1.150, -.735), (.98, -.715), (.72, -.600), (.45, -.440), (.20, -.240), (.03, -.100)]),
    "H": dict(costa=[(0, .05), (.12, .120), (.30, .215), (.55, .285), (.80, .275), (.98, .195)],
              outer=[(1.095, .075), (1.140, -.080), (1.125, -.240), (1.060, -.400), (.965, -.525), (.885, -.625), (.820, -.680)],
              hind=[(.740, -.675), (.62, -.625), (.45, -.545), (.26, -.400), (.10, -.210), (.02, -.080)]),
}

VEINS = {
    "F": {
        "Sc": [(0, .045), (.20, .105), (.50, .165), (.80, .192), (1.02, .198)],
        "R1": [(0, .030), (.35, .100), (.70, .125), (1.00, .158), (1.30, .165)],
        "R2": [(.66, .120), (.95, .128), (1.30, .118), (1.60, .062)],
        "R4": [(.70, .118), (1.05, .088), (1.42, .030), (1.755, -.070)],
        "R5": [(.72, .100), (1.08, .030), (1.42, -.060), (1.705, -.175)],
        "M1": [(.715, .030), (1.05, -.045), (1.38, -.160), (1.610, -.275)],
        "M2": [(.705, -.050), (1.03, -.130), (1.32, -.250), (1.530, -.375)],
        "Cu": [(0, .012), (.30, -.040), (.52, -.095), (.695, -.135), (.98, -.225), (1.24, -.350), (1.450, -.485)],
        "C1": [(.60, -.115), (.86, -.260), (1.12, -.420), (1.345, -.605)],
        "C2": [(.42, -.068), (.68, -.260), (.98, -.495), (1.215, -.710)],
        "A": [(0, -.015), (.24, -.145), (.60, -.375), (1.03, -.715)],
        "x": [(.725, .098), (.700, .030), (.690, -.050), (.695, -.135)],
    },
    "H": {
        "Sc": [(0, .040), (.18, .130), (.50, .225), (.90, .235)],
        "Rs": [(0, .025), (.25, .092), (.60, .140), (1.045, .115)],
        "M1": [(.34, .085), (.62, .060), (.90, -.005), (1.140, -.085)],
        "M2": [(.40, .010), (.70, -.055), (1.120, -.250)],
        "Cu": [(0, .010), (.20, -.030), (.38, -.075), (.70, -.195), (1.050, -.410)],
        "C1": [(.32, -.060), (.60, -.260), (.950, -.540)],
        "C2": [(.23, -.040), (.46, -.300), (.800, -.680)],
        "A": [(0, -.005), (.16, -.150), (.36, -.400), (.580, -.605)],
        "A2": [(0, -.020), (.10, -.160), (.24, -.370)],
        "x": [(.36, .085), (.385, .010), (.38, -.075)],
    },
}
SQ = .74                                  # the hind part of the forewing is narrower than first drawn
_q = lambda p: [(x, y if y > 0 else y * SQ) for x, y in p]
OUT["F"] = {k: _q(v) for k, v in OUT["F"].items()}
VEINS["F"] = {k: _q(v) for k, v in VEINS["F"].items()}
EYE = {"H": ((.655, -.135), .182)}
SCALE = {"F": .895, "H": .95}            # size in the room: half span 1.63 m
SPOT = {"F": ((.712, -.008), .056)}


def catmull(p, n=24, closed=False):
    p = np.asarray(p, float)
    q = np.vstack([p[-1:], p, p[:2]]) if closed else np.vstack([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed:
        out.append(q[-2:-1])
    return np.vstack(out)


def resample(p, step):
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    n = max(3, int(round(s[-1] / step)) + 1)
    t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, p[:, k]) for k in range(p.shape[1])], 1)


def outline(w):
    o = OUT[w]
    return resample(catmull(o["costa"] + o["outer"] + o["hind"], 24, True), .004)


def outer(w):
    o = OUT[w]
    return resample(catmull(o["costa"][-1:] + o["outer"], 24), .004)


def veins(w, step=.004):
    return {k: resample(catmull(v, 24), step) for k, v in VEINS[w].items()}


def inside(P, poly):
    """even-odd test, P (n,2)"""
    x, y = P[:, 0], P[:, 1]
    c = np.zeros(len(P), bool)
    a, b = poly, np.roll(poly, -1, 0)
    for (x0, y0), (x1, y1) in zip(a, b):
        if y0 == y1:
            continue
        k = (y0 > y) != (y1 > y)
        c ^= k & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return c
