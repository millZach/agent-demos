"""steps.py <folder>: how much every picture differs from the one before and from the middle of its neighbours (a jump stands out)"""
import sys, glob, numpy as np; from PIL import Image
L = sorted(glob.glob(sys.argv[1] + '/*.png')); A = [np.asarray(Image.open(f).convert('RGB').resize((240, 135)), float) for f in L]
for i in range(1, len(A) - 1): print(L[i][-9:-4], f'{int(L[i][-9:-4]) / 24:.2f} s  to the one before {np.abs(A[i] - A[i - 1]).mean():6.2f}  off the middle {np.abs(A[i] - (A[i - 1] + A[i + 1]) / 2).mean():6.2f}  light {A[i].mean():6.1f}')
