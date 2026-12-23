"""The hero's own tall sail. A curled strip hangs from its bitten edge; the hero grips the strip, draws the curls straight, the whole plant leans over to it, the strip gives,
the plant swings back, the strip falls and hangs in curls from its lips, half of it is drawn into the mouth.

    python giant/leaf.py            (farm, system Python, again after every new movement of the hero)      -> giant/cache/leaf.npz
In the film giant/api.py uses the class Leaf below: plain numpy, every point a pure function of its own time."""
import math, os, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent
for q in (str(ROOT), str(ROOT / "src"), str(ROOT / "take")):
    if q not in sys.path: sys.path.append(q)
from giant import cast_new as cast
FILE = HERE / "cache" / "leaf.npz"
_c = HERE / "cache" / os.environ.get("SL_CALM", "calm")
if (_c / "hero.npz").exists() and not os.environ.get("SL_OLD"): FILE = _c / "leaf.npz"          # the calmer movement (giant/calm.py) has its own strip
HOOK, TORN = cast.HERO["hook"], cast.HERO["torn"]
GRIP = 8.16                     # metres above the clay where the lips close
RISE, LONG, WIDE, TURNS = 1.42, 2.02, .20, 2.5             # the strip: from the lips up to where it is still fast, its true length, its width, how often it curls
REST = .70                      # length of the hanging curls / true length
FPS, T0, T1 = 60, -17.0, 28.0; N = 26
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def turned(P, a): c, s = math.cos(a), math.sin(a); P = np.asarray(P, float); return np.stack([c * P[..., 0] - s * P[..., 1], s * P[..., 0] + c * P[..., 1], P[..., 2]], -1)

