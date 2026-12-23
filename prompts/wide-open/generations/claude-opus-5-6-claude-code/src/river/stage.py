"""A plain stand-in for the maloca and the people, to judge the light and the view in. Not part of the film."""
import math
import bpy, bmesh, mathutils
import numpy as np


def _mat(name, col, rough=.6, sss=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (.012, .005, .003); b.inputs["Subsurface Scale"].default_value = 1
    return m


def _stick(bm, a, b, r):
    a, b = mathutils.Vector(a), mathutils.Vector(b); d = b - a; m = mathutils.Matrix.Translation((a + b) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=r, radius2=r, depth=d.length, matrix=m)


def _obj(name, bm, mat, smooth=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if smooth:
        me.shade_smooth()
    return o


def build(people=True):
    wood, thatch, skin, cloth = _mat("st_wood", (.16, .085, .042)), _mat("st_thatch", (.30, .20, .09), .8), _mat("st_skin", (.42, .235, .15), .45, .3), _mat("st_cloth", (.62, .56, .46), .9)
    P = lambda r, a, z: (r * math.sin(math.radians(a)), r * math.cos(math.radians(a)), z)
    bm = bmesh.new()
    for k in range(28):
        a = k * 360 / 28; _stick(bm, P(.75, a, 8.4), P(8.2, a, 2.2), .055)
    for r in np.arange(1.3, 8.2, .62):
        z = 8.4 - (r - .75) / 7.45 * 6.2 + .06; pts = [P(r, a, z) for a in range(0, 361, 6)]
        for i in range(60):
            _stick(bm, pts[i], pts[i + 1], .02)
    for k in range(8):
        a = 22.5 + 45 * k; _stick(bm, P(4.4, a, 0), P(4.4, a, 5.4), .11)
    for k in range(14):
        a = (k + .5) * 360 / 14; _stick(bm, P(6.8, a, -1.2), P(6.8, a, 3.4), .085)
    _obj("st_frame", bm, wood)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=84, radius1=8.45, radius2=.75, depth=6.45, matrix=mathutils.Matrix.Translation((0, 0, 5.34))); o = _obj("st_thatch", bm, thatch)
    md = o.modifiers.new("t", "SOLIDIFY"); md.thickness = .22; md.offset = 1
    bm = bmesh.new()
    for i in range(-37, 37):
        x = i * .2 + .1; h = math.sqrt(max(0, 7.4 ** 2 - x * x))
        if h > .1:
            bmesh.ops.create_cube(bm, size=1, matrix=mathutils.Matrix.Translation((x, 0, -.02)) @ mathutils.Matrix.Diagonal((.194, 2 * h, .04, 1)))
    _obj("st_floor", bm, wood)
    if people:
        b1, b2 = bmesh.new(), bmesh.new()
        for k in range(1, 10):
            a = math.radians(-90 + 36 * k); x, y = 1.85 * math.cos(a), 1.85 + 1.85 * math.sin(a)
            bmesh.ops.create_uvsphere(b1, u_segments=32, v_segments=20, radius=.105, matrix=mathutils.Matrix.Translation((x, y, .78)) @ mathutils.Matrix.Diagonal((.82, .95, 1.2, 1)))
            bmesh.ops.create_uvsphere(b2, u_segments=32, v_segments=20, radius=.24, matrix=mathutils.Matrix.Translation((x, y, .38)) @ mathutils.Matrix.Diagonal((.95, .7, 1.2, 1)))
            bmesh.ops.create_uvsphere(b2, u_segments=32, v_segments=20, radius=.40, matrix=mathutils.Matrix.Translation((x, y, .09)) @ mathutils.Matrix.Diagonal((1, .8, .28, 1)))
        _obj("st_heads", b1, skin, True); _obj("st_bodies", b2, cloth, True)
