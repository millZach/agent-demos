"""model.py: four walkers of the crowd as one file for somebody else's Blender (orders/models.md)
  ./W -m 3 -t 4 cache/people/model.py pick                      which second of the film (longest step while the person is well in the picture)
  ./W -m 3 -t 4 cache/people/model.py save out.blend [who=..]   builds them as the film does, bakes the pose, names everything, writes the file
  ./W -m 4 -t 8 cache/people/model.py look in.blend out.jpg [w=1000] [h=1000] [s=64] [yaw=0] [dist=..] [x=0] [z=.9] [lens=70]    opens the file in an empty Blender, one soft lamp, gray floor, processor only"""
import sys
import bpy
import numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; o = dict(x.split("=", 1) for x in a if "=" in x); a = [x for x in a if "=" not in x]
WHO = [("91", "Walker 1 wool overcoat and hat"), ("102", "Walker 2 long down coat and phone"), ("93", "Walker 3 suit and briefcase"), ("70", "Walker 4 parka and backpack")]; AT = {"91": 39.133, "102": 39.233, "93": 39.6, "70": .6}      # places in the crowd list; seconds of the film
if "who" in o: WHO = [(w, "Walker " + w) for w in o["who"].split(",")]
WORDS = dict(clothes_wool="Wool coat cloth", clothes_suiting="Suit cloth", clothes_scarf="Wool scarf", clothes_horn="Horn buttons", clothes_thread="Sewing thread", clothes_knit="Knitwear", clothes_denim="Denim", clothes_tights="Leggings cloth", clothes_shirt="Shirt cotton", clothes_tie="Tie silk",
             clothes_metal="Buttons and buckles metal", clothes_herringbone="Herringbone wool", hair2_mass="Hair base", hair2_strand="Hair strands", heads_skin="Face skin", heads_eye="Eyes", heads_lash="Eyelashes and eyebrows", hands_skin="Hand skin", hands_leather="Leather gloves", hands_knit="Knitted gloves",
             hats_felt="Felt hat", hats_knit="Knitted hat", hats_cloth="Cap cloth", hats_pom="Bobble yarn", jackets_nylon="Down jacket nylon", jackets_matte="Down jacket matte nylon", jackets_zip="Jacket zip", jackets_tape="Jacket zip tape", jackets_metal="Jacket metal", jackets_leather="Jacket leather",
             jackets_cotton="Jacket cotton", jackets_cord="Hood cord", jackets_jersey="Hoodie jersey", jackets_rib="Ribbed cuffs", jackets_fur="Hood fur", jackets_denim="Jacket denim", jackets_knob="Raincoat snaps", jackets_rubber="Raincoat rubber", shoes_leather="Shoe leather", shoes_suede="Shoe suede", shoes_rubber="Shoe sole rubber", shoes_gum="Rubber boots",
             shoes_lace="Shoe laces", shoes_sock="Socks", plastic="Plastic", screen="Phone screen", metal="Metal", paper="Paper", canopy="Umbrella cloth")


def words(k):
    return WORDS.get(k) or ("Bag " + k[5:] if k.startswith("bags_") else k.replace("_", " ").capitalize())


if a[0] == "pick":
    sys.path[:0] = ["/root/worlds/src"]
    from common import film
    from people import crowd, person, scene
    T = [n / 60 for n in range(0, 225, 2)] + [n / 60 for n in range(2274, 2429, 2)]
    for w, nm in WHO:
        p = crowd.PEOPLE[int(w)]; A = scene.get(p["id"]); k = np.flatnonzero(A["pid"] == person.SHOE); k = k[::7]; B = []
        for t in T:
            u = t if t < 20 else t - film.END; c = film.cam("city", t); cam = np.array(c[0]); l = np.array(c[1]) - cam; up = np.arctan2(l[2], l[1]); x, y, g, h = crowd.place(p, u); r = np.array((x, y, g + .95)) - cam
            f = r[1] * np.cos(up) + r[2] * np.sin(up); v = -r[1] * np.sin(up) + r[2] * np.cos(up)
            if f < 1: continue
            X, Y, H = 640 + r[0] / f / film.HALF * 640, 360 - v / f / film.HALF * 640, 1.8 * 640 / f / film.HALF
            if not (30 < X < 1250 and Y + .3 * H < 720): continue
            q = person.at_frame(A, scene.frame(p, A, u), k); B.append((round(float(np.ptp(q[:, 1]) * p["scale"]), 3), round(t, 3), round(f, 1), round(X), round(Y), round(float(q[:, 2].min()), 3)))
        B.sort(reverse=True); print("PICK", w, p["id"], "dye" if p.get("dye") else "", "mirror" if p.get("mirror") else "", len(B), B[:5], "nearest", min(B, key=lambda q: q[2]) if B else None, flush=True)
