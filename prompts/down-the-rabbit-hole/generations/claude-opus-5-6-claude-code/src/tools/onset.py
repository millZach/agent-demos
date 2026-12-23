"""onset.py <exr dir> <step> <frame,frame,...> : does the light jump at these frames?
Looks at the raw pictures in 32 x 18 fields. For every field the change across the event is compared with the changes just before and just after it,
so ordinary movement cancels and only a jump that comes and stays remains."""
import sys, os, numpy as np, OpenImageIO as oiio
d, st = sys.argv[1], int(sys.argv[2]); E = [int(x) for x in sys.argv[3].split(',')]; mem = {}
def small(f):
    if f in mem: return mem[f]
    p = f'{d}/{f:05d}.exr'
    if not os.path.exists(p): mem[f] = None; return None
    ib = oiio.ImageBuf(p); n = list(ib.spec().channelnames); a = ib.get_pixels(oiio.FLOAT); g = lambda e: next(i for i, x in enumerate(n) if x.endswith(e)); c = np.nan_to_num(a[..., [g('Combined.R'), g('Combined.G'), g('Combined.B')]]); c = np.minimum(c, 1.0)
    h, w = c.shape[:2]; c = c[:h // 18 * 18, :w // 32 * 32].reshape(18, h // 18, 32, w // 32, 3); c = c.mean((1, 3)); mem[f] = c; return c
for e in E:
    k = e - e % st if st > 1 else e; fr = [k + i * st for i in range(-4, 4)]; S = [small(f) for f in fr]
    if any(s is None for s in S): print(e, 'missing', [f for f, s in zip(fr, S) if s is None]); continue
    L = np.stack([np.log2(s @ np.array([.3, .59, .11]) + 2e-4) for s in S]); D = np.diff(L, axis=0)        # D[3] = the step into frame k
    base = np.median(D[[1, 2, 4, 5]], axis=0); j = D[3] - base; other = [D[i] - np.median(D[[q for q in range(max(i - 2, 0), min(i + 3, 7)) if q != i]], axis=0) for i in (1, 2, 4, 5)]
    f = lambda x: 'middle %+.3f  brightest tenth %+.3f  darkest tenth %+.3f' % (np.median(x), np.percentile(x, 90), np.percentile(x, 10))
    y, x = np.unravel_index(np.argmax(np.abs(j)), j.shape); print(f'{e} ({e / 60:.2f} s) step {k - st}->{k} stops: {f(j)}  largest field {j[y, x]:+.2f} at ({x},{y}) | usual ' + ' '.join('%.3f/%.3f' % (np.median(np.abs(o)), np.percentile(np.abs(o), 90)) for o in other), flush=True)
