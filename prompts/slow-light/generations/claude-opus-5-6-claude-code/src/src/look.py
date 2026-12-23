"""Shared look-development light, camera and render settings, so every asset is judged in the film's own light.
Inside Blender:  import look; look.start(); ...make things...; look.camera((x,y,z),(tx,ty,tz), mm=50); look.shoot("look/alien/face.jpg", 900, 900, 48)"""
import bpy, math, os, pathlib, sys
from mathutils import Vector
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "src"))
import world
SUN_COLOR, SUN_STRENGTH = (1.0, 0.86, 0.70), 5.2
FILL = 1.7                     # how much stronger the sky is as light in the shade than as a thing to look at: eyes open up in the shade
def start(empty=True):
    if empty: bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; c = sc.cycles; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.02; c.use_denoising = True
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 8, 4, 4, 6, 24
    c.sample_clamp_indirect = 6; sc.render.threads_mode = "FIXED"; sc.render.threads = int(os.environ.get("SL_THREADS", 8))
    if os.environ.get("SL_DEVICE") == "GPU":
        import card
        card.at_render() if os.environ.get("SL_CARD") == "late" else card.pick()
        c.device = "GPU"; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_use_gpu = True
    else: c.device = "CPU"
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = 0.0; sc.unit_settings.system = "METRIC"; return sc
def sun(theta=world.SUN_NOW, strength=SUN_STRENGTH):
    bpy.ops.object.light_add(type="SUN"); o = bpy.context.object; o.name = "sun"; o.data.energy = strength; o.data.angle = math.radians(0.53); o.data.color = SUN_COLOR
    o.rotation_euler = Vector(world.sun_travel(theta)).to_track_quat("-Z", "Y").to_euler(); return o
def sky(strength=1.0):
    """The slow-light sky: bright by the sun, deep blue overhead, night over the mountains (+Y). Uses tex/sky.exr once the lead has made it."""
    w = bpy.data.worlds.new("sky"); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]; bg.inputs["Strength"].default_value = strength; f = ROOT / "tex" / "sky.exr"
    if f.exists():
        e = nt.nodes.new("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(str(f)); nt.links.new(e.outputs[0], bg.inputs[0])
        lp, v, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeMix"); v.name = "fill"; v.outputs[0].default_value = strength * FILL; mx.data_type = "FLOAT"; mx.inputs[2].default_value = strength; nt.links.new(lp.outputs["Is Diffuse Ray"], mx.inputs[0]); nt.links.new(v.outputs[0], mx.inputs[3]); nt.links.new(mx.outputs[0], bg.inputs["Strength"]); return w
    tc, dp, rp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeValToRGB"); dp.operation = "DOT_PRODUCT"; dp.inputs[1].default_value = tuple(world.to_sun())
    e = rp.color_ramp.elements; e[0].color = (.004, .007, .02, 1); e[1].position = .95; e[1].color = (.75, .85, 1.0, 1); e.new(.45).color = (.09, .17, .42, 1)
    nt.links.new(tc.outputs["Generated"], dp.inputs[0]); nt.links.new(dp.outputs["Value"], rp.inputs[0]); nt.links.new(rp.outputs[0], bg.inputs[0]); return w
def ground(size=60, z=0.0):
    """Pale dry clay, only a stand-in to judge assets on."""
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z)); o = bpy.context.object; o.name = "ground"; m = bpy.data.materials.new("clay"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .95
    tc, n, r, bp = (nt.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeValToRGB", "ShaderNodeBump")); n.inputs["Scale"].default_value = 3; n.inputs["Detail"].default_value = 12; r.color_ramp.elements[0].color = (.36, .30, .235, 1); r.color_ramp.elements[1].color = (.56, .49, .40, 1); bp.inputs["Strength"].default_value = .35; bp.inputs["Distance"].default_value = .03
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"]); nt.links.new(n.outputs["Fac"], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Base Color"]); nt.links.new(n.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"]); o.data.materials.append(m); return o
def camera(at, target, mm=50, f=None):
    bpy.ops.object.camera_add(location=at); o = bpy.context.object; o.rotation_euler = (Vector(target) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); o.data.lens = mm; o.data.clip_start = .01; o.data.clip_end = 20000
    if f: o.data.dof.use_dof = True; o.data.dof.focus_distance = (Vector(target) - Vector(at)).length; o.data.dof.aperture_fstop = f
    bpy.context.scene.camera = o; return o
def shoot(path, w=900, h=900, samples=48):
    sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.resolution_percentage = 100; sc.cycles.samples = samples; p = ROOT / path; p.parent.mkdir(parents=True, exist_ok=True)
    sc.render.image_settings.file_format = "JPEG" if p.suffix.lower() in (".jpg", ".jpeg") else "PNG"; sc.render.image_settings.quality = 92; sc.render.filepath = str(p); bpy.ops.render.render(write_still=True); print("picture", p)
