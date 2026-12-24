"""The cabin comes alive, 20.0 to 28.3 s. room/place.py calls life(st) when everything is loaded.

What moves and how far is in out/cabin/life.npz (cabin/fields.py), the water ball in cabin/water.py, dust and droplets in cabin/air.py; here are the rhythms. Everything is a function of film time, so pieces drawn apart fit together.
- soft things in the bed: slow waves that never repeat (hum)
- leaves, strap ends, ears, corners of paper: springs that the ventilator blows on (blown, lifted). Its gusts run along the wall, so one corner lifts after the other
- what is not tied drifts and turns
Everything moves only while it can be seen (the windows below); before and after it stands still where it was at the window's edge, so nothing jumps between two pieces. CABIN_STILL=1 in front of the command leaves all of it still (for comparing times)."""
import bpy, os, sys, math, time
import numpy as np
from mathutils import Vector, Matrix, Quaternion
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from world import ROOT
TAU = 2 * math.pi; REST = 23.6                                                                 # still 3: there the slow things stand where the still has them
BED, PLANT, PAPER, LOOSE = (22.3, 27.3), (23.0, 27.3), (22.5, 27.3), (20.0, 27.6)

# ------------------------------------------------------------------ rhythms
def hum(seed, period, n=6, spread=1.7):
    """a smooth noise round 0 that never repeats and changes about every `period` seconds; its usual size is 1"""
    g = np.random.default_rng(seed); f = np.exp(np.linspace(-np.log(spread), np.log(spread), n)) / period * g.uniform(.93, 1.07, n); a = g.uniform(.6, 1., n) * (f * period) ** -.7; a /= np.sqrt((a ** 2).sum() / 2); p = g.uniform(0, TAU, n); return lambda t: (a * np.sin(TAU * f * np.asarray(t, float)[..., None] + p)).sum(-1)
def slow(seed, period, k=.40):
    h = hum(seed, period); r = float(h(REST)); return lambda t: k * (float(h(t)) - r)
DT, TA, TB = 1 / 240., 17., 30.; TT = np.arange(TA, TB, DT); _own = hum(77, 1.3, 7, 2.)
GUSTS = [(18.2, .8), (19.3, .6), (20.6, .9), (21.9, 1.), (23.1, .75), (24.35, 1.), (25.45, .8), (26.35, 1.), (27.7, .7), (28.9, .8)]          # when the ventilator breathes out: (second, strength)
def draught(t):
    """the ventilator's stream at its mouth: a steady part, some unrest, and gusts that come quickly and go slowly"""
    t = np.asarray(t, float); return .42 + .10 * _own(t) + sum(k * np.exp(-((t - c) / np.where(t < c, .17, .42)) ** 2) for c, k in GUSTS)
def spring(F, hertz, damp):
    w = TAU * hertz; x = v = 0.; X = np.empty(len(TT))
    for i, q in enumerate(F.tolist()): v += (w * w * (q - x) - 2 * damp * w * v) * DT; x += v * DT; X[i] = x
    return X
def blown(seed, hertz, damp, delay=0., own=.55, size=1.):
    """something on a spring that trembles in the stream, more when a gust passes. Its usual size is `size`"""
    X = spring((.35 + draught(TT - delay)) * hum(seed, own, 7, 2.2)(TT), hertz, damp); X *= size / X[(TT > 22.5) & (TT < 27.3)].std(); return lambda t: float(np.interp(t, TT, X))
def lifted(seed, hertz, damp, delay, k):
    """a corner of paper: every gust lifts it, it falls back, swings a little below its rest and settles; between the gusts it hardly stirs. 1 = the highest lift"""
    F = np.maximum(draught(TT - delay) - .50, 0) ** 1.15 * (1 + .30 * hum(seed, .9)(TT)) + .07 * hum(seed + 1, .35, 7, 2.)(TT); X = spring(F, hertz, damp); q = (TT > 23.5) & (TT < 27.3); r = np.median(X[q][X[q] < np.median(X[q])]); X = (X - r) / (X[q].max() - r) * k; return lambda t: float(np.interp(t, TT, X))

SIG = {"bed1": (slow(1, 5.6), BED), "bed2": (slow(2, 4.9), BED), "bed3": (slow(3, 3.7), BED), "bed4": (slow(4, 3.2), BED), "hang": (slow(5, 4.1), BED),
       "tail0": (blown(10, .95, .16, .2, .9), BED), "tail1": (blown(11, 1.2, .14, .3, .8, .8), BED), "tail2": (blown(12, 1.45, .15, .1, .7, .7), BED), "tail3": (blown(13, 1.1, .13, .5, .9, .9), BED),
       "nod": (blown(20, .62, .22, .4, 1.4), BED), "tilt": (blown(21, .50, .22, .3, 1.7), BED), "ear1": (blown(22, 1.7, .13, .4, .6), BED), "ear2": (blown(23, 1.45, .13, .45, .7), BED),
       "vine1": (slow(30, 3.4), PLANT), "vine2": (slow(31, 2.9), PLANT), "vine3": (slow(32, 3.9), PLANT), "sock": (slow(40, 2.6), LOOSE), "cuff": (slow(41, 3.1), LOOSE)}
