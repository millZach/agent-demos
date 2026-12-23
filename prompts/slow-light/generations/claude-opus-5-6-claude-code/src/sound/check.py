"""Ears for someone who cannot listen: measures out/sound/slow_light.wav against the beats of the take and draws it.   python sound/check.py [picture folder]"""
import pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent
import os; IN = pathlib.Path(os.environ.get("SOUND_IN") or ROOT).resolve()
for q in (IN / "src", IN / "take", HERE): sys.path.insert(0, str(q))
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, soundfile as sf
import plan, path, dsp
from dsp import SR, blocks, lufs, truepeak, env
from scipy import signal
O = ROOT / "out" / "sound"; LOOK = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "look" / "sound"; STEMS = "breath wind horns water herd giantsteps runner steps small".split(); COL = dict(breath="#1b9e77", wind="#9aa7b1", horns="#7570b3", water="#1f78b4", herd="#8c510a", giantsteps="#543005", runner="#d7301f", steps="#e6ab02", small="#e7298a")
B = plan.BEATS; P = plan.RUNNER["passes"]; BEATS = [("ledge", 0, B["go"]), ("walk", B["go"], B["edge"]), ("gap", B["edge"], B["foot"]), ("giants", B["foot"], B["stop"] - .3), ("waiting", B["stop"] - .3, P - .35), ("runner", P - .35, P + .45), ("clods", P + .45, 15.3), ("images", 15.3, B["go2"] + .5), ("torn clay", B["go2"] + .5, B["rim"]), ("crouch", B["rim"], B["lean"]), ("lean", B["lean"], B["touch"]), ("touch", B["touch"], 25)]
x, sr = sf.read(O / "slow_light.wav"); info = sf.info(O / "slow_light.wav"); S = {n: sf.read(O / "stems" / f"{n}.wav")[0] for n in STEMS}
L = lambda q: -.691 + 10 * np.log10(np.maximum(q, 1e-12)); t, m = blocks(x, .4, .05); Q = {n: L(blocks(v, .4, .05)[1]) for n, v in S.items()}
print(f"{info.format} {info.subtype} {sr} Hz {x.shape[1]} channels {len(x)} samples = {len(x) / sr:.4f} s | {lufs(x):.2f} LUFS | true peak {truepeak(x):.2f} dB | loudest 0.4 s {L(m).max():.1f} at {t[m.argmax()]:.2f} s | stems minus mix, worst {20 * np.log10(np.abs(sum(S.values()) - x).max() + 1e-9):.0f} dB")
print(f"{'beat':10s} {'from':>5s} {'to':>5s} {'LUFS':>6s} {'max':>6s} {'L-R dB':>7s} {'mono':>5s} {'low%':>5s} | median loudness of each stem"); print(" " * 60 + " ".join(f"{n[:7]:>7s}" for n in STEMS))
for n, a, b in BEATS:
    i = slice(int(a * SR), int(b * SR)); y = x[i]; k = (t >= a) & (t <= b); e = lambda q: 10 * np.log10(np.mean(q ** 2) + 1e-20); mono = e(y.mean(1)) - e(y); F = np.abs(np.fft.rfft(y.mean(1))) ** 2; f = np.fft.rfftfreq(len(y), 1 / SR); print(f"{n:10s} {a:5.1f} {b:5.1f} {L(np.mean(m[k])):6.1f} {L(m[k]).max():6.1f} {e(y[:, 0]) - e(y[:, 1]):7.1f} {mono:5.1f} {100 * F[f < 120].sum() / F.sum():5.0f} | " + " ".join(f"{np.median(Q[s][k]):7.1f}" for s in STEMS))
