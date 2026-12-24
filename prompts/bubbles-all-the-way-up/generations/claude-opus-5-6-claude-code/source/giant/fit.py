"""Do the pictures fit into each other? Takes the finished files and the formulas of FROM_SKIN.md (not mine) and compares every close-up, made coarser, with the picture it lies in.   py/bin/python giant/fit.py      about 20 s, no card
Prints how much they differ (of 255) and by how many pixels of the coarser picture they are shifted against each other.
w0 and w1 differ from the globe on purpose (new fine structure, calm arms); what must hold for them: no shift, the same middle grey, little difference where they fade out."""
import os, re, sys, cv2, numpy as np
ROOT = os.environ.get("PLANCK", "."); O = f"{ROOT}/out/giant"; exec(re.search(r"```python\n(.*?)```", open(f"{ROOT}/giant/FROM_SKIN.md", encoding="utf-8").read(), re.S)[1]); cv2.setNumThreads(6)
read = lambda f: cv2.imread(f"{O}/{f}.png", cv2.IMREAD_UNCHANGED).astype(np.float32) / (65535 if f.startswith("height") else 255)
def big(a, u, v): return cv2.remap(a, (u * a.shape[1] - .5).astype(np.float32), ((1 - v) * a.shape[0] - .5).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
def compare(name, fine, coarse, wide, place):
    n = int(round(wide / place[1])); n = min(n, fine.shape[0]); a = cv2.resize(fine, (n, n), interpolation=cv2.INTER_AREA); u = (np.arange(n) + .5) / n; U, V = np.meshgrid(u, 1 - u); b = place[0](coarse, U, V); d = np.abs(a - b); d = d.mean(-1) if d.ndim == 3 else d; m = np.maximum(abs(U - .5), abs(V - .5)); g = lambda z: (z.mean(-1) if z.ndim == 3 else z)[n // 5:-n // 5, n // 5:-n // 5]; (x, y), _ = cv2.phaseCorrelate(g(a).astype(np.float64), g(b).astype(np.float64))
    print(f"{name}: {n} pixels across; differ by {255 * d[m < .36].mean():.2f} inside, {255 * d[(m > .40) & (m < .46)].mean():.2f} where it fades, {255 * d[m > .47].mean():.2f} at the rim; shifted by {x:+.3f}, {y:+.3f} pixels; middle grey {255 * a.mean():.1f} against {255 * b.mean():.1f}", flush=True)
def in_(A): return lambda c, U, V: big(c, *globe_to_pixel(*pixel_to_globe(U, V, A), 2. if A == 1. else 1.))          # a close-up A wide in the next wider one
def on_globe(A):
    def f(c, U, V): L, B = pixel_to_globe(U, V, A); return big(c, L / (2 * np.pi) + .5, B / np.pi + .5)
    return f
for k in ("", "height_"):
    whole = read(f"{k}all" if k else "all"); w1 = read(f"{k}w1") if os.path.exists(f"{O}/{k}w1.png") else None; w2 = read(f"{k}w2") if os.path.exists(f"{O}/{k}w2.png") else None
    w0 = read(f"{k}w0") if os.path.exists(f"{O}/{k}w0.png") else None
    if w0 is not None: compare(f"{k}w0 in {k}all", w0, whole, 2., (on_globe(2.), 2 * np.pi / 16384)); compare(f"{k}w1 in {k}w0", w1, w0, 1., (in_(1.), 2. / 8192)); del w0
    if w1 is not None: compare(f"{k}w1 in {k}all", w1, whole, 1., (on_globe(1.), 2 * np.pi / 16384))
    if w2 is not None: compare(f"{k}w2 in {k}w1", w2, w1, .24, (in_(.24), 1. / 8192))
    for i in range(1, 4): f = f"{k}{i}" if k else f"all_{i}"; s = read(f); print(f"  {f}: {s.shape[1]} x {s.shape[0]}, differs from the big one by {255 * np.abs(cv2.resize(whole, (s.shape[1], s.shape[0]), interpolation=cv2.INTER_AREA) - s).mean():.2f}", flush=True)
