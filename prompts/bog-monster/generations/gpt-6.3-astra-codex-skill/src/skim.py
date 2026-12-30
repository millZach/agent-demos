def choose(name,f):
 a=next(x for x in bpy.data.actions if x.name.startswith(name))
 arm.animation_data.action=a
 arm.animation_data.action_slot=a.slots[0]
 for tr in arm.animation_data.nla_tracks:tr.mute=True
 scene.frame_set(f)
def pixel(v):return (v.x/.0045,662+v.y/.0045,674-v.z/.0045)
for a,frames in [('Attack',[9,22,41,49,53,57,66]),('Walk',[0,10,17,28])]:
 for f in frames:
  choose(a,f)
  if a=='Attack':
   view('A%d'%f,0,4,(0,650,294),1080,670,495)
   if f in [49,53,57]:
    view('F%d'%f,35,0,pixel(arm.pose.bones['Long.01.L'].head),205,460,410)
  else:
   view('W%d'%f,0,1,(0,650,345),790,398,488)
   view('S%d'%f,90,0,(0,710,346),763,443,480)
