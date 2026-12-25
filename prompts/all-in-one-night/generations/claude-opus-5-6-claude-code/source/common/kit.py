"""Shared Blender code. import sys; sys.path.insert(0, "/root/work/christmas/common"); from kit import *"""
import bpy, math, sys, os, numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import law
from law import *
def clean():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.fps = FPS; s.frame_start = 0; s.frame_end = NF - 1; return s
def coll(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    p = parent or bpy.context.scene.collection
    if c.name not in p.children: p.children.link(c)
    return c
def mesh(name, V, F, c, mat=None, smooth=True, uv=None):
    m = bpy.data.meshes.new(name); m.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F]); m.validate(); m.update()
    if smooth: m.polygons.foreach_set("use_smooth", [True] * len(m.polygons))
    if mat: m.materials.append(mat)
    o = bpy.data.objects.new(name, m); c.objects.link(o); return o
def quads(name, V, quad, c, mat=None, smooth=True):
    """fast mesh from numpy arrays: V (n,3), quad (m,4) or (m,3)"""
    V = np.asarray(V, np.float32); Q = np.asarray(quad, np.int32); k = Q.shape[1]; m = bpy.data.meshes.new(name)
    m.vertices.add(len(V)); m.vertices.foreach_set("co", V.ravel()); m.loops.add(Q.size); m.loops.foreach_set("vertex_index", Q.ravel())
    m.polygons.add(len(Q)); m.polygons.foreach_set("loop_start", np.arange(0, Q.size, k, dtype=np.int32)); m.update(calc_edges=True)
    m.polygons.foreach_set("use_smooth", np.full(len(Q), smooth)); 
    if mat: m.materials.append(mat)
    o = bpy.data.objects.new(name, m); c.objects.link(o); return o
def ball(name, r, c, mat=None, seg=96, rings=64, loc=(0, 0, 0)):
    u = np.linspace(0, 2 * np.pi, seg, endpoint=False); v = np.linspace(0, np.pi, rings + 1)
    V = np.stack([np.outer(np.sin(v), np.cos(u)), np.outer(np.sin(v), np.sin(u)), np.outer(np.cos(v), np.ones(seg))], -1).reshape(-1, 3) * r
    i, j = np.meshgrid(np.arange(rings), np.arange(seg), indexing="ij"); a = i * seg + j; b = i * seg + (j + 1) % seg
    o = quads(name, V, np.stack([a, a + seg, b + seg, b], -1).reshape(-1, 4), c, mat); o.location = loc; return o
