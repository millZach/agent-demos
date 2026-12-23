"""Writes a file whole or not at all, and leaves snapshots of the old one untouched."""
import os, numpy as np
def savez(f, **a): t = f.with_name(f.stem + ".tmp.npz"); np.savez(t, **a); os.replace(t, f)