# clicks: a single sample step far above everything around it
d = np.abs(np.diff(x, 3, axis=0)).max(1); around = np.sqrt(dsp.uniform_filter1d(d ** 2, 1441)) + 1e-7; r = d / around; j = signal.find_peaks(r, height=16, distance=480)[0]; print("sudden steps to look at:", [(round(q / SR, 3), round(float(r[q]))) for q in j][:20], "| clipped samples:", int((np.abs(x) > .999).sum()), "| largest offset", f"{np.abs(x.mean(0)).max():.1e}")
print("first and last 5 ms, dB:", f"{20 * np.log10(np.abs(x[:240]).max() + 1e-9):.0f} {20 * np.log10(np.abs(x[-240:]).max() + 1e-9):.0f}")
def spec(ax, y, t0, t1, top=20000, lo=-105, hi=-35):
    n = 4096 if t1 - t0 > 6 else 2048; f, tt, Z = signal.stft(y, SR, nperseg=n, noverlap=n - int((t1 - t0) * SR / 1500), boundary=None); fy = np.geomspace(28, top, 260); D = 20 * np.log10(np.abs(Z) + 1e-9); D = np.stack([np.interp(fy, f, D[:, i]) for i in range(D.shape[1])], 1); ax.pcolormesh(tt + t0, fy, D, vmin=lo, vmax=hi, cmap="magma", shading="auto", rasterized=True); ax.set_yscale("log"); ax.set_yticks([50, 100, 200, 500, 1000, 2000, 5000, 10000]); ax.set_yticklabels(["50", "100", "200", "500", "1k", "2k", "5k", "10k"], fontsize=7); ax.set_xlim(t0, t1)
def marks(ax, y=None):
    for n, a, b in BEATS: ax.axvline(a, color="w" if y is None else "k", lw=.5, alpha=.6); y is not None and ax.text(a + .04, y, n, fontsize=7)
LOOK.mkdir(parents=True, exist_ok=True)
F, A = plt.subplots(4, 1, figsize=(17, 13), height_ratios=[3, 2.2, .9, 3], constrained_layout=True)
spec(A[0], x.mean(1), 0, 25); marks(A[0]); A[0].set_title("mix, both ears together", fontsize=9, loc="left"); A[1].plot(t, L(m), "k", lw=2, label="mix"); [A[1].plot(t, Q[s], color=COL[s], lw=1.2, label=s) for s in STEMS]; A[1].set_ylim(-62, -4); A[1].set_xlim(0, 25); A[1].grid(alpha=.3); marks(A[1], -7); A[1].legend(ncol=9, fontsize=7, loc="lower left"); A[1].set_ylabel("LUFS, 0.4 s", fontsize=8)
w = int(.1 * SR); l, r_ = [np.sqrt(np.convolve(x[:, c] ** 2, np.ones(w) / w, "same"))[::480] for c in (0, 1)]; A[2].plot(np.arange(len(l)) / 100, 20 * np.log10((l + 1e-6) / (r_ + 1e-6)), lw=1); A[2].set_xlim(0, 25); A[2].set_ylim(-12, 12); A[2].grid(alpha=.3); A[2].set_ylabel("left + / right -, dB", fontsize=8)
[A[3].plot(np.arange(0, len(x), 240) / SR, .42 * x[::240, 0] * 0 + 1 - 2 * k + 0 * x[::240, 0]) for k in ()]; A[3].plot(np.arange(len(x))[::12] / SR, x[::12, 0] * .5 + .5, lw=.3, color="#1f78b4"); A[3].plot(np.arange(len(x))[::12] / SR, x[::12, 1] * .5 - .5, lw=.3, color="#d95f02"); A[3].set_xlim(0, 25); A[3].set_ylim(-1.05, 1.05); marks(A[3], .95); A[3].set_ylabel("left / right", fontsize=8); F.savefig(LOOK / "mix.png", dpi=95); plt.close(F)
F, A = plt.subplots(9, 1, figsize=(17, 23), constrained_layout=True)
for ax, s in zip(A, STEMS): spec(ax, S[s].mean(1), 0, 25); marks(ax); ax.set_title(f"{s}   {lufs(S[s]):.1f} LUFS", fontsize=9, loc="left")
F.savefig(LOOK / "stems.png", dpi=80); plt.close(F)
