"""Film maker's flicker and popping check: python tools/film_motion.py film.mp4
Per shot: how much the picture moves, and frames whose change stands out from their neighbours
(a step, a one-frame flash, or a small patch that appears or vanishes)."""
import subprocess
import sys

import numpy as np

W, H, FPS = 480, 270, 60
CUTS = [0, 2.77, 5.44, 6.79, 8.12, 10.81, 13.5, 20]
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', sys.argv[1], '-vf', f'scale={W}:{H}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                     check=True, capture_output=True).stdout
frames = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3).astype(np.float32)
print(len(frames), 'frames')
step = np.zeros(len(frames))  # mean change from the previous frame
blink = np.zeros(len(frames))  # how far a frame is from the average of its neighbours, worst patch
where = [None] * len(frames)
BW, BH = 16, 15
for i in range(1, len(frames)):
    step[i] = np.abs(frames[i] - frames[i - 1]).mean()
    if i < len(frames) - 1:
        d = np.abs(frames[i] - (frames[i - 1] + frames[i + 1]) / 2).mean(axis=2)
        blocks = d[:H // BH * BH, :W // BW * BW].reshape(H // BH, BH, W // BW, BW).mean(axis=(1, 3))
        y, x = np.unravel_index(blocks.argmax(), blocks.shape)
        blink[i] = blocks[y, x]
        where[i] = (int(x * BW / W * 100), int(y * BH / H * 100))
for a, b in zip(CUTS, CUTS[1:]):
    i0, i1 = int(np.ceil(a * FPS - 1e-6)), int(np.ceil(b * FPS - 1e-6))
    s = step[i0 + 1:i1]
    bl = blink[i0 + 1:i1 - 1]
    print(f'{a:5.2f}-{b:5.2f}  change/frame median {np.median(s):5.2f}  min {s.min():5.2f}  max {s.max():5.2f}   patch blink median {np.median(bl):5.1f} max {bl.max():5.1f}')
    # steps that stand out from the neighbouring frames
    odd = []
    for i in range(i0 + 2, i1 - 2):
        around = np.median(step[max(i0 + 1, i - 6):min(i1, i + 7)])
        if step[i] > around * 1.6 + 0.6:
            odd.append((round(i / FPS, 3), 'step', round(float(step[i]), 1), round(float(around), 1)))
        near = np.median(blink[max(i0 + 1, i - 6):min(i1 - 1, i + 7)])
        if blink[i] > near * 1.6 + 5:
            odd.append((round(i / FPS, 3), 'patch', round(float(blink[i]), 1), round(float(near), 1), where[i]))
    for o in odd[:12]:
        print('      ', o)
    if len(odd) > 12:
        print('      ...', len(odd) - 12, 'more')
