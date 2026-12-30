if 'hands' in args:
 for key,q in [('palm',0),('dorsal',180),('ulnar',-58)]:shot(key,q,(171,-19,382),119,(679,739),0,q==-58)
if 'arms' in args:
 shot('sleeve',-26,(-113,-7,258),220,(563,774))
 shot('sleeveb',135,(112,0,270),230,(556,764))
if 'poses' in args:
 for f,label,q in [(1,'open',0),(21,'fist',0),(21,'grip',81),(21,'knuckles',156),(41,'point',-15),(61,'idle',34)]:
  action('Hands',f)
  shot(label,q,(173,-22,384 if f!=21 else 374),115,(543,575),12 if q==81 else 0,False)

if 'legs' in args:
 for key,q in [('brogue',40),('sole',98),('heel',-144)]:shot(key,q,(s0:=76,-18,711),199,(595,544),9,q==40)

if 'kit' in args:
 for key,q in [('belt',0),('pouch',57),('hammer',-42),('rear',166)]:shot(key,q,(0,-18,345),258,(700,536),7,q==57)

if 'walk' in args:
 for f,q in [(1,90),(1,0),(7,80),(15,-31),(21,144),(25,180)]:
  action('Walk',f)
  shot('walk'+str(f)+'_'+str(q),q,(0,0,400),444,(437,801))
if 'fit' in args:
 for f,q in [(1,0),(1,115),(5,62),(8,-36),(14,-79),(16,176),(20,1),(24,40)]:
  action('Walk',f)
  shot('fit'+str(f)+'_'+str(q),q,(0,-13,411),387,(538,555),7)

if 'detail' in args:
 for name,q,t,w in [('beauty',-22,(0,-14,90),132),('portrait',0,(0,-14,90),132),('occp',142,(0,5,90),163),('rigging',39,(0,-12,166),209)]:
  shot(name,q,t,w,(704,672),4 if q else 0,q==-22)
if 'records' in args:
 import numpy as np
 k0='bin' if 'glb' in args else 'src'
 print('SAVED',k0,sc.render.fps,sc.frame_start,sc.frame_end,'anim',rig.animation_data.action,'nla',len(rig.animation_data.nla_tracks))
 print('SAVED packed',[(im.name,im.size[:],im.packed_file is not None) for im in bpy.data.images])
 print('SAVED armature',len(rig.data.bones),len(model.data.vertices))
 rig.animation_data.use_nla=False
 cache={}
 for clip in ['Walk','Hands']:
  current=next(a for a in bpy.data.actions if clip in a.name)
  print('SAVED animation',current.name,current.frame_range[:])
  rig.animation_data.action=current
  if len(current.slots):rig.animation_data.action_slot=current.slots[0]
  start,end=[round(f) for f in current.frame_range]
  for j in range(end-start+1):
   sc.frame_set(start+j);bpy.context.view_layer.update()
   mesh=model.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
   V=np.empty(3*len(mesh.vertices),np.float32);mesh.vertices.foreach_get('co',V)
   p=V.reshape(-1,3)@np.array(model.matrix_world.to_3x3()).T+np.array(model.matrix_world.translation)
   cache[clip+str(j)]=p.astype(np.float32)
  print('SAVED',clip,'min-max',np.min(p,axis=0),np.max(p,axis=0),'peak movement',np.linalg.norm(cache[clip+'0']-cache[clip+str((end-start)//2)],axis=1).max())
 np.savez('work/check_'+k0+'.npz',**cache)
if 'catalogue' in args:
 rig.data.pose_position='REST'
 for key,q in [('Front',0),('Rear',180),('Profile',90),('Turn',-31)]:
  shot('export_'+key,q,(0,0,396),483 if q!=90 else 302,(523,877) if q!=90 else (326,877),4 if q==-31 else 0,q==-31)
 shot('export_top',0,(0,0,400),465,(812,401),89.98)
 shot('export_portrait',0,(0,-12,112),198,(748,777))
 rig.data.pose_position='POSE'
 action('Walk',3);shot('export_walk',58,(0,-19,401),585,(578,860),5,True)
 action('Walk',10);shot('export_back',158,(0,-10,403),481,(517,881),7,True)
 for f,qq,label in [(1,0,'open'),(21,20,'fist'),(41,-25,'point'),(61,164,'relax')]:
  action('Hands',f)
  shot('export_'+label,qq,(-174,-22,381),124,(426,448),-3)

