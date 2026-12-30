from core import *
from top import hands,SHAPE
I=Quaternion()
def rx(a):return Quaternion((1,0,0),radians(a))
def ry(a):return Quaternion((0,1,0),radians(a))
def rz(a):return Quaternion((0,0,1),radians(a))
def begin(arm,n):
 arm.animation_data_create();arm.animation_data.action=None
 a=bpy.data.actions.new(n);arm.animation_data.action=a;a.use_fake_user=True
 for b in arm.pose.bones:b.rotation_mode='QUATERNION';b.matrix_basis=Matrix.Identity(4)
 return a
def rigframe(arm):
 global P,Q,R,offset
 P=arm.pose.bones; Q={}; R={k:b.bone.matrix_local.to_quaternion() for k,b in P.items()}
 offset={}
def setq(k,q,local=False):
 p=P[k].parent
 parent=Q[p.name] if p else I
 if local:q=parent@q
 b=R[k]
 localdelta=b.inverted()@parent.inverted()@q@b
 P[k].rotation_quaternion=localdelta.normalized()
 Q[k]=q
 if p:offset[k]=offset[p.name]+parent@(P[k].bone.head_local-p.bone.head_local)
 else:offset[k]=P[k].bone.head_local.copy()
 return q
def aim(k,v,roll=0,follow=None):
 d=P[k].bone.tail_local-P[k].bone.head_local
 v=Vector(v).normalized()
 if not follow:follow=I
 return setq(k,Quaternion(v,radians(roll))@(follow@d).rotation_difference(v)@follow)
def shift(k,p):
 b=P[k];p=Vector(p)
 b.location=R[k].inverted()@p
 offset[k]+=p
def insert(arm,f,allbones=False):
 for k,b in P.items():
  if k in Q or allbones:b.keyframe_insert('rotation_quaternion',frame=f)
  if k=='Pelvis' or b.location.length>0 or allbones:b.keyframe_insert('location',frame=f)
  if k.startswith('Lid'):b.keyframe_insert('scale',frame=f)
def leg(s,suf,ankle,q,flex=0):
 u='Thigh'+suf;l='Shin'+suf
 hip=offset['Pelvis']+Q['Pelvis']@(P[u].bone.head_local-P['Pelvis'].bone.head_local)
 v=ankle-hip;d=v.length
 a=P[u].length;b=P[l].length
 h=(a*a+d*d-b*b)/(2*d);w=sqrt(max(0,a*a-h*h))
 v.normalize()
 pole=Vector((s*.13,-1,0));perp=(pole-v*pole.dot(v)).normalized()
 knee=hip+v*h+perp*w
 if d>a+b+.0003:print('overreach mm',s,round((d-a-b)*1000,2))
 aim(u,knee-hip,follow=rz(-s*4))
 aim(l,ankle-knee,follow=rz(-s*5))
 setq('Foot'+suf,q)
 setq('Toe'+suf,q@rx(flex))
def step(s,i):
 # 24fps. Heel plant, flat support, toe roll, passing and swing
 t=i%24
 pitch=[-12,-4.8,0,0,0,0,0,0,0,0,1,5.5,13,22,30,35,36,34,28,19,8,-2,-10,-14][t]
 swing=[0]*14+[1.8,6,10,13,16,17,16,12,7,2.7]
 stride=20.
 y=-118+stride*t if t<14 else [152,149,132,104,68,26,-21,-66,-105,-129][t-14]
 x=s*(34+3.5*sin(pi*sm(t,13,24))**2)
 yaw=rz(-s*14.4)
 q=rx(pitch)@yaw
 ankle=world((s*99,8,690))
 new=world((x,8+y,690))
 pivot=world((s*99,8,690))+Vector((0,30.5 if pitch<0 else -81,-62))*S
 new+= (I.to_matrix()-rx(pitch).to_matrix())@(pivot-ankle)
 # solve the contact height against the render mesh, including its ink
 path=soles[s]
 low=(path @ np.array(q.to_matrix())[2]).min()
 new.z=S*swing[t]-low
 # heel at contact, last tread on toe roll
 return new,q
