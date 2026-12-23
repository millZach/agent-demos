"""How much light the glint brings, version by version, straight from the raw pictures.   python designc/glint_sum.py hero old,none,1.4"""
import os, pathlib, re, sys
import numpy as np
O = os.environ.get("O", "out/glint"); w, ways = sys.argv[1], sys.argv[2].split(","); ways += [q for q in ("old", "none") if q not in ways and pathlib.Path(f"{O}/{w}_{q}/raw").is_dir()]; at = {int(f): (int(x), int(y)) for f, x, y in re.findall(r"^(\d+): eye at (-?\d+),(-?\d+)", open(f"{O}/{w}.log").read(), re.M)}; at = {f: v for f, v in at.items() if all(pathlib.Path(f"{O}/{w}_{q}/raw/{f:04d}.npz").exists() for q in ways)}; S = {}
for q in ways:
    for f, (x, y) in at.items():
        z = np.load(f"{O}/{w}_{q}/raw/{f:04d}.npz"); c = z["rgb"][..., :3].astype(float).mean(-1); S[q, f] = c[max(0, y - 30):y + 30, max(0, x - 45):x + 45]
base = "none" if "none" in ways else None; print("light of the glint alone, in white picture points" if base else "light round the eye")
for q in ways:
    if q == base: continue
    v = np.array([(S[q, f] - S[base, f]).sum() if base else S[q, f].sum() for f in at]); top = np.array([S[q, f].max() for f in at]); print(f"{q:5s} mean {v.mean():7.1f}  spread {v.std():6.1f}   brightest point: mean {top.mean():6.1f}, spread {top.std():6.1f}   picture by picture: {' '.join(f'{x:.0f}' for x in v)}")
