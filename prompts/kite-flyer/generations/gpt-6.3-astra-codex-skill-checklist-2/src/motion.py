# Authored in reference coordinates. Rotations converted back to each bone's rest frame.
from mathutils import Vector as V,Matrix as M,Quaternion as Q
from math import acos, sqrt,atan2
handBasis,finger=pickle.load(open('hand.pkl','rb'))
handBasis=M(handBasis)
I=M.Identity(3)
Flip=M.Diagonal(V((1,1,-1)))
Reflect=M.Diagonal(V((-1,1,1)))
def mx(x):return M.Rotation(radians(x),3,'X')
def my(x):return M.Rotation(radians(x),3,'Y')
def mz(x):return M.Rotation(radians(x),3,'Z')
def mirror(A,s):return A if s==1 else Reflect@A@Reflect
def mm(a,b):return V(a).rotation_difference(V(b)).to_matrix()
def rot(n,R):
 rb=rig.bones[n].matrix_local.to_3x3()
 q=(rb.transposed()@Flip@R@Flip@rb).to_quaternion()
 if q.w<0:q.negate()
 arm.pose.bones[n].rotation_quaternion=q
def move(n,offset):
 rb=rig.bones[n].matrix_local.to_3x3()
 arm.pose.bones[n].location=rb.transposed()@Flip@V(offset)*S
def loc(n):return V(bs[n][0])
def direction(n):return V(bs[n][1])-loc(n)
def constrain(x):return min(1,max(0,x))
def ease(x):
 t=constrain(x);return t*t*(3-2*t)
def mix(a,b,t):return a*(1-t)+b*t
def norm(v):return V(v).normalized()
def rigid(n,R):
 p=bs[n][2];prev=globalrot[p] if p else I
 globalrot[n]=R
 rot(n,prev.transposed()@R)
def reset():
 global globalrot
 globalrot={n:I for n in bs}
 for b in arm.pose.bones:b.matrix_basis=M.Identity(4)
def key(f):
 for b in arm.pose.bones:
  b.keyframe_insert('rotation_quaternion',frame=f,group=b.name)
  if b.name=='Hips':b.keyframe_insert('location',frame=f,group=b.name)
def action(name):
 arm.animation_data_create()
 act=bpy.data.actions.new(name);arm.animation_data.action=act
 act.use_fake_user=True
 return act
def fingers(s,progress,loosen=0):
 # progress goes wide, clenched, pointing, relaxed
 su='.L' if s==1 else '.R'
 def pose(n,r):
  rot(n+su,mirror(handBasis@r@handBasis.transposed(),s))
 def q(c):
  i=min(int(progress),2);t=progress-i
  return mix(c[i],c[i+1],t)
 for j,name in enumerate(('Pinky','Ring','Middle','Index')):
  phi,centers,angs=finger[name]
  # index straightens separately. Curl is distributed along the three knuckles.
  openA=(-17,-6,3,15)[j];closeA=(-3,-1,0.8,2)[j];looseA=(-9,-4,2,7)[j]
  target=q([openA,closeA,closeA if j!=3 else 5,looseA])
  bend=[(81,98,65),(84,99,68),(83,101,70),(81,101,69)][j]
  prev=I
  for k in range(3):
   relaxed=[17-j*2+loosen*.51,27-j*3+loosen,13-j*2+loosen*.5]
   abc=q([[-1,4,3][k],bend[k],bend[k] if j!=3 else [1,4,2][k],relaxed[k]])
   if k==0:alpha=abc
   else:alpha+=abc
   # Spreading takes place in the relaxed plane ahead of the hinge.
   R=my(target)@mx(alpha-angs[k]*180/pi)@my(-phi*180/pi)
   pose(name+'.0'+str(k+1),prev.transposed()@R)
   prev=R
 # Oppose the thumb, keeping the tip on the outside of the index and middle
 hand=[V(p) for p in finger['Thumb']]
 sets=[[(9,-5.8,9.3),(6.66,-1.95,9.29),(4.9,-.28,9.6)],[(3.9,-10.9,9.0),(-7.3,-7.65,6.54),(-9.8,-1.35,5.6)],[(4.2,-11.1,8.6),(-6.81,-8,7.3),(-9.4,-1.34,6.2)],[(9.1,-6.5,10.1),(3.8,-3.75,10.4),(1.9,-2.69,10.4)]]
 prev=I
 for j in range(3):
  vec=q([V(k[j]) for k in sets])
  escape=[V((8,-11,6)),V((-1,-10,7)),V((-4,-8,6))]
  if progress<1:vec=mix(V(sets[0][j]),escape[j],progress/.74) if progress<.74 else mix(escape[j],V(sets[1][j]),(progress-.74)/.26)
  if 1<progress<2:vec+=V((-.75,-5.4,-3.1))*sin((progress-1)**.56*pi)
  if progress>2:vec=mix(V(sets[2][j]),escape[j],(progress-2)/.28) if progress<2.28 else mix(escape[j],V(sets[3][j]),(progress-2.28)/.72)
  base=hand[j+1]-hand[j]
  R=M.Rotation(radians(q([0,[-26,-55,-81][j],[-27,-55,-81][j],-6])),3,vec.normalized())@mm(base,vec)
  pose('Thumb.0'+str(j+1),prev.transposed()@R)
  prev=R
