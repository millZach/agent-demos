"""The wings as pure numpy: outline, veins, relief and colour pattern. No Blender in here. Used by maps.py (paints) and build.py (models).
Millimetres. A right wing lies flat: +x away from the body, +y to the head, +z up (the blue side). (0, 0) is its hinge.
Every point of a wing has a (0 front edge .. 1 back edge) and s (0 hinge .. 1 outer margin). Left wings are the mirror image in shape only: wear and pattern have their own seeds."""
import math
import numpy as np

FORE = dict(
    C=[(0, 1.5), (5, 8), (14, 17), (25, 25.5), (37, 32.5), (48, 36.8), (56, 38.2), (62, 37.2)],
    O=[(62, 37.2), (65.4, 34.2), (66.3, 29.5), (64.6, 22.5), (61.2, 14), (57.6, 5.6), (54.2, -2), (51.6, -6), (48.5, -7.8)],
    I=[(0, -3.5), (8, -6.2), (18, -7.4), (30, -8.2), (40, -8.4), (48.5, -7.8)],
    # name: (start s, start a, end s, end a, how curved). ends with s < 1 run into the front edge
    stems=dict(R=(.0, .20, .52, .185), Cu=(.0, .60, .54, .50)),
    veins=dict(Sc=(0, .10, .66, .004), R1=(.40, .19, .80, .004), R2=(.52, .185, .91, .004), R4=(.60, .175, 1, .045), R5=(.60, .175, 1, .125),
               M1=(.50, .20, 1, .235), M2=(.535, .33, 1, .355), M3=(.53, .47, 1, .485), Cu1=(.42, .515, 1, .615), Cu2=(.27, .55, 1, .755), A1=(0, .90, 1, .915)),
    cross=[(.52, .185), (.505, .23), (.535, .33), (.545, .41), (.54, .50)], ends=[.0, .045, .125, .235, .355, .485, .615, .755, .915, 1.0])
HIND = dict(
    C=[(0, 1), (4, 6), (12, 9.2), (24, 8.0), (36, 2.6), (43.5, -4.2), (47.5, -11)],
    O=[(47.5, -11), (50, -19), (49.4, -28), (45.6, -37.5), (38.5, -46), (30, -52), (21.5, -55.4), (14, -55.6), (8.5, -52)],
    I=[(-2.5, -1.5), (-3.2, -10), (-2.6, -22), (-.5, -34), (3, -44), (8.5, -52)],
    stems=dict(R=(0, .24, .46, .30), Cu=(0, .62, .48, .60)),
    veins=dict(Sc=(0, .10, 1, .03), Rs=(.20, .25, 1, .145), M1=(.36, .28, 1, .275), M2=(.46, .39, 1, .40), M3=(.47, .53, 1, .525), Cu1=(.40, .605, 1, .655), Cu2=(.27, .615, 1, .785),
               A1=(0, .86, 1, .90)),
    cross=[(.46, .30), (.45, .34), (.46, .39), (.475, .47), (.48, .60)], ends=[.0, .03, .145, .275, .40, .525, .655, .785, .90, 1.0])
KIND = {"F": FORE, "H": HIND}
SEED = {"FR": 11, "FL": 23, "HR": 37, "HL": 41}
HINGE = {"F": (2.6, 1.6, 1.8), "H": (2.6, -1.8, .75)}     # of the right wing, from the root, mm


def curve(pts, n=400):
    """Catmull-Rom through the points, evenly spaced."""
    p = np.array(pts, float); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
    for i in range(1, len(q) - 2):
        u = np.linspace(0, 1, 60, endpoint=False)[:, None]; a, b, c, d = q[i - 1:i + 3]
        out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u**2 + (3 * b - a - 3 * c + d) * u**3))
    out = np.vstack(out + [p[-1:]]); l = np.r_[0, np.cumsum(np.hypot(*np.diff(out, axis=0).T))]; g = np.linspace(0, l[-1], n)
    return np.c_[np.interp(g, l, out[:, 0]), np.interp(g, l, out[:, 1])], l[-1]


def step(a, b, x):
    x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


def wob(x, seed, lo=1.0, n=5):
    """Smooth 1-D noise, about -1 to 1."""
    r = np.random.default_rng(seed); x = np.asarray(x, float)
    return sum(np.sin(x * lo * (1 + .73 * k) * r.uniform(.8, 1.25) + r.uniform(0, 6.28)) / (1 + .6 * k) for k in range(n)) / 2.0


