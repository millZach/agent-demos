"""Pictures of the hands in the film's own light, on the arms of the alien.
  python tools/blend.py --gpu --who hand hand/shots.py -- still [--w 1920] [--samples 96] [--zoom 1] [--name x] [--crop x0 y0 x1 y1] [--halo -.35] [--plain]
still: the opening frame's camera, pose H.STILL.   back palm tip web knuckle wrist nail side: close views of the same posed hand.   pool: both hands on two stones, seen from above."""
import argparse, math, pathlib, sys, time
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / "src")]
import bpy, numpy as np
import look, world
from mathutils import Matrix, Vector
def by_place(folder, name="api"):
    import importlib.util as U
    n = f"{folder}_{name}"; sys.path.append(str(R / folder)); q = U.spec_from_file_location(n, R / folder / f"{name}.py"); m = U.module_from_spec(q); sys.modules[n] = m; q.loader.exec_module(m); return m
def opening(pose=None, halo=-.35, detail="fine", full=False):
    """The alien with my hands, standing so that its eye is at the camera's place."""
    from alien import api as A
    t = time.time(); H = by_place("hand"); us = A.load("us", parts=None if full else ("body", "halo_R", "halo_L", "fur_body")); v = {**A.POSES["raise_hand"], **(H.STILL if pose is None else pose), "halo_R": halo}; us.pose(v); e = us.eye.matrix_world.translation; us.pose(v, x=-e.x * 100, y=-e.y * 100); us.first_person(); us.only(camera=True, shadow=True, mirror=False, bounce=True); us.first_person(); t1 = time.time(); h = H.follow(us, detail); t2 = time.time(); h.update(); print(f"alien {t1 - t:.1f} s, hands on {t2 - t1:.1f} s, new pose {time.time() - t2:.1f} s", flush=True); return H, us, h
def crop(c, w, h):
    sc = bpy.context.scene; sc.render.use_border = sc.render.use_crop_to_border = True; sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = c[0] / w, c[2] / w, 1 - c[3] / h, 1 - c[1] / h
def slabs():
    """The two real slabs and still water, in plain colours."""
    z = np.load(R / "tex" / "walk_stones.npz"); m = bpy.data.materials.new("rock"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .8; b.inputs["Base Color"].default_value = (.30, .24, .185, 1)
    for n in ("right", "left"): me = bpy.data.meshes.new(n); me.from_pydata([], [], []); v, f = z[f"stone_hand_{n}/co"], z[f"stone_hand_{n}/face"]; f3 = z[f"stone_hand_{n}/tri"] if f"stone_hand_{n}/tri" in z.files else np.zeros((0, 3), "i4"); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); me.loops.add(f.size + f3.size); me.loops.foreach_set("vertex_index", np.r_[f.ravel(), f3.ravel()].astype("i4")); me.polygons.add(len(f) + len(f3)); me.polygons.foreach_set("loop_start", np.r_[np.arange(0, f.size, 4), f.size + np.arange(0, f3.size, 3)].astype("i4")); me.polygons.foreach_set("use_smooth", np.ones(len(f) + len(f3), bool)); me.update(calc_edges=True); me.materials.append(m); bpy.context.scene.collection.objects.link(bpy.data.objects.new(n, me))
    bpy.ops.mesh.primitive_plane_add(size=20, location=(3.1, 35, -6.5)); w = bpy.data.materials.new("water"); w.use_nodes = True; b = w.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.004, .006, .009, 1); b.inputs["Roughness"].default_value = .03; bpy.context.object.data.materials.append(w)
def recoat(us, H):
    """Puts the newest coat of alien/skin.py on the alien's own body and fur, before alien.blend has it. The fur gets its material in a modifier, so it is exchanged everywhere it is used."""
    S_ = H.SKIN._alien(); S_.BODY_COAT = H.SKIN.body_coat(); us.parts["body"].data.materials[0].user_remap(S_.skin_material("try_hide", True)); us.parts["fur_body"].data.materials[0].user_remap(H.SKIN.hair("try_hair", packed=True, wet=True)); print("the body wears the newest coat for this test", flush=True)
