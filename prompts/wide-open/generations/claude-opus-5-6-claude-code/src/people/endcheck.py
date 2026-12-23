"""Heads at the end: which way they look (degrees from our line of sight: 90 = profile, 0 = at us, 180 = away). python people/endcheck.py [take-off]"""
import sys, os; sys.path[:0] = [os.path.join(os.path.dirname(__file__), "..", "src"), os.path.dirname(__file__)]
import numpy as np, cast, eyes, math
from body import IX
if len(sys.argv) > 1:
    m = cast._path(); d = float(sys.argv[1]) - m.OFF2; P = m.pose; m.pose = lambda t: P(t - d); m.OFF2 += d; m.GONE2 += d
print("butterfly", cast.flight())
for t in np.arange(cast.flight()[0] - .2, cast.flight()[0] + 2.8, .2):
    e = np.array(eyes.eye(t)["pos"]); r = []
    for k in (2, 3, 4, 5, 6):
        W = cast.world(k, t)[IX["head"]]; H = W[:3, :3] @ cast.person(k).J["head"] + W[:3, 3]; f = W[:3, :3] @ np.array([0, 1., 0]); c = e - H; r.append(f"{k}: {math.degrees(math.acos(f @ c / np.linalg.norm(c))):.0f} laugh {cast.mirth(k, t):.1f}")
    print("%.1f" % t, r, np.round(cast.flyer(t), 1))
