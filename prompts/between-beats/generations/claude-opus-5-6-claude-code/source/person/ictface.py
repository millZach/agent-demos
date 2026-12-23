"""The scanned morphable head: mix(ids, ex) -> vertices in centimetres. numpy only."""
import os
import numpy as np
HERE = "/root/work/beats/person"
_d = None


def data():
    global _d
    if _d is None:
        z = np.load(f"{HERE}/out/ict.npz"); _d = {k: z[k] for k in z.files}; _d["names"] = [str(n) for n in _d["names"]]; f = f"{HERE}/out/shape.npy"; _d["shape"] = np.load(f) if os.path.exists(f) else 0.
    return _d


def mix(ids, ex=None):
    d = data(); v = d["base"] + np.tensordot(np.asarray(ids, np.float32), d["id"][:len(ids)], 1) + d["shape"]                  # shape.py: ears, jaw
    for k, w in (ex or {}).items():
        for n in ([k] if k in d["names"] else [k + "_L", k + "_R"]):
            v = v + w * d["ex"][d["names"].index(n)]
    return v


def faces(lo=0, hi=None):
    """list of faces of the polygon range"""
    d = data(); s = np.concatenate([[0], np.cumsum(d["count"])]); hi = hi or len(d["count"]); return [d["loops"][s[i]:s[i + 1]].tolist() for i in range(lo, hi)]
