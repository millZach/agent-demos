from math import sin,cos,pi,radians,sqrt
def R(axis,t):return Quaternion(axis,radians(t))
def rx(t):return R((1,0,0),t)
def ry(t):return R((0,1,0),t)
def rz(t):return R((0,0,1),t)
I=Quaternion()
V=lambda *v:Vector(v)
def head(n):return xyz(bones[n][0])/B
def shaft(n):return (xyz(bones[n][1])-xyz(bones[n][0]))/B
ad=bpy.data.armatures.new('Fen | deformation')
arm=links(bpy.data.objects.new('Bog • rig',ad))
arm.show_in_front=False;ad.display_type='OCTAHEDRAL'
ctx=bpy.context
ctx.view_layer.objects.active=arm
arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for name,(a,b,parent) in bones.items():
 ed=ad.edit_bones.new(name)
 ed.head=xyz(a);ed.tail=xyz(b)
 if parent:
  ed.parent=ad.edit_bones[parent]
  ed.use_connect=(ed.parent.tail-ed.head).length<.00001
bpy.ops.object.mode_set(mode='OBJECT')
cols={k:ad.collections.new(k) for k in ['Core','Face','Legs','Arms','Digits','Tail']}
for b0 in ad.bones:
 n=b0.name
 col='Core'
 if n in ['Head','Jaw','Neck']:col='Face'
 if n.startswith('Tail'):col='Tail'
 if n.startswith('Moss'):col='Arms'
 if n.endswith(('.L','.R')):
  if n.split('.')[0] in ['Thigh','Shin','Hock','Foot','Toes']:col='Legs'
  elif n.split('.')[0] in ['Clavicle','UpperArm','Forearm','Palm']:col='Arms'
  else:col='Digits'
 cols[col].assign(b0)
 b0.color.palette='THEME%02d'%({'Core':3,'Face':4,'Legs':6,'Arms':9,'Digits':7,'Tail':2}[col])
rest={b.name:b.matrix_local.to_quaternion() for b in ad.bones}
vg={n:mob.vertex_groups.new(name=n) for n in bones}
for idx,w in enumerate(ws):
 assert abs(sum(w.values())-1)<1e-4 and len(w)<=4
 for k,v in w.items():
  if v>.000001:vg[k].add([idx],float(v),'REPLACE')
mob.parent=arm
md=mob.modifiers.new('Skin','ARMATURE');md.object=arm
ad.pose_position='POSE'
arm.animation_data_create()
def norm(v):
 if v.length<1e-9:raise ValueError('zero vector')
 return v.normalized()
def sstep(t):
 t=max(0,min(1,t));return t*t*(3-2*t)
def ease(x,keys):
 # shape-preserving cubic spline for authored beats
 if x<=keys[0][0]:return keys[0][1:]
 if x>=keys[-1][0]:return keys[-1][1:]
 j=0
 while x>keys[j+1][0]:j+=1
 t0,t1=keys[j][0],keys[j+1][0]
 t=(x-t0)/(t1-t0)
 def slope(i,q):
  if i<=0 or i>=len(keys)-1:return 0
  a,b,c=keys[i-1:i+2]
  l=(b[q]-a[q])/(b[0]-a[0]);r=(c[q]-b[q])/(c[0]-b[0])
  return 0 if l*r<=0 else 2*l*r/(l+r)
 return [(1-sstep(t))*keys[j][q]+sstep(t)*keys[j+1][q]+(t1-t0)*t*(1-t)*((1-t)*slope(j,q)-t*slope(j+1,q)) for q in range(1,len(keys[0]))]
def ik(a,b,v,pole):
 # two segment pole-vector solution from joint to wrist / hock
 l1,l2=shaft(a).length,shaft(b).length
 r=max(abs(l1-l2)+.01,min(v.length,l1+l2-.08))
 u=norm(v)
 t=(r*r+l1*l1-l2*l2)/(2*r)
 m=u*t+norm(pole-u*pole.dot(u))*sqrt(max(0,l1*l1-t*t))
 return shaft(a).rotation_difference(m),shaft(b).rotation_difference(u*r-m)
