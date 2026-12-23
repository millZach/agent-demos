"""Do the sounds fall on the landings? For every single landing: how far the nearest attack is from it, in thousandths of a second. python tools/sync.py out/sound-H.wav ..."""
import sys, wave, numpy as np
sys.path.insert(0, 'src'); import scene as M
for f in sys.argv[1:]:
    w = wave.open(f); SR = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2).mean(1) / 32768.; H = 48; n = len(x) // H - 12
    S = np.log1p(300 * np.abs(np.fft.rfft(np.stack([x[i * H:i * H + 384] for i in range(n)]) * np.hanning(384), axis=1)) / 10); o = np.maximum(S[4:, 1:90] - S[:-4, 1:90], 0).sum(1); T = (np.arange(len(o)) + 4) * H / SR + 192 / SR - .002; L = np.append(M.TICK, 25.5); gap = np.diff(np.append(L, 99)).clip(max=.06) * .5; D = []; Q = []
    for t, g in zip(L, gap): i = np.nonzero(np.abs(T - t) < max(g, .02))[0]; j = i[o[i].argmax()]; D.append(1000 * (T[j] - t)); Q.append(o[j] / np.median(o))
    D, Q = np.array(D), np.array(Q); print(f, 'length', round(len(x) / SR, 3), 's;', len(L), 'landings; attack after landing in ms: middle', np.median(D).round(1), 'from', D.min().round(1), 'to', D.max().round(1), '; weakest attacks (time x strength):', ' '.join(f'{L[i]:.2f}x{Q[i]:.1f}' for i in np.argsort(Q)[:6]))
