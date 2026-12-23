"""Builds everything and saves assets/hands.blend.   tools/b light hands/assets.py
Collections in the file: hands_R, hands_L (hand, sleeve; thread on R), hands_S (the stranger's), hands_cup (cup, brew, bubbles), hands_head (only for reflections)."""
import math, os, sys, time
sys.path[:0] = ["/root/work/wideopen/hands", "/root/work/wideopen/src"]
import bpy
import numpy as np
import look, skel, build, mats, dress, cupshape

HERE = os.path.dirname(os.path.abspath(__file__))


def nearest(v, p, k=1):
    from mathutils import kdtree
    t = kdtree.KDTree(len(v))
    for i, a in enumerate(v):
        t.insert(a, i)
    t.balance(); return np.array([t.find(a)[1] for a in p])


def rigid(name, n):
    w = np.zeros((n, 5), np.int16); w[:, 0] = skel.BONES.index(name); q = np.zeros((n, 5), np.float32); q[:, 0] = 1; return w, q


def bones(W):
    n = len(next(iter(W.values()))); wi, wv = np.zeros((n, 5), np.int16), np.zeros((n, 5), np.float32)
    for i, (b, w) in enumerate(W.items()):
        wi[:, i] = skel.BONES.index(b); wv[:, i] = w
    return wi, wv


def flip(p, f, left):
    return (p * [-1, 1, 1], f[:, ::-1]) if left else (p, f)


def person(name, tone, M):
    """Hand with nails and hair, and what belongs to it."""
    c = bpy.data.collections.new(f"hands_{name}"); bpy.context.scene.collection.children.link(c); left = name != "R"; z = build.shape(name)
    arm = build.hand(name, [M["skin_" + tone], M["nail_" + tone]], c); v = z["v"]; hp, hf, hi = dress.hair(v, z["n"], z["up"], z["isf"], z["s"], z["finger"], 2600 if name == "S" else 950, 5 + ord(name), 1.6 if name == "S" else .8); p, f = flip(hp, hf, left)
    o = build.mesh(f"hands_{name}_hair", p, f, [M["hair"]], to=c); build.skin(o, arm, z["wi"][hi], z["wv"][hi])
    if name != "S":
        p, f, u, W = dress.sleeve(2 if name == "R" else 6); p, f = flip(p, f, left); o = build.mesh(f"hands_{name}_sleeve", p, f, [M["linen"]], attrs={"cloth": u, "rest": p}, to=c); build.skin(o, arm, *bones(W))
    else:
        p, f, u, W = dress.tee(); p, f = flip(p, f, left); o = build.mesh("hands_S_sleeve", p, f, [M["tee"]], attrs={"cloth": u, "rest": p}, to=c); build.skin(o, arm, *bones(W))
    if name == "R":
        p, f, u = dress.thread(v); i = nearest(v[v[:, 1] < 0], p); o = build.mesh("hands_R_thread", p, f, [M["cotton"]], attrs={"cloth": u}, to=c); build.skin(o, arm, z["wi"][v[:, 1] < 0][i], z["wv"][v[:, 1] < 0][i])
    return c


def tableware(M):
    c = bpy.data.collections.new("hands_cup"); bpy.context.scene.collection.children.link(c); root = bpy.data.objects.new("hands_cup_root", None); c.objects.link(root)
    p, f, a, w = dress.cup(); o = build.mesh("hands_cup_wood", p, f, [M["wood"]], attrs={"rest": p, "cup": a, "wear": w}, to=c); o.parent = root; o.visible_glossy = False
    p = cupshape.surface(); q, t = cupshape.faces(); rho = np.repeat(cupshape.RHO, cupshape.NA); ang = np.tile(np.arange(cupshape.NA) / cupshape.NA * 2 * math.pi, len(cupshape.RHO)); b = build.mesh("hands_brew", p, [q, t], [M["brew"]], attrs={"rest": np.stack([rho * np.cos(ang), rho * np.sin(ang), 0 * rho], 1)}, to=c); b.parent = root; b.visible_shadow = False
    d, df = dress.dome(); P, F, I = [], [], []
    for k, (r, a, s) in enumerate(dress.bubbles()):
        P.append(d * s + np.array([math.cos(a) * r * .052, math.sin(a) * r * .052, 0])); F.append(df + k * len(d)); I.append(np.tile([r, a, s], (len(d), 1)))
    o = build.mesh("hands_bubbles", np.concatenate(P), np.concatenate(F), [M["bubble"]], attrs={"seat": np.concatenate(I)}, to=c); o.parent = root; o.visible_shadow = False
    n = 40; a = np.arange(n) / n * 2 * math.pi; R = np.linspace(0, .062, 8); q = np.stack([np.outer(R, np.cos(a)).ravel(), np.outer(R, np.sin(a)).ravel(), np.zeros(8 * n)], 1); V, F, I = [], [], []
    for k, h in enumerate((.024, .043, .066)):                             # steam: three flat cards over the brew
        V.append(q + [0, 0, h]); F.append(dress.tube_faces(8, n) + k * len(q)); I.append(q + [0, 0, k])
    o = build.mesh("hands_steam", np.concatenate(V), np.concatenate(F), [M["steam"]], attrs={"rest": np.concatenate(I)}, to=c); o.parent = root; o.visible_glossy = o.visible_shadow = o.visible_diffuse = False
    L = bpy.data.lights.new("hands_bounce", "AREA"); L.shape = "RECTANGLE"; L.size = .34; L.size_y = .30; L.color = (1.0, .70, .40); L.energy = .5; o = bpy.data.objects.new("hands_bounce", L); c.objects.link(o); o.rotation_euler = (math.radians(100), 0, 0); o.visible_camera = o.visible_glossy = False; return c


