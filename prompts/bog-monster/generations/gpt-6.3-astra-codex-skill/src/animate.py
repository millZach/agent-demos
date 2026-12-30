# Motion in armature space. Solve digitigrade legs from sole paths and
# bake ordinary local-bone tracks so there are no engine-side IK dependencies.
from math import sqrt,acos,atan2,exp
from mathutils import Euler
bones=arm.data.bones
pb=arm.pose.bones
head0={n:bones[n].head_local.copy() for n in B}
tail0={n:bones[n].tail_local.copy() for n in B}
bases={n:bones[n].matrix_local.to_quaternion() for n in B}
delta={n:tail0[n]-head0[n] for n in B}
scl=.0045
def xyz(x=0,y=0,z=0):return Vector((x,y,z))
def smooth(k):
 k=max(0,min(1,k));return k*k*(3.-2*k)
def lerp(a,b,k):return a*(1-k)+b*k
def rot(x=0,y=0,z=0):return Euler(tuple(map(radians,(x,y,z))),'XYZ').to_quaternion()
def around(axis,deg):return Quaternion(axis,radians(deg))
def aim(a,b):return a.normalized().rotation_difference(b.normalized())
def axisframe(a,d):
 z=a.normalized();y=z.cross(d).normalized();x=y.cross(z)
 return Matrix((x,y,z)).transposed().to_quaternion()
def orient(a,b,side):return axisframe(b,side)@axisframe(a,side).inverted()
def curve(f,keys): # monotone cubic, linear timing across passing poses
 if f<=keys[0][0]:return keys[0][1]
 if f>=keys[-1][0]:return keys[-1][1]
 def slope(i):
  if i==0 or i>=len(keys)-1:return 0
  p,a=keys[i-1];t,b=keys[i];q,c=keys[i+1]
  d=(b-a)/(t-p);e=(c-b)/(q-t)
  return 2*d*e/(d+e) if d*e>0 else 0
 for j,((p,a),(q,b)) in enumerate(zip(keys,keys[1:])):
  if f<=q:
   u=(f-p)/(q-p)
   return lerp(a,b,smooth(u))+(q-p)*u*(1-u)*((1-u)*slope(j)-u*slope(j+1))
world={};joint={};qlast={};active=set()
def place(n,q=None,offset=None):
 par=B[n][0];parentq=world[par] if par else rot()
 origin=joint[par]+parentq@(head0[n]-head0[par]) if par else head0[n]
 if q is None:q=parentq
 q.normalize()
 world[n]=q
 joint[n]=origin+(offset if offset is not None else xyz())
 local=bases[n].inverted()@parentq.inverted()@q@bases[n]
 if n in qlast and qlast[n].dot(local)<0:local.negate()
 qlast[n]=local
 pb[n].rotation_quaternion=local
 if offset is not None:pb[n].location=bases[n].inverted()@(parentq.inverted()@offset)
def leg(s,phase=0,attack=False,load=0):
 end='.L' if s==1 else '.R'
 a='Thigh'+end;b='Shin'+end;c='Hock'+end;d='Foot'+end
 h=joint['Pelvis']+world['Pelvis']@(head0[a]-head0['Pelvis'])
 if attack:
  back=0;lift=0;pitch=0;abduct=0;toe=0
  angle=-8.5*load;twist=0
 else:
  # One stride equals 264 chart units (1.188 m). Stance lasts 23 of 40 intervals.
  p=phase%1.;contact=23/40
  t=max(0,(p-contact)/(1.-contact))
  back=(p-.5*contact-smooth(t))*264
  lift=56*sin(pi*t)**2*(1+.21*cos(pi*t))
  pitch=curve(t,[(0,0),(.29,22),(.6,7),(.82,-5),(1,0)])
  toe=curve(t,[(0,0),(.22,-12),(.56,6),(.9,0),(1,0)])
  abduct=10.*sin(pi*t)**2
  angle=10*sin(2*pi*p-.5)+.071*back-9*sin(pi*t)**2
  twist=3*sin(pi*t)**2
 qfoot=rot(pitch,0,s*twist)
 pivot=vec((111*s,586 if pitch>=0 else 707,674))
 ankle=pivot+qfoot@(head0[d]-pivot)+scl*xyz(abduct*s,back,lift)
 qheel=rot(angle,0,twist*s*.55)
 target=ankle-qheel@delta[c]
 v=target-h
 l1,l2=delta[a].length,delta[b].length
 length=v.length
 if length>l1+l2-1e-4:raise RuntimeError(('reach',a,length,l1+l2))
 axis=v.normalized()
 pole=delta[a].normalized()+xyz(.048*s*load,0,0)
 pole=(pole-axis*pole.dot(axis)).normalized()
 proj=(l1*l1-l2*l2+length*length)/(2*length)
 knee=h+axis*proj+pole*sqrt(max(0,l1*l1-proj*proj))
 place(a,aim(delta[a],knee-h));place(b,aim(delta[b],target-knee))
 place(c,qheel);place(d,qfoot)
 for i in [1,2,3]:place('Toe.%02d'%i+end,qfoot@rot(toe*(1-abs(i-2)*.14)))
