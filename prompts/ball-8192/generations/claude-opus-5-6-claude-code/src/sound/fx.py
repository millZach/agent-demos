"""All sounds of the film from events.json and bank.npz -> stems/*.wav (48 kHz stereo 24 bit).   python fx.py [events.json]
Each stem is worked out by its own process. Every hit starts on its sample; a take is never used twice in a row."""
import sys, json, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
EV = json.load(open(sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".json") else HERE + "/events.json")); E = EV["events"]; TR = EV["tracks"]; _b = np.load(HERE + "/bank.npz"); BANK = {k: _b[k] for k in _b.files}
tr = lambda k: curve(TR[k]); at = lambda k, t: float(curve(TR[k], np.array([t]))[0]); of = lambda *k: [e for e in E if e["kind"] in k]
DOUBLE = sorted(e["t"] for e in of("crack")); BURST = (of("burst") or [dict(t=DOUBLE[-1])])[0]["t"]
TS = sorted(TR["timescale"]); SLOW0, SLOW1, FAST0, FAST1 = TS[0][0], TS[1][0], TS[2][0], TS[3][0]
class Takes:
    """Deals the takes of one kind like cards: all of them once before any comes back."""
    def __init__(s, kind, rng, only=None):
        src = [str(q) for q in BANK[kind + "/src"]]; s.z = [BANK[f"{kind}/{i}"] for i in range(len(src)) if only is None or src[i] in only]; s.r = rng; s.q = []; s.last = -1
    def next(s, r=1.0, wob=.06):
        if not s.q:
            s.q = list(s.r.permutation(len(s.z)))
            if s.q[-1] == s.last and len(s.q) > 1: s.q[0], s.q[-1] = s.q[-1], s.q[0]
        s.last = s.q.pop(); return speed(s.z[s.last], float(r * np.exp(s.r.normal(0, wob))))
_dt = {}
def detone(kind, i):
    """Takes steady hum and ringing tones out of a long recording, so that no foreign note stands in the music. Kept: the brass bowl, which is tuned to D."""
    if (kind, i) not in _dt:
        x = BANK[f"{kind}/{i}"].astype(float); W = 8192; P = np.mean([np.abs(np.fft.rfft(x[a:a + W].mean(1) * np.hanning(W))) ** 2 for a in range(0, max(1, len(x) - W), W)], 0) + 1e-12; L = 10 * np.log10(P); from_ = np.arange(len(L)) * SR / W
        base = np.array([np.percentile(L[max(0, int(k * .84) - 6):int(k * 1.19) + 7], 45) for k in range(len(L))]); cut = np.minimum(0, base + 3 - L); cut = minimum_filter1d(cut, 3); cut[from_ < 45] = 0; F = np.fft.rfft(x, axis=0); g = db(np.interp(np.fft.rfftfreq(len(x), 1 / SR), from_, cut)); _dt[(kind, i)] = np.fft.irfft(F * g[:, None], len(x), axis=0).astype("f4")
    return _dt[(kind, i)]
