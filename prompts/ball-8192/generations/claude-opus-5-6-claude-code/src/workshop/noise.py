"""How clean is each sample count? Compares <view>_s<k>.png with the highest one. python noise.py <folder> <view> 16,32,64 512"""
import sys, cv2, numpy as np
d, v, ks, ref = sys.argv[1:]; R = cv2.imread(f'{d}/{v}_s{ref}.png').astype(np.float32)
for k in ks.split(','):
    e = np.abs(cv2.imread(f'{d}/{v}_s{k}.png').astype(np.float32) - R).max(2); b = cv2.blur(e, (32, 32)); y, x = np.unravel_index(b.argmax(), b.shape); print(f'{v} {k:>4}: mean error {e.mean():.2f} of 255, 99.9 % {np.percentile(e, 99.9):.0f}, worst place {b.max():.1f} at x {x} y {y}')