def digits(s,spread=0,fist=0,curl=0):
 end='.L' if s==1 else '.R'
 hand=world['Palm'+end]
 D=xyz(-.78*s,-.625,0).normalized();U=xyz(.625*s,-.78,0).normalized();Z=xyz(0,0,1)
 for i,name in enumerate(['Index','Long','Outer']):
  for j in range(3):
   n=name+'.%02d'%(j+1)+end
   v=delta[n].normalized()
   # Tensed splay, then opposing segmented flexion.
   open_v=(U*((i-1)*(.71-.12*j))-Z+D*[-.34,-.06,.31][j]).normalized()
   q=rot().slerp(aim(v,open_v),spread)
   q=around(U,s*curl*[9,21,34][j])@q
   if fist>0:
    start=q@v
    angle=lerp(atan2(start.dot(D),-start.dot(Z)),radians([54.45,123,206][j]+(i-1)*[-.05,.61,.21][j]),fist)
    across=lerp(start.dot(U),(i-1)*[.026,.028,.063][j],fist)
    dest=(D*sin(angle)-Z*cos(angle))*sqrt(1-across*across)+U*across
    adj=orient(start,dest,U)
    q=adj@q
   place(n,hand@q)
 for j in range(3):
  n='Thumb.%02d'%(j+1)+end
  v=delta[n].normalized()
  opening=(D*.72-U*.74+Z*[.33,.20,-.23][j]).normalized()
  closing=(D*[.687,.84,-.158][j]+U*[.436,.561,.626][j]+Z*[.735,-.282,-.776][j]).normalized()
  q=rot().slerp(aim(v,opening),spread)
  q=q.slerp(aim(v,closing),fist)
  place(n,hand@q)
def trailing(s,lag,side):
 end='.L' if s==1 else '.R'
 for leaf in ['Moss.Chest','Moss.Back','Moss.Wrist','Moss.Elbow']:
  n=leaf+end;par=world[B[n][0]]
  q=aim(par@xyz(0,0,-1),xyz(0,0,-1))
  amount=.63 if leaf in ('Moss.Chest','Moss.Back') else .47
  place(n,rot(lag,side*s)@rot().slerp(q,amount)@par)
def face(blink=0,look=0,lookside=0,flex=0):
 place('Tongue',world['Mandible']@rot(flex))
 for i in ('Inner','Outer'):
  for s,suf in [(1,'.L'),(-1,'.R')]:
   n='Eye.'+i+suf
   place(n,world['Skull']@rot(look,0,lookside))
   axis=xyz(0,0,1).cross(delta[n]).normalized()
   place('Lid.'+i+suf,world['Skull']@around(axis,blink*101))
def shoulder(s,armq,offset=None):
 end='.L' if s==1 else '.R'
 par=world['Ribcage']
 place('Shoulder'+end,par.slerp(armq,.48),offset or xyz())
 place('UpperArm'+end,armq)