def bed(kind, rng, a, b, only=None, r=1.0, seg=(1.1, 2.4), smooth=0., pick=.6):
    """An endless texture from second a to b out of randomly chosen stretches that melt into each other (no loop). pick < 1 prefers stretches without loud single knocks."""
    src = [str(q) for q in BANK[kind + "/src"]]; Z = [BANK[f"{kind}/{i}"] if src[i] == "537939" else detone(kind, i) for i in range(len(src)) if only is None or src[i] in only]; Z = [filt(z, 70) if kind == "grind" else z for z in Z]; Z = [z / rms(z) * .1 for z in Z]
    out = np.zeros((int((b - a) * SR) + SR * 4, 2), "f4"); t = 0; old = None
    while t < (b - a) * SR:
        L = int(rng.uniform(*seg) * SR); best = None
        for _ in range(5):
            z = Z[rng.integers(len(Z))]; need = min(int(L * r) + 8, len(z) - 1); s = int(rng.integers(0, max(1, len(z) - need))); c = z[s:s + need]; crest = np.abs(c).max() / rms(c)
            same = old is not None and old[0] is z and abs(old[1] - s) < SR
            sc = crest * (3 if same else 1) + rng.uniform(0, 1) * crest * pick
            if best is None or sc < best[0]: best = (sc, z, s, c)
        old = best[1:3]; c = best[3] / rms(best[3]) * .1; c = speed(c, r * float(np.exp(rng.normal(0, .03))) if only != ("537939",) else r); n = len(c); f = min(n // 2, int(.45 * SR)); w = np.ones(n, "f4"); q = np.sin(np.linspace(0, np.pi / 2, f)); w[:f] *= q; w[-f:] *= q[::-1]
        put(out, c * w[:, None], t / SR); t += n - f
    return out[:int((b - a) * SR)]
def lay(bus, x, a, g):
    """Adds a texture that begins at second a, g = gain curve over the whole film."""
    k = int(a * SR); n = min(len(x), N - k); bus[k:k + n] += x[:n] * np.asarray(g)[k:k + n, None]
def until(x, t):
    """Creaks and groans stop when the thing that makes them breaks."""
    n = int((BURST + .12 - t) * SR); return ease(x[:n], .0002, .12) if 0 < n < len(x) else x
fall = lambda d: .30 / (.22 + d)                       # loudness over distance, 1 at about 8 cm
def far(x, d, glass=0.):
    """Air and glass take the brightness away."""
    hi = 20000 / (1 + .10 * d * d + .5 * d) * (1 - glass) + 3800 * glass if glass else 20000 / (1 + .06 * d * d + .22 * d)
    return filt(x, hi=hi, order=1) if hi < 17000 else x
def warp(x, sp):
    """Plays x with a speed that changes: sp = speed for every sample of the result."""
    p = np.cumsum(sp) - sp[0]; p = p[p < len(x) - 3]; k = p.astype(int); f = (p - k)[:, None].astype("f4"); y = (x[k] * (1 - f) + x[k + 1] * f).astype("f4"); v = np.asarray(sp)[:len(y)]
    for top in (.7, .45, .28, .17, .11):       # the slower the tape, the duller, and nothing above what is really on it
        w = np.clip((v - top * .8) / (top * .2), 0, 1)[:, None]; w = uniform_filter1d(w, 480, axis=0); y = y * w + filt(y, hi=SR / 2 * top * .75, order=6) * (1 - w)
    return y.astype("f4")
def stretch(x, k, rng, win=.35):
    """Extreme slow motion of a recording: overlapping long windows moved k times slower, phases loosened so that nothing flutters."""
    W = int(win * SR) // 2 * 2; h = W // 4; w = np.hanning(W)[:, None]; n = int(len(x) * k / h); out = np.zeros((n * h + W, 2)); x = np.pad(x, ((W // 2, W), (0, 0)))
    for i in range(n):
        s = int(i * h / k); F = np.fft.rfft(x[s:s + W] * w, axis=0); ph = np.exp(1j * rng.uniform(0, 2 * np.pi, (len(F), 1))); out[i * h:i * h + W] += np.fft.irfft(np.abs(F) * ph * np.exp(1j * (np.angle(F[:, 1:]) - np.angle(F[:, :1])) * [[0, 1]]), W, axis=0) * w
    return (out[W // 2:] * .7).astype("f4")
# ---------------------------------------------------------------- the balls rolling
def bowl_tune(to=587.33):
    x = [BANK[f"roll_metal/{i}"] for i, q in enumerate(BANK["roll_metal/src"]) if str(q) == "537939"][0].mean(1); F = np.abs(np.fft.rfft(x * np.hanning(len(x)))); f = np.fft.rfftfreq(len(x), 1 / SR); k = (f > 500) & (f < 800); return float(to / f[k][F[k].argmax()])
BOWL = bowl_tune()          # the bowl's own ring is laid on D, the key of the music
def roll():
    rng = np.random.default_rng(1); o = np.zeros((N, 2), "f4"); n = tr("balls"); sp = tr("speed"); ld = tr("load"); d = tr("dist"); gl = tr("behind_glass"); L = np.log2(np.maximum(n, 1)); live = TT < BURST + .15
    end = np.clip((BURST + .25 - TT) / .25, 0, 1); near = np.vectorize(fall)(d[::480]).repeat(480)[:N]; e = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1); start = np.clip(TT / .5, 0, 1); move = np.clip(sp, 0, 1.2) ** .8 * end * start
    q = BURST + .5
    # one ball right in front of us: glass under it, brass beside it
    one = filt(bed("roll_one", rng, 0, q, only=("564052", "566080", "707545"), seg=(1.4, 3)), 90) + .55 * filt(bed("roll_glass", rng, 0, q, only=("448184",), r=.86), 900) + .30 * filt(bed("roll_metal", rng, 0, q, only=("537939",), r=BOWL), 300)
    lay(o, one, 0, .85 * move * near * db(-1 - 2.2 * L) * (L < 9))
    few = filt(bed("roll_glass", rng, 0, q), 250) + .7 * filt(bed("roll_one", rng, 0, q, r=.93), 120) + .5 * filt(bed("roll_metal", rng, 0, q, only=("342978",), r=.8), 200, 5000)
    lay(o, few, 0, .75 * move * near * e(0, 2.5, L) * db(-1.0 * np.maximum(L - 3, 0)))
    many = filt(bed("roll_many", rng, 0, q, r=1.12), 150) + .8 * filt(bed("roll_glass", rng, 0, q, r=.95), 400)
    lay(o, many, 0, 1.0 * move * near * e(2.5, 7, L) * db(.9 * np.maximum(L - 6, 0)))
    dense = filt(bed("grind", rng, 0, q, only=("745756",), r=.9), 35, 1600) + .9 * filt(bed("roll_many", rng, 0, q, r=.62), 60, 3500) + .5 * filt(bed("pour", rng, 0, q, only=("535286", "271130"), r=.8, seg=(.8, 1.6)), 90, 5000)
    lay(o, dense, 0, 1.15 * near * end * e(8, 12, L) * (.45 + .55 * sp))
    # the glass takes the top away when we are below it
    k = [filt(o, hi=h, order=1) for h in (7000, 2600)]; o = o * (1 - np.minimum(gl * 2, 1))[:, None] + k[0] * np.where(gl < .5, gl * 2, 2 - 2 * gl)[:, None] + k[1] * np.clip(gl * 2 - 1, 0, 1)[:, None]
    # single touches, ball on ball and ball on brass: more balls, more of them
    T1, T2 = Takes("tick", rng), Takes("clack", rng); t = .6
    while t < BURST:
        c = float(np.interp(t, TT[::4800], n[::4800])); rate = .9 if c < 1.5 else min(1.6 * c ** .72, 150); t += rng.exponential(1 / rate)
        if t < BURST and c > 1: x = (T1 if rng.random() < .7 else T2).next(rng.uniform(.85, 1.2)); dd = at_d(d, t) * rng.uniform(.8, 3.5); g = float(np.interp(t, TT[::4800], gl[::4800])); put(o, pan(far(x, dd, g * .8), rng.uniform(-.85, .85)), t, .16 * fall(dd) * c ** -.16 * np.exp(rng.normal(0, .5)))
    for e_ in of("roll_out"):       # the fresh pair spills back into the ring
        c = min(e_.get("n", 2), 40); dd = e_.get("dist", .2)
        for i in range(c): put(o, pan(far(T1.next(1.05), dd), np.clip(e_.get("pan", 0) + rng.normal(0, .3), -1, 1)), e_["t"] + rng.gamma(2, .11), .22 * fall(dd) * c ** -.3 * np.exp(rng.normal(0, .4)))
    return o
def at_d(d, t): return float(d[min(int(t * SR), N - 1)])
# ---------------------------------------------------------------- arm, gate, slats, counter
def machine():
    rng = np.random.default_rng(2); o = np.zeros((N, 2), "f4"); sp = tr("speed"); ld = tr("load"); d = tr("dist"); near = fall(d); end = np.clip((BURST + .3 - TT) / .3, 0, 1); q = BURST + .5; st = np.clip(TT / .6, 0, 1)
    arm = filt(bed("scrape", rng, 0, q, only=("392058", "METLFric_Sliding_metal_scrapes"), r=.7, seg=(1.5, 3)), 140, 4200) + .8 * filt(bed("grind", rng, 0, q, only=("745756",), r=.8), 40, 900)
    lay(o, arm, 0, .20 * near * st * sp * end)
    hard = filt(bed("scrape", rng, 0, q, r=.55, seg=(.9, 2)), 90, 3800) + 1.1 * filt(bed("groan", rng, 0, q, only=("496836",), r=.7, seg=(1.2, 2.5)), 60, 2200)
    n = rng.normal(0, 1, N // 240 + 2); sh = np.interp(np.arange(N), np.arange(len(n)) * 240, uniform_filter1d(n, 3)); ph = np.cumsum(8.5 + 1.8 * np.interp(TT, TT[::9600], rng.normal(0, 1, len(TT[::9600])))) / SR
    shudder = 1 - np.clip(ld * 1.5 - .6, 0, .85) * (.5 + .5 * np.sin(2 * np.pi * ph) + .15 * sh).clip(0, 1); lay(o, hard, 0, .95 * near * end * ld ** 2.2 * shudder)
    G, La, Bo, Th, C, W, S = (Takes(k, rng) for k in ("gate", "latch", "bolt", "thump", "comb", "wheel", "scrape")); trap = Takes("gate", rng, ("752070",))
    for e in of("gate_drop"):
        t, dd, p = e["t"], e.get("dist", .2), e.get("pan", 0); g = fall(dd)
        put(o, pan(far(trap.next(rng.uniform(1.1, 1.3), .03), dd), p), t, .42 * g); put(o, pan(far(La.next(.8), dd), p), t, .34 * g); put(o, pan(far(filt(Bo.next(.85), 200, 6000), dd), p), t + .006, .20 * g); put(o, pan(filt(Th.next(1.3)[:int(.25 * SR)], 50, 900), p), t, .28 * g)
    for e in of("gate_up"):
        t, dd, p = e["t"], e.get("dist", .2), e.get("pan", 0); g = fall(dd); put(o, pan(far(La.next(1.05), dd), p), t, .30 * g); put(o, pan(far(La.next(.75), dd), p), t + .035, .22 * g)
    for e in of("slats"):
        a, dur, dd = e["t"], e.get("dur", .7), e.get("dist", .2); times = e.get("at") or [i / 26 * dur for i in range(26)]; m = len(times)
        for i, s in enumerate(times):
            u = i / max(m - 1, 1); p = e.get("pan_from", .4) * (1 - u) + e.get("pan_to", -.4) * u; g = fall(dd) * (.75 + .25 * np.sin(np.pi * u))
            put(o, pan(far(C.next(.92 + .16 * u, .04), dd), p), a + s, .17 * g * np.exp(rng.normal(0, .18))); put(o, pan(far(filt(La.next(1.5, .08)[:2400], 900), dd), p), a + s + e.get("rise", .11) + rng.normal(0, .002), .055 * g * np.exp(rng.normal(0, .25)))
    for e in of("counter"):
        t, dd, p = e["t"], e.get("dist", .25), e.get("pan", 0)
        for w in range(e.get("wheels", 1)):
            for j in range(4): put(o, pan(far(W.next(1 + .05 * w, .03), dd), np.clip(p + .12 * (1.5 - w), -1, 1)), t + w * .045 + j * .052, (.12 + .035 * j) * fall(dd) * np.exp(rng.normal(0, .15)))
            put(o, pan(far(La.next(1.1), dd), p), t + w * .045 + .215, .20 * fall(dd))
    for e in of("arm_jerk"): t = e["t"]; g = fall(at("dist", t)) * db(e.get("loud", 0)); put(o, pan(filt(Th.next(.9), 35, 1500), rng.uniform(-.3, .3)), t, .55 * g); put(o, pan(filt(Bo.next(.6), 80, 2500), rng.uniform(-.3, .3)), t + .01, .30 * g)
    gr = [ease(filt(BANK[f"groan/{i}"], 70, 4500), .05, .3) for i in range(5)]
    for e in of("bolt_groan"): put(o, pan(until(speed(gr[0], .62), e["t"]), e.get("pan", 0)), e["t"], .42 * db(e.get("loud", 0))); put(o, pan(until(speed(gr[3], .45), e["t"] + .15), e.get("pan", 0)), e["t"] + .15, .30 * db(e.get("loud", 0)))
    return o
# ---------------------------------------------------------------- every split
def crack_at(o, rng, T, t, dd, p, g=1.0, glass=0., small=False):
    """One ball splitting close to us: hard body, the brittle snap, a little glass on top."""
    a = lambda k, r, x, dt=0., w=.05: put(o, pan(far(T[k].next(r, w), dd, glass), p), t + dt, x * g * fall(dd))
    a("clack", .92, .34); a("split", .95, .52); a("split", 1.25, .30, .003); a("split", .78, .22, .009)
    if not small: a("big", 1.1, .42); a("shard", 1.3, .06, .004); put(o, pan(filt(T["thump"].next(1.5)[:int(.12 * SR)], 60, 700), p), t, .16 * g * fall(dd))
END_SEED = 139
def cracks():
    rng = np.random.default_rng(3); o = np.zeros((N, 2), "f4"); T = {a: Takes(b, rng) for a, b in dict(clack="clack", split="split", shard="shard", tick="tick", thump="thump").items()}; T["big"] = Takes("bigcrack", rng, ("177222", "418194", "262635", "608677", "417296"))
    for e in of("crack", "last_crack"):
        t, n, dd, p = e["t"], int(e.get("n", 1)), e.get("dist", .2), e.get("pan", 0); gl = at("behind_glass", t) if t < BURST else 0; L = np.log2(max(n, 1)); last = e["kind"] == "last_crack"
        if last: rng = np.random.default_rng(END_SEED); T = {a: Takes(b, rng) for a, b in dict(clack="clack", split="split", shard="shard", tick="tick", thump="thump").items()}; T["big"] = Takes("bigcrack", rng, ("177222", "418194", "262635", "608677", "417296"))      # the last ball has its own draw: it sounds the same whatever happened before it
        crack_at(o, rng, T, t, dd, p, (.9 + .03 * L) * (.55 if last else 1) * db(e.get("loud", 0)), gl * .7, small=last)
        if n > 1:
            s = e.get("spread", .06 * L); off = np.asarray(e["at"], float)[1:] if "at" in e else s * np.sort(rng.random(n - 1)) ** (1 / 1.65); k = len(off); px = e.get("x"); pd = e.get("d"); g0 = .50 * n ** -.27 * db(e.get("loud", 0))
            if "at" not in e and abs(t - BURST) < .01: film = np.r_[0, np.cumsum(np.interp(np.arange(0, 62 - t, .001), TT[::48][:len(TT[::48])] - t, np.exp(curve([(a, np.log(b)) for a, b in TR["timescale"]], TT[::48])))) * .001]; off = np.interp(off, film, np.arange(len(film)) * .001)      # the wave slows down with the picture
            for i in range(k):
                z = 1. if t + off[i] < SLOW0 else float(np.exp(np.interp(t + off[i], [q[0] for q in TS], [np.log(q[1]) for q in TS])))
                if z < 1 and rng.random() > max(z, .016): continue      # in frozen time only a few of them are near enough to be heard
                u = min(off[i], s) / max(s, 1e-3); q = px[i + 1] if px else np.clip(p * (1 - u) + rng.normal(0, .25 + .5 * min(u, 1)), -1, 1); d2 = pd[i + 1] if pd else dd * (1 + 2.2 * u * rng.random()) + .02
                x = T["split" if rng.random() < .62 else "clack" if rng.random() < .5 else "tick"].next(rng.uniform(.82, 1.22) * max(z, .2) ** .8); put(o, pan(far(x, d2, gl * .7) if k < 600 or i % 2 == 0 else x, q), t + off[i], g0 * fall(d2) * np.exp(rng.normal(0, .42)))
    for e in of("last_tap"): put(o, pan(Takes("tick", rng).next(.8), e.get("pan", 0)), e["t"], .20 * fall(e.get("dist", .1))); put(o, pan(Takes("clack", rng).next(.75), e.get("pan", 0)), e["t"], .12 * fall(e.get("dist", .1)))
    return o
# ---------------------------------------------------------------- glass under stress, the burst, frozen time
def burst():
    rng = np.random.default_rng(4); o = np.zeros((N, 2), "f4"); cr = [filt(BANK["glasscreak/0"], 200), filt(BANK["glasscreak/1"], 60)]; sp_ = Takes("split", rng); sh = Takes("shard", rng); Bo = Takes("bolt", rng); Th = Takes("thump", rng); GB = Takes("glassbig", rng); big = Takes("bigcrack", rng); pi = Takes("ping", rng); bl = Takes("bounce", rng); cl = Takes("clack", rng)
    for i, e in enumerate(of("glass_creak")):
        g = db(e.get("loud", 0)); s = [1.0, 6.5, 12.0][i % 3]; x = ease(cr[0][int(s * SR):int((s + 1.7) * SR)], .08, .4); put(o, pan(until(speed(x / np.abs(x).max(), .55), e["t"]), e.get("pan", 0)), e["t"], .26 * g); x = ease(cr[1][int((.5 + 1.6 * (i % 3)) * SR):][:int(1.5 * SR)], .1, .4); put(o, pan(until(x / np.abs(x).max(), e["t"] + .05), e.get("pan", 0)), e["t"] + .05, .24 * g)
    for e in of("hair_crack"):
        dur = e.get("dur", .7); a, b = e.get("pan_from", -.5), e.get("pan_to", .5); m = 70; u = np.sort(rng.random(m)) ** .8; hr = filt(BANK["hair/1"], 1500); put(o, pan(big.next(1.35), a), e["t"], .30)
        for v in u: put(o, pan(sp_.next(rng.uniform(1.15, 1.7)), a + (b - a) * v), e["t"] + v * dur, .20 * np.exp(rng.normal(0, .5)) * (1 - .4 * v))
        put(o, pan(big.next(1.6), b), e["t"] + dur, .22)
    # the break at full speed, in a buffer of its own: tau = 0 at the burst
    B = np.zeros((int(5 * SR), 2), "f4"); t0 = BURST
    for i, e in enumerate(of("bolt")):
        t = e["t"] - t0; p = e.get("pan", 0); g = db(-2.2 * min(i, 4) * .5 + e.get("loud", 0)); put(B, pan(Bo.next(rng.uniform(.62, .9)), p), t, .62 * g); put(B, pan(big.next(.9), p), t, .55 * g); put(B, pan(filt(Th.next(1.1), 40, 2500), p * .5), t, .45 * g)
    for e in of("lid_breaks"):
        t = e["t"] - t0
        for i in range(7): put(B, pan(GB.next(rng.uniform(.75, 1.05)), rng.uniform(-.8, .8), .8), t + [0, .03, .07, .16, .3, .55, .9][i], [.75, .6, .55, .5, .4, .32, .25][i])
    for e in of("wall_tears"):
        t = e["t"] - t0; x = BANK["groan/1"]; put(B, pan(ease(speed(x[int(2 * SR):int(5 * SR)], 1.35), .03, .8), e.get("pan", 0), .5), t, .55)
        for i in range(3): put(B, speed(BANK[f"crash/{i}"], [.8, .9, 1.0][i]), t + [.02, .15, .3][i], [.55, .4, .35][i])
    for i, dt in enumerate([.24, .30, .42]): put(B, filt(Th.next([.55, .7, .5][i]), 28, 900), dt, [.95, .7, .6][i])
    for i in range(900): put(B, pan((bl if rng.random() < .5 else cl).next(rng.uniform(.8, 1.2)), rng.uniform(-1, 1)), .3 + rng.gamma(2, .35), .15 * np.exp(rng.normal(0, .5)))
    # tape slows down with the picture, but never below the floor where it would turn into nothing
    k = lambda x: int(round(x * SR)); a, b, c, dd = k(SLOW0), k(SLOW1), k(FAST0), k(FAST1); s0 = k(t0); ts = np.ones(N); u = np.clip((np.arange(N) - a) / (b - a), 0, 1); fl = .075; ts = np.exp(np.log(fl) * (u * u * (3 - 2 * u))); q = warp(B, ts[s0:s0 + int(3.2 * SR)]); w = np.ones(len(q)); f0 = b - s0; w[f0:] = np.exp(-np.arange(len(q) - f0) / SR * 1.5); put(o, ease(q * w[:, None], .0002, .3), t0, .9)
    # the long low rumble: the same break, stretched
    hold = (c - b) / SR + 2.6; src = B[int(.02 * SR):int(1.75 * SR)]
    for r, lo, hi, g, wn in [(.125, 28, 260, 1.0, .5), (.25, 45, 520, .62, .4), (.5, 90, 1100, .20, .3)]:
        x = speed(src, r); x = stretch(x, hold / (len(x) / SR), rng, wn); x = filt(x, lo, hi, 2); x = x / rms(x) * .1; L = min(len(x), int(hold * SR)); x = x[:L]; e1 = uniform_filter1d(env(x, 400), int(.6 * SR)); x = x * (.1 / np.maximum(e1, .03))[:, None] ** .6; tt = np.arange(L) / SR; slow = .82 + .18 * np.sin(2 * np.pi * tt / 6.1 + r * 9); shape = np.clip(tt / .9, 0, 1) ** 1.2 * np.exp(-tt / 34) * np.clip((hold - tt) / 1.6, 0, 1); put(o, x * (slow * shape)[:, None], SLOW0 + .1, 1.35 * g)
    for e in of("pass"):
        g = db(e.get("loud", 0)); a_, b_ = e.get("pan_from", 0), e.get("pan_to", 0); t = e["t"]
        def glide(x, a_=a_, b_=b_):
            m = x.mean(1); v = np.linspace(0, 1, len(m)); p = (np.clip(a_ + (b_ - a_) * v * v * (3 - 2 * v), -1, 1) + 1) * np.pi / 4; return np.stack([m * np.cos(p), m * np.sin(p)], 1) * 1.414
        if e.get("what") == "ball":        # a ball coming open: one crack, seven times slower
            x = np.concatenate([big.next(.15, .03)]); y = speed(sp_.next(1), .16); z = speed(cl.next(1), .22); put(o, pan(ease(filt(x, 50, 5000), .002, .2), a_), t, .62 * g); put(o, pan(ease(filt(y, 80, 6000), .002, .15), a_), t + .01, .5 * g); put(o, pan(ease(filt(z, 60), .001, .2), a_), t, .32 * g)
            for i in range(7): put(o, pan(speed(sp_.next(1), rng.uniform(.22, .4)), np.clip(a_ + rng.normal(0, .15), -1, 1)), t + .06 + .11 * i + rng.uniform(0, .05), .16 * g * .82 ** i)
        else:
            metal = e.get("what") == "metal"; bd = BANK["glassbed/1"] if not metal else BANK["scrape/0"]; s = int(rng.uniform(0, len(bd) - 1.2 * SR)); x = speed(bd[s:s + int(.62 * SR)], .30); x = filt(x, 150, 2600); x = x / rms(x) * .1; v = np.linspace(-1, 1, len(x)); put(o, glide((x * (np.exp(-(v / .38) ** 2) * (1 - np.abs(v)) ** .5)[:, None]).astype("f4")), t - len(x) / SR / 2, (.34 if metal else .26) * g)
            y = (Bo.next(.42, .05) if metal else pi.next(rng.uniform(.42, .62), .04)); put(o, glide(ease(filt(y, 90, 7000), .001, .25)), t, (.34 if metal else .40) * g)
            if not metal: put(o, glide(ease(speed(sh.next(1), .4), .001, .1)), t + rng.uniform(.18, .4), .15 * g)
    # time comes back: the tape speeds up again into the landing
    L = dd - c; u = np.linspace(0, 1, L); s = np.exp(np.log(fl) * (1 - u * u * (3 - 2 * u))); need = int(s.sum()) + 10; x = B[int(.9 * SR):int(.9 * SR) + need]; x = warp(x, s); x = x / rms(x[-SR // 5:]) * .1; put(o, ease(x * (np.linspace(.25, 1, len(x)) ** 1.5)[:, None], .02, .12), FAST0, 1.0)
    return o
# ---------------------------------------------------------------- eight thousand balls coming down
def landing():
    rng = np.random.default_rng(5); o = np.zeros((N, 2), "f4"); t_ = np.arange(FAST0, 60, .002); rate = np.maximum(curve(TR["landing"], t_), 0); cum = np.cumsum(rate) * .002; n = int(cum[-1]); times = np.interp((np.arange(n) + rng.random(n)) , cum, t_); K = {k: Takes(k, rng) for k in ("bounce", "tick", "clack", "shard", "stoolhit", "pipe")}
    for i, t in enumerate(times):
        d = .25 + 5 * rng.random() ** 1.3; u = rng.random(); lone = np.interp(t, [55.2, 57], [0, 1]); k = "bounce" if u < .60 else "tick" if u < .80 else "clack" if u < .92 else "shard" if u < .955 else "stoolhit" if u < .985 else "pipe"
        x = K[k].next(rng.uniform(.8, 1.2)); x = x[:int(.09 * SR)] if t < 55 and len(x) > 4400 else x; x = far(x, d) if i % 3 == 0 or lone > 0 else x; put(o, pan(x, rng.uniform(-1, 1)), t, (.34 if k != "pipe" else .10) * fall(d) * np.exp(rng.normal(0, .45)))
    r = curve(TR["landing"]); r = np.maximum(r, 0) * ((TT > FAST0) & (TT < 60)); g = (r / max(r.max(), 1)) ** .62; a = FAST0 - .1; b = 59.
    roar = .9 * filt(bed("pour", rng, a, b, only=("535286", "34175", "759542"), seg=(.7, 1.5)), 100) + .8 * filt(bed("hail", rng, a, b, seg=(.8, 1.6)), 200) + 1.0 * bed("bed_floor", rng, a, b, seg=(.8, 1.7)) + .8 * filt(bed("pour", rng, a, b, only=("271130",), r=.7), 45, 700); lay(o, roar, a, 1.35 * g)
    Bk = Takes("bucket", rng); ST = BANK["stool/0"]; sh = Takes("shard", rng); GB = Takes("glassbig", rng, ("R28_09_Big_Glass_Breaks", "R28_11_Glass_Windows_Break", "R28_12_Glass_Windows_Break")); Th = Takes("thump", rng); dl = lambda e: e.get("dist", 2.) / 343 * 0
    for e in of("bucket"):
        t, p, d = e["t"], e.get("pan", 0), e.get("dist", 2.); g = db(e.get("loud", 0))
        for i, (dt, v) in enumerate([(0, 1), (.09, .45), (.21, .6), (.38, .35), (.62, .42), (.95, .25), (1.4, .16)]): put(o, pan(Bk.next(1 + rng.normal(0, .02), .01), p), t + dt, .62 * v * g)
    for e in of("stool"): on = int(np.argmax(np.abs(ST).max(1) > .3)); x = ST[max(0, on - 40):]; L_ = e.get("dur", 3.); put(o, pan(ease(x[:int(L_ * SR)], .0005, min(.5, .6 * L_)), e.get("pan", 0), .3), e["t"], .75 * db(e.get("loud", 0)))
    for e in of("glass_lands"):
        put(o, pan(GB.next(rng.uniform(.9, 1.15)), e.get("pan", 0), .4), e["t"], .42 * db(e.get("loud", 0)))
        for _ in range(16): put(o, pan(sh.next(rng.uniform(.9, 1.3)), np.clip(e.get("pan", 0) + rng.normal(0, .25), -1, 1)), e["t"] + rng.gamma(1.6, .22), .13 * np.exp(rng.normal(0, .5)))
    def rolling(e, da, db_, gain, r, dry):
        L = e.get("dur", 2.); x = bed("roll_one", rng, 0, L + .1, only=("564052", "707545"), r=r, seg=(1.2, 2.2), pick=.1) ; y = filt(bed("roll_one", rng, 0, L + .1, only=("661650",), r=r * .8, seg=(1., 2.)), 300, 6500); x = filt(x, 110) + .5 * y; v = np.linspace(0, 1, len(x)); dist = da + (db_ - da) * v; return x, v, dist
    for e in of("stray_ball"):
        d = e.get("dist", 2.); x, v, _ = rolling(e, d, d, 1, 1., 0); w = np.minimum(v / .12, 1) * (1 - v) ** 1.4; p = (np.linspace(e.get("pan_from", 0), e.get("pan_to", 0), len(x)) + 1) * np.pi / 4; m = far(x, d).mean(1) * w * fall(d) * 1.1; put(o, np.stack([m * np.cos(p), m * np.sin(p)], 1).astype("f4"), e["t"], 1.4)
        dt, tt, g = .30, e["t"] - .9, .24
        while dt > .03: put(o, pan(K["bounce"].next(1, .03), e.get("pan_from", 0)), tt, g * fall(d) * 1.6); tt += dt; dt *= .72; g *= .74
    for e in of("last_roll"):
        x, v, dist = rolling(e, e.get("dist_from", 1.4), e.get("dist_to", .1), 1, .82, 1); L = len(x); g = fall(dist) * np.minimum(v / .15, 1) * (1 - .35 * v) * np.minimum((1 - v) / .012, 1); lp = filt(x, hi=3000, order=1); q = np.clip(dist / 1.4, 0, 1)[:, None]; x = x * (1 - q) + lp * q; p = (np.linspace(e.get("pan_from", 0), e.get("pan_to", 0), L) + 1) * np.pi / 4; m = x.mean(1) * g; put(o, np.stack([m * np.cos(p), m * np.sin(p)], 1).astype("f4") * 1.414, e["t"], .62)
    return o
STEMS = dict(roll=roll, machine=machine, cracks=cracks, burst=burst, landing=landing)
def work(k): x = np.nan_to_num(STEMS[k]()); np.save(f"{HERE}/tmp/{k}.npy", x.astype("f4")); return k
if __name__ == "__main__":
    import multiprocessing as mp; os.makedirs(HERE + "/stems", exist_ok=True); os.makedirs(HERE + "/tmp", exist_ok=True); only = [a for a in sys.argv[1:] if a in STEMS] or list(STEMS)
    with mp.get_context("fork").Pool(5) as p:
        for k in p.imap_unordered(work, only): print("made", k, flush=True)
    from mix import limit; S = {k: np.load(f"{HERE}/tmp/{k}.npy") for k in STEMS}; S["cracks"] = limit(S["cracks"], 3.5, .002, .05)[0].astype("f4"); S["burst"] = limit(S["burst"], 4, .003, .10)[0].astype("f4"); S["landing"] = limit(S["landing"], 6, .003, .08)[0].astype("f4"); S["roll"] = limit(S["roll"], 3, .003, .08)[0].astype("f4")
    # the place: glass and brass right around us at first, the brick hall more and more as the camera leaves the drum
    out = np.clip(tr("out"), 0, 1)[:, None]; hall = ir("579114", d=2.6, lo=70, hi=9000); drum = ir("501552", d=.45, lo=150); q = np.clip((TT - 57) / 1.5, 0, 1)[:, None]
    dry = S["roll"] * .55 + S["machine"] * .8 + S["cracks"] * .9 + S["burst"] * .8; froz = ((TT > SLOW1) & (TT < FAST0))[:, None]
    wet = conv(dry * (.10 + .30 * out) + S["burst"] * uniform_filter1d(froz * .45, 9600, axis=0) + S["landing"] * (.33 + .22 * q), hall) * .55 + conv(dry * (1 - out) * .42, drum) * .55
    tone = filt(detone("room", 0)[:N], 60); tone = tone / rms(tone) * db(-57); S["room"] = wet + tone * (.25 + .75 * np.maximum(out, 0)) * np.clip((TT + .02) / .3, 0, 1)[:, None]
    for k, x in S.items(): save(f"{HERE}/stems/{k}.wav", x * .5); print(f"{k:9s} peak {ldb(np.abs(x).max()):6.1f} dB   " + " ".join(f"{ldb(rms(x[int(a * SR):int((a + 2) * SR)])):.0f}" for a in range(0, 62, 2)))
