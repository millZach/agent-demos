# Imported characters, orthographic lenses, no post-processing or screen-space contours.
for o in list(sc.objects):
 if o.type=='MESH' and not o.find_armature():o.hide_render=True
coll=bpy.data.collections.new('Animation')
sc.collection.children.link(coll)
originals=[o for o in sc.objects if o==rig or o.find_armature()==rig]
for o in originals:
 for g in list(o.users_collection):g.objects.unlink(o)
 coll.objects.link(o)
# Original is central, two instances stand beside it.
for x,ang in [(-.93,-21),(.93,169)]:
 inst=bpy.data.objects.new('Study',None)
 inst.instance_type='COLLECTION';inst.instance_collection=coll
 inst.rotation_euler.z=radians(90-ang)
 inst.location=(0,x,0);sc.collection.objects.link(inst)
os.makedirs('tests/frames',exist_ok=True)
cam.location=Vector((6,0,.853));cam.rotation_euler=(Vector((0,0,.853))-cam.location).to_track_quat('-Z','Y').to_euler()
sc.render.resolution_x=1440;sc.render.resolution_y=960;cam.data.ortho_scale=2.845
sc.cycles.samples=6;sc.render.use_persistent_data=True
for i in range(24):
 sc.frame_set(start+i)
 sc.render.filepath=os.path.abspath('tests/frames/stride%02d.png'%i)
 bpy.ops.render.render(write_still=True)
