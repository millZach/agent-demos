import bpy
print('COLS', [(c.name, len(c.all_objects)) for c in bpy.data.collections])
for o in bpy.data.objects:
    ad = o.animation_data; fr = tuple(ad.action.frame_range) if ad and ad.action else None
    print('OBJ', o.name, o.type, 'parent', o.parent.name if o.parent else None, 'loc', [round(x, 3) for x in o.matrix_world.translation], 'anim', ad.action.name if ad and ad.action else None, fr, 'hide', o.hide_render, [(m.type, m.name, getattr(getattr(m, 'cache_file', None), 'filepath', ''), getattr(m, 'object_path', '')) for m in o.modifiers])
for c in bpy.data.cache_files: print('CACHE', c.name, c.filepath, 'override', c.override_frame, 'frame', c.frame, 'offset', c.frame_offset, 'seq', c.is_sequence, 'users', c.users, 'fps', bpy.context.scene.render.fps)