def hp(f):
 reset()
 pr=ease((f-12)/6)+ease((f-30)/6)+ease((f-48)/6)
 for s in [1,-1]:fingers(s,pr)
def ikleg(s, hipP,ankle,footR,toeR):
 su='.L' if s==1 else '.R'
 thigh='Thigh'+su;calf='Calf'+su
 hippt=hipP+globalrot['Hips']@(loc(thigh)-loc('Hips'))
 delta=ankle-hippt
 L1=direction(thigh).length; L2=direction(calf).length
 forward=V((.168*s,-1,0))
 axis=delta.normalized()
 roll=(forward-axis*axis.dot(forward)).normalized()
 length=min(delta.length,L1+L2-.0001)
 reach=(L1**2+length**2-L2**2)/(2*length)
 knee=hippt+axis*reach+roll*sqrt(max(0,L1**2-reach**2))
 if delta.length>L1+L2+.08:print("IK range",s,delta.length-L1-L2)
 rigid(thigh,mm(direction(thigh),knee-hippt))
 rigid(calf,mm(direction(calf),ankle-knee))
 rigid('Foot'+su,footR);rigid('Toe'+su,toeR)
def sample(f,pts):
 # monotone eased angle track
 for (x,y),(X,Y) in zip(pts,pts[1:]):
  if f<=X:return mix(y,Y,ease((f-x)/(X-x)))
 return pts[-1][1]
def step(s,f):
 f=f%24
 a=sample(f,[(0,12),(3,0),(9,0),(12,-13),(14,-32),(16,-37),(19,-16),(22,9),(24,12)])
 yaw=mz(-11.8*s);R=yaw@mx(a)
 toeAngle=sample(f,[(0,0),(10,0),(13,12),(15,7),(17,0)])
 toeR=R@mx(toeAngle)
 def track(f):return 8+20*(f-6)
 if f<14:y=track(f)
 else:
  t=(f-14)/10
  y=mix(track(14),track(0),ease(t))+200*t*(1-t)*(1-2*t)
 z=653.4-sample(f,[(0,0),(13,0),(15,13),(17,32),(19,25),(22,7),(24,0)])
 p=V((31*s+s*6*sin(pi*max(0,f-13)/11)**2,y,z))
 pivot=V((0,27,98.6)) if a>=0 else V((18*s,-63,98.6))
 ankle=p+(yaw@pivot-R@pivot)
 if toeAngle:
  T=V((10*s,-43,75));ankle+=(R@(pivot-T)-toeR@(pivot-T))
 return ankle,R,toeR