def shade(M):
    """Our head: only mirrors see it. Everything hangs on hands_head_shape."""
    c = bpy.data.collections.new("hands_head"); bpy.context.scene.collection.children.link(c); (p, f), (q, g), (a, b), (x, y, z) = dress.head(); o = build.mesh("hands_head_shape", p, f, [M["curls"]], to=c); all_ = [o]
    cp, cf, cr = dress.card()
    for n, v, t, m, at in (("face", cp, cf, "portrait", {"rest": cr}), ("glint", a, b, "glint", None), ("halo", x, y, "halo", {"rest": z})):
        k = build.mesh(f"hands_head_{n}", v, t, [M[m]], attrs=at, to=c); k.parent = o; all_.append(k)
    s_, sf = np.meshgrid(np.arange(12) / 12 * 2 * math.pi, np.linspace(.05, math.pi - .05, 8)); all_.append(build.mesh("hands_mote", np.stack([np.cos(s_) * np.sin(sf), np.sin(s_) * np.sin(sf), np.cos(sf)], -1).reshape(-1, 3) * .0042, dress.tube_faces(8, 12), [M["mote"]], to=c))      # a mote of dust in the last sun, seen only in the brew
    for o in all_:
        o.visible_camera = o.visible_diffuse = o.visible_shadow = o.visible_transmission = o.visible_volume_scatter = False
    return c


def lap(M):
    c = bpy.data.collections.new("hands_lap"); bpy.context.scene.collection.children.link(c); z = np.load(f"{HERE}/tex/lap.npz")
    for n, a, b, k, m in (("hands_lap_trousers", "v", "f", "cloth", "indigo"), ("hands_lap_hem", "hv", "hf", "hcloth", "linen")):
        at = {"cloth": z[k], "rest": z[a]}; at.update(seam=z["seam"], seamon=z["seamon"]) if k == "cloth" else None; o = build.mesh(n, z[a], z[b], [M[m]], attrs=at, to=c); o.visible_glossy = False
    return c


def make(which=("R", "L", "S", "cup", "head", "lap")):
    M = dict(skin_us=mats.skin("hands_skin_us", "us"), nail_us=mats.nail("hands_nail_us", "us"), hair=mats.hair("hands_hair"), linen=mats.linen("hands_linen"), indigo=mats.linen("hands_indigo", (.050, .082, .140), True, .45, 1.9, (.235, .250, .270)), cotton=mats.cotton("hands_cotton"), wood=mats.wood("hands_wood"), brew=mats.brew("hands_brew"), bubble=mats.bubble("hands_bubble"), curls=mats.curls("hands_curls"), portrait=mats.portrait("hands_portrait"), glint=mats.glint("hands_glint"), halo=mats.halo("hands_halo"), steam=mats.steam("hands_steam"), mote=mats.mote("hands_mote"))
    if "S" in which:
        M.update(tee=mats.linen("hands_tee", (.135, .205, .285)), skin_him=mats.skin("hands_skin_him", "him"), nail_him=mats.nail("hands_nail_him", "him"))
    assert all(M.values()), "material missing: " + str([k for k, m in M.items() if not m])
    for k in which:
        if k == "cup":
            tableware(M)
        elif k == "head":
            shade(M)
        elif k == "lap":
            lap(M)
        elif os.path.exists(f"{HERE}/tex/{k}.npz"):
            person(k, "him" if k == "S" else "us", M)


def main():
    t = time.time(); look.empty(); make()
    for o in bpy.data.objects:                                             # fingers, cuffs and wood stay out of the brew's bent mirror
        if o.type == "MESH" and o.name.split("_")[1] in ("R", "L", "S", "cup"):
            o.visible_glossy = False
    n = sum(len(o.data.vertices) for o in bpy.data.objects if o.type == "MESH"); print("POINTS", n, {o.name: len(o.data.vertices) for o in bpy.data.objects if o.type == "MESH"}); out = f"{look.HERE}/assets/hands.blend"; os.makedirs(os.path.dirname(out), exist_ok=True); tmp = f"{look.HERE}/assets/hands.part.blend"; bpy.ops.wm.save_as_mainfile(filepath=tmp, compress=True); os.replace(tmp, out); print("SAVED", out, f"{os.path.getsize(out) / 1e6:.0f} MB {time.time() - t:.0f} s", flush=True)


if __name__ == "__main__":
    main()