def fingers(s,S,palm,spread,close,flex,rot):
 for n,ab in [('Spur',-22),('First',-17),('Middle',3),('Outer',25)]:
  for j in range(3):
   name=n+'.0'+str(j+1)+S
   d=shaft(name)
   if n=='Spur':
    fist=[(s*.03,-1,-.24),(s*.83,-.65,-.28),(s*.87,.08,-.48)][j]
   else:
    shift={'First':-.085,'Middle':.024,'Outer':.12}[n]
    fist=[(s*shift,-1,-.24),(s*shift,-.12,1),(s*shift,.86,.47)][j]
   opened=ry(-s*ab*spread)@rx((-1-j*1.2)*flex+spread*(12-j*9))
   if n=='Spur':
    rot[name]=palm@opened.slerp(d.rotation_difference(V(*fist)),close)
   else:
    adj=math.degrees(math.atan2(d.x,-d.z))
    vec=ry(adj)@d
    start=math.degrees(math.atan2(-vec.y,-vec.z))
    angle=[79,163,225][j]-start
    target=rx(-angle*close)@ry((adj-s*shift*44)*close)
    rot[name]=palm@target@opened.slerp(I,close)
# frames, center displacement, pelvis and chest pitches, yaw, bank, neck, skull and jaw
beats=[
 (1, 0,0,0,   0,0,0,0,   0,0,0,0),
 (7,-2,4,-23, 4,9,-3,0, 9,7,-4,3),
 (13,1,15,7, -3,-12,3,1, -19,-13,2,11),
 (18,5,18,18,-6,-20,9,3, -29,-26,6,34),
 (22,8,14,19,-5,-21,13,3, -28,-29,7,54),
 (25,14,13,17,-5,-19,18,3,-26,-25,9,51),
 (28,21,16,10,-5,-14,30,6, -21,-16,13,45),
 (30,23,10,3,-1,-6,35,7,-9,-7,12,37),
 (33,14,-13,-12,4,8,11,2, 5,0,2,23),
 (35,3,-24,-25,8,18,-17,-4,16,6,-7,16),
 (38,-15,-24,-30,8,23,-34,-8,19,7,-15,12),
 (42,-20,-17,-26,6,20,-32,-7,17,6,-16,10),
 (47,-10,-3,-13,3,9,-16,-3,6,-2,-7,8),
 (53,2,3,3,0,-2,2,1,-3,-6,1,2),
 (59,1,0,-2,0,1,1,0,1,1,0,0),
 (65,0,0,0,0,0,0,0,0,0,0,0)]
# Wrist paths in shoulder space and palm orientations, spread, grip, flex
restpose=(93,-61,-238,0,0,0,0,0,0)
rake=[
 (1,*restpose),(7,70,-89,-226,-5,-7,0,-.12,.12,2),
 (13,151,-125,-135,29,-12,5,.34,0,0),
 (18,212,-124,-20,67,-3,8,.94,0,0),
 (22,226,-102,50,98,9,6,1,0,-3),
 (26,237,-79,72,110,1,4,1,0,-2),
 (30,246,-55,102,118,-10,5,.93,0,0),
 (32,189,-179,62,96,-44,9,.85,0,2),
 (34,27,-268,-26,93,-83,17,.78,0,5),
 (36,-106,-229,-89,102,-92,21,.56,0,7),
 (38,-154,-170,-113,111,-92,28,.32,0,5),
 (41,-124,-156,-131,90,-91,30,.03,0,3),
 (46,10,-172,-176,21,-53,14,.06,.15,0),
 (51,98,-105,-221,0,-6,0,.02,.08,1),
 (56,112,-40,-237,6,3,1,.04,0,0),
 (61,96,-60,-238,1,0,0,0,0,0),(65,*restpose)]
brace=[
 (1,*restpose),(7,78,-88,-223,-4,-9,0,-.1,.08,1),
 (13,154,-131,-138,32,-12,-4,.53,0,0),
 (18,199,-155,-23,65,1,-9,.97,0,0),
 (22,204,-146,27,90,0,-9,1,0,-3),
 (26,176,-174,1,73,-8,-12,.89,0,0),
 (30,84,-192,-53,35,-21,-9,.36,.38,0),
 (33,67,-178,-110,12,-27,3,0,1,0),
 (36,122,-116,-169,29,-19,8,0,1,0),
 (40,157,-30,-177,38,-13,9,0,1,0),
 (44,143,-46,-202,31,-14,5,0,.93,0),
 (48,105,-87,-218,14,-12,0,.07,.48,0),
 (53,81,-92,-223,0,-8,0,.09,.11,1),
 (59,97,-50,-237,1,1,0,0,0,0),(65,*restpose)]
