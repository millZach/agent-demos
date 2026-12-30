for ob in bpy.data.objects:
 if ob.type=='MESH':
  print(ob.name,ob.data.validate(verbose=True))
rig.pose_position='REST';vl.update()
for a in [0,80,180]:view('kcheck'+str(a),(0,0,404),250,a,0,(690,536))
for a in [0,47,90]:
 view('fcheck'+str(a),(0,0,72),120,a,0,(624,624))
for a in [0,180,45]:
 view('jcheck'+str(a),(0,0,195),297,a,0,(831,544))
