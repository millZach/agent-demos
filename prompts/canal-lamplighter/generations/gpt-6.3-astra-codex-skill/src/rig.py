arm=bpy.data.objects.new('Lamplighter',bpy.data.armatures.new('Keeper'))
sc.collection.objects.link(arm);bpy.context.view_layer.objects.active=arm;arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for n,(p,q,par,z) in bones.items():
 b=arm.data.edit_bones.new(n);b.head=pos(p);b.tail=pos(q)
 if z!=None:b.align_roll(z)
for n,(p,q,par,z) in bones.items():
 if par:arm.data.edit_bones[n].parent=arm.data.edit_bones[par]
bpy.ops.object.mode_set(mode='OBJECT')
arm.data.display_type='STICK'
obs=[p.object(arm) for p in parts]
print("TRIANGLES",sum(len(o.data.loop_triangles) for o in obs))
bpy.context.view_layer.update()
execute('motion.py')
if 'save' in args:
 execute('save.py')
if 'render' in args:execute('render.py')
