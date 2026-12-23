"""Pictures of recordings, to choose pieces without ears: loudness curve above, pitch picture below (30 Hz to 20 kHz, one colour step is 10 dB).
  python -I sound/sheet.py out.png key[:start[:length]] key ...      up to 6 per picture"""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy import signal; import dsp
def picture(ax, x, t0, title, lo=30, hi=20000, span=80):
    m = x.mean(1) if x.ndim == 2 else x; n = len(m); T = n / dsp.SR; N = 8192 if T > 20 else 4096 if T > 4 else 2048; hop = max(1, n // 1500); f, t, Z = signal.stft(m, dsp.SR, nperseg=N, noverlap=N - min(hop, N // 2), boundary=None); P = 20 * np.log10(np.abs(Z) + 1e-9); g = np.geomspace(lo, hi, 260); i = np.clip(np.searchsorted(f, g), 1, len(f) - 1); Q = P[i]; top = np.percentile(Q, 99.8)
    ax.imshow(Q, origin="lower", aspect="auto", cmap="magma", vmin=top - span, vmax=top, extent=[t0, t0 + T, 0, 260], interpolation="nearest"); tk = [50, 100, 200, 500, 1000, 2000, 5000, 10000]; ax.set_yticks([np.interp(np.log(v), np.log(g), np.arange(260)) for v in tk]); ax.set_yticklabels([f"{v}" for v in tk], fontsize=6); ax.tick_params(axis="x", labelsize=6); ax.grid(axis="x", color="w", alpha=.15, lw=.4); ax.set_title(title, fontsize=8, loc="left", pad=2)
def level(ax, x, t0):
    h = 480; n = len(x) // h; y = x[:n * h] if x.ndim == 2 else np.stack([x[:n * h]] * 2, 1); L = 20 * np.log10(np.sqrt((y.reshape(n, h, 2) ** 2).mean(1)) + 1e-6); t = t0 + np.arange(n) * h / dsp.SR; ax.plot(t, L[:, 0], lw=.5, color="#2b7bba"); ax.plot(t, L[:, 1], lw=.5, color="#d9592a"); top = L.max(); ax.set_ylim(top - 60, top + 2); ax.set_xlim(t[0], t[-1]); ax.tick_params(labelsize=6); ax.grid(alpha=.3, lw=.4); ax.set_xticklabels([])
if __name__ == "__main__":
    out, ks = sys.argv[1], sys.argv[2:]; F, A = plt.subplots(2 * len(ks), 1, figsize=(19, 3.1 * len(ks)), gridspec_kw=dict(height_ratios=[1, 3] * len(ks), hspace=.28), layout="constrained")
    for i, k in enumerate(ks):
        p = k.split(":"); s = float(p[1]) if len(p) > 1 else 0.0; d = float(p[2]) if len(p) > 2 else 100.0
        try: x = dsp.load(p[0], s, d)
        except FileNotFoundError: continue
        if len(x) < 5000: continue
        c = np.corrcoef(x.T)[0, 1] if x.std() > 0 else 0; X = np.abs(np.fft.rfft(x.mean(1)[: dsp.SR * 60])) ** 2; f = np.fft.rfftfreq(min(len(x), dsp.SR * 60), 1 / dsp.SR); cs = np.cumsum(X); hi = f[np.searchsorted(cs, .995 * cs[-1])]; q = [20 * np.log10(np.percentile(np.sqrt((x[: len(x) // 4800 * 4800].reshape(-1, 4800, 2) ** 2).mean((1, 2))), v) + 1e-9) for v in (5, 50, 95)]
        level(A[2 * i], x, s); picture(A[2 * i + 1], x, s, f"{k}   {len(x) / dsp.SR:.0f} s   peak {20 * np.log10(np.abs(x).max() + 1e-9):.0f} dB   quiet/mid/loud {q[0]:.0f}/{q[1]:.0f}/{q[2]:.0f}   L-R likeness {c:.2f}   99.5% of energy below {hi:.0f} Hz")
    F.savefig(out, dpi=80); print(out)