class Leaf:
    """mv: the hero's baked movement (giant/api.py, Moves)."""
    def __init__(s, mv, head, lip, fore, light=False, file=None):
        z = file or np.load(FILE); k = "light_" if light else ""; s.mv, s.head, s.lip, s.fore = mv, head, np.asarray(lip, np.float32), np.asarray(fore, np.float32); s.z = z; s.leaf = {q: z[f"{k}leaf_{q}"] for q in ("v", "t", "uv", "mat", "up", "side", "vein", "whole")}; s.strip = {q: z[f"strip_{q}"] for q in ("v", "t", "uv", "mat", "up", "side", "vein", "whole")}
        x, y = cast.LEAF["at"]; s.foot = np.array([x, y, float(cast.ground(x, y)) - .03]); s.a = float(z["turn"]); s.P0 = turned(s.leaf["v"], s.a); h = math.radians(float(mv.place[0, 3])); s.to = np.array([-math.sin(h), -math.cos(h), 0.0]); s.across = np.array([math.cos(h), -math.sin(h), 0.0]); s.axis = z["axis"].astype(np.float32) if "axis" in z else None
    # ------------------------------------------------------------ the plant
    def bend(s, P, te, bare=False):
        """P: points relative to the foot of the plant, standing. Where they are in the world at their own times te."""
        te = np.broadcast_to(np.asarray(te, float), (len(P),)); i, f = s.mv.when(te); p = -np.asarray(s.mv.drive("pull_y", i, f), float); z = P[:, 2]; u = z / GRIP; up = np.maximum(u - 1, 0); lo = np.clip(u, 0, 1); k = lo * lo * (3 - lo) / 2 + 1.5 * up - .55 * up * up; sl = (3 * lo - 1.5 * lo * lo - 1.1 * up) / GRIP
        r = np.maximum(te - TORN, 0); top = ss(7.7, 8.7, z); tw = top * (np.radians(8.5) * np.exp(-r / 1.7) * np.sin(2 * np.pi * .85 * r) * ss(0, .25, r) + np.radians(5) * ss(HOOK, TORN - .1, te) * np.exp(-r / .35) + np.radians(1.3) * np.sin(.83 * te + .4) + np.radians(.8) * np.sin(1.9 * te + 1.0))
        w = (np.maximum(z, 0) / 12.0) ** 2; wx, wy = w * (.045 * np.sin(.71 * te + .3) + .022 * np.sin(1.63 * te)), w * (.030 * np.sin(.93 * te + 1.9) + .015 * np.sin(2.1 * te + .7)); d = p * k; a = P @ s.to; Q = P + s.to * d[:, None]; Q[:, 0] += wx - tw * P[:, 1]; Q[:, 1] += wy + tw * P[:, 0]; Q[:, 2] += -a * p * sl - .4 * np.abs(d * p * sl)
        return Q + s.foot
    # ------------------------------------------------------------ the strip
    def lips(s, te):
        """Where the lips hold, and the direction of the muzzle."""
        te = np.maximum(np.atleast_1d(np.asarray(te, float)), HOOK); i, f = s.mv.when(te); one = np.ones((len(te), 1), np.float32); W = np.full((len(te), 1), s.head); a = s.mv.skin(i, f, np.repeat(s.lip[None], len(te), 0), W, one).astype(float); b = s.mv.skin(i, f, np.repeat((s.lip + s.fore)[None], len(te), 0), W, one).astype(float); return a, unit(b - a)
    def hinge(s, te): te = np.atleast_1d(np.asarray(te, float)); return s.bend(np.repeat(s.fast[None], len(te), 0), te)
    def left(s, te): i, f = s.mv.when(np.maximum(np.asarray(te, float), 0.0)); return LONG * np.clip(np.asarray(s.mv.drive("strip", i, f), float), .02, 1)
    def nodes(s, te):
        """The middle line of the curls at own times te (N,): from the lips (0) to the free end."""
        x = np.clip((np.asarray(te, float) - T0) * FPS, 0, len(s.axis) - 1.001); i = x.astype(int); f = (x - i)[:, None]; k = np.arange(N); return s.axis[i, k] * (1 - f) + s.axis[i + 1, k] * f
    def ribbon(s, te):
        """Points of the strip; te: own times of the N nodes."""
        te = np.broadcast_to(np.asarray(te, float), (N,)); C = s.nodes(te).astype(float); L = float(np.interp(0, [0], [s.left(te[:1])[0]])); A = float(np.linalg.norm(np.diff(C, axis=0), axis=1).sum()); T = unit(np.gradient(C, axis=0)); _, fo = s.lips(te[:1]); fo = fo[0]; e = fo - (fo @ T[0]) * T[0]; e = s.across if np.linalg.norm(e) < 1e-3 else e / np.linalg.norm(e); E1 = np.zeros_like(C); E1[0] = e
        for k in range(1, N): e = E1[k - 1] - (E1[k - 1] @ T[k]) * T[k]; E1[k] = e / max(np.linalg.norm(e), 1e-9)
        E2 = np.cross(T, E1); v = s.strip["v"]; s1 = v[:, 2] - (LONG - L); inside = np.minimum(s1, 0); s1 = np.maximum(s1, 0); q = np.clip(s1 / L, 0, 1) * (N - 1.0001); i = q.astype(int); f = q - i; j0, j2, j3 = np.maximum(i - 1, 0), i + 1, np.minimum(i + 2, N - 1); f_ = f[:, None]
        P = .5 * (2 * C[i] + (C[j2] - C[j0]) * f_ + (2 * C[j0] - 5 * C[i] + 4 * C[j2] - C[j3]) * f_ ** 2 + (3 * C[i] - C[j0] - 3 * C[j2] + C[j3]) * f_ ** 3); mix = lambda X: unit(X[i] * (1 - f_) + X[j2] * f_)
        t0, e1, e2 = mix(T), mix(E1), mix(E2); one = LONG / TURNS; ratio = min(A / L, 1.0); r = one * math.sqrt(max(1 - ratio * ratio, 0)) / (2 * math.pi); fast = 1 - float(ss(TORN, TORN + .12, te.mean())); own = ss(0, .22, s1) * (1 - fast * ss(.25, 0, L - s1)); th = .35 + 2 * math.pi * s1 / one; n = np.cos(th)[:, None] * e1 + np.sin(th)[:, None] * e2; g = -np.sin(th)[:, None] * e1 + np.cos(th)[:, None] * e2
        t = unit(t0 * ratio + g * (r * own * 2 * math.pi / one)[:, None]); n = unit(n - (n * t).sum(1, keepdims=True) * t); w = np.cross(n, t); x = v[:, 0] * (1 - .45 * ss(.10, 0, s1)); return P + n * (r * own + v[:, 1] - 2.2 * x * x * ss(0, .15, s1))[:, None] + w * x[:, None] + fo * (np.maximum(inside, -.12) * 1.0)[:, None]
    # ------------------------------------------------------------ for the film
    def seen(s, T):
        """Points of plant and strip, each at its own time. T: what giant/api.py's moments() gives."""
        if T.way is None: return s.bend(s.P0, T.cage).astype(np.float32), s.ribbon(T.cage).astype(np.float32)
        P = np.concatenate([s.P0, s.fast[None]]); te = T.at(P + s.foot); m = P[:, 2] > .4                    # the last point is the one from which the strip hangs
        for k in range(9): te[m] += (T.at(s.bend(P[m], te[m])) - te[m]) * (1.0 if k < 2 else .8)
        q = T.lips + (te[-1] - T.lips) * np.linspace(0, 1, N) * (1 - float(ss(TORN, TORN + 1.1, T.lips))); te = te[:-1]          # the strip keeps the time of the lips that hold it, its upper end that of the plant until it is torn off
        return s.bend(s.P0, te).astype(np.float32), s.ribbon(q).astype(np.float32)
    @property
    def fast(s):
        """The point of the standing plant from which the strip hangs, relative to the foot: straight above the place where the lips take it, at the bitten edge."""
        return s.z["fast"]

