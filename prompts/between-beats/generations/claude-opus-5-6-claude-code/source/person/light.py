"""The light of her room, the same for the face and for the skin: a real window (panes with soft overcast sky and dark trees low down, wooden bars) from zoom.KEY, and the dim room as the world.
  import light; light.rig(unit)          unit = metres per Blender unit (person .01, skin .001). View space, the target at the origin. Returns dict(window=[lamps], frame=object, world=world)
Strength 1: a white wall at the target that faces the window gets about 1.0, as look.window(strength=1). The room gives about .13 of that from the other sides."""
import math
import bpy, mathutils
import numpy as np
import zoom

TILT = math.radians(20.0); UP = np.array([0, math.cos(TILT), math.sin(TILT)])      # the world's up in view space (person/pose.py uses the same)
FAR, WIDE, HIGH = 1.45, 1.30, 1.60                                                  # metres: distance of the window's middle, size of its opening
COLS, ROWS, BAR = 3, 3, .055


def axes():
    k = zoom.KEY / np.linalg.norm(zoom.KEY); n = -(k - UP * (k @ UP)); n = n / np.linalg.norm(n); x = np.cross(UP, n); return k * FAR, x, UP, n    # middle, across, up, into the room


def _sky(lamp, unit, power):
    """The look of the pane: brighter and cooler sky above, soft dark trees and a wall below, by height in the real window."""
    c, x, u, n = axes(); lamp.use_nodes = True; t = lamp.node_tree; N, K = t.nodes, t.links; e = next(q for q in N if q.type == "EMISSION"); g = N.new("ShaderNodeNewGeometry")

    def dot(v, off):
        d = N.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"; d.inputs[1].default_value = tuple(v * unit); K.new(g.outputs["Position"], d.inputs[0]); m = N.new("ShaderNodeMath"); m.operation = "SUBTRACT"; m.inputs[1].default_value = off; K.new(d.outputs["Value"], m.inputs[0]); return m.outputs[0]
    h, a = dot(u, float(c @ u)), dot(x, float(c @ x)); cb = N.new("ShaderNodeCombineXYZ"); K.new(a, cb.inputs[0]); K.new(h, cb.inputs[1]); tx = N.new("ShaderNodeTexNoise"); tx.inputs["Scale"].default_value = 3.1; tx.inputs["Detail"].default_value = 3; K.new(cb.outputs[0], tx.inputs["Vector"])
    m = N.new("ShaderNodeMath"); m.operation = "MULTIPLY_ADD"; m.inputs[1].default_value = .9; K.new(tx.outputs["Fac"], m.inputs[0]); s = N.new("ShaderNodeMath"); s.operation = "MULTIPLY_ADD"; s.inputs[1].default_value = .62; s.inputs[2].default_value = .02; K.new(h, s.inputs[0]); K.new(s.outputs[0], m.inputs[2])
    r = N.new("ShaderNodeValToRGB"); r.color_ramp.interpolation = "EASE"; el = r.color_ramp.elements; el[0].position = .16; el[0].color = (.16, .19, .15, 1); el[1].position = .36; el[1].color = (.82, .92, 1.0, 1); q = el.new(.95); q.color = (1.12, 1.22, 1.32, 1)
    K.new(m.outputs[0], r.inputs[0]); K.new(r.outputs[0], e.inputs["Color"]); e.inputs["Strength"].default_value = 1.0; lamp.energy = power


def rig(unit, strength=1.0, fill=1.0):
    s = bpy.context.scene; c, x, u, n = axes(); c, W, H, B = c / unit, WIDE / unit, HIGH / unit, BAR / unit; rot = mathutils.Matrix(np.stack([x, u, n], 1).tolist()); lamps = []; pw, ph = W / COLS - B, H / ROWS - B
    for i in range(COLS):
        for j in range(ROWS):
            d = bpy.data.lights.new("Pane", "AREA"); d.shape = "RECTANGLE"; d.size, d.size_y = pw, ph; _sky(d, unit, strength * 8.0 * math.pi * pw * ph); o = bpy.data.objects.new("Pane", d); s.collection.objects.link(o)
            o.location = mathutils.Vector((c + x * ((i - (COLS - 1) / 2) * W / COLS) + u * ((j - (ROWS - 1) / 2) * H / ROWS)).tolist())
            o.rotation_euler = (mathutils.Matrix(np.stack([-x, u, -n], 1).tolist())).to_euler(); d.spread = math.pi; lamps.append(o)
    # frame: bars a little in front of the panes, and the dark wall round the window
    V, F = [], []

    def box(x0, x1, y0, y1, z0, z1):
        b = len(V); V.extend((c + x * a + u * e + n * g).tolist() for a in (x0, x1) for e in (y0, y1) for g in (z0, z1)); F.extend([[b + q for q in f] for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))])
    for i in range(COLS + 1):
        a = (i / COLS - .5) * W; w = B * (.9 if i in (0, COLS) else .5); box(a - w, a + w, -H / 2 - B, H / 2 + B, B * .1, B * .9)
    for j in range(ROWS + 1):
        a = (j / ROWS - .5) * H; w = B * (.9 if j in (0, ROWS) else .42); box(-W / 2 - B, W / 2 + B, a - w, a + w, B * .05, B * .8)
    me = bpy.data.meshes.new("WindowFrame"); me.from_pydata(V, [], F); m = bpy.data.materials.new("WindowFrame"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.42, .40, .37, 1); b.inputs["Roughness"].default_value = .5; me.materials.append(m); fr = bpy.data.objects.new("WindowFrame", me); s.collection.objects.link(fr); fr.visible_camera = False
    # the room, seen as light from all sides: grey plaster, a paler ceiling, a dark floor, a little brighter on the side the window shines on
    w = bpy.data.worlds.new("Room"); s.world = w; w.use_nodes = True; t = w.node_tree; N, K = t.nodes, t.links; bg = N["Background"]; g = N.new("ShaderNodeTexCoord")

    def axis(v):
        d = N.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"; d.inputs[1].default_value = tuple(float(q) for q in v); K.new(g.outputs["Generated"], d.inputs[0]); return d.outputs["Value"]
    r = N.new("ShaderNodeValToRGB"); r.color_ramp.interpolation = "EASE"; e = r.color_ramp.elements; e[0].position = .12; e[0].color = (.030, .028, .027, 1); e[1].position = .95; e[1].color = (.21, .20, .19, 1); q = e.new(.5); q.color = (.105, .098, .092, 1)
    a = N.new("ShaderNodeMath"); a.operation = "MULTIPLY_ADD"; a.inputs[1].default_value = .5; a.inputs[2].default_value = .5; K.new(axis(u), a.inputs[0]); K.new(a.outputs[0], r.inputs[0]); K.new(r.outputs[0], bg.inputs[0])
    b = N.new("ShaderNodeMath"); b.operation = "MULTIPLY_ADD"; b.inputs[1].default_value = .45; b.inputs[2].default_value = 1.05; K.new(axis(n), b.inputs[0]); z = N.new("ShaderNodeMath"); z.operation = "MULTIPLY"; z.inputs[1].default_value = strength * fill * 1.25; K.new(b.outputs[0], z.inputs[0]); K.new(z.outputs[0], bg.inputs[1])
    w.cycles.sampling_method = "NONE"; return dict(window=lamps, frame=fr, world=w)
