"""Plays scores.py on the sampled grand (Salamander V3) with human timing, pedal, sympathetic strings and room.
  py/bin/python sound/piano.py A        writes sound/work/piano_A.wav (dry + room), notes_A.json"""
import sys, json, re, pathlib, zlib
import numpy as np, soundfile as sf
from scipy.signal import resample_poly, fftconvolve, butter, sosfilt, sosfiltfilt, firwin
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
from scores import SCORES, bars
SR, N = 48000, 50 * 48000
WORK = HERE / "work"; WORK.mkdir(exist_ok=True)
SAL = HERE / "lib/sal2"
STEP = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
db = lambda x: 10 ** (x / 20)


def midi(n):
    m = re.match(r"([A-G])([#b]?)(-?\d)", n); return 12 * (int(m[3]) + 1) + STEP[m[1]] + dict(zip(["#", "b", ""], [1, -1, 0]))[m[2]]


def clock(sc):
    """(bar, beat) -> film second: smooth tempo through the anchors, and inside a bar a little push first and time at its end."""
    ks = sorted(sc["anchors"]); at = lambda k: k * sc["meter"]
    f = PchipInterpolator([at(k) for k in ks], [sc["anchors"][k] for k in ks], extrapolate=True)

    def t(bar, beat):
        x = bar * sc["meter"] + beat; p = (beat / sc["meter"]) % 1; L = float(f(x + 1) - f(x)) * sc["meter"]; return float(f(x)) - .009 * L * np.sin(2 * np.pi * p)
    return t


def perform(key):
    """The written notes become played ones: start, key release, end of sound, weight."""
    sc = SCORES[key]; T = clock(sc); rng = np.random.default_rng(zlib.crc32(key.encode()) + 7); notes = []
    ped = [T(float(b), x) for b, xs in sc["ped"].items() for x in xs] + sc["xped"]; ped = sorted(ped)
    for bar, voice, b, chord, d, v in bars(sc["text"]):
        lean = chord.endswith(">"); names = chord.rstrip(">").split("+")
        if bar == "x":
            t0, t1 = b, b + d
        else:
            t0, t1 = T(float(bar), b), T(float(bar), b + d)
        lag = {"M": 0, "X": 0, "S": .006, "H": .012, "L": -.012 if b == 0 else .010}[voice] + (.034 if lean else 0)      # bass a hair early, melody sings, the middle behind
        for i, n in enumerate(names):
            w = v + rng.normal(0, 1.3) - (0 if i == len(names) - 1 or voice != "M" else 5)
            s = t0 + lag + .017 * i + (0 if voice == "X" else np.clip(rng.normal(0, .0065), -.013, .013)); notes.append(dict(voice=voice, g=dict(M=2.0, X=0, H=-2.8, L=-2.8, S=-1.0)[voice], name=n, midi=midi(n), t=s, off=max(t1 - .02, s + .12) + .012 * rng.random(), vel=float(np.clip(w, 14, 100))))
    # pedal: up shortly after the new bass has been struck, down again a fifth of a second later
    lift = [p + .055 for p in ped if p + .055 < 45] + [44.75] + [p + .055 for p in ped if p > 46.3]
    for n in notes:
        nxt = [p for p in lift if p > max(n["off"] - .13, n["t"] + .1)]; same = [m["t"] for m in notes if m["midi"] == n["midi"] and m["t"] > n["t"] + .02]
        # a key still held when the pedal comes up keeps sounding until the next change after it is let go
        n["end"] = min(min(nxt) if nxt else 60, min(same) if same else 60)
    return sorted(notes, key=lambda n: n["t"]), lift


# ---- the instrument
_cache = {}
TUNE = [10, 13, 11, -3, -9, -9, -11, -7, -4, 0, -6, -3, -3, -6, -3, 0, -4, -8, -8, -5, -7, -8, -12, -13, -12, -17, -17, -27, -38, -38]          # cents, the retuning of Markus Fiedler
ROOTS = [21 + 3 * i for i in range(30)]; NM = {0: "C", 3: "Ds", 6: "Fs", 9: "A"}


def sample(root, layer):
    k = (root, layer)
    if k not in _cache: _cache[k] = np.load(HERE / f"lib/npy/{root}_{layer}.npy", mmap_mode="r")
    return _cache[k]


def level(x):
    return float(np.sqrt((x[:int(.5 * SR)] ** 2).mean()) + 1e-9)


def table():
    """How loud every sampled key and layer is; cached. Then a smooth wish: louder keys are pulled most of the way to the line of their neighbours."""
    f = WORK / "levels.json"
    if f.exists(): return np.array(json.loads(f.read_text()))
    a = np.array([[20 * np.log10(level(sample(r, l))) for l in range(1, 13)] for r in ROOTS]); _cache.clear(); f.write_text(json.dumps(a.tolist())); return a


LV = None


def note(m, vel, sec=18.0):
    """One struck key, stereo. The layer is chosen a little softer than the weight, so the hammer stays felt-like."""
    global LV
    if LV is None: LV = table()
    r = min(ROOTS, key=lambda q: (abs(q - m), q)); i = ROOTS.index(r); lay = float(np.clip(vel * .92 / 8 + .5, 1, 12)); l = int(np.clip(round(lay), 1, 12)); x = sample(r, l)
    smooth = gaussian_filter1d(LV, 2.0, axis=0, mode="nearest"); want = np.interp(lay, np.arange(1, 13), smooth[i]); g = want - LV[i, l - 1] + (.5 * (np.interp(lay, np.arange(1, 13), smooth[12]) - want) if m > 60 else 0) + .15 * (vel - 60)      # the high strings speak a little more than they would
    ratio = 2 ** ((m - r + TUNE[i] / 100) / 12); up = _over(r, l, min(len(x), int(sec * ratio * SR) + 200)); n = int((len(up) - 8) / 4 / ratio); p = np.arange(n) * ratio * 4; j = p.astype(int); f = (p - j)[:, None].astype("float32"); x = up[j] * (1 - f) + up[j + 1] * f
    return x * db(g)


