"""Brings her hands into Blender with the skin and nail materials of our own hand kit, in her own colours."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "handkit"))
import numpy as np
import build
import eyes_mat as E


def add(col, d):
    import mats
    mats.TONE["girl"] = dict(back=(.625, .425, .322), palm=(.690, .425, .335), flush=(.690, .262, .208), vein=(.52, .43, .37), spot=(.44, .26, .16), rough=.47, dirt=.13, hair=.3, spots=.30, soft=.52, oil=.52, oil0=.45, film=1.46, deep=.00080); sk, na = mats.skin("girl_hand", "girl"), mats.nail("girl_nail", "girl")
    for s in "LR":
        o = E.mesh(f"girl_hand_{s}", d[s + "_v"] * 1000, d[s + "_f"], [sk, na], col, None); o.data.polygons.foreach_set("material_index", d[s + "_i"].astype("i4"))
        for k in ("rest", "m1", "m2", "m3", "m4"): E.attribute(o, k, d[f"{s}_{k}"], "FLOAT_VECTOR")
        E.attribute(o, "thin", d[f"{s}_thin"])
