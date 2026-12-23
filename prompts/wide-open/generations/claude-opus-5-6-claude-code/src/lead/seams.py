"""Do pictures of different age fit together? Every place where two neighbouring raw pictures of one part were made at different times (or by different code) is compared with the steps around it.
  py/bin/python lead/seams.py rough2 [step] [minutes apart, 8]        needs out/<name>/<part>/ and the finished out/<name>_done/. Also looks at the joins of the parts and at the first and last picture of every piece."""
import os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")); import film
R = "/root/work/wideopen/out"; n = sys.argv[1]; S = int(sys.argv[2]) if len(sys.argv) > 2 else 2; M = float(sys.argv[3]) * 60 if len(sys.argv) > 3 else 480; D = f"{R}/{n}_done"; ext = "png" if n.startswith("final") else "jpg"; raw = "exr" if n.startswith("final") else "jpg"; _c = {}


def L(f):
    if f not in _c: _c[f] = cv2.resize(cv2.imread(f"{D}/{f:04d}.{ext}"), (640, 360), interpolation=cv2.INTER_AREA).astype(np.float32)
    return _c[f]


seams = [(f"join {f}", -(-f // S) * S) for f in film.JOINS]
for part, a, b in film.PARTS:
    F = [f for f in range(-(-a // S) * S, b + 1, S) if os.path.exists(f"{R}/{n}/{part}/{f:04d}.{raw}")]; t = {f: os.stat(f"{R}/{n}/{part}/{f:04d}.{raw}").st_mtime for f in F}
    seams += [(part, g) for f, g in zip(F, F[1:]) if g - f == S and abs(t[g] - t[f]) > M]
for name, f in sorted(seams, key=lambda x: x[1]):
    try: P = [L(g) for g in range(f - 4 * S, f + 4 * S, S)]
    except Exception: print(f"{name:12s} {f}: pictures missing"); continue
    d = [float(np.abs(P[i + 1] - P[i]).mean()) for i in range(7)]; l = [p.mean((0, 1)) for p in P]; c = [float(np.abs(l[i + 1] - l[i]).max()) for i in range(7)]; k, o = d[3], float(np.median(d[:3] + d[4:])); kc, oc = c[3], float(np.median(c[:3] + c[4:]))
    print(f"{name:12s} {f} = {f / 60:6.2f} s   step {k:5.2f}, neighbours {o:5.2f}, ratio {k / max(o, .01):4.2f}   colour {kc:4.2f}, neighbours {oc:4.2f}", "LOOK" if (k > 1.3 * o and k - o > .6) or kc > 3 * oc + .7 else "")
