"""Does something flutter or boil? Shows time as a picture: one row of pixels of every picture, stacked from top (early) to bottom (late). Calm movement gives smooth slanted lines, a flutter gives waves, boiling gives rubble.
  cd /root/work/beats && py/bin/python tools/slit.py out/test/veil_old/dna out/test/veil_new/dna look/film/slit.jpg [--rows .25,.5,.75]
Also prints how much the movement itself changes from picture to picture (of the picture's width per picture, squared time), the first folder against the second."""
import argparse, glob, os, re, sys
import cv2
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(HERE); sys.path.insert(0, "src"); import film
p = argparse.ArgumentParser(); p.add_argument("a"); p.add_argument("b"); p.add_argument("out"); p.add_argument("--rows", default=".25,.5,.75"); a = p.parse_args(); C = []


def show(q):
    x = film.read(q); y = np.ascontiguousarray(np.maximum(x[..., :3], 0).astype(np.float32)); film.tone().applyRGB(y); return (np.clip(y, 0, 1) * 255 * np.clip(x[..., 3:], 0, 1)).astype(np.float32)


F = [sorted(q for q in glob.glob(f"{d}/*.exr") if re.fullmatch(r"\d{4}\.exr", os.path.basename(q))) for d in (a.a, a.b)]; same = sorted(set(map(os.path.basename, F[0])) & set(map(os.path.basename, F[1]))); print(len(same), "pictures in both,", same[0][:4], "to", same[-1][:4])
for d in (a.a, a.b):
    I = [show(f"{d}/{n}") for n in same]; h, w = I[0].shape[:2]; C.append(np.vstack([np.vstack([cv2.resize(np.stack([i[int(float(r) * h)] for i in I]), (w * 2, len(I) * 5), interpolation=cv2.INTER_CUBIC), np.full((8, w * 2, 3), 255, np.float32)]) for r in a.rows.split(",")]))
    G = [np.clip(i.mean(-1), 0, 255).astype(np.uint8) for i in I]; flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); V = [cv2.GaussianBlur(flow.calc(x, y, None), (0, 0), 3) / w * 100 for x, y in zip(G, G[1:])]; A = [np.hypot(*np.moveaxis(y - x, -1, 0)) for x, y in zip(V, V[1:])]
    print(f"{d}: movement {np.mean([np.hypot(*np.moveaxis(v, -1, 0)).mean() for v in V]):.3f} % of the width a picture, its change {np.mean([x.mean() for x in A]):.3f}, in the liveliest tenth {np.mean([np.percentile(x, 90) for x in A]):.3f}")
cv2.imwrite(a.out, np.clip(np.hstack([C[0], np.full((len(C[0]), 16, 3), 255, np.float32), C[1]]), 0, 255).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
