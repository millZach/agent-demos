"""final_check.py <folder> [rough folder] [from to] : checks every picture of the final that is there. Can be run again and again while pictures come in; only new ones are read.
1. readable, full size, not black or blown out   2. against the same moment of the approved rough film (every second picture; between them the mean of two), in 32 x 18 fields: finds missing, wrong or badly coloured things
3. against its neighbours in the final: finds a flash, a blink, a white ball in one single picture   4. single bright specks (fireflies) and the grain, counted in full size (a full card can leave the noise remover out)
Small copies (480 x 270) stay in <folder>_small for contact sheets."""
import sys, os, numpy as np, cv2
from concurrent.futures import ProcessPoolExecutor
D = sys.argv[1].rstrip('/'); R = sys.argv[2] if len(sys.argv) > 2 else '../shots/filmnew'; A, Z = (int(x) for x in (sys.argv[3:5] if len(sys.argv) > 4 else (0, 3720))); S = D + '_small'; W, H = 480, 270; os.makedirs(S, exist_ok=True); cv2.setNumThreads(1); os.nice(10)
def make(f):
    p, q = f'{D}/{f:05d}.png', f'{S}/{f:05d}.png'
    if not os.path.exists(p): return None
    if os.path.exists(q) and os.path.exists(q[:-4] + '.v2'): return f, *map(float, open(q[:-4] + '.v2').read().split())
    I = cv2.imread(p)
    if I is None: return f, 0, 0, -1, 0
    g = cv2.cvtColor(I, cv2.COLOR_BGR2GRAY); m = cv2.medianBlur(g, 5); k = (g.astype(np.int16) - m > 70).astype(np.uint8); n, _, st, _ = cv2.connectedComponentsWithStats(k, connectivity=8); specks = int((st[1:, 4] <= 6).sum()) if n > 1 else 0
    cv2.imwrite(q, cv2.resize(I, (W, H), interpolation=cv2.INTER_AREA)); h = np.abs(g.astype(np.int16) - cv2.medianBlur(g, 3)); grain = float(np.sort(h[:I.shape[0] // 120 * 120, :I.shape[1] // 128 * 128].reshape(I.shape[0] // 120, 120, I.shape[1] // 128, 128).mean((1, 3)).ravel())[:120].mean()); v = (I.shape[1] * 10000 + I.shape[0], float(g.mean()), specks, grain); open(q[:-4] + '.v2', 'w').write(' '.join(map(str, v))); return f, *v
def small(f): return cv2.imread(f'{S}/{f:05d}.png').astype(np.float32)
def rough(f):
    p = f'{R}/{f:05d}.jpg'; i = cv2.imread(p) if os.path.exists(p) else None; return None if i is None else cv2.resize(i, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)
fields = lambda d: np.abs(d).mean(2).reshape(18, 15, 32, 15).mean((1, 3))
def judge(f):
    a = small(f); r = rough(f)
    if r is None:
        p, q = rough(f - 1), rough(f + 1); r = p if q is None else q if p is None else .5 * (p + q)
    e = fields(a - r) if r is not None else np.zeros((18, 32)); t = None
    if all(os.path.exists(f'{S}/{g:05d}.v2') for g in (f - 1, f + 1)): t = fields(a - .5 * (small(f - 1) + small(f + 1)))
    i = int(e.argmax()); j = int(t.argmax()) if t is not None else 0; return f, float(e.mean()), float(e.max()), (i % 32, i // 32), float(t.mean()) if t is not None else np.nan, float(t.max()) if t is not None else np.nan, (j % 32, j // 32)
def out_of_row(v, f, times, least, wide=10):
    v = np.array(v); f = np.array(f); r = []
    for i in range(len(v)):
        k = (np.abs(f - f[i]) <= wide) & (f != f[i]) & np.isfinite(v)
        if k.sum() >= 4 and np.isfinite(v[i]):
            m = float(np.median(v[k]))
            if v[i] > times * m + least: r.append((int(f[i]), round(float(v[i]), 1), round(m, 1)))
    return r
if __name__ == '__main__':
    with ProcessPoolExecutor(16) as ex:
        M = [x for x in ex.map(make, range(A, Z), chunksize=2) if x]; F = [x[0] for x in M]; print(len(F), 'pictures; broken', [x[0] for x in M if x[3] < 0], '| wrong size', [x[0] for x in M if x[3] >= 0 and x[1] != 25601440], '| dark', [x[0] for x in M if x[2] < 8], '| blown out', [x[0] for x in M if x[2] > 235])
        J = list(ex.map(judge, [x[0] for x in M if x[3] >= 0], chunksize=4))
    f = [j[0] for j in J]; ev = [j for j in J if j[0] % 2 == 0]; e = np.array([j[1] for j in ev]); m = np.array([j[2] for j in ev]); print(f'against the rough film (even pictures; it has no odd ones): mean difference {np.median(e):.2f} (worst {e.max():.2f} at {ev[int(e.argmax())][0]}), worst field: middle value {np.median(m):.1f}, highest five', sorted(((round(j[2], 1), j[0], j[3]) for j in ev), reverse=True)[:5])
    print('  even pictures out of the row:', out_of_row([j[2] for j in ev], [j[0] for j in ev], 1.8, 4))
    print('against the neighbours, whole picture out of the row:', out_of_row([j[4] for j in J], f, 1.6, .5)); print('against the neighbours, one field out of the row:', [(a, b, c, next(j[6] for j in J if j[0] == a)) for a, b, c in out_of_row([j[5] for j in J], f, 1.8, 4)])
    n = [x[3] for x in M]; print('bright specks per picture: middle', float(np.median(n)), 'most', max(zip(n, F)), '| out of the row:', out_of_row(n, F, 2, 12)); g = [x[4] * 100 for x in M]; print('grain in the calm half of the picture (hundredths of a step): middle', round(float(np.median(g)), 1), 'most', max(zip(map(lambda v: round(v, 1), g), F)), '| out of the row:', out_of_row(g, F, 1.25, 1)); b = [x[2] for x in M]; print('largest step in brightness between neighbours:', max((round(abs(b[i] - b[i - 1]), 2), F[i]) for i in range(1, len(F)) if F[i] == F[i - 1] + 1))
