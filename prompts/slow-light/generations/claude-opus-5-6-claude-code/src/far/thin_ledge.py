"""Thins a finished ledge mesh without building it again.   python far/thin_ledge.py in.npz out.npz"""
import sys, os, numpy as np
sys.path[:0] = ["far/lab/land", "far/lab/src"]
import thin, keep
z = np.load(sys.argv[1]); P = z["co"]; i, j = thin.grid(P); g = np.ix_(i, j); print(P.shape, "->", len(i), len(j)); keep.savez(sys.argv[2], **{k: z[k][g] for k in z.files})
