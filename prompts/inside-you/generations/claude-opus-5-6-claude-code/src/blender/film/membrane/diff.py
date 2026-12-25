"""diff.py <folder>: difference between neighbour pictures, to find jumps"""
import sys, glob, numpy as np; from PIL import Image
f = sorted(glob.glob(sys.argv[1] + '/?????.png')); A = [np.asarray(Image.open(x).convert('RGB').resize((240, 135)), float) for x in f]; d = [np.abs(b - a).mean() for a, b in zip(A, A[1:])]; m = [a.mean() for a in A]
for i, x in enumerate(d): e = np.median(d[max(0, i - 2):i + 3]); print(f[i][-9:-4], '->', f[i + 1][-9:-4], 'difference', round(x, 2), 'brightness', round(m[i + 1], 1), '<-- JUMP' if x > 1.6 * e else '')
