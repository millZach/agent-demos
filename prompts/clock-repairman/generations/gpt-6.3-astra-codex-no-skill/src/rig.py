arm=bpy.data.armatures.new('Journeyman   •   Skeleton')
rig=bpy.data.objects.new('Clockmaker',arm)
root.objects.link(rig)
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
boneInfo={};collections= {}
def bone(name,head,tail,parent=None,group='Torso',roll=Y,link=True):
 bn=arm.edit_bones.new(name);bn.head=W(head);bn.tail=W(tail)
 if parent:
  bn.parent=arm.edit_bones[parent]
  if link and (bn.parent.tail-bn.head).length<.0001:bn.use_connect=True
 if abs(unit(V(head)-V(tail)).dot(roll))<.99:bn.align_roll(D(roll))
 boneInfo[name]=(V(head),V(tail),parent)
 if group not in collections:collections[group]=arm.collections.new(group)
 collections[group].assign(bn)
bone('root',(0,0,742),(0,0,700),group='Root')
bone('hips',(0,-14,350),(0,-17,294),'root')
bone('spine',(0,-17,294),(0,-12,213),'hips')
bone('chest',(0,-12,213),(0,-9,132),'spine')
bone('neck',(0,-9,132),(0,-10,92),'chest')
bone('head',(0,-10,92),(0,-13,22),'neck')
for s in [-1,1]:
 su=lr(s)
 bone('clavicle'+su,(s*13,-8,147),shoulder(s),'chest','Arms')
 bone('upper_arm'+su,shoulder(s),elbow(s),'clavicle'+su,'Arms')
 bone('forearm'+su,elbow(s),wrist(s),'upper_arm'+su,'Arms')
 bone('hand'+su,wrist(s),wrist(s)+basis(s)[2]*40.5,'forearm'+su,'Hands',basis(s)[1])
 for k in range(5):
  pts=fingers[s,k]
  for j in range(3):
   bn=digitNames[k]+'.0'+str(j+1)+su
   bone(bn,pts[j],pts[j+1],'hand'+su if j==0 else digitNames[k]+'.0'+str(j)+su,'Fingers'+su,basis(s)[1])
 bone('thigh'+su,hip(s),knee(s),'hips','Legs')
 bone('shin'+su,knee(s),ankle(s),'thigh'+su,'Legs')
 bone('foot'+su,ankle(s),toe(s),'shin'+su,'Feet',Z)
 bone('toe'+su,toe(s),toe(s)+V((s*8,-30,-.5)),'foot'+su,'Feet',Z)
bone('wrench.front',(-53,-62,313),(-60,-77,397),'hips','Gear')
bone('wrench.back',(-58,28,313),(-72,42,397),'hips','Gear')
bone('cord',(0,36,309),(0,49,378),'hips','Gear')
bpy.ops.object.mode_set(mode='OBJECT')
arm.display_type='OCTAHEDRAL';rig.show_in_front=False
for b in arm.bones:
 b.color.palette='THEME04' if b.name.endswith('.L') else 'THEME02' if b.name.endswith('.R') else 'THEME09' if b.name in ('cord','wrench.front','wrench.back') else 'THEME03'
for ob in model.objects:
 for grp in ob.vertex_groups:assert grp.name in arm.bones,grp.name
 ob.parent=rig
 md=ob.modifiers.new('Skin   •   Clockmaker','ARMATURE')
 md.object=rig
 md.use_vertex_groups=True
rig.animation_data_create()
ID=Q()
def rot(v,deg):return Q(unit(v),radians(deg))
def toward(v,w):return D(v).rotation_difference(D(w))
def frame3(d,u):
 a=unit(D(d));b=proj(D(u),a);c=a.cross(b)
 return M((a,b,c)).transposed().to_quaternion()
