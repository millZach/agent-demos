"""Contact sheets from finished frames.  System Python:  python take/look.py out/rough/png look/take/sheet.jpg 1-750 --step 10 [--cols 8] [--w 320]"""
import argparse, pathlib, sys
import cv2, numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent
a = argparse.ArgumentParser(); a.add_argument("dir"); a.add_argument("out"); a.add_argument("frames"); a.add_argument("--step", type=int, default=1); a.add_argument("--cols", type=int, default=6); a.add_argument("--w", type=int, default=480); a.add_argument("--crop", type=float, nargs=4); a = a.parse_args(); fs = []
for q in a.frames.split(","): x, _, y = q.partition("-"); fs += range(int(x), int(y or x) + 1)
ims = []
for f in fs[::a.step]:
    p = ROOT / a.dir / f"{f:04d}.png"; im = cv2.imread(str(p)) if p.exists() else None
    if im is None: im = np.zeros((9 * a.w // 16, a.w, 3), "u1")
    if a.crop: h, w = im.shape[:2]; im = im[int(a.crop[1] * h):int(a.crop[3] * h), int(a.crop[0] * w):int(a.crop[2] * w)]
    im = cv2.resize(im, (a.w, im.shape[0] * a.w // im.shape[1]), interpolation=cv2.INTER_AREA); cv2.putText(im, f"{f}  {(f - 1) / 30:.2f}s", (6, 16), 0, .45, (255, 255, 255), 2, cv2.LINE_AA); cv2.putText(im, f"{f}  {(f - 1) / 30:.2f}s", (6, 16), 0, .45, (0, 0, 0), 1, cv2.LINE_AA); ims.append(im)
ims += [np.zeros_like(ims[0])] * (-len(ims) % a.cols); o = ROOT / a.out; o.parent.mkdir(parents=True, exist_ok=True); cv2.imwrite(str(o), np.vstack([np.hstack(ims[i:i + a.cols]) for i in range(0, len(ims), a.cols)]), [1, 88]); print(o, len(ims))
