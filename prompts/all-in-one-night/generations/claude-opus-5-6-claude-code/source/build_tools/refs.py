"""names the 1,800 pictures of the approved preview like film pictures; the last ones (fade to black) are left out"""
import os, glob
L = sorted(glob.glob("r_*.png")); print(len(L)); assert 1795 <= len(L) <= 1805
for i, p in enumerate(L): os.replace(p, f"film_{2 * i:04d}.png") if 2 * i <= 3560 else os.remove(p)
