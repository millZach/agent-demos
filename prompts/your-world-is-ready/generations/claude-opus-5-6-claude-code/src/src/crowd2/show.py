"""Photo stand for the clothes: light of the real square (cache/crowd2/square.exr), camera of the film (4 m high, 28 mm), wet ground.
    ./W -m 2 -t 4 src/crowd2/show.py <out> <mode> <what:yaw[:rest]> ...
mode  small = 340 px body height as in the film;  big = three times as many pixels;  close = five times, upper half;  feet = five times, lower part
what  form_n01 = the bare form;  n01 = cache/crowd2/clothes/n01.npz (all pieces, posed as they settled);  yaw 0 looks away from the camera, 180 at it"""
import math
import os
import sys

sys.path.insert(0, "/root/worlds/src")
from woman import env  # noqa: F401  (scipy, numba)
import bpy
import numpy as np

from common import look
from crowd2 import cast2, form
from people import stuff

C = "/root/worlds/cache/crowd2"


def world(sc, k=1.0):
    w = bpy.data.worlds.new("W")
    sc.world = w
    w.use_nodes = True
    n = w.node_tree.nodes
    e = n.new("ShaderNodeTexEnvironment")
    e.image = bpy.data.images.load(C + "/square.exr")
    b = n["Background"]
    w.node_tree.links.new(e.outputs[0], b.inputs[0])
    b.inputs[1].default_value = k
    try:
        w.cycles.sampling_method, w.cycles.sample_map_resolution = "MANUAL", 2048
    except AttributeError:
        pass


def ground(sc):
    m = bpy.data.materials.new("ground")
    m.use_nodes = True
    t = m.node_tree
    p = t.nodes["Principled BSDF"]
    x = t.nodes.new("ShaderNodeTexCoord")
    a, b, c = [t.nodes.new("ShaderNodeTexNoise") for _ in range(3)]
    for q, s, d in ((a, .9, 4), (b, 240, 3), (c, 14, 5)):
        t.links.new(x.outputs["Object"], q.inputs["Vector"])
        q.inputs["Scale"].default_value, q.inputs["Detail"].default_value = s, d
    r = t.nodes.new("ShaderNodeMapRange")
    r.inputs["From Min"].default_value, r.inputs["From Max"].default_value, r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = .42, .58, .06, .42
    t.links.new(a.outputs[0], r.inputs["Value"])
    t.links.new(r.outputs[0], p.inputs["Roughness"])
    p.inputs["Base Color"].default_value = (.035, .035, .037, 1)
    u = t.nodes.new("ShaderNodeBump")
    u.inputs["Distance"].default_value, u.inputs["Strength"].default_value = .0012, .5
    t.links.new(b.outputs[0], u.inputs["Height"])
    t.links.new(u.outputs[0], p.inputs["Normal"])
    bpy.ops.mesh.primitive_plane_add(size=60)
    o = bpy.context.object
    o.data.materials.append(m)


def clay():
    m = bpy.data.materials.new("clay")
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value = (.36, .34, .32, 1), .75
    return m


def add(sc, name, V, Q, mat, col=None, rest=None, uv=None, loc=(0, 0, 0), yaw=0.0):
    V = np.asarray(V, "f4")
    n = len(V)
    col = np.full((n, 4), .4, "f4") if col is None else np.asarray(col, "f4")
    if col.shape[1] == 3:
        col = np.c_[col, np.ones(n, "f4")]
    uv = np.zeros((n, 2), "f4") if uv is None else uv
    me = stuff.mesh(name, V, Q, [mat], np.zeros(len(Q), int), dict(col=("FLOAT_COLOR", col), rest=("FLOAT_VECTOR", V if rest is None else rest), uv2=("FLOAT_VECTOR", np.c_[uv, np.zeros(n)])))
    o = bpy.data.objects.new(name, me)
    o.location, o.rotation_euler = loc, (0, 0, math.radians(yaw))
    sc.collection.objects.link(o)
    return o


def pieces(i):
    with np.load(f"{C}/clothes/{i}.npz", allow_pickle=False) as d:
        n = int(d["n"])
        out = []
        for k in range(n):
            out.append({q.split("/", 1)[1]: d[q] for q in d.files if q.startswith(f"{k}/")})
    return out


