"""One box of the endless wall, for everybody who builds a neighbour's room.

A room is a file src/<helper>/room_<name>.py with

    def build(t, q="draft", seed=0):      -> bpy.types.Collection, NOT linked into the scene, with the room, its creature, its laptop and its own lamps

Units metres, up +Z. The origin is the middle of the opening: front plane y = 0, everything lies at y > 0, the opening is W wide and H high.
The wall puts it at grid place (i, j) with common.box.put(). Look at your room alone, just as the film sees it, only larger:

    ./W -m 4 -t 4 src/common/box.py wallb heron 19.9 at=1,0 1280 64            helper, room, second, grid place, width of the room in picture points, samples
    more words: mirror   seed=3   front (straight on, fills the frame)   four (the room four times with seeds 0 to 3)   name=x   exr   clay
Pictures go to out/<helper>/<room>_....jpg"""
import importlib
import math
import os
import sys
import time

W, H = 4.242, 2.386                    # opening
PX, PZ = 4.292, 2.436                  # from box to box, copper .05 between
FRONT = -2.6                           # y of the front plane in the world of the reef and of the film's camera


def place(i, j):
    return (i * PX, FRONT, j * PZ)


def put(sc, coll, i, j, mirror=False):
    import bpy
    e = bpy.data.objects.new(f"BOX_{i}_{j}", None)
    e.instance_type, e.instance_collection = "COLLECTION", coll
    e.location = place(i, j)
    e.scale = (-1 if mirror else 1, 1, 1)
    sc.collection.objects.link(e)
    return e


def copper(sc, i, j):
    """a plain frame, only for looking at single rooms; the real one is made by the helper `wall`"""
    import bpy
    x, y, z = place(i, j)
    d, b = 3.6, PX - W
    m = bpy.data.materials.get("BOXCOPPER") or bpy.data.materials.new("BOXCOPPER")
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value, p["Metallic"].default_value, p["Roughness"].default_value = (.70, .33, .17, 1), 1, .38
    V, F = [], []
    for cx, cz, w, h in ((x - PX / 2, z, b, PZ + b), (x + PX / 2, z, b, PZ + b), (x, z - PZ / 2, PX + b, b), (x, z + PZ / 2, PX + b, b)):
        n = len(V)
        V += [(cx + sx * w / 2, yy, cz + sz * h / 2) for yy in (y, y + d) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        F += [[n + k for k in f] for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0))]
    me = bpy.data.meshes.new("BOXCOPPER")
    me.from_pydata(V, [], F)
    me.materials.append(m)
    sc.collection.objects.link(bpy.data.objects.new("BOXCOPPER", me))


def main():
    import bpy
    from common import film, look
    a = sys.argv[sys.argv.index("--") + 1:]
    who, room, t = a[0], a[1], float(a[2])
    opt, num = {}, []
    for w in a[3:]:
        if "=" in w:
            opt.update([w.split("=", 1)])
        elif w.isdigit():
            num.append(int(w))
        else:
            opt[w] = True
    wide, samples = (num + [1280, 64][len(num):])[:2]
    i, j = (int(x) for x in opt.get("at", "1,0").split(","))
    q = opt.get("q", "draft")
    t0 = time.time()
    sc = look.fresh()
    mod = importlib.import_module(f"{who}.room_{room}")
    seeds = (0, 1, 2, 3) if "four" in opt else (int(opt.get("seed", 0)),)
    cells = [(i + k % 2, j - k // 2, s) for k, s in enumerate(seeds)]
    for x, z, s in cells:
        put(sc, mod.build(t, q, s), x, z, "mirror" in opt or ("four" in opt and s % 2 == 1))
        copper(sc, x, z)
    ob = look.camera(sc, "wall", t)
    if "front" in opt:
        look.aim(ob, (i * PX, FRONT - 3.3, j * PZ), (i * PX, 0, j * PZ))
        d = 3.3
        xs = (i * PX,)
    else:
        d = -ob.matrix_world.translation.y + FRONT
    # the piece of the film's picture in which the room lies, drawn so large that the room is `wide` points across
    full = d * 2 * film.HALF
    size = int(wide * full / W)
    size = (size, size * 9 // 16)
    cx, cz = (0, 0) if "front" not in opt else (i * PX, j * PZ)
    x0, x1 = min(c[0] for c in cells) * PX - PX / 2 - .04, max(c[0] for c in cells) * PX + PX / 2 + .04
    z0, z1 = min(c[1] for c in cells) * PZ - PZ / 2 - .04, max(c[1] for c in cells) * PZ + PZ / 2 + .04
    crop = [max(0, min(1, v)) for v in ((x0 - cx) / full + .5, (x1 - cx) / full + .5, (z0 - cz) / (full * 9 / 16) + .5, (z1 - cz) / (full * 9 / 16) + .5)]
    if "clay" in opt:
        m = bpy.data.materials.new("CLAY")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.5, .5, .5, 1)
        sc.view_layers[0].material_override = m
    print(f"BUILT {room} in {time.time() - t0:.0f} s, room is {2560 * W / full:.0f} points wide in the 2560 film at {t} s", flush=True)
    if crop[1] <= crop[0] or crop[3] <= crop[2]:
        sys.exit("this grid place is not in the picture at that second")
    label = opt.get("name") or f"{room}_t{t:05.2f}_{i}_{j}" + ("_front" if "front" in opt else "") + ("_four" if "four" in opt else "")
    look.shoot(sc, f"/root/worlds/out/{who}/{label}", size, samples, .02 if q == "draft" else .008, "exr" in opt, False, crop, True, 94)


if __name__ == "__main__":
    main()
