import glob, numpy as np, sys
from PIL import Image; imread = lambda p: np.asarray(Image.open(p).convert("RGB"))
from concurrent.futures import ThreadPoolExecutor
for s in ("fan", "spine", "membrane", "branch"):
    F = sorted(f for f in glob.glob(f"/root/work/insideyou/film/frames/{s}/*.png") if "part" not in f)
    if not F: continue
    with ThreadPoolExecutor(6) as ex: L = list(ex.map(lambda f: imread(f)[::4, ::4, :3].mean(), F))
    n = [int(f[-9:-4]) for f in F]; j = [(n[i], round(L[i-1], 1), round(L[i], 1)) for i in range(1, len(L)) if n[i] == n[i-1] + 1 and abs(L[i] - L[i-1]) > .05 * L[i-1]]
    print(s, len(F), "brightness", round(min(L), 1), "to", round(max(L), 1), "| steps over 5 %:", j[:10])
