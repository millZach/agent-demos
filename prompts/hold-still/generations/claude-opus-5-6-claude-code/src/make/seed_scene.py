"""still 1: the seed in firelight. 1 unit = 1 cm (everything 100 times bigger than in metres).  blender -b -P src/seed_scene.py -- out=... env=... [spp= pct= yaw= tilt= roll= dist= lens= ap=]"""
import bpy, sys, os, math, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import look, seed_mesh
from mathutils import Matrix, Vector, Euler
K = dict(out="out/seed.exr", env="out/env0.hdr", spp=256, pct=50, spin=.0, dist=10.2, lens=44., ap=.25, others=1)
for a in sys.argv[sys.argv.index("--") + 1:]: n, v = a.split("=", 1); K[n] = type(K[n])(v)
mm = .1; S = look.empty(); look.start(res=(2560, 1440), spp=K["spp"], pct=K["pct"], noise=.006, mist=(0, 100)); S.render.film_transparent = True; S.cycles.max_bounces = 12; S.cycles.transmission_bounces = 10; S.cycles.diffuse_bounces = 6
S.world.use_nodes = True; nt = S.world.node_tree; nt.nodes.clear(); t = nt.nodes.new("ShaderNodeTexEnvironment"); t.image = bpy.data.images.load(os.path.abspath(K["env"])); b = nt.nodes.new("ShaderNodeBackground"); b.inputs[1].default_value = 1.; o = nt.nodes.new("ShaderNodeOutputWorld"); nt.links.new(t.outputs[0], b.inputs[0]); nt.links.new(b.outputs[0], o.inputs[0])


def mesh(name, V, F, col=None, gloss=None):
    m = bpy.data.meshes.new(name); m.vertices.add(len(V)); m.vertices.foreach_set("co", V.astype(np.float32).ravel()); k = F.shape[1]; m.loops.add(F.size); m.loops.foreach_set("vertex_index", F.ravel()); m.polygons.add(len(F)); m.polygons.foreach_set("loop_start", np.arange(0, F.size, k, dtype=np.int32)); m.update(calc_edges=True)
    if col is not None: a = m.attributes.new("tint", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.concatenate([col, np.ones((len(col), 1), np.float32)], 1).ravel())
    if gloss is not None: a = m.attributes.new("gloss", "FLOAT", "POINT"); a.data.foreach_set("value", gloss)
    m.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); return m


def seed_mat():
    m = bpy.data.materials.new("lead_seed"); m.use_nodes = True; n = m.node_tree; p = n.nodes["Principled BSDF"]; c = n.nodes.new("ShaderNodeAttribute"); c.attribute_name = "tint"; g = n.nodes.new("ShaderNodeAttribute"); g.attribute_name = "gloss"; n.links.new(c.outputs["Color"], p.inputs["Base Color"]); n.links.new(g.outputs["Fac"], p.inputs["Roughness"])
    p.inputs["Subsurface Weight"].default_value = .6; p.inputs["Subsurface Radius"].default_value = (1., .42, .12); p.inputs["Subsurface Scale"].default_value = .34 * mm; p.inputs["Subsurface Anisotropy"].default_value = .6; p.inputs["Specular IOR Level"].default_value = .5; p.inputs["Coat Weight"].default_value = .22; p.inputs["Coat Roughness"].default_value = .28; p.inputs["IOR"].default_value = 1.48
    tc = n.nodes.new("ShaderNodeTexCoord"); mp = n.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (240, 60, 240); no = n.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 1.; no.inputs["Detail"].default_value = 4; bu = n.nodes.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = .5; bu.inputs["Distance"].default_value = .012 * mm; n.links.new(tc.outputs["Object"], mp.inputs[0]); n.links.new(mp.outputs[0], no.inputs[0]); n.links.new(no.outputs[0], bu.inputs["Height"]); n.links.new(bu.outputs[0], p.inputs["Normal"]); return m


import hashlib
def seed(*a):
    q = f"tmp/seed_{hashlib.md5(open(seed_mesh.__file__, 'rb').read()).hexdigest()[:8]}_{'_'.join(map(str, a))}.npz"
    if not os.path.exists(q): os.makedirs("tmp", exist_ok=True); np.savez(q, *seed_mesh.make(*a))
    d = np.load(q); return [d[f"arr_{i}"] for i in range(4)]


