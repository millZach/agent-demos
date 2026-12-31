"""The density of the grown universe as a shining volume in units of the block.   ./W -m 2 -t 2 src/cosmos/vdb.py"""
import numpy as np
import openvdb as vdb

C = "/root/worlds/cache/cosmos"
z = np.load(C + "/universe.npz")
L = 783.0
lo, box = z["lo"] / L, z["box"] / L
N = np.array([384, 238, 134])                                          # about 2 wafers a cell
x, s, rho = z["x"] / L, z["size"], z["rho"]
a, b, fl = z["a"], z["b"], z["flow"]
P, W = [x], [s ** 2 * 1.0]
for u in np.linspace(.1, .9, 9):                                        # wires carry light, too
    P.append(x[a] * (1 - u) + x[b] * u), W.append(.05 + .05 * np.log2(fl))
P, W = np.concatenate(P), np.concatenate(W)
g = np.clip(((P - lo) / box * N).astype(int), 0, N - 1)
d = np.bincount((g[:, 0] * N[1] + g[:, 1]) * N[2] + g[:, 2], W, N.prod()).reshape(N)
D = d.copy()


def soft(d, w):
    k = np.exp(-np.arange(-int(w * 3), int(w * 3) + 1) ** 2 / 2 / w ** 2)
    k /= k.sum()
    r = len(k) // 2
    for ax in range(3):
        o = np.zeros_like(d)
        for i, q in enumerate(k):
            o += q * np.roll(d, i - r, ax)
        d = o
    return d


d = soft(D, 1.1) * .65 + soft(D, 3.0) * .9
e = [np.clip(np.minimum(np.arange(n), n - 1 - np.arange(n)) / 3, 0, 1) for n in N]   # nothing on the faces
d *= e[0][:, None, None] * e[1][None, :, None] * e[2][None, None, :]
d = (d / np.percentile(d, 90)) ** 1.6
print("density", np.percentile(d, [10, 50, 90, 99, 99.9]).round(3), d.mean())
d[d < .02] = 0
G = vdb.FloatGrid()
G.copyFromArray(d.astype(np.float32))
G.transform = vdb.createLinearTransform([[box[0] / N[0], 0, 0, 0], [0, box[1] / N[1], 0, 0], [0, 0, box[2] / N[2], 0],
                                         [lo[0] + box[0] / N[0] / 2, lo[1] + box[1] / N[1] / 2, lo[2] + box[2] / N[2] / 2, 1]])
G.name = "density"
vdb.write(C + "/web.vdb", grids=[G])
