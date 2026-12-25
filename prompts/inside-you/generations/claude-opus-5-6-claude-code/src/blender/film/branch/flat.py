"""how much of the slice is cut membrane, for every picture of the moving slice: a jump up for one picture means a crista lies flat in the plane. python flat.py [fps]"""
import sys; fps = float(sys.argv[1]) if len(sys.argv) > 1 else 24; sys.argv = ['cuts.py']
import numpy as np, cuts, path, over
def share(y): d, b, _ = cuts.section(y, 2.); M = (b > -11) & (b < 0) | (d < 0) & (d > -7) & (b < -11); r = (d > 0) & (d < 7) & (b < -11); return float(r.mean() * 100), float((b < 0).mean() * 100)
if __name__ == '__main__':
    t = np.arange(np.ceil(18.75 * fps), np.floor(19.8 * fps) + 1) / fps
    for x in t: y = float(path.slice_(x)); y = min(y, -1e-5); a, b = share(y); print('%6.3f s picture %d  y %+.4f  inner membrane %5.2f %% of %5.2f %% mitochondrion = %.0f %%' % (x, round(x * fps), y, a, b, 100 * a / max(b, .01)))
