"""rough distance field of the whole dog, for combing -> dg30_sdf.npz"""
import numpy as np, dg30_body as D
from dg30_body import *
from concurrent.futures import ProcessPoolExecutor
lo = np.min([c.P.min(0) - .11 if isinstance(c, Loft) else c.c - .03 for c in C], 0); hi = np.max([c.P.max(0) + .11 if isinstance(c, Loft) else c.c + .03 for c in C], 0); res = .0045; g = [np.arange(lo[i], hi[i], res) for i in range(3)]
def one(x): X = np.stack(np.meshgrid(x, g[1], g[2], indexing="ij"), -1); return field(X.reshape(-1, 3), C).reshape(X.shape[:3]).astype(np.float32)
if __name__ == "__main__":
    with ProcessPoolExecutor(5) as ex: d = np.concatenate(list(ex.map(one, np.array_split(g[0], 20))))
    np.savez("/root/collie/cache/dg30_source/work/dg30_sdf.npz", d=d, lo=lo, res=res); print("sdf", d.shape)
