"""Find sudden jumps between frames: python tools/pops.py out/video.mp4
Prints frames whose change is far above the frames either side of them."""
import subprocess, sys
import numpy as np
W, H = 108, 135
raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', sys.argv[1], '-vf', f'scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
f = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3).astype(np.float32)
d = np.abs(np.diff(f, axis=0)).mean((1, 2, 3))
print('frames', len(f), 'mean change', round(float(d.mean()), 2))
for i in range(len(d)):
    near = np.r_[d[max(0, i - 4):i], d[i + 1:i + 5]]
    if d[i] > 4 and d[i] > 2.2 * near.max(): print(f'pop at {(i + 1) / 30:.2f}s  change {d[i]:.1f}  neighbours up to {near.max():.1f}')
still = 0
for i, v in enumerate(d):
    still = still + 1 if v < .12 else 0
    if still == 20: print(f'nearly frozen from {(i - 19) / 30:.2f}s')
