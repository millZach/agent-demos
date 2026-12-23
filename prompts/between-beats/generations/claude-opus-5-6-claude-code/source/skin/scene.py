"""Frames 240 to 576: over her cheek and down into the pore. Built by make.py (processor) and patch.py."""
import math, os
import bpy, mathutils, numpy as np
import look, zoom
import patch

UNIT = 1e-3
SPP = 128                                                      # the final: with 64 the finest creases sparkled a little from picture to picture (2.4 % of a piece by more than 6 of 255), with 128 1.0 % (tools/flicker.py, 23 December)
D = 500.0


def opened(t):
    """How far the pore on the axis is open, 0 to 1."""
    u = min(max((t - 6.85) / 2.05, 0), 1); e = u * u * (3 - 2 * u); return e * (1 + .02 * math.sin(t * 2.1) + .012 * math.sin(t * 3.7 + 1))


def opening(t):
    s = zoom.smooth; return zoom.OPEN * (1 + 2.6 * s(4.7, 5.4, t) * (1 - s(6.3, 7.15, t))) * (1 - .62 * s(7.7, 8.5, t))                                    # closes near the pore: its edge lies far in front of the target


def window():
    """Stand-in: the film's window with its bars, 2 by 3 panes."""
    k = mathutils.Vector(zoom.KEY.tolist()); q = k.to_track_quat("Z", "Y"); W, H = D, D * 1.25; nx, ny, bar = 2, 3, .05 * D; w, h = (W - bar * (nx - 1)) / nx, (H - bar * (ny - 1)) / ny
    for i in range(nx):
        for j in range(ny):
            d = bpy.data.lights.new("Pane", "AREA"); d.shape = "RECTANGLE"; d.size, d.size_y = w, h; d.color = (.86, .94, 1.0); d.energy = 1.75 * math.pi ** 2 * D * D * (w * h) / (W * H); o = bpy.data.objects.new("Pane", d); bpy.context.scene.collection.objects.link(o)
            o.location = k * D + q @ mathutils.Vector(((i - (nx - 1) / 2) * (w + bar), (j - (ny - 1) / 2) * (h + bar), 0)); o.rotation_euler = q.to_euler()
    w = bpy.data.worlds.new("Room"); bpy.context.scene.world = w; w.use_nodes = True; b = w.node_tree.nodes["Background"]; b.inputs[1].default_value = 1; N, L = w.node_tree.nodes, w.node_tree.links; g = N.new("ShaderNodeNewGeometry"); a = N.new("ShaderNodeVectorMath"); a.operation = "DOT_PRODUCT"; a.inputs[1].default_value = (.80, -.42, -.05); r = N.new("ShaderNodeValToRGB"); m = N.new("ShaderNodeMath"); m.operation = "MULTIPLY_ADD"; m.inputs[1].default_value = m.inputs[2].default_value = .5; L.new(g.outputs["Incoming"], a.inputs[0]); L.new(a.outputs["Value"], m.inputs[0]); L.new(m.outputs[0], r.inputs[0]); L.new(r.outputs[0], b.inputs[0]); e = r.color_ramp.elements; e[0].color = (.045, .038, .032, 1); e[1].color = (.36, .33, .30, 1); e[1].position = .95


def build(q):
    S = patch.load(q); f = os.path.dirname(patch.HERE) + "/person/light.py"
    if os.path.exists(f) and not os.environ.get("STANDIN"):
        import parts; parts.get("person", "light").rig(UNIT, strength=1.8, fill=.42)
    else:
        window()
    # rosy light from inside the open pore
    d = bpy.data.lights.new("Inside", "AREA"); d.shape = "DISK"; d.size = .30; d.color = (1.0, .42, .34); o = bpy.data.objects.new("Inside", d); o.location = (0, 0, .02); o.rotation_euler = (math.pi, 0, 0); bpy.context.scene.collection.objects.link(o); o.visible_camera = False; S["inside"] = d; return S


def animate(S, f0, f1):
    s = bpy.context.scene; c = s.cycles
    c.caustics_refractive = True; c.caustics_reflective = False; c.blur_glossy = .05; c.sample_clamp_indirect = 12; s.cycles_curves.shape = "THICK"; c.adaptive_threshold = .02
    F = range(f0 - 1, f1 + 2); O = [opened(f / 60) for f in F]; W = np.array([patch.weights(o) for o in O]); 
    for ob in S["opens"]:
        for i, k in enumerate(patch.KEYS[1:]):
            look.keys(ob.data.shape_keys, f'key_blocks["open {k}"].value', f0 - 1, W[:, i])
    look.keys(S["depth"], 'nodes["Tone"].outputs[0].default_value', f0 - 1, [patch.tone(f / 60) for f in F])                      # as pale as her face at first, as in person/scene.py
    look.keys(S["depth"], 'nodes["Depth"].outputs[0].default_value', f0 - 1, [1 - .55 * zoom.smooth(6.8, 8.7, f / 60) for f in F]); look.keys(S["cells"], 'nodes["Near"].outputs[0].default_value', f0 - 1, [.22 + .78 * zoom.smooth(7.6, 8.75, f / 60) for f in F]); look.keys(S["ripple"], 'nodes["Time"].outputs[0].default_value', f0 - 1, [f / 60 * .55 / 13 for f in F])
    look.keys(S["inside"], "energy", f0 - 1, [.012 * o ** 1.2 for o in O]); pair = S["pair"].data.shape_keys; P = np.array([patch.slide_weights(f / 60) for f in F])
    for i in range(P.shape[1]):
        look.keys(pair, f'key_blocks["{i + 1}"].value', f0 - 1, P[:, i])
    for c, v in zip(S["clocks"], (.22, .5)):
        look.keys(c.id_data, 'nodes["Clock"].outputs[0].default_value', f0 - 1, [f / 60 * v for f in F])
