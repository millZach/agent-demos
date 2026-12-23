"""Per bar: bass note, strongest pitch classes, tuning, loudness, and the tune in the voice range. python tools/tones.py take bpm offset"""
import sys, numpy as np; sys.path.insert(0, 'tools'); from ears import *
f, bpm, off = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); m = load(f, 1)[:, 0]; b = 240 / bpm; n = 1 << 16; fr = np.fft.rfftfreq(n, 1 / SR); out = [f'== {f}']; tun = []; tot = np.zeros(12)
nn = lambda q: NOTE[int(round(12 * np.log2(q / 261.626))) % 12] + str(int(round(12 * np.log2(q / 261.626))) // 12 + 4)
for B in range(int((len(m) / SR - off) / b)):
    s = m[int((off + B * b) * SR):int((off + (B + 1) * b) * SR)]; A = np.abs(np.fft.rfft(s * np.hanning(len(s)), n)); lo = (fr > 36) & (fr < 160); bass = fr[lo][A[lo].argmax()]; k = (fr > 130) & (fr < 2000); c = np.zeros(12); pc = 12 * np.log2(fr[k] / 261.626); np.add.at(c, np.round(pc).astype(int) % 12, A[k] ** 2 / fr[k]); tot += np.sqrt(c / c.sum()); z = (A[k] ** 2 * np.exp(2j * np.pi * pc)).sum(); tun.append(np.angle(z) / 2 / np.pi * 100)
    mel = []
    for q in range(8):      # eighth notes: strongest harmonic series between 180 and 700 Hz
        w = s[int(q * len(s) / 8):int((q + 1) * len(s) / 8)]; W = np.abs(np.fft.rfft(w * np.hanning(len(w)), n)); g = np.geomspace(180, 720, 300); W = np.sqrt(W); h = sum(np.interp(g * j, fr, W) * .8 ** j for j in range(1, 7)) - .5 * sum(np.interp(g * (j - .5), fr, W) * .8 ** j for j in range(1, 7)); mel.append(nn(g[h.argmax()]))
    o = np.argsort(-c)[:4]; out.append(f'{B:2d} {db(s):6.1f} dB bass {nn(bass):4s} {"/".join(NOTE[i] for i in o):12s} tune {tun[-1]:+3.0f}c  {" ".join(mel)}')
print('\n'.join(out)); print('whole', keyname(tot / tot.max()), ' '.join(f'{NOTE[i]}{tot[i] / tot.max():.2f}' for i in range(12)), 'tuning', round(float(np.median(tun))))
