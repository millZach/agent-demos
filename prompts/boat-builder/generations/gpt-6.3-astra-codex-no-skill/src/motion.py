# All transforms are evaluated in the same right, aft, down frame as the sculpture.
import mathutils as mu
import math
from math import acos,sqrt
I=Matrix.Identity(3)
J=Matrix.Diagonal((1.,1.,-1.))
def ax(x):return Matrix.Rotation(radians(x),3,'X')
def ay(x):return Matrix.Rotation(radians(x),3,'Y')
def az(x):return Matrix.Rotation(radians(x),3,'Z')
def dr(n):return Vector(B[n][1])-Vector(B[n][0])
def align(v,t):return Vector(v).rotation_difference(Vector(t)).to_matrix()
def turn(v,a):return Matrix.Rotation(radians(a),3,Vector(v).normalized())
def lerp(a,b,t):return a*(1-t)+b*t
def interp(t,P):
 if t<=P[0][0]:return P[0][1]
 for (l,a),(r,b) in zip(P,P[1:]):
  if l<=t<=r:return lerp(a,b,(t-l)/(r-l))
 return P[-1][1]
def smooth(t):return min(1,max(0,t))**2*(3-2*min(1,max(0,t)))
def matmix(R,S,t):return R.to_quaternion().slerp(S.to_quaternion(),t).to_matrix()
def sn(s):return '.L' if s>0 else '.R'
rest={n:arm.bones[n].matrix_local.to_3x3() for n in B}
rig.animation_data_create()
def newact(name):
 global act,prev
 act=bpy.data.actions.new(name);act.use_fake_user=True
 rig.animation_data.action=act
 prev={}
 for p in rig.pose.bones:
  p.rotation_mode='QUATERNION'
  p.matrix_basis=Matrix.Identity(4)
def pose(frame,M,hip=(0,0,0)):
 def absolute(n):
  if n in M:return M[n]
  return absolute(B[n][2]) if n else I
 for n,b in rig.pose.bones.items():
  q=rest[n].transposed()@J@absolute(B[n][2]).transposed()@absolute(n)@J@rest[n]
  q=q.to_quaternion().normalized()
  if n in prev and prev[n].dot(q)<0:q.negate()
  prev[n]=q.copy();b.rotation_quaternion=q
  b.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=n)
  if n=='Pelvis':
   b.location=rest[n].transposed()@delta(hip)
   b.keyframe_insert(data_path='location',frame=frame,group=n)
def digital(s,style):
 # anatomical neutral frame for the palm, opposed thumb and three phalanges
 H=ay(s*math.degrees(.238))@Matrix.Diagonal((s,1.,1.))
 P={}
 for k,label in enumerate(['Little','Ring','Middle','Index']):
  openang=[-22,-8,3.4,17][k]
  neutral=[-9,-3,.3,6][k]
  restang=math.degrees([-.123,-.042,.001,.091][k])
  if style=='open':
   spread=openang;curl=[-6-k*1.2,3,1];yaw=0
  elif style=='point' and k==3:
   spread=3;curl=[-3,1,2];yaw=0
  elif style in ['fist','point']:
   spread=[-5,-2,.1,3][k];curl=[[71,93,52],[75,99,54],[73,98,55],[72,98,55]][k];yaw=[4,1,0,-2.5][k]
  else:
   spread=neutral;curl=[[26,31,12],[22,29,11],[17,21,10],[12,15,7]][k];yaw=0
   if style=='walk':
    curl=[[35,39,18],[33,32,17],[28,30,13],[22,23,10]][k]
  for i in range(3):
   angle=sum(curl[:i+1])
   P[label+'.0'+str(i+1)+sn(s)]=H@az(yaw)@ay(spread)@ax(angle)@ay(-restang)@H.transposed()
 poses={
 'open':[(14,-3,7),(12,-.2,7),(9,.35,4.5)],
 'fist':[(8.7,-11.1,8),(-1,-11.8,7.8),(-8.1,-1.2,6.3)],
 'point':[(9.3,-9.2,9.4),(1.1,-9.6,10.4),(-5.1,-4.7,7.4)],
 'walk':[(9.2,-8.4,10.6),(6.2,-5.7,11.5),(1.6,-3.3,9.5)],
 'relax':[(9.9,-7.2,10.8),(7.9,-3.9,11.2),(4.37,-2.2,8.87)]}
 twist={'open':[0,0,0],'relax':[-9,-12,-15],'walk':[-14,-23,-26],'fist':[-30,-53,-64],'point':[-27,-44,-55]}[style]
 for i,target in enumerate(poses[style]):
  n='Thumb.0'+str(i+1)+sn(s)
  old=H.transposed()@dr(n)
  P[n]=H@turn(target,twist[i])@align(old,target)@H.transposed()
 return P
def hands():
 newact('Hands')
 for frame in range(1,74):
  k=min(3,(frame-1)//20)
  t=smooth((frame-13-20*k)/8)
  M={}
  pa=['open','fist','point','relax']
  for s in [1,-1]:
   P=digital(s,pa[k]);Q=digital(s,pa[min(k+1,3)])
   hand='Hand'+sn(s)
   # slight sympathetic wrist extension and ulnar deviation through the sequence
   def gesture(k):
    return ax([0,4,1,2][k])@ay(s*[0,1,6,-2][k])@az(-s*[0,8,16,19][k])
   M[hand]=matmix(gesture(k),gesture(min(3,k+1)),t)
   M['Twist'+sn(s)]=matmix(I,M[hand],.46)
   for n,r in P.items():
    t1=t
    if k==0 and n.startswith('Thumb.'):t1=smooth((frame-14)/7)
    if k==1 and n.startswith('Thumb.'):t1=smooth((frame-33)/5)
    if k==1 and n.startswith('Index.'):t1=smooth((frame-35)/6)
    M[n]=M[hand]@matmix(r,Q[n],t1)
    if k in [0,1] and n.startswith("Thumb."):
     h=ay(s*math.degrees(.238))
     M[n]=M[hand]@h@ax((9.25 if k==0 else 11.7)*sin(t1*pi))@h.transposed()@matmix(r,Q[n],t1)
  pose(frame,M)
 for i,k in enumerate(['Spread','Fist','Point','Relax']):act.pose_markers.new(k).frame=i*20+1
 sc.frame_end=73
 sc.frame_set(1);bpy.context.view_layer.update()
hands()
if os.path.isfile('walk.py'):exec(compile(open('walk.py').read(),'walk.py','exec'),globals())
