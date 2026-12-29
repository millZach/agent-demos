"""Open final/gecko.blend fresh and report what an artist would find. Never saves."""
import bpy
bpy.ops.wm.open_mainfile(filepath='/path/to/gecko/final/gecko.blend'); D = bpy.data
print('CHK objects', [(o.name, o.type, o.hide_viewport or o.hide_get()) for o in D.objects])
print('CHK actions', [(a.name, tuple(a.frame_range), a.use_fake_user) for a in D.actions], 'active', [(o.name, o.animation_data.action.name if o.animation_data and o.animation_data.action else None) for o in D.objects if o.type == 'ARMATURE'])
print('CHK images', [(i.name, tuple(i.size), bool(i.packed_file)) for i in D.images if i.users]); print('CHK libraries', list(D.libraries), 'frames', bpy.context.scene.frame_start, bpy.context.scene.frame_end, bpy.context.scene.render.fps)
g = D.objects['Gecko']; m = g.data; m.calc_loop_triangles(); print('CHK tris', len(m.loop_triangles), 'scale', tuple(g.scale), 'materials', [s.name for s in g.data.materials])
r = [o for o in D.objects if o.type == 'ARMATURE'][0]; print('CHK bones', len(r.data.bones), 'deform', sum(b.use_deform for b in r.data.bones), 'collections', [c.name for c in r.data.collections])
s = D.objects['GeckoSculpt']; vl = bpy.context.view_layer; print('CHK sculpt visible', s.visible_get(), 'verts', len(s.data.vertices), 'hide_render', s.hide_render, 'in', [(c.name, c.hide_viewport, c.hide_render) for c in s.users_collection])