MAT = seed_mat(); V, F, C, G = seed(1); hero = bpy.data.objects.new("seed", mesh("seed", V * mm, F, C, G)); hero.data.materials.append(MAT); S.collection.objects.link(hero)
# camera looks to compass 215, a little down, as in the film
yaw, pitch, d = 215., -4., K["dist"] * mm; f = Vector((math.sin(math.radians(yaw)) * math.cos(math.radians(pitch)), math.cos(math.radians(yaw)) * math.cos(math.radians(pitch)), math.sin(math.radians(pitch)))); cam = look.camera(-f * d, (0, 0, 0), lens=K["lens"], focus=d - .22 * mm, fstop=K["lens"] / (K["ap"] * 100.)); cam.data.clip_start = .01
R = cam.matrix_world.to_3x3(); right, up, back = R.col[0], R.col[1], R.col[2]; B = Matrix((right, up, back)).transposed()                              # screen axes
pose = lambda rx, ry, rz: (B @ Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix()).to_4x4()
hero.matrix_world = Matrix.Translation(right * .15 * mm + up * .10 * mm) @ pose(-26, 24 + K["spin"], -57)
rng = np.random.default_rng(5); sx = 36. / K["lens"]
if K["others"]:
    var = []
    for s in (2, 3, 4, 5): v, f2, c, g = seed(s, 260, 190); m = mesh(f"seed{s}", v * mm, f2, c, g); m.materials.append(MAT); var.append(m)
    for i, (x, y, z, rx, ry, rz) in enumerate([(-.335, .165, 26, 20, 50, 35), (.36, .20, 44, -60, 20, 80), (-.27, -.17, 75, 10, -40, -60), (.23, -.205, 120, 40, 70, 10), (-.09, .235, 160, -30, 15, 60), (.44, -.03, 200, 0, 60, -30), (-.45, -.02, 330, 30, 10, 0), (.08, -.24, 420, 80, 0, 45), (.30, .05, 520, -20, 40, 120)]):
        o = bpy.data.objects.new(f"other{i}", var[i % 4]); D = z * mm; o.matrix_world = Matrix.Translation(-f * d + (-back) * D + right * x * sx * D + up * y * sx * D) @ pose(rx, ry, rz); S.collection.objects.link(o)
    # splinters of the dark red tannin that falls out of the cones with the seeds
    gm = bpy.data.materials.new("lead_tannin"); gm.use_nodes = True; p = gm.node_tree.nodes["Principled BSDF"]; p.inputs["Base Color"].default_value = (.36, .012, .004, 1); p.inputs["Roughness"].default_value = .18; p.inputs["Transmission Weight"].default_value = .75; p.inputs["IOR"].default_value = 1.6; p.inputs["Coat Weight"].default_value = .3
    import bmesh
    for i in range(17):
        q = rng.normal(size=(9, 3)) * (1, .62, .28); s = rng.uniform(.03, .11) * (1.7 if i < 2 else 1); m = bpy.data.meshes.new(f"tan{i}"); bm = bmesh.new(); vs = [bm.verts.new(tuple(float(k) * s * mm for k in x)) for x in q]; bmesh.ops.convex_hull(bm, input=vs); bm.to_mesh(m); bm.free(); m.materials.append(gm); o = bpy.data.objects.new(f"tan{i}", m); D = rng.choice([rng.uniform(6.6, 8.6), rng.uniform(11, 15), rng.uniform(15, 40)]) * mm; x = rng.choice([-1, 1]) * rng.uniform(.27, .48); y = rng.uniform(-.26, .26); o.matrix_world = Matrix.Translation(-f * d + (-back) * D + right * x * sx * D + up * y * sx * D) @ pose(*rng.uniform(0, 360, 3)); S.collection.objects.link(o)
if K["others"]:
    am = bpy.data.materials.new("lead_ash"); am.use_nodes = True; p = am.node_tree.nodes["Principled BSDF"]; p.inputs["Base Color"].default_value = (.32, .30, .285, 1); p.inputs["Roughness"].default_value = .95; p.inputs["Transmission Weight"].default_value = 0.
    for i in range(34):
        n = 9; g = np.linspace(-1, 1, n); q = np.array([(x * (1 + .25 * rng.normal()), y * .7 * (1 + .25 * rng.normal()), .35 * (x * x - y * y * .5) + .12 * rng.normal()) for y in g for x in g if x * x + y * y < 1.1]); bm = bmesh.new(); from mathutils.geometry import delaunay_2d_cdt as tri; r2 = tri([Vector(k[:2]) for k in q], [], [], 0, 1e-6); s = rng.uniform(.10, .55); m = bpy.data.meshes.new(f"ash{i}"); m.from_pydata([tuple(float(c) * s * mm for c in q[o[0]]) for o in r2[3]], [], [tuple(f3) for f3 in r2[2]]); bm.free(); m.materials.append(am); m.polygons.foreach_set("use_smooth", np.ones(len(m.polygons), bool)); o = bpy.data.objects.new(f"ash{i}", m)
        D = 10 ** rng.uniform(1.15, 2.5) * mm; x, y = rng.uniform(-.55, .55), rng.uniform(-.32, .32); o.matrix_world = Matrix.Translation(-f * d + (-back) * D + right * x * sx * D + up * y * sx * D) @ pose(*rng.uniform(0, 360, 3)); S.collection.objects.link(o)
# the nearest fire: a soft warm light from the lower left behind, a weaker one from the front right that shows the skin
def lamp(name, a, e, dist, size, power, col):
    l = bpy.data.lights.new(name, "AREA"); l.shape = "DISK"; l.size = size; l.energy = power; l.color = col; o = bpy.data.objects.new(name, l); v = look.sun_dir(a, e); o.location = v * dist; o.rotation_euler = v.to_track_quat("Z", "Y").to_euler(); o.visible_camera = False; S.collection.objects.link(o)
lamp("back", 187, 12, 60, 15, 17000, (1., .42, .11)); lamp("front", 112, 30, 60, 11, 12500, (1., .60, .28)); lamp("low", 262, -16, 50, 24, 5200, (1., .32, .07))
look.render(os.path.abspath(K["out"]), dict(yaw=yaw, pitch=pitch, ap=K["ap"], dist=K["dist"]))