def walking(arm):
 global soles
 soles={}
 shoe=next(m for m in bpy.context.scene.objects if m.name.startswith('14 '))
 for s,suf in sides:
  soles[s]=np.array([np.array(v.co-world((s*99,8,690))) for v in shoe.data.vertices if v.co.x*s>0 and v.co.z<.049])
 a=begin(arm,'Walk')
 for i in range(25):
  rigframe(arm);t=i*pi/12;sn=sin(t);cs=cos(t)
  setq('Root',I)
  setq('Pelvis',rz(-6.45*cs)@ry(-4*sn)@rx(1))
  dx=9*sin(t-.22);dy=1.5*sin(2*t)
  drop=-999
  for side,suffix in sides:
   f=(i if side==1 else i+12)%24
   target=step(side,f)[0]
   hip=offset['Pelvis']+Q['Pelvis']@(P['Thigh'+suffix].bone.head_local-P['Pelvis'].bone.head_local)+vector((dx,dy,0))*S
   a1=P['Thigh'+suffix].length;a2=P['Shin'+suffix].length
   delta=target-hip
   bend=[10,15,20,23,22,19,16,12,10,10,11,11,12,14,12,9]+[8]*8
   req=(-delta.z-sqrt(max(.0001,a1*a1+a2*a2+2*a1*a2*cos(radians(bend[f]))-delta.x**2-delta.y**2)))/S
   drop=max(drop,req)
  # Even out vertical motion while keeping contact on both boots
  drop=[5.3,6.6,7.6,7.2,5.55,3.12,1.1,.7,1.6,3.93,5.66,5.5][i%12]
  shift('Pelvis',vector([dx,dy,drop])*S)
  setq('Spine',rz(.3*cs)@rx(4.9+sin(2*t)*.7)@ry(-1.4*sn))
  setq('Chest',rz(7.25*cos(t-.22))@rx(4.8+sin(2*t-.3)*1.)@ry(2.2*sn))
  setq('Neck',rz(3.1*cos(t-.26))@rx(1.7+.6*sin(2*t-.54)))
  setq('Head',rz(1.8*cos(t-.68))@rx(-1.1+.92*sin(2*t-.96))@ry(-sn*.65))
  setq('Fringe',rx(-1.5+.5*cos(2*t-1.2))@ry(1.6*cos(t-.7)),True)
  setq('Nape',rx(-3+3.1*cos(2*t-1.5))@ry(-2.3*sn),True)
  setq('Reel',rx(2.5*cs)@ry(1.2*cos(2*t-.86)+2.95),True)
  setq('Satchel',rx(-3.5*cs-1)@ry(-3+1.5*sin(2*t-.2)),True)
  for s,suf in sides:
   setq('Locks'+suf,ry(s*(1.85+1.9*sin(2*t-.74)))@rx(2.4*sn),True)
   setq('Clavicle'+suf,rz(2.7*cs)@ry(s*.85*sin(2*t)),True)
   # arms pass outside the reel and pouch
   swing=s*cos(t-.14)
   passing=sin(t-.15)**2
   flare=(.5+.5*cos(2*t-.6-pi))**1.38 if s<0 else 0
   a0=aim('UpperArm'+suf,(s*(.301+.067*passing+.124*flare),.143+.41*swing,-1),s*14)
   a1=aim('Forearm'+suf,(s*(.171+.071*passing+.26*flare),-.22+.46*s*cos(t-.32),-1),s*58)
   aim('Hand'+suf,(s*(.122+.215*flare),-.27+.43*s*cos(t-.49),-1),s*80)
   hands.pose(arm,suf[-1],'relaxed',.92,frame=i+1)
   leg(s,suf,*step(s,i if s==1 else i+12))
  insert(arm,i+1)
 return a
fit={'fist': {'Thumb1': [0.2247, -0.3914, 6.5659], 'Thumb2': [-1.8974, -1.0702, -0.7856], 'Thumb3': [-6.284, -0.2535, 0.1251], 'Index1': [-7.5828, -1.6802, 7.4903], 'Index2': [-5.1185, -0.8136, -2.4817], 'Index3': [-2.4841, 0.0176, -0.3818], 'Middle1': [-4.4985, -5.4753, 1.9654], 'Middle2': [-5.4321, 0.7206, -1.794], 'Middle3': [0.2325, 0.3812, 0.3088], 'Ring1': [3.4818, -2.9788, -1.3023], 'Ring2': [-7.3561, -0.0673, 1.1827], 'Ring3': [2.5286, -0.0899, 0.5752], 'Little1': [-8.449, -0.901, -2.3214], 'Little2': [-2.873, 0.8226, -1.058], 'Little3': [1.5146, 1.0167, -1.3266]}, 'point': {'Thumb1': [-2.2779, -2.2924, 1.3714], 'Thumb2': [0.5233, -0.1039, 0.8612], 'Thumb3': [-3.0679, -0.0045, 0.2724], 'Index1': [0.0, 0.0, 0.0], 'Index2': [0.0, 0.0, 0.0], 'Index3': [0.0, 0.0, 0.0], 'Middle1': [-3.2436, 0.4297, 3.4223], 'Middle2': [-5.3524, -0.7734, -0.0355], 'Middle3': [-8.0014, 0.5173, 0.5237], 'Ring1': [-4.8666, 4.3585, 2.8274], 'Ring2': [-6.2247, -0.8157, 1.0283], 'Ring3': [1.8617, -0.0615, -0.6221], 'Little1': [-4.6072, 2.5956, -1.0967], 'Little2': [-5.7917, -0.7931, 0.5961], 'Little3': [2.5834, -0.1184, -0.9338]}}
def gestures(arm):
 a=begin(arm,'Hands');poses={}
 for n,start in [('open',1),('fist',19),('point',37),('relaxed',55)]:
  for f in (start,start+12):
   rigframe(arm)
   for s,suf in sides:
    hands.pose(arm,suf[-1],n,{'fist':.943,'point':.95,'open':.78,'relaxed':1.}[n])
    if n in ('fist','point'):
     for b,amt in [('Little1',.985),('Little2',.98),('Little3',.91),('Ring3',.93),('Middle3',.919),('Index3',.96)]:
      p=P[b+suf];p.rotation_quaternion=I.slerp(p.rotation_quaternion,amt)
     for b,(x,y,z) in fit[n].items():
      p=P[b+suf];p.rotation_quaternion=p.rotation_quaternion@Quaternion((1.,x*pi/360,s*y*pi/360,s*z*pi/360)).normalized()
     p=P['Middle2'+suf];p.rotation_quaternion=I.slerp(p.rotation_quaternion,.981)
   insert(arm,f,True)
   poses[n]={b.name:b.rotation_quaternion.copy()for b in arm.pose.bones if b.name.startswith(('Thumb','Index'))}
 # Close the other digits first, with the thumb following by one sample.
 for f,alpha in [(16,.36),(17,.575),(18,.784)]:
  for k,q in poses['open'].items():
   if not k.startswith('Thumb'):continue
   P[k].rotation_quaternion=q.slerp(poses['fist'][k],alpha);P[k].keyframe_insert('rotation_quaternion',frame=f)
 # Lead the index with the thumb to give the tip clearance while uncurling.
 for f,alpha,h in [(32,.04,.7),(33,.23,1.),(34,.53,.76),(35,.8,.37),(36,.96,.11)]:
  for k,q in poses['fist'].items():
   val=q.slerp(poses['point'][k],alpha)
   if k.startswith('Thumb'):val=I.slerp(val,1-.404*h)
   P[k].rotation_quaternion=val;P[k].keyframe_insert('rotation_quaternion',frame=f)
 return a
