"""Grey-card test for the coat: our right elbow with upper arm and forearm as the water shows it, two grey balls beside it (18 percent, and 40 like the pale stone), sun of the film, from the front, from the side, from behind.
  python tools/blend.py --gpu --who hand --need-gb 4 hand/card.py -- [--t 22.5] [--suns film,front,side,back] [--sets all,velvet,sleeve,skin,theirs] [--w 520] [--name card]
Writes look/hand/_<name>_<set>_<sun>.jpg and prints how bright each part is in the linear picture, as a share of a white card in full sun: ball 18 = .18 by definition of its lit side."""
import argparse, math, pathlib, sys, time
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / "src"), str(R / "take"), str(R / "hand")]
import bpy, numpy as np
import look, shots, path
from mathutils import Matrix, Vector
p = argparse.ArgumentParser(); p.add_argument("--t", type=float, default=22.5); p.add_argument("--suns", default="film,front,side,back"); p.add_argument("--sets", default="all"); p.add_argument("--w", type=int, default=520); p.add_argument("--samples", type=int, default=48); p.add_argument("--name", default="card"); p.add_argument("--ev", type=float, default=.6); p.add_argument("--wide", type=float, default=.62); p.add_argument("--side", default="R"); p.add_argument("--detail", default="mid"); p.add_argument("--warm", action="store_true"); p.add_argument("--dust", default="0", help="0,.03: also with this much more dust in the coat of the forearm"); p.add_argument("--rest", default="", help="front,back,under,top: the straight arm from these sides, sun from the eye"); a = p.parse_args(sys.argv[sys.argv.index("--") + 1:]); t0 = time.time()
look.start(); look.sun(); look.sky(); sc = bpy.context.scene; sc.view_settings.exposure = a.ev; H = shots.by_place("hand"); S = H.S
from alien import api as A_
us = A_.load("image", parts=("body", "fur_body", "fur_body_lines")); C = path.matrix(a.t); hi = C[2, 3] + 6.5; b = path.body(a.t - hi / 2); k = math.radians(b["heading"]); W = Matrix(((math.cos(k), math.sin(k), 0, b["at"][0]), (-math.sin(k), math.cos(k), 0, b["at"][1]), (0, 0, 1, b["at"][2]), (0, 0, 0, 1)))
v = {n: x for n, x in b["values"].items() if n in S.STAND}; us.rig.matrix_world = W; us.pose(v); wet = H.follow(us, a.detail); wet.update(); shots.recoat(us, H) if a.warm else None; I = {}; M = S.pose(I, **v); n = a.side; F = np.array([1 if n == "R" else -1, 1, 1.]); q = I[n]; E = q["E"]; Wr = E + q["Rf"] @ (q["W0"] - q["E0"]); Sh = S.app(M[f"clav_{n}"], S.SHOULDER * F); w = lambda P: np.array((W @ Vector((np.asarray(P, float) * .01).tolist()))[:])
e, wr, sh = w(E), w(Wr), w(Sh); eye = np.array([C[0, 3], C[1, 3], -13 - C[2, 3]]); d = S.unit(eye - e); mid = e + (wr - e) * .30 + (sh - e) * .12; c = look.camera(tuple(mid + d * 1.5), tuple(mid), 36 * 1.5 / a.wide); c.data.sensor_width = 36; cam = np.array(c.matrix_world) if False else None; bpy.context.view_layer.update(); c.rotation_euler = Vector((-d).tolist()).to_track_quat("-Z", "Y").to_euler(); bpy.context.view_layer.update(); m = np.array(c.matrix_world); right, up = m[:3, 0], m[:3, 1]; f = a.w * 1.5 / a.wide
if a.rest:                                                                             # the arm straight, as it was modelled: nothing shades anything, so both halves get the same light
    us.rig.matrix_world = W = Matrix.Identity(4); [setattr(pb, "matrix_basis", Matrix.Identity(4)) for pb in us.rig.pose.bones]; bpy.context.view_layer.update(); wet.update(); e, wr, sh = (w(X * F) for X in (S.ELBOW, S.WRIST, S.SHOULDER)); right = S.unit(wr - sh); a.wide = 1.2; f = a.w * 1.5 / a.wide; mid = (wr + sh) / 2; c.data.lens = 36 * 1.5 / a.wide
    def turn(view):
        global d, m, up
        d = np.array(dict(front=(0, -1, 0), back=(0, 1, 0), under=(-.77, 0, -.62), top=(.77, 0, .62))[view], float) * (F if view in ("under", "top") else 1); d = S.unit(d - (d @ right) * right); up = np.cross(d, right); c.matrix_world = Matrix(np.r_[np.c_[right, up, d, mid + d * 1.5], [[0, 0, 0, 1]]].tolist()); bpy.context.view_layer.update(); m = np.array(c.matrix_world)
        for i, (alb, o) in enumerate(ball.items()): q = mid + right * (-.2 if i == 0 else .2) - up * .26; o.location = Vector(q.tolist()); balls[alb] = q
        bpy.context.view_layer.update()
