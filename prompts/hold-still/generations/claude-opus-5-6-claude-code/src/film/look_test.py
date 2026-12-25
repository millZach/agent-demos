import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math, look, film
from mathutils import Vector
A = dict(x.split("=") for x in sys.argv[sys.argv.index("--") + 1:]); az, el = float(A.get("az", 120)), float(A.get("el", 35)); out = A.get("out", "out/t.exr")
s = look.empty(); look.start(res=(960, 540), spp=64, noise=.03)
def mat(n, c, r=.8):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = r; return m
bpy.ops.mesh.primitive_plane_add(size=600); bpy.context.object.data.materials.append(mat("g", (.18, .18, .18)))
bpy.ops.mesh.primitive_cylinder_add(radius=3.9, depth=40, location=(0, 0, 20), vertices=96); bpy.context.object.data.materials.append(mat("t", (.22, .075, .035)))
for i, (a, c) in enumerate(((0, (.8, .8, .8)), (90, (.8, .1, .05)), (180, (.05, .3, .05)), (270, (.05, .1, .6)))):      # white north, red east, green south, blue west
    x, y = film.polar(a, 9); bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(x, y, 1)); bpy.context.object.data.materials.append(mat(f"b{i}", c, .4)); bpy.ops.object.shade_smooth()
look.sky(az=az, el=el, gain=float(A.get("gain", 1))); ca = float(A.get("cam", 155)); x, y = film.polar(ca, 26); look.camera((x, y, 3), (0, 0, 6), lens=24, fstop=None); look.render(os.path.abspath(out))
t = s.world.node_tree.nodes; print([ (n.bl_idname, [p for p in dir(n) if "density" in p or "scatter" in p]) for n in t if n.bl_idname == "ShaderNodeTexSky"])
