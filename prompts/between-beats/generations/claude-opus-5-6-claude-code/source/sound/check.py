"""Pictures and numbers. py/bin/python sound/check.py A -> work/score_A.png (the notes), work/mix_A.png (loudness curve, spectrogram, stems), and prints what it finds."""
import json
from util import *
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.signal import spectrogram
PL = [(0, "person"), (4, "skin"), (9.2, "blood"), (13.5, "white cell"), (17.9, "cell"), (23.3, "DNA"), (28, "atoms"), (32.3, "in the atom"), (36.8, "nucleus"), (42, "beyond"), (45, "snap"), (46.3, "person")]
COL = dict(M="#c0392b", X="#8e44ad", H="#e59866", L="#1f618d", S="#27ae60"); NN = "C C# D Eb E F F# G Ab A Bb B".split()


def marks(a, y=None):
    for t, n in PL:
        a.axvline(t, color="k", lw=.6, alpha=.5)
        if y is not None: a.text(t + .1, y, n, fontsize=9)


def score(k):
    from piano import SCORES, clock
    J = json.loads((WORK / f"notes_{k}.json").read_text()); ns = J["notes"]; fig, a = plt.subplots(figsize=(26, 11)); mel = [n for n in ns if n["voice"] in "MX"]
    for n in ns:
        a.plot([n["t"], min(n["end"], 50)], [n["midi"]] * 2, color=COL[n["voice"]], alpha=.16, lw=5); a.plot([n["t"], n["off"]], [n["midi"]] * 2, color=COL[n["voice"]], alpha=min(1, .3 + n["vel"] / 110), lw=3 + n["vel"] / 14, solid_capstyle="butt")
        if n["voice"] in "MX": a.text(n["t"], n["midi"] + .7, n["name"], fontsize=8)
    a.vlines(J["lift"], 21, 23, color="k", lw=1)
    sc = SCORES[k]; T = clock(sc)
    for b, c in sc["chords"].items(): a.text(T(float(b), 0), 24, c, fontsize=10, color="#1f618d")
    marks(a, 104); a.set_xlim(0, 50); a.set_xticks(range(0, 51, 2)); a.set_yticks(range(24, 109, 12), [f"C{i}" for i in range(1, 9)]); a.grid(alpha=.25); a.set_title(f'{k} "{sc["name"]}", {sc["key"]}'); plt.tight_layout(); plt.savefig(WORK / f"score_{k}.png", dpi=62); plt.close()
    # what sounds together: seconds of rough overlap (minor seconds and ninths among sounding notes, weighted by what is left of them)
    bad = []
    for i, n in enumerate(ns):
        for m in ns[:i]:
            if m["end"] - n["t"] > .35 and abs(n["midi"] - m["midi"]) in (1, 13) and min(n["midi"], m["midi"]) < 76 and n["t"] - m["t"] < 2.5: bad.append((round(n["t"], 1), m["name"], n["name"], m["voice"] + n["voice"], round(min(m["end"], n["end"]) - n["t"], 1)))
    print(k, len(ns), "notes; close seconds:", bad); ks = [T(b, 0) for b in range(1, int(max(sc["anchors"])))]; print("  quarter/eighth per minute by bar:", [int(60 * sc["meter"] / (y - x)) for x, y in zip(ks, ks[1:])])


def voices(k):
    """How far every melody note stands above the loudest accompanying note struck near it, and the loudness line of the melody."""
    import piano; ns, _ = piano.perform(k); lv = [20 * np.log10(piano.level(piano.note(n["midi"], n["vel"], .6)) + 1e-9) + n["g"] for n in ns]; o = []
    for n, a in zip(ns, lv):
        if n["voice"] in "MX": near = [b for m, b in zip(ns, lv) if m["voice"] in "HLS" and abs(m["t"] - n["t"]) < .45]; o.append(f'{n["t"]:.1f} {n["name"]} {a:.0f}' + (f' ({a - max(near):+.0f})' if near else ""))
    print(k, "melody loudness (above the rest):", ", ".join(o))


