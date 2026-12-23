"""Brightness jumps between neighbouring frames, in the raw pictures: python src/meadow_flicker.py <folder>. For every run of frames in a row it cuts the picture into 16 x 9 boxes and gives the largest jump that the frames before and after do not explain."""
import sys, glob, os; sys.path.insert(0, "src"); import post, numpy as np
F = sorted(int(os.path.basename(p)[:4]) for p in glob.glob(sys.argv[1] + "/[0-9]*.exr")); B = {}
for f in F: x = np.asarray(post.load(f"{sys.argv[1]}/{f:04d}.exr"))[..., :3] @ np.array([.07, .72, .21]); H, W = x.shape; B[f] = np.minimum(x, 2)[:H // 9 * 9, :W // 16 * 16].reshape(9, H // 9, 16, W // 16).mean((1, 3))
for f in F:
    if f + 1 in B and f + 2 in B:
        d = np.abs(B[f] - 2 * B[f + 1] + B[f + 2]) / (B[f + 1] + .02); i = np.unravel_index(d.argmax(), d.shape); print(f"{f}-{f+2}: whole picture {B[f].mean():.4f} {B[f+1].mean():.4f} {B[f+2].mean():.4f}; uneven change: middle {np.median(d)*100:.1f} %, most {d.max()*100:.1f} % at box row {i[0]} column {i[1]}")
