"""bash folk/py laughs.py who key=v,key=v ...    tries laughs on one head, front and half side, and leaves the saved head as it is -> look/folk/laughs_<who>.jpg"""
import sys, os, shutil
import cv2, quick, crew, heads
from heads import *
who = sys.argv[1]; it = []; keep = [f"{HERE}/folk/cache/head_{who}.npz", f"{HERE}/folk/cache/headform_{who}.npz"] + [f"{HERE}/folk/tex/{who}_{k}.png" for k in ("colour", "relief", "mask")]; base = dict(LAUGH[who])
for f in keep:
    if os.path.exists(f):
        shutil.copy(f, f + ".keep")
try:
    for a in sys.argv[2:]:
        LAUGH[who] = {**base, **{k: float(v) for k, v in (x.split("=") for x in a.split(",") if x)}}; D = build(who, 1.9, 512); V, F, C = show(who, D); c = crew.person(who).hc
        for y, p in ((0, 8), (35, 8)):
            a_ = np.radians(p); R = np.array([[1, 0, 0], [0, np.cos(a_), -np.sin(a_)], [0, np.sin(a_), np.cos(a_)]]); it.append(dict(V=(V - c) @ R.T, F=F, C=C, hair=[((D[f"h_{n}_p"] - c) @ R.T, (.02, .014, .010)) for n in ("brows", "lashes")], yaw=y, box=(-.100, -.135, .100, .105)))
finally:
    for f in keep:
        if os.path.exists(f + ".keep"):
            os.replace(f + ".keep", f)
quick.sheet(f"{HERE}/look/folk/laughs_{who}.jpg", it, 6, 330, 396, far=2.2)