def rule(H, now, hair, ior, skin, shine):
    """Other numbers for the rule against the sun (BEHIND in alien/skin.py), on everything in the water at once.  now: what the materials carry at the moment"""
    new = dict(hair=hair, ior=ior, skin=skin, shine=shine); n_ = 0
    for m in bpy.data.materials:
        if not (m.name.startswith("try_") or "_wet" in m.name): continue
        for n in m.node_tree.nodes:
            for q in n.inputs:
                if q.is_linked: continue
                for k in ("hair", "skin") if q.type == "VECTOR" else ("ior", "shine") if q.type == "VALUE" else ():
                    if np.allclose(np.atleast_1d(np.array(q.default_value)), np.atleast_1d(now[k]), atol=1e-5) and (k in ("hair", "ior")) == ("hair" in m.name or "coat" in m.name): q.default_value = new[k]; n_ += 1
    print("rule", new, n_, "places", flush=True); return new
TRIES = dict(now=None, a=((.45, .32, .24), -.24, (.75, .52, .38), -.95), b=((.36, .22, .14), -.24, (.72, .45, .30), -.95), c=((.30, .22, .165), -.26, (.62, .43, .31), -.97), d=((.55, .28, .16), -.24, (.75, .45, .30), -.95))
def water(a, t0):
    """Our own eye over the pool with our whole image in it, body and arms as in the film:  water --at 22.5,23.5,24.0 [--near 23.5 --look arm,elbow,tips --close 900] [--no]
    near: also closer looks into the image, _w_<t>_<R|L>_<what>.jpg: arm = shoulder to elbow, elbow = the join of the two meshes, 40 cm wide, tips = the finger tips over the edge of the stone, 26 cm wide. --no: only those."""
    sys.path[:0] = [str(R / "take"), str(R / "hand")]; import path
    from alien import api as A_
    H = by_place("hand"); slabs(); m = bpy.data.materials["water"].node_tree.nodes["Principled BSDF"].inputs; m["Base Color"].default_value = (.8, .84, .88, 1); m["Metallic"].default_value = 1; m["Roughness"].default_value = 0; bpy.context.scene.view_settings.exposure = a.ev; S = H.S; Wz = -6.5
    us = A_.load("image"); us.only(camera=False, shadow=True, mirror=True, bounce=True); wet = H.follow(us, "mid"); us.only(camera=False, shadow=True, mirror=True, bounce=True); hands = {n: H.load(n, a.detail) for n in "RL"}
    for h in hands.values():
        h.hold(True)
        for o in h.parts.values(): o.visible_glossy = False
    c = look.camera((0, 0, 2.8), (0, 1, 2.7), 18); c.data.sensor_width = 36; print(f"loaded {time.time() - t0:.1f} s", flush=True)
    def world(b): k = math.radians(b["heading"]); return Matrix(((math.cos(k), math.sin(k), 0, b["at"][0]), (-math.sin(k), math.cos(k), 0, b["at"][1]), (0, 0, 1, b["at"][2]), (0, 0, 0, 1)))
    if a.warm: recoat(us, H)
    now = dict(H.SKIN._alien().BEHIND); at_ = None
    for t in a.at.split(","):
        if a.film_ev: bpy.context.scene.view_settings.exposure = path.ev(float(t))
        C = path.matrix(float(t)); hi = C[2, 3] - Wz; b = path.body(float(t) - .13); I = {}; S.pose(I, **{n: x for n, x in b["values"].items() if n in S.STAND}); [h.set(I[n], world(b)) for n, h in hands.items()]
        b = path.body(float(t) - hi / 2); W = world(b); us.rig.matrix_world = W; us.pose({n: x for n, x in b["values"].items() if n in S.STAND}); wet.update(); c.matrix_world = Matrix(C.tolist()); c.data.lens = 18; None if a.no else look.shoot(f"look/hand/_{a.name or 'w'}_{t}.jpg", a.w, a.w * 9 // 16, a.samples); print(t, "eye over water", round(float(hi), 2), f"{time.time() - t0:.1f} s", flush=True)
        if a.near and t in a.near.split(","):
            I = {}; M = S.pose(I, **{n: x for n, x in b["values"].items() if n in S.STAND})
            for tr, n in [(tr, n) for tr in (a.tries.split(",") if a.tries else [""]) for n in a.side]:
                if tr in TRIES and TRIES[tr] and tr != at_: now = rule(H, now, *TRIES[tr])
                for k_, o_ in us.parts.items():                                       # bald: no hair, noslv: without my long hairs, novel: without my velvet, nofur: without theirs
                    if o_.type == "CURVES" and tr: o_.hide_render = tr == "bald" or tr == "noslv" and "sleeve" in k_ or tr == "novel" and "coat" in k_ or tr == "nofur" and k_ == "fur_body"
                at_ = tr
                F = np.array([1 if n == "R" else -1, 1, 1.]); Sh = S.app(M[f"clav_{n}"], S.SHOULDER * F); q = I[n]; E = q["E"]; Wr = E + q["Rf"] @ (q["W0"] - q["E0"]); J = H.MO.joints(wet.hands[n].info)
                for what in a.look.split(","):
                    P, wide = dict(arm=(Sh * .45 + E * .55, .95), elbow=(E + (Wr - E) * .16, .40), tips=((J["f1"][3] + J["f2"][3]) / 2, .26))[what]; q_ = np.array(W) @ np.r_[np.asarray(P, float) * .01, 1]; to = Vector((q_[0], q_[1], 2 * Wz - q_[2])); eye = Vector(C[:3, 3]); c.rotation_euler = (to - eye).to_track_quat("-Z", "Y").to_euler(); c.location = eye; c.data.lens = 36 * (to - eye).length / wide; look.shoot(f"look/hand/_{a.name or 'w'}{tr}_{t}_{n}_{what}.jpg", a.close, a.close, a.samples)
    print(f"all {time.time() - t0:.1f} s", flush=True)
def poolfilm(a, t0):
    """Both hands on the slabs as the film sees them on the way down to the water:  poolfilm --at 21.9,22.4,22.8,23.2   camera and body from take/path.py."""
    sys.path[:0] = [str(R / "take"), str(R / "hand")]; import path, _eye
    H = by_place("hand"); slabs(); hands = {n: H.load(n, a.detail) for n in a.side}; [h.hold(True) for h in hands.values()]; c = look.camera((0, 0, 2.8), (0, 1, 2.7), 18); c.data.sensor_width = 36; w, h_ = a.w, a.w * 9 // 16
    if a.crop: crop([a.crop[0] * w, a.crop[1] * h_, a.crop[2] * w, a.crop[3] * h_], w, h_)
    for t in a.at.split(","):
        C = path.matrix(float(t)); te = float(t) - .3; b = path.body(te); v = b["values"]; k = math.radians(b["heading"]); W = Matrix(((math.cos(k), math.sin(k), 0, b["at"][0]), (-math.sin(k), math.cos(k), 0, b["at"][1]), (0, 0, 1, b["at"][2]), (0, 0, 0, 1))); I = H.MO.info({n: x for n, x in v.items() if n in H.S.STAND}); [h.set(I[n], W) for n, h in hands.items()]; c.matrix_world = Matrix(C.tolist())
        print(t, "eye", np.round(C[:3, 3], 2), {n: round(h.info["gap"], 1) for n, h in hands.items()}, {n: np.round(np.array(W) @ np.r_[H.MO.joints(h.info)["wrist"][0] * .01, 1], 3)[:3].tolist() for n, h in hands.items()}, {n: {d: [round(x) for x in q] for d, q in h.info["angles"].items()} for n, h in hands.items()}, flush=True); look.shoot(f"look/hand/_p_{t}.jpg", w, h_, a.samples)
    print(f"all {time.time() - t0:.1f} s", flush=True)
def pool(a, t0):
    """Both hands on the real stones, alone, in the film's light: view pool = straight down from .55 m over the water like our eyes, poolclose = one hand from half a metre, poolside = low from the water."""
    H = by_place("hand"); RI = H._own("rim"); W = np.eye(4); W[:3, 3] = RI.RIM; I = {}; H.S.pose(I, **RI.values(RI.leaning(a.h))); slabs(); bpy.context.scene.view_settings.exposure = a.ev
    hands = {}
    if a.body:                                                                         # on the alien's own arms, as the pool still does it
        from alien import api as A_
        us = A_.load("us", parts=("body", "halo_R", "halo_L", "fur_body")); us.pose(RI.values(RI.leaning(a.h))); us.rig.location = tuple(RI.RIM); bpy.context.view_layer.update(); us.only(camera=True, shadow=True, mirror=False, bounce=True); us.first_person(); t = time.time(); p = H.follow(us, a.detail, stones=True); print(f"both hands on {time.time() - t:.1f} s", flush=True); t = time.time(); p.update(); print(f"new pose {time.time() - t:.1f} s", flush=True); hands = p.hands
    for n in a.side if not a.body else "": h = H.load(n, a.detail); h.hold(True); h.set(I[n], Matrix(W.tolist())); hands[n] = h
    print(f"hands on stone {time.time() - t0:.1f} s", {n: {d: [round(x) for x in v] for d, v in h.info["angles"].items()} for n, h in hands.items()}, flush=True)
    for name in a.views:
        if name == "pool": c = look.camera((3.1, 30.7, -5.95), (3.1 + .003, 30.7 + math.cos(math.radians(84)), -5.95 - math.sin(math.radians(84))), 18); c.data.sensor_width = 36; W_ = a.w; crop(a.crop or (0, 0, W_, W_ * 9 // 16), W_, W_ * 9 // 16) if a.crop else None; look.shoot(f"look/hand/{a.name or name}.jpg", W_, W_ * 9 // 16, a.samples)
        else:
            n = a.side[0]; wr = np.array(RI.table()[n]["hand"]); at = Vector(wr) + Vector((0, .20, -.01)); at = at if name != "poolside" else Vector(wr) + Vector((0, .30, -.03)); d = dict(poolclose=(-.25 if n == "R" else .25, .28, .85), poolside=(-.55 if n == "R" else .55, .8, .16), poolback=(.1, -.5, .6), poollow=(-.85 if n == "R" else -.75, .25, .13), poolout=(.8 if n == "R" else .85, .30, .16))[name]; at = at if name not in ("poollow", "poolout") else Vector(wr) + Vector((-.05 if n == "R" else .04, .13, -.01)); c = look.camera(at + Vector(d) * .62, at, 60 if name in ("poollow", "poolout") else 45); look.shoot(f"look/hand/{a.name or name}_{n}.jpg", a.w, a.w, a.samples)
def sheet(a, t0):
    """Several gestures of hand/_variants.json in the opening frame, only the hand. Called by hand/strip.py, which joins them."""
    import json
    H = by_place("hand"); one = H.load("R", a.detail); T = json.loads((R / "hand" / "_variants.json").read_text()); T["now"] = H.STILL; k = a.w / 680; c = look.camera((0, 0, world.EYE[2]), (0, math.cos(math.radians(10.5)), world.EYE[2] - math.sin(math.radians(10.5))), 18); c.data.sensor_width = 36; W = int(1920 * k); crop([q * k for q in (1240, 100, 1920, 1080)], W, W * 9 // 16)
    for n in a.pose.split(","): one.set(H.MO.info(T[n])["R"]); look.shoot(f"look/hand/_g_{n}.jpg", W, W * 9 // 16, a.samples)
    print(f"all {time.time() - t0:.1f} s", flush=True)
def coats(a, t0):
    """The same piece of the hand with more and fewer hairs, to find the lightest coat that looks the same:  coats --names full,fine,half,mid,few --at .72   at = metres from the eye to the wrist (.72 is the opening still)."""
    H = by_place("hand"); T = __import__("json").loads((R / "hand" / "_variants.json").read_text()); v = T[a.pose] if a.pose else H.STILL
    for n in a.names.split(","):
        one = H.load("R", n, name="coat_" + n); I = H.MO.info(v)["R"]; one.set(I); w = Vector(H.MO.joints(I)["wrist"][0] * .01); eye = Vector((0, 0, world.EYE[2])); d = (w - eye).normalized(); e = w - d * float(a.at); c = look.camera(e, e + d, 18); c.data.sensor_width = 36; W = a.w; x0, x1, y0, y1 = a.crop or (.40, .60, .22, .62); crop([x0 * W, y0 * W * 9 / 16, x1 * W, y1 * W * 9 / 16], W, W * 9 // 16); t = time.time(); look.shoot(f"look/hand/_c_{n}.jpg", W, W * 9 // 16, a.samples); print("coat", n, sum(len(o.data.points) for k, o in one.parts.items() if k == "coat") / 1e6, "million points", round(time.time() - t, 1), "s", flush=True)
        for o in list(one.parts.values()): bpy.data.objects.remove(o)
def film(a, t0):
    """The gesture as the film sees it, only the hand: camera and body from take/path.py, the hand at the moment its light left it. Called by hand/strip.py."""
    sys.path[:0] = [str(R / "take"), str(R / "hand")]; import path, plan
    H = by_place("hand"); one = H.load("R", a.detail); c = look.camera((0, 0, 2.8), (0, 1, 2.7), 18); c.data.sensor_width = 36; w, h = a.w, a.w * 9 // 16; box = a.crop or (.55, .0, 1., .75); crop([box[0] * w, box[1] * h, box[2] * w, box[3] * h], w, h)
    for t in a.at.split(","):
        C = path.matrix(float(t)); te = float(t) - .26; b = path.body(te); v = b["values"]; k = math.radians(b["heading"]); W = Matrix(((math.cos(k), math.sin(k), 0, b["at"][0]), (-math.sin(k), math.cos(k), 0, b["at"][1]), (0, 0, 1, b["at"][2]), (0, 0, 0, 1))); one.set(H.MO.info({n: x for n, x in v.items() if n in H.S.STAND})["R"], W); c.matrix_world = Matrix(C.tolist()); look.shoot(f"look/hand/_f_{t}.jpg", w, h, a.samples)
    print(f"all {time.time() - t0:.1f} s", flush=True)
def main(argv):
    a = argparse.ArgumentParser(); a.add_argument("--tries", default=""); a.add_argument("views", nargs="+"); a.add_argument("--w", type=int, default=1920); a.add_argument("--samples", type=int, default=96); a.add_argument("--zoom", type=float, default=1); a.add_argument("--name"); a.add_argument("--crop", type=float, nargs=4); a.add_argument("--halo", type=float, default=-.35); a.add_argument("--detail", default="fine"); a.add_argument("--te", type=float); a.add_argument("--solo", action="store_true"); a.add_argument("--pose"); a.add_argument("--at", default="2,2.2,2.4,2.6"); a.add_argument("--row", type=int, default=6); a.add_argument("--names", default="full,fine,half,mid,few"); a.add_argument("--h", type=float, default=.55); a.add_argument("--side", default="RL"); a.add_argument("--body", action="store_true"); a.add_argument("--ev", type=float); a.add_argument("--warm", action="store_true"); a.add_argument("--near"); a.add_argument("--look", default="arm"); a.add_argument("--close", type=int, default=900); a.add_argument("--no", action="store_true"); a = a.parse_args(argv); t0 = time.time(); film_ev = a.ev is None; a.ev = a.ev or 0; a.film_ev = film_ev
    look.start(); look.sun(); look.sky(); 
    if a.views[0] == "poolfilm": return poolfilm(a, t0)
    if a.views[0] == "water": return water(a, t0)
    if a.views[0][:4] == "pool": return pool(a, t0)
    look.ground(200); bpy.context.scene.view_settings.exposure = a.ev; pose = None
    if a.views[0] == "gestures": return sheet(a, t0)
    if a.views[0] == "film": return film(a, t0)
    if a.views[0] == "coats": return coats(a, t0)
    if a.solo:                                                                         # only the hand, no body: quick
        H = by_place("hand"); one = H.load("R", a.detail); v = (H.STILL if not a.pose else __import__("json").loads((R / "hand" / "_variants.json").read_text())[a.pose]) if a.te is None else H.values(a.te); one.set(H.MO.info(v)["R"]); hands = {"R": one}
    else: H, us, h = opening(__import__("json").loads((R / "hand" / "_variants.json").read_text())[a.pose] if a.pose else None if a.te is None else {**by_place("hand").values(a.te)}, a.halo, a.detail); hands = h.hands
    print(f"ready {time.time() - t0:.1f} s", flush=True)
    I = hands["R"].info; J = {k: v * .01 for k, v in H.MO.joints(I).items()}; fr = I["Rf"] @ H.S.rot(I["z0"], I["t"]) @ I["Rs"]; X, Y, Z = (Vector(fr @ v) for v in (H.S.X_H, H.S.Y_H, H.S.Z_H)); wr = Vector(J["wrist"][0]); f = 960 / 1920 * 36
    for name in a.views:
        w = a.w; bpy.context.scene.render.use_border = False; out = f"look/hand/{a.name or name}.jpg"
        if name == "still":
            c = look.camera((0, 0, world.EYE[2]), (0, math.cos(math.radians(10.5)), world.EYE[2] - math.sin(math.radians(10.5))), 18); c.data.sensor_width = 36; W = int(1920 * a.zoom); crop([q * a.zoom for q in (a.crop or (1240, 100, 1920, 1080))], W, W * 9 // 16); look.shoot(out, W, W * 9 // 16, a.samples); continue
        eye = Vector((0, 0, world.EYE[2])); T = {"back": (wr + Z * .16, .62), "tip": (Vector(J["f1"][3]) - Z * .02, .16), "nail": (Vector(J["f2"][3]), .13), "web": (wr + Z * .11 + X * .03, .30), "knuckle": (Vector(J["f1"][1]), .16), "wrist": (wr - Z * .05, .30), "thumb": (Vector(J["t1"][2]), .2)}
        if name in T:
            at, wide = T[name]; d = (eye - at).normalized(); mm = 60; c = look.camera(at + d * wide * mm / 36, at, mm); c.data.sensor_width = 36; c.rotation_euler = (at - c.location).to_track_quat("-Z", "Y").to_euler(); look.shoot(out, w, w, a.samples)
        elif name in ("palm", "side", "edge"):
            at = wr + Z * .16; d = {"palm": -Y + Z * .1, "side": X + Y * .15, "edge": -X + Y * .3}[name].normalized(); c = look.camera(at + d * 1.0, at, 60); look.shoot(out, w, w, a.samples)
    print(f"all {time.time() - t0:.1f} s", flush=True)
if __name__ == "__main__":
    q = sys.argv[sys.argv.index("--") + 1:]                                            # several jobs in one Blender, separated by a single +
    while q: n = q.index("+") if "+" in q else len(q); main(q[:n]); q = q[n + 1:]
