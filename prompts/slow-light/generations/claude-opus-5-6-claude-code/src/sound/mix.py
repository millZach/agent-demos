"""The soundtrack of Slow Light, heard from inside our own head. Real recordings only; this script cuts, slows, filters and places them.

    python sound/mix.py              writes out/sound/slow_light.wav (48 kHz, 24 bit, stereo, 25.000 s) and out/sound/stems/*.wav, which add up to it
    python sound/mix.py --gain runner=-2 water=3        change whole stems, dB
    python sound/mix.py --only steps breath             only these stems, quicker, into out/sound/test.wav

Every time comes from src/plan.py, take/path.py (footfalls, breathing, where the head is and looks), runner/gait.py, and sound/giants.json for all that the giants do; every horn and clencher stands where tex/plants.npz has it, every flyer where air/ has it (sound/flyers.npz).
Sound is not slowed in this world: it leaves a thing now and arrives d / 335 s later. Positions in metres, x right, y ahead, z up. Times are film seconds."""
import argparse, contextlib, hashlib, io, math, os, pathlib, re, sys, time
from concurrent.futures import ProcessPoolExecutor
for q in ("OMP_NUM_THREADS", "NUMBA_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ[q] = "2"
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; IN = pathlib.Path(os.environ.get("SOUND_IN") or ROOT).resolve()      # where the film's own numbers are read: the project, or the copy that sound/update.sh sends
for q in (ROOT, IN / "runner", IN / "src", IN / "take", HERE): sys.path.insert(0, str(q))
import soundfile as sf
import path, plan
import dsp
from dsp import *
STEMS = "breath wind horns water herd giantsteps runner steps small".split(); LEN = 25.0; T0, T1 = -1.0, 26.0; N = int((T1 - T0) * SR); TT = T0 + np.arange(N) / SR
B, RUN, HAND = plan.BEATS, plan.RUNNER, plan.HAND; PASS = RUN["passes"]; LAND = path.LAND; RIM, LEAN, TOUCH = B["rim"], B["lean"], B["touch"]
rng = np.random.default_rng(20)
BUS = {n: np.zeros((N, 2)) for n in STEMS}; NOW = {"bus": "small"}
def stem(n): NOW["bus"] = n; return BUS[n]
# ------------------------------------------------------------------ our head
STEP = 200; CG = np.arange(T0 - 1, T1 + 6, STEP / SR); _a = lambda A: np.interp(CG, path.T, A)
EAR = np.stack([_a(path.X), _a(path.Y), _a(path.Z)], 1); YAW = np.radians(_a(path.yaw)); HALO = path.knots(plan.HALO, CG) - .55 * _a(path.FLINCH); HEAD_R = .100
at_g = lambda A, t: np.stack([np.interp(t, CG, A[:, i]) for i in range(3)], -1)
def eye(t): return at_g(EAR, np.asarray(t, float))
STANDP = eye(PASS); FLOOR = -6.0
# sinking into the ring shuts the outside away
RING = np.interp(CG, [19.6, LEAN, TOUCH], [0, .55, 1.0])
def put(x, at, pos, gain=0.0, ref=1.0, near=.7, far=1.0, ring=True, env_=None, wide=1.0, bus=None):
    """Sound x (one channel) leaves the place pos (a point, or a function of times) from film time `at` on. gain: its strength in dB, as heard `ref` metres away.
    far: how fast it fades with distance (1 = as in open air). ring: is it outside the pool ring. env_: (second, dB) points of film time. wide: how strongly the head shades the far ear."""
    out = BUS[bus or NOW["bus"]]; P = pos if callable(pos) else (lambda te: np.broadcast_to(np.asarray(pos, float), (len(te), 3))); d0 = np.linalg.norm(P(np.array([at])) - eye(np.array([at])), axis=1)[0]
    i0 = int(math.floor((at + max(d0 - 14, 0) / C - T0) * SR)); n = int(math.ceil((len(x) / SR + min(d0, 14) / C + .12) * SR / STEP)) + 2; i0_ = max(i0, -SR); 
    if i0_ >= N: return
    n = min(n, (N - i0_) // STEP + 2); t = T0 + (i0_ + np.arange(n + 1) * STEP) / SR; L = at_g(EAR, t); te = t - d0 / C
    for _ in range(4): S = P(te); v = S - L; d = np.linalg.norm(v, axis=1); te = t - d / C
    d = np.maximum(d, 1e-3); yaw = np.interp(t, CG, YAW); fr = (v[:, 0] * np.sin(yaw) + v[:, 1] * np.cos(yaw)) / d; la = np.clip((v[:, 0] * np.cos(yaw) - v[:, 1] * np.sin(yaw)) / d, -1, 1); phi = np.arcsin(la); itd = HEAD_R / C * (phi + np.sin(phi)) * SR / 2
    halo = np.interp(t, CG, HALO); shut = np.interp(t, CG, RING) if ring else np.zeros(len(t)); g = gain + 20 * far * np.log10(ref / np.maximum(d, near)); g = g + (np.interp(t, [p[0] for p in env_], [p[1] for p in env_]) if env_ else 0); G = np.empty((2, 3, len(t)))
    for e, s in ((0, -1), (1, 1)):
        u = la * s; u = np.where(u > 0, u, u * wide); G[e, 0] = 1.2 * u - 3 * shut; G[e, 1] = np.where(u > 0, 2.2 * u, 4.5 * u) - .004 * d + 2 * (halo - .6) - 7 * shut - 1.0 * np.clip(-fr, 0, 1); G[e, 2] = np.where(u > 0, 3 * u, 12 * u) - .035 * np.minimum(d, 400) + 5 * (halo - .6) - 13 * shut - 4.0 * np.clip(-fr, 0, 1)
    dsp._read(out, split(x), i0_, STEP, (te - at) * SR + 4, np.stack([-itd, itd]), db(G + g))
def walls(x, at, pos, gain, ref=1.0, **k):
    """The same sound coming back once from the ledge behind us, broken up by the rock."""
    if callable(pos): p = lambda te: pos(te) * (1, -1, 1) + (0, 17.0, 0)
    else: p = (pos[0], 17.0 - pos[1], pos[2])
    y = band(x, 90, 2100, 1); z = np.zeros(len(y) + 1200); r = np.random.default_rng(5)
    for j, a in zip(np.sort(r.integers(0, 1100, 9)), np.linspace(.6, .16, 9)): z[j:j + len(y)] += a * y
    put(z, at, p, gain - 5, ref, **k)
def inside(x, at, gain=0.0, side=0.0):
    """Through our own bones: no direction, no delay. side -1 .. 1 leans it a little."""
    out = BUS[NOW["bus"]]; i = int(round((at - T0) * SR)); a = max(i, 0); b = min(i + len(x), N)
    if b > a: y = x[a - i:b - i] * db(gain); out[a:b, 0] += y * db(-2.5 * side); out[a:b, 1] += y * db(2.5 * side)
def bed(x, at, pts, gain=0.0):
    """A stereo recording laid round our head as it is, with (second, dB) points."""
    out = BUS[NOW["bus"]]; i = int(round((at - T0) * SR)); a = max(i, 0); b = min(i + len(x), N); out[a:b] += x[a - i:b - i] * (curve(pts, TT[a:b]) * db(gain))[:, None]
def cut(key, a, b, ch=1, lo=None, hi=None, r=1.0, hum=0, hiss=0, n=2, fi=.03, fo=.08):
    """A stretch of a recording, cleaned, slowed to r and brought to one strength: 0 dB = its loud parts."""
    x = load(key, a, b - a, ch)
    if hum: x = notch(x, hum, 10)
    if hiss: x = clean(x, hiss)
    if lo or hi: x = band(x, lo, hi, n)
    return norm(fade(vari(x, r), fi, fo))
TODO = []; LAYERS = []; _was = {}
def part(name):
    def w(f): TODO.append((name, f)); return f
    return w
def mark(what):
    """How loud was what has been added since the last mark? (0.4 s loudness at its loudest, and when)"""
    n = NOW["bus"]; x = BUS[n][int(-T0 * SR):int((LEN - T0) * SR)]; y = x - _was.get(n, 0); _was[n] = x.copy(); LAYERS.append((what, dsp.bands(y))); t, p = blocks(y, .4, .1); v = -.691 + 10 * np.log10(p + 1e-12); on = v > v.max() - 25; print(f"      {n:7s}{what:22s} loudest {v.max():6.1f} at {t[v.argmax()]:5.1f} s   usual {np.median(v[on]):6.1f}")
@dsp.lru_cache(1)
def gusts():
    """The real gusts of the wind recording (1 = a good gust), on the clock of the film. Wind, ears, leaves and horns all follow them."""
    e = env(band(load("prairie_wind", WIND0, LEN + 2, 1), 60, 1500), 700.0); return np.clip(e / np.percentile(e, 75), .2, 1.8)
WIND0 = 0.0
def gust(k, late=0.0):
    """(second, dB) points: k times as strong as the gusts themselves, a little late for things further off."""
    t = np.arange(T0, T1, .1); g = gusts(); v = g[np.clip(((t - late - T0) * SR).astype(int), 0, len(g) - 1)]; return list(zip(t.tolist(), (k * 20 * np.log10(v)).tolist()))
def both(p, q):
    """Two (second, dB) curves, one on top of the other."""
    t = sorted({a for a, _ in p} | {a for a, _ in q}); f = lambda c: np.interp(t, [a for a, _ in c], [b for _, b in c]); return list(zip(t, f(p) + f(q)))
def grown(kind):
    """Where the plants of one kind stand, and how big they are."""
    z = np.load(IN / "tex" / "plants.npz"); return z[kind + "_at"].astype(float), z[kind + "_size"].astype(float)
@dsp.lru_cache(1)
def fists():
    """48 clenchers shutting: a joint or two gives, then the fist closes with one snap (.12 s in)."""
    r = np.random.default_rng(3); nut = grains("nutshells", 4.2, 8.0, 12, .055, lo=500, hi=11000) + grains("nutshells", 21.4, 29.0, 22, .055, lo=500, hi=11000) + grains("nutshells", 39.2, 46.0, 16, .055, lo=500, hi=11000); tw = grains("twigs", 14.8, 16.2, 4, .05, lo=600, hi=11000) + grains("sticks_bones", 1.6, 3.0, 5, .05, lo=500, hi=11000) + grains("leaves_twigs", 14.4, 16.2, 12, .06, lo=300, hi=9000); hull = [hit("leaves_twigs", t, .20, lo=180, hi=6000) for t in (9.7, 12.92, 14.88, 6.15)]; made = []
    for i in range(48):
        x = np.zeros(int(.30 * SR)); L = nut + tw; at = int(.12 * SR); g = vari(L[int(r.integers(len(L)))], r.uniform(.65, 1.1)); m = min(len(g), len(x) - at); x[at:at + m] += g[:m]
        for t in .118 * r.random(int(r.integers(1, 4))) ** .7: g = vari(L[int(r.integers(len(L)))], r.uniform(.8, 1.3)); a = int(t * SR); m = min(len(g), len(x) - a); x[a:a + m] += g[:m] * db(-r.uniform(8, 18))
        h = vari(hull[i % 4], r.uniform(.8, 1.2)); a = int(.095 * SR); m = min(len(h), len(x) - a); x[a:a + m] += db(-13) * h[:m]; made.append(knock(fade(x, .001, .05), 6.0))
    return made
def shut(p, size, t, r, g=0.0, **k):
    """One clencher at p begins to shut at t. Big ones snap lower and louder. One in eleven snaps clearly, the rest whisper: a carpet of plants, not hail."""
    x = fists()[int(r.integers(48))]; q = float(np.clip(1.18 / size ** .6, .72, 1.35)); clear = r.random() < .09; put(vari(x, q) if abs(q - 1) > .04 else x, t, (p[0], p[1], p[2] + .1), g - 14.5 + 14 * math.log10(size) - (6 * r.random() if clear else 13 + 13 * r.random()), near=1.2, far=1.0, **k)
THUDS = [("elephant_run", 2.11), ("elephant_run", 2.915), ("elephant_run", 3.52), ("elephant_run", 4.16), ("elephant_run", 4.45), ("elephant_run", 5.19), ("sandbags", 6.42), ("sandbags", 7.13)]
LULL = [(PASS + .3, 0), (PASS + .8, -9), (PASS + 2.0, -9), (PASS + 3.4, 0)]                  # after the runner the world holds still

# ================================================================== wind
@part("wind")
def wind():
    """Cold wind in the face; the thin skin of our ears flutters in its gusts; dry leaves on the floor ahead. It falls as we come down, and is gone in the ring."""
    down = [(-1, 0), (B["go"], 0), (B["edge"], 0), (9.2, -4), (B["foot"], -9), (13.0, -10), (18.0, -9), (RIM - .6, -12), (LEAN, -21), (TOUCH, -29), (26, -31)]
    W = load("prairie_wind", WIND0, 27.0); W = norm(eq(W, (20, -36), (45, -17), (90, -7), (200, -2), (500, 0), (1500, 2), (4000, 4), (9000, 1), (16000, -8))); bed(W, T0, both(both(down, gust(1.0)), LULL), -35.0); mark("in the face")
    A = load("wind_trees", 62.0, 27.0); A = norm(eq(A, (40, -36), (120, -14), (300, -4), (800, 0), (4000, 2), (9000, 0), (15000, -8))); bed(A, T0, both(both([(-1, 0), (6, 0), (B["foot"], -3), (15, -4), (18, -4), (RIM - .6, -7), (LEAN, -16), (TOUCH, -26), (26, -30)], gust(1.0, .5)), LULL), -38.0); mark("in the plants")
    # ear skin: two different stretches, one per ear, only in the gusts
    fl = [cut("cloth_flutter", a, a + 14.0, lo=70, hi=3200, r=.98) for a in (.4, 14.6)]; n = min(len(f) for f in fl); g2 = gust(2.2)
    bed(np.stack([f[:n] for f in fl], 1), T0, both([(-1, 0), (B["go"], 0), (B["go"] + 1.6, -7), (B["edge"] + .4, -10), (10.0, -24), (26, -50)], g2), -32.5)
    bed(np.stack([f[:n] for f in fl[::-1]], 1), 12.6, [(12.6, -50), (13.1, -9), (13.9, -9), (14.4, -12), (16.0, -20), (17.5, -45), (26, -60)], -35.0); mark("ear skin")
    for t, g in ((B["stop"] - .30, -31.0), (LEAN - .62, -40.0)): inside(hit("cloth_shake", 3.86, .40, lo=90, hi=2400, r=.85), t, g, -.3); inside(hit("cloth_shake", 9.05, .40, lo=90, hi=2400, r=.9), t + .03, g - 1, .5)      # the halo springs open to listen
    mark("halo opens")
    for i, (x, y, a, r, g) in enumerate(((-13, 22, 14.0, .86, 0), (13, 25, 52.0, .90, -1), (-4, 38, 26.5, .8, 1), (9, 44, 66.0, .84, 0), (-24, 40, 40.0, .88, 0))): put(cut("leaves_oak", a, a + 23.5, lo=350, hi=6500, r=r, fi=.5, fo=.5), T0, (x, y, FLOOR + .8), -39.5 + g, ref=24, near=6, far=.7, env_=both(both(gust(.9, .8), LULL), [(RIM - .8, 0), (LEAN, -9), (TOUCH, -18), (26, -20)]))
    mark("dry leaves")

# ================================================================== horns
@dsp.lru_cache(4)
def _puffs(ms):
    e = env(band(load("prairie_wind", WIND0, 27.0, 1), 80, 1500), ms); return np.clip(np.log2(e / np.median(e)), -1.6, 1.6)
def alive(x, k, deep=5.5, bend=.016):
    """Wind never blows evenly. The small puffs of the real wind (another stretch for every horn) push its hum up and down: deep dB in strength, and a little in pitch, for every doubling of the wind."""
    g, w = (np.resize(np.roll(_puffs(ms), int((3.7 * k + 1.3) % 27 * SR)), len(x)) for ms in (170.0, 450.0)); u = np.cumsum(1 + bend * (w - w.mean())); u = np.clip(u - u[0], 0, len(x) - 1); return np.interp(u, np.arange(len(x)), x) * db(deep * (g - .3))
@part("horns")
def horns():
    """Hollow plants on the cliff edges, blown by the wind. Their voice is wind singing in a hollow building: its pitch climbs and falls with every gust. Slowed to about two fifths it is as low as a horn two metres long.
    Two of them stand side by side and are 1 % out of tune with each other, so they beat slowly. Under them the hollow breath of big clay urns in a gale."""
    H, taken = grown("horn")[0], []
    def spot(x, y, up=1.2): i = next(i for i in np.argsort(np.hypot(H[:, 0] - x, H[:, 1] - y)) if i not in taken); taken.append(i); return float(H[i, 0]), float(H[i, 1]), float(H[i, 2]) + up      # the horn that really stands nearest to this place
    near, s1, s2, s3 = spot(8.8, 10.7), spot(18.2, 25.0), spot(23.6, 38.8), spot(20.4, 33.3); nearer = (*near[:2], near[2] + .4); sink = [(-1, 0), (B["edge"], 0), (B["foot"], -2), (13, -2), (18, -2), (RIM, -4), (LEAN, -9), (TOUCH, -16), (26, -20)]; swell = lambda late, k=1.2: both(both(sink, gust(k, late)), LULL); near_ = dict(ref=14.0, near=5, far=.6)
    def sing(a, r, ch="L", lo=52): return norm(fade(eq(lean(vari(load("resonant_space", a, 27.6 * r, ch), r)), (30, -40), (lo, -10), (1.4 * lo, 0), (500, 0), (900, -4), (2000, -14), (6000, -34)), .5, .5))
    put(alive(sing(78.0, .42), 0, 2.5, .003), T0, near, -34, env_=swell(.3), **near_); put(alive(sing(78.0, .4158, "R"), .1, 2.5, .003), T0, nearer, -35, env_=swell(.3), **near_); mark("near horn")
    urn = lambda k, a, n, ch, r: norm(fade(eq(vari(load(k, a, n, ch), r), (30, -36), (60, -12), (80, -3), (110, 0), (400, 3), (700, 2), (1200, -2), (2500, -10), (8000, -26)), .5, .5))
    put(alive(urn("urn_big", 23.0, 27.5 * .86, "L", .86), 2, 6.0, .004), T0, near, -37.5, env_=swell(.3, 1.6), **near_); put(alive(urn("urns_gale", 28.5, 15.3, "L", 1.0), 1), T0, nearer, -40, env_=swell(.3, 1.6), **near_); put(alive(urn("urns_gale", 61.5, 13.0, "L", 1.0), 3), 13.4, nearer, -40, env_=swell(.3, 1.6), **near_); mark("its hollow breath")
    for p, a, r, ch, g, late in ((s1, 114.6, .36, "L", -36.5, .9), (s2, 26.0, .50, "R", -39.5, 1.4), (s3, 157.0, .39, "R", -40, 1.2)): put(alive(sing(a, r, ch, 46), a % 7, 2.5, .003), T0, p, g, ref=math.dist(p, (0, 0, 2.8)), near=5, far=.6, env_=swell(late))
    mark("horns on the spur")
    for p, a, r, ch, g, late, rf in ((nearer, 150.0, .62, "L", -37, .3, 14), (s1, 95.6, .60, "R", -39.5, .9, 30)): put(alive(sing(a, r, ch, 110), a % 5, 3.0, .003), T0, p, g, ref=rf, near=5, far=.6, env_=swell(late, 1.5))      # smaller ones between them: what a phone's speaker has left of all this
    mark("smaller horns")
    for (x, y, z), a, r, d, g, late in ((spot(-77.7, 103.8), 40.0, .36, "L", -39, 1.5), (spot(-91.0, 104.2), 186.0, .37, "R", -40, 1.8), (spot(-42.6, 189.9), 98.5, .34, "L", -41, 2.6), (spot(82.4, 148.1), 14.5, .38, "R", -41, 2.0), (spot(161.7, 159.2), 160.0, .35, "L", -41, 3.0), (spot(-110.3, 115.4), 5.0, .55, "L", -43, 1.9), (spot(73.2, 194.2), 50.0, .50, "R", -43, 2.4)):
        p = (x, y, z); d0 = math.dist(p, (0, 0, 2.8)); put(alive(sing(a, r, d), a % 6, 2.0, .002), T0 - d0 / C, p, g, ref=d0, near=20, env_=swell(late, 1.3))
    mark("far cliffs")

# ================================================================== water
@part("water")
def water():
    """The river seventy metres off and the steps it falls down, out to two kilometres. They look frozen, but they are running now."""
    air = lambda x, d: eq(x, (40, -20), (90, -7), (200, -2), (500, -.002 * d), (1000, 1 - .006 * d), (2000, 2 - .016 * d), (4000, 2 - .045 * d), (8000, -.12 * d), (16000, -.3 * d))
    for x, y, a, g in ((18, 68, 5.0, 0), (-18, 77, 20.0, -1), (52, 69, 31.0, -1), (-42, 94, 12.0, -2)): d = math.hypot(x, y); put(norm(air(load("falls_close", a, 27.3, "L" if x > 0 else "R"), d)), T0 - d / C, (x, y, -8), -45 + g, ref=d, near=20, env_=both([(-1, 0), (RIM - .4, 0), (LEAN, -5), (TOUCH, -9), (26, -10)], LULL))
    mark("river")
    for x, y, z, a, g in ((22, 190, -12, 9.0, 0), (31, 262, -18, 22.0, -1), (47, 400, -24, 28.5, -1), (78, 700, -40, 14.0, -3), (124, 1100, -60, 27.0, -5)): d = math.hypot(x, y); put(norm(air(load("falls_small", a, 27.3, "L" if a < 20 else "R"), d)), T0 - d / C, (x, y, z), -38.5 + g, ref=d, near=60, env_=both([(-1, 0), (2, 1.5), (5, -1), (7, 0), (B["foot"], -4), (15, -4), (RIM, -9), (LEAN, -16), (26, -22)], LULL))
    mark("falls")

# ================================================================== our own breath
def breaths():
    """(from, to, True when in) out of the breathing the picture has."""
    b, t = path.BREATH, path.T; d = np.gradient(b, t); s = np.where(d > .10, 1, np.where(d < -.10, -1, 0)); e = np.flatnonzero(np.diff(s)); o = []
    for i, j in zip(e, np.r_[e[1:], len(t) - 1]):
        if s[i + 1] and t[j] - t[i] > .15 and t[j] > T0 and t[i] < LEN + .2: o.append((t[i + 1], t[j], s[i + 1] > 0))
    return o
@part("breath")
def breath():
    """Close and inside: most of it comes through bone and is dull; only a little goes round through the air. At the pool the water sends it back, sooner and sooner. From the touch on it is held."""
    slow_in, slow_out = (.262, 1.14), (1.395, 2.50); IN = [(9.70, 10.24), (8.00, 8.50), (4.36, 4.98), (11.40, 11.90), (13.22, 13.72), (17.18, 17.54), (6.26, 6.72)]; OUT = [(15.28, 15.78), (10.58, 11.06), (14.46, 14.96), (12.46, 13.12), (13.22, 13.72), (8.58, 8.96)]; ki = ko = 0
    for a, b, inn in breaths():
        effort = float(np.interp((a + b) / 2, path.T, path.work)); near_water = float(np.interp((a + b) / 2, [RIM, LEAN + .6], [0, 1])); hold = abs(a - PASS) < .9 and inn and b - a < .6; L = b - a
        if a > TOUCH - .45 and not inn: continue                                           # nothing goes out under water
        calm_ = effort < .25 or a > RIM - .8
        if calm_: s = slow_in if inn else slow_out; key = "horse_breath1"
        else: key = "horse_breath3"; s = (IN[ki % len(IN)] if inn else OUT[ko % len(OUT)]); ki += inn; ko += not inn
        r = float(np.clip((s[1] - s[0]) / (L * 1.04), .40, 1.05)); second = calm_ and 4.4 < a < 8.0; x = cut(key, *s, lo=80, hum=60 if key == "horse_breath3" else 0, r=r, fi=.05 * L, fo=.22 * L); x = norm(calm(x, .7, 21 / r)) if calm_ else x; n = len(x)
        if second:                                                                         # not the same breath twice: turned round, with a stretch of another one in it
            y = cut("horse_breath3", *((8.00, 8.50) if inn else (4.36, 4.98)), lo=80, hum=60, r=(.50 if inn else .62) / (L * 1.04), fi=.2, fo=.4); y = np.pad(y, (0, max(0, n - len(y))))[:n]; x = .75 * norm(x[::-1] if inn else vari(x, 1.07)[:n] if len(vari(x, 1.07)) >= n else np.pad(vari(x, 1.07), (0, n - len(vari(x, 1.07))))) + .6 * norm(y)
        u = np.arange(n) / n; x = norm(x * (np.sin(np.pi * np.clip(u * 1.02, 0, 1) ** (.80 if inn else .55)) ** .55))
        lift = 5.0 * effort + (4.0 if hold else 0) + (1.0 if abs(a - 15.2) < .3 else 0); bone = norm(eq(x, (60, -18), (120, -4), (350, 2 if not inn else 0), (900, -4), (2000, -13), (5000, -30))); air = norm(eq(x, (150, -24), (400, -8), (900, 0), (3000, 3 if inn else 0), (6000, -3), (12000, -16))); g = (-34.0 if inn else -31.0) + lift - 3.5 * near_water
        inside(bone, a, g); inside(air, a, g - 9.0 + 5.0 * near_water, .12 if inn else -.12)
        if near_water > .1:                                                                # the water answers, from below, later the higher we are
            t = a + np.arange(n) / SR; h = np.interp(t, CG, np.maximum(EAR[:, 2] - .10 - plan.WATER, .03)); src = np.arange(n) - 2 * h / C * SR; j = np.clip(src, 0, n - 2); k = j.astype(int); w = j - k; y = eq(air, (300, -6), (900, 0), (5000, -4), (12000, -18)); y = (y[k] * (1 - w) + y[k + 1] * w) * (.16 / (.16 + 2 * h)); inside(y, a, g - 6.0 + 5.0 * near_water)
        mark(f"{'in ' if inn else 'out'} {a:.2f}-{b:.2f} x{r:.2f}")

# ================================================================== our steps
SOIL = [("dirt_dig", 1.95), ("dirt_dig", 2.31), ("dirt_dig", 4.02), ("trail_dirt", 5.35), ("trail_dirt", 7.88), ("dirt_dig", 1.33), ("trail_dirt", 11.55), ("dirt_dig", 3.70)]
def places():
    o = []
    for k, t in enumerate(LAND): s = "RL"[k % 2]; w = [p for p in path.PLANT[s] if abs(p[0] - t) < 1e-6][0][2]; o.append((t, float(w[0]), float(w[1]), float(path.ground(*w)), float(path.at(path.STEEP, t)), float(path.at(path.PACE, t))))
    return o
OURS = 0.5
@part("steps")
def steps():
    """Big soft feet and a heavy body. On the ledge: dry clay plates that tick. Down the gap: stones that shift. Then wet, torn clay."""
    Q = places(); th = [hit(k, t, .15, pre=.06, look=.06, tail=.6, lo=45, hi=1400, r=.74) for k, t in THUDS]; so = [hit(k, t, .24, lo=200, hi=10000, r=.86) for k, t in SOIL]
    shard = grains("pottery", 4.5, 5.6, 9, .05, lo=700, hi=11000) + grains("pottery", 8.0, 8.9, 7, .05, lo=700, hi=11000) + grains("pottery", 13.2, 14.6, 9, .045, lo=700, hi=11000) + grains("pottery", 2.4, 2.8, 2, .05, lo=700, hi=11000)
    stone = [hit("stone_stone", t, .22, lo=160, hi=8000, r=.85) for t in (.15, 2.6, 4.5, 6.65)] + [hit("rocks_fall", t, .24, lo=200, hi=9000, r=.9) for t in (13.0, 14.4, 19.2)]
    wet = [hit("mud_walk", t, .30, pre=.12, look=.16, ch="L", lo=350, hi=12000, r=.85) for t in (4.35, 5.95, 6.52, 7.35, 7.82, 9.12, 12.58)]; plop = [hit("mudpots", t, .24, lo=110, hi=4000, r=r) for t, r in ((11.35, .85), (12.32, .78), (12.62, .9), (15.35, .8), (16.25, .76), (18.48, .85), (20.55, .78), (23.55, .8))]
    for k, (t, x, y, z, steep, pace) in enumerate(Q):
        w = max(pace / 3.35 * (1 + .35 * steep), .35); mud = float(np.interp(y, [18.4, 20.3, 22.6, 23.2, 25.0, 26.4, 28.5, 29.5], [0, .25, .6, 1, 1, .6, .45, .75])) if t > PASS else (.25 if z < -5.5 else 0); g = 20 * math.log10(w); side = .35 if k % 2 == 0 else -.35; r = np.random.default_rng(100 + k); j = lambda L: L[int(r.integers(len(L)))]; a = th[k % len(th)]; p = (x, y, z)
        later = -2.5 if t > PASS else 0; inside(band(a, 40, 160, 2), t, -33.0 + g + later, side * .4); put(a, t, p, -12.5 + g - 1.5 * mud + later); put(so[k % len(so)], t + .004, p, -13.0 + g - 4 * mud); put(so[(k * 3 + 1) % len(so)], t + .06 + .02 * r.random(), p, -19 + g - 4 * mud)      # heel, then the broad toes
        if z > -5.9:                                                                          # clay plates
            for _ in range(int(4 + 5 * steep + r.integers(3))): q = r.gamma(2.0, .035 + .05 * steep); put(j(shard), t + q, (x + r.normal(0, .25), y + r.normal(0, .25) - .1, z - .3 * steep * q * 4), -22 - 9 * r.random() + g * .6)
        if steep > .3 or (0 < 8.0 - t < .1):
            for _ in range(int(2 + 3 * steep)): q = .02 + r.gamma(2.0, .07); put(j(stone), t + q, (x + r.normal(0, .5), y + r.normal(.3, .4), z - .4), -20 - 8 * r.random() + g)
        if mud > .2:
            m = 7 * math.log2(mud + .4); put(j(wet), t - .008, p, -14.5 + m + g); put(j(plop), t + .02, p, -18.5 + m + g)
        if y > 11: walls(a, t, p, -16 + g)
        if k in (4, 10, 16, 23): mark(f"steps to {t:.1f} s")
    P, size = grown("clencher"); done = np.zeros(len(P), bool); r = np.random.default_rng(12)
    for t, x, y, z, steep, pace in Q:                                                          # clenchers feel every foot: a small ripple runs out from each step, until the big one comes
        if z > -5 or t > B["stop"] - 1.1: continue
        d = np.hypot(P[:, 0] - x, P[:, 1] - y); hit_ = (d < 2.6) & ~done & (P[:, 1] < STANDP[1] - 1.0) & (r.random(len(P)) < np.exp(-(d / 1.8) ** 2)); done |= hit_
        for i in np.flatnonzero(hit_): shut(P[i], size[i], t - .06 + d[i] / 5.5 + .05 * r.random(), r, OURS)
    mark("clenchers round our feet"); r = np.random.default_rng(77); scuff = [hit("trail_dirt", t, .16, lo=260, hi=8000, r=.9) for t in (5.35, 7.88, 14.1)] + [hit("dirt_dig", t, .14, lo=300, hi=8000, r=.85) for t in (2.31, 3.70)]
    for s in "RL":
        for a, b, w in path.PLANT[s]:                                                          # every foot as it leaves the ground: a scuff, or the wet clay lets go
            if not 0 < b < 30: continue
            p = (float(w[0]), float(w[1]), float(path.ground(*w))); mud = float(np.interp(p[1], [18.4, 20.3, 22.6, 23.2, 25.0, 26.4, 28.5, 29.5], [0, .25, .6, 1, 1, .6, .45, .75])) if b > PASS else 0; put(scuff[int(r.integers(5))], b, p, -21 - 5 * mud - 3 * r.random(), near=1.2)
            if mud > .2: m = 7 * math.log2(mud + .4); put(wet[int(r.integers(len(wet)))], b, p, -18 + m); put(plop[int(r.integers(len(plop)))], b + .025, p, -20 + m)
    mark("feet lifting"); e, f = B["edge"], B["foot"]; put(expand(cut("dirt_fall", 2.0, 5.2, lo=300, hi=10000, hum=60, hiss=10, r=.86, fi=.25, fo=.9), .8), e + .1, lambda t: np.stack([.7 + 0 * t, np.interp(t, [e, f], [7.2, 9.6]), np.interp(t, [e, f], [-1.5, -4.8])], 1), -24)
    put(expand(cut("climb_dirt", 26.6, 29.6, lo=300, hi=9000, r=.9, fi=.2, fo=.8), .8), e + .75, (-.6, 8.6, -3.0), -25); mark("earth running down")
    for n, t in (("R", LEAN - .34), ("L", LEAN - .19)): p = plan.RIM_HANDS[n]; put(hit("trail_dirt", 14.1, .20, lo=150, hi=4500, r=.85), t, p, -25, ring=False); put(hit("mud_walk", 9.12, .22, ch="L", lo=500, hi=9000, r=.9), t + .02, p, -31, ring=False); inside(band(th[1], 40, 160), t, -44, .3 if n == "R" else -.3)      # hands on the two stones
    mark("hands on stones")

# ================================================================== small things near us
FLY = np.load(HERE / "flyers.npz") if (HERE / "flyers.npz").exists() else None
def follow(P, clock="t"):
    """A path out of flyers.npz as a function of time."""
    t = FLY[clock].astype(float); P = P.astype(float); return lambda te: np.stack([np.interp(te, t, P[:, i]) for i in range(3)], 1)
def steady(x, ms=110.0):
    """Takes the swell of the original fly-past out of it: near and far now come from where it really is."""
    e = env(x, ms); return norm(x / np.maximum(e, .08 * e.max()))
def comb(x, f0, wide=34.0, deep=9.0):
    """Leans on the hum of a swarm (f0 and what rings above it) and lets the wood it was recorded in sink back."""
    return dsp._gain(x, lambda f: db(-deep * (1 - np.exp(-(((f + f0 / 2) % f0 - f0 / 2) / (wide * (1 + f / 2500))) ** 2)) * np.clip((3200 - f) / 1200, 0, 1)))
@dsp.lru_cache(1)
def flaps():
    """Single wing beats of real birds, without the crispness of feathers: these hands are skin. The hard ones for the way down, dull ones for the way up."""
    T = [("bird_light", t, 1.0) for t in (12.372, 13.695, 13.823, 14.010, 14.160)] + [("bird_wings", t, 1.28) for t in (1.452, 1.575, 1.702, 1.948, 2.193, 2.575, 18.673, 18.945, 19.080, 19.213, 19.345)]; D = [die(hit(k, t, .085, pre=.035, look=.03, lo=190, hi=5200, r=r, tail=.6), 34, .010) for k, t, r in T]; return [band(d, 200, 1500) for d in D[::2]], D
@part("small")
def small():
    K = [HAND["start"], HAND["up"], HAND["down"], HAND["gone"]]; wrist = lambda t: eye(t) + np.stack([np.interp(t, K, [.42, .62, .62, .42]), np.interp(t, K, [.05, .74, .74, .05]), np.interp(t, K, [-1.6, -.12, -.12, -1.6])], 1); u, d = HAND["up"], HAND["down"]
    bead = grains("pottery", 13.6, 17.8, 14, .05, lo=1200, hi=12000, r=1.25); bone = grains("nutshells", 14.4, 16.2, 6, .04, lo=900, hi=9000, r=1.1)
    for t, g, L in ((u - .62, -5, bead), (u - .53, -9, bone), (u - .34, -7, bead), (u - .05, 0, bead), (u + .01, -5, bone), (u + .08, -9, bead), (u + 1.15, -9, bead), (u + 2.33, -10, bone), (d + .08, -4, bead), (d + .19, -8, bone), (d + .45, -2, bead), (d + .51, -8, bead)): put(L[int(rng.integers(len(L)))], t, wrist, -26 + g)
    C_ = plan.HAND_CURL; shut = next(q[0] for q, w in zip(C_, C_[1:]) if w[1] - q[1] > .5); opens = next(q[0] for q, w in zip(C_, C_[1:]) if q[1] - w[1] > .4)
    for t, a, r, g in ((shut, 14.4, 1.2, -35), (shut + .19, 17.45, 1.3, -38), (opens + .03, 17.9, 1.15, -39)): put(expand(cut("leather", a, a + .42, lo=200, hi=7000, hum=50, r=r, hiss=8, fi=.04, fo=.2), .7), t, wrist, g)      # skin and tendons when it shuts and opens
    mark("beads, bone ring, fist"); a, b = B["edge"] + .22, B["edge"] + 1.02
    # the beards: since we lean away from the rock (22 Dec) they no longer go over the face. They pass half a metre from the right ear at 9.4 to 9.8 s, and a few slide over the back of the neck at 9.9 to 10.4
    for d, k0, x, y, z, g in ((.80, 9.45, (.55, .50), (.45, -.50), (.10, .22), -32), (1.36, 12.65, (.24, .06), (-.10, -.30), (.02, .16), -34)):
        a_ = B["edge"] + d; put(cut("leaves_twigs", k0, k0 + .95, lo=250, hi=5200, r=.92, hiss=8, fi=.18, fo=.4), a_, lambda t, a_=a_, x=x, y=y, z=z: eye(t) + np.stack([np.interp(t, [a_, a_ + 1.0], x), np.interp(t, [a_, a_ + 1.0], y), np.interp(t, [a_, a_ + 1.0], z)], 1), g, near=.3, ref=.35)
    put(cut("mud_walk", 3.6, 5.6, ch="R", lo=700, hi=9000, r=.85, fi=.2, fo=.5), B["edge"] + .85, lambda t: eye(t) + np.array([.50, .0, .1]), -37, near=.3, ref=.35); mark("wet threads")
    dr = grains("drips_melt", 34.6, 42.0, 22, .07, lo=350, hi=11000, ch="L", gap=.12) + grains("drips_melt", 30.0, 40.0, 22, .07, lo=350, hi=11000, ch="R", gap=.12)
    for t, x, y, z in FLY["drop"].astype(float): put(dr[int(rng.integers(len(dr)))], t, (x, y, z), -22 - 9 * rng.random())
    q = np.random.default_rng(41)
    for _ in range(46): t, x = q.uniform(.5, 15.0), q.uniform(-7, 9); put(dr[int(q.integers(len(dr)))], t, (x, 10.8 + q.normal(0, .5) - 2.4 * math.exp(-((x - 1) / 1.6) ** 2), FLOOR), -13 - 9 * q.random(), near=1.2, env_=[(B["go"], -9), (B["edge"] + 1, 0)])      # the beards along the wall drip all the time; from above we hear them round the edge
    mark("their drops"); up_, down_ = flaps(); q = np.random.default_rng(60)
    def wings(t, k, pos, g, size):
        """One beat: the open hands come down, and half a beat before that they went up, softer."""
        if k < .12: return
        r = q.uniform(.94, 1.06) / size ** .5; g = g + 9 * math.log10(max(k, .1)) - 3.5 * q.random(); put(vari(down_[int(q.integers(len(down_)))], r), t - .020 + q.normal(0, .003), pos, g, near=.45, wide=1.3); put(vari(up_[int(q.integers(len(up_)))], r), t - .074 + q.normal(0, .004), pos, g - 8, near=.45, wide=1.3)
    for w, t, k in FLY["flap"].astype(float):
        p = follow(FLY["flyer"][int(w)])
        if np.linalg.norm(p(np.array([t])) - eye(np.array([t]))) < 11: wings(t, k, p, -16.5, float(FLY["flyer_size"][int(w)]))
    mark("wings of the flyers"); p = follow(FLY["fast"]); OFF = -200      # the fast one is no longer in the picture (22 Dec), so it is silent too; -18.5 and -22 bring it back
    for t, k in FLY["fast_flap"].astype(float):
        if t < 12.32: wings(t, max(k, .8), p, OFF, 1.2)
    put(cut("bird_light", 8.30, 9.06, lo=260, hi=8000, r=1.0, fi=.34, fo=.30), 11.90, p, OFF, near=.45, wide=1.3); mark("the fast one, right ear")      # past our right ear before it can be seen
    wing = steady(band(load("bee", .22, 2.4, 1), 150, 7000)); long_ = np.concatenate([wing[:-4800], wing[-4800:] * np.linspace(1, 0, 4800) + wing[::-1][:4800] * np.linspace(0, 1, 4800), wing[::-1][4800:]])
    for k, ((t, d), z) in enumerate(zip(FLY["gnat_near"].astype(float), FLY["gnat_size"].astype(float))):      # single gnats, thin and close
        if k < 6: x = vari(long_ if k % 2 else long_[::-1], 1.34 / z ** .5 * (1, 1.06, .95, 1.1, .9, 1.02)[k]); n = len(x) / SR / 2; put(norm(fade(x, .6, .6)), t - n, follow(FLY["gnat"][k]), -34, near=.4, env_=[(PASS - .6, 0), (PASS + .1, -20), (PASS + 1.8, -20), (PASS + 2.6, 0)])
    t0 = 4.02; w0 = wrist(np.array([t0]))[0]; put(norm(fade(vari(wing, 1.22), .012, .9)), t0, lambda te: w0 + np.outer(np.maximum(te - t0 - .16 * (1 - np.exp(-np.maximum(te - t0, 0) / .16)), 0), (.77, -.04, 1.06)), -33, near=.4)      # the gnat that sat on our forearm (air/api.py, Rider)
    mark("gnats near us")
    for k, a0, r, g in ((1, 1.0, 1.0, -36), (0, 27.0, .93, -37), (2, 14.0, 1.05, -36), (3, 40.0, .97, -37)):                                 # clouds of them over the giants
        if k >= len(FLY["veil"]): continue
        c = FLY["veil"][k]; x = load("flies", a0, 26.0 * r + .5, "LR"[k % 2]); put(norm(fade(comb(eq(x, (60, -40), (150, -18), (230, 0), (2000, 2), (5000, -4), (9000, -20)), 252.0), .3, .3)[:int(26 * SR)] if r == 1 else norm(fade(vari(comb(eq(x, (60, -40), (150, -18), (230, 0), (2000, 2), (5000, -4), (9000, -20)), 252.0), r), .3, .3))), T0, follow(c, "veil_t"), g, ref=6, near=3, env_=[(PASS - .5, 0), (PASS + .3, -20), (PASS + 2.6, -14), (PASS + 5, -8)])
    mark("clouds over the giants"); ant = grains("ants", 23.0, 31.0, 30, .03, lo=900, hi=12000)
    for i in range(34): t = rng.uniform(10.3, 13.0) if i < 22 else rng.uniform(15.6, 20.4); e = eye(np.array([t]))[0]; put(ant[int(rng.integers(len(ant)))], t, (e[0] + rng.normal(0, 1.6), e[1] + rng.uniform(0, 3), FLOOR + .1), -26 - 8 * rng.random())
    push = [hit("trail_dirt", t, .11, lo=350, hi=8000, r=r, tail=.7) for t, r in ((14.1, 1.5), (14.1, 1.7))] + [hit("dirt_dig", t, .10, lo=450, hi=8000, r=1.45, tail=.75) for t in (2.90, 4.03, 4.48)]; pat = [die(hit("sandbags", t, .12, lo=130, hi=2600, r=1.7), 26) for t in (6.42, 7.13)]; claw = grains("ants", 23.0, 31.0, 14, .03, lo=900, hi=12000, r=.9)
    for t, x, y, z, size, land, high in FLY["leap"].astype(float):      # hoppers: long hind feet push off, all four come down
        at = (x, y, z + .02); high = min(high, .5)
        if land: put(pat[int(q.integers(2))], t, at, -20 + 6 * high); [put(claw[int(q.integers(len(claw)))], t + d, at, -25 - 4 * q.random()) for d in (.004, .021, .038)]
        else: put(push[int(q.integers(len(push)))], t, at, -18 + 8 * high)
    mark("hoppers")
    for t, x, y, z, size in FLY["tread"].astype(float):      # six small hard feet, three at a time
        if np.linalg.norm(eye(np.array([t]))[0] - (x, y, z)) < 5: [put(ant[int(q.integers(len(ant)))], t + d + .01 * q.random(), (x, y, z), -33 + 4 * math.log2(size) - 5 * q.random(), near=.4) for d in (0, .028, .05)]
    mark("small feet"); drop = hit("animal_drinks", 12.52, .15, pre=.04, look=.05, lo=500, hi=9000, r=.80); t = LEAN - .62; put(drop, t, (4.3, 32.4, plan.WATER), -14, ring=False); put(band(drop, 300, 2500), t + .021, (6.4, 33.0, plan.WATER), -20, ring=False); mark("one drop")
    tiny = [hit("drips_cave", t, .05, pre=.03, look=.04, lo=900, hi=9000, r=r) for t, r in ((7.85, 1.0), (9.83, .8))] + [hit("animal_drinks", t, .06, pre=.03, look=.03, lo=700, hi=7000, r=.9) for t in (12.95, 13.12)]
    for i, (t, x, y, g) in enumerate(((21.45, 1.5, 30.5, -4), (22.18, 4.6, 31.1, 0), (22.62, 1.9, 31.6, -5), (22.97, 5.2, 32.4, -2), (23.78, 1.6, 30.9, -1), (24.03, 4.4, 30.7, -6))): put(tiny[i % 4], t, (x, y, plan.WATER + .05), -29 + g, near=.4, ring=False)
    mark("wet clay at the rim")
    # our mouth on the water: it touches, one lap, one swallow, and that is the end
    kiss = hit("animal_drinks", 11.34, .15, pre=.03, look=.05, lo=250, hi=6000, r=.80); lap = cut("animal_drinks", 15.38, 15.62, lo=170, hi=8000, hum=60, hiss=10, fi=.01, fo=.10, r=.84); tongue = hit("leopard_drink", 152.46, .07, pre=.05, look=.05, lo=230, hi=3400, r=.80); gulp = hit("animal_drinks", 16.27, .20, pre=.05, look=.06, lo=70, hi=2600, r=.72); lips = (float(eye(TOUCH)[0]), float(eye(TOUCH)[1]) + .32, plan.WATER); put(kiss, TOUCH + .01, lips, -28, near=.3, ref=.35, ring=False); inside(band(kiss, None, 1500), TOUCH + .01, -33); put(lap, TOUCH + .13, lips, -30, near=.3, ref=.35, ring=False); inside(lap, TOUCH + .13, -28, -.1); inside(tongue, TOUCH + .185, -29, .1); inside(eq(gulp, (70, 0), (200, 2), (500, 0), (1200, -9), (2600, -20)), TOUCH + .44, -21); mark("touch, lap, swallow")

# ================================================================== the herd
GI = dsp.json.loads((HERE / "giants.json").read_text(encoding="utf-8")); AT = {n: {k: tuple(v) for k, v in p.items()} for n, p in GI["places"].items()}      # where the giants are, and when each does what: change it there
def off(p, t): return max(float(np.linalg.norm(eye(t) - np.array(p))), 2.0)
@part("herd")
def herd():
    """Heavy living animals: lungs, a throat, a mouth that tears and chews, joints under a lot of weight. Their steps are a stem of their own."""
    rip = lambda k, r, w=1.8: expand(cut("cow_graze", k - .28, k + .62, ch=1, lo=300, hi=7000, hiss=14, r=r, fi=.04, fo=.25), w); RIPS = [15.35, 7.60, 18.30, 19.95, 24.30, 21.05, 22.35]
    def strip(t, mouth, g, n=7, long=1.25, seed=0):
        """One pull of the lips along a stalk: many small tears, the leaves rushing with them."""
        q = np.random.default_rng(seed); T = np.sort(q.random(n) ** .8) * long
        for i, d in enumerate(T): u = d / long; put(rip(RIPS[(i * 3 + seed) % 7], q.uniform(.78, 1.05)), t + d, mouth, g - 2 + 4 * math.sin(math.pi * min(u + .15, 1)) - 3 * q.random(), ref=18, near=5, far=.8)
        put(expand(cut("corn_stalks", 15.2 + 2.2 * (seed % 2), 17.4 + 2.2 * (seed % 2), ch="R", lo=500, hi=11000, r=.95, fi=.35, fo=.8), .7), t - .15, mouth, g - 1, ref=18, near=5, far=.8); put(expand(cut("leaves_twigs", 5.55, 7.0, lo=400, hi=9500, hiss=8, r=.85, fi=.1, fo=.5), .7), t + .25, mouth, g - 4, ref=18, near=5, far=.8)
    for i, q in enumerate(GI["strips leaves"]): strip(q["at"], AT[q["who"]]["mouth"], -31 + q["dB"], q["bites"], q["long"], i)
    mark("leaves torn off")
    def tear(t, mouth, g, hi=None):
        """It pulls until a hank of wet beards gives: fibre by fibre, then all at once; they swing back, it chews on them, drops come down."""
        q = np.random.default_rng(int(t * 10)); soft = (lambda x: band(x, None, hi)) if hi else (lambda x: x); near_ = dict(ref=4, near=2)
        put(soft(cut("leaves_twigs", 14.42, 16.15, lo=140, hi=9000, r=.72, fi=.05, fo=.5)), t - 1.38, mouth, g, **near_)      # a real handful being torn: single snaps, then all of it 1 s in
        for d, k, r, v in ((-.31, 19.81, .72, -8), (-.17, 20.98, .66, -4), (-.05, 18.44, .60, -1), (.02, 15.93, .52, 1), (.10, 21.55, .64, -4), (.27, 20.43, .7, -8)): put(soft(hit("corn_stalks", k, .20, ch="R", lo=170, hi=9000, r=r)), t + d, mouth, g + 3 + v, **near_)      # the thick ones
        for d, k, r, v in ((-.16, 19.95, .60, -6), (-.02, 15.35, .52, -5)): put(soft(hit("cow_graze", k, .30, pre=.10, look=.12, lo=170, hi=8000, r=r)), t + d, mouth, g + 3 + v, **near_)
        put(soft(squ(5.95, .62)), t - .03, mouth, g + 1, **near_); put(soft(cut("leaves_twigs", 9.45, 10.5, lo=180, hi=6000, hiss=8, r=.62, fi=.05, fo=.8)), t + .10, tuple(np.add(mouth, (.2, -1.4, .3))), g - 7, **near_)
        for d, k, r, v in ((.62, 7.35, .55, -4), (1.05, 9.12, .5, -7), (1.60, 5.95, .52, -8)): put(soft(squ(k, r)), t + d, mouth, g + v, **near_)      # wet in its mouth
        if hi: return
        for a, b, r, d, v in ((73.3, 74.6, .72, -2.30, -33), (12.0, 13.0, .78, -1.30, -30)): put(cut("tree_bass", a, b, lo=110, hi=6000, r=r, fi=.25, fo=.4, n=1), t + d, mouth, v, ref=4, near=2)      # strained before they give
        drop = grains("drips_melt", 34.6, 42.0, 22, .07, lo=350, hi=11000, ch="L", gap=.12); q = np.random.default_rng(9)
        for i in range(16): put(drop[int(q.integers(len(drop)))], t + .95 + 1.5 * q.random() ** 1.6, (mouth[0] + q.normal(0, .6), mouth[1] + q.normal(-.2, .6), FLOOR), -21 - 9 * q.random(), near=1.5)
    for q in GI["tears beards"]: tear(q["at"], AT[q["who"]]["mouth"], *((-19.0 + q["dB"], 2300) if q["behind the ledge"] else (-22.5 + q["dB"],)))      # from behind the edge of the ledge it is dull
    mark("beards torn off the wall"); CUD = [19.95, 21.05, 22.35, 25.75, 16.95, 28.55, 24.30, 13.20, 21.05]
    for w, q in enumerate(GI["chews"]):
        m = AT[q["who"]]["mouth"]; d0 = off(m, 0)
        for i, t in enumerate(np.arange(q["from"], q["to"], q["every"])): put(fade(band(rip(CUD[(i * (1 + w) + 4 * w) % 9], .55 + .05 * w), None, 2400 + 400 * w), .45, .7), t + .06 * math.sin(i * 2.3), m, (-35 if t > 9.8 else -38) + q["dB"] - (i % 3), ref=min(d0, 18), near=4, far=.7)
    mark("chewing"); GROWL = [(26.15, 28.2), (20.3, 21.9), (23.0, 25.0), (26.15, 28.2), (6.0, 7.45)]
    for i, q in enumerate(GI["chest tones"]):                                                 # a very low tone in the chest, felt more than heard, and what of it comes up the throat
        a, b = GROWL[i % 5]; r = (b - a) / q["long"]; c, m = AT[q["who"]]["chest"], AT[q["who"]]["mouth"]; t = q["at"]; put(cut("bison_rut3", a, b, lo=42, hi=600, r=r, fi=.25, fo=.7, n=1), t, c, -31 + q["dB"], ref=off(c, t), near=3, far=.8); put(cut("bison_rut3", a, b, lo=95, hi=900, r=min(1.55 * r, .72), fi=.3, fo=.8, n=1), t + .15, tuple((np.array(c) + m) / 2), THROAT + q["dB"], ref=off(c, t), near=3, far=.8)
        if off(c, t) < 11: inside(cut("bison_rut3", a, b, lo=30, hi=90, r=r, fi=.25, fo=.7), t + .03, -42 + q["dB"], -.5 if c[0] < 0 else .5)
    mark("chest tones")
    # breath of the giants: seconds long
    def swell_(x, inn): u = np.arange(len(x)) / len(x); return x * (np.sin(np.pi * u ** (1.25 if inn else .42)) ** (1.1 if inn else 1.4) + .04)
    CAVE = [8.6, 35.2, 48.5, 17.2, 78.5, 85.2, 53.0]
    for i, q in enumerate(GI["breaths"]):
        s = (.262, 1.14) if q["in"] else (1.395, 2.5); r = (s[1] - s[0]) / q["long"]; a = AT[q["who"]]; big = norm(eq(swell_(calm(cut("horse_breath1", *s, lo=90, hi=2600, r=r, fi=.15, fo=.5, n=1), .6, 21 / r, 160 / r), q["in"]), (60, -14), (120, -6), (250, 0), (500, 3), (1200, 6), (2500, 6)))
        put(big, q["at"], a["mouth"], -26 + q["dB"], ref=7, near=3, far=.8, env_=LULL); put(swell_(cut("cave_breath", CAVE[i % 7], CAVE[i % 7] + .9 * q["long"], lo=110, hi=3000, r=.9, fi=.6, fo=1.0, n=1), q["in"]), q["at"], a["chest"], -30 + q["dB"], ref=7, near=3, far=.8, env_=LULL)
    mark("giants breathing"); CR = [(60.4, 61.2), (6.2, 7.1), (12.0, 13.0), (73.3, 74.6), (8.2, 8.7), (90.5, 91.3)]; LE = [(14.4, 15.2), (17.4, 18.3)]
    for i, q in enumerate(GI["joints and skin"]): k = q["what"] == "skin"; x = expand(cut("leather", *LE[i % 2], lo=180, hi=6000, hum=50, r=.61, hiss=8, fi=.05, fo=.3), .7) if k else cut("tree_bass", *CR[i % 6], lo=70, hi=4000, r=.6, fi=.05, fo=.3, n=1); put(x, q["at"], AT[q["who"]]["shoulder"], -29 + q["dB"], ref=8, near=2.5)
    mark("joints and skin"); sn = lambda a, b, r: expand(cut("horse_snorts", a, b, lo=90, hi=5500, hum=60, r=r, fi=.03, fo=.35), .6)
    for i, q in enumerate(GI["blows out hard"]): put(sn(*((2.52, 3.3, .56), (8.75, 9.65, .6))[i % 2]), q["at"], AT[q["who"]]["mouth"], -31 + q["dB"], ref=11, near=3)      # they did not like that
    mark("blowing out hard")
THROAT = -31.0
suck = lambda k, r: hit("mudpots", k, .30, lo=80, hi=3000, r=r); squ = lambda k, r: hit("mud_walk", k, .45, pre=.15, look=.2, ch="L", lo=260, hi=10000, r=r)
@part("giantsteps")
def giantsteps():
    """Every foot of a giant that leaves the clay or comes down on it: sound/giants.json, steps and walkers."""
    thud = [hit(k, a, .24, pre=.06, look=.06, tail=.7, lo=32, hi=700, r=.46) for k, a in THUDS[:6]]; bits = [hit("dirt_dig", t, .14, lo=130, hi=2300, r=.62) for t in (1.95, 2.31, 3.70)] + [hit("trail_dirt", t, .14, lo=130, hi=2300, r=.62) for t in (5.35, 7.88)]; r = np.random.default_rng(6); wet = lambda k, q: knock(fade(band(squ(k, q), None, 2000, 3), .012, .2))      # a foot this big makes no small ticks
    for i, q in enumerate(GI["steps"]):
        p = tuple(q["at"]) if "at" in q else AT[q["who"]][q["foot"]]; g = q["dB"]; t = q.get("up")
        if t is not None:                                                                     # the clay holds on to it, then lets go; lumps fall off
            put(wet(5.95, .52), t - .10, p, -3 + g, near=2); put(suck(12.32, .5), t, p, -2 + g, near=2); put(suck(16.25, .45), t + .16, p, -4 + g, near=2)
            for _ in range(5): put(bits[int(r.integers(5))], t + .35 + .5 * r.random(), (p[0] + r.normal(0, .4), p[1] + r.normal(0, .4), FLOOR), -15 + g - 8 * r.random(), near=2)
    mark("feet out of the clay")
    for i, q in enumerate(GI["steps"]):
        p = tuple(q["at"]) if "at" in q else AT[q["who"]][q["foot"]]; g = q["dB"]; t = q.get("down")
        if t is not None:                                                                     # the weight comes down, the ground gives, the foot sinks in
            x = thud[(i * 3 + 1) % 6]; put(x, t, p, 4 + g, near=2, far=.85); put(thud[(i * 3 + 2) % 6], t + .09, p, 0 + g, near=2, far=.85); put(wet(9.12, .6), t + .02, p, -4 + g, near=2); put(wet(7.35, .42), t + .17, p, -4 + g, near=2); put(suck(18.48, .5), t + .30, p, -8 + g, near=2); inside(band(x, 30, 90), t + .02, -33 + g)
    mark("feet put down")
    for n, q in enumerate(GI["walkers"]):                                                     # the ones who walk, far off
        h = math.radians(q["heading"]); d0 = math.hypot(*q["at"]); T = q.get("times") or np.arange(q["first"], q["until"], q["every"] / q["pace"]).tolist()
        for i, t in enumerate(T): u = q["pace"] * (t - T[0]); put(eq(thud[(i * 3 + n) % 6], (30, 0), (150, 0), (500, -8), (1500, -28)), t, (q["at"][0] + u * math.sin(h), q["at"][1] + u * math.cos(h), FLOOR), -31 + q["dB"] - 2 * (i % 2), ref=d0, near=30, env_=LULL)
    mark("the far ones walking")

# ================================================================== the runner
def runx(t): return RUN["x"] + RUN["v"] * (np.asarray(t, float) - PASS)
LUNGS = -5.0
def phase_():
    """When a stride begins, in seconds from the moment the runner is level with us. From runner/api.py, so that every blow falls when the picture has that foot on the ground."""
    f = IN / "runner" / "api.py"; m = re.search(r"^PHASE = ([\d.]+); SPLIT = PASS - ([\d.]+)", f.read_text(encoding="utf-8"), re.M) if f.exists() else None
    if not m: print("      runner/api.py does not say when a stride begins, using the last known phase")
    return -(float(m[1]) + float(m[2])) if m else -.380
PHASE = phase_()
COME = [(PASS - 4.2, -42), (PASS - 2.6, -13), (PASS - 1.4, -3), (PASS - .8, 0), (PASS + .5, 0), (PASS + .75, -8), (PASS + 1.0, -18), (PASS + 1.5, -28), (PASS + 2.2, -40), (PASS + 3.4, -55)]
def gait_():
    """Its feet: seconds between strides; for each foot when it comes down within the stride, how far ahead, how hard (dB), a hind foot or not. From runner/gait.py (T, LEGS), or the last known ones if that cannot be read."""
    try:
        import gait; q = {k: (float(g["on"]), float(g["reach"]), float(np.clip(18 * math.log10(4 * g.get("share", .25)), -4, 3)) - .5, g["hip"][1] < -.2) for k, g in gait.LEGS.items()}; return float(gait.T), q
    except Exception as e: print("      runner/gait.py cannot be read, using the last known gait:", e); return .52, dict(hL=(.000, .02, -.5, True), hR=(.034, .06, -.5, True), fR=(.264, 1.15, -.2, False), fL=(.314, 1.17, -.8, False))
def strides():
    """(time, x, how hard, hind foot) of every footfall near us."""
    T, Q = gait_(); return sorted((PASS + PHASE + n * T + on, float(runx(PASS + PHASE + n * T + on)) + reach, h, hind) for n in range(-9, 8) for on, reach, h, hind in Q.values())
@part("runner")
def runner():
    """Never seen when heard. First the ground drums, the clenchers shut ahead of it; two hind blows, a long flight, two front blows right in front of us, earth torn out; then only clods coming down."""
    y0 = RUN["y"]; S = strides(); r = np.random.default_rng(8); j = lambda L: L[int(r.integers(len(L)))]; at_ = {i: ((x, y0, FLOOR), h) for i, (t, x, h, hind) in enumerate(S)}
    paw = [die(hit("elephant_run", t, .20, pre=.05, look=.05, tail=.6, lo=40, hi=6500, r=q), 46) for t, q in ((2.11, .88), (2.915, .86), (3.19, .9), (3.52, .86), (4.16, .88), (4.45, .84), (4.61, .9), (4.87, .88), (5.19, .86))]
    deep = [die(hit(k, t, .20, pre=.06, look=.06, tail=.6, lo=34, hi=240, r=.62), 58, .025) for k, t in THUDS]; slap = [hit("dirt_dig", t, .07, lo=350, hi=6000, r=.8, tail=.8) for t in (1.95, 2.31, 3.70, 4.02)] + [hit("trail_dirt", t, .07, lo=300, hi=6000, r=.8, tail=.8) for t in (5.35, 7.88, 11.55)]
    tear = [hit("dirt_dig", t, .13, lo=450, hi=8000, r=q, tail=.75) for t, q in ((.08, .82), (2.90, .78), (3.24, .84), (4.03, .76), (4.48, .8), (1.33, .75))]; rag = [hit("mud_walk", t, .14, ch="L", lo=400, hi=8000, r=.75, tail=.75) for t in (6.52, 7.82, 9.12)] + [hit("landslide", t, .15, lo=250, hi=6000, r=.9, tail=.75) for t in (5.45, 8.35, 9.3)] + [hit("avalanche", t, .15, lo=250, hi=5000, r=.9, tail=.75) for t in (.62, 3.5)]
    for i, (t, x, k, hind) in enumerate(S): p, h = at_[i]; put(j(paw), t, p, 5.5 + h, near=3, env_=COME, wide=1.9); put(j(deep), t + .003, p, 3.5 + h, near=3, env_=COME, wide=1.9); put(j(slap), t, p, -5 + h, near=3, env_=COME, wide=1.9)
    mark("feet"); feet = BUS["runner"].copy()
    for i, (t, x, k, hind) in enumerate(S): p, h = at_[i]; push = 3.0 if hind else 0; put(j(tear), t + .070, p, -3 + h + push, near=3, env_=COME, wide=1.9); put(j(rag), t + .085 + .02 * r.random(), p, -5.5 + h + push, near=3, env_=COME, wide=1.9)      # the claws let go with the push, the hind foot hardest
    mark("torn earth")
    for i, (t, x, k, hind) in enumerate(S): p, h = at_[i]; walls(paw[(i * 5) % 9], t, p, 5 + h, near=3, env_=COME, wide=1.9)
    dry = band(BUS["runner"].mean(1), 70, 1500, 1)
    for x, y, z, g in ((-72, 107, 4, -37), (98, 116, 4, -38), (-112, 178, 20, -40), (140, 150, 20, -41)): d = math.dist((x, y, z), STANDP); put(dry * db(16.4), T0 + d / C, (x, y, z), g, ref=d, near=20)      # and long after, off the cliffs across the basin
    mark("back from the rocks")
    for i, (t, x, k, hind) in enumerate(S): p, h = at_[i]; d = math.dist(p, STANDP); late = float(np.interp(t, [q[0] for q in COME], [q[1] for q in COME])); inside(band(paw[(i * 4 + 1) % 9], 30, 105, 2), t + d / 420, -13.0 + h + 20 * 1.1 * math.log10(min(1, 6.8 / d)) + .7 * late)      # through the ground, into the legs
    mark("through the ground"); body = lambda te: np.stack([runx(te), 0 * te + y0, 0 * te + FLOOR + 1.3], 1)
    put(cut("vent_dark", 20.0, 27.0, lo=200, hi=5000, fi=.6, fo=.8), PASS - 3.4, body, 4.0, near=2.5, far=1.9, ref=1.0, env_=COME, wide=1.9); put(hit("cloth_shake", 5.0, .5, lo=90, hi=3000, r=.7, tail=.7), PASS - .10, body, 1.0, near=2.5, far=1.3); mark("body through the air")
    head = lambda te: np.stack([runx(te) + 1.9, 0 * te + y0, 0 * te + FLOOR + 1.9], 1); T, Q = gait_(); ON = min(q[0] for q in Q.values() if not q[3])
    for n, a, g in ((-3, 10.58, -3), (-2, 14.46, -2), (-1, 15.28, -1), (0, 12.46, 0), (1, 10.58, -1), (2, 14.46, -4)):      # lungs and a throat: the air is pushed out of it every time the front feet take the weight
        t = PASS + PHASE + ON + n * T + .02; put(norm(fade(calm(cut("horse_breath3", a, a + .26, lo=120, hi=5000, hum=60, r=.70, fi=.03, fo=.14), .5, 30.0), .02, .16)), t, head, LUNGS + g, near=2.5); put(norm(fade(cut("bison_rut3", 23.05 + .31 * (n % 3), 23.35 + .31 * (n % 3), lo=70, hi=1100, r=.80, fi=.04, fo=.16), .02, .16)), t + .01, head, LUNGS - 2 + g, near=2.5)
    mark("its breath"); clench(); mark("clenchers"); grit(r)
    room = np.zeros(N)      # a hard blow makes a fine ear deaf to the rest for a moment: everything else steps back as each foot lands, so that the blows stay apart
    for i, (t, x, k, hind) in enumerate(S): d = math.dist(at_[i][0], STANDP); room = np.minimum(room, -7.0 * min(1, 7.0 / d) * np.interp(TT - t - d / C, [-.030, -.006, .035, .120], [0, 1, 1, 0]))
    BUS["runner"][:] = feet + (BUS["runner"] - feet) * db(room)[:, None]; BUS["runner"][:] = .62 * np.tanh(1.4 * BUS["runner"] / .62)      # an ear this fine gives way softly when it is this loud
def early():
    """How long before the runner is level with it a clencher shuts: read out of take/film.py, so that we hear just the ones we are about to see."""
    f = IN / "take" / "film.py"; m = re.search(r"EARLY, FAST = ([\d.]+)", f.read_text(encoding="utf-8")) if f.exists() else None; return float(m[1]) if m else .92
def clench():
    """Every clencher near us shuts when the ground under it shakes hard enough: a dry ripple that runs ahead of the runner, from the left."""
    P, size = grown("clencher"); d = np.hypot(P[:, 0] - STANDP[0], P[:, 1] - STANDP[1]); r = np.random.default_rng(3); off = np.abs(P[:, 1] - RUN["y"]); reach = np.clip(np.exp(r.normal(1.62, .32, len(d))), 2.5, 10); ok = (d < 22) & (((d < 7) & (P[:, 1] > STANDP[1] - 1.5)) | (off < reach)); t = PASS - early() + (P[:, 0] - RUN["x"]) / RUN["v"] + r.uniform(-.05, .07, len(d)); w = np.flatnonzero(ok & (t > 10) & (t < PASS + 1.3))
    for i in w: shut(P[i], size[i], t[i], r, WAVE, env_=[(PASS + .1, 0), (PASS + 1.0, -14)])
    print("      clenchers that shut in earshot:", len(w))
WAVE = 4.0
def grit(r):
    """Torn clay: a spray that hits us, thrown clods that land round us, then a trickle, then nothing."""
    tick = grains("dirt_fall", 9.0, 29.0, 60, .035, lo=700, hi=11000) + grains("climb_dirt", 1.0, 18.0, 50, .035, lo=700, hi=11000); clod = [hit("dirt_dig", t, .14, lo=140, hi=7000, r=q) for t, q in ((1.95, .9), (2.31, .8), (1.33, 1.0), (3.70, .9))] + [hit("trail_dirt", t, .16, lo=130, hi=7000, r=.9) for t in (5.35, 7.88, 11.55)] + [hit("sandbags", t, .16, lo=100, hi=3000, r=1.15) for t in (7.13, 12.55)]; skin = hit("hollow_thump", 9.2, .12, lo=100, hi=3000, r=2.1)
    for i in range(110):                                    # on the thin skin of the ears and on the chest: heard as touch
        t = PASS + .06 + r.gamma(2.4, .085); s = -1 if r.random() < .62 else 1; g = -32 - 13 * r.random(); inside(tick[int(r.integers(len(tick)))], t, g, s * r.uniform(.6, 2.6))
        if r.random() < .3: inside(vari(skin, r.uniform(.8, 1.4)), t, g - 4, s * r.uniform(.6, 2.6))
    mark("grit on our skin")
    for i in range(22): t = PASS + .34 + r.gamma(2.0, .20); put(clod[int(r.integers(len(clod)))], t, (STANDP[0] + r.normal(1.4, 2.6), r.uniform(19.5, 26.0), FLOOR), -15 - 9 * r.random() - 9 * max(t - PASS - .7, 0), near=1.2)
    mark("clods landing")
    for i in range(90): t = PASS + .45 + r.gamma(1.7, .42); put(tick[int(r.integers(len(tick)))], t, (STANDP[0] + r.normal(1.0, 2.6), r.uniform(18.8, 25.5), FLOOR), -21 - 9 * r.random() - 8 * max(t - PASS - .9, 0), near=1.2)
    for a, t, g, x in ((9.6, PASS + .45, -24, -1.6), (18.0, PASS + .75, -26, 2.0)): put(expand(cut("dirt_fall", a, a + 2.4, lo=400, hi=10000, hum=60, hiss=12, r=.95, fi=.2, fo=1.8), .8), t, (x, 23.4, FLOOR), g + 8, near=2, env_=[(PASS + .5, 0), (PASS + 2.6, -16)])
    mark("trickle")

# ================================================================== all together
RIDE = [(0, -2.5), (5.6, -2.5), (6.9, -1), (8.4, -1), (10.3, -1), (10.8, -1), (12.8, -1), (13.2, 0), (PASS + .55, 0), (PASS + .8, -2.5), (PASS + 1.12, -2.5), (PASS + 1.3, 0)]      # one hand on everything: wide and quiet up on the ledge, a hole after the runner
def master(target=-18.0, ceiling=-1.3):
    """One gain for everything, and a soft hand on the few peaks that would go over. The same hand on every stem, so they still add up."""
    a, b = int(-T0 * SR), int((LEN - T0) * SR); mix = sum(BUS.values())[a:b]; ends = np.ones(b - a); n = int(.20 * SR); w = .5 - .5 * np.cos(np.pi * np.arange(n) / n); ends[:n] *= w; m = int(.16 * SR); ends[-m:] *= (.5 + .5 * np.cos(np.pi * np.arange(m) / (m - 1))); ends *= curve(RIDE, np.arange(b - a) / SR); mix = mix * ends[:, None]; g = 1.0
    for _ in range(5):
        h = g; y = mix * h; up = np.abs(dsp.signal.resample_poly(y, 4, 1, axis=0)).max(1); up = up[:len(y) * 4].reshape(-1, 4).max(1); need = np.minimum(1, db(ceiling) / np.maximum(up, 1e-9)); L = int(.006 * SR); hold = -dsp.maximum_filter1d(-need, 2 * L + 1); red = np.minimum(uniform_filter1d(hold, L), 1.0); red = np.minimum(uniform_filter1d(np.minimum(red, hold), L // 2), 1.0); out = y * red[:, None]; g = h * db(target - lufs(out))
    print(f"gain {20 * math.log10(h):+.1f} dB, most taken off a peak {20 * math.log10(red.min()):.1f} dB, for {np.mean(red < db(-.5)) * LEN:.2f} s more than half a dB"); return a, b, ends * h * red, out
TONE = ((25, -10), (40, -4), (70, -2), (130, 0), (1200, 0), (3500, 2.5), (9000, 3), (15000, 1))      # a little less rumble, a little more air, on everything alike
def facts(m):
    """All numbers a module holds, as bytes, whatever files it took them from."""
    return b"".join(k.encode() + (np.ascontiguousarray(v).tobytes() if isinstance(v, np.ndarray) else repr(v).encode()) for k, v in sorted(vars(m).items()) if not k.startswith("__") and isinstance(v, (np.ndarray, int, float, str, list, tuple, dict)))
def recipe(n):
    """Everything a stem depends on, as one number: its own section of this file, the head, the kit, the plan and the path."""
    q = pathlib.Path(__file__).read_text(encoding="utf-8").split("# " + "=" * 66); own = [x for x in q[1:] if f'@part("{n}")' in x]; files = [HERE / "dsp.py", IN / "src" / "plan.py", IN / "take" / "path.py"] + ([HERE / "giants.json"] if n in ("herd", "giantsteps") else [x for x in [IN / "runner" / "gait.py"] if x.exists()] if n == "runner" else [HERE / "flyers.npz"] if n == "small" else []); ground = IN / "take" / "ground.npz"
    h = hashlib.sha1("".join([q[0]] + own).encode()); h.update(facts(path)); h.update(facts(plan)); [h.update(x.read_bytes().replace(b"\r", b"")) for x in files if x.exists()]; [h.update(x.read_bytes()) for x in [ground, dsp._i] if x.exists()]; h.update((IN / "tex" / "plants.npz").read_bytes() if n in ("runner", "steps", "horns") else b""); h.update(f"{early()} {PHASE}".encode() if n == "runner" else b""); return h.hexdigest()[:16]
def one(n):
    t = time.time(); C_ = HERE / "cache"; C_.mkdir(exist_ok=True); f = C_ / f"{n}-{recipe(n)}.npz"
    if f.exists(): z = np.load(f, allow_pickle=False); return n, z["x"], dsp.json.loads(str(z["used"])), 0.0, str(z["log"]), dsp.json.loads(str(z["names"])), z["P"]
    out = io.StringIO(); stem(n)
    with contextlib.redirect_stdout(out): dict(TODO)[n]()
    if not np.isfinite(BUS[n]).all(): raise ValueError(f"{n}: not a number in it")
    x = BUS[n].astype("f4"); [q.unlink() for q in C_.glob(n + "-*.npz")]; names, P = [q[0] for q in LAYERS], np.stack([q[1] for q in LAYERS]); np.savez(f, x=x, used=dsp.json.dumps(dsp.USED), log=out.getvalue(), names=dsp.json.dumps(names), P=P); return n, x, dsp.USED, time.time() - t, out.getvalue(), names, P
if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("--gain", nargs="*", default=[]); p.add_argument("--only", nargs="*"); p.add_argument("--lufs", type=float, default=-18.0); a = p.parse_args(); t0 = time.time()
    todo = [n for n, _ in TODO if not a.only or n in a.only]; ALL = []
    with ProcessPoolExecutor(len(todo)) as ex:                                        # every stem in its own process
        for n, x, u, sec, log, names, P in ex.map(one, todo): BUS[n][:] = x; ALL += [(n, q, v) for q, v in zip(names, P)]; print(log, end=""); dsp.USED.update({k: v if k not in dsp.USED else [min(v[0], dsp.USED[k][0]), max(v[1], dsp.USED[k][1])] for k, v in u.items()}); print(f"{n:7s} {sec:5.1f} s   {lufs(BUS[n][int(-T0 * SR):int((LEN - T0) * SR)]):6.1f} LUFS before the last gain", flush=True)
    for n in todo: BUS[n][:] = eq(BUS[n], *TONE)
    for s in a.gain: k, v = s.split("="); BUS[k] *= float(db(float(v))); ALL = [(n, q, P * float(db(float(v))) ** 2 if n == k else P) for n, q, P in ALL]
    i, j, g, out = master(a.lufs); np.savez(HERE / "cache" / "layers.npz", stem=[q[0] for q in ALL], name=[q[1] for q in ALL], P=np.stack([q[2] for q in ALL]) * (db(np.interp(np.log2(dsp.THIRD), np.log2([q[0] for q in TONE]), [q[1] for q in TONE])) ** 2)[None, None, :, None].astype("f4") * (np.interp(np.arange(ALL[0][2].shape[-1]) * 2400, np.arange(len(g)), g) ** 2).astype("f4")); O = ROOT / "out" / "sound"; (O / "stems").mkdir(parents=True, exist_ok=True); sf.write(O / ("test.wav" if a.only else "slow_light.wav"), out, SR, subtype="PCM_24")
    if not a.only: [sf.write(O / "stems" / f"{n}.wav", BUS[n][i:j] * g[:, None], SR, subtype="PCM_24") for n in STEMS]; (HERE / "used.json").write_text(dsp.json.dumps({k: [round(v[0], 2), round(v[1], 2)] for k, v in sorted(dsp.USED.items())}, indent=1))
    print(f"{len(out)} samples, {len(out) / SR:.3f} s, {lufs(out):.1f} LUFS, true peak {truepeak(out):.2f} dB; {time.time() - t0:.0f} s")