def pose(action,frame):
 r={'Root':I}
 walking=action=='Walk'
 th=(frame-1)/32*2*pi
 if walking:
  phase=th-.24
  shift=V(12*sin(phase),0,-3-7*cos(2*th-1.1))
  hipyaw=-5*cos(phase)
  yaw=6.3*cos(phase-.15)
  pitch=3.5+1.8*sin(2*th)
  bank=-3*sin(phase)
  hp=1.1+1.2*cos(2*th)
  npit=2.8+2.0*sin(2*th-.65)
  headpitch=1.4+1.3*sin(2*th-1.4)
  hyaw=2*cos(phase-.7)
  jaw=1.1+1.02*sin(2*th-1)
 else:
  dx,dy,dz,hp,pitch,yaw,bank,npit,headpitch,hyaw,jaw=ease(frame,beats)
  shift=V(dx,dy,dz)
  yaw*=-.82
  hyaw*=-.5
  hipyaw=.26*yaw
 r['Hips']=rz(hipyaw)@ry(-.34*bank)@rx(hp)
 r['Spine']=rz(.47*yaw+.53*hipyaw)@ry(.45*bank)@rx(.55*pitch+.45*hp)
 r['Chest']=rz(yaw)@ry(bank)@rx(pitch)
 r['Neck']=rz((hyaw+yaw)*.5)@ry(bank*.6)@rx(npit)
 r['Head']=rz(hyaw)@ry(bank*.42)@rx(headpitch)
 r['Jaw']=r['Head']@rx(jaw)
 # unwinding caudal chain
 for j in range(6):
  if walking:
   bend=(6.5+j*2.8)*cos(th-j*.45-.38)
   curl=3.4*sin(th*2-j*.59)+1.9*j
  else:
   bend,curl=ease(frame-j*1.6,[(1,0,0),(8,2,-2),(19,-6,6),(31,12,0),(40,-13,-9),(51,2,1),(56,0,0)])
   bend*=-.41-j*.19
   curl*=.38+j*.18
  r['Tail.%02d'%(j+1)]=rz(bend)@rx(curl)
 for s,S in [(1,'.L'),(-1,'.R')]:
  hip,shin,hock,foot,toe=['Thigh'+S,'Shin'+S,'Hock'+S,'Foot'+S,'Toes'+S]
  hippos=head('Hips')+shift+r['Hips']@(head(hip)-head('Hips'))
  mv=V(0,0,0);toeangle=lift=0;tilt=0
  if walking:
   t=((frame-1)/32+(0 if s==1 else .5))%1
   # plant at a constant backward speed for 18 frames
   t0=18/32
   if t<t0:
    slide=-63+t/t0*126
    tilt=16*sstep((t-.5)/(t0-.5))
   else:
    z=(t-t0)/(1-t0)
    slide=63-126*sstep(z)+98*z*(1-z)*(1-2*z)
    lift=40*sin(z*pi)**1.8
    tilt=ease(z,[(0,16),(.24,22),(.67,1.8),(.88,-1),(1,0)])[0]
    mv.x=s*sin(pi*z)**2*10
    toeangle=tilt*(sin(z*pi)**.9)
   mv+=V(0,slide,lift)
   footpivot=V(122*s,-58,0)
   mv+=footpivot+rx(tilt)@(head(foot)-footpivot)-head(foot)
   ang=-.201*(slide-shift.y)+.18*lift
  else:
   ang=shift.y*.13+shift.z*.09
  if walking:
   # keep the contact pad planted through hind-limb push off
   if t<t0:mv.z-=min(2.8,tilt*.32)
  r[foot]=rx(tilt);r[toe]=rx(toeangle)
  r[hock]=ry(.03*shift.x)@rx(ang)
  hockpos=head(foot)+mv-r[hock]@shaft(hock)
  r[hip],r[shin]=ik(hip,shin,hockpos-hippos,V(.23349*s,-.9323,-.27624))
  clav,up,fore,palm=['Clavicle'+S,'UpperArm'+S,'Forearm'+S,'Palm'+S]
  if walking:
   c=s*cos(phase-.11);st=s*sin(phase-.11)
   dx=103-4*st;dy=-56+73*c;dz=-228-13*c+11*st
   alpha=4-2*st;beta=14*c+6*st;gamma=2*c
   spread=.055+.07*st;close=.08+.05*c;flex=1.2+st
  else:
   dx,dy,dz,alpha,beta,gamma,spread,close,flex=ease(frame,brace if s==1 else rake)
  raise0=sstep((dz+230)/225)
  r[clav]=r['Chest']@ry(-s*13*raise0)@rz(-s*sstep((-dy-100)/145)*13)
  plane=rz(yaw)@ry(bank)@rx(.36*pitch)
  if walking:plane=rz(yaw*.66)@ry(bank*.8)
  pole=V(s*(.065+.41*raise0+.54*sstep((35-dx)/140)),.972-.24*raise0,-.224-1.07*raise0)
  wrist=plane@V(dx*s,dy,dz)
  r[up],r[fore]=ik(up,fore,wrist,plane@pole)
  r[palm]=plane@rz(gamma)@ry(-s*alpha)@rx(beta)
  if s==-1 and not walking:
   # radius and ulna share the axial twist with the wrist
   twist=ease(frame,[(1,0),(24,8),(30,3),(33,15),(35,45),(39,62),(42,55),(47,7),(53,0)])[0]
   axis=(r[fore]@shaft(fore)).normalized()
   r[fore]=Quaternion(axis,-radians(twist))@r[fore]
  fingers(s,S,r[palm],spread,close,flex,r)
  for k,base in [('Shoulder',up),('Cuff',fore)]:
   for j,back in enumerate(['Near','Far']):
    label='Moss.'+k+back+S
    if label not in bones:continue
    a=r[base]
    if walking:
     sway=6.5*s*sin(th-.36-j*.42)
     sidebend=2*sin(th*2)
    else:
     sway,sidebend=ease(frame-.65*j,[(1,0,0),(8,4,1),(16,-5,6),(24,1,-4),(31,8,6),(35,-26,-23),(40,15,8),(46,-7,-5),(53,4,3),(60,-1,0),(64,0,0)])
     if s==1:sway*=.45;sidebend*=.45
    fall=norm(V(.04*s,(-1 if not j else 1)*.13,-1))
    original=a@V(0,0,-1)
    damp=I.slerp(original.rotation_difference(fall),.69 if k=='Shoulder' else .74)
    r[label]=rx(sway)@ry(sidebend)@damp@a
 return shift,r