def walk(f):
 t=2*pi*f/40
 ct,st=cos(t),sin(t)
 place('Root');place('Pelvis',rot(1.4*cos(2*t),2.9*st,-6.3*ct),scl*xyz(11*sin(t-.18),3*sin(2*t),-3-9*cos(2*t-.86)))
 place('Spine',rot(2.2+1.6*cos(2*t-.48),1.7*st,-1.1*ct))
 place('Ribcage',rot(3+1.8*cos(2*t-.84),-2.7*st,6.6*cos(t-.21)))
 place('Neck',rot(1.3*cos(2*t-1.55),-1.5*st,2.5*ct))
 place('Skull',rot(.4-1.8*cos(2*t-1.03),1*st,-1.4*ct))
 place('Mandible',world['Skull']@rot(1.4+1.18*cos(2*t-1.3)))
 face(0,1.3*cos(2*t-.76),1.1*ct,-1.1)
 for s,end in [(1,'.L'),(-1,'.R')]:
  u=t+(.0 if s==1 else pi)
  leg(s,u/(2*pi))
  armq=rot(15*cos(u-.21)-.8,-s*(4.7+1*sin(u+.2)),5*cos(t-.4))
  foreq=rot(17*cos(u-.62)-3,-s*3.6,-s*3.4+4.3*cos(t-.5))
  shoulder(s,armq);place('Forearm'+end,foreq)
  place('Palm'+end,rot(12*cos(u-.93),-s*4,-s*17))
  digits(s,curl=.36+.13*cos(u-.3))
  trailing(s,-5.8*sin(u-.13),2.1*cos(2*u))
 for i in range(8):
  phase=t-.49*i
  place('Tail.%02d'%(i+1),rot((2+.8*i)*sin(2*t-.63*i-.5)+3,0,-(7+2.4*i)*cos(phase)))
