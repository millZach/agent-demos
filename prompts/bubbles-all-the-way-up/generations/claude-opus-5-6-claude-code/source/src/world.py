"""Shared measures, light and camera of "Bubbles All the Way Up". 1 unit = 1 metre. Everybody imports this, only the lead edits it.

CABIN FRAME: origin = middle of the soap bubble. -y = out through the round window, +y = into the cabin, +x = right, +z = up (as the camera sees it)."""
import bpy, math, os, sys, time
from mathutils import Vector, Matrix
from kit import G, material, spin, eddies
ROOT = os.environ.get("PLANCK", ".")

BUBBLE_R = .050                                              # soap bubble, hanging on the wire loop, towards the window
LOOP_C, LOOP_R = Vector((0, .0449, 0)), .022                 # wire loop: middle and inner radius, its axis is y
LIPS = Vector((0, .082, 0))                                  # middle of her pursed lips; she blows towards -y
WALL_IN, WALL_OUT, WIN_R = -.36, -.58, .42                   # inner face of the cabin wall, outer face of the hull, clear radius of the pane. Window middle: x = z = 0
FLANGE_IN, FLANGE_OUT = .52, .64                             # outer radius of the window's frame inside and outside: cabin and hull leave a hole of this size
PLANET_DIR, PLANET_D, PLANET_R = Vector((-.36, -1, .20)).normalized(), 7.4e4, 2.0e4      # looks 31 degrees wide from the window, 44 degrees beside VIEW
SUN_DIR = Vector((.96, -.17, .22)).normalized()              # points TO the sun: grazes the hull from the right
VIEW = Vector((.38, -1, -.12)).normalized()                  # the camera's way out: it sits at VIEW * distance
SUN = 14.

def setup(w=2560, h=1440, spp=128, exposure=0., bounces=24):
    """Cycles, one card (or the processor with CPU=1), denoiser, colours. exposure in stops"""
    sc = bpy.context.scene; r, c = sc.render, sc.cycles; r.engine = "CYCLES"
    if os.environ.get("CPU"): c.device = "CPU"; c.denoiser = "OPENIMAGEDENOISE"
    else:
        p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices()
        for d in p.devices: d.use = d.type == "OPTIX"
        c.device = "GPU"; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_use_gpu = True
    c.use_denoising = True; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .01; r.use_persistent_data = False; c.use_auto_tile = False          # pictures wider than 2048 would be drawn in tiles, and then a light-linked lamp can be missing completely (found by another film on 23 December)
    c.max_bounces = bounces; c.transmission_bounces = bounces; c.transparent_max_bounces = 48; c.glossy_bounces = 8; c.diffuse_bounces = 4; c.volume_bounces = 0
    c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 12
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = exposure
    if not sc.world: sc.world = bpy.data.worlds.new("space")
    if not sc.world.node_tree: sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1); return sc

