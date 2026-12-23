"""compare.py A B      raw pictures of two folders: are they the same?"""
import os, sys; sys.path.insert(0, "src"); os.environ.setdefault("OPENCV_IO_ENABLE_OPENEXR", "1")
import numpy as np, finish
for n in sorted(os.listdir(sys.argv[1])):
    a, b = (np.asarray(finish.read(f"{d}/{n}"), np.float32) for d in sys.argv[1:3]); d = np.abs(a - b); print(f"{n}: same {np.array_equal(a, b)}, largest difference {d.max():.5f}, mean {d.mean():.7f} (picture's mean {a.mean():.4f}), points that differ by more than 1/255: {(d.max(-1) > 1 / 255).mean() * 100:.3f} %")