# ================================================================ made on the farm
def grow():
    """The plant and the flat strip."""
    sys.path.insert(0, str(ROOT)); from plants import sail as Q, geo
    p = Q.Q(seed=21, side=1.5, stalk=8.42, eaten=(0, -.02, .80, .12), strips=5, bites=((1, .40, .11), (1, .63, .06)), tears=((1, .84, .52, .62, -.24, .035),), dead=()); out = {}
    for k, q in (("", Q.NEAR), ("light_", Q.HALF)): m = Q.sail(p, 1.0, q); out.update({f"{k}leaf_{a}": x for a, x in dict(v=m.v.astype("f4"), t=m.t.astype("i4"), uv=m.uv.astype("f4"), mat=m.mat.astype("i2"), **{n: m.a[n].astype("f4") for n in ("up", "side", "vein", "whole")}).items()}); print(f"{k or 'full '}leaf: {len(m.v)} points, {len(m.t)} triangles, {m.v.min(0).round(2)} to {m.v.max(0).round(2)}")
    nv, nu = 150, 17; y, x = np.meshgrid(np.linspace(0, LONG, nv), np.linspace(-.62, .62, nu), indexing="ij"); x = x * WIDE; u = y / LONG; a = x / WIDE
    side = lambda k: .5 * WIDE * np.interp(u, [0, .06, .3, .62, .86, 1.0], [.80, .95, 1.0, .90, .62, .22]) * (1 + .13 * geo.n1(u * 6 + 3 * k, 31 + k, 2) + .07 * geo.n1(u * 31, 41 + k, 2)); cut = np.minimum(side(0) - x, side(1) + x); cut = np.minimum(cut, LONG - y - .02 - .16 * np.abs(geo.n1(a * 9.0, 77, 2)) - .05 * np.abs(geo.n1(a * 31.0, 78))); ribs = [-.30, .02, .33]; vein = np.max([np.exp(-((a - r) / .035) ** 2) for r in ribs], 0); puff = .010 * np.min([np.minimum(np.abs(a - r) / .16, 1) for r in ribs], 0)
    P = np.stack([x, -puff + .004 * geo.n1(u * 14 + a * 3, 5, 2), y], -1); m = geo.sheet(P, .0075 - .003 * np.abs(a), cut, dict(up=.30 + .35 * u, side=.32 + .5 * (a + .5) * .6, vein=vein, whole=np.clip(cut / .05, 0, 1)), mats=(0, 1, 2), back=.010 * vein + .0006, uv=(.62 + .10 * a, .3 + .45 * u), ref=np.stack([x, 0 * x, y], -1)); out.update({f"strip_{a_}": q for a_, q in dict(v=m.v.astype("f4"), t=m.t.astype("i4"), uv=m.uv.astype("f4"), mat=m.mat.astype("i2"), **{n: m.a[n].astype("f4") for n in ("up", "side", "vein", "whole")}).items()}); print(f"strip: {len(m.v)} points"); return out
