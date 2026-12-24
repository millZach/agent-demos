"""check.py - opens share/master.blend, writes hands.json, checks that the shards lie where the mask is"""
from kit import *
import poses, json
bpy.ops.wm.open_mainfile(filepath='/root/work/anime/share/master.blend')
rig = bpy.data.objects['master_rig']
out = {}
for n in poses.HANDS:
    poses.rest(rig); out[n] = poses.hand_pose(rig, n)
json.dump(out, open('/root/work/anime/master/hands.json', 'w'), indent=0)
def box(obs):
    p = np.array([o.matrix_world @ v.co for o in obs for v in o.data.vertices]); return p.min(0).round(3), p.max(0).round(3)
def report(t):
    for o in bpy.data.objects: o.hide_viewport = False
    bpy.context.view_layer.update()
    sh = [o for o in bpy.data.objects if o.name.startswith('shard')]
    m = bpy.data.objects['mask']; [m.modifiers.remove(x) for x in list(m.modifiers) if x.type != 'ARMATURE']
    e = m.evaluated_get(bpy.context.evaluated_depsgraph_get())
    p = np.array([v.co for v in e.data.vertices]); print(t, len(sh), 'mask', p.min(0).round(3), p.max(0).round(3), 'shards', *box(sh))
poses.rest(rig); report('rest')
poses.turn(rig, 'head', (0, 0, 1), 40); report('head turned')
print(rig['dyn'])
print([(o.name, o.get('sim'), len(o.modifiers), 'pin' in o.vertex_groups) for o in bpy.data.objects if o.get('sim')])
print([m.name for m in bpy.data.materials]); print(len(rig.data.bones), sorted({b.name.rsplit('_', 1)[0] for b in rig.data.bones if b.name.startswith('dyn')}))
