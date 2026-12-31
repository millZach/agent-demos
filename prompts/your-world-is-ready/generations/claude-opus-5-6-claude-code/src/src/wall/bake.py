"""Small linear pictures of every room, from nine directions, lids open and lids shut: for the brightness of the rooms, for the light on the copper and for the wall from 21.3 s on.
    ./W -m 3 -t 3 src/wall/bake.py [a] [film] [seeds=0,1,2] [rooms=heron,...] [views=9|1] [only=missing] [since=21:19] [group=7] [part=0/2]
One group of rooms per start; start it again with the same since= until it says LEFT 0 (bake.sh does that).
cache/wall/cards/<room>_<seed>_<a|m2130...>.npz: P [views, 218, 384, 4] (colour, metres behind the front plane; first row = top) one cell of the wall from middle of copper to middle of copper, T [views, 2] direction (tangents). a = 19.9 s (brightness), film = one card for each second in MOMENTS.
A room is built once and moved from moment to moment (life.py, wallb/move.py)
cache/wall/means.json {room_seed: mean colour of the picture straight on}"""
import importlib
import json
import os
import sys
import time
import traceback

import bpy
import numpy as np

from common import box, film, look
from common.card import card
from wall import frame, life, scene

OUT = "/root/worlds/cache/wall/cards"
SIZE = (384, 218)
VIEWS = [(a, b) for b in (0, -.26, .26) for a in (0, -.44, .44)]
D = 60.0
MOMENTS = (21.3, 21.5, 21.7, 21.9, 22.3)                             # seconds of the cards for far.py; in between two cards are mixed
name = lambda t: f"m{round(t * 100)}"


def prepare(sc, deep):
    """deep: a second quick picture of everything in which every surface shines as strongly as it is deep. Switch only once per scene, it is built anew"""
    s, cy, vl = sc.render.image_settings, sc.cycles, sc.view_layers[0]
    if hasattr(s, "media_type"):
        s.media_type = "IMAGE"
    s.file_format, s.color_depth, s.color_mode, s.exr_codec = "OPEN_EXR", "32", "RGB", "ZIP"
    if deep:
        from wall.bl import material
        m, n = material("DEPTH")
        n.out(n.node("ShaderNodeEmission", {0: (1, 1, 1), 1: n.math("ADD", n.sep(n.node("ShaderNodeNewGeometry").outputs["Position"])[1], .5 - box.FRONT)}))
        m.cycles.emission_sampling = "NONE"
        vl.material_override = m
        for ob in bpy.data.objects:                                 # halos and boxes full of mist are air
            if ob.type == "MESH" and (not (ob.visible_shadow or ob.visible_diffuse) or any(air(k.material) for k in ob.material_slots)):
                ob.hide_render = True
        cy.samples, cy.use_denoising = 6, False


