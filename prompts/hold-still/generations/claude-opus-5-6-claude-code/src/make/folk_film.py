"""test of the moving people: folk_film.py -- out/prefix w h t t t ... [spp= ex= trunk=1913|0]  -> prefix_<t>.jpg, prints seconds per call"""
import bpy, sys, os, math, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np, folk_lib as L, film, ground, look, folk; from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; kw = dict(x.split("=") for x in a if "=" in x); a = [x for x in a if "=" not in x]; S = L.new(); L.stage((int(a[1]), int(a[2])), int(kw.get("spp", 24)), exposure=float(kw.get("ex", 1.)), rot=0, floor=False); S.render.fps = 60; look.photo_sky("kloofendal_48d_partly_cloudy_puresky" if 0 else "syferfontein_6d_clear_puresky", 105., 35., 1., sun=1.); S.render.use_motion_blur = True; S.render.motion_blur_shutter = .5
g = np.r_[np.linspace(-60, -20, 9)[:-1], np.linspace(-20, 20, 161), np.linspace(20, 60, 9)[1:]]; X, Y = np.meshgrid(g, g); Z = ground.height(X, Y); n = len(g); m = L.M("test_ground"); nz = m.noise(1.5, 8); m.set(Base_Color=m.mix(nz, (.13, .065, .035), (.20, .11, .065)), Roughness=.95); L.mesh("test_ground", np.stack([X, Y, Z], -1).reshape(-1, 3), [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(n - 1) for j in range(n - 1)], [m.m])
if kw.get("trunk", "0") != "0":
    with bpy.data.libraries.load(f"/root/work/holdstill/share/trunk_{kw['trunk']}.blend") as (x, y): y.collections = [c for c in x.collections if c in (f"trunk_{kw['trunk']}", "trunk_foil")]
    for c in y.collections: S.collection.children.link(c)
if "foot" in kw: d_ = np.load("/root/work/holdstill/folk/out/led05_mesh.npz"); m_ = L.M("test_bark"); m_.set(Base_Color=m_.mix(m_.noise(6, 6), (.10, .045, .022), (.22, .11, .06)), Roughness=.9); L.mesh("test_foot", d_["V"], d_["F"], [m_.m])
c = L.camera((0, 0, 0), (0, 1, 0), 30)
for t in map(float, a[3:]):
    at, yaw, pitch, lens = film.camera(t); y, p = math.radians(yaw), math.radians(pitch); d = Vector((math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p))); c.location = at; c.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); c.data.lens = lens; (__import__("things").film(t) if "things" in kw else 0)
    if "from" in kw: q_ = [float(x) for x in kw["from"].split(",")]; c.location = q_[:3]; d = Vector(q_[3:6]) - Vector(q_[:3]); c.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); c.data.lens = q_[6]
    q = time.time(); folk.film(t); e = time.time() - q; S.frame_set(1); print("FILM", t, "folk.film %.2f s" % e, flush=True)
    if int(a[1]) > 9: L.shoot(f"{a[0]}_{t:.2f}.jpg")
