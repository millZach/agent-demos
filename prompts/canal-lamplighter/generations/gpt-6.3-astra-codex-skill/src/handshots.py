def change(act,f):
 arm.animation_data.action=act;arm.animation_data.action_slot=act.slots[0];sc.frame_set(f);bpy.context.view_layer.update()
for f in (1,4,7,10):
 change(walk,f)
 for k,a in [('ch',20),('cw',120)]:render(k+str(f),V(0,0,160 if k=='ch' else 315),248,a,5,(600,520))
change(gestures,1)
for k,a in [('fr',0),('pr',90),('ba',180),('qu',40)]:render(k,V(0,0,401),822,a,0,(750,1240))