def air(m):
    """does this material fill its body with mist and has no surface?"""
    o = next((n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"), None) if m and m.node_tree else None
    return bool(o and o.inputs["Volume"].is_linked and not o.inputs["Surface"].is_linked)


def draw(sc, tmp):
    import OpenImageIO as oiio
    sc.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    f = oiio.ImageInput.open(tmp)
    a = f.read_image("float")[..., :3]
    f.close()
    os.remove(tmp)
    return a


def lut():
    """the look of the film (AgX as in common/look) as a table, for programs without Blender: cache/wall/look_lut.npz, T [64, 64, 64, 3] over log2 of r, g, b from -12.5 to 5.5"""
    f = "/root/worlds/cache/wall/look_lut.npz"
    if os.path.exists(f):
        return
    import OpenImageIO as oiio
    sc = look.fresh()
    n = 64
    v = 2.0 ** np.linspace(-12.5, 5.5, n)
    r, g, b = np.meshgrid(v, v, v, indexing="ij")
    a = np.stack([r, g, b, np.ones_like(r)], -1).reshape(512, 512, 4).astype(np.float32)
    im = bpy.data.images.new("LUT", 512, 512, float_buffer=True)
    im.colorspace_settings.name = "Linear Rec.709"
    im.pixels.foreach_set(a.ravel())
    s = sc.render.image_settings
    s.file_format, s.color_depth, s.color_mode = "PNG", "16", "RGB"
    im.save_render("/root/worlds/cache/wall/lut.png", scene=sc)
    g = oiio.ImageInput.open("/root/worlds/cache/wall/lut.png")
    T = g.read_image("float")[::-1, :, :3].reshape(n, n, n, 3)                # Blender's first row is the lowest one
    g.close()
    np.savez(f, T=T.astype(np.float32), lo=-12.5, hi=5.5)
    print("LUT", T[0, 0, 0], T[-1, -1, -1], "grey .18:", T[36, 36, 36], flush=True)


def group(items, views, tag, moments):
    """several rooms in one scene, three places apart, so that they share one turn at the card. items: (who, room, seed); moments: {name of the card: second}"""
    t0 = time.time()
    sc = look.fresh()
    cells, wet, soot, glow, good, used, colls = [], {}, {}, {}, [], {}, []
    for k, (who, room, seed) in enumerate(items):
        c = (3 * (k % 3) - 3, 3 * (k // 3) - 3)
        try:
            coll = importlib.import_module(f"{who}.room_{room}").build(19.9, "draft", seed)
            scene.tidy(coll, room, seed == 0)                        # first: life starts from the pressed form
            life.dress(coll, who, room, seed)
        except Exception:
            print(f"ROOM {who}/{room} seed {seed} failed:")
            traceback.print_exc(limit=-2)
            continue
        used[(room, seed)] = scene.factor(room, seed)
        scene.gain(coll, used[(room, seed)])
        box.put(sc, coll, *c)
        colls.append(coll)
        cells.append(c)
        good.append((c, room, seed))
        wet[c], soot[c], glow[c] = scene.WET.get(room, .1), scene.SOOT.get(room, .1), scene.mean(room, seed)
    if not good:
        return
    frame.grid(sc, cells, wet, soot, numbers=False, glow=glow)
    scene.front(sc, 21.4)
    cam = bpy.data.objects.new("CAM", bpy.data.cameras.new("CAM"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.sensor_width, cam.data.lens, cam.data.clip_end, cam.data.clip_start = 36, 36 * D / box.PX, 500, 1
    r, cy = sc.render, sc.cycles
    r.resolution_x, r.resolution_y = SIZE
    r.use_persistent_data = True
    cy.samples, cy.adaptive_threshold = 48, .03
    t1, P = time.time(), {(room, seed, st): [] for _, room, seed in good for st in moments}
    held, turns, drawn = None, 0, 0.0

    def hold():
        """the small place at the card may be kept for 118 s at most: give it back after 95 and wait in line again"""
        nonlocal held, turns, drawn
        if held and time.time() - held[1] > 95:
            let_go()
        if not held:
            c_ = card(small=True)
            c_.__enter__()
            held, turns = (c_, time.time()), turns + 1

    def let_go():
        nonlocal held, drawn
        if held:
            drawn += time.time() - held[1]
            held[0].__exit__(None, None, None)
            held = None

    try:
        for deep in (False, True):
            prepare(sc, deep)
            for st, t in moments.items():
                for coll in colls:
                    life.move(coll, t)
                for c, *key in good:
                    x, _, z = box.place(*c)
                    for k, (a, b) in enumerate(views):              # the camera slides sideways, the shift of its lens keeps the opening in the frame
                        look.aim(cam, (x + a * D, box.FRONT - D, z + b * D), (x + a * D, 0, z + b * D))
                        cam.data.shift_x, cam.data.shift_y = -a * D / box.PX, -b * D / box.PX
                        hold()
                        p = draw(sc, f"/root/worlds/cache/wall/tmp_{os.getpid()}.exr")
                        q = P[(*key, st)]
                        if deep:
                            q[k] = np.concatenate([q[k], np.clip(p[..., :1] - .5, -.3, 9)], -1)
                        else:
                            q.append(p)
        let_go()
        print(f"GROUP {tag}: built {t1 - t0:.0f} s, drew {drawn:.0f} s in {turns} turns, waited {time.time() - t1 - drawn:.0f} s", flush=True)
        for (room, seed, st), a in P.items():
            a, f = np.array(a, np.float16), used[(room, seed)]
            np.savez(f"{OUT}/{room}_{seed}_{st}.npz", P=a, T=np.array(views), f=f)
            m = a[0][..., :3].astype(float).reshape(-1, 3).mean(0)
            if st == "a":
                scene.remember(room, seed, m / max(f, 1e-6))
            print(f"CARD {room}_{seed}_{st} mean {m.round(3)} factor used {f:.2f}, next {scene.factor(room, seed):.2f}", flush=True)
    finally:
        let_go()


def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    o = dict(w.split("=", 1) for w in a if "=" in w)
    moments = ({"a": 19.9} if "a" in a else {}) | ({name(t): t for t in MOMENTS} if "film" in a else {}) or {"a": 19.9}
    os.makedirs(OUT, exist_ok=True)
    lut()
    rooms = [(v[0], v[1]) for v in scene.HOME.values() if scene.exists(v[0], v[1]) and ("rooms" not in o or v[1] in o["rooms"].split(","))]
    age = lambda n, s: min((os.path.getmtime(k) if os.path.exists(k) else 0) for k in (f"{OUT}/{n}_{s}_{st}.npz" for st in moments))
    t_ = 1
    if "since" in o:                                                # since=21:19 : only rooms with a card older than that time of today
        h, mi = (int(v) for v in o["since"].split(":"))
        n_ = time.localtime()
        t_ = time.mktime((n_.tm_year, n_.tm_mon, n_.tm_mday, h, mi, 0, 0, 0, -1))
    todo = [(w, n, int(s)) for s in o.get("seeds", "0,1,2").split(",") for w, n in rooms if ("since" not in o and o.get("only") != "missing") or age(n, s) < t_]
    N = int(o.get("group", 7))
    parts = [todo[k:k + N] for k in range(0, len(todo), N)]
    if "part" in o:                                                 # part=0/2: every second group, for two jobs side by side
        p, q = (int(v) for v in o["part"].split("/"))
        parts = parts[p::q]
    if parts:                                                       # one group per start: freeing what Cycles kept for a scene crashes Blender now and then (exit -11), so the process ends without freeing
        try:
            group(parts[0], VIEWS[:int(o.get("views", 9))], f"1 of {len(parts)}", moments)
        except Exception:
            traceback.print_exc(limit=-3)
    print("LEFT", max(len(parts) - 1, 0), flush=True)
    sys.stdout.flush()
    os._exit(0)


main()
