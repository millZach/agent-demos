"""The shape of the one closed bud: a plump lotus. No Blender in here, only numpy.
All petals lie on ONE common bud shape. In a ring, each petal's one edge is a little outside its neighbour and the other a little inside, so they wrap round in a spiral and can never cut through each other; every inner ring lies a step further in.
Lengths in metres of the scene. The bud stands on z = 0, points to +z, and one petal of the outer ring faces +x (that is towards us)."""
import math
import numpy as np

L, RMAX = 6.3, 2.05
# how far round the middle, along the bud
PROFILE = np.array([(0, .60), (.05, .92), (.12, 1.32), (.22, 1.76), (.34, 2.02), (.46, 2.05), (.58, 1.88), (.70, 1.54), (.81, 1.10), (.90, .68), (.96, .34), (1.0, .05)])
# petals in the ring, how high they reach, half width at the middle in degrees, turn, how much it takes part in the opening
RINGS = [(5, .90, 55, 0.0, 1.0), (5, .97, 54, 36, .62), (4, 1.0, 58, 14, .36), (3, 1.0, 70, 50, .18)]
STEP, SPIRAL = .070, .026


def radius(v):
    v = np.clip(v, 0, 1); x, y = PROFILE.T; m = np.gradient(y, x); i = np.clip(np.searchsorted(x, v, side="right") - 1, 0, len(x) - 2); h = x[i + 1] - x[i]; s = (v - x[i]) / h
    return np.maximum((2 * s**3 - 3 * s**2 + 1) * y[i] + (s**3 - 2 * s**2 + s) * h * m[i] + (3 * s**2 - 2 * s**3) * y[i + 1] + (s**3 - s**2) * h * m[i + 1], .03)


def on(th, v, off, op, share):
    """A point of the common shape at angle th (radians) and height v, off further out, opened by op (0 closed, 1 as far as we see it)."""
    r = radius(v) * (1 + .012 * np.sin(3 * th + 2 * v) + .008 * np.sin(5 * th - 7 * v)); squeeze = np.clip(r / RMAX, .10, 1) ** .45; o = op * share; r = r + off * squeeze + o * L * (.02 * v + .62 * v ** 2.4); z = L * (v - o * .16 * v ** 2.6) ; tw = th + .16 * v * v
    return np.stack([r * np.cos(tw), r * np.sin(tw), z], -1)


def petal(ring, i, op=0.0, nu=33, nv=61):
    """Points (nv x nu), u across -1..1, q along 0..1."""
    n, top, half, turn, share = RINGS[ring]; q = np.linspace(0, 1, nv); u = np.linspace(-1, 1, nu); u = np.sign(u) * (1 - (1 - np.abs(u)) ** 1.25); Q, U = np.meshgrid(q, u, indexing="ij"); s = np.clip(Q / .45, 0, 1); w = math.radians(half) * (.62 + .38 * s * s * (3 - 2 * s)) * np.clip(1 - Q ** 3.6, 0, 1) ** .60 + .002
    a = 2 * math.pi * i / n + math.radians(turn); th = a + U * w; v = Q * top; soft = 1 - Q ** 6
    # where in the ring's spiral: always the same slope against the angle, so two neighbours keep their distance; the free outer edge and the tip curl out a little
    off = -STEP * ring * RMAX * .9 + SPIRAL * RMAX * (th - a) / (2 * math.pi / n) * 1.6 + (1.0, .15, 0.0, 0.0)[ring] * (.055 * np.clip((U - .72) / .28, 0, 1) ** 2 * soft + .05 * np.clip((Q - .80) / .20, 0, 1) ** 2) + (.010 * np.cos(U * 15 + i) * (1 - .6 * np.abs(U)) + .010 * np.sin(Q * 17 + 2 * i + 2 * U) * np.abs(U) ** 3) * np.clip(Q * 3, 0, 1) * soft
    return on(th, v, off, op, share), U, Q


def sepal(i, op=0.0, n=6, nu=19, nv=33):
    """Green sepals: the same shape again, one step outside, short and pointed. They grow out of the calyx."""
    q = np.linspace(0, 1, nv); u = np.linspace(-1, 1, nu); Q, U = np.meshgrid(q, u, indexing="ij"); w = math.radians(36) * np.sqrt(np.clip(1 - Q ** 2.6, 0, 1)) * (1 - .30 * Q) + .003; th = 2 * math.pi * (i + .5) / n + U * w; v = -.012 + Q * (.30 + .07 * (i * 5 % 3) / 2); off = .085 + .040 * U + .10 * Q ** 4; return on(th, np.maximum(v, 0), off, op, 1.0) + np.stack([0 * v, 0 * v, np.minimum(v, 0) * L], -1), U, Q


def calyx(r_stalk, nz=36, nt=48):
    """The round cup between stalk and petals: starts as the stalk (radius r_stalk at z = -1.5) and ends under the sepals."""
    z = np.linspace(-1.5, .34, nz); s = np.clip((z + 1.5) / 1.35, 0, 1); s = s * s * (3 - 2 * s); r = np.where(z < 0, r_stalk + (radius(np.array([0.0]))[0] + .13 - r_stalk) * s, radius(np.clip(z, 0, None) / L) + .13 - .16 * np.clip(z / .34, 0, 1) ** 2); t = np.linspace(0, 2 * math.pi, nt, endpoint=False)
    return np.stack([np.outer(r, np.cos(t)), np.outer(r, np.sin(t)), np.repeat(z[:, None], nt, 1)], -1)


if __name__ == "__main__":      # do any petals cross? every petal's distance outwards from the axis against every other's, at the same angle and height, only where there is real skin of both
    from scipy.interpolate import griddata
    for op in (0.0, .5, 1.0):
        P = [(r, i, *petal(r, i, op)[:2]) for r in range(4) for i in range(RINGS[r][0])]; T, Z = np.meshgrid(np.linspace(-math.pi, math.pi, 241), np.linspace(.03 * L, .97 * L, 110)); D = []
        for r, i, p, U in P:
            c = 2 * math.pi * i / RINGS[r][0] + math.radians(RINGS[r][3]); th = np.arctan2(p[..., 1] * math.cos(c) - p[..., 0] * math.sin(c), p[..., 0] * math.cos(c) + p[..., 1] * math.sin(c)); Tc = (T - c + math.pi) % (2 * math.pi) - math.pi; q = (th.ravel(), p[..., 2].ravel()); d = griddata(q, np.hypot(p[..., 0], p[..., 1]).ravel(), (Tc, Z)); e = griddata(q, np.abs(U).ravel(), (Tc, Z)); D.append(np.where(e < .97, d, np.nan))
        bad, near = 0, 9
        for a in range(len(P)):
            for b in range(a):
                d = D[a] - D[b]; d = d[np.isfinite(d)]
                if len(d) < 25: continue
                wrong = (d * np.sign(np.median(d)) < 0).mean(); near = min(near, np.percentile(np.abs(d), 1))
                if wrong > .002: bad += 1; print("  crossing", P[b][:2], P[a][:2], f"{wrong:.1%} of {len(d)}")
        print(f"open {op}: {bad} pairs of petals cross; nearest two skins {near * 100:.1f} cm")
