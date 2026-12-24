"""How the shapes of one picture are put on the disk: positions exact (also srest, it runs up to 78), everything else as half floats. numpy only, both Pythons read it."""
import os, numpy as np
HALF = {"hside", "hseed", "hwake", "sfilm", "sinner", "fvel", "flight", "ftilt", "fglint", "evel", "elight", "gvel", "hvel", "hheat", "hthick", "svel", "slight", "sbend", "rvel", "rgirth"}
def save(p, r):
    q = f"{p[:-4]}.part"; f = open(q, "wb"); np.savez(f, **{k: (v.astype(np.float16) if k in HALF else v) for k, v in r.items()}); f.close(); n = os.path.getsize(q); os.replace(q, p); return n
def load(p):
    with np.load(p) as z: return {k: (z[k].astype(np.float32) if z[k].dtype == np.float16 else z[k]) for k in z.files}
