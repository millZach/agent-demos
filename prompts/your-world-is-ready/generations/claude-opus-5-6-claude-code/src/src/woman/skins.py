"""writes down who carries which point of the two head nets (the same as moving.py does when it builds her): ./W -p -m 2 -t 1 src/woman/skins.py"""
import os, sys
sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np
from woman import pose, jaw
D = f"{env.CACHE}/take"
def fr(R, p): m = np.eye(4); m[:3, :3] = R; m[:3, 3] = p; return m
for key in ("click", "up"):
    d = np.load(f"{env.CACHE}/head_{key}.npz"); q = np.load(f"{D}/low_head_{key}_0.220.npz"); i, g = q["i"], q["f"]; jk = pose.at(key); v = d["v"].astype(float)[i]; r = d["rest"][i].astype(float); w = jaw.carry(r, v, jk, pose.numbers(key)["jaw"], key); inv = [np.linalg.inv(x) for x in (fr(jk["Rh"], jk["head"]), fr(jk["Rn"], jk["C7"]), fr(jk["Rc"], jk["T12"]))]; p = f"{D}/skin_head_{key}.npz"
    np.savez(f"{p}.{os.getpid()}.npz", v=np.asarray(v, "f4"), w=np.asarray(w, "f4"), inv=np.asarray(inv, float), f=np.asarray(g, "i4"), i=np.asarray(np.flatnonzero(w[0] < .97), "i4"), keep=np.asarray(np.clip((.97 - w[0]) / .3, 0, 1), "f4")); os.replace(f"{p}.{os.getpid()}.npz", p); print(key, "points", len(v), "carried by neck or chest", int((w[0] < .97).sum()))