for i, h in enumerate((1.15, 1.45, 1.8, 2.15, 2.5, 2.9, 3.4, 3.9, 4.6)): SIG[f"leaf{i}"] = (blown(50 + i, h, .13, .06 * i, .5 / h + .12, 1.05 * (1.8 / h) ** .75), PLANT)
PAPERS = {1: (1.9, .24, .08, 1.25), 2: (2.4, .26, .28, .80), 3: (1.7, .24, .50, 1.2), 4: (2.1, .26, .60, 1.1), 5: (1.8, .22, .74, 1.2), 6: (2.6, .26, .16, 1.0), 7: (1.6, .24, 1.02, 1.1)}          # hertz, damping, how much later the gust gets there (it runs along the wall), how high

# ------------------------------------------------------------------ helpers
def clip(fn, w, e=.5):
    """fn inside the window w, standing still outside. Its clock runs up from 0 in the first half second and down again in the last one, so nothing starts or stops with a jerk"""
    def at(t):
        t = min(max(t, w[0]), w[1]); u, v = t - w[0], w[1] - t
        return fn(w[0] + e / 2 + u * u / (2 * e) if u < e else (w[1] - e / 2 - v * v / (2 * e) if v < e else t))
    return at
def drive(st, owner, prop, fn, w):
    f = clip(fn, w)
    if st.t1 > w[0] and st.t0 < w[1]: st.key(owner, prop, f)
    else: setattr(owner, prop, f(st.t0))
def drift(st, names, mid, speed, axis, rate, seed, w=LOOSE, wob=(.0018, 2.2), start=None):
    """a thing floats away: middle (room metres), speed (m/s), turns about `axis` (degrees a second), with a slow unrest of its own. start = it leaves its place then, softly, instead of passing through it at REST"""
    mid, speed, axis = Vector(mid), Vector(speed), Vector(axis).normalized(); hs = [slow(seed + i, 3.3 + .7 * i) for i in range(6)]
    go = (lambda t: t - REST) if start is None else (lambda t: (lambda u: u * u / 1.6 if u < .8 else u - .4)(max(t - start, 0.))); on_ = (lambda t: 1.) if start is None else (lambda t: min(max((t - start) / 1.5, 0), 1.) ** 2)
    q = lambda t: Quaternion(axis, math.radians(rate * go(t))) @ Quaternion((hs[3](t) * on_(t), hs[4](t) * on_(t), hs[5](t) * on_(t)), math.radians(wob[1]) * on_(t) * math.hypot(hs[3](t), hs[4](t), hs[5](t))) if on_(t) else Quaternion(); p = lambda t: mid + speed * go(t) + Vector([hs[i](t) for i in range(3)]) * wob[0] * on_(t)
    for o in [o for o in bpy.data.objects if o.name.startswith(names)]:
        M0 = o.matrix_world.copy(); q0, l0 = M0.to_quaternion(), M0.translation - mid; o.rotation_mode = "QUATERNION"; drive(st, o, "rotation_quaternion", lambda t, q0=q0: q(t) @ q0, w); drive(st, o, "location", lambda t, l0=l0: p(t) + q(t) @ l0, w)

# ------------------------------------------------------------------ all of it
def life(st):
    if os.environ.get("CABIN_STILL"): print("cabin: left still"); return
    t_ = time.time(); import water, air
    if st.t0 < 30 and not any(o.get("alive") for o in bpy.data.objects): water.suds(st)
    air.air(st); t1_ = time.time(); f = f"{ROOT}/out/cabin/life.npz"; sig = dict(SIG)
    if not os.path.exists(f): print("NOT THERE YET:", f); return
    Z = np.load(f); by = {}
    for k in Z.files: n, s = k.split("|"); by.setdefault(n, []).append(s)
    for n, ss in by.items():
        o = bpy.data.objects.get(n)
        if o is None: n == "rest" or print("life: no", n); continue
        water.anchor(o); me = o.data; c = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", c); o.shape_key_add(name="rest", from_mix=False)
        for s in ss:
            D = Z[f"{n}|{s}"]; assert D.size == c.size, f"{n} has changed: run cabin/fields.py again"
            if n.startswith("drawing"):
                i = int(n.split()[1]); fn = lifted(60 + 2 * i, *PAPERS[i]) if s == "lift" else (lambda t, q=hum(80 + i, 1.9): .5 + .5 * math.tanh(.9 * float(q(t)))); fw = PAPER
            else: fn, fw = sig[s]
            k = o.shape_key_add(name=s, from_mix=False); k.data.foreach_set("co", c + D.ravel()); k.slider_min, k.slider_max = -10, 10; drive(st, k, "value", fn, fw)
    drift(st, "pencil", (-1.12, 1.02, .085), (.0022, -.0016, .0030), (.3, .2, 1.), 3.1, 100)
    drift(st, "crumpled paper", (-1.075, 1.15, .024), (.0030, .0012, -.0011), (.7, -.4, .5), -4.2, 110)
    drift(st, "drifting sock", (.255, 1.62, -.22), (-.0021, -.0017, .0026), (.2, .3, 1.), 2.3, 120)
    drift(st, ("fittings.carved ship", "fittings.ship window"), (-1.28, 2.02, .095), (.0016, -.0006, .0042), (.25, .1, 1.), 1.9, 130, start=20.0)
    print("cabin alive: ball and air %.1f s, the rest %.1f s" % (t1_ - t_, time.time() - t1_))
