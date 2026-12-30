def setact(name,f):
 a=bpy.data.actions[name]
 arm.animation_data.action=a;arm.animation_data.action_slot=a.slots[0]
 scene.frame_set(f)
for f in [0,9,22,32,41,46,49,53,57,66,75,84]:
 setact('Attack',f)
 view('att%02d'%f,0,3,(0,651,291),1030,500,460)
for f in [0,4,10,17,23,28,34,38]:
 setact('Walk',f)
 view('wlk%02d'%f,90,0,(0,736,340),745,390,445)
