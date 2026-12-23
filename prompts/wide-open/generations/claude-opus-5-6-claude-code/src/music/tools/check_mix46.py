"""The finished mix: length, peaks, stems add up, silence before the drop, nothing sudden outside the beat, effects on their marks. python tools/check_mix2.py D"""
import sys, os, json, subprocess; os.environ['BPM'] = '102.75'
import numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ears import *; from ears import spec; import dsp; sys.path.insert(0, '.'); import cues46 as C2
v = sys.argv[1]; x, m, f = (load(f'mix/{n}.wav') for n in (f'wide-open_{v}', f'{v}_music', f'{v}_effects')); o = [f'== {v}: {len(x)} samples = {len(x) / SR:.4f} s; stems add up to within {20 * np.log10(np.abs(x - m - f).max() + 1e-12):.0f} dB']
r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', f'mix/wide-open_{v}.wav', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr.split('Summary:')[1]; o.append('  ffmpeg says: ' + ' '.join(r.split()))
a, b = int((47 * BEAT + .003) * SR), int((48 * BEAT - .014) * SR); o.append(f'  silent beat: music {20 * np.log10(np.abs(m[a:b]).max() + 1e-9):.0f} dB, effects {20 * np.log10(np.abs(f[a:b]).max() + 1e-9):.0f} dB (sample peak); first sample {np.abs(x[0]).max():.4f}, last {np.abs(x[-1]).max():.4f}')
n, h = 512, 48; E = lambda y: np.convolve((y.mean(1) ** 2), np.ones(96) / 96, 'same')[::48]
for nm, T in (('drop 1', 28.0292), ('drop 2', 88.7590)):
    q = np.abs(m.mean(1))[int((T - .1) * SR):int((T + .1) * SR)]; e = np.convolve(np.r_[np.zeros(23), q], np.ones(24) / 24, 'valid'); o.append(f'  {nm} in the mix: {T - .1 + np.argmax(e > max(.1, 2.2 * np.percentile(e[:int(.08 * SR)], 90))) / SR:.3f} s (wanted {T:.3f})')
S = spec(f.mean(1), n, h); L = np.log1p(3 * S); on = np.r_[np.zeros(3), np.maximum(L[3:] - L[:-3], 0).mean(1)]; t = np.arange(len(on)) * h / SR
def near(T, w=.08): k = np.abs(t - T) < w; return round(1000 * (t[k][on[k].argmax()] - T))
o.append('  leaves against the beat, ms: ' + ' '.join(f'{near(k * BEAT):+d}' for k in range(1, 12)) + ' | half beats: ' + ' '.join(f'{near((k + .5) * BEAT):+d}' for k in range(1, 12)) + ' | stars: ' + ' '.join(f'{near(q):+d}' for q in C2.STARS) + ' | gates: ' + ' '.join(f'{near(g * BEAT):+d}' for g in C2.GATES))
from scipy.signal import butter, sosfilt
q = np.abs(sosfilt(butter(6, 17500, 'hp', fs=SR, output='sos'), f, axis=0)).max(1); q = q[:len(q) // 24 * 24].reshape(-1, 24).max(1); z = q / (median_filter(q, 201) + 3e-4); w = [i for i in np.argsort(-z)[:60] if z[i] > 12]; w = sorted({round(i * 24 / SR, 2) for i in w}); o.append('  sudden top-octave ticks in the effects at: ' + ' '.join(map(str, w)))
print('\n'.join(o)); draw(f'mix/{v}_effects.wav', spec(f.mean(1)), f.mean(1), out=f'mix/{v}_effects.png', T=107.5, rows=6) if '--shot' in sys.argv else 0
