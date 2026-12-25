"""cuts the piece of folk/tmp/foil.npz round every man of folk_c21.R -> folk_c/tmp/foil_<k>.npz (plain python, no Blender)"""
import sys, os, re, resource, numpy as np
R = "/root/work/holdstill/"; sys.path.insert(0, R + "folk_c/src"); import film
P, yaw, *_ = film.camera(37.9); s = open(R + "folk_c/src/folk_c21.py").read(); d = np.load(R + "folk/tmp/foil.npz"); v, f = d["v"].astype(np.float32), d["f"].astype(np.int32); print(v.shape, f.shape)
for k, b, m in re.findall(r"^    (\d): B\(b=([-.\d]+), d=([-.\d]+)", s, re.M):
    at = np.asarray(P[:2]) + film.polar(yaw + float(b), float(m)); ok = np.hypot(v[:, 0] - at[0], v[:, 1] - at[1]) < 4.3; g = f[ok[f].all(1)]; u, i = np.unique(g, return_inverse=True); np.savez(R + f"folk_c/tmp/foil_{k}.npz", v=v[u], f=i.reshape(-1, 3).astype(np.int32)); print(k, at, len(u), len(g))
print("peak %.2f GB" % (resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576))
