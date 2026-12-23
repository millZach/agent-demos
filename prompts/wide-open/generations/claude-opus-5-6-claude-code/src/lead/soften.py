"""A light that changed in one step becomes a slow one: pictures A to B exist twice, as they were (out/final) and as they look after the step (FOLDER, drawn a second time, everything stands in the same place). The film passes over from the first to the second.
  py/bin/python lead/soften.py time 2742 2801 out/soft/time          the old raw pictures move to out/final_before_soft/<part>, the mixed ones take their place; the finishing loop then does them again
Mixed in linear light. The share of the second goes from almost 0 at A to almost 1 at B, slowly at both ends."""
import os, sys, numpy as np, OpenEXR
from multiprocessing import Pool
part, a, b, new = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; R = f"out/final/{part}"; OLD = f"out/final_before_soft/{part}"


def read(p):
    with OpenEXR.File(p) as f: return np.asarray(f.channels()["RGB"].pixels, np.float32), dict(f.header())


def one(F):
    x = (F - a + 1) / (b - a + 2); w = x ** 3 * (x * (6 * x - 15) + 10); keep = f"{OLD}/{F:04d}.exr"
    if not os.path.exists(keep): os.link(f"{R}/{F:04d}.exr", keep)
    p, h = read(keep); q, _ = read(f"{new}/{F:04d}.exr"); m = p * (1 - w) + q * w; t = f"{R}/.{F:04d}.soft.exr"; OpenEXR.File({"compression": h.get("compression", OpenEXR.DWAA_COMPRESSION), "type": OpenEXR.scanlineimage}, {"RGB": m.astype(np.float16)}).write(t); os.replace(t, f"{R}/{F:04d}.exr")
    return F, w, p.mean(), q.mean(), m.mean()


if __name__ == "__main__":
    F = list(range(a, b + 1)); miss = [f for f in F if not os.path.exists(f"{new}/{f:04d}.exr")]
    if miss: sys.exit(f"still missing: {miss}")
    os.makedirs(OLD, exist_ok=True)
    with Pool(10) as p:
        for f, w, x, y, z in p.imap(one, F): print(f"{f}  share {w:.3f}  mean light before {x:.5f}  after {y:.5f} ({100 * (y / x - 1):+.2f} %)  now {z:.5f}", flush=True)
