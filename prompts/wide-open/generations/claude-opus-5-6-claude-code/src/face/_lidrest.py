import sys, math
sys.path[:0] = ["face", "src"]
import numpy as np, shape, muscles
h = shape.head("us"); x = np.array([shape.EX - 6., shape.EX, shape.EX + 6.]); L = muscles._lids(x, h.a); print("eye at x", shape.EX, "| lids upper, lower, u:", L.round(2).tolist())
P = np.array([[shape.EX, math.sqrt(13.4 ** 2 - z * z), z] for z in L[1][:2]]); F = muscles.fields(P, h.a)
for k in ("wide", "squint", "down", "blink", "blinkmid", "smile_r", "brow_r", "teeth"): print(k, "upper", F[k][0].round(2), "lower", F[k][1].round(2))