elif a[0] == "save":
    sys.path[:0] = ["/root/worlds/src"]
    from common import film
    from people import crowd, person, scene, stuff
    TT = dict(q.split(":") for q in o.get("at", "").split(",") if q)
    whole = stuff.mesh

    def used(name, V, Q, mats, mi, at, uv=None):
        """points without a face stay out"""
        k = np.unique(Q); new = np.zeros(len(V), "i4"); new[k] = np.arange(len(k)); return whole(name, V[k], new[Q], mats, mi, {n: (t, np.asarray(v)[k]) for n, (t, v) in at.items()}, uv)
    stuff.mesh = used
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.name = "Walkers"; C = bpy.data.collections.new("Walkers"); D = float(o.get("gap", .88)); F = 0; S = 0
    for j, (w, nm) in enumerate(WHO):
        p = crowd.PEOPLE[int(w)]; A = scene.get(p["id"]); t = float(TT.get(w, AT.get(w, 39.3))); u = t if t < 20 else t - film.END; f = scene.frame(p, A, u); W = A["way"][int(f) % len(A["way"])] * p["scale"] * (-1 if p.get("mirror") else 1, 1); yaw = 180 + float(o.get("turn", 0)); y = np.radians(yaw)
        A = dict(A); nm_ = [str(q) for q in A["names"]]; top = {"n85": .84, "n79": .845}.get(p["id"], .825) * float(A["H"]); sk = np.array([n.startswith("heads_skin") for n in nm_])[A["mat"]]; under = sk & (A["rest"][A["q"]][:, :, 2] < top).all(1); A["q"], A["mat"] = A["q"][~under], A["mat"][~under]; print("MODEL", p["id"], f"H {float(A['H']):.2f}, skin of the chest under the closed coat left out: {under.sum()} faces below {top:.2f} m", flush=True)
        if "jackets_fur" in nm_ and "bags_zip" in nm_:                              # fur of the hood that lies pressed under the backpack came out through it
            V_ = person.at_frame(A, f); M_ = V_[A["q"]].mean(1); zip_ = M_[A["mat"] == nm_.index("bags_zip")]; fur = (A["mat"] == nm_.index("jackets_fur")) & (M_[:, 1] < zip_[:, 1].min() + .11) & (M_[:, 2] < zip_[:, 2].max() + .08); A["q"], A["mat"] = A["q"][~fur], A["mat"][~fur]; print("MODEL fur under the backpack left out:", fur.sum(), "of", (A["mat"] == nm_.index("jackets_fur")).sum() + fur.sum(), "zip y", zip_[:, 1].min().round(3), "z", zip_[:, 2].max().round(3), flush=True)
        x = (j - (len(WHO) - 1) / 2) * D; had = set(bpy.data.objects); was = {k: m for k, m in stuff._mats.items()}
        ob = stuff.put(sc, A, f, (x - W[0] * np.cos(y) + W[1] * np.sin(y), -W[0] * np.sin(y) - W[1] * np.cos(y), 0), yaw, seed=p["seed"], scale=p["scale"], tint=scene.dye(p["seed"]) if p.get("dye") else None, mirror=p.get("mirror", False), lod=0, hairs=True)
        z = float(np.array([v.co.z for v in ob.data.vertices]).min()); new = [q for q in bpy.data.objects if q not in had]; hair = [q for q in new if q is not ob]
        ob.name = nm; ob.data.name = nm; ob.location.z -= z
        for q in hair:
            q.name = q.data.name = nm[:8] + " hair"; q.location = ob.location; q.parent = ob; q.matrix_parent_inverse = ob.matrix_world.inverted() if False else q.matrix_parent_inverse
            q.location = (0, 0, 0); q.rotation_euler = (0, 0, 0); S += len(q.data.curves)
        F += len(ob.data.polygons); print("MODEL", w, p["id"], nm, f"{t:.3f} s stored picture {f:.1f}, lowest point {z:.4f}, faces {len(ob.data.polygons)}, points {len(ob.data.vertices)}, hairs {[len(q.data.curves) for q in hair]}", [m.name for m in ob.data.materials], flush=True)
        for q in new:
            for c in list(q.users_collection): c.objects.unlink(q)
            C.objects.link(q)
    sc.collection.children.link(C)
    for k, m in stuff._mats.items():
        if m.users: m.name = words(k)
    left = [m.name for m in bpy.data.materials if m.users and "_" in m.name]; print("MODEL names left", left, "images", [i.name for i in bpy.data.images], "groups", [g.name for g in bpy.data.node_groups], "texts", len(bpy.data.texts), "actions", len(bpy.data.actions), flush=True)
    for ob in C.objects:
        for k in ("seed", "wet", "lap", "lapon", "lapz"):
            if k in ob: print("MODEL prop", ob.name, k, ob[k] if not hasattr(ob[k], "to_list") else ob[k].to_list(), flush=True)
    bpy.data.libraries.write(a[1], {sc, C}, fake_user=True, compress=True); import os; print(f"MODEL {a[1]} {os.path.getsize(a[1]) / 1e6:.1f} MB, {F} faces, {S} hairs", flush=True)
