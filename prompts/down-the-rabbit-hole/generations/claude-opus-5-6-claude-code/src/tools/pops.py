"""pops.py <graded dir> [step 2] [out.jpg] [part of 16] : things that are missing, half there or jump for one frame. Every small block of a frame is looked for in the frame before and
the frame after (it may have moved); a block found in neither, while the same spot is found easily in the frames around, is a pop. cache/venv/bin/python, 12 copies, about a minute."""
import sys, os, math, numpy as np
os.environ.setdefault('NUMBA_CACHE_DIR', '/root/work/alice/cache/numba'); os.environ['NUMBA_NUM_THREADS'] = '1'; os.environ['OPENBLAS_NUM_THREADS'] = '1'
import numba as nb
from multiprocessing import Pool
from PIL import Image, ImageDraw
d = sys.argv[1]; st = int(sys.argv[2]) if len(sys.argv) > 2 else 2; out = sys.argv[3] if len(sys.argv) > 3 else None
F = sorted(int(x[:5]) for x in os.listdir(d) if x[:5].isdigit() and '.part' not in x); ext = next(x for x in os.listdir(d) if x[:5].isdigit()).split('.')[-1]; W, H, B, R_ = 384, 216, 12, 22


@nb.njit(cache=True, fastmath=True)
def match(a, b, B, R):
    """for every block of a the smallest mean difference to any place of b within R"""
    H, W = a.shape[:2]; h, w = H // B, W // B; o = np.empty((h, w), np.float32)
    for j in range(h):
        for i in range(w):
            y0, x0 = j * B, i * B; best = 1e9
            for dy in range(-R, R + 1):
                if y0 + dy < 0 or y0 + dy + B > H: continue
                for dx in range(-R, R + 1):
                    if x0 + dx < 0 or x0 + dx + B > W: continue
                    s = 0.0
                    for y in range(B):
                        for x in range(B):
                            for k in range(3): s += abs(a[y0 + y, x0 + x, k] - b[y0 + dy + y, x0 + dx + x, k])
                        if s >= best: break
                    if s < best: best = s
            o[j, i] = best / (B * B * 3)
    return o


def load(f): return np.asarray(Image.open(f'{d}/{f:05d}.{ext}').convert('RGB').resize((W, H), Image.BOX), np.float32)
def job(fs):
    r = {}; keep = {}
    g = lambda f: keep.setdefault(f, load(f))
    for f in fs:
        L = [match(g(f), g(q), B, R_) for q in (f - st, f + st) if q in S]
        if L: r[f] = np.minimum.reduce(L)
        keep.pop(f - st, None)
    return r
S = set(F)
if __name__ == '__main__':
    N = 14; parts = [F[i * len(F) // N:(i + 1) * len(F) // N] for i in range(N)]; M = {}
    with Pool(N) as p:
        for r in p.imap_unordered(job, parts): M.update(r)
    fs = sorted(M); A = np.stack([M[f] for f in fs]); T = []
    for i, f in enumerate(fs):
        nb_ = [k for k in range(max(0, i - 4), min(len(fs), i + 5)) if k != i]; e = np.median(A[nb_], 0); hi = np.sort(A[nb_], 0)[-2]; o = A[i] - np.maximum(1.6 * e, hi) - 2.0; k = np.unravel_index(o.argmax(), o.shape); T.append((float(np.clip(o, 0, None).sum()), f, float(o.max()), int((o > 0).sum()), int((k[1] + .5) * B * 5), int((k[0] + .5) * B * 5), float(A[i][k]), float(e[k])))
    v = np.array([t[0] for t in T]); print('frames', len(T), 'score median %.1f, 95 %% %.1f, 99 %% %.1f' % (np.median(v), np.percentile(v, 95), np.percentile(v, 99)))
    L = sorted(T, reverse=True)[:24]
    for t in L: print('POP frame %d score %.0f, %d blocks, worst at x %d y %d (of 1920 x 1080): not found by %.1f where %.1f is usual' % (t[1], t[0], t[3], t[4], t[5], t[6], t[7]))
    if out:
        w, h = 384, 216; o = Image.new('RGB', (2 * (3 * w + 12), 12 * (h + 6)))
        for i, t in enumerate(L):
            for j, f in enumerate((t[1] - st, t[1], t[1] + st)):
                if f not in S: continue
                im = Image.open(f'{d}/{f:05d}.{ext}').convert('RGB').resize((w, h), Image.LANCZOS); q = ImageDraw.Draw(im); q.text((4, 3), str(f), fill=(255, 255, 0)); x, y = t[4] / 5, t[5] / 5; q.rectangle((x - 9, y - 9, x + 9, y + 9), outline=(255, 0, 0)) if j == 1 else None; o.paste(im, ((i % 2) * (3 * w + 12) + j * w, (i // 2) * (h + 6)))
        o.save(out, quality=86)
