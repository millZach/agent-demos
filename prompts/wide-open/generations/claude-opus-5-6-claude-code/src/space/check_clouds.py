"""Numbers only: which cloud card lies at a place in the picture?   python space/check_clouds.py FRAME X Y   (0..1 from the top left).  Prints number, picture, tint, light, distance, where its middle is and how large it is."""
import sys, types, math, os, numpy as np
from unittest.mock import MagicMock
for m in ("bpy", "mathutils", "look", "parts", "spkit", "spearth", "spflower"): sys.modules[m] = MagicMock()
sys.path[:0] = ["src", "space"]
import sppath as P, spsky as S
got = {}
TEX = [f"gas{i:02d}.png" for i in range(12)] + [f"haze{i:02d}.png" for i in range(6)]
if not os.path.isdir("space/tex"): S.os = types.SimpleNamespace(listdir=lambda d: TEX, path=os.path)
def cards(name, c, cam, src, p, z, roll, w, tint, amount, far, cov, late): got.update(p=p, z=z, w=np.array(w), tint=tint, amount=amount, far=far, late=late)
S.cards = cards; S.picture = MagicMock(); S.clouds(None, None, "final")
if __name__ == "__main__":
    f, X, Y = int(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]); rows = []
    for i, (p, z) in enumerate(zip(got["p"], got["z"])):
        x, y, d = P.project(f / 60, p)
        if d < 0: continue
        dist = np.linalg.norm(p - P.eye(f / 60)["pos"]); r = z / d / 1.56; off = math.hypot(x - X, (y - Y) * 9 / 16)
        if off < r: rows.append((-got["amount"][i] * (1 - off / r) * got["tint"][i].sum(), i, x, y, r, dist, off / r))
    print(len(got["p"]), "cards")
    for _, i, x, y, r, d, o in sorted(rows)[:14]: print(f"{i:4d} {TEX[got['w'][i]][:-4]} tint {np.round(got['tint'][i], 2)} light {got['amount'][i]:.2f} far {got['far'][i]:.2f} late {got['late'][i]:.0f}  middle {x:.2f} {y:.2f} radius {r:.2f}, {d:.0f} m, off middle {o:.2f}")
