"""Picture against sound, over the whole film. On the laptop (needs review/astra/picture.csv from lead/curves.py):  python lead/fit.py [picture.csv] [out folder] [track, D46]
Writes sound.csv (one line per film frame: loudness of mix, music, effects in dB, attack strength) and chart_01.jpg ... (10 seconds each: picture above, sound below, beats, bars and joins marked)."""
import csv, json, os, sys
import numpy as np, soundfile as sf
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path.insert(0, H + "/src"); import film; V = sys.argv[3] if len(sys.argv) > 3 else "D46"; P = sys.argv[1] if len(sys.argv) > 1 else f"{H}/review/astra/picture.csv"; O = sys.argv[2] if len(sys.argv) > 2 else f"{H}/review/astra"
R = list(csv.DictReader(open(P))); col = lambda k: np.array([float(r[k]) if r[k] else np.nan for r in R]); n = len(R); t = np.arange(n) / 60
S = {}
for k, f in (("mix", f"wide-open_{V}.wav"), ("music", f"{V}_music.wav"), ("effects", f"{V}_effects.wav")):
    x, sr = sf.read(f"{H}/music/mix/{f}"); x = x.mean(1); hop = sr // 60; w = int(sr * .05); c = np.r_[0, np.cumsum(x * x)]; i = np.arange(n) * hop; a, b = np.clip(i - w // 2, 0, len(x)), np.clip(i + w // 2, 0, len(x)); S[k] = 10 * np.log10((c[b] - c[a]) / np.maximum(b - a, 1) + 1e-9)
    if k in ("music", "effects"):                     # attacks: growth of the spectrum from one frame to the next, louder bands count by their logarithm
        W = 2048; win = np.hanning(W); Z = np.stack([np.log1p(200 * np.abs(np.fft.rfft(np.pad(x, (W // 2, W))[j:j + W] * win))) for j in i]); d = np.maximum(np.diff(Z, axis=0, prepend=Z[:1]), 0).mean(1); S[k + "_attack"] = d / np.percentile(d, 99.5)
beats = json.load(open(f"{H}/music/beats_{V}.json")); B = np.array(beats["beats"]); bars = np.array(beats["bars"])
with open(f"{O}/sound.csv", "w", newline="") as h:
    w = csv.writer(h); w.writerow(["frame", "second"] + list(S)); [w.writerow([i, f"{i / 60:.3f}"] + [f"{S[k][i]:.4g}" for k in S]) for i in range(n)]
sm = lambda x, k=5: np.convolve(np.pad(np.nan_to_num(x), k // 2, mode="edge"), np.ones(k) / k, "valid")[:n]
glide, rush, new, light, kick = (col(k) for k in ("glide", "rush", "new", "light", "kick")); J = [j / 60 for j in film.JOINS]
for q in range(int(np.ceil(n / 600))):
    a, b = q * 10, min(q * 10 + 10, n / 60); m = (t >= a) & (t < b); fig, ax = plt.subplots(4, 1, figsize=(19, 10), sharex=True, gridspec_kw=dict(height_ratios=[3, 2, 3, 2], hspace=.08))
    ax[0].plot(t[m], sm(glide)[m], c="#1f5fbf", lw=1.6, label="movement of the picture (widths a second)"); ax[0].plot(t[m], sm(rush)[m], c="#7fb0ee", lw=1, label="its fastest tenth"); ax[0].plot(t[m], np.minimum(kick, 2)[m], c="#d0342c", lw=.9, label="kick (jumps out of its line)"); ax[0].set_ylim(0, 3); ax[0].legend(loc="upper right", ncol=3, fontsize=9)
    ax[1].plot(t[m], sm(new)[m], c="#2e8b57", lw=1.6, label="share of the picture that is new .3 s later"); ax[1].plot(t[m], light[m], c="#d39b16", lw=1.6, label="brightness"); ax[1].set_ylim(0, 1.05); ax[1].legend(loc="upper right", ncol=2, fontsize=9)
    ax[2].plot(t[m], S["music"][m], c="#5b3fa0", lw=1.4, label="music, dB"); ax[2].plot(t[m], S["effects"][m], c="#c06a1a", lw=1.1, label="effects, dB"); ax[2].set_ylim(-60, 0); ax[2].legend(loc="upper right", ncol=2, fontsize=9)
    ax[3].plot(t[m], S["music_attack"][m], c="#5b3fa0", lw=1, label="attacks, music"); ax[3].plot(t[m], S["effects_attack"][m], c="#c06a1a", lw=1, label="attacks, effects"); ax[3].set_ylim(0, 1.2); ax[3].legend(loc="upper right", ncol=2, fontsize=9)
    for x in ax:
        [x.axvline(v, c="#bbbbbb", lw=.6) for v in B if a <= v < b]; [x.axvline(v, c="#555555", lw=1.2) for v in bars if a <= v < b]; [x.axvline(v, c="#d0342c", lw=1.2, ls="--") for v in J if a <= v < b]; x.set_xlim(a, a + 10); x.set_xticks(np.arange(a, a + 10.01, .5)); x.grid(axis="y", alpha=.25)
    ax[0].set_title(f"{a} to {a + 10} s.   thin grey: beats, dark: bars, red dashes: joins of the parts", fontsize=11); fig.savefig(f"{O}/chart_{q + 1:02d}.jpg", dpi=95, bbox_inches="tight"); plt.close(fig)
print("sound.csv and charts in", os.path.abspath(O))
