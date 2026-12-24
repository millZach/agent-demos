"""The net's fine piece in the form lead/wetgeo.py wants -> out/foam_m.npz (all walls, also those that burst later), and a copy of wetgeo.py that uses fewer threads"""
import numpy as np, re
z = np.load("out/foam/net.npz"); f = z["fine"][z["Q"]].all(1); Q = z["Q"][f]; u, i = np.unique(Q, return_inverse=True); new = np.full(len(z["V"]), -1); new[u] = np.arange(len(u)); s = z["seam"]; s = s[(new[s] >= 0).all(1)]
np.savez("out/foam_m.npz", V=z["V"][u] * 1e-3, Q=i.reshape(Q.shape).astype(np.int32), A=z["A"][f], B=z["B"][f], seam=new[s].astype(np.int32), deg=z["deg"][u], C=z["C"] * 1e-3, R=z["R"] * 1e-3); print("faces", len(Q), "points", len(u))
t = open("lead/wetgeo.py").read().replace("T = 48", "T = 14"); open("foam/wetgeo_few.py", "w").write(t)
