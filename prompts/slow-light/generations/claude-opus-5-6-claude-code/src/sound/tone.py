"""Tone balance of each beat in third-octaves, and which stem owns each band.   python -I sound/tone.py out.jpg"""
import pathlib, sys
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, soundfile as sf
R = pathlib.Path(__file__).resolve().parent.parent; O = R / "out" / "sound"; import os; [sys.path.insert(0, str(pathlib.Path(os.environ.get("SOUND_IN") or R).resolve() / q)) for q in ("src", "take")]
import plan
B, P = plan.BEATS, plan.RUNNER["passes"]; BEATS = [("ledge", 0, B["go"]), ("walk", B["go"], B["edge"]), ("gap", B["edge"], B["foot"]), ("giants", B["foot"], 12.8), ("runner", P - .12, P + .28), ("stillness", P + .85, P + 1.2), ("torn clay", B["go2"] + .7, B["rim"] - .6), ("ring", B["rim"] + .2, B["touch"] - .1)]
F = 1000 * 2 ** (np.arange(-16, 14) / 3); STEMS = "breath wind horns water herd giantsteps runner steps small".split(); COL = dict(breath="#1b9e77", wind="#9aa7b1", horns="#7570b3", water="#1f78b4", herd="#8c510a", giantsteps="#543005", runner="#d7301f", steps="#e6ab02", small="#e7298a")
def third(x):
    X = np.abs(np.fft.rfft(x * np.hanning(len(x))[:, None], axis=0)) ** 2; f = np.fft.rfftfreq(len(x), 1 / 48000); return np.array([10 * np.log10(X[(f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))].sum() / len(x) ** 2 * 2 / .375 + 1e-14) for c in F])
x = sf.read(O / "slow_light.wav")[0]; S = {n: sf.read(O / "stems" / f"{n}.wav")[0] for n in STEMS}; G, A = plt.subplots(2, 4, figsize=(17, 7.5), constrained_layout=True, sharey=True)
for ax, (n, a, b) in zip(A.flat, BEATS):
    i = slice(int(a * 48000), int(b * 48000)); ax.semilogx(F, third(x[i]), "k", lw=2.2); [ax.semilogx(F, third(S[s][i]), color=COL[s], lw=1.2, label=s) for s in STEMS]; ax.set_ylim(-95, -10); ax.set_xticks([50, 100, 200, 500, 1000, 2000, 5000, 10000]); ax.set_xticklabels(["50", "100", "200", "500", "1k", "2k", "5k", "10k"], fontsize=7); ax.minorticks_off(); ax.grid(alpha=.3); ax.set_title(f"{n} {a:.1f} to {b:.1f} s", fontsize=9)
A[0, 0].legend(fontsize=7); G.savefig(sys.argv[1], dpi=78, pil_kwargs=dict(quality=88))
