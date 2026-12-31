"""Our own test place: a plain table, a stand-in laptop and mug, the lamp, the rainy window. Not part of what goes into the kitchen."""
import bpy, math
import numpy as np
from mathutils import Matrix, Vector
from common import film, look
from woman import pose


def mat(name, col, rough=.6, metal=0., emit=None, k=1.):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = k
    return m


def box(name, c, size, m, rot=None, bevel=.002):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.name = name; o.scale = size; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel: b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 3
    o.data.materials.append(m); M = Matrix(rot.tolist()).to_4x4() if rot is not None else Matrix(); M.translation = Vector(c); o.matrix_world = M; return o


def lens(t):
    p, l, _ = film.cam("kitchen", t); f = {True: lambda: np.linalg.norm(p - np.array([-.06, -.62, 1.15])), False: lambda: np.linalg.norm(p - np.array([.06, -.03, .98]))}[t > 8.3]()
    return dict(fstop=4.0 if t > 8.3 else 5.6, focus=float(f))


def build(sc, t, q):
    wood, alu, dark, wall = mat("S_wood", (.16, .085, .04), .45), mat("S_alu", (.09, .092, .097), .38, .9), mat("S_dark", (.012, .012, .013), .3), mat("S_wall", (.32, .29, .24), .85)
    box("S_table", (0, .03, .72), (1.4, .84, .04), wood); box("S_floor", (0, -1, -.01), (6, 6, .02), mat("S_floor", (.10, .075, .055), .6)); box("S_left", (-2.02, -1, 1.35), (.04, 6, 2.7), wall)
    box("S_right", (2.75, -1, 1.35), (.04, 6, 2.7), wall); box("S_back", (0, -3.6, 1.35), (6, .04, 2.7), wall); box("S_ceil", (0, -1, 2.62), (6, 6, .04), mat("S_ceil", (.52, .50, .46), .9))
    for x0, x1, z0, z1 in ((-2, -.75, 0, 2.7), (.75, 2.8, 0, 2.7), (-.75, .75, 0, .93), (-.75, .75, 2.1, 2.7)): box("S_wallw", ((x0 + x1) / 2, .47, (z0 + z1) / 2), (x1 - x0, .04, z1 - z0), wall, bevel=0)
    for x in (-.75, 0, .75): box("S_post", (x, .47, 1.52), (.05, .05, 1.2), wall)
    box("S_rail", (0, .47, 1.52), (1.5, .05, .045), wall); box("S_sill", (0, .39, .92), (1.6, .2, .03), wall)
    # laptop
    box("S_base", (0, -.155, .75225), (.356, .248, .0155), alu); box("S_keys", (0, -.1025, .75955), (.281, .1135, .0011), dark, bevel=.0003); R = np.stack([[1, 0, 0], pose.S_, pose.N_], 1); LID = bpy.data.objects.new("LID", None); sc.collection.objects.link(LID); LID.location = pose.HINGE; bpy.context.view_layer.update()
    for i in range(14):
        for j in range(5): box("S_key", (-.12825 + i * .01973, -.1485 + j * .019, .7599), (.0165, .0155, .0014), dark, bevel=.0005)
    l = box("S_lid", pose.lid(0, pose.LIDLEN / 2, .0032), (.356, pose.LIDLEN, .0058), alu, R)
    from common import post
    bpy.context.view_layer.update(); l.parent = LID; l.matrix_parent_inverse = LID.matrix_world.inverted(); post.put(sc, "kitchen", t, parent=LID)
    from woman import touch
    LID.rotation_euler = (math.radians(108) * touch.shut(t), 0, 0)
    bpy.ops.mesh.primitive_cylinder_add(radius=.040, depth=.09, vertices=64, location=(-.27, -.12, .785)); bpy.context.object.data.materials.append(mat("S_mug", (.45, .43, .38), .3)); m = bpy.context.object.modifiers.new("b", "BEVEL"); m.width = .004; m.segments = 3
    # lamp: shade 25 cm wide with a bulb; window: overcast city night
    def light(kind, name, loc, e, col, **k):
        d = bpy.data.lights.new(name, kind); d.energy = e; d.color = col
        for a, b in k.items(): setattr(d, a, b)
        o = bpy.data.objects.new(name, d); o.location = loc; sc.collection.objects.link(o); return o
    light("POINT", "L_lamp", (-.9, .2, 1.36), LAMP, (1.0, .64, .335), shadow_soft_size=.034)
    light("AREA", "L_hood", (-1.74, -.685, 1.505), 2.6, (1.0, .84, .60), size=.2, spread=math.radians(110))
    import os
    if float(os.environ.get("W_HALL", HALL)): h = light("AREA", "L_hall", (2.3, -3.3, 1.35), float(os.environ.get("W_HALL", HALL)), (1.0, .74, .50), shape="RECTANGLE", size=.75, size_y=1.9); h.rotation_euler = (math.radians(90), 0, math.radians(38)); h.visible_camera = False          # a door to the lit hall, behind the camera
    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=.125, radius2=.08, depth=.17, end_fill_type="NOTHING", location=(-.9, .2, 1.38)); sh = bpy.context.object; sh.name = "S_shade"; m = bpy.data.materials.new("S_shade"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o, tl, di, mx = (nt.nodes.new(x) for x in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfTranslucent", "ShaderNodeBsdfDiffuse", "ShaderNodeMixShader")); tl.inputs[0].default_value = (.80, .66, .46, 1); di.inputs[0].default_value = (.7, .6, .45, 1); mx.inputs[0].default_value = .5
    nt.links.new(tl.outputs[0], mx.inputs[1]); nt.links.new(di.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0]); sh.data.materials.append(m); bpy.ops.object.shade_smooth()
    w = light("AREA", "L_window", (0, .60, 1.53), WINDOW, (.50, .66, 1.0), shape="RECTANGLE", size=1.6, size_y=1.2); w.rotation_euler = (math.radians(90), 0, math.radians(180)); w.data.spread = math.radians(170)
    wd = sc.world or bpy.data.worlds.new("W"); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes["Background"].inputs[0].default_value = (.010, .011, .014, 1)


LAMP, WINDOW, HALL = 30., 44., 9.
