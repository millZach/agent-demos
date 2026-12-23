"""What can an ear pick out of the mix? For every layer: is it stronger than everything else together in some part of the pitch range? Needs sound/cache/layers.npz, which mix.py writes.
    python -I sound/heard.py                 all layers
    python -I sound/heard.py 14.8:15.3       who makes up this moment, loudest first
How: third-octaves every 50 ms at each ear; the rest of the mix hides its neighbours in pitch too (9 dB less for each band above it, 25 dB for each band below). A layer counts as heard where it comes within 4 dB of what hides it
and stands over a quiet living room, with the mix played at an ordinary level (-18 LUFS = 70 dB). "small": the same with only what a phone or laptop speaker gives, above 250 Hz."""
import pathlib, sys
import numpy as np
z = np.load(pathlib.Path(__file__).resolve().parent / "cache" / "layers.npz"); S, W, P = z["stem"], z["name"], z["P"].astype("f8"); F = 1000 * 2 ** (np.arange(-16, 13) / 3); t = np.arange(P.shape[-1]) * .05
i = np.array([s == "breath" for s in S]); S, W, P = np.r_[S[~i], ["breath"]], np.r_[W[~i], ["our breath"]], np.concatenate([P[~i], P[i].sum(0)[None]]) if i.any() else P
quiet = np.interp(np.log2(F), np.log2([25, 31, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1600, 2000, 2500, 3150, 4000, 5000, 6300, 8000, 10000, 16000]), [69, 60, 51, 44, 37.5, 31.5, 26.5, 22, 18, 14.4, 11.4, 8.6, 6.2, 4.4, 3, 2.2, 2.4, 1.7, -1.3, -4.2, -6, -5.4, -1.5, 4.3, 12.6, 13.9, 40]) + 12 - 88
K = np.interp(np.log2(F), np.log2([20, 40, 60, 100, 200, 1000, 1500, 2500, 4000, 16000]), [-14, -5.6, -2.8, -1.1, -.2, 0, 1.5, 3.4, 3.9, 4.0]); b = np.arange(29); D = b[:, None] - b[None]; HIDE = 10 ** (-np.where(D >= 0, 9 * D, -25 * D) / 10)      # [heard band, hiding band]
ALL = P.sum(0); loud = lambda p: -.691 + 10 * np.log10(np.einsum("ebt,b->t", p, 10 ** (K / 10)) + 1e-12); ROOM = 10 ** (quiet / 10)[None, :, None]
def over(p, lo=0): M = np.einsum("bc,ect->ebt", HIDE, np.maximum(ALL - p, 0)) + ROOM; r = 10 * np.log10(p[:, F > lo] / M[:, F > lo] + 1e-9).max(0); return r          # (band, time): dB over what hides it, at the better ear
if len(sys.argv) > 1:
    for w in sys.argv[1:]:
        a, c = map(float, w.split(":")); k = (t >= a) & (t <= c); print(f"{a} to {c} s: all together {10 * np.log10(np.mean(10 ** (loud(ALL)[k] / 10))):.1f} LUFS")
        for v, s, n, p in sorted(((10 * np.log10(np.mean(10 ** (loud(p)[k] / 10))), s, n, p) for s, n, p in zip(S, W, P)), key=lambda q: -q[0])[:16]: r = over(p)[:, k].mean(1); j = r.argmax(); print(f"   {v:6.1f}  {s:7s} {n:24s} best at {F[j]:5.0f} Hz, {r[j]:+5.1f} dB over the rest")
else:
    print(f"{'layer':34s}{'loudest':>8s} {'when':>6s} | heard, share of the time it sounds: all / small speaker | where it stands out most")
    for s in "breath wind horns water herd runner steps small".split():
        for n, p in ((n, p) for q, n, p in zip(S, W, P) if q == s):
            v = loud(p); k = (v > v.max() - 18) & (v > -70) & (t >= 0) & (t < 25)
            if not k.any(): print(f"{s:8s}{n:26s} silent"); continue
            r = over(p); h = r.max(0) > -4; h2 = over(p, 250).max(0) > -4; m = np.median(r[:, k & h], 1) if (k & h).any() else np.median(r[:, k], 1); j = m.argmax(); q = np.flatnonzero(k); print(f"{s:8s}{n:26s}{v[k].max():8.1f} {t[k][v[k].argmax()]:6.1f} | {100 * h[k].mean():4.0f} % {100 * h2[k].mean():4.0f} %   | {F[j]:5.0f} Hz {m[j]:+5.1f} dB   {t[q[0]]:.1f} to {t[q[-1]]:.1f} s")
