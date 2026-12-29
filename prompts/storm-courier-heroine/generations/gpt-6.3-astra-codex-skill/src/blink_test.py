lids=lidobj.data.shape_keys.key_blocks
rig.data.pose_position='REST'
sc.render.engine='CYCLES';sc.cycles.samples=6;sc.cycles.transparent_max_bounces=56
for i,w in enumerate([.0,.32,.62,1,1,.75]):
 lids['Blink.L'].value=lids['Blink.R'].value=w
 sc.frame_set(1)
 aim(0 if i<4 else (46 if i==4 else 77),0,(0,0,113),112,(540,432))
 sc.render.filepath=os.path.abspath('tests/blink'+str(i)+'.png')
 bpy.ops.render.render(write_still=True)
lids['Blink.L'].value=lids['Blink.R'].value=0
rig.data.pose_position='POSE'
sc.frame_set(1)