def armswing(s,t,extra=0):
 su='.L' if s==1 else '.R'
 flip=Reflect if s==-1 else I
 upper='UpperArm'+su;fore='Forearm'+su
 d1=norm((.40,.077+.39*cos(t),.932));d2=norm((.216+(.145 if s<0 else .012)*sin(t)**2,-.23+.52*cos(t-.25),.91))
 d3=norm((.062,-.20+.44*cos(t-.47),.96))
 if extra:d1=norm(extra[0]);d2=norm(extra[1]);d3=d2
 rigid('Clavicle'+su,globalrot['Chest']@mirror(mz(3.81*cos(t))@my(-1.1*sin(t)),s))
 rigid(upper,mm(direction(upper),flip@d1))
 R=mm(direction(fore),flip@d2)
 rigid(fore,M.Rotation(radians(-42*s),3,flip@d2)@R)
 rigid('Hand'+su,M.Rotation(radians(-82*s),3,flip@d3)@mm(direction('Hand'+su),flip@d3))
 fingers(s,3,10+4*sin(t))
def walk(f):
 reset()
 t=f/12*pi
 hipP=loc('Hips')+V((6.4*sin(t-.24),-1.9*sin(2*t),8.35+6.38*sin(2*t-.21)))
 move('Hips',hipP-loc('Hips'))
 rigid('Hips',mz(-5.6*cos(t))@my(2.9*sin(t-.87)))
 rigid('Spine',mz(-.7*cos(t-.2))@my(-1.35*sin(t))@mx(-3))
 rigid('Chest',mz(6.1*cos(t-.17))@my(-1.75*sin(t-.31))@mx(-3.3+1.1*cos(2*t-.25)))
 rigid('Neck',mz(2.4*cos(t-.3))@mx(-.29))
 rigid('Head',mz(1.3*cos(t-.26))@my(1.12*sin(t-.2))@mx(.81+1.03*cos(2*t-.54)))
 rot('Fringe',mx(2.26*cos(2*t-.91))@my(1.69*sin(t+.42)))
 rot('Crown',mx(2.46*cos(2*t-1.08))@mz(2.4*sin(t+.34)))
 rot('Nape',mx(3.4*cos(2*t-.72))@my(1.86*sin(t-.28)))
 for s in (1,-1):
  offset=12 if s==-1 else 0
  ikleg(s,hipP,*step(s,f+offset))
  armswing(s,t+offset*pi/12)
  rot('Pouch' if s==1 else 'Reel',mx((7.5 if s==1 else 2.6)+(7.5 if s==1 else 3.6)*cos(t+offset*pi/12+.75))@my(s*((2.7+2.1*cos(t-2.35) if s<0 else 1.67+1.25*sin(2*t-.53)))))
walkact=action('Walk')
for f in range(25):walk(f);key(f)
handact=action('Hands')
for f in [0,12,13,14,15,16,17,18,30,31,32,33,34,35,36,48,49,50,51,52,53,54,66]:
 hp(f);key(f)
for ac in (handact,walkact):
 for l in ac.layers:
  for st in l.strips:
   for bag in st.channelbags:
    for fc in bag.fcurves:
     for k in fc.keyframe_points:k.interpolation='LINEAR'
walkact.use_frame_range=True;walkact.frame_start=0;walkact.frame_end=24;walkact.use_cyclic=True
handact.use_frame_range=True;handact.frame_start=0;handact.frame_end=66
for f,name in [(0,'Open'),(18,'Fists'),(36,'Point'),(54,'Relax')]:handact.pose_markers.new(name).frame=f
for f,name in [(0,'Left contact'),(12,'Right contact'),(24,'Loop seam')]:walkact.pose_markers.new(name).frame=f
sc.frame_start=0;sc.frame_end=23
arm.animation_data.action=walkact
arm.animation_data.action_slot=walkact.slots[0]
sc.frame_set(0)
def play(a,f):
 act=next(x for x in bpy.data.actions if x.name.startswith(a))
 arm.animation_data_create();arm.animation_data.action=act
 arm.animation_data.action_slot=act.slots[0]
 rig.pose_position='POSE';sc.frame_set(f);vl.update()
