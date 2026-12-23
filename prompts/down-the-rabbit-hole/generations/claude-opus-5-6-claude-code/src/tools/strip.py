"""strip.py out.jpg <graded dir> <ext> <f,f,f> <x0,y0,x1,y1> [more boxes]: the same patch at full size from consecutive frames, one row per box; prints how much each patch changes after shifting for motion"""
import sys, numpy as np
from PIL import Image, ImageDraw
out, d, ext, fr = sys.argv[1:5]; fr = [int(x) for x in fr.split(',')]; B = [tuple(map(int, b.split(','))) for b in sys.argv[5:]]
w = max(b[2] - b[0] for b in B); H = sum(b[3] - b[1] + 6 for b in B); S = Image.new('RGB', ((w + 6) * len(fr), H)); y = 0
for b in B:
    P = []
    for i, f in enumerate(fr):
        c = Image.open(f'{d}/{f:05d}.{ext}').convert('RGB').crop(b); S.paste(c, (i * (w + 6), y)); P.append(np.asarray(c.convert('L'), np.float32))
    y += b[3] - b[1] + 6; r = []
    for p, q in zip(P[:-1], P[1:]):      # best whole-pixel shift, then what is left
        F = np.fft.fft2(p - p.mean()) * np.conj(np.fft.fft2(q - q.mean())); c = np.fft.ifft2(F / (np.abs(F) + 1e-6)).real; sy, sx = np.unravel_index(int(c.argmax()), c.shape); q2 = np.roll(q, (sy, sx), (0, 1)); m = 24; r.append(float(np.abs(p - q2)[m:-m, m:-m].mean()))
    print('BOX', b, 'left over after motion:', [round(x, 2) for x in r])
S.save(out, quality=92); print(S.size)
