"""Contact sheet of FILM frames (src/film.py) with their times.  py/bin/python tools/strip.py out/pass1 0-560:8 look/lead/strip.jpg [columns 6] [width of one 320]
Takes <dir>/<part>/<frame>.jpg|png|exr of the part that shows the frame (there under its own number), or <dir>/<frame>.jpg|png. Before the bars open only the seen band is shown."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import cv2, numpy as np, film, finish
d, r, out = sys.argv[1:4]; c = int(sys.argv[4]) if len(sys.argv) > 4 else 6; w = int(sys.argv[5]) if len(sys.argv) > 5 else 320
frames = []
for b in r.split(","):
    b, _, s = b.partition(":"); lo, _, hi = b.partition("-"); frames += range(int(lo), int(hi or lo) + 1, int(s or 1))
T = []
for f in frames:
    p = next((q for e in ("jpg", "png", "exr") for q in [f"{d}/{n}/{o:04d}.{e}" for n, o in film.at(f)] + [f"{d}/{f:04d}.{e}"] if os.path.exists(q)), None)
    if p is None:
        continue
    x = finish.read(p)
    if p.endswith("exr"):
        x = np.ascontiguousarray(np.maximum(x, 0)); finish.tone().applyRGB(x)
    x = (np.clip(x, 0, 1) * 255).astype(np.uint8); h = x.shape[1] * 9 // 16
    if f < 1488 and x.shape[0] == h:
        b = int(h * (1 - 16 / 9 / 2.39) / 2); x = x[b:h - b]
    x = cv2.resize(x, (w, round(w * x.shape[0] / x.shape[1])), interpolation=cv2.INTER_AREA); cv2.rectangle(x, (0, 0), (92, 15), (0, 0, 0), -1); cv2.putText(x, f"{f / 60:5.2f} {f}", (3, 12), cv2.FONT_HERSHEY_SIMPLEX, .4, (255, 230, 120), 1, cv2.LINE_AA); T.append(x)
h = max(t.shape[0] for t in T); rows = -(-len(T) // c); W = np.zeros((rows * h, c * w, 3), np.uint8)
for i, t in enumerate(T):
    y, x = i // c * h, i % c * w; W[y:y + t.shape[0], x:x + w] = t
os.makedirs(os.path.dirname(out) or ".", exist_ok=True); cv2.imwrite(out, W[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88]); print(out, W.shape, len(T), "frames")
