"""Photo stand for heads, hair and hands in the light of the square (cache/crowd2/square.exr if it is there, else three signs and a dark sky), camera of the film (4 m high, 28 mm).
    ./W -m 2 -t 3 src/crowd2/headshow.py <out> <mode,mode> <who:yaw:nod:turn[:face]> ... [clay] [nohair] [spp=64]
who  n01.. = person of cast2.py, or a head m01.. ; yaw 0 looks away from the camera, 180 at it; nod down +, turn right +
mode  film = size of the picture in the film (340 px for a standing person); x3 = the same at three times the pixels; big = eight times, head only"""
import math, os, sys
sys.path.insert(0, "/root/worlds/src")
import numpy as np
try: import bpy; from common import look; from crowd2 import show
except ImportError: bpy = None                                                    # plain Python: only pack
from crowd2 import heads
from people import body
from people.mocap import J, JN
C = "/root/worlds/cache/crowd2"


def person(w):
    try:
        from crowd2 import cast2
        if w in cast2.CAST: q = dict(cast2.CAST[w]); q.update(q.get("want", {}) if "want" in sys.argv else {}); return q
        for p in cast2.CAST.values():
            if p.get("head") == w: return dict(p)
    except Exception as e: print("cast2:", e)
    m = heads.measures(w); return body.person(H={"k01": 1.10, "k02": 1.38}.get(w, 1.77 if m["sex"] < .5 else 1.68), sex=m["sex"], w=0., age=m["age"], head=w, face="calm", gaze=(0, 1, 0), hairc=(.03, .017, .010), beard=m["stubble"], hair="short parting" if m["sex"] < .3 else "long wavy")


def rot(nod, turn):
    a, b = math.radians(-nod), math.radians(-turn); X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); Z = np.array([[math.cos(b), -math.sin(b), 0], [math.sin(b), math.cos(b), 0], [0, 0, 1]]); return Z @ X


def bones(p, nod, turn):
    """head turned and nodded: half in the head joint, the rest in the two neck joints -> matrices per bone (R, t)"""
    S = body.skeleton(p); M = [(np.eye(3), np.zeros(3)) for _ in JN]; R, t = np.eye(3), np.zeros(3)
    for n, s in (("Neck", .2), ("Neck1", .28), ("Head", .52)):
        q = rot(nod * s, turn * s); c = S[J[n]]; t = R @ (c - q @ c) + t; R = R @ q; M[J[n]] = (R, t)
    return M


def pose(M, V, W): return sum(W[:, j, None] * (V @ M[j][0].T + M[j][1]) for j in range(len(JN)) if W[:, j].any())


def fallback(sc):
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True; b = w.node_tree.nodes["Background"]; b.inputs[0].default_value = (.055, .085, .16, 1); b.inputs[1].default_value = .8
    for loc, size, en, rgb in (((5, -7, 5), 3, 420, (1, .62, .32)), ((-7, -2, 6), 3, 380, (.92, .95, 1)), ((2, 8, 7), 4, 500, (1, .85, .70))):
        l = bpy.data.lights.new("L", "AREA"); l.energy, l.size, l.color = en, size, rgb; o = bpy.data.objects.new("L", l); sc.collection.objects.link(o); look.aim(o, loc, (0, 0, 1.4))


def cloth_mat(c=(.035, .036, .042)):
    m = bpy.data.materials.new("standin"); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]; p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value, p.inputs["Sheen Weight"].default_value = (*c, 1), .9, .3; return m


