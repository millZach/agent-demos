"""Finds jumps, pops and flicker in a folder of joined frames. py/bin/python tools/jumps.py out/sk/film [fps=30] [loop=1]
jump: a frame differs from the one before much more than the steps around it do. flash: the mean light goes up and down again at once. flicker: light trembles from frame to frame over half a second."""
import glob, os, sys; from concurrent.futures import ProcessPoolExecutor; import numpy as np; from PIL import Image
d = sys.argv[1]; kw = dict(a.split("=") for a in sys.argv[2:]); fps = float(kw.get("fps", 30)); F = sorted(glob.glob(d + "/[0-9]*.jpg") + glob.glob(d + "/[0-9]*.png"))
def small(f): im = Image.open(f).convert("RGB"); im.draft and im.draft("RGB", (480, 270)); return np.asarray(im.resize((240, 135), Image.BOX), np.float32)
if __name__ == "__main__":
    with ProcessPoolExecutor(8) as p: A = np.stack(list(p.map(small, F, chunksize=16)))
    n = np.array([int(os.path.basename(f)[:5]) for f in F]); D = np.abs(A[1:] - A[:-1]).mean((1, 2, 3)); D[np.diff(n) != 1] = np.nan; m = A.mean((1, 2, 3)); print(len(F), "frames, gaps at", [int(x) for x in n[:-1][np.diff(n) != 1]][:20])
    if kw.get("loop"): print("last to first frame: %.2f (steps beside it %.2f, %.2f)" % (np.abs(A[-1] - A[0]).mean(), D[-1], D[0]))
    R = []
    for i in range(len(D)):
        w = np.r_[D[max(0, i - 6):i], D[i + 1:i + 7]]; w = w[~np.isnan(w)]
        if len(w) > 3 and not np.isnan(D[i]): R.append(((D[i] + .15) / (np.median(w) + .15), i))
    for r, i in sorted(R, reverse=True)[:int(kw.get("top", 14))]: print("jump  %.2f s (frame %d to %d): %.1f times the steps around it (%.2f)" % (n[i + 1] / fps, n[i], n[i + 1], r, D[i]))
    q = np.where((np.diff(n)[:-1] == 1) & (np.diff(n)[1:] == 1), m[1:-1] - (m[:-2] + m[2:]) / 2, 0.); o = np.argsort(-np.abs(q) / (m[1:-1] + 2))[:6]
    for i in o: print("flash %.2f s: mean light %.2f, %.2f, %.2f" % (n[i + 1] / fps, m[i], m[i + 1], m[i + 2]))
    s = np.array([np.abs(q[max(0, i - 7):i + 8]).mean() / (m[i + 1] + 2) for i in range(len(q))]); o = [];
    for i in np.argsort(-s):
        if all(abs(i - j) > 20 for j in o): o.append(i)
        if len(o) == 5: break
    for i in o: print("trembles around %.2f s: %.2f %% of the light" % (n[i + 1] / fps, 100 * s[i]))
