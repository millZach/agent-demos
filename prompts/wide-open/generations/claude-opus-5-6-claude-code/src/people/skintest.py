"""Plain body in a pose for the clothes check: python people/skintest.py seat phase"""
import sys
import numpy as np
import core, cast, wardrobe
from body import solve, matrices, pose_parts
k, phase = int(sys.argv[1]), sys.argv[2]; p = cast.person(k); W = matrices(solve(p, cast.pose(k, wardrobe.WHEN[phase]))); P, G = p.parts(fine=False); Q, H = pose_parts(P, G, W); V, F = core.mesh(Q, H, *core.bounds(Q, .02), .006, 1); np.savez(f"people/cache/skin_{k}_{phase}.npz", v0=V, f0=F)
