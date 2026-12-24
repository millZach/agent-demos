"""hang.py : tmp/master/w.blend + cloth caches -> share/master.blend. The cache modifier sits right after 'rig'."""
import bpy, os
R = '/root/work/anime/'
bpy.ops.wm.open_mainfile(filepath=R + 'tmp/master/w.blend')
ob = bpy.data.objects
rig = next(o for o in ob if o.type == 'ARMATURE')
mantle, fur = ob['mantle'], ob['mantle_fur']


def cache(o, name):
    m = o.modifiers.new('cloth', 'MESH_CACHE')
    m.cache_format, m.filepath = 'PC2', R + f'share/cloth_{name}.pc2'
    m.frame_start, m.frame_scale, m.play_mode, m.interpolation = 0, 1, 'SCENE', 'LINEAR'
    m.deform_mode, m.forward_axis, m.up_axis = 'OVERWRITE', 'POS_Y', 'POS_Z'
    o.modifiers.move(len(o.modifiers) - 1, [k.name for k in o.modifiers].index('rig') + 1)
    return m


# the fur hangs on a hidden copy of the mantle sheet
d = bpy.data.objects.new('mantle_drive', mantle.data.copy())
d.data.materials.clear()
for c in mantle.users_collection:
    c.objects.link(d)
rig.data.pose_position = 'REST'
bpy.context.view_layer.update()
fur.modifiers.remove(fur.modifiers['rig'])
s = fur.modifiers.new('hang', 'SURFACE_DEFORM')
fur.modifiers.move(len(fur.modifiers) - 1, 0)
s.target = d
s.falloff = 4
with bpy.context.temp_override(object=fur, active_object=fur, selected_objects=[fur]):
    print('bind', bpy.ops.object.surfacedeform_bind(modifier='hang'), s.is_bound)
rig.data.pose_position = 'POSE'
a = d.modifiers.new('rig', 'ARMATURE')
a.object = rig
d.hide_render = True
d.display_type = 'WIRE'
for o, n in ((ob['robe'], 'robe'), (ob['underrobe'], 'underrobe'), (mantle, 'mantle'), (d, 'mantle')):
    cache(o, n)
for o in ob:                       # hidden in pictures only: stage.py reads where the pieces sit
    if o.name.startswith('shard_'):
        o.hide_viewport, o.hide_render = False, True
for v in bpy.context.view_layer.objects:
    v.select_set(False)
t = R + 'share/master.t.blend'
bpy.ops.wm.save_as_mainfile(filepath=t, compress=True, copy=True)
os.replace(t, R + 'share/master.blend')
print('share/master.blend', os.path.getsize(R + 'share/master.blend') >> 20, 'MB')
