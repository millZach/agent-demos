"""The torn clay the runner leaves, worked out once.  System Python, on the farm:  python runner/scar_build.py [px=1.25]      -> assets/scar.npz
Every footfall smashes the dry crust for more than half a metre around; the toes sink in, and at the push-off their claws plough four furrows and fling dark damp clay up to three metres back.
Every point of the grid gets two finished shapes (clay that was thrown there, feet) and the moment each of them happens; runner/scar.py mixes them for any moment, so nothing here depends on film time."""
import os; os.environ.setdefault("NUMBA_NUM_THREADS", "24")
import math, pathlib, sys, time
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path[:0] = [str(HERE), str(ROOT / "src"), str(ROOT / "land"), str(ROOT / "walk")]
import api, gait, plan, shape as S, mesh as M, noise as N
a = dict(px="1.25"); a.update(x.split("=", 1) for x in sys.argv[1:] if "=" in x); PX = float(a["px"]); fbm, smooth = N.fbm2, S.smooth; fr = lambda q, k: (q * k) % 1.0
X0, X1, Y0, HALF = -10.5, 13.5, api.Y0, 1.75
def spread(lo, hi, step):
    """Places from lo to hi whose spacing follows step(x)."""
    q = np.linspace(lo, hi, 20001); n = np.r_[0, np.cumsum((q[1] - q[0]) / step((q[1:] + q[:-1]) / 2))]; return np.interp(np.linspace(0, n[-1], int(n[-1]) + 1), n, q)
def grid():
    xs = spread(X0, X1, lambda x: PX * (.0078 + .0125 * smooth((np.abs(x - 1.4) - 1.8) / 5.0))); ys = Y0 + spread(-HALF, HALF, lambda y: PX * (.0088 + .026 * smooth((np.abs(y) - .78) / .55))); return np.meshgrid(xs, ys)
TOES = dict(f=((-.043, -30, .165, -.008), (-.0170, -8, .280, .006), (.0170, 8, .280, .006), (.043, 30, .165, -.008)), h=((-.043, -27, .165, -.008), (-.0170, -7, .285, .006), (.0170, 7, .285, .006), (.043, 27, .165, -.008)))          # as in form.py: sideways, degrees, length, ahead
def pressed(u, v, k, slip):
    """How deep the four toes and the ball of the foot go in at u ahead and v left of the knuckles (0..1), and the furrows their claws plough backwards by `slip` at the push-off."""
    d = smooth(1.25 - np.hypot(u / .095, v / .085)) * .75; f = np.zeros_like(u)
    for x0, ang, L, y0 in TOES[k[0]]:
        a_ = math.radians(ang); du, dv = math.cos(a_), -math.sin(a_); al = (u - y0) * du + (v + x0) * dv; ac = np.abs(-(u - y0) * dv + (v + x0) * du); q = np.clip(al / L, 0, 1.08); d = np.maximum(d, smooth(1.5 - ac / .030) * (al > -.02) * smooth((L * 1.10 - al) / .03) * (.55 + .55 * q ** 2)); tip = al - L; f = np.maximum(f, smooth(1.45 - ac / (.020 + .010 * np.clip(-tip / slip, 0, 1))) * smooth((-tip + .02) / .03) * smooth((slip + tip) / (.5 * slip)))
    return d, f
def feet():
    f = [s for s in api.steps(api.PASS + (X0 - 1.5 - api.X0) / gait.V, api.PASS + (X1 + 1.5 - api.X0) / gait.V)]; return f
def plates(x, y, L, seed, warp=.25): return N.blocks2(x + warp * L * fbm(x, y, L * 1.3, 3, seed + 1), y + warp * L * fbm(x + 9, y, L * 1.3, 3, seed + 2), L, seed, .95, .6, .85)
def relief(x, y, q, tilt, lift, gap):
    """Broken plates: each stands crooked at its own height. Returns height, whether the plate is gone, how much of its side shows."""
    i = q[..., 2]; r1, r2, r3, r4 = fr(i, 7.13), fr(i, 13.7), fr(i, 29.3), fr(i, 41.9); t = tilt * ((r2 - .5) * (x - q[..., 0]) + (r3 - .5) * (y - q[..., 1])); edge = smooth((q[..., 3] - gap * .25) / gap); return t + lift * (r4 ** 2 - .15), r1, edge