else:
    import math, time
    bpy.ops.wm.read_factory_settings(); bpy.ops.wm.open_mainfile(filepath=a[1], load_ui=False); sc = bpy.context.scene
    print("LOOK opened: scene", sc.name, "objects", [q.name for q in sc.objects], "images", [i.name for i in bpy.data.images], "libraries", len(bpy.data.libraries), "cameras", len(bpy.data.cameras), "lights", len(bpy.data.lights), "actions", len(bpy.data.actions), flush=True)
    print("LOOK materials", sorted(m.name for m in bpy.data.materials), flush=True)
    g = lambda k, v: float(o.get(k, v)); L = bpy.data.lights.new("lamp", "AREA"); L.energy, L.size, L.shape = g("power", 900), 3.0, "DISK"; l = bpy.data.objects.new("lamp", L); l.location = (g("lx", -3.2), -4.2, 4.0); sc.collection.objects.link(l)
    from mathutils import Vector
    l.rotation_euler = (Vector((0, 0, 1)) - l.location).to_track_quat("-Z", "Y").to_euler()
    w = bpy.data.worlds.new("w"); w.use_nodes = True; bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground"); bg.inputs[0].default_value = (.5, .5, .5, 1); bg.inputs[1].default_value = g("sky", .35); sc.world = w
    me = bpy.data.meshes.new("floor"); me.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [], [(0, 1, 2, 3)]); m = bpy.data.materials.new("floor"); m.use_nodes = True; b = m.node_tree.nodes.get("Principled BSDF"); b.inputs["Base Color"].default_value = (.18, .18, .18, 1); b.inputs["Roughness"].default_value = .8; me.materials.append(m); sc.collection.objects.link(bpy.data.objects.new("floor", me))
    c = bpy.data.objects.new("camera", bpy.data.cameras.new("camera")); c.data.sensor_width = 36; sc.collection.objects.link(c); sc.camera = c; r = sc.render; r.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.use_denoising = True; r.resolution_percentage = 100; r.image_settings.file_format = "JPEG"; r.image_settings.quality = 93
    base = dict(o)
    for v_ in o.get("views", "").split("/"):                              # views=a:yaw=24;dist=8.6/b:yaw=180   several pictures from one opening: out_a.jpg, out_b.jpg
        nm, _, q = v_.partition(":"); o.clear(); o.update(base); o.update(x.split("=") for x in q.split(";") if x)
        c.data.lens = g("lens", 70); y = math.radians(g("yaw", 0)); d = g("dist", 7.6); T = Vector((g("x", 0), 0, g("z", .88))); c.location = T + Vector((math.sin(y) * d, -math.cos(y) * d, g("up", .55))); c.rotation_euler = (T - c.location).to_track_quat("-Z", "Y").to_euler()
        y = math.radians(g("lamp", 0)); p_ = Vector((g("lx", -3.2), -4.2, 4.0)); l.location = (p_.x * math.cos(y) - p_.y * math.sin(y), p_.x * math.sin(y) + p_.y * math.cos(y), 4.0); l.rotation_euler = (Vector((0, 0, 1)) - l.location).to_track_quat("-Z", "Y").to_euler()
        sc.cycles.samples = int(g("s", 64)); r.resolution_x, r.resolution_y = int(g("w", 1000)), int(g("h", 1000)); r.filepath = a[2][:-4] + (f"_{nm}" if nm else "") + ".jpg"
        t0 = time.time(); bpy.ops.render.render(write_still=True); print(f"LOOK {r.filepath} {time.time() - t0:.0f} s", flush=True)
