"""Laptop: looks at a run of small frames.  python eye/motion.py look/eye/mo_pour 30 [every]   -> <folder>.mp4, <folder>_sheet.jpg, and the brightness of every frame (flicker, black)."""
import glob, subprocess, sys
import numpy as np
from PIL import Image
d, fps = sys.argv[1].rstrip("/"), sys.argv[2]; ev = int(sys.argv[3]) if len(sys.argv) > 3 else 4
F = sorted(glob.glob(d + "/*.jpg")); I = [Image.open(f).convert("RGB") for f in F]; A = [np.asarray(i.resize((160, 90)), float) / 255 for i in I]; m = np.array([a.mean() for a in A]); dark = np.array([(a.max(2) < .06).mean() for a in A]); dif = np.array([0] + [np.abs(a - b).mean() for a, b in zip(A[1:], A)])
print("frames", len(F), "brightness min %.2f max %.2f" % (m.min(), m.max()), "largest share of black %.3f" % dark.max())
s = np.diff(m); turn = [int(F[i + 1][-8:-4]) for i in range(len(s) - 1) if s[i] * s[i + 1] < 0 and min(abs(s[i]), abs(s[i + 1])) > .03]; print("quick up-and-down of the whole picture at:", turn or "nowhere")
print(" ".join(f"{int(f[-8:-4])}:{x:.2f}/{y:.2f}" for f, x, y in zip(F, m, dif)))
P = I[::ev]; w, h = 480, 270; c = 5; r = -(-len(P) // c); S = Image.new("RGB", (c * w, r * h)); [S.paste(p.resize((w, h)), (i % c * w, i // c * h)) for i, p in enumerate(P)]; S.save(d + "_sheet.jpg", quality=88)
W, H = I[0].size; q = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", fps, "-i", "-", "-pix_fmt", "yuv420p", "-crf", "16", d + ".mp4"], stdin=subprocess.PIPE); [q.stdin.write(i.tobytes()) for i in I]; q.stdin.close(); q.wait(); print(d + ".mp4")
