"""Which notes really sound in every bar. python tools/chords.py <wav> <seconds the first bar begins at>"""
import subprocess, sys, numpy as np
SR = 24000; x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', sys.argv[1], '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, 'f4').astype(float); o = float(sys.argv[2]); N = 'A A# B C C# D D# E F F# G G#'.split(); x = np.roll(x, -int(o * SR)); fr = np.fft.rfftfreq(1 << 17, 1 / SR)
for b in range(int(len(x) / SR / 3 + .01)):
    for h, (p, q) in enumerate(((0, 1.5), (1.5, 3))):
        s = x[int((b * 3 + p) * SR):int((b * 3 + q) * SR)]; A = np.abs(np.fft.rfft(s * np.hanning(len(s)), 1 << 17)) ** 2; m = (fr > 60) & (fr < 1400); c = np.zeros(12); np.add.at(c, np.round(12 * np.log2(fr[m] / 440)).astype(int) % 12, A[m] / fr[m]); c /= c.sum(); k = np.argsort(-c)[:6]; print((f'bar {b + 1}  ' if h == 0 else '   |  ') + ' '.join(f'{N[i]}{100 * c[i]:.0f}' for i in k), end='' if h == 0 else '\n')