_ov = {}


def _over(r, l, n):
    if (r, l) not in _ov or len(_ov[r, l]) < n * 4 - 8: _ov[r, l] = resample_poly(sample(r, l)[:n], 4, 1).astype("float32")
    return _ov[r, l]


def ends(n, m, length):
    """Damper: low strings take longer to stop; the top octave and a half has no dampers."""
    tau = .30 * 2 ** (-(m - 36) / 24) if m < 90 else 1.2; return np.exp(-np.arange(length) / SR / np.clip(tau, .06, 1.2))


def render(key, tail=True):
    notes, lift = perform(key); dry = np.zeros((N + SR * 2, 2), "float32"); mech = np.zeros_like(dry)
    for n in notes:
        x = note(n["midi"], n["vel"], min(n["end"], 52) - n["t"] + 1.7); a = int(n["t"] * SR); L = min(len(x), int((n["end"] - n["t"]) * SR)); rel = min(int(1.6 * SR), len(x) - L); y = x[:L + max(rel, 0)].copy()
        if rel > 0: y[L:] *= ends(n, n["midi"], rel)[:, None]; y[-min(400, rel):] *= np.linspace(1, 0, min(400, rel))[:, None]
        b = min(a + len(y), len(dry)); dry[a:b] += y[:b - a] * db(n["g"])
        f = SAL / f"rel{n['midi'] - 20}.flac"                       # the sound of the key coming back up
        if f.exists() and n["t"] > .1:
            z, _ = sf.read(f, dtype="float32", always_2d=True); a = int(n["off"] * SR); b = min(a + len(z), len(mech)); mech[a:b] += z[:max(b - a, 0)] * db(-50 if 32 < n["t"] < 45 else -38)
    for i, p in enumerate([q for q in lift if q != 44.75]):                                  # felt and wood of the pedal
        for nm, dt, g in (("pedalU", 0, -10), ("pedalD", .19, -16)):
            f = SAL / f"{nm}{1 + i % 2}.flac"
            if f.exists():
                z, _ = sf.read(f, dtype="float32", always_2d=True); a = int((p + dt) * SR); b = min(a + len(z), len(mech)); mech[a:b] += z[:max(b - a, 0)] * db(g)
    # strings that were not struck answer: the piano's own quiet notes, all together, as the resonance of the open strings
    f = WORK / "strings.npy"
    if f.exists(): res = np.load(f)
    else:
        rng = np.random.default_rng(5); res = np.zeros((SR * 4, 2), "float32")
        for r in ROOTS[:26]:
            for d in (0, 1, -1):
                x = note(r + d, 22, 4.1)[:SR * 4]; x = x / level(x); a = int(rng.uniform(.004, .05) * SR); res[a:len(x)] += x[:len(x) - a] * rng.choice([-1, 1])
        e = np.linspace(0, 1, int(.09 * SR)) ** 1.5; res[:len(e)] *= e[:, None]; res *= np.exp(-np.arange(len(res)) / SR / 1.6)[:, None]; res[-4800:] *= np.linspace(1, 0, 4800)[:, None]; res /= np.sqrt((res ** 2).sum(0)).max(); np.save(f, res)
    n = 2 ** 18; m = np.abs(np.fft.rfft(res, n, axis=0)).max(1); f = np.fft.rfftfreq(n, 1 / SR); lg = np.geomspace(25, 20000, 90); top = np.array([m[(f > a / 1.07) & (f < a * 1.07)].max() for a in lg]); res = np.fft.irfft(np.fft.rfft(res, n, axis=0) / (np.interp(f, lg, gaussian_filter1d(top, 1.2)) + 1e-9)[:, None], n, axis=0)[:len(res)]      # no string answers louder than any other
    sym = np.stack([fftconvolve(dry[:, c], res[:, c])[:len(dry)] for c in (0, 1)], 1); g = np.ones(len(dry)); tt = np.arange(len(dry)) / SR
    for p in lift: g *= 1 - .82 * np.exp(-((tt - p - .09) / .075) ** 2)
    sym *= db(-13) * g[:, None]
    x = dry + sym.astype("float32") + mech * db(-4)
    return x, notes, lift


def shelf(x, f, g, high=True):
    s = butter(1, f / (SR / 2), "high" if high else "low", output="sos"); return x + sosfilt(s, x, axis=0) * (db(g) - 1)


def tone(x):
    x = sosfilt(butter(2, 28 / (SR / 2), "high", output="sos"), x, axis=0); x = shelf(x, 3200, -5.0); x = shelf(x, 9000, -5.0); return shelf(x, 220, 1.2, False)      # felt: the edge of the hammer taken off, warmth kept


if __name__ == "__main__":
    k = sys.argv[1]; x, notes, lift = render(k); sf.write(WORK / f"dry_{k}.wav", tone(x)[:N], SR, subtype="FLOAT"); (WORK / f"notes_{k}.json").write_text(json.dumps(dict(notes=notes, lift=lift)))
    print(k, len(notes), "notes, peak", round(20 * np.log10(np.abs(x).max()), 1), "dB")
