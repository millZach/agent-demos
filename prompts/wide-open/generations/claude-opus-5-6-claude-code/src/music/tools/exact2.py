"""Exact notes (strongest spectral peaks 65-1500 Hz) per bar. python tools/exact2.py file bar0 bar1 [src|film]"""
import os, sys, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import tracks2 as T; from dsp import *
N_='C C# D D# E F F# G G# A A# B'.split()
f, a, z = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); x = load(T.FILE.get(f, f)).mean(1)
for k in range(a, z):
    i, j = [T.src(f, q) for q in (k, k + 1)] if f in T.FILE else [q * T.BAR for q in (k, k + 1)]; m = x[int(i * SR):int(j * SR)]; n = 1 << 19; A = np.abs(np.fft.rfft(m * np.hanning(len(m)), n)); F = np.fft.rfftfreq(n, 1 / SR); u = (F > 65) & (F < 1500); A, G = A[u], F[u]; A = A * np.minimum(1, G / 200) ** .5; r = {}
    while len(r) < 9:
        p = int(A.argmax()); v = A[p]; q = 69 + 12 * np.log2(G[p] / 440); s = f'{N_[round(q) % 12]}{round(q) // 12 - 1}'; top = max(r.values()) if r else v
        if v < top * .1: break
        r.setdefault(s, v); A[(G > G[p] * .975) & (G < G[p] * 1.025)] = 0
    t = max(r.values()); print(k, ' '.join(f'{s}{100 * v / t:.0f}' for s, v in r.items()))