def animate(action,count):
 act=bpy.data.actions.new(action);act.use_fake_user=True
 arm.animation_data.action=act
 last={}
 for frame in range(1,count+1):
  shift,r=pose(action,frame)
  for n,(a,b,parent) in bones.items():
   pb=arm.pose.bones[n]
   if n=='Hips':
    pb.location=rest[n].inverted()@(shift*B)
    pb.keyframe_insert(data_path='location',frame=frame,group=n)
   if parent is None:continue
   q=rest[n].inverted()@r[parent].inverted()@r[n]@rest[n]
   if n in last and q.dot(last[n])<0:q.negate()
   q.normalize();last[n]=q.copy()
   pb.rotation_mode='QUATERNION'
   pb.rotation_quaternion=q
   pb.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=n)
 for layer in act.layers:
  for strip in layer.strips:
   for bag in strip.channelbags:
    for fc in bag.fcurves:
     for k in fc.keyframe_points:k.interpolation='LINEAR'
 act.use_frame_range=True
 act.frame_start=1;act.frame_end=count
 print('ACTION',act.name,len(act.slots),act.frame_range[:],flush=True)
 return act
walk=animate('Walk',33)
attack=animate('Attack',65)
sc.frame_start=1;sc.frame_end=65
sc.frame_set(1)
arm.animation_data.action=attack
ctx.view_layer.update()