def px(P): r = (np.asarray(P) - m[:3, 3]) @ m[:3, :3]; return a.w / 2 + f * r[0] / -r[2], a.w / 2 + f * r[1] / -r[2]
balls = {}; ball = {}
for i, (alb, x) in enumerate(((.18, -.235), (.40, .235))):
    at = mid + right * x + up * (-.235); bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=.045, location=tuple(at)); o = bpy.context.object; bpy.ops.object.shade_smooth(); mt = bpy.data.materials.new(f"grey{i}"); mt.use_nodes = True; B = mt.node_tree.nodes["Principled BSDF"].inputs; B["Base Color"].default_value = (alb, alb, alb, 1); B["Roughness"].default_value = 1; B["Specular IOR Level"].default_value = 0; o.data.materials.append(mt); o.visible_shadow = False; balls[alb] = at; ball[alb] = o
sun = bpy.data.objects["sun"]; own = sun.rotation_euler.copy(); side = S.unit(np.cross(d, (0, 0, 1))); TO = dict(front=d + .45 * side + .35 * up, side=side + .15 * d + .3 * up, back=-d + .5 * side + .5 * up)
P = us.parts; mine = [k_ for k_ in P if k_.startswith("hand_")]; print("parts", {k_: (o.type, len(o.data.points) if o.type == "CURVES" else len(o.data.vertices)) for k_, o in P.items() if hasattr(o.data, "points") or hasattr(o.data, "vertices")}, f"{time.time() - t0:.0f} s", flush=True)
SETS = dict(all=lambda k_: True, velvet=lambda k_: "sleeve" not in k_ and k_ != "fur_body", sleeve=lambda k_: "coat" not in k_, skin=lambda k_: "coat" not in k_ and "sleeve" not in k_ and k_ != "fur_body", theirs=lambda k_: not k_.startswith("hand_"))
def lum(q): return float(q @ (.2126, .7152, .0722))
def spots(img, A0, A1, u0, u1, r=.016):
    """Brightness along a limb: middle and brightest tenth of the pixels near its axis."""
    o = []; yy, xx = np.mgrid[0:a.w, 0:a.w]
    for u in np.linspace(u0, u1, 14): x, y = px(A0 + (A1 - A0) * u); o.append((xx - x) ** 2 + (yy - y) ** 2 < (r * f / 1.5) ** 2)
    q = img[np.any(o, 0)]; l = q @ (.2126, .7152, .0722); return np.median(l), np.quantile(l, .95), q[l >= np.quantile(l, .9)].mean(0)
def shot(out):
    look.shoot(out, a.w, a.w, a.samples); sc.render.image_settings.file_format = "OPEN_EXR"; g = R / "out" / f"_{a.name}.exr"; bpy.data.images["Render Result"].save_render(str(g), scene=sc); im = bpy.data.images.load(str(g)); q = np.empty(a.w * a.w * 4, "f4"); im.pixels.foreach_get(q); bpy.data.images.remove(im); return q.reshape(a.w, a.w, 4)[:, :, :3].astype(float)
