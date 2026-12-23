"""The room breathes: boards, mats and posts swell a little with clock.breath(t), 9 to 21 s."""
import math
import bpy
import numpy as np
from mathutils import Vector
from nodes import G, V

HIGH = .020            # metres the boards rise in the open middle


def swell(x, y):
    """How far the floor lifts at (x, y), 0 to 1: a long soft wave, most in the middle of the circle, next to nothing under the people."""
    d = math.hypot(x, y - 1.85); mid = math.exp(-(d / 1.05) ** 2); out = 1 / (1 + math.exp(-(d - 3.3) / .3)); return mid + .55 * out * (.5 + .5 * math.sin(x * 1.1 + 1.0) * math.sin(y * .9)) + .10


def floor_tree():
    from dust import tree
    t = bpy.data.node_groups.get("air breath")
    if t:
        return t
    t, g, geo, out = tree("air breath"); b = g.val("breath"); n = g.new("GeometryNodeInputPosition"); p = V(g, n.outputs[0], "v")
    me = g.new("GeometryNodeSelfObject"); info = g.new("GeometryNodeObjectInfo", transform_space="ORIGINAL"); g.l.new(me.outputs[0], info.inputs["Object"]); tp = g.new("FunctionNodeTransformPoint"); g.put(tp.inputs[0], p); g.l.new(info.outputs["Transform"], tp.inputs[1]); p = V(g, tp.outputs[0], "v")      # the wave runs through the room, whatever way a mat is turned
    dx, dy = p.x, p.y - 1.85; d = g.sqrt(dx * dx + dy * dy)
    mid = g.exp((d / 1.05) * (d / 1.05) * -1.0); o = 1.0 / (1.0 + g.exp((d - 3.3) / -.3)); s = mid + .55 * o * (.5 + .5 * g.sin(p.x * 1.1 + 1.0) * g.sin(p.y * .9)) + .10
    m = g.new("GeometryNodeSetPosition"); g.l.new(geo, m.inputs["Geometry"]); iv = g.new("FunctionNodeInvertMatrix"); g.l.new(info.outputs["Transform"], iv.inputs[0]); td = g.new("FunctionNodeTransformDirection"); g.put(td.inputs[0], g.vec(0, 0, s * b * HIGH)); g.l.new(iv.outputs[0], td.inputs[1]); g.l.new(td.outputs[0], m.inputs["Offset"]); g.l.new(m.outputs[0], out); return t


def breathe(objects, f0, f1, value):
    """value(t) -> 0 to 1. Boards by geometry nodes; everything else moves as a whole, on its delta channels, so that other people's keys stay untouched."""
    import look
    fs = range(f0 - 1, f1 + 2); v = np.array([value(f / 60) for f in fs])
    if v.max() <= 0 and not bpy.data.node_groups.get("air breath"):
        return
    bpy.context.view_layer.update()          # freshly loaded objects say they stand at 0, 0, 0 until this
    t = floor_tree(); look.keys(t, 'nodes["breath"].outputs[0].default_value', f0 - 1, v); n = 0
    for o in objects:
        k = o.name.lower(); M = o.matrix_world; bb = [M @ Vector(q) for q in o.bound_box]; x, y = (sum(q[i] for q in bb) / 8 for i in (0, 1)); z = min(q.z for q in bb)      # many origins stand in the middle of the room: ask where the thing itself is
        if any(w in k for w in ("floor", "nails")) or any(w in k for w in ("mat_", "cloth", "stand mat")):      # what lies flat follows the wave point by point
            if "air breath" not in o.modifiers:
                m = o.modifiers.new("air breath", "NODES"); m.node_group = t
        elif "post_" in k or k.startswith("stand post"):
            lag = np.array([value(f / 60 - .25) for f in fs]); r = 1 + .030 * lag; look.keys(o, "delta_scale", f0 - 1, np.stack([r, r, np.ones(len(r))], 1))
        elif any(w in k for w in ("cloth", "jug", "candle", "bowl", "clay_pot", "basket", "drum", "blanket", "bottle", "sandals", "cup", "flame", "petals")) and z < 1.2 and not o.parent:
            s = swell(x, y); look.keys(o, "delta_location", f0 - 1, np.stack([0 * v, 0 * v, s * HIGH * v], 1))
        else:
            continue
        n += 1
    print(f"air: {n} things breathe")
