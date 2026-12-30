if 'anim' in args or 'save' in args:
 for l in limbs:arm['hand_shape_'+l]=.075
 def RX(x):return Quat(X,rad(x))
 def RY(y):return Quat(Y,rad(y))
 def RZ(z):return Quat(U,rad(z))
 I=Quat();B=arm.pose.bones
 qr={n:b.bone.matrix_local.to_quaternion() for n,b in B.items()}
 def begin(name):
  act=bpy.data.actions.new(name);act.use_fake_user=True;arm.animation_data_create();arm.animation_data.action=act
  for b in B:b.rotation_mode='QUATERNION';b.matrix_basis=Mat.Identity(4)
  return act
 def frame(n):
  global f,motion,location
  f=n;motion={};location={}
 def rot(n,q,move=None):
  p=bones[n][2];pq=motion.get(p,I);motion[n]=q
  if move==None:move=Vec((0,0,0))
  location[n]=bones[n][0]+move if not p else location[p]+pq@(bones[n][0]-bones[p][0])+move
  b=B[n];b.rotation_quaternion=qr[n].inverted()@pq.inverted()@q@qr[n];b.keyframe_insert("rotation_quaternion",frame=f,group=n)
  if n=='Hips':
   b.location=qr[n].inverted()@(move*S);b.keyframe_insert("location",frame=f,group=n)
 def local(n,q=I):rot(n,motion[bones[n][2]]@q)
 def swing(n,target,roll=0):
  axis=(target-location[bones[n][2]]-motion[bones[n][2]]@(bones[n][0]-bones[bones[n][2]][0])).normalized()
  rot(n,Quat(axis,rad(roll))@(bones[n][1]-bones[n][0]).rotation_difference(axis))
 def rest_keys():
  for n in bones:
   if n[-3:-2] in ('1','2','3') and n.startswith(hands.FINGERS):continue
   rot(n,I)
 def legs_at(l,t):
  s,a,b,c,d=legdata[l]
  # flat portion of the sole moves exactly 20 units per frame
  phase=t%24
  y=-120+20*phase
  if phase>12:
   y=sample([(12,120),(13,137),(14,144),(15,139),(16,117),(17,84),(18,39),(19,-12),(20,-61),(21,-104),(22,-130),(23,-134),(24,-120)],phase)[0]
  angle=sample([(0,-10),(1,-4),(2,0),(8,0),(9,1.1),(10,4),(11,10),(12,18),(13,26),(14,30),(15,30),(16,27),(17,23),(18,17),(19,11),(20,3),(21,-4),(22,-9),(23,-12),(24,-10)],phase)[0]
  lift=sample([(0,0),(12,0),(13,2.8),(14,8.4),(15,13.8),(16,19),(17,23),(18,26),(19,27),(20,25.7),(21,21.5),(22,13),(23,4.6),(24,0)],phase)[0]
  if angle<0:
   shift=Vec((0,21,-56.6));adj=shift-RX(angle)@shift
  else:
   shift=Vec((0,-46,-44));adj=shift-RX(angle)@shift
  foot=RX(angle)@RZ(-s*3)
  toe=RX(min(0,angle) if phase<13 else angle*sm(13,17,phase))@RZ(-s*3)
  return Vec((s*(36+8*sm(12,17,phase)*(1-sm(18,24,phase))),y, -737+lift))+adj,foot,toe
 def ik(l,goal,rfoot,rtoe):
  s,a,b,c,d=legdata[l];hip=location[HIP]+motion[HIP]@(a-bones[HIP][0])
  along=(goal-hip).normalized();r=(goal-hip).length
  p=Vec((s*.093,-1,0));p=(p-p.dot(along)*along).normalized()
  l1=(b-a).length;l2=(c-b).length;ad=clamp((r*r+l1*l1-l2*l2)/(2*r),0,l1)
  knee=hip+ad*along+p*sqrt(max(0,l1*l1-ad*ad))
  swing('Thigh.'+l,knee)
  swing('Shin.'+l,goal)
  rot('Foot.'+l,rfoot);rot('Toe.'+l,rtoe)
  return deg(atan2(knee.y-hip.y,hip.z-knee.z))
 walk=begin('Walk')
 for i in range(25):
  frame(i+1);a=tau*i/24
  rot('Root',I)
  down=sample([(0,12.5),(1,13.7),(2,14.8),(3,13.5),(4,10),(5,6.8),(6,4),(7,3.6),(8,4.8),(9,6.9),(10,8.8),(11,10.7),(12,12.5)],i%12)[0]
  hipq=RZ(-5*cos(a))@RY(-3.1*sin(a-.28))@RX(1.25*sin(2*a))
  goals={l:legs_at(l,i+(0 if l=='L' else 12)) for l in limbs}
  lean=7.9*sin(a-.04)
  for l in limbs:
   s,h,b,c,d=legdata[l];target=goals[l][0]
   q=bones[HIP][0]+hipq@(h-bones[HIP][0])+X*lean
   dx,dy,dz=q-target
   down=max(down,dz-sqrt(((b-h).length+(c-b).length-.68)**2-dx*dx-dy*dy))
  rot(HIP,hipq,Vec((lean,0,-down)))
  rot('Spine',RX(2.6+.85*sin(a*2-.5))@RY(-1.6*sin(a))@RZ(.7*cos(a)))
  rot(CHEST,RZ(5.3*cos(a-.28))@RX(3.3+.85*sin(a*2-.9))@RY(1.9*sin(a)))
  rot('Neck',RZ(1.87*cos(a-.4))@RX(1.1))
  rot(HEAD,RZ(-1.52*cos(a-.65))@RX(.6+.82*sin(2*a-.66))@RY(-.7*sin(a-.37)))
  local('Pony',RZ(6.2*sin(a-.77))@RX(1+3.9*sin(2*a-1.23)))
  local('Pony.02',RY(-4*sin(a-1.28))@RX(1.5+4*sin(2*a-1.94)))
  local('Pony.03',RY(-6*sin(a-1.75))@RX(5.6*sin(2*a-2.85)))
  angles={l:ik(l,*goals[l]) for l in limbs}
  lead=min(angles.values());trail=max(angles.values())
  for l,(s,h,e,c) in limbs.items():
   local('Tendril.'+l,RX(-4.9+1.62*sin(2*a-.4))@RY(1.1*sin(a)))
   local('Tip.'+l,RX(-2+3*sin(2*a-1.7))@RY(2.3*sin(a-1)))
   local('Clavicle.'+l,RZ(1.52*cos(a-.25))@RX(-s*3*cos(a))@RY(1.65*sin(a-.38)))
   # elbow swing with a small lag, then wrist
   sh=location['Clavicle.'+l]+motion['Clavicle.'+l]@(h-bones['Clavicle.'+l][0])
   aft=s*cos(a-.29)
   space=sm(.02,.84,aft) if s==1 else .68*sm(.22,.95,-aft)
   el=sh+Vec((s*(23.25+5.5*space),10+25*aft,-67)).normalized()*(e-h).length
   swing('UpperArm.'+l,el)
   wr=el+Vec((s*(27.2+9*space),-20+40*s*cos(a-.49),-104)).normalized()*(c-e).length
   swing('Forearm.'+l,wr)
   local('Hand.'+l)
   lift=lead*.65+angles[l]*.22-1.12+.86*sin(2*a-.6)+3.2*sm(24,13,-lead)-1.53*sm(.26,1,cos(2*a-2.64))
   rot('Hem.Front.'+l,RZ(-3.8*cos(a))@RX(lift))
   local('Drape.'+l,RX(5.2+10.2*sm(0,23,angles[l]-lead)+2.6*cos(2*a-.5)))
   rot('Hem.Back.'+l,RZ(-3.5*cos(a))@RX(max(-3,trail*.47+angles[l]*.12+3.2+3.4*sin(2*a-.95))))
   local('Gore.'+l,RY(s*(4.05+.63*sin(2*a-1.1)))@RX(-1.76+.93*sin(2*a-.6)))
  local('Ring',RX(-.3+min(lead,0)*.23)@RY(3.75*sin(a-.7)))
  local('Lantern',RX(-6.1+min(lead,0)*.49+3.2*cos(a-1))@RY(4.35+4.7*sin(a-1.35)))
  local('Case',RX(1.8*sin(2*a-1.1)))
  for k in ['A','B']:local('Sash.'+k,RX(lead*.713-1.5+2.8*sin(2*a-1.84))@RY(3.6*sin(a-(1.19 if k=='A' else .53))))
 fingerkeys={}
 def digits(l,name,i):
  hands.pose(arm,l,name,frame=None)
  for bn in hands.BONES:
   if not bn[-1].isdigit():continue
   b=B[bn+'.'+l];q=b.rotation_quaternion.copy();s=1 if l=='L' else -1
   if name=='relaxed':q=I.slerp(q,.58 if bn.startswith('Thumb') else .66 if arm.animation_data.action==walk else .46)
   if name=='open' and bn.startswith('Thumb'):q=q@RX(12.85 if bn=='Thumb1' else 4.78)
   if name in ('fist','point'):
    if bn=='Little1':q=q@RX(-10.6)@RZ((-4.6 if name=='point' else -3)*s)
    if bn=='Thumb1':q=q@RZ((4.68 if name=='point' else 5.93)*s)
    if bn=='Thumb2':q=q@RZ(-1.7*s)
    if bn=='Thumb3':q=q@RZ(-7.4*s)
    if bn=='Index1' and name=='fist':q=q@RZ(6.14*s)
    if bn=='Middle1':q=q@RZ(2.65*s)
    if bn=='Ring1':q=q@RZ(-.24*s)
    if bn=='Little2':q=q@RX(-7)
    if bn=='Little3':q=q@RX(-6)
    if bn=='Ring2':q=q@RX(-4)
    if bn=='Middle2':q=q@RX(-6.5)
    if bn=='Index2' and name=='fist':q=q@RX(-3.5)
   fingerkeys[(l,name,bn)]=q.copy()
   b.rotation_quaternion=q;b.keyframe_insert('rotation_quaternion',frame=i,group=b.name)
 for l in limbs:
  hands.hang(arm,l,range(1,26),turn=84,trail=5.1,fingers=None)
  for j in [1,25]:digits(l,'relaxed',j)
 gestures=begin('Hands')
 for f0,f1,name in [(1,13,'open'),(21,33,'fist'),(41,53,'point'),(61,73,'relaxed')]:
  gestures.pose_markers.new(name.capitalize()).frame=f0
  for i in (f0,f1):
   frame(i);rest_keys()
   for l,(s,h,e,c) in limbs.items():
    rot('Hand.'+l,RY(7.4*s))
    digits(l,name,i)
 # Lead with the little finger when closing. Lift the thumb to let the index pass.
 for l,(s,h,e,c) in limbs.items():
  for t,start,end in [(13,'open','fist'),(33,'fist','point'),(53,'point','relaxed')]:
   for bn in hands.BONES:
    if not bn[-1].isdigit():continue
    b=B[bn+'.'+l]
    q0=fingerkeys[l,start,bn];q1=fingerkeys[l,end,bn]
    for j in range(1,8):
     thumb=bn.startswith('Thumb')
     u=j/8
     delay={'Little':-.08,'Ring':-.051,'Middle':-.032,'Index':.018,'Thumb':.128}[bn[:-1]] if t==13 else (-.048 if thumb else .049) if t==33 else {'Little':.064,'Ring':.018,'Middle':.01,'Thumb':-.185,'Index':-.016}[bn[:-1]]
     delay+=.013*s
     v=sm(0,1,u-delay*4*u*(1-u))
     q=q0.slerp(q1,v)
     bell=sin(pi*u**.692)**2
     if t==33 and bn=='Thumb1':q=q@RZ(s*17.1*bell)
     if t==33 and bn=='Thumb2':q=q@RX(-10.4*bell)
     if t==53 and bn=='Thumb1':q=q@RZ(s*5.4*bell)
     b.rotation_quaternion=q;b.keyframe_insert('rotation_quaternion',frame=t+j,group=b.name)
 arm.animation_data.action=walk;sc.frame_set(1)
 bpy.context.view_layer.update()

