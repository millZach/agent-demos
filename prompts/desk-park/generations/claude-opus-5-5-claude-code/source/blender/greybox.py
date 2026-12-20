"""Turns layout_big.py into a height map, rails and a park.json in a second, without Blender, to tune how the park rides.

run: python blender/greybox.py <out-dir>     writes grey.json and grey_height.bin (uint16, 0.01 mm, 2 mm cells)
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout_big as L  # noqa: E402

CELL, MARGIN = 0.002, 0.02
xs0 = min(s[0] for s in L.SURFACES.values()) - MARGIN
zs0 = min(s[2] for s in L.SURFACES.values()) - MARGIN
nx = int(round((max(s[1] for s in L.SURFACES.values()) + MARGIN - xs0) / CELL)) + 1
nz = int(round((max(s[3] for s in L.SURFACES.values()) + MARGIN - zs0) / CELL)) + 1
X, Z = np.meshgrid(xs0 + np.arange(nx) * CELL, zs0 + np.arange(nz) * CELL)
H = np.full((nz, nx), -1.0)
rails = []
for x0, x1, z0, z1, y in L.SURFACES.values():
    m = (X >= x0) & (X <= x1) & (Z >= z0) & (Z <= z1)
    H[m] = np.maximum(H[m], y)


def local(at, turn):
    t = math.radians(turn)
    c, s = math.cos(t), math.sin(t)
    dx, dz = X - at[0], Z - at[1]
    return dx * c - dz * s, dx * s + dz * c  # u, w


def put(mask, h):
    H[mask] = np.maximum(H[mask], np.broadcast_to(h, H.shape)[mask])


def prism(on, at, turn, width, profile, **_):
    u, w = local(at, turn)
    y = L.SURFACES[on][4]
    h = np.full(H.shape, -1.0)
    for (u0, h0), (u1, h1) in zip(profile[:-1], profile[1:]):
        if u1 > u0:
            m = (u >= u0) & (u <= u1)
            h[m] = np.maximum(h[m], y + h0 + (h1 - h0) * (u[m] - u0) / (u1 - u0))
    put((np.abs(w) <= width / 2) & (h > -0.5), h)


def stairs(on, at, turn, width, steps, rise, run, **_):
    prof = []
    for k in range(steps):
        prof += [(k * run, (steps - k) * rise), ((k + 1) * run, (steps - k) * rise)]
    prism(on, at, turn, width, prof)


def quarter(on, at, turn, width, radius=0.13, angle=50, deck=0.086, back_h=0.105, **_):
    a = math.radians(angle)
    run, top = radius * math.sin(a), radius * (1 - math.cos(a))
    arc = [(radius * math.sin(a * k / 20), radius * (1 - math.cos(a * k / 20))) for k in range(21)]
    prism(on, at, turn, width, arc + [(run + deck, top)])
    prism(on, at, turn, width, [(run + deck, back_h), (run + deck + 0.004, back_h)])
    # the coping is a rail too
    t = math.radians(turn); c, s = math.cos(t), math.sin(t)
    y = L.SURFACES[on][4] + top + 0.0012
    ends = [(at[0] + run * c + w * s, at[1] - run * s + w * c) for w in (-width / 2 + 0.006, width / 2 - 0.006)]
    rails.append(dict(a=ends[0], b=ends[1], ya=y, yb=y, kind="coping"))


def slab(on, at, low, high, h, **_):
    u, w = np.abs(X - at[0]), np.abs(Z - at[1])
    k = np.minimum((low[0] - u) / (low[0] - high[0]), (low[1] - w) / (low[1] - high[1]))
    put(k >= 0, L.SURFACES[on][4] + h * np.clip(k, 0, 1))


def bar(a, b, ya, yb, half):
    ax, az = b[0] - a[0], b[1] - a[1]
    n = math.hypot(ax, az)
    u = ((X - a[0]) * ax + (Z - a[1]) * az) / n
    w = ((X - a[0]) * az - (Z - a[1]) * ax) / n
    return (u >= 0) & (u <= n) & (np.abs(w) <= half), ya + (yb - ya) * np.clip(u / n, 0, 1), w


def note(a, b, ya, yb, kind):
    n = math.hypot(b[0] - a[0], b[1] - a[1]); k = 0.006 / n
    p = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)  # noqa: E731
    rails.append(dict(a=p(k), b=p(1 - k), ya=ya + (yb - ya) * k, yb=yb - (yb - ya) * k, kind=kind))


def rail(on, a, b, top_a, top_b, radius=0.0022, **_):
    y = L.SURFACES[on][4]
    m, h, w = bar(a, b, y + top_a, y + top_b, radius)
    put(m, h - radius + np.sqrt(np.maximum(0, radius ** 2 - w ** 2)))
    note(a, b, y + top_a, y + top_b, "rail")


def curb(on, a, b, floor, height, width=0.014, **_):
    y = L.SURFACES[on][4] + floor + height
    m, h, _w = bar(a, b, y, y, width / 2)
    put(m, h)
    note(a, b, y, y, "ledge")


def hubba(on, a, b, top_a, top_b, width=0.014, **_):
    y = L.SURFACES[on][4]
    m, h, _w = bar(a, b, y + top_a, y + top_b, width / 2)
    put(m, h)
    note(a, b, y + top_a, y + top_b, "ledge")


def bridge(a, b, width, ha, hb, **_):
    m, h, _w = bar(a, b, ha, hb, width / 2)
    put(m, h)


MAKE = dict(prism=prism, stairs=stairs, quarter=quarter, slab=slab, rail=rail, curb=curb, hubba=hubba, bridge=bridge)
for kind, args in L.PIECES:
    MAKE[kind](**args)

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
np.where(H < 0, 65535, np.minimum(65534, np.round(H / 0.00001))).astype(np.uint16).tofile(os.path.join(out, "grey_height.bin"))
r5 = lambda v: [round(float(q), 4) for q in v]  # noqa: E731
json.dump({
    "height": {"file": "grey_height.bin", "nx": nx, "nz": nz, "x0": round(xs0, 4), "z0": round(zs0, 4), "cell": CELL, "unit": 0.00001},
    "rails": [dict(a=r5(r["a"]), b=r5(r["b"]), ya=round(r["ya"], 5), yb=round(r["yb"], 5), kind=r["kind"]) for r in rails],
    "spawn": L.SPAWN, "gaps": L.GAPS, "surfaces": {k: list(v) for k, v in L.SURFACES.items()},
    "camBox": {"xMin": -1.7, "xMax": 2.9, "zMin": -0.98, "zMax": 1.6},
}, open(os.path.join(out, "grey.json"), "w"), indent=1)
solid = (H >= 0).sum() * CELL * CELL
print(f"{nx} x {nz} cells, {solid:.2f} square metres to ride, {len(rails)} rails, highest {H.max() * 1000:.0f} mm")
