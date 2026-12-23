"""Studio helpers for plant pictures, on top of src/look.py: grey material, 3 m post, placing generated meshes, plain black silhouettes.
Only for looking at the work; the film never uses this file."""
import bpy, math, sys, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent
for q in (str(ROOT), str(ROOT / "src")):
    if q not in sys.path: sys.path.insert(0, q)
import look
from plants import geo
SUNWARD = math.radians(180 - 25)       # turn a plant by this and its front looks at the sun, as sails do in the film

def grey(v=.32, rough=.8, name="grey"):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (v, v, v, 1); b.inputs["Roughness"].default_value = rough; return m

def put(m, at=(0, 0, 0), turn=0.0, k=1.0, name="part", mats=None, tip=None):
    """Place a generated mesh. turn about z in radians; tip = (axis, angle) applied first."""
    n = max(int(m.mat.max()) + 1, 1); me = geo.to_blender(m, name, mats or [grey()] * n, uv=mats is not None, attrs=() if mats is None else None); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o.location = at; o.rotation_euler = (0, 0, turn); o.scale = (k, k, k); return o

def post(at, h=3.0):
    """A post with a dark ring at every metre and thin ones every 25 cm on the lowest metre."""
    parts, dark = [], []; w = .025; box = lambda z0, z1, r: geo.tube(np.array([[0, 0, z0], [0, 0, z1]], float), np.array([r, r]), 16, caps=(True, True))
    o = put(box(0, h, w), at, name="post", mats=[grey(.75, .6, "postlight")])
    for z in [.25, .5, .75] + list(np.arange(1, h + .01)): put(box(z - (.03 if z >= 1 else .008), z, w + .003), at, name="mark", mats=[grey(.03, .6, "postdark")])
    return o

def scene(size=80, exposure=0.0):
    sc = look.start(); look.sun(); look.sky(); look.ground(size); sc.view_settings.exposure = exposure; return sc

def silhouettes():
    """Everything plain black on white, for judging outlines."""
    sc = bpy.context.scene; m = bpy.data.materials.new("black"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e, o = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial"); e.inputs[0].default_value = (0, 0, 0, 1); nt.links.new(e.outputs[0], o.inputs[0]); sc.view_layers[0].material_override = m; g = bpy.data.objects.get("ground")
    if g: g.hide_render = True
    w = sc.world.node_tree; b = w.nodes["Background"]
    for l in list(b.inputs[0].links): w.links.remove(l)
    b.inputs[0].default_value = (1, 1, 1, 1); b.inputs[1].default_value = 1; sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
def args(): return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
