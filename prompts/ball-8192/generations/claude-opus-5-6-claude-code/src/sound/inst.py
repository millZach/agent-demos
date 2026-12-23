"""Prepares the played notes: finds every note's true pitch, where it really begins, how long it holds -> inst.npz + inst.json"""
import sys, os, glob, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from concurrent.futures import ProcessPoolExecutor
NAMES = ["C", "Cs", "D", "Ds", "E", "F", "Fs", "G", "Gs", "A", "As", "B"]; name = lambda m: NAMES[int(round(m)) % 12] + str(int(round(m)) // 12 - 1); hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def pitch(m, guess=None):
    """Fundamental in Hz: comb over the harmonics, refined on the strongest partials."""
    n = min(len(m), int(2.2 * SR)); s = max(0, (len(m) - n) // 3); x = m[s:s + n] * np.hanning(n); F = np.abs(np.fft.rfft(x, 2 ** 18)); fr = np.fft.rfftfreq(2 ** 18, 1 / SR); F = np.sqrt(F); F -= uniform_filter1d(F, 400); F = np.maximum(F, 0); bw = fr[1]
    c = hz(np.arange(28, 100, .1)) if guess is None else hz(np.arange(guess - 1.2, guess + 1.2, .02)); best = max(c, key=lambda f: sum(F[int(round(f * h / bw)) - 1:int(round(f * h / bw)) + 2].max() * .82 ** h for h in range(1, 9) if f * h < 20000) - (.75 * sum(F[int(round(f * (h + .5) / bw)) - 1:int(round(f * (h + .5) / bw)) + 2].max() * .82 ** h for h in range(0, 8)) if guess is None else 0))
    P = []; W = []
    for h in range(1, 7):
        k = int(round(best * h / bw)); r = max(2, int(best * h * .012 / bw)); z = F[k - r:k + r + 1]
        if len(z) == 2 * r + 1 and z.max() > 0: j = int(z.argmax()); P.append((k - r + j) * bw / h); W.append(z.max())
    return float(np.average(P, weights=W)) if P else float(best)
def info(x, guess=None):
    m = x.mean(1); e = env(x, 25)[::48]; pk = np.percentile(e, 97); a = int(np.argmax(e > .06 * pk)); h = int(np.argmax(e > .6 * pk)); z = np.nonzero(e > .30 * pk)[0][-1]
    return a, h, int(z), float(pk)
def vs(f):
    x = load(f); b = os.path.basename(f)[:-4]; k = b.split("__")[0]; a, h, z, pk = info(x); x = x[max(0, a - 10) * 48:]; f0 = pitch(x.mean(1)[(h - a) * 48:]); v = 3 if "_v3" in b else 2 if "_v2" in b else 1
    return [(k, v, f0, h - a + 10, z - a + 10, pk, x, b)]
def iowa(f):
    x = load(f); b = os.path.basename(f); kind = "pz" if "pizz" in b else "sc"; v = dict(pp=1, mf=2, ff=3)[b.split(".")[2]]; e = env(x, 40)[::48]; g = e > max(e.max() * .02, np.percentile(e, 5) * 4); out = []; i = 0
    while i < len(g):
        if g[i]:
            j = i
            while j < len(g) and g[j:j + 120].any(): j += 1
            if j - i > (250 if kind == "pz" else 900):
                y = x[max(0, i - 30) * 48:(j + 100) * 48]; a, h, z, pk = info(y); y = y[max(0, a - 10) * 48:]; f0 = pitch(y.mean(1)[(h - a) * 48 if kind == "sc" else 0:]); out.append((kind, v, f0, h - a + 10, z - a + 10, pk, y, b + f"#{len(out)}"))
            i = j
        i += 1
    return out
def hp(f):
    x = load(f); m = np.abs(x).max(1); on = int(np.argmax(m > .2 * m.max())); x = x[max(0, on - 20):]; x = x[:int(9 * SR)]; f0 = pitch(x.mean(1)[4000:]); e = env(x, 25)[::48]
    return [("hp", 1, f0, 1, len(e), float(np.abs(x).max()), ease(x, .0003, 1.0), os.path.basename(f)[:-4])]
if __name__ == "__main__":
    J = [(vs, f) for f in sorted(glob.glob(HERE + "/raw/vsco/*.wav"))] + [(iowa, f) for f in sorted(glob.glob(HERE + "/raw/iowa/*.aif"))] + [(hp, f) for f in sorted(glob.glob(HERE + "/raw/handpan/*.mp3"))]; A = {}; T = []
    with ProcessPoolExecutor(12) as ex:
        for R in [ex.submit(a, b) for a, b in J]:
            for k, v, f0, h, z, pk, x, b in R.result():
                m = 69 + 12 * np.log2(f0 / 440); i = len(T); T.append(dict(i=i, k=k, v=v, midi=round(m, 3), att=h, hold=z, pk=pk, src=b)); A[str(i)] = x.astype("f4")
    np.savez(HERE + "/inst.npz", **A); json.dump(T, open(HERE + "/inst.json", "w"))
    for k in dict.fromkeys(t["k"] for t in T):
        for v in sorted({t["v"] for t in T if t["k"] == k}):
            Q = sorted((t for t in T if t["k"] == k and t["v"] == v), key=lambda t: t["midi"]); print(k, "v", v, len(Q), " ".join(f"{name(t['midi'])}{(t['midi'] - round(t['midi'])) * 100:+.0f}:{t['att']}ms/{t['hold'] / 1000:.1f}s" for t in Q))
