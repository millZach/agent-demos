"""bash folk/py phases.py who_kind ...    8 of the 16 phases from the front, grey picture without a card -> look/folk/p_<who_kind>.jpg    (hang: with the seed he holds, as worlds2/w7.py places it; near = twice the size and also from the sides)"""
import sys, numpy as np, bake
NEAR = "near" in sys.argv
for a in [a for a in sys.argv[1:] if a != "near"]:
    O = np.load(f"/root/work/wideopen/folk/cache/{a}.npz"); w, k = a.split("_")
    if k == "hang":
        P = np.array([(.001, -.19), (.012, -.16), (.018, -.125), (.024, -.09), (.024, -.06), (.022, -.03), (.006, .005), (.006, .3)]) * 3.1; n = 16; t = np.arange(n) * 2 * np.pi / n; v = np.concatenate([np.c_[r * np.cos(t), r * np.sin(t) + .02, 0 * t + z + 1.98] for r, z in P]); q = np.array([[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(len(P) - 1) for j in range(n)])
        O = {x: O[x] for x in O.files}; O["cloths"] = np.array(list(O["cloths"]) + ["seed"]); O["c_seed_v"] = np.repeat(v[None], len(O["skin_v"]), 0); O["c_seed_f"] = q
    ys = (0, 25, -25, 0, 0, 25, -25, 0) if NEAR else (0,) * 8
    bake.picture(w, k, O, phases=tuple(range(0, 16, 2)), yaws=ys, w=500 if NEAR else 250, h=840 if NEAR else 420, name=f"/root/work/wideopen/look/folk/p_{a}.jpg")
