"""python sound/see.py file... : what is in a take. Loudness each quarter second, the strongest attacks, tempo, and the leading notes each half second"""
import sys, numpy as np, soundfile as sf, subprocess, os
from scipy.signal import stft
NN = 'C C# D D# E F F# G G# A A# B'.split()
def load(p):
    if not p.endswith('.wav'): q = p.rsplit('.', 1)[0] + '.wav'; (os.path.exists(q) and os.path.getmtime(q) >= os.path.getmtime(p)) or subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', p, '-ar', '48000', '-ac', '2', q], check=True); p = q
    return sf.read(p, dtype='float32', always_2d=True)[0]
def onsets(y, sr=48000):
    f, t, Z = stft(y.mean(1), sr, nperseg=2048, noverlap=2048 - 480); A = np.log1p(80 * np.abs(Z)); d = np.maximum(A[:, 1:] - A[:, :-1], 0).sum(0); d = np.concatenate([[0], d]); lo = np.log1p(80 * np.abs(Z[(f < 160)])); b = np.concatenate([[0], np.maximum(lo[:, 1:] - lo[:, :-1], 0).sum(0)]); return t, d / d.max(), b / b.max()
def report(p):
    y = load(p); n = 12000; e = np.sqrt((y[:len(y) // n * n] ** 2).mean(1).reshape(-1, n).mean(1)); t, d, b = onsets(y); print(f'== {os.path.basename(p)} {len(y) / 48000:.2f} s'); print('level each 0.25 s:', ' '.join(f'{20 * np.log10(v + 1e-5):.0f}' for v in e))
    pk = [i for i in range(3, len(d) - 3) if d[i] == d[i - 3:i + 4].max() and d[i] > .30]; print('attacks (s:strength/bass):', ' '.join(f'{t[i]:.2f}:{int(d[i] * 99)}/{int(b[max(0, i - 2):i + 3].max() * 99)}' for i in pk))
    a = np.correlate(d - d.mean(), d - d.mean(), 'full')[len(d) - 1:]; k = np.arange(int(.35 / .01), int(.8 / .01)); q = k[int(np.argmax(a[k]))]; print(f'tempo about {60 / (q * .01):.0f}')
    f, tt, Z = stft(y.mean(1), 48000, nperseg=16384, noverlap=16384 - 4800); A = np.abs(Z); ok = (f > 240) & (f < 2100); pc = np.round(69 + 12 * np.log2(np.maximum(f, 1) / 440)).astype(int) % 12
    print('notes each half second:', ' '.join('/'.join(NN[i] for i in np.argsort(-np.array([A[ok & (pc == c)][:, (tt >= x + .05) & (tt < x + .5)].sum() for c in range(12)]))[:3]) for x in np.arange(0, len(y) / 48000 - .3, .5)))
if __name__ == '__main__':
    for p in sys.argv[1:]: report(p)
