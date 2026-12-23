"""whole.py <report.txt> <processes> <dir> [<dir>...] : is every rendered picture whole? Reads every EXR completely (all layers), looks for bad numbers, and checks in 16 x 9 fields that the
denoiser did its work and that no field stands out from the same field in the pictures before and after (what was taken away as noise, fine grain left over, brightness)."""
import sys, os, glob, re, numpy as np, OpenImageIO as oiio; from concurrent.futures import ProcessPoolExecutor
rep, T, dirs = sys.argv[1], int(sys.argv[2]), sys.argv[3:]; oiio.attribute('threads', 1); P = {}
for d in dirs:
    for p in glob.glob(f'{d}/0????.exr'): P[int(os.path.basename(p)[:5])] = p
F = sorted(P); GX, GY = 16, 9
def fields(x): h, w = x.shape; h, w = h // GY * GY, w // GX * GX; return x[:h, :w].reshape(GY, h // GY, GX, w // GX).mean((1, 3))
def one(f):
    try:
        inp = oiio.ImageInput.open(P[f]); lay = {}; k = 0; bad = 0
        while inp.seek_subimage(k, 0):
            s = inp.spec(); a = inp.read_image(k, 0, 0, s.nchannels, oiio.FLOAT)
            if a is None: return f, 'cannot be read: ' + inp.geterror(), None
            bad += int((~np.isfinite(a)).sum()) if not any('Depth' in c or c.endswith('.Z') for c in s.channelnames) else 0
            for i, c in enumerate(s.channelnames): lay[c] = a[..., i]
            k += 1
        inp.close(); g = lambda t: next(v for c, v in lay.items() if t in c and c.endswith('.G')); c, n = np.clip(np.nan_to_num(g('Combined')), 0, 20), np.clip(np.nan_to_num(g('Noisy')), 0, 20)
        hf = np.zeros_like(c); hf[1:-1, 1:-1] = np.abs(4 * c[1:-1, 1:-1] - c[:-2, 1:-1] - c[2:, 1:-1] - c[1:-1, :-2] - c[1:-1, 2:]); return f, (bad, len(lay), c.shape), np.stack([fields(np.abs(c - n)), fields(hf), fields(c)])
    except Exception as e: return f, 'cannot be read: ' + repr(e)[:120], None
with ProcessPoolExecutor(T) as ex: R = {f: (m, v) for f, m, v in ex.map(one, F, chunksize=8)}
out = []; say = out.append; say(f'{len(F)} pictures'); K = {}
for f in F:
    m, v = R[f]
    if v is None: say(f'{f}: {m}'); continue
    K.setdefault(m[1:], []).append(f)
    if m[0]: say(f'{f}: {m[0]} bad numbers')
for k, l in K.items(): say(f'{len(l)} pictures with {k[0]} channels at {k[1][1]}x{k[1][0]}' + ('' if len(l) > 20 else f': {l}'))
rows = []
for f in F:
    N = [q for q in (f - 2, f - 1, f + 1, f + 2) if q in R and R[q][1] is not None]
    if R[f][1] is None or len(N) < 2: continue
    v = R[f][1]; m = np.median([R[q][1] for q in N], axis=0); r = (v + 2e-5) / (m + 2e-5); lo = float(r[0].min()); hi = float(r[0].max()); rows.append((float(np.abs(np.log2(np.clip(r[0], .02, 50))).max()), f, lo, hi, float(np.median(r[0])), float(np.median(r[1])), float(np.median(r[2])), float(v[0].mean() / (v[2].mean() + 1e-6))))
if rows:
    a = np.array([[x[2], x[4], x[5], x[6], x[7]] for x in rows]); say('taken away as noise against the neighbours, whole picture: %.3f to %.3f; fine grain left: %.3f to %.3f; brightness: %.3f to %.3f; noise share of the light: least %.4f' % (a[:, 1].min(), a[:, 1].max(), a[:, 2].min(), a[:, 2].max(), a[:, 3].min(), a[:, 3].max(), a[:, 4].min()))
    say('largest differences in one field:')
    for x in sorted(rows, reverse=True)[:25]: say('  %d  noise in a field x%.2f to x%.2f, whole picture x%.3f, grain x%.3f, brightness x%.3f' % x[1:7])
    say('largest differences of a whole picture:')
    for x in sorted(rows, key=lambda x: -max(abs(np.log2(x[4])), abs(np.log2(x[5])), 3 * abs(np.log2(x[6]))))[:25]: say('  %d  noise x%.3f, grain x%.3f, brightness x%.3f' % (x[1], x[4], x[5], x[6]))
open(rep, 'w').write('\n'.join(out) + '\n'); print('\n'.join(out[:60]))
