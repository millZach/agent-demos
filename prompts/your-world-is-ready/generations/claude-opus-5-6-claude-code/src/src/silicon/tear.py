"""tears the round clouds that pass closest under the camera at 28.2 to 28.6 s (they looked like cotton balls): holes and shreds drawn out along the wind, and thinner. Only voxels are taken away, so it costs no card time.
    ./W -m 4 -t 3 src/silicon/tear.py     cloud_mid.vdb, cloud_far.vdb -> cloud_mid_torn.vdb, cloud_far_torn.vdb, out/silicon/torn.png (before, after, from above)"""
import sys
import time

import numpy as np
import openvdb as V

sys.path[:0] = ["/root/worlds/src"]
from silicon.big import WIND  # noqa: E402

C = "/root/worlds/cache/silicon"
X, Y = (-.095, .095), (-.106, -.038)                                  # the strip along the lower edge, metres of the big chip; softly in and out
sm = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
P = np.random.default_rng(77).random((64, 64, 64), np.float32)
W = np.array(WIND[:2], float) / np.linalg.norm(WIND[:2])


def noise(p, c):
    q = [v / k for v, k in zip(p, c)]
    i = [np.floor(v).astype(np.int32) for v in q]
    f = [(lambda u: u * u * (3 - 2 * u))((v - j).astype(np.float32)) for v, j in zip(q, i)]
    out = np.zeros(len(p[0]), np.float32)
    for e in range(8):
        o = (e & 1, e >> 1 & 1, e >> 2 & 1)
        w = 1
        for u, s in zip(f, o):
            w = w * (u if s else 1 - u)
        out += w * P[(i[0] + o[0]) % 64, (i[1] + o[1]) % 64, (i[2] + o[2]) % 64]
    return out


looks = []
for name in ("mid", "far"):
    t0 = time.time()
    g = V.read(f"{C}/cloud_{name}.vdb", "density")
    v = g.transform.voxelSize()[0]
    lo, hi = g.evalActiveVoxelBoundingBox()
    zero = g.transform.indexToWorld((0, 0, 0))
    a = [max(lo[0], int((X[0] - zero[0]) / v)), max(lo[1], int((Y[0] - zero[1]) / v)), lo[2]]
    b = [min(hi[0], int((X[1] - zero[0]) / v)), min(hi[1], int((Y[1] - zero[1]) / v)), hi[2]]
    d = np.zeros([b[k] - a[k] + 1 for k in range(3)], np.float32)
    g.copyToArray(d, ijk=a)
    before = d.sum(-1) * v
    ix = np.nonzero(d > 0)
    n0 = len(ix[0])
    for part in np.array_split(np.arange(n0), max(1, n0 // 3_000_000)):
        i, j, k = (q[part] for q in ix)
        x, y, z = (np.float32(zero[m] + (a[m] + q) * v) for m, q in enumerate((i, j, k)))
        u, s = x * W[0] + y * W[1], y * W[0] - x * W[1]                # along the wind, across it
        u = u + .0016 * (noise((u, s, z), (.004, .004, .004)) - .5)
        s = s + .0016 * (noise((s, z, u), (.004, .004, .004)) - .5)
        w = .50 * noise((u, s, z + .02), (.0085, .0034, .0030)) + .30 * noise((u, s, z), (.0032, .0013, .0013)) + .20 * noise((u, s, z), (.0012, .0005, .0005))
        m = sm(x, X[0], X[0] + .02) * (1 - sm(x, X[1] - .02, X[1])) * sm(y, Y[0], Y[0] + .022) * (1 - sm(y, Y[1] - .006, Y[1]))
        e = d[i, j, k]
        d[i, j, k] = e * (1 - m) + m * e * (.02 + .40 * sm(w, .44, .68) ** 1.5)
    d[d < .008] = 0
    g.copyFromArray(d, ijk=a, tolerance=0)
    g.prune()
    g.saveFloatAsHalf = True
    V.write(f"{C}/cloud_{name}_torn.vdb", grids=[g])
    looks.append([before, d.sum(-1) * v])
    print("TORN", name, f"{n0 / 1e6:.1f} million voxels in the strip, {np.count_nonzero(d) / 1e6:.1f} left, mass {looks[-1][1].sum() / before.sum():.2f}, {time.time() - t0:.0f} s", flush=True)
    del d, g, ix
import bpy  # noqa: E402
r = [1 - np.exp(-q[::2, ::2] * 3400 * .25) for q in looks[0]]
im = np.concatenate([r[0], np.ones((r[0].shape[0], 6)), r[1]], 1).T
h, w = im.shape
b = bpy.data.images.new("look", w, h)
b.pixels.foreach_set(np.dstack([im, im, im, np.ones_like(im)]).astype(np.float32).ravel())
b.filepath_raw, b.file_format = "/root/worlds/out/silicon/torn.png", "PNG"
b.save()
