"""finds slices in the bank (and moments in the long textures' files) that hold a steady pitch, as a voice, a hum or a bird would"""
import sys
from sound_lib import *
def voiced(x):
    """frames of 40 ms: strongest repeat between 80 and 1100 Hz (1 = perfectly pitched), its pitch, level"""
    n, h = 1920, 480; x = bp(np.asarray(x, float), 90, 5000)
    if len(x) < n + h: return np.zeros((0, 3))
    F = np.stack([x[i:i + n] for i in range(0, len(x) - n, h)]) * np.hanning(n); S = np.fft.rfft(F, 4096); r = np.fft.irfft(np.abs(S) ** 2)[:, :n]; w = np.fft.irfft(np.abs(np.fft.rfft(np.hanning(n), 4096)) ** 2)[:n]; r = r / np.maximum(r[:, :1], 1e-12) / (w / w[0] + 1e-3); q = r[:, 44:600]; k = q.argmax(1); return np.stack([q.max(1), SR / (k + 44), 10 * np.log10((F ** 2).mean(1) + 1e-12)], 1)
def runs(v, th=.72):
    best = (0, 0); c = 0
    for i, (a, p, l) in enumerate(v):
        ok = a > th and l > v[:, 2].max() - 22 and (c == 0 or abs(np.log2(p / v[i - 1, 1])) < .12); c = c + 1 if ok else int(a > th and l > v[:, 2].max() - 22); best = max(best, (c, p))
    return best
if __name__ == "__main__":
    B = np.load(HOME + "bank.npz"); src = {}
    for s in B["src"]: k, v = str(s).split(":"); src[k] = v.split(",")
    for n in [k for k in B.files if "/" in k and not k.startswith("at/")]:
        c, p = runs(voiced(B[n])); k, i = n.split("/")
        if c >= 5: print(f"{n:12s} {src[k][int(i)]:9s} pitched for {c * 10 + 30:4d} ms near {p:5.0f} Hz, slice {len(B[n]) / SR:.2f} s")
    m = read(HOME + "mix.wav"); m = m.mean(1) if m.ndim > 1 else m; v = voiced(m); hit = [i for i in range(len(v)) if v[i, 0] > .62]; g = []
    for i in hit:
        if g and i - g[-1][1] < 6: g[-1][1] = i
        else: g.append([i, i])
    print("in the mix:", [(round(a / 100, 2), round((b - a) / 100 + .04, 2), int(np.median(v[a:b + 1, 1]))) for a, b in g if b - a >= 4])