def align(d,u,dd,uu):return frame3(dd,uu)@frame3(d,u).inverted()
def pose(m,offset=V((0,0,0)),frame=1):
 for name,(h,t,parent) in boneInfo.items():
  bone=rig.pose.bones[name]
  qparent=m.get(parent,ID);q=m.get(name,qparent)
  m[name]=q
  rest=arm.bones[name].matrix_local.to_quaternion()
  qloc=rest.inverted()@qparent.inverted()@q@rest
  if qloc.dot(bone.rotation_quaternion)<0:qloc.negate()
  bone.rotation_quaternion=qloc.normalized()
  bone.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=name)
  if name=='hips':
   bone.location=rest.inverted()@(D(offset)*S)
   bone.keyframe_insert(data_path='location',frame=frame,group=name)
def newAction(name,start,end):
 act=bpy.data.actions.new(name);act.use_fake_user=True
 rig.animation_data.action=act
 for bone in rig.pose.bones:bone.matrix_basis=M.Identity(4)
 act.use_frame_range=True;act.frame_start=start;act.frame_end=end
 return act
def freeze(act):
 for f in act.layers[0].strips[0].channelbags[0].fcurves:
  for k in f.keyframe_points:k.interpolation='LINEAR'
def handpose(m,s,kind,thumb=None):
 # angular controls for each pose, little finger through index
 suf=lr(s)
 U,N,T=basis(s);qhand=m['hand'+suf]
 for k in range(4):
  pts=fingers[s,k]
  e=unit(pts[1]-pts[0])
  if kind=='wide':
   spread=[-24,-8.5,6,21][k];bends=[-6,3,3]
  elif kind=='point' and k==3:
   spread=1;bends=[0,1,1]
  elif kind in ('fist','point'):
   spread=[3.4,1,-.2,-2.8][k];bends=[[72,91,65],[74,93,64],[76,94,63],[73,93,62]][k]
  elif kind=='still':
   spread=[-6,-1,2,6][k];bends=[5,11,9]
  else:
   amount=1.65 if kind=='walk' else 1
   spread=[-5.6,-2,1.5,4.1][k];bends=[(13-.8*k)*amount,(23-2.5*k)*amount,(14-k)*amount]
  q=qhand
  for j in range(3):
   if j==0:q=q@rot(D(T).cross(D(U)),spread-math.degrees(math.asin(e.dot(U))))
   q=q@rot(D(e).cross(D(N)),bends[j])
   m[digitNames[k]+'.0'+str(j+1)+suf]=q
 # Thumb opposition. Directions here are expressed in the palm's coordinate system.
 ds={'wide':[(.885,.125,.48),(.91,.14,.43),(.93,.11,.38)],
     'still':[(.58,.14,.81),(.52,.1,.83),(.52,.11,.84)],
     'relax':[(.59,.28,.78),(.46,.33,.82),(.31,.32,.905)],
     'walk':[(.568,.44,.74),(.33,.485,.81),(.075,.46,.88)],
     'pass':[(.835,.53,.35),(.3,.8,.57),(-.12,.7,.69)],
     'fist':[(.61,.73,.391),(-.17,.78,.6),(-.91,.21,.45)],
     'point':[(.53,.76,.47),(-.4,.78,.4),(-.82,.27,.43)]}[thumb or kind]
 pts=fingers[s,4]
 for j,d in enumerate(ds):
  v=hand_axes(s,d)
  q0=toward(pts[j+1]-pts[j],v)
  m['thumb.0'+str(j+1)+suf]=qhand@q0
hands=newAction('Hands',1,73)
for frame,kind,thumb in [(1,'wide',None),(13,'wide',None),(18,'fist','pass'),(21,'fist',None),(33,'fist',None),(36,'fist','pass'),(39,'point','pass'),(41,'point',None),(53,'point',None),(56,'point','pass'),(61,'relax',None),(73,'relax',None)]:
 m={}
 for s in (-1,1):
  m['hand'+lr(s)]=ID
  handpose(m,s,kind,thumb)
 pose(m,frame=frame)
freeze(hands)
if os.path.exists('walk.py'):run('walk')
