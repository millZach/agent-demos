"""The proton, the cluster of sixteen bubbles, the emptiness (3.45 to 11.4 s). Unit = radius of the proton. How it works: core/NOTES.md
Shapes come from core/shape.py (its own Python with numba, started here in the background), light inside the skins is worked out there too. Nothing piles up: every run has its own folder out/core/geo_p<pid>,
the shapes are made AHEAD pictures in advance, each file is deleted as soon as it is read, the folder goes at the end, and folders of runs that no longer live are cleared at the next start."""
import atexit, bpy, glob, math, os, shutil, subprocess, sys, time
import numpy as np
from world import *
import path
PLACE = "core"; SPP = 96; BOUNCES = 14; KEEP = False; AHEAD = 4
def EXPOSURE(t): return 0.
HERE = os.path.dirname(os.path.abspath(__file__)); LAYER = next((x[6:] for x in sys.argv if x.startswith("layer=")), "all")
sm = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(min(max((x - a) / (b - a), 0.), 1.))

import keep, look
from look import cosine, mixs, schlick

def soft_ball(st, name, radius, col, alpha, power, soft=2.6, silk=0., col2=None, turn=None):
    """a round glow without an edge (haze in the knot, the grain at the end)"""
    m, g = material(name); c, geo = cosine(g); a = g.m("MULTIPLY", g.m("POWER", c, soft), st.value(g.t, alpha)); a = g.m("MULTIPLY", a, g.m("MULTIPLY_ADD", g.noise(g.v("MULTIPLY", g.coord(), (1., 1., .45)), 2.3, 2, .45, .5)[0], 2.2 * silk, 1 - 1.1 * silk)) if silk else a; a = g.m("MULTIPLY", a, g.m("SUBTRACT", 1., geo.outputs["Backfacing"])); g.out(mixs(g, a, g.shader("ShaderNodeBsdfTransparent"), g.shader("ShaderNodeEmission", Color=g.mix(st.value(g.t, turn), col, col2) if col2 else col, Strength=st.value(g.t, power)))); m.cycles.emission_sampling = "NONE"
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=1); o = bpy.context.object; o.name = name; o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons)); o.data.materials.append(m); st.key(o, "scale", lambda t: (radius(t),) * 3); o.visible_glossy = o.visible_shadow = False; return o

def softbox(at, size, bright, col, tall=1., turn=0.):
    l = bpy.data.lights.new("box", "AREA"); l.shape = "ELLIPSE"; l.size, l.size_y = size, size * tall; l.energy = bright * math.pi * (math.pi * size * size * tall / 4); l.color = col; o = bpy.data.objects.new("box", l); bpy.context.scene.collection.objects.link(o); at = Vector(at); o.location = at; o.rotation_euler = (-at).to_track_quat("-Z", "Y").to_euler(); o.rotation_euler = (o.rotation_euler.to_matrix() @ Matrix.Rotation(turn, 3, "Z")).to_euler(); o.visible_camera = False; return o