def floor_(xs, ys, z0):
    """The untouched ground along the way, smoothed a little, for the runner's own feet (api.rise)."""
    from scipy.interpolate import RegularGridInterpolator as RG; from scipy.ndimage import gaussian_filter1d as blur
    dx, dy, x = .04, .165, np.arange(X0, X1, .04); g = RG((ys, xs), z0); H = np.stack([np.mean([g(np.column_stack([np.full(len(x), Y0 + o * dy + q), x])) for q in (-.05, 0, .05)], 0) for o in (-1, 0, 1)]); H = blur(H, .07 / dx, axis=1, mode="nearest"); np.savez(ROOT / "assets/runner_floor.npz", H=H, S=blur(H[1], 1.0 / dx, mode="nearest"), x0=X0, dx=dx, dy=dy)
def build():
    t0 = time.time(); X, Y = grid(); import floor as FL; z0, look = FL.surface(X, Y, FL.broad(), FL.small_feet()); col, frost, wet, rb = (look[k] for k in ("col", "frost", "wet", "rubble"));          # the very ground of walk/floor.py, so no border shows
    say = lambda *q: print(f"[scar {time.time() - t0:4.0f}]", *q, flush=True); say("ground", X.shape, "height", z0.min().round(3), z0.max().round(3))
    floor_(X[0], Y[:, 0], z0); dy = Y - Y0; soil = .010 * fbm(X, Y, .09, 4, 911) + .006 * fbm(X, Y, .03, 3, 912); cr = N.blocks2(X, Y, .036, 913, .95, .5, .9); crumbs = .016 * np.maximum(fr(cr[..., 2], 7.7) - .45, 0) / .55 * smooth(cr[..., 3] / .012); big, small = plates(X, Y, .19, 921), plates(X, Y, .075, 931)
    pick = smooth((fbm(X, Y, .5, 3, 941) + .10) / .10); q = np.where((pick > .5)[..., None], big, small); thick = .030
    speck = .5 + .5 * fbm(X, Y, .050, 4, 981) + .16 * fbm(X, Y, .42, 3, 982); er = np.zeros(X.shape); taur = np.full(X.shape, 1e3); flat = np.ones(X.shape)
    # ---- clay flung back by every push-off: ragged fingers, dense at the print, single crumbs at three metres
    for n_, (te, x, y, k, share, dur) in enumerate(feet()):
        w = np.hypot(X - x, Y - y); sel = w < 4.0; j = np.flatnonzero(sel.any(0)); i = np.flatnonzero(sel.any(1))
        if not len(j) or not len(i): continue
        s = np.s_[i[0]:i[-1] + 1, j[0]:j[-1] + 1]; u, v = X[s] - x, Y[s] - y; r = np.hypot(u, v); an = np.arctan2(v, u); back = .5 - .5 * np.cos(an - .10 * math.sin(n_ * 2.3)); far = (.70 + 3.0 * back ** 2.6) * (share / .25) ** .5; fing = fbm(np.cos(an) * 1.5 + 7.7 * n_, np.sin(an) * 1.5 + .16 * r, .15, 3, 987); thin = fbm(np.cos(an) * 1.5 + 3.1 * n_, np.sin(an) * 1.5 + .10 * r, .045, 2, 988); fly = smooth((speck[s] + .36 * fing + .20 * thin - (.20 + .66 * (r / far) ** 1.05)) / .08) * smooth((3.9 - r) / .5); tt = te + dur * .55 + .20 * r + .02 * thin; taur[s] = np.where((fly > .08) & (tt < taur[s]), tt, taur[s]); er[s] = np.maximum(er[s], .94 * fly)
    zr = (.004 + .012 * np.clip(speck - .35, 0, 1)) * er * (.4 + fbm(X, Y, .02, 2, 984)); hopr = np.zeros(X.shape)
    # ---- feet
    zf = np.zeros(X.shape); If = np.zeros(X.shape); ef = np.zeros(X.shape); tauf = np.full(X.shape, 1e3, float); crack = np.zeros(X.shape); rng = np.random.default_rng(77); dig = np.zeros(X.shape); mound = np.zeros(X.shape)
    for te, x, y, k, share, dur in feet():
        g = share / .28; w = np.hypot(X - x, Y - y); sel = w < 2.1; j = np.flatnonzero(sel.any(0)); i = np.flatnonzero(sel.any(1))
        if not len(j) or not len(i): continue
        s = np.s_[i[0]:i[-1] + 1, j[0]:j[-1] + 1]; u, v = X[s] - x, Y[s] - y; r = np.hypot(u * .85, v); an = np.arctan2(v, u); rag = 1 + .30 * fbm(X[s], Y[s], .30, 3, 961) + .22 * np.sin(3 * an + rng.uniform(0, 6)) * np.sin(2 * an + rng.uniform(0, 6)); cu, cv = q[s][..., 0] - x, q[s][..., 1] - y; rc = np.hypot((cu + .10) * .80, cv); R = .56 * g ** .5; inn = (rc < R * (1 + .35 * fbm(q[s][..., 0], q[s][..., 1], .4, 2, 962))).astype(float)
        toe, plough = pressed(u + .010 * fbm(X[s], Y[s], .06, 2, 967), v + .010 * fbm(X[s], Y[s], .06, 2, 968), k, .52 if k[0] == "h" else .36); hole = g ** .5 * np.maximum(.090 * toe, .055 * plough) * (1 + .5 * fbm(X[s], Y[s], .05, 3, 963)); heap = .105 * g * np.exp(-((u + .39) / .15) ** 2 - (v / (.17 + .06 * rng.random())) ** 2) * (1 + .9 * fbm(X[s], Y[s], .10, 4, 964)) * (1 - .6 * plough); rim = .040 * np.exp(-((np.hypot((u - .10) * .62, v) - .150) / .040) ** 2) * (1 - np.maximum(toe, plough)) * (1 + .8 * fbm(X[s], Y[s], .08, 3, 965))
        for _ in range(9):                                                                               # cracks run out from every footfall
            q0 = rng.uniform(-math.pi, math.pi); L = rng.uniform(.6, 1.7) * g ** .5; c, s_ = math.cos(q0), math.sin(q0); al = u * c + v * s_; ac = -u * s_ + v * c + .10 * fbm(al, 0 * al + q0, .35, 3, 966); wd = .012 * np.clip(1 - al / L, 0, 1) ** .7; crack[s] = np.maximum(crack[s], np.where((al > .1) & (al < L), smooth((wd - np.abs(ac)) / .006), 0))
        tt = te + .018 + r / 22.0; tt = tt + smooth(hole / .02) * (te + dur * np.where(plough > toe, .95 - .35 * np.clip((u + .25) / .5, 0, 1), .30) - tt); first = tt < tauf[s]; own = (inn > If[s]) | ((r < 1.8) & first & (If[s] <= inn)); tauf[s] = np.where(own, tt, tauf[s]); If[s] = np.maximum(If[s], inn); dig[s] = np.maximum(dig[s], hole); mound[s] = np.maximum(mound[s], heap + rim)
    h, r1, edge = relief(X, Y, q, 1.35, .072, .014); plate = np.clip(If, 0, 1); gone = (r1 < .56) & (plate > 0); core = smooth(dig / .03); heapy = smooth((mound - .012) / .03); lumps = plates(X, Y, .060, 971); lh = .055 * (fr(lumps[..., 2], 5.7) - .3) * smooth(lumps[..., 3] / .016); up = plate * np.where(gone, -thick * 1.25 + soil * 1.5 + crumbs, h * edge - (1 - edge) * thick * 1.1); zf = (up * (1 - core) * (1 - .8 * heapy) - dig + soil * core + mound + heapy * (lh + crumbs)) - .045 * crack * (1 - core); ef = np.clip(np.maximum.reduce([plate * np.where(gone, 1.0, 1 - edge), core, heapy * (.55 + .45 * smooth((fr(lumps[..., 2], 11.3) - .25) / .1)), crack * .9]), 0, 1); hopf = plate * (.35 + .85 * fr(q[..., 2], 23.9)) * (~gone) * (1 - core); some = np.maximum(np.maximum(If, core), np.maximum(heapy, crack)); tauf = np.where(some > 0, tauf, 1e3); say("feet", len(feet()))
    edge_ = smooth((HALF - np.abs(dy)) / .25) * smooth((X - X0) / .4) * smooth((X1 - X) / .4); half = lambda v: v.astype("f2"); np.savez(ROOT / "assets/scar.npz", co=np.stack([X, Y, z0], -1).astype("f4"), col=half(np.clip(col, 0, 1)), frost=half(frost), wet=half(wet), rubble=half(rb), own=half(look["own"]), zr=half(zr * edge_), zf=half(zf * edge_), er=half(er), ef=half(ef), hopr=half(hopr), hopf=half(hopf), If=half(np.clip(some, 0, 1)), taur=taur.astype("f4"), tauf=tauf.astype("f4"), **clods(z0, X[0], Y[:, 0]), **dust()); say("saved", X.size, "points", f"{(ROOT / 'assets/scar.npz').stat().st_size / 1e6:.0f} MB", "deepest", (zf.min(), zr.min()), "highest", (zf.max(), zr.max()))
