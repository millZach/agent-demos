# Articulation stress tests on a disposable export
from mathutils import Vector
modes=['Fist','Turn','Reach','Twist','Crouch','Run','Face']
arm.animation_data.action=None
def stress(k):
 d={'Root':I}
 def rotate(n,rot):
  p=ad.bones[n].parent
  while p and p.name not in d:p=p.parent
  d[n]=(d[p.name] if p else I)@pivot(n,rot)
 if k=='Turn':
  rotate('Neck',Z(13)@X(2))
  rotate('Head',Z(42)@Y(-5))
 if k=='Twist':
  rotate('Spine',Z(17));rotate('Chest',Z(20))
  rotate('Head',Z(-12))
 if k=='Reach':
  rotate('Clavicle.L',Y(-18))
  rotate('UpperArm.L',Y(-113)@X(-27))
  rotate('Forearm.L',Y(-7)@X(-21))
 if k=='Crouch':
  d['Hips']=shift(0,63,74)@pivot('Hips',X(11.5))
  rotate('Spine',X(8))
  rotate('Chest',X(5))
  rotate('Head',X(-21))
  rotate('Hawser',X(-42));rotate('Glass',X(-39))
  for sd in ['.L','.R']:
   rotate('Thigh'+sd,X(-56))
   rotate('Shin'+sd,X(70))
   rotate('Foot'+sd,X(-25.5))
   rotate('UpperArm'+sd,X(-34))
   rotate('Forearm'+sd,X(-42))
   rotate('Front flap'+sd,X(-47))
   rotate('Front hem'+sd,X(26))
   rotate('Back flap'+sd,X(-5))
 if k=='Run':
  d['Hips']=pivot('Hips',X(7)@Z(-7))
  rotate('Spine',X(6)@Z(7));rotate('Chest',X(1.7)@Z(9))
  rotate('Head',X(-13))
  rotate('Hawser',X(-17));rotate('Glass',X(-36))
  for s,sd in [(1,'.L'),(-1,'.R')]:
   rotate('Thigh'+sd,X(-52 if s>0 else 13))
   rotate('Shin'+sd,X(46 if s>0 else 56))
   rotate('Foot'+sd,X(-10))
   rotate('UpperArm'+sd,X(38 if s>0 else -31))
   rotate('Forearm'+sd,X(-53))
   rotate('Front flap'+sd,X(-36 if s>0 else -4))
   rotate('Back flap'+sd,X(9 if s>0 else 22))
 if k=='Fist':
  for s,sd in [(1,'.L'),(-1,'.R')]:
   for n,spread in [('Little',-18),('Ring',-7),('Middle',5),('Index',18)]:
    for j,deg in enumerate([62,65,39]):
     v=(ad.bones[n+'.01'+sd].tail_local-ad.bones[n+'.01'+sd].head_local).normalized()
     axis=v.cross(Vector((0,-1,0))).normalized()
     rotate(n+'.0'+str(j+1)+sd,(Y(spread*s) if j==0 else I)@R(deg,axis))
   rotate('Thumb.01'+sd,Z(-42*s)@Y(40*s))
   rotate('Thumb.02'+sd,Y(37*s))
   rotate('Thumb.03'+sd,Y(24*s))
 for b in ad.bones:
  if b.name not in d:
   p=b.parent
   while p and p.name not in d:p=p.parent
   d[b.name]=d[p.name] if p else I
 return d
for i,k in enumerate(modes):pose(stress(k),i+1)
arm.animation_data.action.name='Pose checks'
S.frame_end=7
for i,k in enumerate(modes):
 S.frame_set(i+1);C.view_layer.update()
 if k=='Fist':
  shot('fist',24,-19,(169,568,383),110,564,539)
  shot('fistback',146,-19,(169,568,383),110,564,539)
 if k=='Turn':shot('turned',19,6,(0,558,103),205,566,645)
 if k=='Reach':shot('reach',24,1,(38,566,135),534,530,677)
 if k=='Twist':shot('twist',-5,10,(0,555,291),540,560,615)
 if k=='Crouch':shot('crouch',40,8,(0,560,441),835,540,761)
 if k=='Run':shot('run',60,3,(0,566,381),887,615,706)
 if k=='Face':
  face=meshes[0]
  for block in face.data.shape_keys.key_blocks:
   if block.name!='Basis':block.value=1
  shot('smile',-25,3,(0,548,64),109,585,610)
  for block in face.data.shape_keys.key_blocks:
   if block.name!='Basis':block.value=0
S.frame_set(1)
bpy.ops.object.select_all(action='DESELECT')
for ob in meshes+[arm]:ob.select_set(True)
C.view_layer.objects.active=arm
bpy.ops.export_scene.gltf(filepath=root+'work/posechecks.glb',export_format='GLB',use_selection=True,export_skins=True,export_materials='NONE',export_animations=True,export_frame_range=True,export_animation_mode='ACTIVE_ACTIONS',export_force_sampling=True)

