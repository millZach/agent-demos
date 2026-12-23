"""bash folk/py collar.py who_kind ...    neck and collar near, before and after tuck() -> look/folk/c_<who_kind>.jpg (upper row before)"""
import sys, numpy as np, bake, quick, cv2, tuck
from looks import WEAR, HAIR
for a in sys.argv[1:]:
    who = a.split("_")[0]; Z = np.load(f"/root/work/wideopen/folk/cache/{a}.npz"); O = {k: Z[k] for k in Z.files}; rows = []
    for q in (0, 1):
        if q:
            tuck.tuck(O)
        its = []
        for k, y in ((1, 0), (7, 30), (13, -20)):
            c = O["eye_v"][k].mean(0); V = [O["skin_v"][k], O["head_v"][k]]; F = [O["skin_f"], O["head_f"]]; C = [np.tile((.75, .38, .22), (len(v), 1)) for v in V]
            for g in O["cloths"]:
                V.append(O[f"c_{g}_v"][k]); F.append(O[f"c_{g}_f"]); C.append(np.tile((.25, .5, .6), (len(V[-1]), 1)))
            o = np.cumsum([0] + [len(v) for v in V]); r = np.radians(y); X = np.concatenate(V) - c; its.append(dict(V=X, F=np.concatenate([f + b for f, b in zip(F, o)]), C=np.concatenate(C), hair=[], yaw=y, box=(-.15, -.30, .15, .0)))
        f = f"/root/work/wideopen/look/folk/_t{q}_{a}.jpg"; quick.sheet(f, its, 3, 600, 600); rows.append(cv2.imread(f))
    cv2.imwrite(f"/root/work/wideopen/look/folk/c_{a}.jpg", np.concatenate(rows))
