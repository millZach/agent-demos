"""Desk Park: a desk, a deep window sill above it and a low table beside it, turned into a skate park. Geometry, height map, rails, texture layout.

What is ridden comes from layout_big.py and is not changed here. Around it this puts the window, the things on the window board and the lamps.

Makes, shared by every look:
  game/assets/park_scene.glb    what is drawn: ramps, the three tops, window, scenery, bulbs, the view's screen
  game/assets/park_height.bin   how high the surface is at every 2 mm (the same grid as the grey version)
  game/assets/park.json         rails, spawn, gaps, where the camera may go, where each top lies in the light map and the wear map
  work/park_geo.npz and work/park_charts.json, which park_paint.py and light_bake.py read

run: blender -b --factory-startup --python blender/park_build.py
tools/build_park.sh runs this, the painter and the light bake in order.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atlas  # noqa: E402
import layout_big as L  # noqa: E402
import lib  # noqa: E402
import park_props as props  # noqa: E402
import park_scenery as dressing  # noqa: E402
import park_shapes as kit  # noqa: E402
from park_shapes import CHARTS, GROUPS, P, RAILS, SOLID  # noqa: E402

ATLAS = (4096, 3072)  # ramps
SCENERY = 2048
LIGHT = (3072, 2048)  # the light map; the key's mask has the same layout at a finer grain
WALL_Z = -1.06  # the room's side of the window wall
WIN = {"x": (-1.66, 2.78), "h": (0.19, 1.66), "glass": -1.12, "panes": 6}
BOARD_H = 0.1705  # the window board behind the sill
LAMPS = [  # head and aim: x, height, z. The first hangs over the main lane, the second over the table
    {"head": (0.10, 0.80, 0.02), "aim": (0.06, 0.07, 0.10)},
    {"head": (1.84, 0.66, -0.12), "aim": (1.80, 0.0, -0.14)},
]
OUT = os.environ.get("PARK_OUT", lib.GAME_ASSETS)  # a side folder while the next version is in the making
BACK = -0.84  # the riding ends here, at a lath

lib.reset_scene()
scene = bpy.context.scene

grey = json.load(open(os.path.join(lib.GAME_ASSETS, "grey", "grey.json")))
G = grey["height"]
grey_h = np.fromfile(os.path.join(lib.GAME_ASSETS, "grey", G["file"]), np.uint16).reshape(G["nz"], G["nx"])


def ground(x, z):
    """Height of the plain version at a point, to stand rail posts on."""
    v = int(grey_h[int(round((z - G["z0"]) / G["cell"])), int(round((x - G["x0"]) / G["cell"]))])
    return 0.0 if v == 65535 else v * G["unit"]


# ---------------------------------------------------------------- what is ridden
Y = {k: s[4] for k, s in L.SURFACES.items()}
STYLE = {  # what a ledge is made of, where it is not concrete with steel edges
    "sill_ledge": dict(surface="oak", edge="edge_steel"), "table_curb": dict(surface="kerb", edge=None), "fun_ledge": dict(surface="concrete"),
}
for kind, a in L.PIECES:
    a = dict(a)
    y = Y[a.pop("on")] if "on" in a else 0.0
    prop = a.pop("prop", None)
    if prop:
        getattr(props, prop)(y=y, **({"ground": ground} if prop == "cable" else {}), **a)
    elif kind == "prism":
        with kit.placed(y, a["at"], a["turn"]):
            kit.prism(a["name"], a["profile"], a["width"])
    elif kind == "slab":
        with kit.placed(y, a["at"], 0):
            kit.slab(a["name"], a["low"], a["high"], a["h"])
    elif kind == "rail":
        kit.rail(y=y, ground=ground, posts=2 if a["name"] == "flat_rail" else 4 if a["name"] == "big_handrail" else 3, **a)
    elif kind == "hubba":  # beside the big stairs: its first centimetres lie on the sill
        kit.hubba(y=y, deck=Y["sill"] - y, deck_at=-a["a"][1] - 0.46, **a)
    elif kind == "curb":
        kit.curb(y=y, **a, **STYLE.get(a["name"], {}))
    elif kind == "bridge":
        kit.bridge(**a, start=1.1502 - a["a"][0])
    else:
        getattr(kit, kind)(y=y, **a)

# ---------------------------------------------------------------- height map: the tops are flat by their own numbers, the pieces are measured from above
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
verts, polys = [], []
for ob in SOLID:
    ev = ob.evaluated_get(dg)
    mesh = ev.to_mesh()
    base = len(verts)
    verts.extend(ob.matrix_world @ v.co for v in mesh.vertices)
    polys.extend(tuple(base + i for i in p.vertices) for p in mesh.polygons)
    ev.to_mesh_clear()
bvh = BVHTree.FromPolygons(verts, polys)
CELL, nx, nz, gx0, gz0 = G["cell"], G["nx"], G["nz"], G["x0"], G["z0"]
xs, zs = gx0 + np.arange(nx) * CELL, gz0 + np.arange(nz) * CELL
X, Z = np.meshgrid(xs, zs)
H = np.full((nz, nx), -1.0)
for x0, x1, z0, z1, y in L.SURFACES.values():
    m = (X >= x0) & (X <= x1) & (Z >= z0) & (Z <= z1)
    H[m] = np.maximum(H[m], y)
down = Vector((0, 0, -1))
for iz, ix in zip(*np.nonzero((H >= 0) | (grey_h != 65535))):
    hit = bvh.ray_cast(P(float(xs[ix]), float(zs[iz]), 1.0), down)
    if hit[0] is not None and hit[0].z > max(H[iz, ix], -0.0001):
        H[iz, ix] = hit[0].z  # the bridge and what stands a few millimetres over an edge are only here
hmap = np.where(H < 0, 65535, np.minimum(65534, np.round(H / 0.00001))).astype(np.uint16)


def keep(path, data, same):
    """Gameplay is tuned to these files: leave the old one alone when nothing the board feels has changed, and say so."""
    old = open(path, "rb").read() if os.path.exists(path) else None
    if old is not None and same(old):
        print("KEPT", os.path.basename(path))
        return
    print("CHANGED", os.path.basename(path))
    with open(path, "wb") as f:
        f.write(data)


def same_heights(old):
    if len(old) != hmap.nbytes:
        return False
    step = int(np.abs(np.frombuffer(old, np.uint16).astype(int) - hmap.ravel().astype(int)).max())
    print("HEIGHT largest difference", step, "x 0.01 mm")
    return step <= 1


keep(os.path.join(OUT, "park_height.bin"), hmap.tobytes(), same_heights)

# ---------------------------------------------------------------- what carries it: three tops with their edges, the boards under the sill, legs
TOPS = {  # the drawn top: x0, x1, z0, z1, height, thickness. Sill and table go on behind the riding, up to the lath or the wall
    "desk": (-1.15, 1.15, -0.475, 0.54, Y["desk"], 0.035),
    "sill": (-1.15, 1.15, -0.846, -0.46, Y["sill"], 0.020),
    "table": (1.23, 2.36, WALL_Z + 0.004, 0.54, Y["table"], 0.026),
}
tops = {}
for name, (x0, x1, z0, z1, y, thick) in TOPS.items():
    tops[name] = kit.box(name, (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, y - thick, y, bevel=0.0026, segments=3, solid=False, group=None)

FRONT = -0.4634  # the boards under the edge of the sill stand back a little, so that the edge throws a line of shadow
for name, x0, x1 in (("sill_front_a", -1.15, -0.95), ("sill_front_b", -0.71, 0.29), ("sill_front_c", 0.565, 1.15)):
    kit.box(name, (x0 + x1) / 2, FRONT - 0.006, x1 - x0 - 0.0006, 0.012, Y["desk"], Y["sill"] - 0.0198, bevel=0.0006, solid=False, sides=("front", "left", "right"))
for name, x, part in (("sill_left", -1.1446, "left"), ("sill_right", 1.1446, "right")):
    kit.box(name, x, (-0.846 + FRONT) / 2 - 0.006, 0.010, 0.846 + FRONT - 0.012, -0.06, Y["sill"] - 0.0198, bevel=0.0006, solid=False, sides=(part,))
sw, bx = dressing.swatch, lambda n, x0, x1, z0, z1, h0, h1, b=0.002: kit.box(n, (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, h0, h1, bevel=b, solid=False, group="scenery")
for x in (-1.10, 1.10):
    for z in (-0.78, 0.48):
        sw(bx("leg", x - 0.028, x + 0.028, z - 0.028, z + 0.028, -0.76, 0.036), "desk_leg")
sw(bx("apron_front", -1.08, 1.08, 0.485, 0.503, -0.05, 0.036), "desk_leg")
sw(bx("apron_right", 1.106, 1.124, -0.46, 0.46, -0.05, 0.036), "desk_leg")
sw(bx("apron_left", -1.124, -1.106, -0.46, 0.46, -0.05, 0.036), "desk_leg")
sw(bx("cabinet", 1.246, 2.344, WALL_Z + 0.01, 0.522, -0.72, -0.0255, 0.004), "cabinet")
for x in (1.60, 1.98):
    sw(bx("cabinet_gap", x - 0.0015, x + 0.0015, 0.5215, 0.5225, -0.68, -0.03, 0), "black_plastic")
# the lath that ends the riding, a board on the wall behind the table, and the window board itself
for k, (x0, x1) in enumerate(((-1.15, 1.15),)):
    sw(bx("lath", x0, x1, BACK - 0.012, BACK - 0.0012, Y["sill"], Y["sill"] + 0.0075, 0.0022), "lath")
for x0, x1 in ((1.23, 1.765), (2.275, 2.36)):
    sw(bx("lath_table", x0, x1, BACK - 0.012, BACK - 0.0012, 0.0, 0.0075, 0.0022), "lath")
sw(bx("wainscot", 1.16, 3.45, WALL_Z - 0.001, WALL_Z + 0.004, -0.30, BOARD_H - 0.02, 0.001), "window_paint")
for x0, x1, h0, h1 in ((WIN["x"][0] - 0.06, WIN["x"][0], 0.15, WIN["h"][1] + 0.06), (WIN["x"][1], WIN["x"][1] + 0.06, 0.15, WIN["h"][1] + 0.06), (WIN["x"][0] - 0.06, WIN["x"][1] + 0.06, WIN["h"][1], WIN["h"][1] + 0.06)):
    sw(bx("reveal", x0, x1, -1.20, WALL_Z - 0.0005, h0, h1, 0.0), "window_paint")
BOARD = [(-1.74, -1.151, -1.13, -0.905), (-1.151, 1.151, -1.13, BACK - 0.0062), (1.151, 2.86, -1.13, WALL_Z + 0.075)]
board_obs = [kit.box(f"window_board{k}", (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, BOARD_H - 0.020, BOARD_H, bevel=0.004, segments=3, solid=False, group=None) for k, (x0, x1, z0, z1) in enumerate(BOARD)]
for ob in board_obs:
    dressing.swatch(ob, "window_board")

bulbs = dressing.dress_park(WIN, WALL_Z, LAMPS, BOARD_H)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()


def gather(obs):
    got = []
    for ob in obs:
        g = kit.evaluated(ob, dg)
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        c = np.zeros(len(me.polygons), np.int32)
        if me.attributes.get("cell"):
            me.attributes["cell"].data.foreach_get("value", c)
        g["cell"] = np.repeat(c[g["poly"]], 3)
        ev.to_mesh_clear()
        got.append(g)
    return {k: np.concatenate([g[k] for g in got]) for k in ("pos", "nor", "panel", "art", "chart", "cell")}


def pick(g, mask):
    return {k: v[mask] for k, v in g.items()}


def both(*gs):
    return {k: np.concatenate([g[k] for g in gs]) for k in gs[0]}


ramps, stuff = gather(GROUPS["ramps"]), gather(GROUPS["scenery"])
bulb_mesh, lamp_mesh, glass = gather(GROUPS["bulbs"]), gather(GROUPS["lamp_bulb"]), gather(GROUPS["glass"])
ramps = pick(ramps, ramps["chart"] > 0)

# ---------------------------------------------------------------- ramp atlas: every chart at the same number of pixels per millimetre
used = [i for i in sorted(CHARTS) if (ramps["chart"] == i).any()]
low, size = {}, {}
for i in used:
    uv = ramps["panel"][ramps["chart"] == i]
    low[i] = uv.min(0)
    size[i] = np.maximum(uv.max(0) - uv.min(0), 1e-4)


def share(i):
    """Sides, backs and posts are looked at less than what is ridden."""
    c = CHARTS[i]
    n = c["piece"]
    if n == "sill_front_b":
        return 0.90
    if n.startswith("sill_front"):
        return 0.60
    if n in ("sill_left", "sill_right"):
        return 0.42
    if n.endswith("_back") and n != "quarter_back":  # the board behind a quarter pipe: its face is in the picture, its back hardly
        return 0.66 if c["part"] == "left" else 0.36
    if c["kind"] == "side" or c["part"] in ("rim", "base"):
        return 0.50
    if c["kind"] == "round" and ("post" in n or "metal" in n) or "foot" in n:
        return 0.5
    return 1.0


def fit(px_per_mm):
    sizes = [tuple(int(math.ceil(v * 1000 * px_per_mm * share(i))) + 1 for v in size[i]) for i in used]
    if max(max(s) for s in sizes) > ATLAS[0] - 12:
        return sizes, None
    return sizes, atlas.pack_tight(sizes, *ATLAS, 8)


lo_d, hi_d = 1.0, 6.0
while hi_d - lo_d > 0.02:
    mid = (lo_d + hi_d) / 2
    if fit(mid)[1]:
        lo_d = mid
    else:
        hi_d = mid
sizes, spots = fit(lo_d)
print("ATLAS", f"{lo_d:.2f} px/mm", len(used), "charts")


def place(panel, chart, sizes, spots, inset, width, height, down=0):
    """Panel coordinates in metres to 0..1 in a texture, v down. inset: pixels kept free inside the edge of each chart."""
    out = np.zeros((len(panel), 2))
    for i, (w, h), (x, y, turned) in zip(used, sizes, spots):
        m = chart == i
        st = (panel[m] - low[i]) / size[i]
        u, v = inset + st[:, 0] * (w - 2 * inset), inset + st[:, 1] * (h - 2 * inset)
        out[m] = np.stack([(x + (v if turned else u)) / width, (down + y + (u if turned else v)) / height], 1)
    return out


ramps["uv0"] = place(ramps["panel"], ramps["chart"], sizes, spots, 0.5, *ATLAS)
for i, (w, h), (x, y, turned) in zip(used, sizes, spots):
    CHARTS[i].update(rect=[x, y, h if turned else w, w if turned else h], turned=turned, low=low[i].tolist(), size=size[i].tolist())

# ---------------------------------------------------------------- scenery atlas: prints and plain swatches
names = list(dressing.CELLS)
PRINT_PX = {"cover": 3.4, "poster": 2.6, "deck": 7.0, "sheet": 6.0, "can": 3.2, "radio": 3.2, "photo": 4.0, "cam": 3.0}
cell_px = []
for nm in names:
    s = dressing.CELLS[nm]
    k = PRINT_PX.get(nm.split("_")[0], 4.0)
    cell_px.append((16, 16) if s is None else (max(8, int(s[0] * k)), max(8, int(s[1] * k))))
cell_at = atlas.pack(cell_px, SCENERY, SCENERY, 8, turn=False)
assert cell_at, "scenery prints do not fit"
print("SCENERY prints fill", atlas.used_height(cell_px, cell_at, 8), "of", SCENERY)
cells = {nm: {"rect": [x, y, w, h], "print": dressing.CELLS[nm] is not None} for nm, (w, h), (x, y, _) in zip(names, cell_px, cell_at)}
cell_rects = np.array([cells[nm]["rect"] for nm in names], np.float64)


def print_uv(g):
    r = cell_rects[g["cell"]]
    g["uv0"] = (r[:, :2] + 0.5 + np.clip(g["art"], 0, 1) * (r[:, 2:] - 1)) / SCENERY


# the wall round the window: four sheets
wx0, wx1, wy0, wy1 = -2.36, 3.50, -0.78, 1.96
(ox0, ox1), (oy0, oy1) = WIN["x"], WIN["h"]
quads = [(wx0, ox0, wy0, wy1), (ox1, wx1, wy0, wy1), (ox0, ox1, wy0, oy0), (ox0, ox1, oy1, wy1)]
pos = np.array([[(a, d, WALL_Z), (a, c, WALL_Z), (b, c, WALL_Z), (a, d, WALL_Z), (b, c, WALL_Z), (b, d, WALL_Z)] for a, b, c, d in quads], np.float32).reshape(-1, 3)
wall = {"pos": pos, "nor": np.tile(np.array([0, 0, 1], np.float32), (len(pos), 1)), "art": np.full((len(pos), 2), 0.5), "cell": np.full(len(pos), dressing.cell_id("wall"))}
if "wall" not in cells:  # named after the list was packed
    raise SystemExit("the wall needs a cell: name it in dress_park")

# ---------------------------------------------------------------- light atlas: one map for everything that stands still
board = gather(board_obs)
flats = {n: (t[0], t[1], t[2], t[3]) for n, t in TOPS.items()}
flats["board"] = (BOARD[0][0], BOARD[2][1], -1.13, -0.84)
flat_names = list(flats)
for FLOOR_K in np.arange(0.86, 0.4, -0.02):  # pixels per mm on the tops and on what is ridden; a quarter of the picture is left for the scenery
    l_sizes = [tuple(int(math.ceil(v * 1000 * FLOOR_K * max(0.6, share(i)))) + 3 for v in size[i]) for i in used]
    l_sizes += [tuple(int(round(1000 * FLOOR_K * (0.7 if n == "board" else 1.0) * v)) + 2 for v in (f[1] - f[0], f[3] - f[2])) for n, f in flats.items()] + [(470, 220)]
    l_spots = atlas.pack_tight(l_sizes, LIGHT[0], int(LIGHT[1] * 0.77), 4)
    if l_spots:
        break
else:
    raise SystemExit("ramps do not fit in the light map")
print("LIGHT", f"{FLOOR_K:.2f} px/mm")
y1 = atlas.used_height(l_sizes, l_spots, 4) + 2
print("LIGHT tops and ramps to", y1, "of", LIGHT[1])
ramps["uv1"] = place(ramps["panel"], ramps["chart"], l_sizes, l_spots, 1.0, *LIGHT)
maps = {}  # top -> (a, b, c, d, e, f): u = a x + b z + c, v = d x + e z + f
for n, (w, h), (x, y, t) in zip(flat_names, l_sizes[len(used):], l_spots[len(used):]):
    x0, x1, z0, z1 = flats[n]
    kx, kz = (w - 2) / (x1 - x0), (h - 2) / (z1 - z0)
    if t:
        maps[n] = (0.0, kz / LIGHT[0], (x + 1 - z0 * kz) / LIGHT[0], kx / LIGHT[1], 0.0, (y + 1 - x0 * kx) / LIGHT[1])
    else:
        maps[n] = (kx / LIGHT[0], 0.0, (x + 1 - x0 * kx) / LIGHT[0], 0.0, kz / LIGHT[1], (y + 1 - z0 * kz) / LIGHT[1])
wall_rect = [l_spots[-1][0], l_spots[-1][1], *(l_sizes[-1][::-1] if l_spots[-1][2] else l_sizes[-1])]
wp = np.stack([(wall["pos"][:, 0] - wx0) / (wx1 - wx0), (wy1 - wall["pos"][:, 1]) / (wy1 - wy0)], 1)
wp = wp[:, ::-1] if l_spots[-1][2] else wp
wall["uv1"] = (np.array(wall_rect[:2]) + 1 + wp * (np.array(wall_rect[2:]) - 2)) / np.array(LIGHT)


def flat_light(n, pos):
    a, b, c, d, e, f = maps[n]
    return np.stack([a * pos[:, 0] + b * pos[:, 2] + c, d * pos[:, 0] + e * pos[:, 2] + f], 1)


# tops: what looks up lies in its own rectangle, the edges go in with the scenery
solid = {}
edges = []
for n, ob in [*tops.items(), ("board", None)]:
    g = board if n == "board" else gather([ob])
    tri = g["nor"][:, 1].reshape(-1, 3).mean(1)
    under = np.repeat(tri < -0.7, 3)
    up = np.repeat(tri > 0.35, 3)
    solid[n] = [pick(g, up), pick(g, ~up & ~under)]
    solid[n][0]["uv1"] = flat_light(n, solid[n][0]["pos"])
    edges.append(solid[n][1])

mats = []
mh = Y["desk"] + 0.00035
for x0, x1 in ((-1.128, 0.0006), (0.0012, 1.128)):  # two cutting mats side by side
    z0, z1 = -0.418, 0.516
    mats.append(np.array([(x0, mh, z0), (x0, mh, z1), (x1, mh, z1), (x0, mh, z0), (x1, mh, z1), (x1, mh, z0)], np.float32))
mat_g = {"pos": np.concatenate(mats)}
mat_g["nor"] = np.tile(np.array([0, 1, 0], np.float32), (len(mat_g["pos"]), 1))
mat_g["uv1"] = flat_light("desk", mat_g["pos"])

# scenery and edges: cut into islands by Blender, each scaled to true size and packed into the strip that is left
counts = [len(stuff["pos"])] + [len(g["pos"]) for g in edges]
loose = {k: np.concatenate([stuff[k]] + [g[k] for g in edges]) for k in ("pos", "nor")}
first, index = atlas.weld([np.round(loose["pos"] * 1e6), np.round(loose["nor"] * 100)])
game = loose["pos"][first]
me = bpy.data.meshes.new("stuff")
me.from_pydata(np.stack([game[:, 0], -game[:, 2], game[:, 1]], 1).tolist(), [], index.reshape(-1, 3).tolist())
tmp = bpy.data.objects.new("stuff", me)
scene.collection.objects.link(tmp)
assert len(me.polygons) == len(index) // 3
me.uv_layers.new(name="light")
lib.activate(tmp)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(58), island_margin=0.0, area_weight=0.0, scale_to_bounds=False)
bpy.ops.object.mode_set(mode="OBJECT")
luv = np.empty(len(index) * 2, np.float32)
me.uv_layers["light"].uv.foreach_get("vector", luv)
luv = luv.reshape(-1, 2).astype(np.float64)
bpy.data.objects.remove(tmp)

key, inv = np.unique(np.concatenate([index[:, None].astype(np.int64), np.round(luv * 1e5).astype(np.int64)], 1), axis=0, return_inverse=True)
inv = inv.reshape(-1, 3)
parent = np.arange(len(key))


def root(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a


for a, b, c in inv:
    ra = root(a)
    parent[root(b)] = ra
    parent[root(c)] = ra
_, isl = np.unique(np.array([root(a) for a in inv[:, 0]]), return_inverse=True)
n_isl = int(isl.max()) + 1
tri_pos, tri_uv = loose["pos"].reshape(-1, 3, 3).astype(np.float64), luv.reshape(-1, 3, 2)
area3 = np.linalg.norm(np.cross(tri_pos[:, 1] - tri_pos[:, 0], tri_pos[:, 2] - tri_pos[:, 0]), axis=1)
d1, d2 = tri_uv[:, 1] - tri_uv[:, 0], tri_uv[:, 2] - tri_uv[:, 0]
area2 = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0])
mm = np.sqrt(np.bincount(isl, area3) / np.maximum(np.bincount(isl, area2), 1e-12)) * 1000  # millimetres per uv unit
box0, box1 = np.full((n_isl, 2), 9e9), np.full((n_isl, 2), -9e9)
for c in range(3):
    np.minimum.at(box0, isl, tri_uv[:, c])
    np.maximum.at(box1, isl, tri_uv[:, c])
ext = np.minimum((box1 - box0) * mm[:, None], 900)
# what is far above or below the picture needs little
y_mid = np.bincount(np.repeat(isl, 3), loose["pos"][:, 1], n_isl) / np.maximum(1, np.bincount(np.repeat(isl, 3), minlength=n_isl))
ext = ext * np.where((y_mid > 0.62) | (y_mid < -0.12), 0.35, 1.0)[:, None]
strip_h = LIGHT[1] - y1 - 2
lo_s, hi_s, best = 0.02, 1.2, None
while hi_s - lo_s > 0.01:
    k = (lo_s + hi_s) / 2
    sz = [(int(math.ceil(e[0] * k)) + 2, int(math.ceil(e[1] * k)) + 2) for e in ext]
    got = atlas.pack(sz, LIGHT[0], strip_h, 2)
    if got:
        best, lo_s = (sz, got), k
    else:
        hi_s = k
assert best, "scenery does not fit in the light map"
print("LIGHT scenery", n_isl, "islands at", f"{lo_s:.2f} px/mm")
sz, got = np.array(best[0], float), best[1]
at = np.array([(x, y) for x, y, _ in got], float)[isl]
turn = np.array([t for _, _, t in got])[isl]
rel = (tri_uv - box0[isl][:, None]) / np.maximum(1e-9, (box1 - box0)[isl][:, None])
px = 1.0 + rel * (sz[isl][:, None] - 2)
px = np.where(turn[:, None, None], px[:, :, ::-1], px)
uv_all = ((at[:, None] + px + np.array([0, y1])) / np.array(LIGHT)).reshape(-1, 2)
parts = np.split(uv_all, np.cumsum(counts)[:-1])
stuff["uv1"] = parts[0]
for g, uv in zip(edges, parts[1:]):
    g["uv1"] = uv
for g in (stuff, wall, bulb_mesh, lamp_mesh, *solid["board"]):
    print_uv(g)
wall["uv1"] = wall["uv1"]
keys = ("pos", "nor", "uv0", "uv1")
slim = lambda g: {k: g[k] for k in keys}  # noqa: E731
for n in TOPS:
    for g in solid[n]:
        g["uv0"] = np.zeros((len(g["pos"]), 2))
mat_g["uv0"] = np.zeros((len(mat_g["pos"]), 2))
for g in (bulb_mesh, lamp_mesh):
    g["uv1"] = np.zeros((len(g["pos"]), 2))
glass["uv0"] = np.stack([glass["pos"][:, 0], -glass["pos"][:, 1]], 1) * 0.1 + 0.5  # tenths of a metre, the shader scales it back
glass["uv1"] = np.zeros((len(glass["pos"]), 2))

# the screen the view is shown on: part of a tall cylinder far outside, centred on the park
VIEW = {"mid": (0.55, 0.2, -0.1), "r": 16.0, "az": (-82, 82), "el": (-24, 40)}  # degrees from straight out of the window (-z), and up
na, ne = 48, 10
az, el = np.radians(np.linspace(*VIEW["az"], na + 1)), np.radians(np.linspace(*VIEW["el"], ne + 1))
grid = np.array([[(VIEW["mid"][0] + VIEW["r"] * math.sin(a), VIEW["mid"][1] + VIEW["r"] * math.tan(e), VIEW["mid"][2] - VIEW["r"] * math.cos(a)) for a in az] for e in el], np.float32)
t0, t1 = math.tan(el[0]), math.tan(el[-1])
guv = np.array([[((a - az[0]) / (az[-1] - az[0]), (t1 - math.tan(e)) / (t1 - t0)) for a in az] for e in el])
tri = [((j, i), (j, i + 1), (j + 1, i + 1), (j, i), (j + 1, i + 1), (j + 1, i)) for j in range(ne) for i in range(na)]
ij = np.array(tri).reshape(-1, 2)
view = {"pos": grid[ij[:, 0], ij[:, 1]], "uv0": guv[ij[:, 0], ij[:, 1]], "uv1": np.zeros((len(ij), 2))}
view["nor"] = np.tile(np.array([0, 0, 1], np.float32), (len(ij), 1))

# ---------------------------------------------------------------- write it all down
meshes = {"ramps": ramps, **{n: both(*[slim(g) for g in solid[n]]) for n in TOPS}, "mat": mat_g, "scenery": both(slim(stuff), slim(wall), *[slim(g) for g in solid["board"]]), "bulbs": bulb_mesh, "lamp_bulb": lamp_mesh, "glass": glass, "view": view}
tris = atlas.write_glb(os.path.join(OUT, "park_scene.glb"), meshes)
np.savez(os.path.join(lib.WORK, "park_geo.npz"), **{f"{n}_{k}": g[k] for n, g in meshes.items() for k in (*keys, *(("panel", "chart") if n == "ramps" else ()))})

# wear: one picture from above, the desk and sill on the left and the table beside them, the gap left out
wk = 4096 / 1000 / (2.30 + 0.006 + 1.13)  # px per mm
WEAR = {"w": 4096, "h": int(round(1380 * wk)), "k": wk, "gap": 1.153, "shift": 0.074}  # past x = gap everything moves left by shift
info = {
    "height": {**G, "file": "park_height.bin"}, "rails": RAILS, "spawn": L.SPAWN, "gaps": L.GAPS, "camBox": grey["camBox"],
    "surfaces": {k: list(v) for k, v in L.SURFACES.items()},
    "light": {n: [round(v, 8) for v in m] for n, m in maps.items()}, "wear": {"x0": -1.15, "z0": -0.84, "perM": [wk * 1000 / 4096, wk * 1000 / WEAR["h"]], "gap": WEAR["gap"], "shift": WEAR["shift"]},
    "ramps": [ATLAS[0] / lo_d / 1000, ATLAS[1] / lo_d / 1000], "lamps": [{"pos": l["head"], "aim": l["aim"]} for l in LAMPS], "window": WIN, "hop": [1.19, 0.10],
}
with open(os.path.join(OUT, "park.json"), "w") as f:
    json.dump(info, f, indent=1)
json.dump({
    "atlas": ATLAS, "density": lo_d, "charts": {i: CHARTS[i] for i in used}, "scenery": SCENERY, "cells": cells, "light": LIGHT,
    "flats": flats, "light_maps": maps, "wall_rect": wall_rect, "pieces": [[k, {kk: vv for kk, vv in a.items()}] for k, a in L.PIECES], "rails": RAILS, "surfaces": L.SURFACES,
    "tops": TOPS, "spawn": L.SPAWN, "wall_z": WALL_Z, "window": WIN, "board_h": BOARD_H, "lamps": LAMPS, "bulbs": bulbs, "height": info["height"], "wear": WEAR, "view": VIEW, "back": BACK, "hop": 1.19,
}, open(os.path.join(lib.WORK, "park_charts.json"), "w"))
print("PARK_GLB", os.path.getsize(os.path.join(OUT, "park_scene.glb")), "bytes", tris, "triangles", len(used), "charts", len(bulbs), "bulbs")
