"""The sky of world 5, once, as a picture of my own: a sea of real volume clouds in the low sun, seen from where we enter. Everything in it is far away, so one picture is enough.
  tools/b light worlds2/cloudsea.py -- 1024 24          small try -> look/worlds2/sea.jpg and worlds2/_data/sea.exr
  tools/b light worlds2/cloudsea.py -- 6144 96          the real one"""
import sys; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/worlds2"]
import os, time
import bpy, look
from kit import *
LON, LAT = (-100, 100), (-26, 50)          # degrees covered by the picture; w5.py reads the same numbers

if __name__ == "__main__":
    a = look.args(); width, spp = int(a[0]), int(a[1]); t0 = time.time(); look.empty(); s = look.setup((width, int(width * (LAT[1] - LAT[0]) / (LON[1] - LON[0]))), spp, exr=True); sun = (17, 13)
    import w5
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes.clear(); g = G(w.node_tree); d = g.n("ShaderNodeTexCoord")["Generated"]; az, el = map(math.radians, sun); S = np.array([math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)]); g.t.links.new(g.n("ShaderNodeBackground", {0: w5.air(g, d, S), 1: .9})[0].k, g.n("ShaderNodeOutputWorld").n.inputs[0])
    l = bpy.data.lights.new("sun", "SUN"); l.energy = 17.0; l.color = (1.0, .60, .25); l.angle = math.radians(1.2); o = bpy.data.objects.new("sun", l); s.collection.objects.link(o); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = mathutils.Vector(S).to_track_quat("Z", "Y")
    # one unit = 10 m. The deck lies at -1.6 .. 0, towers stand far out
    v, f, _, _ = things_box = __import__("things").box((0, 160, 0), (520, 330, 40)); m = bpy.data.materials.new("cloud"); m.use_nodes = True; m.node_tree.nodes.clear(); g = G(m.node_tree); p = g.here(); far = g.length(p * (1, 1, 0))
    big = g.noise(p * (1, 1, .35) + (7.0, 3, 1), .030, 3, .5); mid = g.noise(p * (1, 1, .8), .14, 3, .5); q = p + g.noise3(p, .5, 2) * .9; w1 = g.n("ShaderNodeTexVoronoi", {"Vector": q, "Scale": .34, "Detail": 4.0, "Roughness": .55, "Lacunarity": 2.3}, feature="F1", normalize=True)[0]
    w2 = g.n("ShaderNodeTexVoronoi", {"Vector": q + (3, 1, 7), "Scale": 1.25, "Detail": 3.0, "Roughness": .6, "Lacunarity": 2.2}, feature="F1", normalize=True)[0]; tower = g.step(.50, .70, big) * g.lin(10, 80, far, 0.0, 15.0); top = -2.0 + (mid - .5) * 3.4 + tower; k = g.lin(5, 60, far, .62, .17); shape = (top - p.z) * k + (.40 - w1) * 2.2 + (.40 - w2) * .55; dens = g.step(.0, .16, shape) * g.step(-9.0, -7.5, p.z) * g.step(5.0, 8.0, far)
    vs = g.n("ShaderNodeVolumePrincipled", {"Color": (1, .985, .97), "Density": dens * 3.2, "Anisotropy": .35}); g.t.links.new(vs[0].k, g.n("ShaderNodeOutputMaterial").n.inputs["Volume"]); mesh("deck", v, f, m, into=s.collection, smooth=False)
    c = s.cycles; c.volume_bounces = 10; c.max_bounces = 14; c.sample_clamp_indirect = 0; c.use_adaptive_sampling = True; c.adaptive_threshold = .02
    cam = look.camera(); cam.rotation_quaternion = mathutils.Euler((math.pi / 2, 0, 0)).to_quaternion(); k = cam.data; k.type = "PANO"
    for h in (k, getattr(k, "cycles", None)):
        if h is not None and hasattr(h, "panorama_type"):
            h.panorama_type = "EQUIRECTANGULAR"; h.longitude_min, h.longitude_max, h.latitude_min, h.latitude_max = map(math.radians, (*LON, *LAT)); break
    os.makedirs(f"{HERE}/worlds2/_data", exist_ok=True); look.shoot("worlds2/_data/sea_new.exr"); os.replace(f"{HERE}/worlds2/_data/sea_new.exr", f"{HERE}/worlds2/_data/sea.exr")
    # a small picture to look at
    i = bpy.data.images.load(f"{HERE}/worlds2/_data/sea.exr"); i.scale(min(width, 1600), int(min(width, 1600) * (LAT[1] - LAT[0]) / (LON[1] - LON[0]))); s.render.image_settings.file_format = "JPEG"; s.render.image_settings.quality = 92; i.save_render(f"{HERE}/look/worlds2/sea.jpg", scene=s); print(f"SEA {time.time() - t0:.0f} s, memory {look.memory():.1f} GB")
