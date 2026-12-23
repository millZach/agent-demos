"""stepmap.py <exr dir> <out _even.npz> <frame:half[:factor[:all]],...> : a small step of light that comes from the renderer (it chooses among many lamps, and the choice can change from one frame
to the next) is measured in the raw pictures, movement taken out, as a soft field of 16 x 9 gains for red, green and blue. grade.py spreads it over 2 x half frames around the step.
With a factor above 1 it also softens the hard beginning of a change that goes on afterwards (the lamps that come back at frame 1982).
With "all" the step is the same over the whole picture: fields that cannot be judged, because too much moves in them, take the middle value of the others."""
import sys, os, numpy as np, OpenImageIO as oiio; from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from fieldmatch import match
d, out, spec = sys.argv[1:4]; W, H, B = 640, 360, 40
def load(f):
    ib = oiio.ImageBuf(f'{d}/{f:05d}.exr'); n = list(ib.spec().channelnames); x = np.nan_to_num(ib.get_pixels(oiio.FLOAT)); g = lambda e: next(i for i, q in enumerate(n) if q.endswith('Combined.' + e)); c = np.clip(x[..., [g('R'), g('G'), g('B')]], 0, 4)
    k = c.shape[0] // H; return c[:H * k, :W * k].reshape(H, k, W, k, 3).mean((1, 3)).astype(np.float32)
def smooth(v, w, s=1.3):
    y, x = np.mgrid[0:9, 0:16]; o = np.zeros_like(v)
    for j in range(9):
        for i in range(16): g = np.exp(-((y - j) ** 2 + (x - i) ** 2) / (2 * s * s)) * w; o[j, i] = (g[..., None] * v).sum((0, 1)) / (g.sum() + 0.35)      # fields that could not be judged count as "no step"
    return o
FF, NN, MM = [], [], []
for q in spec.split(','):
    F, n, *amp = q.split(':'); al = amp[1:] == ['all']; F, n, amp = int(F), int(n), float(amp[0]) if amp else 1.0
    with ThreadPoolExecutor(3) as ex: I = list(ex.map(load, range(F - 4, F + 4)))
    R = []; Q = []
    for p, c in zip(I, I[1:]):
        lp, lc = (np.ascontiguousarray(np.minimum(z, .4) @ np.array([.3, .59, .11], np.float32)).astype(np.float32) for z in (p, c)); o = np.zeros((9, 16, 4), np.float32); match(lp, lc, B, 10 if al else 6, o); r = np.zeros((9, 16, 3))
        for j in range(9):
            for i in range(16):
                y, x = j * B, i * B; dx, dy = int(o[j, i, 2]), int(o[j, i, 3]); u = c[y:y + B, x:x + B].reshape(-1, 3); v = p[y + dy:y + dy + B, x + dx:x + dx + B].reshape(-1, 3); r[j, i] = np.log2((np.minimum(u, .4).mean(0) + 3e-4) / (np.minimum(v, .4).mean(0) + 3e-4))
        R.append(r); Q.append(o[..., 1])
    R, Q = np.array(R), np.array(Q); rest = np.delete(R, 3, 0); s = R[3] - np.median(rest, 0); noise = np.abs(rest - np.median(rest, 0)).mean((0, 3)); w = (Q.min(0) > .7) / (1 + (noise / .03) ** 2)      # pair 3 is frame F-1 -> F
    if al: w = (Q[1:6].min(0) > .6) / (1 + (noise / .06) ** 2)
    c0 = np.median(s[w > 0], 0) if al else 0.0; m = amp * (c0 + smooth(np.clip(s, -.6, .6) - c0, w)); FF.append(F); NN.append(n); MM.append(m); print(f'STEP {F}: judged {(w > 0).sum()} of 144 fields, mean of the field R G B', m.mean((0, 1)).round(3), 'largest', m[np.unravel_index(np.abs(m).argmax(), m.shape)].round(3)); print('  green x1000'); print('\n'.join('  ' + ' '.join('%+4d' % round(1000 * z) for z in row) for row in m[..., 1]))
np.savez(out, F=np.array(FF), n=np.array(NN), M=np.array(MM, np.float32)); print('SAVED', out)