if a.rest:
    bv = np.empty(len(P["body"].data.vertices) * 3, "f4"); P["body"].data.vertices.foreach_get("co", bv); bv = bv.reshape(-1, 3).astype(float); hv = wet.hands[n].flesh.V.astype(float) * .01; ax = lambda u: e + (wr - e) * u / 59 if u > 0 else e + (sh - e) * -u / 58
    def wide(u):
        """Half the width of the arm there, seen from anywhere: from the points of the skin."""
        t = S.unit(wr - e) if u > 0 else S.unit(sh - e); q = (hv if u > 0 else bv) - ax(u); s_ = q @ t; r_ = np.linalg.norm(q - s_[:, None] * t, axis=1); return float(np.quantile(r_[(abs(s_) < .008) & (r_ < .09)], .7))
    U = [-34, -30, -26, -22, -18, -14, -10, -6, 6, 10, 14, 18, 22, 26, 30, 34, 38, 42, 46, 50]; RW = {u: wide(u) for u in U}; print("half width in cm", {u: round(100 * r_, 1) for u, r_ in RW.items()}); was = {}
    for more in [float(x) for x in a.dust.split(",")]:
        for k_, o in P.items():
            nm = "look" if "sleeve" in k_ else "dust" if "coat" in k_ else None
            if not nm or nm not in o.data.attributes: continue
            at_ = o.data.attributes[nm].data; q = np.empty(len(at_), "f4"); at_.foreach_get("value", q) if k_ not in was else None; q = was.setdefault(k_, q); whole = np.floor(q + .004) if nm == "look" else 0; part_ = np.clip(q - whole, 0, 1); at_.foreach_set("value", (whole + np.minimum(part_ + more * (part_ > 0 if nm == "dust" else 1), .97)).astype("f4")); o.data.update_tag()
        for view in a.rest.split(","):
            turn(view); sun.rotation_euler = Vector((-S.unit(d + .25 * up)).tolist()).to_track_quat("-Z", "Y").to_euler(); img = shot(f"look/hand/_{a.name}_rest_{view}{'' if not more else '_d'}.jpg"); yy, xx = np.mgrid[0:a.w, 0:a.w]; px1 = f / 1.5
            def band(u):
                """Mean colour of the arm over its whole width, u cm from the elbow, towards the wrist when positive."""
                x, y = px(ax(u)); return img[(abs(xx - x) < .018 * px1) & (abs(yy - y) < .85 * RW[u] * px1)].mean(0)
            x, y = px(balls[.18]); one = np.quantile(img[(xx - x) ** 2 + (yy - y) ** 2 < (.043 * px1) ** 2] @ (.2126, .7152, .0722), .98) / .18; C_ = np.array([band(u) for u in U]) / one; k0 = U.index(6); up_, lo_ = C_[:k0].mean(0), C_[k0:].mean(0); near_ = C_[k0:k0 + 4].mean(0) / C_[k0 - 4:k0].mean(0); print(f"dust +{more} {view:6s} upper arm {np.round(up_, 3)}  forearm {np.round(lo_, 3)}  forearm to upper arm: red {lo_[0] / up_[0]:.2f} green {lo_[1] / up_[1]:.2f} blue {lo_[2] / up_[2]:.2f}   18 cm either side of the elbow: {near_[0]:.2f} {near_[1]:.2f} {near_[2]:.2f}\n       brightness along the arm: " + "  ".join(f"{u}: {q @ (.2126, .7152, .0722):.3f}" for u, q in zip(U, C_)), flush=True)
    print(f"all {time.time() - t0:.0f} s", flush=True); sys.exit(0)
for st in a.sets.split(","):
    for k_, o in P.items(): o.hide_render = not SETS[st](k_) or k_ == "fur_body_lines"
    for s in a.suns.split(","):
        sun.rotation_euler = own if s == "film" else Vector((-S.unit(TO[s])).tolist()).to_track_quat("-Z", "Y").to_euler(); out = f"look/hand/_{a.name}_{st}_{s}.jpg"; look.shoot(out, a.w, a.w, a.samples); sc.render.image_settings.file_format = "OPEN_EXR"; g = R / "out" / f"_{a.name}.exr"; bpy.data.images["Render Result"].save_render(str(g), scene=sc); im = bpy.data.images.load(str(g)); img = np.empty(a.w * a.w * 4, "f4"); im.pixels.foreach_get(img); img = img.reshape(a.w, a.w, 4)[:, :, :3].astype(float); bpy.data.images.remove(im)
        ref = {}
        for alb, at in balls.items(): x, y = px(at); yy, xx = np.mgrid[0:a.w, 0:a.w]; l = img[(xx - x) ** 2 + (yy - y) ** 2 < (.043 * f / 1.5) ** 2] @ (.2126, .7152, .0722); ref[alb] = np.quantile(l, .98)
        one = ref[.18] / .18; Y = [spots(img, *z) for z in ((e, wr, .12, .30), (e, wr, .35, .75), (e, sh, .10, .30), (e, sh, .35, .75))]; print(f"{st:7s} {s:5s} | ball 18: .18  ball 40: {ref[.40] / one:.2f} | " + " | ".join(f"{nm} middle {y[0] / one:.2f} bright {y[1] / one:.2f} red/blue {y[2][0] / max(y[2][2], 1e-6):.2f}" for nm, y in zip(("forearm at elbow", "forearm", "upper arm at elbow", "upper arm"), Y)), flush=True)
print(f"all {time.time() - t0:.0f} s", flush=True)
