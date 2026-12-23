"""Exact notes in a stretch: spectral peaks as note + cents, loudest first. python tools/notes.py take from to [n]"""
import sys; sys.path.insert(0, 'tools'); from ears import *
f, a, b = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); m = load(f, 1)[int(a * SR):int(b * SR), 0]; n = 1 << 18; w = 1 << 15; A = np.zeros(n // 2 + 1); k = 0
for i in range(0, max(1, len(m) - w), w // 2): s = m[i:i + w]; A += np.abs(np.fft.rfft(s * np.hanning(len(s)), n)) ** 2; k += 1
fr = np.fft.rfftfreq(n, 1 / SR); L = 10 * np.log10(A / k + 1e-9); pk = [i for i in range(int(35 * n / SR), int(1300 * n / SR)) if L[i] == L[i - 14:i + 15].max()]; pk = sorted(pk, key=lambda i: -L[i])[:int(sys.argv[4]) if len(sys.argv) > 4 else 22]; top = L[pk[0]]
print(f'{f} {a}-{b}: ' + '  '.join(f'{NOTE[int(round(q)) % 12]}{int(round(q)) // 12 + 4}{100 * (q - round(q)):+.0f}({L[i] - top:.0f})' for i in sorted(pk) for q in [12 * np.log2(fr[i] / 261.626)]))
