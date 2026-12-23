"""Do two neighbouring sections show the same picture where they overlap? For every shared frame that both have: how much they differ, and the worst places next to each other (left the earlier section, right the later one, last the difference four times as strong).
  python take/seams.py out/t18 look/take/seams.jpg [AB BC ...]          reads out/t18/<section>/png/NNNN.png"""
import pathlib, sys
import cv2, numpy as np
D, out = pathlib.Path(sys.argv[1]), sys.argv[2]; rows = []
for p in sys.argv[3:] or ("AB", "BC", "CD", "DE", "EF"):
    a, b = ({f.stem: f for f in (D / s / "png").glob("[0-9]*.png")} for s in p); both = sorted(set(a) & set(b))
    if not both: print(p, "nothing shared yet"); continue
    for n in both:
        x, y = cv2.imread(str(a[n])), cv2.imread(str(b[n])); d = np.abs(x.astype("f4") - y).mean(2); k = max(9, x.shape[1] // 80); g = cv2.blur(d, (k, k)); s = [f"{n}: mean {d.mean():.2f}, brightness {x.mean():.2f} / {y.mean():.2f}"]; h, w = 9 * x.shape[1] // 48, x.shape[1] // 3
        for _ in range(2):
            v, u = np.unravel_index(g.argmax(), g.shape); s.append(f"({u * 1920 // x.shape[1]}, {v * 1920 // x.shape[1]}) {g[v, u]:.0f}"); y0, x0 = int(np.clip(v - h // 2, 0, x.shape[0] - h)), int(np.clip(u - w // 2, 0, x.shape[1] - w)); c = [cv2.resize(q[y0:y0 + h, x0:x0 + w], (640, 360), interpolation=cv2.INTER_AREA if w > 640 else cv2.INTER_CUBIC) for q in (x, y, np.clip(cv2.cvtColor(d, cv2.COLOR_GRAY2BGR) * 4, 0, 255).astype("u1"))]; cv2.putText(c[0], f"{p} {n}  ({x0}, {y0})", (8, 22), 0, .6, (0, 255, 255), 2); rows.append(np.hstack(c)); g[max(0, v - h // 2):v + h // 2, max(0, u - w // 2):u + w // 2] = 0
        print(p, *s, sep="  ")
if rows: cv2.imwrite(out, np.vstack(rows), [1, 86]); print(out, len(rows))
