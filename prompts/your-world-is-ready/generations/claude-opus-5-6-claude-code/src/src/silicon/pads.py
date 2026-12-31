"""Where the pads of the die lie and where each gold wire goes. Pure numpy, the same everywhere."""
import numpy as np


def pads(hd):
    """list of (x, y, size, has a wire)"""
    out = []
    for x0, y0, dx, dy, n in ((-.44, hd / 2 - .0195, .88, 0, 37), (-.44, -hd / 2 + .0195, .88, 0, 37), (-.4805, -hd / 2 + .055, 0, hd - .11, 24), (.4805, -hd / 2 + .055, 0, hd - .11, 24)):
        for i in range(n):
            f = i / (n - 1)
            out.append((x0 + dx * f, y0 + dy * f, .0125, True))
            if i < n - 1 and i % 3 != 1:                         # small ones between them, for testing
                g = (i + .5) / (n - 1)
                out.append((x0 + dx * g, y0 + dy * g, .0058, False))
    return out


SIDE, END = .602, .124                                   # where the wires end: left and right, and beyond the upper and lower edge


def wires(hd):
    """list of (pad x, pad y, end x, end y): 122 wires that fan out to the shelf of the case"""
    out = []
    for x, y, s, big in pads(hd):
        if not big:
            continue
        side = abs(abs(x) - .4805) < 1e-6
        if side:
            out.append((x, y, np.sign(x) * SIDE, y * (1 + .42 * (SIDE - .4805) / .1745)))
        else:
            out.append((x, y, x * (1 + .27 * (END + .0195) / .1695), np.sign(y) * (hd / 2 + END)))
    return out


def paths(hd, shelf, raw):
    """every wire as (pad, end, points (40, 3), radius). Neighbours vary together, so each has its own way through the air:
    never less than one wire width of air between two of them, also as the camera sees them (measured, 24.6 to 26.4 s).
    raw = the throws for each wire: (two for the end, thickness -1..1, height -1..1, bow)"""
    from math import comb
    W = wires(hd)
    out = []
    n = len(W)
    row = np.array([(0 if y > 0 else 1) if abs(abs(x) - .4805) > 1e-6 else (2 if x < 0 else 3) for x, y, ex, ey in W])
    ker = np.array([1, 3, 5, 6, 5, 3, 1.0])

    def together(v, i):
        """the throw of a wire, evened out with its neighbours in the row"""
        k = [j for j in range(i - 3, i + 4) if 0 <= j < n and row[j] == row[i]]
        w = np.array([ker[j - i + 3] for j in k])
        return float((np.array([v[j] for j in k]) * w).sum() / np.sqrt((w ** 2).sum()))
    tops, bows = [q[2] for q in raw], [np.clip(q[3], -1.6, 1.6) for q in raw]
    for i, (x, y, ex, ey) in enumerate(W):
        jit, dr, top, bow = raw[i]
        a, e = np.array([x, y]), np.array([ex, ey]) + np.clip(jit, -1.5, 1.5) * .0006
        r = .00155 * (1.005 + .045 * dr)
        pos, many = i - int(np.argmax(row == row[i])), int((row == row[i]).sum())
        calm = min(1.0, .15 + min(pos, many - 1 - pos) / 6)                    # in the corners they fan out and stand closest in the picture
        top = (.054 + .0070 * calm * np.clip(together(tops, i) * 1.2, -1, 1) + .0006 * top * calm) * (.64 if row[i] > 1 else .92)
        L = np.linalg.norm(e - a)
        side = np.array([-(e - a)[1], (e - a)[0]]) / L * calm * (.0022 * np.clip(together(bows, i), -1.3, 1.3) + .0002 * bow)
        ze = shelf + .0016 + r * .5
        u = np.linspace(0, 1, 40)
        # rises straight from the ball, rounds over, falls in a long line
        c = np.array([[0, .004], [0, top * .55], [.05, top * .95], [.20, top * 1.0], [.45, top * .80], [.78, top * .28 + ze * .7], [1.0, ze]])
        pts, w = np.zeros((40, 2)), u[:, None]
        for k in range(len(c)):                                     # a smooth curve pulled by the points
            pts += comb(len(c) - 1, k) * w ** k * (1 - w) ** (len(c) - 1 - k) * c[k]
        pts[:, 1] *= np.interp(u, [0, .3, 1], [1.0, 1.18, 1.0])
        out.append((a, e, np.c_[a + (e - a) * pts[:, :1] + side * np.sin(np.pi * u)[:, None], pts[:, 1]], r, int(row[i])))
    return out