def put(o, V, Q, **attr):
    me = o.data; me.clear_geometry(); n, m = len(V), len(Q); me.vertices.add(n); me.vertices.foreach_set("co", V.ravel()); me.loops.add(4 * m); me.loops.foreach_set("vertex_index", Q.ravel()); me.polygons.add(m); me.polygons.foreach_set("loop_start", np.arange(0, 4 * m, 4, dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.ones(m, bool)); me.update(calc_edges=True)
    for k, v in attr.items():
        if v.ndim == 2: me.attributes.new(k, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v.ravel())
        else: me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", v)

def build(st, **kw):
    global GEO, HONEY, SKIN, EDGE, FILM, SEAM, HALO, JOB
    for d in glob.glob(f"{ROOT}/out/core/geo_p*"):
        if not os.path.exists(f"/proc/{d.rsplit('_p', 1)[1]}"): shutil.rmtree(d, ignore_errors=True)
    GEO = f"{ROOT}/out/core/geo_p{os.getpid()}"; os.makedirs(GEO, exist_ok=True); atexit.register(shutil.rmtree, GEO, ignore_errors=True)
    env = dict(os.environ, PYTHONPATH=f"{ROOT}/lib:{ROOT}/src", NUMBA_CACHE_DIR=f"{ROOT}/out/core/numba", NUMBA_NUM_THREADS="8"); JOB = subprocess.Popen([f"{ROOT}/py/bin/python", f"{HERE}/shape.py", GEO, str(st.fps), str(AHEAD), *map(str, st.frames)], env=env, stdout=open(f"{GEO}/log.txt", "w"), stderr=subprocess.STDOUT)
    link = lambda n, m: (lambda o: (bpy.context.scene.collection.objects.link(o), o.data.materials.append(m), setattr(o, "visible_shadow", False), o)[-1])(bpy.data.objects.new(n, bpy.data.meshes.new(n)))
    HONEY, SKIN, EDGE = link("honey", look.glass(st, sm)), link("skins", look.membrane(st, sm)), link("edge", look.edge(st, sm)); FILM, SEAM, HALO = link("film", look.film(st, sm)), link("seam", look.seam(st, sm)), link("halo", look.halo(st, sm)); look.haze(st, sm)
    if LAYER == "front":
        c = st.cam.data.dof; k = lambda t: 1 + 3.2 * sm(t, 4.15, 4.5) * (1 - sm(t, 5.0, 5.4)); st.key(c, "aperture_fstop", lambda t: max(path.lens(t) * 1e-3 / max(path.aperture(t) * st.width(t), 1e-12), 1e-6) * k(t))
    Q = stage_matrix(7.); softbox(Q @ Vector((-17, 13, 15)), 3.4, 3.2, (.62, .79, 1.), 3.2, .5); softbox(Q @ Vector((19, -8, -13)), 7., 1.6, (.70, .84, 1.), 1.5, .3)
    if st.t0 < 7.6: soft_ball(st, "haze", lambda t: .165 + .05 * sm(t, 5.4, 7.) - .075 * sm(t, 5.85, 6.35), (1., .55, .24), lambda t: .30 * (sm(t, 5.15, 5.65) if t < 5.65 else 1 - sm(t, 5.9, 6.75)), lambda t: .8, 3.4, .8, (1., .36, .060), lambda t: sm(t, 5.7, 6.25))
    if st.t1 > 9.6: grain = lambda t: (lambda w: (3.0 ** 4 + (w * 5.2 / 2560) ** 4) ** .25)(st.width(t)); soft_ball(st, "grain", grain, (.92, .115, .012), lambda t: sm(t, 9.8, 10.32), lambda t: .40 + 2.4 * sm(t, 10.18, 10.60), 2.2, 0., (1., .34, .070), lambda t: sm(t, 10., 11.))
def stage_matrix(t):
    """screen directions at time t: x right, y up, z towards the camera"""
    import stage; return stage.camera_matrix("core", t).to_3x3()

def update(st, f):
    t = f / st.fps; p = f"{GEO}/{f:05d}.npz"; w = time.time()
    while not os.path.exists(p):
        if JOB.poll() is not None and not os.path.exists(p) or time.time() - w > 400: print(open(f"{GEO}/log.txt").read()[-3000:]); raise SystemExit(f"no shape for frame {f}")
        time.sleep(.05)
    z = keep.load(p); os.remove(p); way = lambda P, ball: {f"b{j}": np.where(z["beads"][ball, j, 3:] > .0101, (z["beads"][ball, j, :3] - P) / np.maximum(z["beads"][ball, j, 3:], 1e-3), 30.).astype(np.float32) for j in range(5)}
    def on_bead(P, ball): B = z["beads"][ball]; d = np.where(B[:, :, 3:] > .0101, (P[:, None] - B[:, :, :3]) / np.maximum(B[:, :, 3:], 1e-3), 40.); k = (d ** 2).sum(2).argmin(1); return d[np.arange(len(P)), k].astype(np.float32)                       # where a point sits on its nearest bead, in bead radii
    def show(o, k, *names, **attr):
        o.hide_render = k + "v" not in z
        if k + "v" in z: put(o, z[k + "v"], z[k + "q"], velocity=z[k + "vel"], **{n: z[k + m] for n, m in names}, **attr)
    show(HONEY, "h", ("warmth", "heat"), ("girth", "thick"), ("side", "side"), **(dict(way(z["hv"], z["hball"]), seed=z["hseed"], wake=z["hwake"], onb=on_bead(z["hv"], z["hball"])) if "hv" in z else {}))
    show(SKIN, "s", ("light", "light"), ("rest", "rest"), ("bend", "bend"), ("film", "film"), ("inner", "inner")); show(EDGE, "r", ("girth", "girth"))
    show(FILM, "f", ("light", "light"), ("rest", "rest"), ("lean", "tilt"), ("glint", "glint")); show(SEAM, "e", ("light", "light"))
    show(HALO, "g", **(dict(way(z["gv"], z["gball"]), wake=z["gwake"]) if "gv" in z else {}))
