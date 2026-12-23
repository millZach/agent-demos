"""Tone of the mix against real phone and pocket recordings made outdoors (octave bands, dB against the 1 kHz band; level swing of 0.4 s blocks)"""
from sound_lib import *
import json; D = json.load(open(HOME + "meta/ok.json")); fc = [125, 250, 500, 1000, 2000, 4000, 8000, 14000]
def row(n, x): f, P = sg.welch(x, SR, nperseg=8192); b = np.array([10 * np.log10(P[(f > c / 1.41) & (f < c * 1.41)].sum() + 1e-15) for c in fc]); b -= b[3]; k = SR * 2 // 5; e = 10 * np.log10((x[:len(x) // k * k].reshape(-1, k) ** 2).mean(1) + 1e-12); print(f"{n:52s}" + " ".join(f"{v:6.1f}" for v in b) + f"   swing {np.percentile(e, 95) - np.percentile(e, 10):5.1f}")
print(" " * 52 + " ".join(f"{c:6d}" for c in fc)); m = read(HOME + "mix.wav")
for a, z, n in ((0, 48, "whole"), (0, 4, "edge"), (4, 9, "careful"), (9, 19, "too fast"), (19, 22, "fall"), (23, 31, "cloud"), (31, 39, "stain"), (40, 48, "answer")): row("MIX " + n, m[a * SR:z * SR])
for k in ("170107", "157311", "253612", "382591", "424740", "395564", "395562", "155920", "415286"):
    if os.path.exists(RAW + f"f{k}.wav"): row(f"real {D[k][1][:28]} | {D[k][3][-18:]}", read(RAW + f"f{k}.wav"))
# how far single steps and hits stand out: loudest against quietest 20 ms inside each 1.2 s, above 200 Hz and in the grass band
def depth(x, lo, hi):
    k = SR // 50; y = bp(x, lo, hi); e = 10 * np.log10((y[:len(y) // k * k].reshape(-1, k) ** 2).mean(1) + 1e-13); w = [e[i:i + 60] for i in range(0, len(e) - 59, 30)]; w = [a for a in w if a.max() > np.percentile(e, 60)]
    return np.median([np.percentile(a, 97) - np.percentile(a, 15) for a in w]) if w else 0
print("\nsteps standing out, dB: 200-1000 Hz, 1-4 kHz, 4-12 kHz"); q = lambda n, x: print(f"{n:52s}" + " ".join(f"{depth(x, *b):6.1f}" for b in ((200, 1000), (1000, 4000), (4000, 12000))))
for a, z, n in ((4.4, 9, "careful"), (9, 14, "too fast 1"), (14, 19, "too fast 2"), (19, 22.6, "fall"), (40, 43, "pass"), (43, 48, "climb")): q("MIX " + n, m[int(a * SR):int(z * SR)])
for k in ("170107", "395564", "395562", "155920", "415286"):
    if os.path.exists(RAW + f"f{k}.wav"): q("real " + D[k][1][:40], read(RAW + f"f{k}.wav"))
