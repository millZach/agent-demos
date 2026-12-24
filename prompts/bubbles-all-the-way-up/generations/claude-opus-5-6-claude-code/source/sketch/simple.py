"""Plain shapes for the sketch: balls, clouds of points, flat colours."""
from world import *
import numpy as np
def mat(name, col, glow=0., alpha=1., rough=.5):
    m, g = material(name); s = g.shader("ShaderNodeEmission", Color=col, Strength=glow) if glow else g.shader("ShaderNodeBsdfDiffuse", Color=col)
    if alpha < 1: x = g.add("ShaderNodeMixShader"); x.inputs[0].default_value = alpha; g.l.new(g.shader("ShaderNodeBsdfTransparent"), x.inputs[1]); g.l.new(s, x.inputs[2]); s = x.outputs[0]
    g.out(s); m.cycles.emission_sampling = "NONE" if glow else "AUTO"; return m
def skin(name, col, rim=1.):
    """a clear ball of which only the edge shows"""
    m, g = material(name); w = g.add("ShaderNodeLayerWeight"); w.inputs[0].default_value = .35; x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], g.m("MULTIPLY", g.m("POWER", w.outputs["Facing"], 2.2), rim)); g.l.new(g.shader("ShaderNodeBsdfTransparent"), x.inputs[1]); g.l.new(g.shader("ShaderNodeEmission", Color=col, Strength=1.), x.inputs[2]); g.out(x.outputs[0]); m.cycles.emission_sampling = "NONE"; return m
def ball(r, at=(0, 0, 0), m=None, seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=at); o = bpy.context.object; o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons)); m and o.data.materials.append(m); return o
def points(name, P, r, m, col=None):
    P = np.asarray(P, np.float32); n = len(P); c = bpy.data.pointclouds.new(name); c.resize(n); c.attributes["position"].data.foreach_set("vector", P.ravel()); (c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", np.broadcast_to(np.asarray(r, np.float32), n).copy())
    if col is not None: c.attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[np.broadcast_to(np.asarray(col, np.float32), (n, 3)), np.ones(n, np.float32)].astype(np.float32).ravel())
    c.materials.append(m); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); return o
def glowing(name, k=1.):
    m, g = material(name); a = g.add("ShaderNodeAttribute", attribute_name="col"); g.out(g.shader("ShaderNodeEmission", Color=a.outputs["Color"], Strength=k)); m.cycles.emission_sampling = "NONE"; return m
def sun(e, d, col=(1, 1, 1), size=1.):
    l = bpy.data.lights.new("sun", "SUN"); l.energy = e; l.color = col; l.angle = math.radians(size); o = bpy.data.objects.new("sun", l); bpy.context.scene.collection.objects.link(o); o.rotation_euler = (-Vector(d)).to_track_quat("-Z", "Y").to_euler(); return o
def sky(c): bpy.context.scene.world.node_tree.nodes["Background"].inputs[0].default_value = (*c, 1)