def tube(name, P, r, c, mat=None, sides=10):
    P = np.asarray(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12; n = np.cross(T[0], [0.3, 0.2, 0.93]); V = []; r = np.broadcast_to(r, len(P))
    for p, t, q in zip(P, T, r):
        n = n - t * (n @ t); n /= np.linalg.norm(n) + 1e-12; b = np.cross(t, n); a = np.linspace(0, 2 * np.pi, sides, endpoint=False); V.append(p + q * (np.outer(np.cos(a), n) + np.outer(np.sin(a), b)))
    i, j = np.meshgrid(np.arange(len(P) - 1), np.arange(sides), indexing="ij"); a = i * sides + j; b = i * sides + (j + 1) % sides
    return quads(name, np.concatenate(V), np.stack([a, b, b + sides, a + sides], -1).reshape(-1, 4), c, mat)
class N:
    """short way to write node materials: n = N("name"); x = n("ShaderNodeTexNoise", Scale=4); n.out(shader)"""
    def __init__(s, name, kind="mat"):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear()
    def __call__(s, typ, _set=None, **kw):
        q = s.t.nodes.new(typ if typ.startswith("ShaderNode") else "ShaderNode" + typ)
        for k, v in (_set or {}).items(): setattr(q, k, v)
        for k, v in kw.items(): s.put(q, k.replace("_", " "), v)
        return q
    def put(s, q, key, v):
        i = q.inputs[int(key[1:])] if key[0] == "i" and key[1:].isdigit() else q.inputs[key]
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
        elif isinstance(v, bpy.types.Node): s.t.links.new(v.outputs[0], i)
        else: i.default_value = (*v, 1.0) if hasattr(v, "__len__") and len(v) == 3 and i.type == "RGBA" else v
    def math(s, op, a, b=0.0, clamp=False): q = s("Math", dict(operation=op, use_clamp=clamp), i0=a, i1=b); return q.outputs[0]
    def ramp(s, fac, stops, interp="LINEAR"):
        q = s("ValToRGB"); s.put(q, "Fac", fac); q.color_ramp.interpolation = interp; e = q.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for x, (p, c) in zip(e, stops): x.position = p; x.color = (*c, 1) if hasattr(c, "__len__") else (c, c, c, 1)
        return q.outputs[0]
    def image(s, path, space="sRGB", vec=None):
        q = s("TexImage"); q.image = bpy.data.images.load(path, check_existing=True); q.image.colorspace_settings.name = space
        if vec is not None: s.put(q, "Vector", vec)
        return q
    def out(s, sh, disp=None):
        o = s("OutputMaterial"); s.put(o, "Surface", sh)
        if disp is not None: s.put(o, "Displacement", disp)
        return s.m
def pbr(name, col=(.5, .5, .5), rough=.5, metal=0.0, **kw):
    n = N(name); return n.out(n("BsdfPrincipled", None, Base_Color=col, Roughness=rough, Metallic=metal, **kw))
def key(o, path, pairs, idx=-1, interp="BEZIER"):
    """animate: key(obj, "location", [(second, value), ...], idx=2). Also works on lamp data ("energy") and node sockets ("default_value")."""
    for t, v in pairs:
        if idx >= 0: getattr(o, path)[idx] = v
        else: setattr(o, path, v)
        o.keyframe_insert(path, index=idx, frame=t * FPS)
def lamp(name, c, loc, watt, col=(1, 1, 1), size=.02, kind="POINT"):
    d = bpy.data.lights.new(name, kind); d.energy = watt; d.color = col; o = bpy.data.objects.new(name, d); o.location = loc; c.objects.link(o)
    if kind in ("POINT", "SPOT"): d.shadow_soft_size = size
    return o
def dome_material(name, build):
    """sky painted on the inside of the globe: seen only from inside, clear from outside. build(n, dir) returns (colour socket or rgb, strength);
    dir is the socket with the direction from the globe centre, in the globe's own axes (x right, y away from the viewer, z up)"""
    n = N(name); tc = n("TexCoord"); d = n("VectorMath", dict(operation="NORMALIZE"), i0=tc.outputs["Object"]).outputs[0]
    col, st = build(n, d); e = n("Emission", None, Color=col, Strength=st)
    return n.out(n("MixShader", None, Fac=n("NewGeometry").outputs["Backfacing"], i1=n("BsdfTransparent"), i2=e))
def glass_material(name="globe glass", frost=1.0):
    n = N(name); g = n("NewGeometry"); tc = n("TexCoord"); ob = tc.outputs["Object"]
    wav = n("TexNoise", None, Vector=ob, Scale=3.2, Detail=1.5); b = n("Bump", None, Height=wav.outputs[0], Strength=.10, Distance=.02)
    lw = n("Fresnel", None, IOR=1.33, Normal=b.outputs[0]).outputs[0]
    gl = n("BsdfAnisotropic" if False else "BsdfGlossy", None, Roughness=.015, Normal=b.outputs[0], Color=(1, 1, 1))
    fl = n("Value"); key(fl.outputs[0], "default_value", [(T_STAR + .2, 1.0), (T_BOTTOM, .22)]); vl = Vector((.55, -.65, .60)).normalized(); up_ = n("VectorMath", dict(operation="DOT_PRODUCT"), i0=tc.outputs["Reflection"], i1=tuple(vl)).outputs["Value"]
    gl = n("AddShader", None, i0=gl, i1=n("Emission", None, Color=(.17, .23, .34), Strength=n.math("MULTIPLY", fl.outputs[0], n("MapRange", dict(interpolation_type="SMOOTHERSTEP"), Value=up_, i1=-.75, i2=1.0, i3=0.0, i4=1.15).outputs[0])))      # soft night sky mirrored in the glass
    clear = n("MixShader", None, Fac=n.math("MULTIPLY", lw, n.math("SUBTRACT", 1.0, g.outputs["Backfacing"])), i1=n("BsdfTransparent", None, Color=(.985, .99, .985)), i2=gl)
    z = n("SeparateXYZ", None, Vector=ob).outputs[2]; f1 = n("TexNoise", None, Vector=ob, Scale=9, Detail=9, Roughness=.7).outputs[0]; f2 = n("TexVoronoi", dict(feature="DISTANCE_TO_EDGE"), Vector=ob, Scale=38).outputs[0]
    h = n.math("ADD", n.math("MULTIPLY", z, 1.55), n.math("MULTIPLY", n.math("SUBTRACT", f1, .5), .85)); m = n.ramp(h, [(.93, 0.0), (1.16 if False else 1.0, 1.0)])
    fr = n.math("MULTIPLY", n.math("MULTIPLY", m, n.math("ADD", .72, n.math("MULTIPLY", f2, .6))), frost, True)
    white = n("AddShader", None, i0=n("BsdfDiffuse", None, Color=(.40, .42, .45), Roughness=.6), i1=n("BsdfTranslucent", None, Color=(.38, .41, .45)))
    return n.out(n("MixShader", None, Fac=fr, i1=clear, i2=white))
def globe_shell(name, c, loc=(0, 0, 0), r=R):
    """glass, brass cap, ring and hook. Returns an empty that carries them"""
    e = bpy.data.objects.new(name, None); c.objects.link(e); e.location = loc
    gm = bpy.data.materials.get("globe glass") or glass_material(); br = bpy.data.materials.get("globe brass") or brass()
    g = ball(name + " glass", r, c, gm, 128, 80); prof = [(0, .185), (.05, .183), (.115, .172), (.150, .150), (.158, .128), (.150, .118), (.158, .108), (.150, .098), (.158, .088), (.152, .078), (.170, .030), (.182, -.012), (.176, -.016), (.16, .02)]
    a = np.linspace(0, 2 * np.pi, 72, endpoint=False); s = r / .8; V = []
    for j, (q, h) in enumerate(prof): w = 1 + (.035 * np.cos(a * 24) if 3 <= j <= 9 else 0 * a); V.append(np.stack([q * w * np.cos(a), q * w * np.sin(a), 0 * a + h + .775], -1) * s)
    i, j = np.meshgrid(np.arange(len(prof) - 1), np.arange(72), indexing="ij"); x = i * 72 + j; y = i * 72 + (j + 1) % 72
    cap = quads(name + " cap", np.concatenate(V), np.stack([x, x + 72, y + 72, y], -1).reshape(-1, 4), c, br)
    b = np.linspace(-.25, np.pi + .25, 40); ring = tube(name + " ring", np.stack([.085 * np.cos(b), 0 * b, .955 + .085 * np.sin(b)], -1) * s, .011 * s, c, br)
    for o in (g, cap, ring): o.parent = e
    return e
def brass(name="globe brass"):
    n = N(name); ob = n("TexCoord").outputs["Object"]; a = n("TexNoise", None, Vector=ob, Scale=14, Detail=8, Roughness=.65).outputs[0]
    sc = n("TexNoise", None, Vector=n("Mapping", None, Vector=ob, Scale=(6, 90, 60), Rotation=(.5, .3, .8)), Scale=6, Detail=4).outputs[0]
    ro = n.math("ADD", n.math("MULTIPLY", a, .35), n.math("MULTIPLY", n.ramp(sc, [(.56, 0.0), (.64, 1.0)]), .25))
    return n.out(n("BsdfPrincipled", None, Base_Color=n.ramp(a, [(.3, (.28, .15, .045)), (.62, (.80, .52, .19))]), Metallic=1.0, Roughness=ro, Normal=n("Bump", None, Height=sc, Strength=.05).outputs[0]))
def film_camera(s, w=2560, h=1440, frames=None):
    d = bpy.data.cameras.new("film"); d.lens = LENS; d.sensor_width = SENSOR; d.clip_start = .02; d.clip_end = 6000; o = bpy.data.objects.new("film", d); s.collection.objects.link(o); s.camera = o; o.rotation_mode = "QUATERNION"
    s.render.resolution_x = w; s.render.resolution_y = h; last = None
    for f in (frames if frames is not None else range(-1, NF + 1)):
        p, q = camera(f); M = Matrix(look(p, q).tolist()).to_quaternion()
        if last and last.dot(M) < 0: M.negate()
        last = M.copy(); o.location = p; o.rotation_quaternion = M; o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f)
    return o
