"""Numbers only: eyes, butterfly and its wings of an older copy of this folder against today's, from a frame on.   python space/same.py OLD_FOLDER FROM TO"""
import sys, subprocess, json
A = """
import sys, json, numpy as np
from unittest.mock import MagicMock
for m in ("bpy", "mathutils", "look", "parts", "spkit", "spsky", "spearth", "spcircle", "spflower", "sppetals", "sphand", "spwake"): sys.modules[m] = MagicMock()
sys.path[:0] = ["src", sys.argv[1]]
import scene as S, sppath as P, spwing
R = []
for i in range(int(sys.argv[2]) * 4 - 1, int(sys.argv[3]) * 4 + 1):
    t = i / 240; e = P.eye(t); k = spwing.stroke(t)
    R.append([list(e["pos"]) + list(np.ravel(e["m"][:3, :3])) + [e["hfov"]], list(np.ravel(S.morpho_pose(t))), [float(v) for v in k.values() if np.isscalar(v)]])
print(json.dumps(R, default=float))
"""
o, a, b = sys.argv[1:4]
X, Y = (json.loads(subprocess.run([sys.executable, "-c", A, d, a, b], capture_output=True, text=True, check=True).stdout) for d in (o, "space"))
for j, n in enumerate(("eyes", "butterfly", "wings")):
    w = [max(abs(p - q) for p, q in zip(x[j], y[j])) for x, y in zip(X, Y)]; k = max(range(len(w)), key=w.__getitem__); last = [i for i, v in enumerate(w) if v > 1e-4]
    print(f"{n}: largest difference {w[k]:.6f} at frame {(int(a) * 4 - 1 + k) / 4}; above .0001 until frame {(int(a) * 4 - 1 + last[-1]) / 4 if last else 'never'}")
