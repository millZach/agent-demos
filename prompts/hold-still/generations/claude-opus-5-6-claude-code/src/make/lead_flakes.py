"""which crumbs of the fall come close to the lens: blender -b --factory-startup -P src/lead_flakes.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import seed_film as F, film, numpy as np
from mathutils import Vector
F.load()
for k in range(0, 100, 2):
    t = k / 60; F._fall(t); e = Vector(film.camera(t)[0]); r = sorted(((o.location - e).length * 1000, n, i, round(o.scale[0], 2)) for n in ("others", "tan", "ash") for i, (o, *_) in enumerate(F.C[n]))
    print(f"T {t:.3f}", " ".join(f"{n}{i} {d:.1f} mm x{s}" for d, n, i, s in r[:4]))
