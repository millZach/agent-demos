"""Compares out/blocktest (lead/blocktest.sh) with the rough film and with the block before. Both pictures are small and slightly softened, so that grain does not count."""
import cv2, glob, os, numpy as np
R = lambda p: cv2.GaussianBlur(cv2.resize(cv2.imread(p), (640, 360), interpolation=cv2.INTER_AREA).astype(np.float32), (0, 0), 1.5)
def say(kind, f, a, b):
    if f < 1488: a, b = a[50:310], b[50:310]          # behind the bars nothing counts
    d = np.abs(a - b); m = (b - a).mean((0, 1)); c = cv2.resize(d.mean(2), (16, 9), interpolation=cv2.INTER_AREA); y, x = np.unravel_index(np.argmax(c), c.shape); look = "" if np.abs(m).max() < 1 and c.max() < 9 else "   LOOK"
    print(f"{kind} {f:4d}: difference {d.mean():5.2f}, mean colour {m.round(1)}, largest field {c.max():.0f} at {(x + .5) / 16:.2f} {(y + .5) / 9:.2f}{look}")
for p in sorted(glob.glob("out/blocktest/own/*.jpg")):
    f = int(os.path.basename(p)[:4]); q = f"out/rough2/room/{f:04d}.jpg"
    if os.path.exists(q): say("against the rough film", f, R(q), R(p))
for p in sorted(glob.glob("out/blocktest/before/*.jpg")):
    q = p.replace("before", "own")
    if os.path.exists(q): say("border: things of the block before / own", int(os.path.basename(p)[:4]), R(p), R(q))