def clods(z0, xs, ys):
    """Every lump that flies: where and when it leaves, how fast, how it spins, where it comes to rest. All of it follows from that."""
    r = np.random.default_rng(5); o = {k: [] for k in "p v t s w e k g".split()}; put = lambda n, **q: [o[k].append(np.broadcast_to(np.asarray(v, float), (n, 3) if k in "pvswe" else (n,)).copy()) for k, v in q.items()]
    for te, x, y, k, share, dur in feet():
        n = int(190 * share / .25); size = np.clip(.0145 * np.exp(r.normal(0, .78, n)), .005, .080); go = r.beta(2.2, 1.6, n) * dur * 1.05 + .01; slow = np.clip(1.15 - size / .075, .4, 1); a_ = math.pi + r.normal(0, .62, n); sp = r.uniform(.5, 3.3, n) * slow; vz = r.uniform(.8, 4.0, n) * slow; v = np.stack([np.cos(a_) * sp + .25, np.sin(a_) * sp, vz], 1); v *= np.minimum(1, 3.9 / np.linalg.norm(v, axis=1))[:, None]          # nothing we look at may outrun light
       
        put(n, p=np.stack([x + .10 - go * 1.2 + r.normal(0, .07, n), y + r.normal(0, .05, n), np.full(n, -.03)], 1), v=v, t=te + go, s=size[:, None] * r.uniform([.8, .8, .55], [1.35, 1.2, .95], (n, 3)), w=r.normal(0, 9, (n, 3)) * np.clip(.02 / size, .3, 1.6)[:, None], e=np.stack([r.normal(0, .5, n) + math.pi * (r.random(n) < .45), r.normal(0, .4, n), r.uniform(-3.1, 3.1, n)], 1), k=r.integers(0, 12, n), g=np.ones(n))
    o = {k: np.concatenate(v) for k, v in o.items()}
    from scipy.interpolate import RegularGridInterpolator as RG; G = RG((ys, xs), z0, bounds_error=False, fill_value=float(np.median(z0))); at = lambda p: G((p[:, 1], p[:, 0])); p0 = o["p"]; p0[:, 2] += at(p0); g = 9.81; r_ = o["s"].min(1) * .55; land = lambda p, v: (v[:, 2] + np.sqrt(np.maximum(v[:, 2] ** 2 + 2 * g * (p[:, 2] - (at(p + v * .3) + r_)), 1e-6))) / g
    legs = [(p0, o["v"], o["t"])]; T = []
    for q in range(3): p, v, t = legs[-1]; f = land(p, v); T.append(f); p1 = p + v * f[:, None]; p1[:, 2] = at(p1) + r_; hop = np.array([.34, .22, 0])[q]; v1 = v * np.array([.42, .42, 0]) * (hop > 0); v1[:, 2] = hop * np.abs(v[:, 2] - g * f) * (hop > 0); legs.append((p1, v1, t + f))
    m = len(p0); print("lumps", m, "largest %.1f cm" % (o["s"].max() * 200), "farthest thrown %.1f m" % np.hypot(*(legs[3][0] - p0)[:, :2].T).max()); return dict(cp=np.stack([l[0] for l in legs]).astype("f4"), cv=np.stack([l[1] for l in legs]).astype("f4"), ct=np.stack([l[2] for l in legs]).astype("f4"), cs=o["s"].astype("f4"), cw=o["w"].astype("f4"), ce=o["e"].astype("f4"), ck=o["k"].astype("i4"), cg=o["g"].astype("f4"))
