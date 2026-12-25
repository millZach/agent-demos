"""the smooth sheet under the new foil and the bark behind it as grids -> out/foilgrid.npz. No card.  blender -b --factory-startup -P src/trunk_foilgrid.py -- [out=...] [step=.03]
top edge from src/trunk_foil_top.npy when it is there"""
import sys, os, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import ground, trunk_field as F, trunk_foil as W
K = dict(out="out/foilgrid.npz", step=.03)
for a in (sys.argv[sys.argv.index("--") + 1:] if __name__ == "__main__" and "--" in sys.argv else []): n, v = a.split("=", 1); K[n] = type(K[n])(v)


def flat(S, V, H_, AZ, out, edge): out[:] = 0; edge[:] = 0


def base(step=.03, up=1., out_=1., top=None):
    o = W.creases, W.TOP; W.creases = flat; W.TOP = o[1] if top is None else top
    try: rows, nc, P, UV = W.shape(step, up=up, out_=out_)
    finally: W.creases, W.TOP = o
    return P.reshape(rows, nc, 3), UV.reshape(rows, nc, 3), int(3.1 / step)


if __name__ == "__main__":
    f = H + "/trunk_foil_top.npy"; P, UV, nup = base(K["step"], top=np.load(f) if os.path.exists(f) else None); az = np.arange(0, 360, .16); z = np.arange(-1.4, 5., .02); B, C, *_ = F.surface(W.YEAR, np.radians(az), z, .013, F.ground_ring(W.YEAR), 4)
    g = np.arange(-17, 17.01, .1); X, Y = np.meshgrid(g, g); G = ground.height(X, Y); np.savez_compressed(K["out"], P=P, UV=UV, nup=nup, bark=np.hypot(B[:, 0], B[:, 1]).reshape(len(z), -1).astype(np.float32), baz=az, bz=z, g=G.astype(np.float32), gx=g); print("grid written", P.shape)