def fall(s):
    """The strip as a chain: held at its upper end and in the lips until it gives, then only in the lips. It is broad and light: the air lets it sink at 3.3 m/s, no faster."""
    import numba as nb
    te = np.arange(T0, T1 + 1e-9, 1 / FPS); G, fo = s.lips(te); H = s.hinge(te); wait = te < HOOK; sway = np.stack([.035 * np.sin(.9 * te) + .02 * np.sin(2.3 * te + 1), .03 * np.sin(1.1 * te + 2), 0 * te], 1) * ss(HOOK, HOOK - 1.4, te)[:, None]; H0 = s.hinge(np.array([HOOK]))[0]; G = np.where(wait[:, None], G[np.argmax(~wait)] + (H - H0) + sway, G)
    u = np.linspace(0, 1, N)[None, :, None]; A = G[:, None] * (1 - u) + H[:, None] * u; gap = np.linalg.norm(H - G, axis=1); k0 = int(np.searchsorted(te, TORN)); print(f"lips to the hold: {gap[~wait][0]:.2f} m when they close, {gap[k0]:.2f} m when it gives, true length {LONG}"); sub = 16; dt = 1 / FPS / sub; r = te - TORN; ratio = np.where(r > 0, REST + (min(gap[k0] / LONG, 1) - REST) * np.exp(-np.maximum(r, 0) / .45) * np.cos(2 * np.pi * .9 * np.maximum(r, 0)), 1); long = s.left(te) * ratio
    @nb.njit
    def run(P, V, G, B, long, k0, n, sub, dt, out):
        g = 9.81; vt = 3.3; wind = np.zeros(3)
        for k in range(k0, len(G) - 1):
            for q in range(sub):
                f = (q + 1) / sub; g0 = G[k] * (1 - f) + G[k + 1] * f; d = (long[k] * (1 - f) + long[k + 1] * f) / (n - 1); t = (k * sub + q) * dt; wind[0] = .10 * np.sin(1.3 * t); wind[1] = -.12 + .10 * np.sin(.9 * t + 1); Q = P.copy()
                for i in range(1, n):
                    u = V[i] - wind; sp = np.sqrt((u * u).sum()); a = -u * (g * sp / vt ** 2 + 1.1); a[2] -= g; V[i] += a * dt; P[i] += V[i] * dt
                P[0] = g0; ax = -(B[k] * (1 - f) + B[k + 1] * f)                    # the muzzle: a cone from the lips back to the skull that the strip cannot enter
                for it in range(40):
                    for i in range(1, n):
                        e = P[i] - P[i - 1]; l = np.sqrt((e * e).sum()) + 1e-9; c = e * ((l - d) / l)
                        if i == 1: P[1] -= c
                        else: P[i - 1] += .5 * c; P[i] -= .5 * c
                    for i in range(1, n - 1): m = (P[i - 1] + P[i + 1]) * .5 - P[i]; P[i] += .06 * m
                    for i in range(2, n):
                        e = P[i] - g0; a = (e * ax).sum()
                        if a > .03 and a < 1.9:
                            c = e - ax * a; l = np.sqrt((c * c).sum()) + 1e-6; r = .13 + .24 * min(a, 1.0) + .10
                            if l < r: P[i] += c * ((r - l) / l * .5)
                    P[0] = g0
                for i in range(1, n): V[i] = (P[i] - Q[i]) / dt
            out[k + 1] = P
        return out
    P = A[k0].copy(); V = (A[k0] - A[k0 - 1]) * FPS; w = np.linspace(0, 1, N); V = V * .5 + (-s.to * 1.0 + s.across * .35)[None] * (w ** 1.5)[:, None]; out = run(P, V, G, fo, long, k0, N, sub, dt, A.copy()); sp = np.linalg.norm(np.diff(out, axis=0), axis=2) * FPS; print(f"fastest point of the strip {sp.max():.1f} m/s at te {te[np.argmax(sp.max(1))]:.2f}; plant's top {np.abs(np.diff(s.bend(np.repeat([[0, 0, 11.9]], len(te), 0), te), axis=0)).max() * FPS:.1f} m/s"); return out
if __name__ == "__main__":
    from giant import api as G
    import reacher
    g = G.load("hero", make=False); X = np.array([1.0, 0, 0]); q = reacher.GRIP; b = g.b; lip = b["poll"] + X * q[0] + b["fh"] * q[1] + b["uh"] * q[2]; d = grow(); import world
    d["turn"] = np.array(math.radians(180 - world.SUN_AZ)); d["fast"] = np.zeros(3); s = Leaf(g.mv, g.bones.index("head"), lip, b["fh"], file=d); at, _ = s.lips(np.array([HOOK])); at = at[0] - s.foot; print("the lips close at", at.round(2), "from the foot, that is", turned(at, -s.a).round(2), "in the plant's own space; it is turned by", round(math.degrees(s.a), 1))
    i, f = g.mv.when(np.array([HOOK])); d["fast"] = turned(np.array([.10, -.02, GRIP + RISE]), s.a); s = Leaf(g.mv, g.bones.index("head"), lip, b["fh"], file=d); d["axis"] = fall(s).astype("f4"); np.savez(FILE, lip=lip, fore=b["fh"], **d); print(FILE, round(FILE.stat().st_size / 1e6, 1), "MB")
