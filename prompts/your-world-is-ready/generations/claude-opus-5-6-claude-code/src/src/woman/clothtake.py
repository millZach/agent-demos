"""The hoodie over the whole movement of take.py: settled in the typing pose, then the body moves in real time and the cloth follows.
  ./W -p -m 3 -t 4 src/woman/clothtake.py .0055 5.6 11.0 take     -> cache/woman/take/cloth_take.npy (int16, pictures of 1/60 s, points, 3), cloth_take.npz (triangles, seams, first picture)"""
import os, sys
sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np
from woman import cloth
MID, UNIT = np.array([-.05, -.45, .85]), 3.2e-5                  # metres; one step of the whole numbers
D = f"{env.CACHE}/take"; os.makedirs(D, exist_ok=True)
if __name__ == "__main__":
    h, a, b = (float(x) for x in sys.argv[1:4]); tag = sys.argv[4]; got = {}
    def sink(i, X): got.setdefault(i, np.round((X - MID) / UNIT).clip(-32767, 32767).astype("i2"))
    m = cloth.run("type", h, take=(a, b), sink=sink, dt=1 / 960., block=4); ks = sorted(got); print("pictures", ks[0], ks[-1], len(ks), "missing", sorted(set(range(ks[0], ks[-1] + 1)) - set(ks)))
    np.save(f"{D}/part_{os.getpid()}.npy", np.stack([got[k] for k in ks])); os.replace(f"{D}/part_{os.getpid()}.npy", f"{D}/cloth_{tag}.npy"); env.save(f"{D}/cloth_{tag}.npz", first=ks[0], mid=MID, unit=UNIT, **m)