def tame(limit=9000):
    """big meshes whose material only glows a little are not sorted as lamps: millions of glowing faces made the start take minutes. They still glow for the eye and by chance hits"""
    n = {}
    for o in bpy.data.objects:
        if o.type == "MESH":
            for m in {x for x in o.data.materials if x}: n[m] = n.get(m, 0) + len(o.data.polygons)
    q = [m.name for m, v in n.items() if v > limit and "bulb glass" not in m.name and not setattr(m.cycles, "emission_sampling", "NONE")]; print("not sorted as lamps:", len(q), "materials"); return q
def skyshine():
    """brass and other metal outside the globes mirrors a soft night sky. The lamp that stands for that sky is hidden from mirrors, because it drew a hard edge into the glass"""
    use = set()
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith(("globe ", "extra globe", "hook")): use |= {x for x in o.data.materials if x}
    for c in bpy.data.collections:
        if c.name.split(".")[0] in ("STAR", "RIDGE", "LIGHTS"):
            for o in c.all_objects:
                if o.type == "MESH": use |= {x for x in o.data.materials if x}
    done = 0; vl = Vector((.55, -.65, .60)).normalized()
    for m in use:
        if not m.use_nodes or m.get("skyshine"): continue
        t = m.node_tree; hit = False
        for p in [x for x in t.nodes if x.type == "BSDF_PRINCIPLED"]:
            me = p.inputs["Metallic"]
            if not me.is_linked and me.default_value < .4: continue
            q = t.nodes.new; L = t.links.new; tc = q("ShaderNodeTexCoord"); d = q("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"; L(tc.outputs["Reflection"], d.inputs[0]); d.inputs[1].default_value = vl
            r = q("ShaderNodeMapRange"); r.interpolation_type = "SMOOTHERSTEP"; L(d.outputs["Value"], r.inputs["Value"]); r.inputs["From Min"].default_value = -.75; r.inputs["From Max"].default_value = 1.0; r.inputs["To Max"].default_value = 1.15
            f = q("ShaderNodeValue"); key(f.outputs[0], "default_value", [(T_STAR + .2, 1.0), (T_BOTTOM, .22)]); a1 = q("ShaderNodeMath"); a1.operation = "MULTIPLY"; L(r.outputs[0], a1.inputs[0]); L(f.outputs[0], a1.inputs[1]); a2 = q("ShaderNodeMath"); a2.operation = "MULTIPLY"; L(a1.outputs[0], a2.inputs[0]); (L(me.links[0].from_socket, a2.inputs[1]) if me.is_linked else setattr(a2.inputs[1], "default_value", me.default_value))
            c = q("ShaderNodeMixRGB"); c.blend_type = "MULTIPLY"; c.inputs[0].default_value = 1.0; b = p.inputs["Base Color"]; (L(b.links[0].from_socket, c.inputs[1]) if b.is_linked else setattr(c.inputs[1], "default_value", b.default_value[:])); c.inputs[2].default_value = (.17, .23, .34, 1)
            e = q("ShaderNodeEmission"); L(c.outputs[0], e.inputs["Color"]); L(a2.outputs[0], e.inputs["Strength"]); ad = q("ShaderNodeAddShader"); to = [l.to_socket for l in p.outputs[0].links]; L(p.outputs[0], ad.inputs[0]); L(e.outputs[0], ad.inputs[1]); [L(ad.outputs[0], x) for x in to]; hit = True
        if hit: m["skyshine"] = 1; m.cycles.emission_sampling = "NONE"; done += 1
    print("metal that mirrors the night sky:", done, "materials")
def cycles(s, samples=128, blur=True, denoise=True, noise=.02):
    skyshine(); tame(); s.render.engine = "CYCLES"; c = s.cycles; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = noise; c.use_animated_seed = True
    c.max_bounces = 8; c.diffuse_bounces = 3; c.glossy_bounces = 4; c.transmission_bounces = 6; c.transparent_max_bounces = 24; c.volume_bounces = 0; c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 6
    c.use_denoising = denoise; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_use_gpu = True; s.render.use_motion_blur = blur; s.render.motion_blur_shutter = .75
    s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"; s.render.use_persistent_data = True
    p = bpy.context.preferences.addons["cycles"].preferences
    try:
        p.compute_device_type = "OPTIX"; p.get_devices(); [setattr(d, "use", d.type == "OPTIX") for d in p.devices]; c.device = "GPU" if any(d.use for d in p.devices) else "CPU"
    except Exception as e: print("no card", e); c.device = "CPU"
def moonlight(s, c=None):
    """the outside light before second 36: low cold moon from the left of the final view, dim blue sky"""
    c = c or s.collection; d = bpy.data.lights.new("moon key", "SUN"); d.energy = 1.25; d.color = (.62, .76, 1.0); d.angle = .03; o = bpy.data.objects.new("moon key", d); c.objects.link(o)
    v = Vector((-.80, -.42, .52)).normalized(); o.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
    o.visible_glossy = False; key(d, "energy", [(T_STAR + .2, 1.25), (T_BOTTOM, .30)])          # the eye gets used to the lit tree
    f_ = bpy.data.lights.new("sky fill", "SUN"); f_.energy = 1.0; f_.color = (.50, .68, 1.0); f_.angle = 2.6; q_ = bpy.data.objects.new("sky fill", f_); c.objects.link(q_); q_.rotation_euler = Vector((.55, -.65, .60)).normalized().to_track_quat("Z", "Y").to_euler(); q_.visible_glossy = False; key(f_, "energy", [(T_STAR + .2, 1.0), (T_BOTTOM, .32)])          # its mirror image had a hard edge across the sky in every globe: the glass now has a soft one of its own
    w = bpy.data.worlds.new("night"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.008, .015, .034, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.0; return o
def bring(blend, name):
    """append one collection from a file and return it (not linked anywhere yet)"""
    with bpy.data.libraries.load(blend, link=False) as (a, b):
        assert name in a.collections, (blend, name, a.collections[:]); b.collections = [name]
    return b.collections[0]
def place_world(k, blend, parent):
    """put collection WORLD of a world file into globe k"""
    src = bring(blend, "WORLD"); src.name = "W " + WORLDS[k]; parent.children.link(src); e = bpy.data.objects.new("at " + WORLDS[k], None); parent.objects.link(e); e.location = GLOBES[k]; e.rotation_euler = (0, 0, az(k) + math.pi / 2)
    for o in src.all_objects:
        if o.parent is None: o.parent = e
    globe_shell("globe " + WORLDS[k], parent, GLOBES[k]).rotation_euler = e.rotation_euler; return e
def instancer(name, P, Rm, sc, var, source, c, extra=None):
    """points with their own rotation (n,3,3), size and kind, turned into instances of the objects in collection `source` (alphabetical). extra: {name: float array}, read in the material as an INSTANCER attribute"""
    e = np.array([Matrix(m.tolist()).to_euler("XYZ")[:] for m in Rm], np.float32); me = bpy.data.meshes.new(name); me.vertices.add(len(P)); me.vertices.foreach_set("co", np.asarray(P, np.float32).ravel())
    for nm, ty, da, k_ in [("rot", "FLOAT_VECTOR", e, "vector"), ("size", "FLOAT", np.asarray(sc, np.float32), "value"), ("kind", "INT", np.asarray(var, np.int32), "value")] + [(n, "FLOAT", np.asarray(v, np.float32), "value") for n, v in (extra or {}).items()]: me.attributes.new(nm, ty, "POINT").data.foreach_set(k_, da.ravel())
    o = bpy.data.objects.new(name, me); c.objects.link(o); g = bpy.data.node_groups.new(name, "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    q = lambda t: g.nodes.new(t); i, u, ci, io = q("NodeGroupInput"), q("NodeGroupOutput"), q("GeometryNodeCollectionInfo"), q("GeometryNodeInstanceOnPoints"); ci.inputs["Collection"].default_value = source; ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True; L = g.links.new
    def at(nm, ty): a = q("GeometryNodeInputNamedAttribute"); a.data_type = ty; a.inputs["Name"].default_value = nm; return a.outputs["Attribute"]
    er = q("FunctionNodeEulerToRotation"); L(at("rot", "FLOAT_VECTOR"), er.inputs[0]); L(er.outputs[0], io.inputs["Rotation"]); L(at("size", "FLOAT"), io.inputs["Scale"]); L(at("kind", "INT"), io.inputs["Instance Index"]); io.inputs["Pick Instance"].default_value = True
    L(i.outputs[0], io.inputs["Points"]); L(ci.outputs[0], io.inputs["Instance"]); L(io.outputs[0], u.inputs[0]); m = o.modifiers.new("i", "NODES"); m.node_group = g; return o
def frames(Z, X=None):
    """rotation matrices with the given z axis"""
    Z = Z / np.linalg.norm(Z, axis=-1, keepdims=True); X = np.cross(np.where(np.abs(Z[:, 2:]) > .95, [[1.0, 0, 0]], [[0, 0, 1.0]]), Z) if X is None else X; X = X - Z * (X * Z).sum(-1, keepdims=True); X = X / np.linalg.norm(X, axis=-1, keepdims=True); return np.stack([X, np.cross(Z, X), Z], 2)
def args(**d):
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for i in range(0, len(a) - 1, 2): d[a[i].lstrip("-")] = a[i + 1]
    return d
def glow(s, strength=.22, size=.35, threshold=1.6):
    """the soft light a real lens gives around bright points, made in scene light before the film look"""
    g = bpy.data.node_groups.new("lens glow", "CompositorNodeTree"); g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); r = g.nodes.new("CompositorNodeRLayers"); b = g.nodes.new("CompositorNodeGlare"); o = g.nodes.new("NodeGroupOutput"); r.scene = s
    for k, v in (("Type", "Bloom"), ("Quality", "High"), ("Threshold", threshold), ("Smoothness", .4), ("Strength", strength), ("Size", size), ("Saturation", 1.0), ("Clamp", True), ("Maximum", 30.0)):
        if k in b.inputs:
            try: b.inputs[k].default_value = v
            except Exception as e: print("glow", k, e)
    g.links.new(r.outputs["Image"], b.inputs["Image"]); g.links.new(b.outputs["Image"], o.inputs[0]); s.compositing_node_group = g; s.render.use_compositing = True
    try: s.render.compositor_device = "GPU"
    except Exception as e: print(e)
