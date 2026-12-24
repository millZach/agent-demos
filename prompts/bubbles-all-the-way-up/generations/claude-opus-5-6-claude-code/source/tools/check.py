"""Looks at drawn layers: are they whole, is there light in them, does one stand out from its neighbours. Inside Blender's Python:
  blender -b --factory-startup --python-use-system-env -P tools/check.py -- <folder> <first> <last> [WxH]
One line per bad picture ("BAD <frame> <why>"), at the end "CHECKED <n>". Bad: cannot be read, wrong size, not a number, or its light jumps away from the pictures on both sides."""
import os, sys, numpy as np, OpenImageIO as I
a = sys.argv[sys.argv.index("--") + 1:]; d, p, q = a[0], int(a[1]), int(a[2]); want = tuple(map(int, a[3].split("x"))) if len(a) > 3 else None; S = {}
for f in range(p, q + 1):
    n = f"{d}/{f:05d}.exr"
    if not os.path.exists(n): print("BAD", f, "is not there"); continue
    x = I.ImageBuf(n).get_pixels(I.FLOAT)
    if x is None or x.size == 0: print("BAD", f, "cannot be read"); continue
    if want and x.shape[:2] != (want[1], want[0]): print("BAD", f, f"has the size {x.shape[1]}x{x.shape[0]}"); continue
    if not np.isfinite(x).all(): print("BAD", f, f"has {int((~np.isfinite(x)).sum())} values that are no numbers")
    x = np.nan_to_num(x, nan=0., posinf=0., neginf=0.); S[f] = (np.minimum(x[..., :3], 8.).mean(), x[..., 3].mean() if x.shape[2] > 3 else 1.)
for f in S:
    if f - 1 in S and f + 1 in S:
        for i, w in ((0, "light"), (1, "cover")):
            l, m, r = S[f - 1][i], S[f][i], S[f + 1][i]; lo, hi = min(l, r), max(l, r)
            if m < lo * .82 - 2e-4 or m > hi * 1.22 + 2e-4: print("BAD", f, f"{w} {l:.4f} {m:.4f} {r:.4f}")
print("CHECKED", len(S))
