"""Import the exported GLB into an empty Blender and measure it against the source."""
import sys, pickle; sys.path.insert(0, '/path/to/gecko/work')
from bl import *; import numpy as np
wipe(); bpy.context.scene.render.fps = 30; bpy.ops.import_scene.gltf(filepath=f'{ROOT}/final/gecko.glb'); O = bpy.data.objects; print([(o.name, o.type, [round(v, 3) for v in o.dimensions]) for o in O if o.type in ('MESH', 'ARMATURE')])
ob = next(o for o in O if o.type == 'MESH' and len(o.data.vertices) > 500); ro = next(o for o in O if o.type == 'ARMATURE'); me = ob.data; me.calc_loop_triangles(); print('tris', len(me.loop_triangles), 'verts', len(me.vertices), 'actions', [(a.name, tuple(a.frame_range)) for a in bpy.data.actions], 'scale', tuple(ro.scale), 'mats', [m.name for m in me.materials])
co = verts(me); print('bounds', co.min(0).round(3), co.max(0).round(3)); w = [len([g for g in v.groups if g.weight > 0]) for v in me.vertices]; s = [sum(g.weight for g in v.groups) for v in me.vertices]; print('max influences', max(w), 'unweighted', w.count(0), 'weight sum', round(min(s), 4), round(max(s), 4))
for o in list(O):
    if o.type == 'MESH' and o is not ob: o.hide_render = True; print('extra mesh', o.name)
if ro.animation_data and ro.animation_data.nla_tracks:
    for t in ro.animation_data.nla_tracks: t.mute = True
sc = studio(res=(860, 660), samples=32); 
for a, f, v in (('Walk', 8, 'tq'), ('Walk', 15, 'game2'), ('Idle', 20, 'face'), ('Idle', 86, 'face'), ('Walk', 1, 'faceside'), ('Walk', 22, 'side')):
    act = bpy.data.actions[a]; ro.animation_data.action = act
    if act.slots and not ro.animation_data.action_slot: ro.animation_data.action_slot = act.slots[0]
    sc.frame_set(f); V2 = dict(VIEWS); V2.update(game2=(162, 24, (0, 0, .2), 2.7), face=(14, 8, (0, -.36, .27), 1.45, 80), faceside=(66, 8, (0, -.33, .27), 1.6, 80), side=(90, 5, (0, .06, .2), 2.7)); shoot(f'{ROOT}/renders/g1_{a}{f}_{v}.png', *V2[v])