def stress(arm):
 a=begin(arm,'Range test')
 for i in range(7):
  rigframe(arm)
  setq('Root',I)
  setq('Pelvis',rx(9 if i==1 else 0))
  shift('Pelvis',vector([0,0,0]))
  if i==1:shift('Pelvis',vector([0,68,121])*S)
  setq('Spine',rx(22 if i==1 else 0)@rz(26 if i==3 else 0))
  setq('Chest',rx(26 if i==1 else 0)@rz(48 if i==3 else 0))
  setq('Neck',rz(-15 if i==4 else 0))
  setq('Head',rz(-53 if i==4 else 0))
  setq('Jaw',rx(12 if i==5 else 0),True)
  for s,suf in sides:
   P['Lid'+suf].scale[1]=.001 if i==5 else 1.
   setq('Clavicle'+suf,ry(-s*27 if i==2 else 0),True)
   if i==2:
    aim('UpperArm'+suf,(s*.4,-.09,1))
    aim('Forearm'+suf,(s*.04,-.1,1))
    aim('Hand'+suf,(s*.1,-.22,1))
   else:
    if i==1:aim('UpperArm'+suf,(s*.46,-1,0));aim('Forearm'+suf,(s*.1,-1,.22));aim('Hand'+suf,(s*.1,-1,.33))
    else:setq('UpperArm'+suf,I,True);setq('Forearm'+suf,I,True);setq('Hand'+suf,I,True)
   if i==1:leg(s,suf,world((s*99,8,690)),I)
   elif i==6:
    setq('Thigh'+suf,rx(-58 if s>0 else 19))
    setq('Shin'+suf,rx(2 if s>0 else 92))
    setq('Foot'+suf,rx(0 if s>0 else 55))
    aim('UpperArm'+suf,(s*.37,s*.8,-1),s*20)
    aim('Forearm'+suf,(s*.25,-1,-s*.7),s*49)
   else:setq('Thigh'+suf,I,True);setq('Shin'+suf,I,True);setq('Foot'+suf,I,True)
   hands.pose(arm,suf[-1],'fist' if i in (3,6) else 'open',1)
  insert(arm,i+1,True)
 return a
def animate(arm):
 scene=bpy.context.scene;scene.render.fps=24
 arm['hand_shape_R']=arm['hand_shape_L']=SHAPE
 walk=walking(arm);hand=gestures(arm)
 if 'stress' in sys.argv:stress(arm)
 arm.animation_data.action=walk;arm.animation_data.action_slot=walk.slots[0]
 scene.frame_start=1;scene.frame_end=25;scene.frame_set(1)
 for n,f in zip(['Open','Fist','Point','Relax'],[1,19,37,55]):hand.pose_markers.new(n).frame=f
 for n,f in zip(['L • contact','Down','Passing','Up','R • contact','Down','Passing','Up','Loop'],[1,4,7,10,13,16,19,22,25]):walk.pose_markers.new(n).frame=f
