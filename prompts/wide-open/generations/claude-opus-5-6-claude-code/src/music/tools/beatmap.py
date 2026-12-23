"""Per beat: level of low, middle, high part. BPM=103 python tools/beatmap.py take [offset]"""
import sys; sys.path.insert(0, 'tools'); from ears import *
f = sys.argv[1]; off = float(sys.argv[2]) if len(sys.argv) > 2 else 0; S = spec(load(f).mean(1)); fr = np.fft.rfftfreq(N, 1 / SR); print(f)
E = [(S[:, (fr > a) & (fr < b)] ** 2).sum(1) for a, b in ((30, 65), (65, 140), (200, 1200), (1200, 5000), (7000, 16000))]
for B in range(int((len(S) * H / SR - off) / BAR) + 1):
    print(f'{B:2d} ' + ' | '.join(n + ' '.join(f'{10 * np.log10(e[int((off + (B * 4 + k) * BEAT) * SR / H):int((off + (B * 4 + k + 1) * BEAT) * SR / H)].mean() + 1e-3) if (off + (B * 4 + k) * BEAT) * SR / H < len(e) - 2 else 0:3.0f}' for k in range(4)) for n, e in zip(('sub ', 'bass ', 'mid ', 'bright ', 'air '), E)))