def grain(p, seed=0):
    """Smooth 2-D value noise, -1 to 1."""
    p = np.asarray(p, float); i = np.floor(p).astype(np.int64); u = p - i; u = u * u * (3 - 2 * u); out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            h = (i[..., 0] + dx) * 374761393 + (i[..., 1] + dy) * 668265263 + seed * 1274126177; h = (h ^ (h >> 13)) * 1274126177; h = h ^ (h >> 16)
            out = out + (u[..., 0] if dx else 1 - u[..., 0]) * (u[..., 1] if dy else 1 - u[..., 1]) * ((h & 0xFFFFFF) / 0x7FFFFF - 1)
    return out


def fbm(p, seed=0, n=4):
    return sum(grain(np.asarray(p) * 2.03**k, seed + 7 * k) * .5**k for k in range(n)) / 1.6


class Wing:
    def __init__(w, name):
        """name: FR, FL, HR, HL. Shapes are always those of a right wing; the caller mirrors left ones."""
        w.name, w.k, w.seed = name, KIND[name[0]], SEED[name]
        w.C, w.lC = curve(w.k["C"]); w.O, w.lO = curve(w.k["O"]); w.I, w.lI = curve(w.k["I"]); r = np.random.default_rng(w.seed)
        g = np.linspace(0, 1, 400)
        # the margin: drawn in between the veins on the hind wing, worn, with a few real nicks
        ends = np.array(w.k["ends"]); d = np.min(np.abs(g[:, None] - ends), 1); gap = np.interp(g, ends, np.r_[np.diff(ends), np.diff(ends)[-1]])
        cut = (.9 if name[0] == "H" else .35) * np.sin(np.clip(d / np.maximum(gap, .05), 0, .5) * math.pi) * step(0, .06, g) * step(1, .94, g)
        cut += .16 * np.abs(wob(g * 60, w.seed + 1)) + .10 * np.abs(wob(g * 170, w.seed + 2))
        for _ in range(3 if name[0] == "F" else 4):
            c, wd, dp = r.uniform(.12, .93), r.uniform(.006, .014), r.uniform(.7, 2.0); cut += dp * np.clip(1 - np.abs(g - c) / wd, 0, 1) ** .8
        w.cut = cut * step(0, .03, g) * step(1, .97, g)
        w.L = None

    def rim(w, a):
        """The s at which the worn margin really ends (just under 1). The pattern does not know about wear."""
        return 1 - np.interp(a, np.linspace(0, 1, 400), w.cut) / w.reach(a)

    def P(w, a, s):
        """Flat position (mm) of (a, s)."""
        a, s = np.broadcast_arrays(np.asarray(a, float), np.maximum(np.asarray(s, float), 0)); g = np.linspace(0, 1, 400)
        f = lambda c, x: np.stack([np.interp(x, g, c[:, 0]), np.interp(x, g, c[:, 1])], -1)
        A, S = a[..., None], s[..., None]
        return (1 - A) * f(w.C, s) + A * f(w.I, s) + (f(w.O, a) - ((1 - A) * w.O[0] + A * w.O[-1])) * S**1.6

    def reach(w, a):
        """Length (mm) of the line from the hinge to the margin at a."""
        if w.L is None:
            g = np.linspace(0, 1, 60); p = w.P(g[:, None], g[None]); w.L = np.sum(np.linalg.norm(np.diff(p, axis=1), axis=2), 1); w.Lg = g
        return np.interp(a, w.Lg, w.L)

    def vein(w, name, n=90):
        """(a, s) along a vein, and its half thickness (mm)."""
        if name in w.k["stems"]:
            s0, a0, s1, a1 = w.k["stems"][name]; u = np.linspace(0, 1, n); s = s0 + (s1 - s0) * u; a = a0 + (a1 - a0) * u; return a, s, np.interp(s, [0, .5, 1], [.30, .17, .12])
        s0, a0, s1, a1 = w.k["veins"][name]; u = np.linspace(0, 1, n); s = s0 + (s1 - s0) * u
        k = u * u * (3 - 2 * u) if s1 < 1 else 1 - (1 - u) ** 2.1
        a = a0 + (a1 - a0) * k + .006 * wob(u * 5, w.seed + len(name) * 5 + ord(name[-1])) * np.sin(u * math.pi); return a, s, np.interp(s, [0, .5, 1], [.24, .15, .085])

    def names(w):
        return list(w.k["stems"]) + list(w.k["veins"])

    def lift(w, a, s):
        """Height (mm) of the membrane: a shallow arch from front to back, soft pleats between the veins, and the hind wing's gutter round the abdomen is in place()."""
        a, s = np.broadcast_arrays(np.asarray(a, float), np.asarray(s, float)); e = np.array(w.k["ends"]); i = np.clip(np.searchsorted(e, a, side="right") - 1, 0, len(e) - 2)
        u = (a - e[i]) / (e[i + 1] - e[i]); pl = np.sin(np.clip(u, 0, 1) * math.pi) * np.where(i % 2, 1, -1) * .34 * step(.06, .6, s) * (e[i + 1] - e[i]) / .12
        arch = 2.1 * np.sin(np.clip(a, 0, 1) * math.pi) ** .8 * step(0, .5, s) * (1 - .55 * s)
        curl = -1.3 * step(.80, 1, s) ** 2 * (1 + .55 * wob(a * 9, w.seed + 5)); edge = -.9 * step(.10, 0, a) * step(.1, .5, s)
        if w.name[0] == "H":                                             # its front runs under the fore wing
            edge = edge - 1.2 * step(.42, .05, a) * step(.05, .4, s)
        return arch + pl + curl + edge + .16 * wob(a * 23 + s * 6, w.seed + 8) * s

    def place(w, a, s, dz=0.0):
        """(a, s) to a 3-D point (mm) of the flat, resting wing. dz: extra height, along the surface's up."""
        p = w.P(a, s); z = w.lift(a, s); x, y = p[..., 0].copy(), p[..., 1]; nx = np.zeros_like(x); nz = np.ones_like(x)
        if w.name[0] == "H":                                             # the inner edge rolls down round the abdomen
            r, x0 = 4.6, 5.2; th = np.clip((x0 - x) / r, 0, 1.9) * step(.04, .22, s); m = th > 0; z = np.where(m, z * np.cos(th) - r * (1 - np.cos(th)), z); nx = np.where(m, -np.sin(th), 0); nz = np.where(m, np.cos(th), 1)
            x = np.where(m, x0 - r * np.sin(th) + (x - (x0 - r * th)), x)
        return np.stack([x + nx * dz, y, z + nz * dz], -1)

    # ------------------------------------------------------------------ colour, at any (a, s); mm measured inwards from the margin
    def field(w, a, s):
        q = (1 - s) * w.reach(a); p = w.P(a, s); e = np.array(w.k["ends"]); i = np.clip(np.searchsorted(e, a, side="right") - 1, 0, len(e) - 2); u = np.clip((a - e[i]) / (e[i + 1] - e[i]), 0, 1)
        width = (e[i + 1] - e[i]) * w.lO * np.clip(s, .05, 1); return q, p, i, u, width

    def veil(w, a, s):
        """Distance (mm) to the nearest vein."""
        if not hasattr(w, "tree"):
            from scipy.spatial import cKDTree
            w.tree = cKDTree(np.vstack([w.P(*w.vein(n, 260)[:2]) for n in w.names()] + [w.P([c[1] for c in w.k["cross"]], [c[0] for c in w.k["cross"]])]))
        return w.tree.query(w.P(a, s).reshape(-1, 2), workers=1)[0].reshape(np.shape(a))

    def upper(w, a, s):
        """The blue side: (rgb of the pigment, linear; how much structural blue 0-1)."""
        q, p, i, u, width = w.field(a, s); n1 = fbm(p / 3.2, w.seed); n2 = fbm(p / .9, w.seed + 3); near = w.veil(a, s); F = w.name[0] == "F"
        scal = np.sin(u * math.pi)                                       # the border's inner edge bows out in every cell
        if F:
            wide = np.interp(a, [0, .08, .2, .36, .5, .62, .76, .9, 1], [25, 23.5, 19, 14.5, 11.5, 9.6, 8.6, 7.6, 6.5]); blue = step(-.35, .75, q - wide + 1.5 * scal - .6 + 1.3 * n1 + .5 * n2)
            front = np.interp(s, [0, .3, .6, .8], [2.2, 2.6, 4.2, 9]); dc = a * w.lO * .5 * np.clip(s, .1, 1) * 1.55; blue = blue * step(-.4, .8, dc - front + .8 * n1 + .4 * n2)
            blue = blue * step(3, 10, s * w.reach(a) + 2.5 * n1) * step(.4, 2.6, (1 - a) * 60 * np.clip(s, .05, 1) + n1)
        else:
            wide = np.interp(a, [0, .1, .25, .5, .7, .85, 1], [17, 12.5, 9.2, 7.6, 7.2, 8, 9]); blue = step(-.35, .75, q - wide + 1.2 * scal - .5 + 1.2 * n1 + .5 * n2)
            blue = blue * step(4, 13, s * w.reach(a) + 3 * n1) * step(1.5, 6.5, p[..., 0] + 1.2 * n1) * step(.02, .10, a + .012 * n1)
        blue = blue * (1 - .72 * step(.34, .10, near) * step(.5, 1, 1 - blue * .35))
        blue = blue * (1 - .55 * step(.5, .12, near) * step(16, 7, q))
        rgb = np.ones(a.shape + (3,)) * np.array([.0085, .0072, .0070]); rgb += np.array([.020, .013, .008]) * (.5 + .5 * n1)[..., None] * step(12, 0, q)[..., None]   # sooty black, browner at the rim
        r = np.random.default_rng(w.seed + 50); dots = np.zeros(a.shape); warm = np.zeros(a.shape); e = np.array(w.k["ends"])
        def spot(ac, qc, rx, ry):                                        # an irregular oval, long way along the ray
            c = w.P(ac, 1 - qc / w.reach(ac)); v = w.P(ac, 1 - qc / w.reach(ac) + .02) - c; v = v / np.linalg.norm(v); dx = p - c; return np.hypot((dx[..., 0] * v[1] - dx[..., 1] * v[0]) / rx, (dx @ v) / ry) + .30 * n2 / max(rx, .5) * .6 + .16 * n1
        rows = [(5.0, .66, 1), (10.4, .50, 0)] if F else [(3.9, .50, 1)]
        for k, (qq, rad, _) in enumerate(rows):
            for c in range(9):
                if (F and k == 1 and c > 4) or (F and c == 0):
                    continue
                R = rad * r.uniform(.75, 1.25) * (.6 if c == 8 else 1); ac = e[c] + (e[c + 1] - e[c]) * (.5 + r.uniform(-.07, .07)); one = step(1.18, .86, spot(ac, qq + r.uniform(-.5, .5) + (1.2 if F and c < 3 else 0), R * r.uniform(.9, 1.25), R * r.uniform(1.0, 1.5)))
                dots = np.maximum(dots, one); warm = np.maximum(warm, one * (not F and c in (6, 7, 8)))
        if F:                                                            # two pale strokes near the tip
            for ac, qc, rx, ry in ((.085, 17.5, .62, 1.9), (.185, 15.6, .45, 1.1)):
                dots = np.maximum(dots, step(1.15, .85, spot(ac, qc, rx, ry)) * .92)
        white = np.array([.80, .79, .74]) * (1 - warm[..., None]) + np.array([.62, .30, .22]) * warm[..., None]; rgb = rgb * (1 - dots[..., None]) + white * dots[..., None]
        return rgb, blue * (1 - dots), dots

    def under(w, a, s):
        """The brown side, linear rgb."""
        q, p, i, u, width = w.field(a, s); n1 = fbm(p / 4.5, w.seed + 60); n2 = fbm(p / 1.1, w.seed + 63); near = w.veil(a, s); F = w.name[0] == "F"; mix = lambda x, y, k: x + (np.asarray(y) - x) * np.clip(k, 0, 1)[..., None]
        e = np.array(w.k["ends"]); umber, coffee, tan, buff, ash = [np.array(c) for c in ((.052, .026, .013), (.118, .062, .030), (.235, .140, .070), (.52, .40, .235), (.30, .245, .185))]
        scal = np.sin(u * math.pi); Q = q + 1.0 * scal + 1.1 * n1; rgb = np.ones(a.shape + (3,)) * coffee; rgb = mix(rgb, umber, .55 + .5 * n1); L = w.reach(a)
        wave = 1.5 * np.sin(a * 31 + w.seed) + .8 * np.sin(a * 67 + s * 9) + 1.3 * n1 + .35 * n2
        band = np.sin((q + .8 * scal + wave) * 3.3); rgb = mix(rgb, tan, .40 * step(.15, .9, band) * step(17, 23, Q) * (.6 + .4 * n1)); rgb = mix(rgb, umber * .7, .45 * step(-.35, -.95, band) * step(17, 23, Q))        # fine ripples all the way in
        for c, wd, col, k in ((22.6, .30, buff, .75), (24.2, .22, tan, .8), (27.6, 1.15, ash, .50), (29.6, .24, buff, .60), (35.6, .62, tan * 1.1, .62), (37.2, .22, buff, .55), (43.5, .30, buff, .50), (49.5, .5, tan, .5)):   # wavy bands across the middle
            d = np.abs(q + .9 * scal - c - 1.9 * np.sin(a * (17 if F else 14) + .13 * c) - wave * .45); W_ = wd * (1 + .5 * n1); rgb = mix(rgb, umber * .55, .6 * step(.50, .12, np.abs(d - W_ - .42) + .1 * n2)); rgb = mix(rgb, col, k * step(W_ + .22, W_ - .14, d + .12 * n2))
        rgb = mix(rgb, umber * .8, .5 * step(20, 15, Q) * step(5.5, 8, Q))
        for c, wd, col, k in ((1.15, .34, buff, .8), (2.35, .42, np.array([.40, .19, .075]), .9), (3.75, .30, buff, .75), (.35, .4, umber * .6, .8)):                       # lines along the rim
            d = np.abs(q + .55 * scal * (1 if c > 1 else 0) - c + .22 * n2); rgb = mix(rgb, col, k * step(wd + .15, wd - .15, d))
        r = np.random.default_rng(w.seed + 70)
        eyes = ((2, 11.0, 2.5), (3, 11.6, 3.1), (4, 12.4, 1.5), (5, 11.6, 3.5), (6, 11.2, 1.7)) if F else ((1, 12.0, 4.6), (2, 12.2, 2.0), (3, 11.8, 1.6), (4, 12.4, 3.2), (5, 12.2, 4.1), (6, 11.4, 3.0))
        for c, qc, R in eyes:
            R = R * r.uniform(.94, 1.07); qc += r.uniform(-.3, .3); ac = e[c] + (e[c + 1] - e[c]) * (.5 + r.uniform(-.04, .04)); o = w.P(ac, 1 - qc / w.reach(ac)); v = w.P(ac, 1.02 - qc / w.reach(ac)) - o; v = v / np.linalg.norm(v)
            D = p - o; dx, dy = D[..., 0] * v[1] - D[..., 1] * v[0], D @ v; t = (np.hypot(dx, dy * r.uniform(.86, .97)) + .10 * n2 + .13 * n1) / R
            rgb = mix(rgb, buff * .8, .75 * step(1.36, 1.27, t)); rgb = mix(rgb, umber * .32, step(1.25, 1.15, t)); rgb = mix(rgb, np.array([.60, .335, .075]), step(1.00, .92, t)); rgb = mix(rgb, np.array([.30, .105, .030]), .75 * step(.76, .70, t))
            rgb = mix(rgb, np.array([.0045, .0040, .0045]), step(.70, .62, t)); rgb = mix(rgb, np.array([.075, .12, .23]), .8 * step(.36, .22, np.hypot(dx + .16 * R, dy * .8 + .10 * R) / R + .13 * n2) * step(-.1, .5, n2 + .2)); rgb = mix(rgb, np.array([.88, .88, .84]), step(.15, .09, np.hypot(dx - .05 * R, dy * .8 - .10 * R) / R))
        rgb = mix(rgb, umber * .9, .8 * step(.30, .10, near)); rgb = mix(rgb, tan, .35 * step(.55, .35, near) * step(.30, .42, near)); rgb = mix(rgb, umber, .7 * step(9, 1, s * L)); return np.clip(rgb * (1 + .16 * n2 + .12 * n1)[..., None], .002, .92)

    def fringe(w, n):
        """Hair scales along the margin: root a, white (1) or dark (0), length mm."""
        r = np.random.default_rng(w.seed + 90); a = np.sort(r.uniform(.004, .996, n)); e = np.array(w.k["ends"]); i = np.clip(np.searchsorted(e, a, side="right") - 1, 0, len(e) - 2); u = (a - e[i]) / (e[i + 1] - e[i])
        white = ((np.abs(u - .5) + r.normal(0, .05, n)) < .17) & (r.uniform(0, 1, n) < .8); worn = step(-.75, .05, wob(a * 19, w.seed + 91) + .30 * wob(a * 70, w.seed + 92) + .30); return a, white, r.uniform(.42, .80, n) * (.35 + .65 * worn)
