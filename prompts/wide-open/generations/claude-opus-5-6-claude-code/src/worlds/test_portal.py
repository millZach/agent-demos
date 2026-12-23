import sys, time, math; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/worlds"]
import bpy, look, wkit as kit
from mathutils import Matrix, Vector
import numpy as np
look.empty()
def mat(name, c, r=.5):
    m = bpy.data.materials.new(name); b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = r; return m
rng = np.random.default_rng(1)
for n, (c1, c2, az) in {1: ((.1, .5, .8), (.9, .5, .3), 40), 2: ((.9, .4, .3), (.95, .9, .8), -60), 3: ((.2, .6, .3), (.6, .7, 1), 20)}.items():
    col = kit.collection(f"w{n}"); kit.sky(n, col, [(-1, c1), (-.02, c2), (.05, c2), (1, c1)], 1.0); kit.sun(n, col, az, 35)
    bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, -2)); o = bpy.context.object; bpy.context.scene.collection.objects.unlink(o); col.objects.link(o); o.data.materials.append(mat(f"g{n}", (.8, .8, .8)))
    bpy.ops.mesh.primitive_cube_add(size=1); q = bpy.context.object; me = q.data; bpy.data.objects.remove(q); me.materials.append(mat(f"c{n}", c1))
    for k in range(60):
        o = bpy.data.objects.new("c", me); col.objects.link(o); o.location = (rng.uniform(-15, 15), rng.uniform(3, 60), rng.uniform(-2, 4)); o.scale = [rng.uniform(.4, 1.5)] * 3; o.rotation_euler = rng.uniform(0, 3, 3)
    kit.put(n, col)
bpy.context.scene.world = bpy.data.worlds.new("w"); bpy.context.scene.world.color = (0, 0, 0)
# sun calibration patches: a Blender sun of 4 far from everything
s = look.setup((640, 360), 32); cam = look.camera(); cam.data.lens = 18 / math.tan(math.radians(76) / 2)
def view(m):
    r = m @ Matrix.Rotation(math.pi / 2, 4, "X"); cam.location = r.to_translation(); cam.rotation_quaternion = r.to_quaternion()
def shot(name):
    look.shoot(f"look/worlds/test/{name}.png"); bpy.data.images.load(f"/root/work/wideopen/look/worlds/test/{name}.png", check_existing=False)
s.render.image_settings.file_format = "PNG"
# the window: a bumpy curved sheet, to prove that its shape does not matter
A = kit.pose((0, 6, 0), 10, 5, 0); B = kit.at(1, kit.pose((0, 0, 0)))
w = bpy.data.objects.new("window", None)
bpy.ops.mesh.primitive_uv_sphere_add(radius=2.5, segments=64, ring_count=32); w = bpy.context.object; w.matrix_world = A @ Matrix.Diagonal((1, .25, 1, 1)); 
for f in w.data.polygons: f.use_smooth = True
X = kit.jump(A, B); w.data.materials.append(kit.window_material("win", X))
view(kit.pose((0, 0, 0), 5)); shot("a_far")
P0 = A @ Matrix.Translation((0, -.70, 0)); view(P0); shot("b_before"); view(X @ P0); shot("c_after_noportal")
view(kit.at(2, kit.pose((0, 0, 0)))); shot("d_world2")
# half world, half petal tissue, through object attributes
m = bpy.data.materials.new("petal"); nt = m.node_tree; nt.nodes.clear(); p = kit.portal(nt); mix = nt.nodes.new("ShaderNodeMixShader"); t = nt.nodes.new("ShaderNodeBsdfTranslucent"); t.inputs[0].default_value = (.9, .2, .5, 1)
nt.links.new(p, mix.inputs[1]); nt.links.new(t.outputs[0], mix.inputs[2]); no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 3; r = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(no.outputs[0], r.inputs[0]); r.color_ramp.elements[0].position = .5; r.color_ramp.elements[1].position = .55
nt.links.new(r.outputs[0], mix.inputs[0]); o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(mix.outputs[0], o.inputs[0])
w.data.materials[0] = m
import random
for k in range(40):
    o = bpy.data.objects.new("p", w.data); s.collection.objects.link(o); o.location = (random.Random(k).uniform(-9, 9), 9 + .02 * k, random.Random(k + 99).uniform(-5, 5)); o.scale = (.5, .08, .5); bpy.context.view_layer.update(); kit.aim_window(o, kit.jump(o.matrix_world.copy().normalized() if 0 else Matrix.Translation(o.location), kit.at(1 + k % 3, kit.pose((k % 7 - 3, 0, 0)))))
kit.aim_window(w, X); view(kit.pose((0, 0, 0), 0)); shot("e_many")
s.render.resolution_x, s.render.resolution_y = 2560, 1440; s.cycles.samples = 64; look.shoot("look/worlds/test/f_big.jpg")
view(kit.at(1, kit.pose((0, 0, 0)))); look.shoot("look/worlds/test/g_big_world.jpg")
