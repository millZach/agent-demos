"""Small cumulus over the big chip, one weather without repeats. Two halves:
    ./W -m 3 -t 1 -p src/silicon/clouds.py field far        torch on the card -> cache/silicon/cloud_far.npz (tiles)
    ./W -m 2 -t 1 src/silicon/clouds.py vdb far              Blender's openvdb -> cache/silicon/cloud_far.vdb
Everything is a function of the place, so `mid` (finer, near the middle) shows the same clouds as `far` (the whole chip).
weather.shape gives every cloud its height out of its own width: a flat floor, wider than high. Here it gets lumps that become
smaller towards the top, a soft torn rim, and the smallest ones dissolve into shreds along the wind."""
import sys

import numpy as np

from silicon import weather

C = "/root/worlds/cache/silicon"
BASE = .0056
SETS = {"far": dict(x=(-.53, .53), y=(-.47, .47), v=.00020, top=.0088),
        "mid": dict(x=(-.12, .12), y=(-.09, .16), v=.000075, top=.0080)}


def field(name):
    import torch
    torch.set_num_threads(1)
    from common.card import card
    s = SETS[name]
    v = s["v"]
    z0 = BASE - 5 * v
    nz = int(s["top"] / v) + 8
    T = 512
    nx, ny = int(np.ceil((s["x"][1] - s["x"][0]) / v / T)), int(np.ceil((s["y"][1] - s["y"][0]) / v / T))
    out = {}
    with card(small=True):
        d = "cuda" if torch.cuda.is_available() else "cpu"
        gen = torch.Generator(device=d).manual_seed(12)
        P3 = torch.rand((64, 64, 64, 4), device=d, generator=gen)
        P2 = torch.tensor(weather.TABLE, device=d)
        sm = lambda x, a, b: weather.sm(torch, x, a, b)
        soft2 = lambda X, Y, c, k=0: weather.soft(torch, P2, X, Y, c, k)

        def heap3(X, Y, Z, c):
            u, w, h = X / c, Y / c, Z / c
            i, j, k = u.floor(), w.floor(), h.floor()
            m = torch.full_like(X, 9.0)
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    for e in (-1, 0, 1):
                        q = P3[(i + a).long() % 64, (j + b).long() % 64, (k + e).long() % 64]
                        m = torch.minimum(m, (i + a + q[..., 0] - u) ** 2 + (j + b + q[..., 1] - w) ** 2 + (k + e + q[..., 2] - h) ** 2)
            return (1 - m.sqrt()).clamp(0, 1)
        zc = (torch.arange(nz, device=d) + .5) * v + z0 - BASE
        close = 1.0 if name == "mid" else 0.0                                 # seen from close by: firmer rim, more of the small lumps
        # the plan of the clouds on one grid
        vc = .0002
        gx = torch.arange(s["x"][0] - .012, s["x"][1] + .012, vc, device=d)
        gy = torch.arange(s["y"][0] - .012, s["y"][1] + .012, vc, device=d)
        maps = torch.stack(weather.shape(torch, P2, *torch.meshgrid(gx, gy, indexing="ij"), vc))[None].float()

        def at(X, Y):
            g = torch.stack(((Y - gy[0]) / (gy[-1] - gy[0]) * 2 - 1, (X - gx[0]) / (gx[-1] - gx[0]) * 2 - 1), -1)
            return torch.nn.functional.grid_sample(maps, g[None], align_corners=True)[0]

        def soft3(a, b, h, c, k=0):
            """smooth noise in space"""
            q = [a / c, b / c, h / c]
            i = [w.floor() for w in q]
            f = [w - j for w, j in zip(q, i)]
            f = [w * w * (3 - 2 * w) for w in f]
            i = [w.long() for w in i]
            out = 0
            for e in range(8):
                o = (e & 1, e >> 1 & 1, e >> 2 & 1)
                w = 1
                for u, v_ in zip(f, o):
                    w = w * (u if v_ else 1 - u)
                out = out + w * P3[(i[0] + o[0]) % 64, (i[1] + o[1]) % 64, (i[2] + o[2]) % 64, k]
            return out
        cover = []
        for tx in range(nx):
            for ty in range(ny):
                ox, oy = s["x"][0] + tx * T * v, s["y"][0] + ty * T * v
                X, Y = torch.meshgrid((torch.arange(T, device=d) + .5) * v + ox, (torch.arange(T, device=d) + .5) * v + oy, indexing="ij")
                A, B, _, _, veil, _, _ = weather.plan(torch, P2, X, Y)
                hi, steep, size = at(X, Y)
                torn = sm(soft2(A, B, .0075, 7), .42, .85)
                mass = (hi > 1e-4).float()
                cover.append(float(mass.mean()))
                live = ((mass > .001) | (veil > .02))[..., None] & (zc[None, None] < torch.maximum(hi * 1.12 + .0009, .0022 * (veil > .02))[..., None]) & (zc[None, None] > -4 * v)
                ix = live.nonzero(as_tuple=True)
                if not len(ix[0]):
                    continue
                g = torch.zeros((T, T, nz), device=d)
                for part in torch.arange(len(ix[0]), device=d).split(8_000_000):
                    i, j, k = ix[0][part], ix[1][part], ix[2][part]
                    Z = zc[k]
                    H, S_, w_, a0, b0 = hi[i, j], size[i, j], torn[i, j], A[i, j], B[i, j]
                    up = (Z / H.clamp(min=4e-4)).clamp(0, 1)
                    a_ = a0 + .0012 * (soft3(a0, b0, Z, .0021, 0) - .5) + .0005 * (soft3(a0, b0, Z, .0008, 1) - .5)
                    b_ = b0 + .0012 * (soft3(a0, b0, Z, .0021, 2) - .5) + .0005 * (soft3(a0, b0, Z, .0008, 3) - .5)
                    f, n3 = (H - Z) / steep[i, j], 0
                    for c, low, high in ((.0030, .62, .30), (.0015, .60, .50), (.00075, .42, .66), (.00038, .30, .62), (.00019, .22, .50)):
                        if c < v * 1.5:
                            continue
                        h3 = heap3(a_, b_, Z * 1.05 + 3, c)
                        f = f + (low + (high - low) * up) * (1 + .45 * close * (c < .001)) * (.40 + .60 * S_ ** 2) * c * (h3 - .46) * (H / (.9 * c)).clamp(0, 1)      # no lump larger than its cloud
                        n3 = n3 + h3 / 5
                    wisp = .6 * soft3(a0 * .34, b0, Z * 1.6, .00125, 1) + .4 * soft3(a0 * .5, b0, Z * 1.4, .0005, 2)      # drawn out along the wind
                    f = f - (wisp - .42).clamp(min=0) * (.0012 + .0022 * w_) * (.4 + .6 * up)                 # the rim is torn
                    skin = (.00055 + .00110 * w_ + .0010 * (1 - S_)) * (1 - .5 * close)
                    den = (f / skin).clamp(0, 1) ** 1.5
                    shred = sm(wisp, .40, .66)
                    den = den * (S_ + (1 - S_) * (.035 + .30 * shred))
                    den = den * ((Z + .00022 * n3) / .00030).clamp(0, 1) * (H > 1.5e-4)            # a flat floor
                    q = veil[i, j]
                    zz = (Z - .0009 - .0006 * soft2(a0, b0, .03, 9)) / .0005
                    g[i, j, k] = torch.maximum(den, q * torch.exp(-zz * zz) * .085 * (.3 + 1.3 * wisp))
                g[g < .010] = 0
                if g.max() > 0:
                    out[f"{tx}_{ty}"] = (g.clamp(0, 1) * 255).round().byte().cpu().numpy()
                del g, live, ix
        print("card memory", round(torch.cuda.max_memory_allocated() / 1e9, 1), "cover", round(float(np.mean(cover)), 3), flush=True)
        torch.cuda.empty_cache()
    np.savez_compressed(f"{C}/cloud_{name}.npz", origin=(s["x"][0], s["y"][0], z0), v=v, T=T, **{"t" + k: a for k, a in out.items()})
    # a look from straight above, thickness of cloud
    from PIL import Image
    k = 4 if name == "far" else 2
    im = np.zeros((nx * T // k, ny * T // k), np.float32)
    for q, a in out.items():
        i, j = (int(b) for b in q.split("_"))
        im[i * T // k:(i + 1) * T // k, j * T // k:(j + 1) * T // k] = (a.sum(-1) / 255 * v).reshape(T // k, k, T // k, k).mean((1, 3))
    Image.fromarray(((1 - np.exp(-im / .0006)) * 255).astype(np.uint8).T[::-1]).save(f"/root/worlds/out/silicon/cloud_{name}.jpg", quality=92)
    print("tiles", len(out), "of", nx * ny, "filled", sum(int((a > 0).sum()) for a in out.values()) / 1e6, "million", flush=True)


def vdb(name):
    import openvdb as V
    z = np.load(f"{C}/cloud_{name}.npz")
    g = V.FloatGrid()
    g.name = "density"
    T = int(z["T"])
    for k in z.files:
        if k[0] == "t" and "_" in k:
            i, j = (int(q) for q in k[1:].split("_"))
            g.copyFromArray(z[k].astype(np.float32) / 255, ijk=(i * T, j * T, 0), tolerance=0)
    g.prune()
    t = V.createLinearTransform(voxelSize=float(z["v"]))
    t.postTranslate(tuple(float(q) for q in z["origin"] + .5 * z["v"]))
    g.transform = t
    g.gridClass = V.GridClass.FOG_VOLUME
    g.saveFloatAsHalf = True
    V.write(f"{C}/cloud_{name}.vdb", grids=[g])
    print("vdb", name, g.activeVoxelCount() / 1e6, "million")


if __name__ == "__main__":
    a = [q for q in sys.argv if q in ("field", "vdb", *SETS)]
    (field if a[0] == "field" else vdb)(a[1])
