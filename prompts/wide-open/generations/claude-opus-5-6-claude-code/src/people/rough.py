"""Simple whole bodies in place (for the others to build against), and pose checks. py/bin/python people/rough.py [t ...]"""
import sys, time
import numpy as np
import core, body, figure, cast
from body import IX


def one(k, t, points=7000):
    p = cast.person(k); V, F, m = figure.make(p, cast.pose(k, t), points, seated=t < 45); M = cast.place(k, t); return V @ M[:3, :3].T + M[:3, 3], F, m


if __name__ == "__main__":
    for t in [float(x) for x in sys.argv[1:]] or [4.0]:
        out = {}
        for i, k in enumerate(cast.SEATS):
            out[f"v{i}"], out[f"f{i}"], out[f"k{i}"] = one(k, t); lo = out[f"v{i}"].min(0); print(t, k, len(out[f"v{i}"]), "low %.3f" % lo[2], "top %.2f" % out[f"v{i}"][:, 2].max(), flush=True)
        np.savez(f"people/cache/rough_{t:g}.npz", **out)