def dust():
    """Puffs: where each starts, when, how it is blown, how large it grows, how long it hangs."""
    r = np.random.default_rng(9); o = []
    for te, x, y, k, share, dur in feet():
        n = int(72 * share / .25); a_ = math.pi + r.normal(0, .75, n); sp = np.abs(r.normal(0, 2.9, n)) + .3; o.append(np.column_stack([x + r.normal(-.1, .12, n), y + r.normal(0, .10, n), np.full(n, .03), te + r.uniform(.0, dur * 1.1, n), np.cos(a_) * sp + .5, np.sin(a_) * sp * .8, np.abs(r.normal(0, 1.25, n)) + .2, r.uniform(.05, .12, n), r.uniform(.16, .62, n), r.uniform(.45, 1.7, n) * r.uniform(.6, 1, n), .95 * r.beta(1.3, 2.2, n) + .10, r.random(n)]))
        m = int(16 * share / .25); q = np.linspace(0, 2 * math.pi, m, endpoint=False) + r.uniform(0, 1); w = r.uniform(1.6, 3.4, m); o.append(np.column_stack([np.full(m, x), np.full(m, y), np.full(m, .02), te + r.uniform(.02, .05, m), np.cos(q) * w, np.sin(q) * w, r.uniform(.05, .35, m), r.uniform(.07, .12, m), r.uniform(.22, .42, m), r.uniform(.5, 1.1, m), r.uniform(.30, .75, m), r.random(m)]))          # a flat ring of dust driven out by the blow
    d = np.concatenate(o); print("puffs of dust", len(d)); return dict(dust=d.astype("f4"))
if __name__ == "__main__": build()
