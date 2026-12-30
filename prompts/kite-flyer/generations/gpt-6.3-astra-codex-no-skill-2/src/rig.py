exec(open('anatomy.py').read())
def vv(v):return Vector(v)
ad=bpy.data.armatures.new('Kite | humanoid')
rig=bpy.data.objects.new('Kite',ad);scene.collection.objects.link(rig)
rig.show_in_front=False;ad.display_type='OCTAHEDRAL'
bpy.context.view_layer.objects.active=rig;rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
collections={k:ad.collections.new(k) for k in ['Body','Limbs','Fingers.L','Fingers.R']}
def bone(name,h,t,par=None,up=(0,1,0),coll='Body'):
 b=ad.edit_bones.new(name)
 b.head=co(h);b.tail=co(t)
 if abs((b.tail-b.head).normalized().dot(vv(up)))<.99:b.align_roll(vv(up))
 if par:
  b.parent=ad.edit_bones[par]
  b.use_connect=(b.parent.tail-b.head).length<.000001
 collections[coll].assign(b)
 return b
bone('Root',(0,0,752),(0,-45,752),None,(0,0,1))
bone('Pelvis',(0,0,327),(0,0,272),'Root')
bone('Spine',(0,0,272),(0,0,205),'Pelvis')
bone('Chest',(0,0,205),(0,2,125),'Spine')
bone('Neck',(0,2,125),(0,1,86),'Chest')
bone('Head',(0,1,86),(0,0,32),'Neck')
sides=[(1,'.L'),(-1,'.R')]
for s,suf in sides:
 def tr(p):return (s*p[0],p[1],p[2])
 def b(name,p,q,parent,col='Limbs',up=(0,1,0)):bone(name+suf,tr(p),tr(q),parent if parent in ['Chest','Pelvis'] else parent+suf,up,col)
 b('Clavicle',(14,1,145),(66,0,154),'Chest')
 b('UpperArm',(66,0,154),(106,0,230),'Clavicle')
 b('Forearm',(106,0,230),wrist,'UpperArm')
 b('ForearmBase',(106,0,230),(126,-5.45,267),'Forearm')
 b('Hand',wrist,local(0,0,38.5),'Forearm')
 b('Thigh',(32,-.75,327),(58,-7,481),'Pelvis')
 b('Shin',(58,-7,481),(101,8,683),'Thigh')
 b('Boot',(101,8,683),(112,-39,744),'Shin')
 b('Toe',(112,-39,744),(119,-74,744),'Boot',up=(0,0,1))
 for row in finger_data:
  name,x,y,z,r,a,d,c,sp=row
  v=vv(finger_axis(row))
  o=vv((x,y,z))
  for i,(m,n) in enumerate([(0,a),(a,a+d),(a+d,a+d+c)]):
   b(name+str(i+1),local(*(o+v*m)),local(*(o+v*n)),name+str(i) if i else 'Hand','Fingers'+suf)
 for i,(m,n) in enumerate(zip([thumb_base,thumb_mcp,thumb_ip],[thumb_mcp,thumb_ip,thumb_tip])):
  b('Thumb'+str(i+1),local(*m),local(*n),'Thumb'+str(i) if i else 'Hand','Fingers'+suf,(s*.82,.5,.07))
bpy.ops.object.mode_set(mode='OBJECT')
for ob in meshes:
 ob.parent=rig
 mod=ob.modifiers.new(name='Skin',type='ARMATURE');mod.object=rig
 assert all(ad.bones.get(g.name) for g in ob.vertex_groups)
 assert all(0<len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1)<.0001 for v in ob.data.vertices)
for name,bn in ad.bones.items():
 bn.color.palette='THEME04' if name.endswith('L') else ('THEME02' if name.endswith('R') else 'THEME03')
rest={k:b.matrix_local.to_3x3().normalized() for k,b in ad.bones.items()}
rad=math.radians
I=Matrix.Identity(3)
def rot(ax,deg):return Matrix.Rotation(rad(deg),3,ax)
def frame(t,normal):
 y=vv(t).normalized();x=y.cross(vv(normal)).normalized();z=x.cross(y)
 return Matrix((x,y,z)).transposed()
