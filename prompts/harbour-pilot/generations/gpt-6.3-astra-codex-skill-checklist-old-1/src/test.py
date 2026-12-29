scene.cycles.samples=9
print('imported clip',rig.animation_data.action.name,rig.animation_data.action.frame_range[:])
assert len(rig.data.bones)==66
print('Actual model triangles',sum(len(f.vertices)-2 for o in scene.objects if o.type=='MESH' and len(o.modifiers) for f in o.data.polygons))
assert len([o for o in scene.objects if o.type=='MESH' and len(o.modifiers)])==3
rig.data.pose_position='REST'
for name,angle in [('fa',0),('fb',90),('fc',180),('fd',46),('fe',-90)]:view(name,angle,(0,-5,423),844,510,900)
view('portraitActual',0,(0,-14,120),210,758,822)
view('leftactual',68,(0,-9,107),204,700,778)
view('rightactual',-121,(0,-9,105),204,700,778)
view('footActual',42,(0,-10,689),282,700,778)
view('top',0,(0,0,417),321,750,550,90)
rig.data.pose_position='POSE'
view('game',168,(0,-6,416),904,735,970,12,3)
view('gameFront',-43,(0,-6,417),862,614,970,5,8)
exec(open('stress.py').read())