def attack(f):
 def cu(*keys):return curve(f,keys)
 def k(at,a,b=0):return cu((0,0),(at,a),(84,b))
 # anticipation, rise, freeze at the top, swipe and overshoot
 load=cu((0,0),(8,1),(22,-.96),(31,-.74),(40,-.36),(51,1),(57,.92),(72,-.10),(84,0))
 turn=cu((0,0),(9,4),(24,-3),(33,-11),(41,-29),(46,-11),(52,32),(55,37),(64,15),(76,-2),(84,0))
 pitch=cu((0,0),(8,12),(21,-21),(26,-18),(34,-13),(42,-8),(52,22),(56,24),(69,1),(76,-1.8),(84,0))
 dy=cu((0,0),(8,14),(21,42),(37,29),(42,18),(51,-53),(56,-41),(69,4),(84,0))
 dx=cu((0,0),(10,-7),(24,3),(42,-26),(53,25),(61,16),(72,-5),(84,0))
 roll=cu((0,0),(12,-2),(30,2),(40,-7),(53,8),(67,-1),(84,0))
 place('Root');place('Pelvis',rot(pitch*.19,roll*.24,turn*.33),xyz(dx,dy,-34*load)*scl)
 place('Spine',rot(pitch*.58,roll*.66,turn*.62))
 place('Ribcage',rot(pitch,roll,turn))
 head=cu((0,0),(8,11),(19,-15),(24,-29),(32,-18),(39,-10),(46,-3),(52,1),(56,4),(68,-5),(84,0))
 neck=cu((0,0),(9,8),(20,-26),(28,-24),(42,-12),(53,10),(60,6),(77,-2),(84,0))
 place('Neck',rot(neck,roll*.55,turn*.58));place('Skull',rot(head,roll*.36,turn*.19))
 jaw=cu((0,0),(9,.4),(16,12),(24,49),(29,44),(33,47),(39,39),(45,22),(51,11),(58,4),(69,1.6),(84,0))
 place('Mandible',world['Skull']@rot(jaw))
 blink=cu((0,0),(5,0),(7,1),(10,0),(59,0),(61,.90),(64,0),(84,0))
 face(blink,-head*.28,-turn*.16,-jaw*.145+1.4*sin(f*.58)*jaw/46)
 for s,end in [(1,'.L'),(-1,'.R')]:
  leg(s,attack=True,load=load)
  # directions in shoulder space; avoid straightening an elbow on impact
  if s<0:
   keys=[(0,(.315,.015,-.949),(.395,-.31,-.868),0,0),
    (9,(.49,.30,-.85),(.39,-.49,-.83),-8,-12),
    (21,(.94,.15,-.32),(.80,-.46,.34),20,9),
    (30,(.94,.25,-.12),(.73,-.49,.47),15,15),
    (41,(.84,.41,.25),(.56,-.54,.69),27,23),
    (45,(.96,-.18,.24),(.62,-.77,.12),36,20),
    (49,(.56,-.80,-.07),(.05,-1,-.14),19,22),
    (53,(.06,-.97,-.18),(-.74,-.69,-.075),-8,-5),
    (57,(.03,-.97,-.33),(-.79,-.58,-.21),-20,-19),
    (66,(.34,-.41,-.84),(-.18,-.64,-.73),-4,-24),
    (75,(.40,.03,-.91),(.44,-.31,-.85),5,2),
    (84,(.315,.015,-.949),(.395,-.31,-.868),0,0)]
  else:
   keys=[(0,(.315,.015,-.949),(.395,-.31,-.868),0,0),
    (9,(.46,.23,-.87),(.36,-.53,-.80),-4,-8),
    (22,(.93,.11,-.26),(.78,-.48,.40),17,14),
    (31,(.95,.22,-.19),(.76,-.58,.41),12,10),
    (41,(.67,-.49,-.54),(.17,-.97,-.01),-2,16),
    (48,(.65,.04,-.76),(.48,-.77,-.40),-7,-4),
    (55,(.72,.53,-.45),(.62,-.02,-.80),-12,-11),
    (62,(.54,.39,-.75),(.38,-.21,-.95),-6,-3),
    (74,(.38,-.09,-.91),(.37,-.45,-.86),0,-5),
    (84,(.315,.015,-.949),(.395,-.31,-.868),0,0)]
  def vector(part):
   v=Vector([cu(*[(j,value[part][i]) for j,*value in keys]) for i in range(3)])
   v.x*=s;return v.normalized()
  up,fore=vector(0),vector(1)
  def scalar(part):return cu(*[(j,value[part]) for j,*value in keys])
  a='UpperArm'+end;b='Forearm'+end
  factor=cu((0,0),(7,1),(74,1),(84,0))
  up=delta[a].normalized().lerp(up,factor).normalized()
  fore=delta[b].normalized().lerp(fore,factor).normalized()
  armq=aim(delta[a],up)
  foreq=around(fore,s*scalar(2))@aim(armq@delta[b],fore)@armq
  chestroll=cu((0,0),(43,0),(51,1),(56,1),(65,0)) if s<0 else 0
  lift=cu((0,0),(11,0),(23,1),(36,1),(47,0),(84,0))
  shiftr=xyz((8*lift+11*chestroll)*s,-8*chestroll,5*lift-13*chestroll)
  shoulder(s,world['Ribcage']@armq,world['Ribcage']@shiftr*scl)
  place(b,world['Ribcage']@foreq)
  place('Palm'+end,world[b]@rot(scalar(3),s*scalar(3)*.43,0))
  spread=cu((0,0),(9,0),(19,.92),(31,1),(41,.96),(50,.76),(59,.18),(68,0),(84,0))
  fist=cu((0,0),(34,0),(41,.35),(47,1),(59,1),(69,.28),(75,0),(84,0)) if s==1 else 0
  digits(s,spread*(1-fist),fist,cu((0,0),(9,.37),(18,0),(56,0),(65,.58),(84,0)))
  trailing(s,cu((0,0),(9,4),(18,-13),(27,5),(41,-7),(53,18),(61,-10),(73,5),(84,0)),.26*turn*s)
 for i in range(8):
  t=f-i*1.44
  swing=curve(t,[(0,0),(9,-7),(23,13),(39,-28),(53,37),(66,-14),(78,4),(84,0)])*(1-smooth((f-66)/18))
  elevate=curve(t,[(0,0),(8,7),(25,-6),(43,7),(54,22),(69,-6),(83,0)])*(1-smooth((f-65)/19))
  place('Tail.%02d'%(i+1),rot(elevate*(.55+.13*i),0,swing*(.53+.125*i)))
def action(label,frames,pose):
 arm.animation_data_create()
 act=bpy.data.actions.new(label);act.use_fake_user=True
 arm.animation_data.action=act
 qlast.clear()
 for f in range(frames+1):
  world.clear();joint.clear()
  pose(f)
  for n in B:
   if n not in world:raise ValueError(n)
   if n!='Root':pb[n].keyframe_insert(data_path='rotation_quaternion',frame=f,group=n)
  for n in ['Shoulder.L','Shoulder.R']:pb[n].keyframe_insert(data_path='location',frame=f,group=n)
  pb['Pelvis'].keyframe_insert(data_path='location',frame=f,group='Pelvis')
 for fc in act.layers[0].strips[0].channelbag(act.slots[0]).fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
 print(label,len(B),act.frame_range[:],flush=True)
 return act
walkact=action('Walk',40,walk)
attackact=action('Attack',84,attack)
arm.animation_data.action=walkact
arm.animation_data.action_slot=walkact.slots[0]
scene.frame_start=0;scene.frame_end=40;scene.frame_set(0)
