"""Are two sets of pictures the same?  python src/meadow_same.py out/a out/b   (linear EXR; differences in thousandths of the picture's mean brightness)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2, numpy as np, post
for n in sorted(set(os.listdir(sys.argv[1])) & set(os.listdir(sys.argv[2]))):
    if not n.endswith(".exr") or "part" in n: continue
    a, b = (np.asarray(post.load(f"{d}/{n}"))[..., :3].astype(float) for d in sys.argv[1:3]); d = np.abs(a - b).max(-1); m = a.mean(); q = cv2.blur((a - b).mean(-1), (24, 24)); print(f"{n}: exactly equal {100 * (d == 0).mean():.1f} % of the pixels, mean difference {1000 * d.mean() / m:.3f}, 99.9 % {1000 * np.percentile(d, 99.9) / m:.2f}, largest {1000 * d.max() / m:.1f}, largest over 24 x 24 pixels {1000 * np.abs(q).max() / m:.2f}, brightness {1000 * abs(a.mean() - b.mean()) / m:.4f}")
