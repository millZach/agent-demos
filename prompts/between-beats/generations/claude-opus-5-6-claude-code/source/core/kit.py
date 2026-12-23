"""The stage for places that are one field: a small pane just in front of the lens carries a shader (OSL, on the card) that walks along each camera ray
through a field written as formulas. The film camera, its lens blur and motion blur stay Cycles' own. core/kit.py is a copy of this file."""
import os, sys
import bpy
import numpy as np
import look, zoom

PANE = .02          # distance of the pane from the lens, as a part of the camera's distance to the target


def stage(osl, consts=None):
    """osl: path of the shader. It gets t (film seconds) through the pane's object colour, so nothing is compiled again from frame to frame."""
    s = bpy.context.scene; s.cycles.shading_system = True; s.cycles.use_denoising = True; here = os.path.dirname(osl); src = open(f"{here}/common.osl").read() + "\n" + (consts or "") + "\n" + open(osl).read() + "\n" + open(f"{here}/pane.osl").read()
    tx = bpy.data.texts.new(os.path.basename(osl)); tx.write(src); cam = look.camera(); me = bpy.data.meshes.new("Pane"); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new("Pane", me); s.collection.objects.link(o); o.parent = cam
    m = bpy.data.materials.new("Field"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); n = nt.nodes.new("ShaderNodeScript"); n.name = "Field"; n.mode = "INTERNAL"; n.script = tx
    if not len(n.outputs):
        import cycles.osl as co
        co.update_script_node(n, lambda k, x: print("OSL", k, x))
    print("OSL sockets:", [i.name for i in n.inputs], [i.name for i in n.outputs]); info = nt.nodes.new("ShaderNodeObjectInfo"); out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(info.outputs["Color"], n.inputs["Film"]); nt.links.new(n.outputs[0], out.inputs["Surface"]); me.materials.append(m)
    m.cycles.emission_sampling = "NONE"; w = bpy.data.worlds.new("Dark"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[1].default_value = 0; return dict(cam=cam, pane=o, node=n)


def keys(S, f0, f1, unit):
    fr = np.arange(f0 - 1, f1 + 2); d = np.array([zoom.distance(max(f, 0) / 60) / unit for f in fr]); o = S["pane"]
    look.keys(o, "location", f0 - 1, np.stack([d * 0, d * 0, -d * PANE], 1)); look.keys(o, "scale", f0 - 1, np.stack([d * PANE] * 3, 1)); look.keys(o, "color", f0 - 1, np.stack([fr / 60, d, d * 0, d * 0 + 1], 1))