def camera(at, look, lens=35, roll=0., fstop=None, focus=None, name="cam"):
    """fstop as on a real lens for this scale (1 unit = 1 m). focus = a point or a distance"""
    sc = bpy.context.scene; c = bpy.data.cameras.new(name); o = bpy.data.objects.new(name, c); sc.collection.objects.link(o); sc.camera = o; c.lens = lens; c.clip_start = 1e-4; c.clip_end = 1e6
    at, look = Vector(at), Vector(look); o.matrix_world = Matrix.Translation(at) @ (look - at).to_track_quat("-Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(math.radians(roll), 4, "Z")
    if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.focus_distance = focus if isinstance(focus, (int, float)) else (Vector(focus) - at).dot((look - at).normalized()); c.dof.aperture_blades = 0
    return o

def shoot(path, **kw):
    """renders to ROOT/path (.png or .jpg)"""
    sc = bpy.context.scene; path = path if os.path.isabs(path) else f"{ROOT}/{path}"; os.makedirs(os.path.dirname(path), exist_ok=True)
    sc.render.image_settings.file_format = "PNG" if path.endswith(".png") else "JPEG"; sc.render.image_settings.quality = 93; sc.render.filepath = path; t = time.time(); bpy.ops.render.render(write_still=True); print(f"SHOT {path} {time.time() - t:.1f} s", flush=True)

def load(name):
    """brings collection <name> from assets/<name>.blend, already in the cabin frame. Returns it, or None when it is not there yet"""
    f = f"{ROOT}/assets/{name}.blend"
    if not os.path.exists(f): print("NOT THERE YET:", f); return None
    with bpy.data.libraries.load(f, link=False) as (a, b): b.collections = [c for c in a.collections if c == name]
    c = b.collections[0]; bpy.context.scene.collection.children.link(c); return c

# ---------------------------------------------------------------- the giant, its ring and the sun
BELTS = [(0, (.16, .15, .16)), (.10, (.30, .27, .25)), (.18, (.47, .38, .29)), (.25, (.70, .58, .43)), (.31, (.42, .26, .16)), (.36, (.60, .40, .25)), (.41, (.83, .73, .57)), (.46, (.90, .84, .72)), (.50, (.86, .76, .60)),
         (.54, (.55, .32, .18)), (.59, (.38, .22, .14)), (.63, (.66, .47, .31)), (.68, (.88, .80, .66)), (.74, (.63, .55, .47)), (.80, (.44, .42, .42)), (.87, (.30, .33, .37)), (1, (.17, .20, .25))]
STORMS = [((.80, -.42, -.33), .20, 5.2), ((.35, -.86, .30), .10, -4.), ((-.45, -.80, -.38), .13, 4.4), ((.93, .1, .34), .09, -3.6), ((-.1, -.97, -.18), .07, 4.)]

def clouds(g, p):
    """swirling belts on a unit sphere -> colour, brightness 0 to 1. The soap film uses the same storms"""
    for c, r, a in STORMS: p = spin(g, p, Vector(c).normalized(), r, a)
    p = eddies(g, p, 5., 6., flat=2.2); p = eddies(g, p, 13., 5., flat=2.); s = g.v("MULTIPLY", p, (1, 1, 5))
    _, a = g.noise(s, 2.2, 4, .5); _, b = g.noise(s, 9., 7, .6); w = g.v("ADD", g.v("SCALE", g.v("SUBTRACT", a, (.5, .5, .5)), scale=.10), g.v("SCALE", g.v("SUBTRACT", b, (.5, .5, .5)), scale=.045))
    lat = g.sep(g.v("ADD", p, w))[2]; f = g.m("MULTIPLY_ADD", lat, .5, .5); col = g.ramp(f, BELTS, "EASE")
    fine, _ = g.noise(g.v("ADD", s, g.v("SCALE", w, scale=6.)), 26., 8, .62); col = g.mix(.55, col, g.ramp(fine, [(.28, .30), (.5, .52), (.74, .80)]), "SOFT_LIGHT"); return col, fine

def giant(sun=True):
    """the real planet with its ring, seen almost edge-on, outside the window; lights the cabin. Returns (planet, ring, sun)"""
    sc = bpy.context.scene; P = PLANET_DIR; side = P.cross(Vector((0, 0, 1))).normalized(); up = side.cross(P).normalized(); tip = math.radians(3.0)
    pole = (up * math.cos(tip) - P * math.sin(tip) + side * .17).normalized(); M = Matrix.Translation(P * PLANET_D) @ pole.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Scale(PLANET_R, 4)
    m, g = material("giant"); col, _ = clouds(g, g.coord()); lw = g.add("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .22
    col = g.mix(g.m("MULTIPLY", g.m("POWER", lw.outputs["Facing"], 3.), .55), col, (.62, .60, .56)); g.out(g.shader("ShaderNodeBsdfDiffuse", Color=col, Roughness=.3))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=1); s = bpy.context.object; s.name = "giant"; s.data.materials.append(m); s.matrix_world = M
    s.data.polygons.foreach_set("use_smooth", [True] * len(s.data.polygons))
    m, g = material("ring"); rad = g.v("LENGTH", g.coord()); n1, _ = g.noise(g.xyz(rad, 0, 0), 11., 9, .72); n2, _ = g.noise(g.xyz(rad, 3, 0), 90., 4, .7)
    den = g.ramp(g.m("ADD", g.m("MULTIPLY", n1, .75), g.m("MULTIPLY", n2, .25)), [(.36, .03), (.46, .55), (.56, .95), (.66, .70)]); gap = g.ramp(g.m("DIVIDE", rad, 2.6), [(.0, 0.), (.478, 0.), (.484, 1.), (.752, 1.), (.757, .02), (.775, .02), (.780, 1.), (.881, 1.), (.885, 0.)])
    a = g.add("ShaderNodeAddShader"); g.l.new(g.shader("ShaderNodeBsdfDiffuse", Color=(.90, .82, .70)), a.inputs[0]); g.l.new(g.shader("ShaderNodeBsdfTranslucent", Color=(.55, .50, .44)), a.inputs[1])
    x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], g.m("MULTIPLY", den, gap)); g.l.new(g.shader("ShaderNodeBsdfTransparent"), x.inputs[1]); g.l.new(a.outputs[0], x.inputs[2]); g.out(x.outputs[0])
    n = 1024; c = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]; me = bpy.data.meshes.new("ring"); me.from_pydata([(1.24 * a_, 1.24 * b_, 0) for a_, b_ in c] + [(2.31 * a_, 2.31 * b_, 0) for a_, b_ in c], [], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])
    r = bpy.data.objects.new("ring", me); me.materials.append(m); sc.collection.objects.link(r); r.matrix_world = M; l = None
    if sun:
        d = bpy.data.lights.new("sun", "SUN"); d.energy = SUN; d.angle = math.radians(.12); d.color = (1, .955, .89); l = bpy.data.objects.new("sun", d); sc.collection.objects.link(l); l.rotation_euler = (-SUN_DIR).to_track_quat("-Z", "Y").to_euler()
    return s, r, l

def still3_camera(d=.37, lens=35, fstop=5.6):
    """the girl behind the bubble. The focus lies on the front of the bubble"""
    return camera(VIEW * d, (0, .035, .012), lens, roll=-4, fstop=fstop, focus=(0, -.02, 0))

def still4_camera(d=19., lens=35):
    """the lit window in the hull: about 19.5 m wide, window about 115 pixels of 2560"""
    return camera(VIEW * d, (0, -.58, 0), lens, roll=-7)
