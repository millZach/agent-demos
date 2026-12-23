"""Proof for a finished track: tempo, both drops, the silent beat, clicks at the cuts, vocal range. python tools/check_track.py A.wav"""
import sys, os, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ears import *
f = sys.argv[1]; x = load(f); m = x.mean(1); n, h = 512, 48; S = spec(m, n, h); fr = np.fft.rfftfreq(n, 1 / SR); L = np.log1p(3 * S); o = np.r_[np.zeros(3), np.maximum(L[3:] - L[:-3], 0)[:, fr > 1200].mean(1)]; o = gaussian_filter1d(o, 1.5); t = np.arange(len(o)) * h / SR; out = [f'== {f} {len(x) / SR:.3f} s']
for a, b in ((0, 4), (4, 8), (8, 12), (12, 15.7), (16, 20), (20, 24), (24, 28), (32, 36)):
    A, Z = a * BAR, b * BAR; best = max((abs((o[(t >= A) & (t < Z)] * np.exp(-2j * np.pi * q / 60 * 2 * t[(t >= A) & (t < Z)])).sum()), q) for q in np.arange(133, 141.01, .05))[1]; k = np.arange(A, Z - .1, BEAT); P = np.arange(-.09, .091, .001); v = np.interp(k[:, None] + P, t, o); d = P[v.argmax(1)] * 1000; s = v.max(1) / o[(t >= A) & (t < Z)].mean(); fm = v.mean(0)
    out.append(f'  bars {a}-{b}: tempo {best:.2f}; attacks sit {P[fm.argmax()] * 1000:+.0f} ms from the beat (single beats, middle half {np.percentile(d, 25):+.0f} to {np.percentile(d, 75):+.0f}), {fm.max() / o[(t >= A) & (t < Z)].mean():.1f} x the average attack')
lo = np.abs(m); 
for nm, T in (('drop 1', 28.0292), ('drop 2', 56.0584)):
    i = int((T - .1) * SR); w = lo[i:i + int(.2 * SR)]; e = np.convolve(np.r_[np.zeros(23), w], np.ones(24) / 24, 'valid'); th = max(.12, 2.2 * np.percentile(e[:int(.08 * SR)], 90)); j = int(np.argmax(e > th)); out.append(f'  {nm}: loud attack begins {T - .1 + j / SR:.3f} s (wanted {T:.3f}); level .4 s before {db(x[int((T - .42) * SR):int((T - .02) * SR)]):.1f} dB, .4 s after {db(x[int(T * SR):int((T + .4) * SR)]):.1f} dB')
a, b = int((63 * BEAT + .002) * SR), int((64 * BEAT - .013) * SR); out.append(f'  silent beat {63 * BEAT:.3f} to {64 * BEAT:.3f} s: loudest sample {20 * np.log10(np.abs(x[a:b]).max() + 1e-9):.0f} dB')
# clicks: a jump in the very top octave far above its neighbourhood, a few samples long
from scipy.signal import butter, sosfilt
q = np.abs(sosfilt(butter(6, 17500, 'hp', fs=SR, output='sos'), x, axis=0)).max(1); q = q[:len(q) // 24 * 24].reshape(-1, 24).max(1); md = median_filter(q, 201) + 2e-4; r = q / md; cuts = np.array([3.25, 4, 8, 9, 10, 11, 12, 13, 14, 15.75, 16, 20, 20.5, 21, 23.5, 24, 25, 26, 27, 28, 31, 32, 36, 37.75]) * BAR
def worst(c): k = int((c - .015) * SR / 24); return r[max(k, 0):k + 24].max()
ref = [worst(z * BEAT) for z in range(64, 112)]; out.append(f'  top-octave spikes at the cuts (x neighbourhood; the drums on plain beats reach {np.percentile(ref, 50):.0f}, at most {max(ref):.0f}): ' + ' '.join(f'{c / BAR:g}:{worst(c):.0f}' for c in cuts)); out.append(f'  samples at full scale: {(np.abs(x) > .999).sum()}, biggest step {np.abs(np.diff(x, axis=0)).max():.2f}, left/right alike {np.corrcoef(x.T)[0, 1]:.2f}')
print('\n'.join(out))
if '--shot' in sys.argv: draw(f, spec(m), m)
