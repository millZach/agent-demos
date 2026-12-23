"""side.py out.jpg frames width     rough film | final | difference"""
import cv2, numpy as np, sys
o, F, w = sys.argv[1], [int(x) for x in sys.argv[2].split(",")], int(sys.argv[3]); h = w * 9 // 16; rows = []
for f in F:
    a = cv2.resize(cv2.imread(f"out/rough2_done/{f:04d}.jpg"), (w, h), interpolation=cv2.INTER_AREA); b = cv2.resize(cv2.imread(f"out/final_done/{f:04d}.png"), (w, h), interpolation=cv2.INTER_AREA)
    g = lambda x: cv2.GaussianBlur(x.astype(np.float32), (0, 0), w / 200); d = np.clip(128 + 2 * (g(b) - g(a)), 0, 255).astype(np.uint8)
    for x, t in ((a, f"rough {f}"), (b, f"final {f}")): cv2.putText(x, t, (8, 22), 0, .6, (0, 0, 0), 3); cv2.putText(x, t, (8, 22), 0, .6, (255, 255, 255), 1)
    rows.append(np.hstack([a, b, d]))
cv2.imwrite(o, np.vstack(rows), [1, 86])
