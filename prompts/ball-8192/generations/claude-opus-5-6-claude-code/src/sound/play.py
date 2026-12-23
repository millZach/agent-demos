"""The players: handpan, string sections, solo cello, pizzicato. Real recorded notes only; tuning, touch, bowing and timing are shaped here."""
import json; from lib import *
INST = np.load(HERE + "/inst.npz"); TAB = json.load(open(HERE + "/inst.json")); _c = {}
for t in TAB:
    if "587416" in t["src"]: t["midi"] -= 12        # this pan note is A4, its octave is louder than its ground note
NN = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def m(n):
    if not isinstance(n, str): return n
    s = NN[n[0]]; k = 1
    while n[k] in "#b": s += 1 if n[k] == "#" else -1; k += 1
    return 12 * (int(n[k:]) + 1) + s
SEAT = dict(vn=-.42, vnt=-.42, svn=-.25, va=-.12, vat=-.12, vc=.32, vct=.32, vcp=.3, sc=.12, cb=.42, cbp=.4)       # where everybody sits
PANPOS = {n: p for n, p in zip(range(45, 85), np.tile([-.32, .3, -.12, .38, -.38, .1], 7))}
class Band:
    def __init__(s, seed, beat):
        s.r = np.random.default_rng(seed); s.beat = beat; s.bus = {}; s.log = []; s.last = {}; s.drift = np.interp(np.arange(0, 70, .1), np.arange(0, 71, 1.7), np.cumsum(s.r.normal(0, .004, 42)) * .8); s.drift -= uniform_filter1d(s.drift, 60)
    def b(s, k): return s.bus.setdefault(k, np.zeros((N + SR * 6, 2), "f4"))
    def when(s, beat, loose=.006, tight=False):
        t = float(s.beat(beat)); return t + (0 if tight else float(np.interp(t, np.arange(len(s.drift)) * .1, s.drift)) + s.r.normal(0, loose))
    # ---- handpan: soft strokes are duller; the same note never sounds from the same recording twice in a row
    def pan(s, note, t, v, tight=False, ring=None, real=False):
        n = m(note); t = t if real else s.when(t, .005, tight); C = sorted((q for q in TAB if q["k"] == "hp"), key=lambda q: abs(q["midi"] - n) + (1.3 if s.last.get(("hp", n)) == q["i"] else 0) + s.r.uniform(0, .5)); q = C[0]; s.last[("hp", n)] = q["i"]
        x = smp(q); x = speed(x, 2 ** ((n - q["midi"]) / 12)); x = x / rms(x[:int(.35 * SR)]) * .1; f = hz_(n); v = float(np.clip(v * np.exp(s.r.normal(0, .06)), .05, 1.1)); soft = filt(x, hi=max(900, f * 3.2), order=1); hard = np.clip((v - .3) / .6, 0, 1); x = x * hard + soft * (1 - hard) * 1.05
        if ring: x = x[:int((ring + .5) * SR)].copy(); x[-int(.5 * SR):] *= np.cos(np.linspace(0, np.pi / 2, int(.5 * SR)))[:, None] ** 2
        p = PANPOS.get(int(n), 0) * .8; md = x.mean(1, keepdims=True); x = md * .62 + x * .38; a = (p + 1) * np.pi / 4; put(s.b("pan"), x * np.array([[np.cos(a), np.sin(a)]], "f4") * 1.414, t - 14 / SR, 1.0 * v ** 1.35); s.log.append(("pan", n, t, 0, v))
    # ---- bowed strings
    def one(s, k, n, L, dyn, bow):
        """L samples of a held note with a flat loudness; bow = take the real beginning of the stroke."""
        out = np.zeros((L, 2), "f4"); w3 = float(np.clip((dyn + 27) / 17, 0, 1))
        for lay_, w in ((1, np.sqrt(1 - w3)), (3, np.sqrt(w3))):
            if w < .12: continue
            vs = sorted({q["v"] for q in TAB if q["k"] == k}); v = vs[0] if lay_ == 1 else vs[-1] if k != "sc" else 2; C = [q for q in TAB if q["k"] == k and q["v"] == v and (k != "sc" or (q["hold"] - q["att"] > 2300 and q["midi"] > 43 and q["att"] < 1300))]
            C.sort(key=lambda q: abs(q["midi"] - n) + (1.1 if s.last.get((k, v)) == q["i"] else 0) + s.r.uniform(0, .3)); q = C[0]; s.last[(k, v)] = q["i"]; r = 2 ** ((n - q["midi"]) / 12); x = smp(q); real = bow and q["att"] < 420; a = 0 if real else int((min(q["att"], 1500) + (0 if bow else s.r.uniform(0, 500))) * 48); need = int(L * r) + 10; z = x[a:a + need]
            if len(z) < need: z = np.pad(z, ((0, need - len(z)), (0, 0)))
            z = speed(z, r)[:L]; e = env(z, 700); e = np.maximum(e, e.max() * .12); g = (.1 / np.maximum(uniform_filter1d(e, int(.5 * SR)), 1e-5)) ** .7 * rms(z[int(min(.3 * SR, L * .3)):]) ** 0; z = z * g[:, None]; z = z / max(rms(z[int(min(.25 * SR, L * .3)):max(int(L * .8), 10)]), 1e-5) * .1
            if real: h = min(int(q["att"] * 48 / r), L); z[:h] *= (np.linspace(.75, 1, h) ** 1)[:, None]
            out[:len(z)] += z * w
        return out
    def bow(s, k, note, t0, t1, dyn, end=None, a=.10, rel=.35, bowed=True, real=False, tight=False, bus=None, vib=0):
        """A held note from beat t0 to t1. dyn in dB (0 very loud, -30 a breath), end = dyn at the end. Long notes change the bow like a section does, never all at once."""
        n = m(note); T0 = t0 if real else s.when(t0, .010, tight); T1 = t1 if real else s.when(t1, .012); dur = max(T1 - T0, .15) + rel; L = int(dur * SR); dyn1 = dyn if end is None else end; o = np.zeros((L, 2), "f4"); hold = (2.1 if k == "sc" else 5.2) ; p = 0
        while p < L:
            seg = int(min(L - p, s.r.uniform(.8, 1.15) * hold * SR)); 
            if L - p - seg < 1.0 * SR: seg = min(L - p, int(hold * 1.5 * SR))
            f = int((.5 if k != "sc" else .16) * SR); x = s.one(k, n, seg, (dyn + dyn1) / 2, bowed and p == 0); w = np.ones(seg, "f4"); q = np.sin(np.linspace(0, np.pi / 2, min(f, seg // 2)))
            if p > 0: w[:len(q)] *= q
            if p + seg < L: w[-len(q):] *= q[::-1]
            o[p:p + seg] += x * w[:, None]
            if p + seg >= L: break
            p += seg - f
        v = np.linspace(0, 1, L); g = db(dyn + (dyn1 - dyn) * v + 1.6 * np.sin(np.pi * v) - 1.0); A, R = min(int(a * SR), L // 2), min(int(rel * SR), L // 2); g[:A] *= np.sin(np.linspace(0, np.pi / 2, A)) ** 1.5; g[-R:] *= np.cos(np.linspace(0, np.pi / 2, R)) ** 1.5
        o *= g[:, None]; c = SEAT[k]; md = o.mean(1, keepdims=True); o = md * .5 + o * .5; al = (c + 1) * np.pi / 4; o = o * np.array([[np.cos(al), np.sin(al)]], "f4") * 1.414; lead = .05 if bowed else a * .45; put(s.b(bus or k), o, T0 - lead); s.log.append((bus or k, n, T0, T1, dyn))
    def pluck(s, k, note, t, v, real=False, tight=False):
        n = m(note); t = t if real else s.when(t, .007, tight); vs = sorted({q["v"] for q in TAB if q["k"] == k}); V = vs[-1] if v > .5 else vs[0]; C = [q for q in TAB if q["k"] == k and q["v"] == V and q["att"] < 70]; C.sort(key=lambda q: abs(q["midi"] - n) + (1.6 if s.last.get((k, V)) == q["i"] else 0) + s.r.uniform(0, .4)); q = C[0]; s.last[(k, V)] = q["i"]
        x = speed(smp(q), 2 ** ((n - q["midi"]) / 12)); on = int(np.argmax(np.abs(x).max(1) > .25 * np.abs(x).max())); x = ease(x[max(0, on - 60):int(on + 1.8 * SR)], .001, .4); x = x / np.abs(x).max() * .5; al = (SEAT[k] + 1) * np.pi / 4; put(s.b(k), x * np.array([[np.cos(al), np.sin(al)]], "f4") * 1.414, t - 60 / SR, v ** 1.3); s.log.append((k, n, t, 0, v))
def hz_(n): return 440 * 2 ** ((n - 69) / 12)
def smp(q):
    if q["i"] not in _c: _c[q["i"]] = np.nan_to_num(INST[str(q["i"])][:int((13 if q["k"] != "hp" else 9) * SR)])
    return _c[q["i"]]
def finish(B, gains, sends, hall, hall2, level=-20., shape=None):
    """Seats, room and level. Close players dry, the section further back."""
    dry = np.zeros((N + 6 * SR, 2), "f4"); wet = dry.copy()
    for k, x in B.bus.items(): g = db(gains.get(k, 0)); y = filt(x, 32, None, 1) * g; dry += y; wet += y * sends.get(k, .3)
    y = dry + .62 * conv(filt(wet, 120, 7500, 1), hall) + .38 * conv(filt(wet, 160, 5200, 1), hall2); y = y[:N]
    if shape is not None: y = y * shape[:, None]
    p = f"{HERE}/tmp/_lv{os.getpid()}.wav"; save(p, y / max(np.abs(y).max(), 1e-6) * .5); l = loudness(p)[0]; os.remove(p); return y / max(np.abs(y).max(), 1e-6) * .5 * db(level - l)