def run(a):
    o = dict(x.split("=", 1) for x in a if "=" in x); a = [x for x in a if "=" not in x]; clay = "clay" in a; out, modes, who = a[0], a[1].split(","), [x for x in a[2:] if x not in ("clay", "nohair", "nohat", "dress", "want")]
    sc = look.fresh(); show.world(sc) if os.path.exists(C + "/square.exr") and "plain" not in o else fallback(sc); show.ground(sc); mats = {}; cl, dark = show.clay(), cloth_mat(); n = len(who); step = .50; Hs = []; n0 = 0
    for j, w in enumerate(who):
        f = (w.split(":") + ["0"] * 5)[:5]; p = person(f[0]); p.update(dict(hat=None) if "nohat" in a else {}); p.update({} if "dress" in a else dict(cloth=False)); yaw, nod, turn = float(f[1]), float(f[2]), float(f[3]); p.update(dict(face=f[4]) if f[4] not in ("0", "") else {}); M = bones(p, nod, turn); loc = ((j - (n - 1) / 2) * step, 0, 1.80 - p["H"]); Hs.append(p["H"])
        for q in heads.head_mesh(p):
            if q["mat"] not in mats: mats[q["mat"]] = heads.MATS[q["mat"]]()
            show.add(sc, w + q["mat"], pose(M, q["V"], q["W"]), q["Q"], cl if clay and q["mat"] == "heads_skin" else mats[q["mat"]], q["col"], q["V"], None, loc, yaw); n0 += len(q["V"])
        if "nohair" not in a:
            try:
                from crowd2 import hair2
                hair2.show(sc, p, M, loc, yaw, mats)
            except ImportError: print("no hair yet")
        if "dress" in a:                                                   # in the real clothes, as far as they exist
            import importlib
            from crowd2 import clothes
            for m_ in ("clothes", "jackets", "shoes", "hats", "knit", "coat"):
                try: clothes.MATS.update(importlib.import_module("crowd2." + m_).MATS)
                except Exception as e: print("no", m_, type(e).__name__)
            import pickle
            for q in pickle.load(open(f"{C}/hs_{f[0]}.pkl", "rb")):
                if q.get("show") is False: continue
                m_ = q["mat"]; mats.setdefault(m_, None); mats[m_] = mats[m_] or (clothes.MATS[m_]() if m_ in clothes.MATS else dark); c_ = np.asarray(q["col"], float); c_ = np.broadcast_to(c_, (len(q["V"]), len(c_))) if c_.ndim == 1 else c_; c_ = np.c_[c_, np.zeros(len(c_))] if c_.shape[1] == 3 else c_
                show.add(sc, w + m_, pose(M, np.asarray(q["V"], float), q["W"]), q["Q"], mats[m_], c_, q["V"], q.get("uv"), loc, yaw)
            continue
        b = f"{C}/form_n0{1 if p['sex'] < .5 else 2}.npz"
        if os.path.exists(b):
            d = np.load(b); V = d["V"].astype(float); k = p["H"] / (1.81 if p["sex"] < .5 else 1.68); V = V * k; S = body.skeleton(p); lim = S[J["LeftShoulder"]][2] + .004 * p["H"]; Q = d["Q"]; Q = Q[(V[Q][..., 2].max(1) < lim + .55 * np.maximum(np.abs(V[Q][..., 0]).min(1) - .075, 0)) & (V[Q][..., 2].min(1) > .6 * p["H"])]; show.add(sc, w + "body", V, Q, dark, None, None, None, loc, yaw)
    f, S, dist = 28 / 36 * 2560, 1, 1.80 * 28 / 36 * 2560 / 340; h, zc = 3.95, 1.80 - .19; dy = math.sqrt(dist ** 2 - (h - zc) ** 2)
    for m in modes:
        S = dict(film=1, x3=3, big=8)[m]; W, T = step * n, .54; cam = look.camera(sc, "city", 0.0); cam.animation_data_clear(); cam.data.animation_data_clear(); look.aim(cam, (0, -dy, h), (0, 0, zc)); px = lambda v: int(round(v * f / dist * S / 2) * 2); size = (px(W), px(T)); d = cam.data; d.sensor_width, d.lens = 36, f * S * 36 / size[0]; d.dof.use_dof = False; d.clip_start = .1
        look.shoot(sc, f"/root/worlds/out/crowd2/{out}_{m}", size, int(o.get("spp", {"film": 256, "x3": 96, "big": 48}[m])), .01)
    print("points of all heads", n0, flush=True)


def pack(ids):
    """./W -p -m 2 -t 2 src/crowd2/headshow.py pack n03 n05   -> the clothes of these people for "dress" """
    import pickle
    from crowd2 import clothes
    for i in [a for a in ids if a != "want"]: L = [{k: q[k] for k in ("V", "Q", "mat", "col", "W", "uv") if q.get(k) is not None} for q in clothes.dress(person(i)) if q.get("show") is not False]; pickle.dump(L, open(f"{C}/hs_{i}.pkl", "wb")); print(i, len(L), "pieces", sum(len(q["V"]) for q in L), "points", flush=True)


if bpy is None and __name__ == "__main__": pack(sys.argv[2:]); sys.exit()
if __name__ == "__main__": run(sys.argv[sys.argv.index("--") + 1:])