def camera(sc, mode, n, H=1.8, at=None):
    """row of n people round the origin; size of the picture follows"""
    cam = look.camera(sc, "city", 0.0)
    cam.animation_data_clear()
    cam.data.animation_data_clear()
    f, S = 28 / 36 * 2560, dict(small=1, big=3, close=5, feet=5)[mode]
    dist = H * f / 340
    h = 3.95
    dy = math.sqrt(dist ** 2 - (h - H / 2) ** 2)
    W, top, bot = .95 * n, 2.0, -.12
    if mode == "close":
        W, top, bot = .74 * n, 1.62 * H / 1.8, .78
    if mode == "feet":
        W, top, bot = .74 * n, 1.02, -.08
    mid = (top + bot) / 2
    look.aim(cam, (0, -dy, h), (0, 0, mid))
    px = lambda m: int(round(m * f / dist * S / 2) * 2)
    size = (px(W), px((top - bot) * math.cos(math.atan2(h - mid, dy)) + .1))
    d = cam.data
    d.sensor_width, d.lens = 36, size[0] and f * S * 36 / size[0]
    d.dof.use_dof = False
    d.clip_start = .1
    return size


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    out, modes, who = a[0], a[1].split(","), a[2:]
    sc = look.fresh()
    world(sc, 2.0)
    ground(sc)
    from crowd2 import clothes, hair2, hands, heads
    mats = {}
    MM = {}
    for q in (heads, hair2, hands, clothes):
        MM.update(getattr(q, "MATS", {}))
    for q in ("jackets", "shoes", "hats"):
        try:
            MM.update(getattr(__import__("crowd2." + q, fromlist=["x"]), "MATS", {}))
        except ModuleNotFoundError:
            pass

    def mat(k):
        if k not in mats:
            mats[k] = clay() if k == "clay" else MM[k]() if k in MM else stuff.mat(k)
        return mats[k]
    n = len(who)
    for j, w in enumerate(who):
        w, _, r = w.partition(":")
        yaw, _, r = r.partition(":")
        loc = ((j - (n - 1) / 2) * (.74 if modes[0] in ("close", "feet") else .95), 0, 0)
        if w.startswith("form_"):
            d = np.load(f"{C}/{w}.npz")
            V = d["V"] if r else form.pose(form.stand(cast2.CAST[w[5:]]), d["V"], d["W"])
            add(sc, w, V, d["Q"], mat("clay"), loc=loc, yaw=float(yaw or 0))
            continue
        p = dict(cast2.CAST[w[:3]])
        if w.endswith("w"):
            p.update(p["want"])
        M = form.stand(p)
        L = list(clothes.dress(p)) if "-" not in w and not w.endswith("w") else pieces(w)
        if w.endswith("w"):
            import importlib
            for m_, f_ in (("shoes", "pair"), ("hats", "piece")):
                try:
                    L += list(getattr(importlib.import_module("crowd2." + m_), f_)(p)) if m_ == "shoes" or p.get("hat") else []
                except Exception as e:
                    print("no", m_, type(e).__name__, e, flush=True)
        try:
            f = lambda x: [x] if isinstance(x, dict) else list(x or [])
            L += f(heads.head_mesh(p)) + f(hair2.mass(p, p.get("hat")))
            for s, k in ((-1, p["hands"][0]), (1, p["hands"][1])):
                L += [] if k == "pocket" else f(hands.hand_mesh(p, s, k, p.get("glove")))
        except Exception as e:
            print("no head or hands:", type(e).__name__, e, flush=True)
        for q in L:
            if not bool(q.get("show", True)):
                continue
            V = q["V"] if r else form.pose(M, np.asarray(q["V"], float), np.asarray(q["W"], float))
            Q, c = np.asarray(q["Q"], int), np.asarray(q["col"], float)
            Q = Q if Q.shape[1] == 4 else np.concatenate([Q, Q[:, 2:]], 1)
            c = np.broadcast_to(c, (len(V), c.shape[-1]))
            add(sc, w + str(q.get("name", "")), V, Q, mat(str(q["mat"])), c, q["V"], q.get("uv"), loc, float(yaw or 0))
    for m in modes:
        size = camera(sc, m, n)
        look.shoot(sc, f"/root/worlds/out/crowd2/{out}_{m}", size, 160 if m == "small" else 96, .01)