def bloom(k):
    """Does a note swell after it was struck (it must only fade)? Compares the finished piano with the untouched keys."""
    x, _ = sf.read(OUT / f"piano_{k}.wav", always_2d=True); J = json.loads((WORK / f"notes_{k}.json").read_text())["notes"]; ts = sorted({round(n["t"], 2) for n in J}); o = []
    for a, b in zip(ts, ts[1:]):
        if b - a > .62 and a < 44:
            r = lambda u, v: rms(x[int((a + u) * SR):int((a + v) * SR)]); o.append((a, round(float(r(.4, .6) - r(.05, .25)), 1)))
    print(k, "change of loudness half a second after a note:", o)


def mix(k, f=None):
    x, _ = sf.read(f or OUT / f"{k}.wav", always_2d=True); n = 4800; e = 20 * np.log10(np.sqrt((x[:len(x) // n * n] ** 2).mean(1).reshape(-1, n).mean(1)) + 1e-7); fig, a = plt.subplots(3, 1, figsize=(26, 15), height_ratios=[1, 1, 1.6])
    t = np.arange(len(e)) * .1; a[0].plot(t, e, "k", lw=1.5); d = OUT / f"stems_{k}"
    if d.exists():
        for p in sorted(d.glob("*.flac")): y, _ = sf.read(p, always_2d=True); a[0].plot(t, 20 * np.log10(np.sqrt((y ** 2).mean(1).reshape(-1, n).mean(1)) + 1e-7), lw=.9, label=p.stem)
        a[0].legend(ncol=8)
    a[0].set_ylim(-75, 0); a[0].grid(alpha=.4); marks(a[0], -4); z = x[int(44.8 * SR):int(47.4 * SR)]; a[1].plot(44.8 + np.arange(len(z)) / SR, z[:, 0], lw=.4); a[1].axvline(46.3, color="r", lw=.6); a[1].set_xlim(44.8, 47.4); a[1].grid(alpha=.3)
    f, tt, S = spectrogram(x.mean(1).astype("f4"), SR, nperseg=8192, noverlap=6144); fb = np.geomspace(25, 16000, 330); I = np.array([S[(np.searchsorted(f, u) - 1 if np.searchsorted(f, v) <= np.searchsorted(f, u) else np.searchsorted(f, u)):np.searchsorted(f, v) + 0 or None].max(0) if np.searchsorted(f, v) > np.searchsorted(f, u) else S[np.searchsorted(f, u)] for u, v in zip(fb, fb[1:])])
    a[2].imshow(10 * np.log10(I + 1e-13), origin="lower", aspect="auto", extent=(tt[0], tt[-1], np.log10(25), np.log10(16000)), vmin=-112, vmax=-38, cmap="magma"); a[2].set_yticks(np.log10([50, 100, 200, 500, 1000, 2000, 5000, 10000]), "50 100 200 500 1k 2k 5k 10k".split()); marks(a[2])
    for c in a[::2]: c.set_xlim(0, 50); c.set_xticks(range(0, 51, 2))
    plt.tight_layout(); plt.savefig(WORK / f"mix_{k}.png", dpi=58); plt.close(); h = np.abs(np.diff(np.pad(x.mean(1), (1, 0)), n=2)); w = np.sort(h[:int(44.9 * SR)])[-1]; j = int(np.argmax(h[:int(44.9 * SR)]))
    k0 = int(46.2 * SR); y = np.abs(x[k0:k0 + SR // 5]).max(1); print(k, "len", len(x) / SR, "| sharpest jump before the snap", round(float(w), 4), "at", round(j / SR, 3), "| peak", round(20 * np.log10(np.abs(x).max()), 2), "| loudness by place", {n: round(float(20 * np.log10(np.sqrt((x[int(t0 * SR):int(t1 * SR)] ** 2).mean()) + 1e-9)), 1) for (t0, n), (t1, _) in zip(PL, PL[1:] + [(50, "")])})


if __name__ == "__main__":
    for k in sys.argv[1:]:
        if k in "ABC": score(k), voices(k), bloom(k)
        mix(k)
