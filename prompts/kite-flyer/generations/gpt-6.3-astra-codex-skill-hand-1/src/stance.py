from core import *
def stance(arm):
 scene=bpy.context.scene
 arm.animation_data.action=None
 obj=next(o for o in scene.objects if o.name.startswith('08 '))
 vs=obj.data.vertices
 changes={};moves={}
 for side,suf in sides:
  for finger,theta,forward in [('Index',6.,1.),('Middle',4.2,0.),('Ring',.95,0.),('Little',-10.,2.),('Thumb',11.75,-24.)]:
   name=finger+'1'+suf
   bone=arm.data.bones[name]
   rot=Quaternion((0,0,1),radians(forward*side))@Quaternion((0,1,0),radians(theta*side))
   v=bone.head_local
   transform=Matrix.Translation(v)@rot.to_matrix().to_4x4()@Matrix.Translation(-v)
   r=bone.matrix_local.to_quaternion()
   changes[name]=r.inverted()@rot.inverted()@r
   for j in range(1,4):moves[finger+str(j)+suf]=transform
 for v in vs:
  p=v.co.copy();q=p.copy()
  for g in v.groups:
   mat=moves.get(obj.vertex_groups[g.group].name)
   if mat:q+=(mat@p-p)*g.weight
  v.co=q
 obj.data.update()
 expected={n:M@arm.data.bones[n].matrix_local for n,M in moves.items()}
 bpy.context.view_layer.objects.active=arm;arm.select_set(True)
 bpy.ops.object.mode_set(mode='EDIT')
 for n,mat in moves.items():
  e=arm.data.edit_bones[n]
  e.transform(mat,scale=False,roll=True)
  e.align_roll(expected[n].to_3x3().col[2])
 bpy.ops.object.mode_set(mode='OBJECT')
 for name,M in expected.items():
  if name.endswith('.L'):print('error',name, abs(A(M)-A(arm.data.bones[name].matrix_local)).max(), A((M.inverted()@arm.data.bones[name].matrix_local).to_euler()).round(4))
 for a in bpy.data.actions:
  chan=a.layers[0].strips[0].channelbag(a.slots[0])
  for name,rot in changes.items():
   ch=sorted((c for c in chan.fcurves if c.data_path=='pose.bones["'+name+'"].rotation_quaternion'),key=lambda c:c.array_index)
   if len(ch)!=4:raise RuntimeError((a.name,name,len(ch)))
   for pts in zip(*(c.keyframe_points for c in ch)):
    q=Quaternion(tuple(p.co[1] for p in pts))
    v=rot@q
    for val,p in zip(v,pts):p.co[1]=val
   for c in ch:c.update()
 a=bpy.data.actions['Walk']
 arm.animation_data.action=a;arm.animation_data.action_slot=a.slots[0]
 scene.frame_set(1)
