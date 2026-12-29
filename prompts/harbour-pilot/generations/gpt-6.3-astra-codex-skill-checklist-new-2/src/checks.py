# Clean import look-dev
S.cycles.samples=5
print('Actions',[(a.name,tuple(a.frame_range)) for a in bpy.data.actions])
print('Imported',[(o.name,len(o.data.vertices),len(o.data.polygons)) for o in meshes])
print('Bones',len(arm.data.bones))
print('Skin pose',arm.animation_data.action if arm.animation_data else 'No animation')
arm.data.pose_position='REST';C.view_layer.update()
for a in [0,90,180,-90,38]:
 shot('glb'+str(a),a,0,(0,577,421),846,462,846)
shot('glbFace',0,0,(0,548,102),180,584,720)
shot('glbProfile',90,0,(0,562,68),112,780,652)
shot('glbTemple',-38,3,(0,550,85),154,560,690)
shot('glbBoot',75,7,(0,562,725),238,647,550)
shot('glbGear',-13,3,(0,534,312),293,698,748)
shot('glbHem',157,12,(0,565,545),270,675,514)
shot('glbSleeve',25,6,(0,557,198),211,700,558)
for s in [-1,1]:
 for a in [0,180]:
  shot("glbHand%d.%d"%(s,a),a,0,(s*168,578,382),141,446,527)
arm.data.pose_position='POSE'
S.frame_set(9)
shot('glbGame',167,14,(0,570,407),962,634,858)
S.frame_set(15)
shot('glbWalk',-46,3,(0,570,413),866,566,898)