def basis(s):return Matrix(((s*cs,0,s*sn),(0,1,0),(sn,0,-cs)))
def aim(a,b):return vv(a).normalized().rotation_difference(vv(b).normalized()).to_matrix()
def fingers(Q,s,suf,style):
 parent=Q.get('Hand'+suf,I);M=basis(s)
 for f,data in enumerate(finger_data):
  name,_,_,_,_,a,b,c,spread0=data
  if style=='Open':
   spread=[-23,-8.5,5,19.7][f];curl=(-3,3,2)
  elif style=='Point' and f==3:
   spread=5;curl=(-4,3,2)
  elif style in ('Fist','Point'):
   spread=[.2,.22,.25,.26][f]
   curl=[(89,88,61),(88,96,65),(87,92,65),(85,89,62)][f]
  else:
   spread=[-9,-3,1.5,7][f];curl=[(26,29,13),(22,24,11),(18,19,9),(13,16,8)][f]
   if style=='Walk':curl=[(39,44,16),(33,40,21),(29,38,16),(24,30,14)][f]
  for j in range(3):
   D=rot('Y',spread)@rot('X',sum(curl[:j+1]))@Matrix.Rotation(-spread0,3,'Y')
   Q[name+str(j+1)+suf]=parent@M@D@M.transposed()
 # thumb opposition over the folded fingers
 poses={
 'Open':[(12,-4,9),(9,-.8,8.2),(7.6,.4,7.3)],
 'Fist':[(6.5,-14.4,2.2),(-3.8,-9.8,6.2),(-5.9,3.6,9.3)],
 'Point':[(7.,-12.5,5.),(.5,-10.,7.),(-7.2,-3.,7.2)],
 'Relax':[(8,-7,11),(3,-4,11.1),(-.6,-3,10.6)],
 'Walk':[(7,-9.8,10),(1,-5,11),(-2,-4,9.7)]}
 for j,(a,b) in enumerate(zip([thumb_base,thumb_mcp,thumb_ip],[thumb_mcp,thumb_ip,thumb_tip])):
  v=vv(b)-vv(a);tar=vv(poses[style][j])
  if style in ('Open','Relax','Walk'):
   D=aim(v,tar)
   D=Matrix.Rotation(rad({'Open':0,'Relax':-17,'Walk':-27}[style]),3,tar.normalized())@D
  else:
   n=[(1,-.15,.16),(.52,-.94,.1),(.16,-1,.04)][j]
   if style=='Point':n=[(1,-.3,.1),(.85,-.7,.27),(.55,-1,.06)][j]
   D=frame(tar,n)@frame(v,(.88,.44,-.16)).transposed()
  Q['Thumb'+str(j+1)+suf]=parent@M@D@M.transposed()
def action(name,end):
 a=bpy.data.actions.new(name=name)
 a.use_fake_user=True
 a.use_frame_range=True
 a.frame_start=1;a.frame_end=end
 rig.animation_data_create();rig.animation_data.action=a
 return a
def handpose(style):
 Q={}
 for s,suf in sides:
  fingers(Q,s,suf,style)
 return Q
def eased(t):return t*t*(3-2*t)
def key(frame,Q,offset=(0,0,0)):
 for name,pb in rig.pose.bones.items():
  pn=pb.parent.name if pb.parent else ''
  R=rest[name]
  r=(R.transposed()@Q.get(pn,I).transposed()@Q.get(name,I)@R).to_quaternion()
  if pb.rotation_quaternion.dot(r)<0:r.negate()
  pb.rotation_quaternion=r
  pb.keyframe_insert('rotation_quaternion',frame=frame,group=name)
  if name=='Pelvis':
   pb.location=rest[name].transposed()@vv(offset)*sc
   pb.keyframe_insert('location',frame=frame,group=name)
hands=action('Hands',73)
hands.use_cyclic=False
styles=['Open','Fist','Point','Relax']
for i,style in enumerate(styles):
 n=i*20+1;hands.pose_markers.new(style).frame=n
 Q=handpose(style)
 key(n,Q);key(n+12,Q)
 if i==3:break
 nextpose=handpose(styles[i+1])
 for k in range(1,8):
  mid={}
  for name,v in Q.items():
   u=min(1,k/6.65) if i==0 else k/8
   if "Thumb" in name and i==0:u=max(0,(k-3.6)/4.4) if "Thumb1" in name else max(0,(k-5)/3)
   pn=ad.bones[name].parent.name
   first=Q.get(pn,I).transposed()@v
   last=nextpose.get(pn,I).transposed()@nextpose[name]
   mid[name]=mid.get(pn,I)@first.to_quaternion().slerp(last.to_quaternion(),eased(u)).to_matrix()
  key(n+12+k,mid)
def linear(a):
 for layer in a.layers:
  for st in layer.strips:
   for cb in st.channelbags:
    for fc in cb.fcurves:
     for k in fc.keyframe_points:k.interpolation='LINEAR'
linear(hands)
scene.frame_end=73
scene.frame_set(1)
if os.path.exists('walk.py'):exec(compile(open('walk.py').read(),'walk.py','exec'))
