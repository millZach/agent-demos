"""Our own face (made by `face`), photographed once from the place of the brew, for the mirror image in the cup.  tools/b hands/portrait.py -- [size] [spp]     (2.6 GB: a normal job, not a light one)
-> hands/tex/face_smile.png and face_laugh.png (RGBA, plain sRGB). In head space: camera at (0, D, Z), looks along -y, up = z, half width HALF at the plane y = 0. dress.card() uses the same numbers."""
import math, os, sys
HERE = "/root/work/wideopen"; sys.path[:0] = [f"{HERE}/src", f"{HERE}/hands", f"{HERE}/face"]
import bpy, mathutils
import numpy as np
import look, parts
from dress import CARD

D, Z, HALF = CARD; a = look.args(); size = int(a[0]) if a else 1536; spp = int(a[1]) if len(a) > 1 else 64; look.empty(); face = parts.get("face"); h = face.load("final", who="us"); s = look.setup((size, size), spp); cam = look.camera(); cam.rotation_mode = "XYZ"
face.place(h, mathutils.Matrix.Identity(4)); h["o"]["shirt"].scale = (0, 0, 0); cam.location = (0, D, Z); cam.rotation_euler = mathutils.Vector((0, -1, 0)).to_track_quat("-Z", "Z").to_euler(); m = mathutils.Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0))); cam.rotation_euler = m.to_euler(); cam.data.angle = 2 * math.atan(HALF / D); cam.data.dof.use_dof = False


def lamp(name, p, to, size, e, col):
    l = bpy.data.lights.new(name, "AREA"); l.shape = "DISK"; l.size = size; l.energy = e; l.color = col; o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = p; o.rotation_euler = (mathutils.Vector(to) - mathutils.Vector(p)).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = o.visible_glossy = False; return o


w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; b = w.node_tree.nodes["Background"]; b.inputs[0].default_value = (1.0, .66, .38, 1); b.inputs[1].default_value = .13
lamp("brew", (.05, .34, -.02), (0, 0, -.02), .20, 1.0, (1, .74, .42)); lamp("side", (-.50, .30, .16), (0, 0, -.02), .30, 3.4, (1, .80, .56)); lamp("hole", (.15, -.7, .75), (0, -.05, .03), .5, 11, (1, .90, .74)); lamp("hole2", (-.5, -.6, .3), (0, -.05, .03), .5, 7, (1, .86, .66))
bpy.ops.mesh.primitive_circle_add(vertices=32, radius=.034, fill_type="NGON", location=(.05, .36, .12)); o = bpy.context.object; e = bpy.data.materials.new("catch"); e.use_nodes = True; n = e.node_tree.nodes; n.clear(); q = n.new("ShaderNodeEmission"); q.inputs[0].default_value = (1, .80, .48, 1); q.inputs[1].default_value = 9; k = n.new("ShaderNodeOutputMaterial"); e.node_tree.links.new(q.outputs[0], k.inputs[0]); o.data.materials.append(e); o.rotation_euler = (math.radians(90), 0, 0); o.visible_camera = o.visible_diffuse = o.visible_shadow = False
s.render.film_transparent = True; s.render.image_settings.file_format = "PNG"; s.render.image_settings.color_mode = "RGBA"; s.render.image_settings.color_depth = "16"; s.view_settings.view_transform = "Standard"; s.view_settings.look = "None"; s.view_settings.exposure = 0; s.view_settings.gamma = 1; s.use_nodes = False; s.render.use_compositing = False
EYES = (0, D, -.01)
c = h["o"]["brows"].data; r = np.empty(len(c.points), "f4"); c.points.foreach_get("radius", r); c.points.foreach_set("radius", r * .62)                     # thinner brows, a tone lighter: from below, in a dark brew, ours look stern
for n in c.materials[0].node_tree.nodes:
    if n.type == "VALTORGB":
        for e in n.color_ramp.elements:
            e.color = [min(1, 2.8 * x + .025) for x in e.color[:3]] + [1]
FACES = dict(
    smile=dict(close=.06, smile_r=1.08, smile_l=1.01, teeth=.70, cover=.58, jaw=.09, brow_r=.50, brow_l=.46, worry=.36, wide=.25),
    laugh=dict(smile_r=.98, smile_l=.90, teeth=.66, cover=.55, jaw=.14, brow_r=.52, brow_l=.47, worry=.30, wide=.18),
    a=dict(close=.20, smile_r=.92, smile_l=.85, teeth=.60, cover=.62, jaw=.03, brow_r=.46, brow_l=.42, wide=.12, squint=.06),
    b=dict(close=.05, smile_r=1.04, smile_l=.95, teeth=.72, cover=.60, jaw=.09, brow_r=.60, brow_l=.54, wide=.26))
for name in os.environ.get("FACES", "smile,laugh").split(","):
    face.pose(h, FACES[name], EYES); look.shoot(f"{HERE}/hands/tex/face_{name}.png"); os.system(f"cd {HERE}; py/bin/python -c \"from PIL import Image; a=Image.open('hands/tex/face_{name}.png').convert('RGBA'); b=Image.new('RGBA', a.size, (60,40,20,255)); b.alpha_composite(a); b.convert('RGB').resize((1024,1024)).save('look/hands/portrait_{name}.jpg', quality=93)\"")
