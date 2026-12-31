"""everypic.py A.mp4 B.mp4 F0 F1: every single picture of both films: darkest picture, pictures that differ outside F0..F1, biggest jump inside"""
import subprocess, sys, numpy as np
def rd(p): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vf", "scale=240:134:flags=area", "-pix_fmt", "gray", "-f", "rawvideo", "-"], capture_output=True).stdout, np.uint8).reshape(-1, 134, 240).astype(np.float32)
a, b = rd(sys.argv[1]), rd(sys.argv[2]); f0, f1 = int(sys.argv[3]), int(sys.argv[4]); m, n = a.mean((1, 2)), b.mean((1, 2)); d = np.abs(a - b).mean((1, 2)); o = np.r_[d[:f0], d[f1 + 1:]]
print("pictures", len(a), len(b), "| darkest new %.1f (picture %d), old %.1f (picture %d)" % (m.min(), m.argmin(), n.min(), n.argmin())); print("largest difference outside %d-%d: %.3f; inside: %.3f (picture %d)" % (f0, f1, o.max(), d[f0:f1 + 1].max(), f0 + d[f0:f1 + 1].argmax())); print("brightness at 912..916, 926..930:", np.round(m[912:917], 1), np.round(m[926:931], 1))
