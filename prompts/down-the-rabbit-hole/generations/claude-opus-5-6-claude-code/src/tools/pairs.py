"""pairs.py <exr dir> <graded dir> <report.txt> <processes> [first last] : does every finished picture really come from the render that lies beside it? Both are made small, only the fine structure
of the brightness is kept, and it is compared tile by tile. A picture that was graded from an older render shows tiles that do not match, where its neighbours in time match well"""
import sys, os, numpy as np, multiprocessing as mp
E, G, R, NP = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]); A, B = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (0, 2399)
Q = 2; T = 40      # both pictures at half size, tiles of 40 x 40 of those pixels


def box(a, r):
    for ax in (0, 1):
        c = np.cumsum(np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in (0, 1)], mode='edge'), axis=ax, dtype=np.float64)
        n = a.shape[ax]; i = np.arange(n); a = ((np.take(c, i + 2 * r + 1, ax) - np.take(c, i, ax)) / (2 * r + 1)).astype(np.float32)
    return a


def fine(a):
    a = box(a, 1); return a - box(a, 6)


def one(f):
    import OpenImageIO as oiio; from PIL import Image
    try:
        i = oiio.ImageInput.open(f'{E}/{f:05d}.exr'); c = i.read_image(0, 0, 0, 3, 'float'); i.close()
        c = np.maximum(np.asarray(c, np.float32).reshape(1440, 2560, 3) @ np.float32([.25, .65, .1]), 0); c = c.reshape(1440 // Q, Q, 2560 // Q, Q).mean((1, 3))
        g = np.asarray(Image.open(f'{G}/{f:05d}.png').convert('L'), np.float32).reshape(1440 // Q, Q, 2560 // Q, Q).mean((1, 3))
        m = np.median(g); x = fine(np.log2(c + 1e-3 * max(float(np.percentile(c, 95)), 1e-3))); y = fine(np.log2(g + 6)); H, W = x.shape[0] // T, x.shape[1] // T
        cut = lambda a: a[:H * T, :W * T].reshape(H, T, W, T).transpose(0, 2, 1, 3).reshape(H, W, -1); x, y = cut(x), cut(y)
        x = x - x.mean(-1, keepdims=True); y = y - y.mean(-1, keepdims=True); sx, sy = x.std(-1), y.std(-1); r = (x * y).mean(-1) / (sx * sy + 1e-6)
        return f, np.where((sy > .035) & (sx > .035), r, np.nan).astype(np.float32)
    except Exception as e: return f, repr(e)


if __name__ == '__main__':
    F = list(range(A, B + 1)); L = open(R, 'w', buffering=1); got = {}
    with mp.Pool(NP, maxtasksperchild=60) as p:
        for f, r in p.imap_unordered(one, F, 4):
            if isinstance(r, str): L.write(f'UNREADABLE {f} {r}\n')
            else: got[f] = r
    F = sorted(got); M = np.stack([got[f] for f in F]); out = []
    for k, f in enumerate(F):
        near = [j for j in range(max(0, k - 3), min(len(F), k + 4)) if j != k]; import warnings
        with warnings.catch_warnings(): warnings.simplefilter('ignore'); ref = np.nanmedian(M[near], 0)
        d = np.nan_to_num(ref - M[k], nan=0.); d[ref < .55] = 0; q = np.sort(d.ravel())[::-1]; out.append((float(q[:6].mean()), f, int((d > .35).sum()), float(np.nanmedian(M[k])) if np.isfinite(M[k]).any() else -1))
    out.sort(reverse=True); L.write(f'read {len(F)} pictures\nworst: mean fall of the six worst tiles against the six neighbouring pictures, frame, tiles that fall by more than 0.35, median likeness\n')
    for q in out[:40]: L.write(f'{q[0]:.3f}  {q[1]}  {q[2]}  {q[3]:.3f}\n')
    lo = sorted(out, key=lambda q: q[3])[:12]; L.write('lowest median likeness ' + ', '.join(f'{q[1]}: {q[3]:.2f}' for q in lo) + '\nPAIRS DONE\n')
