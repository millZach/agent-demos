"""Which materials make triangles into lamps, and which are changed every frame. No card. -- <frame>"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, stage
import bpy
f = int(sys.argv[sys.argv.index('--') + 1])
build.setup_scene((480, 270), 1, 0.02, gpu=False)
what = stage.passes(f)[0][0]
film = build.Film(stage.needs(f / 60, what))
film.apply(f, what); bpy.context.view_layer.update()
def glows(m):
    if not m.node_tree: return ''
    seen, todo, found = set(), list(m.node_tree.nodes), []
    for n in todo:
        if n.type == 'GROUP' and n.node_tree and n.node_tree not in seen: seen.add(n.node_tree); todo += list(n.node_tree.nodes)
        if n.type == 'EMISSION': found.append('emission %s' % ('linked' if n.inputs['Strength'].is_linked else round(n.inputs['Strength'].default_value, 3)))
        if n.type == 'BSDF_PRINCIPLED':
            s, c = n.inputs['Emission Strength'], n.inputs['Emission Color']
            if s.is_linked or (s.default_value > 0 and (c.is_linked or max(c.default_value[:3]) > 0)): found.append('principled %s' % ('linked' if s.is_linked else round(s.default_value, 3)))
    return ', '.join(found)
import numpy as np
tris, on = {}, {}
for o in bpy.context.scene.objects:
    if o.type != 'MESH' or o.hide_render or all(c.hide_render for c in o.users_collection): continue
    me = o.data; mats = [s.material for s in o.material_slots] or [None]
    idx = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', idx)
    tot = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', tot)
    for i, m in enumerate(mats):
        if m: tris[m.name] = tris.get(m.name, 0) + int((tot[idx == i] - 2).sum()); on.setdefault(m.name, []).append(o.name)
for m in sorted(bpy.data.materials, key=lambda m: -tris.get(m.name, 0)):
    g = glows(m)
    if g and tris.get(m.name): print('CHECK %8d triangles %-24s %-6s %s  on %d: %s' % (tris[m.name], m.name, m.cycles.emission_sampling, g[:80], len(on[m.name]), ' '.join(on[m.name][:3])), flush=True)
clocks = [m.name for m in bpy.data.materials if m.node_tree and m.node_tree.nodes.get('TIME') and tris.get(m.name)]
print('CHECK clocks: ' + ', '.join('%s on %d' % (n, len(on[n])) for n in clocks))
