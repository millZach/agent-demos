"""A few small thin shreds near the middle of the big chip, a little under the other clouds, so that the weather comes in gradually (27.0 to 28.0 s).
    ./W -m 3 -t 2 src/silicon/low.py                  -> cache/silicon/cloud_low.vdb
    python3 low.py map.jpg                            a look at them from above and from the side, without Blender
Small ones near the middle, larger ones farther out: the view widens eight times a second."""
import sys

import numpy as np

C = "/root/worlds/cache/silicon"
H = .00004                                      # step of the grid
CA, SA = np.cos(np.radians(24)), np.sin(np.radians(24))
TAB = np.random.default_rng(5).random((64, 64, 64)).astype(np.float32)


def soft3(x, y, z, k=0):
    q = [x + 17.3 * k, y + 5.1 * k, z + 9.7 * k]
    i = [np.floor(w).astype(int) for w in q]
    f = [w - j for w, j in zip(q, i)]
    f = [w * w * (3 - 2 * w) for w in f]
    out = 0
    for e in range(8):
        o = (e & 1, e >> 1 & 1, e >> 2 & 1)
        w = 1
        for u, v in zip(f, o):
            w = w * (u if v else 1 - u)
        out = out + w * TAB[(i[0] + o[0]) % 64, (i[1] + o[1]) % 64, (i[2] + o[2]) % 64]
    return out


def places(n=44, seed=7):
    """x, y, height of the floor, half length along the wind"""
    g = np.random.default_rng(seed)
    out, tries = [], 0
    while len(out) < n and tries < 20000:
        tries += 1
        r, a = .0021 * (.042 / .0021) ** (g.random() ** .95), g.uniform(0, 2 * np.pi)
        x, y = r * np.cos(a), r * np.sin(a)
        size = (.00030 + .066 * r) * g.uniform(.55, 1.45)
        z = .0021 + .060 * r * g.uniform(.6, 1.0)                    # near the middle they float lower, so that we are above them earlier
        w = np.linspace(.0008, .02, 200)                              # the camera comes up along y = -z (43 degrees); none may stand so close to its way that it fills the picture
        if (np.sqrt(x ** 2 + (y + w) ** 2 + (min(z, .0046) - w) ** 2) / size).min() < 5.0:
            continue
        if any((x - q[0]) ** 2 + (y - q[1]) ** 2 < (1.35 * (size + q[3])) ** 2 for q in out):
            continue
        out.append((x, y, min(z, .0046), size))
    return out


def shred(size, g):
    """density of one of them in its own box (x, y, z), corner of the box"""
    kids = [(g.uniform(-.75, .75), g.normal() * .16, g.uniform(.45, 1.0)) for _ in range(5)] + [(0, 0, 1.0)]
    m = int(1.75 * size / H)
    n, nz = np.arange(-m, m + 1) * H, np.arange(-3, int(.62 * size / H) + 6) * H
    X, Y, Z = np.meshgrid(n, n, nz, indexing="ij")
    A, B = (X * CA + Y * SA) / size, (-X * SA + Y * CA) / size
    Z = Z / size
    k = g.uniform(0, 40)
    a = A + .55 * (soft3(A * 2.1, B * 2.1, Z * 2.1, k) - .5) + .22 * (soft3(A * 5, B * 5, Z * 5, k + 1) - .5)
    b = B + .50 * (soft3(A * 2.1, B * 2.1, Z * 2.1, k + 2) - .5) + .22 * (soft3(A * 5, B * 5, Z * 5, k + 3) - .5)
    f = -9.0
    for u, w, s in kids:
        f = np.maximum(f, s * (1 - np.sqrt(((a - u) / (.62 * s)) ** 2 + ((b - w) / (.36 * s)) ** 2 + (Z / (.24 * s)) ** 2)))
    wisp = .5 * soft3(A * 2.2, B * 6.5, Z * 7, k + 4) + .3 * soft3(A * 5, B * 13, Z * 14, k + 5) + .2 * soft3(A * 11, B * 26, Z * 26, k + 6)
    f = f - 1.3 * np.clip(wisp - .40, 0, None)
    d = np.clip(f / .42, 0, 1) ** 1.1 * (.35 + 1.6 * np.clip(wisp - .25, 0, None))
    d *= np.clip((Z + .035) / .05, 0, 1)                               # a flat floor
    return np.clip(d, 0, 1).astype(np.float32), m


def all_():
    g = np.random.default_rng(3)
    for x, y, z, s in places():
        d, m = shred(s, g)
        yield (x, y, z, s), np.minimum(d * g.uniform(1.0, 2.6) * (.0016 / max(s, .0004)) ** .8, 1), (round(x / H) - m, round(y / H) - m, round(z / H) - 3)


if __name__ == "__main__":
    if sys.argv[-1].endswith(".jpg"):
        from PIL import Image
        H = .00008                                                    # enough for a look
        k = int(.046 / H)
        top, side, n = np.zeros((2 * k, 2 * k), np.float32), np.zeros((2 * k, 130), np.float32), 0
        for p, d, (i, j, l) in all_():
            i, j = i + k, j + k
            top[i:i + d.shape[0], j:j + d.shape[1]] += d.sum(2) * H
            side[i:i + d.shape[0], l:l + d.shape[2]] += d.sum(1) * H
            n += (d > .01).sum()
            print("%.4f %.4f %.4f size %.5f densest way %.2f" % (*p, d.sum(2).max() * H * 3400))
        print(n / 1e6, "million points")
        f = lambda a: Image.fromarray((255 * (1 - np.exp(-a * 3400))).astype(np.uint8).T[::-1])
        f(top).save(sys.argv[-1])
        f(side).save(sys.argv[-1].replace(".jpg", "_side.jpg"))
    else:
        import openvdb as V
        g = V.FloatGrid()
        g.name = "density"
        for _, d, ijk in all_():
            d[d < .008] = 0
            g.copyFromArray(d, ijk=ijk, tolerance=0)
        g.prune()
        g.transform = V.createLinearTransform(voxelSize=H)
        g.gridClass, g.saveFloatAsHalf = V.GridClass.FOG_VOLUME, True
        V.write(C + "/cloud_low.vdb", grids=[g])
        print("vdb low", g.activeVoxelCount() / 1e6, "million")
