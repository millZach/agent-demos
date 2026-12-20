"""How far every rail and ledge stands clear of the steps and tops it runs over, from the layout alone. usage: python tools/railclear.py [layout folder]
For a bar the gap is under it, for a ledge it is how far its top is above what is beside it. Prints BAD where the two touch."""
import contextlib, importlib, io, os, runpy, sys, tempfile
import numpy as np

here = os.path.dirname(os.path.abspath(__file__))
src = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(here, "..", "blender")
sys.path.insert(0, src)
L = importlib.import_module("layout_big")
every, LONG = list(L.PIECES), ("rail", "hubba", "curb")
L.PIECES[:] = [p for p in every if p[0] not in LONG]  # what they stand on, without them
sys.argv = ["greybox.py", tempfile.mkdtemp()]
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(os.path.join(here, "..", "blender", "greybox.py"))
H, x0, z0, cell = g["H"], g["xs0"], g["zs0"], g["CELL"]
at = lambda x, z: H[int(round((z - z0) / cell)), int(round((x - x0) / cell))]  # noqa: E731
bad = 0
for kind, p in every:
    if kind not in LONG:
        continue
    a, b, y = np.array(p["a"]), np.array(p["b"]), L.SURFACES[p["on"]][4]
    ta, tb = (p["top_a"], p["top_b"]) if "top_a" in p else (p["floor"] + p["height"],) * 2
    n = np.linalg.norm(b - a)
    side = np.array([-(b - a)[1], (b - a)[0]]) / n
    reach = 0.0 if kind == "rail" else 0.011  # beside a ledge, where the steps are
    gaps = []
    for u in np.arange(0, 1.0001, 0.001 / n):
        q = a + (b - a) * u
        under = max(at(*(q + side * s)) for s in (-reach, reach))
        gaps.append(y + ta + (tb - ta) * u - (0.0044 if kind == "rail" else 0.0) - under)
    k = int(np.argmin(gaps))
    ok = gaps[k] > 0.003
    bad += not ok
    print(f"{'ok ' if ok else 'BAD'} {p['name']:<13} least {gaps[k] * 1000:6.1f} mm at {k:3d} mm of {n * 1000:.0f}, at its start {gaps[0] * 1000:5.1f}, at its end {gaps[-1] * 1000:5.1f}")
sys.exit(bad > 0)
