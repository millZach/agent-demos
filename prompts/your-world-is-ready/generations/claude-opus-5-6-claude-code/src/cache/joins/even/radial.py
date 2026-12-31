"""places inside the point in the frame of the flight: along (only where hardly anything moves) and across. radial.py <seed> <N>"""
import sys, time
import numpy as np
seed, N = int(sys.argv[1]), int(sys.argv[2]); g = np.exp(-.5 / .473 ** 2)
f = np.arange(.06, 1.32, .06); th = (np.arange(12) + .5) * np.pi / 12; M = np.array([0, .6, 1.2, 2, 4, 7, 11, 16, 22.])      # M: points a place moves while the shutter is open
FF, TH, MM = (a.ravel() for a in np.meshgrid(f, th, M, indexing="ij")); c, s = np.cos(TH), np.sin(TH); K = np.clip((MM - .5) / 1.5, 0, 1); b = (np.arange(N) + .5) / N - .5
G2 = 0
for q in np.arange(8) * np.pi / 8 + .1:                                     # the filter's axes against the flight: all angles
    G2 = G2 + ((1 + 2 * g * np.cos(2 * np.pi * FF * np.cos(TH + q))) * (1 + 2 * g * np.cos(2 * np.pi * FF * np.sin(TH + q))) / (1 + 2 * g) ** 2) ** 2 / 8
Wt = G2 * np.exp(-2 * (FF / 1.1) ** 4) / len(M); A, B = FF * c * (1 - K), FF * s
base = np.exp(-2j * np.pi * (FF * c * MM)[:, None] * b); I = np.sinc(FF * c * MM) * np.sinc(A) * np.sinc(B)
def err(o, grad=False):
    E = base * np.exp(-2j * np.pi * (A[:, None] * o[:, 0] + B[:, None] * o[:, 1])); d = E.mean(1) - I; L = (Wt * np.abs(d) ** 2).sum()
    if not grad: return L
    q = (Wt * np.conj(d))[:, None] * E * (-4j * np.pi / N); return L, np.stack([(q * A[:, None]).real.sum(0), (q * B[:, None]).real.sum(0)], 1)
def show(o, name):
    E = base * np.exp(-2j * np.pi * (A[:, None] * o[:, 0] + B[:, None] * o[:, 1])); d = np.abs(E.mean(1) - I) ** 2 * G2; r = []
    for m in (0, 1.2, 4, 11, 22):
        r.append(" ".join(f"{100 * np.sqrt(d[(MM == m) & (FF >= lo - 1e-6) & (FF < hi - 1e-6)].mean()):5.1f}" for lo, hi in ((.05, .25), (.25, .5), (.5, .75), (.75, 1.25))))
    print(f"{name:22s} " + "  |  ".join(r), flush=True)
rng = np.random.default_rng(seed); k = np.arange(N); best = (9e9, None); t0 = time.time()
start = np.stack([k * .6180339887 % 1 - .5, k * (.5 + .5 / N) % 1 - .5], 1)
if seed == 1: print("left over in % of the wave, motion 0, 1.2, 4, 11, 22 points; waves of 4-20, 2-4, 1.3-2, .8-1.3 points"); show(start, "start, by hand")
n = 0
while time.time() - t0 < 35:
    o = start.copy() if n == 0 else np.stack([rng.permutation(N) / N - .5, start[:, 1] if n % 2 else rng.permutation(N) / N - .5], 1); n += 1; m = v = 0 * o
    for i in range(1, 301):
        L, q = err(o, True); m = .9 * m + .1 * q; v = .99 * v + .01 * q * q
        o = np.clip(o - (.02 * (1 - i / 301) + .0005) * (m / (1 - .9 ** i)) / (np.sqrt(v / (1 - .99 ** i)) + 1e-12), -.6, .6)
    L = err(o)
    if L < best[0]: best = (L, o)
L, o = best; show(o, f"calculated {seed}, {N}: {L * 1e3:.2f}"); np.save(f"radial_{N}_{seed}.npy", o)
