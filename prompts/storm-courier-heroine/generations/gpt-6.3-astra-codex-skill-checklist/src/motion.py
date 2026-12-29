import numpy as np,math,pickle
from studio import A,X,Y,Z,mix,norm,sat,ramp
from hands import fingerpath
from hair import bpt
from clothes import sides
from math import sin,cos,pi,sqrt
from scipy.interpolate import CubicHermiteSpline,CubicSpline
I=np.eye(3)
def rot(axis,deg):
 a=norm(axis);c=cos(deg*pi/180);s=sin(deg*pi/180)
 return I*c+(1-c)*np.outer(a,a)+np.cross(a,I).T*s
def spin(x=0,y=0,z=0):return rot(Z,z)@rot(X,x)@rot(Y,y)
def align(a,b):
 a,b=norm(a),norm(b)
 c=np.cross(a,b)
 return rot(c,math.degrees(math.atan2(np.linalg.norm(c),a@b)))if np.linalg.norm(c)>1.e-6 else I
bones={}
def bone(n,parent,start,end):
 bones[n]=(parent,A(start),A(end))
bone('Root',None,(0,0,866),(0,-73,866))
bone('Hips','Root',(0,3,392),(0,1,345))
bone('Spine.01','Hips',(0,1,345),(0,0,296))
bone('Spine.02','Spine.01',(0,0,296),(0,1,247))
bone('Chest','Spine.02',(0,1,247),(0,3,177))
bone('Neck','Chest',(0,3,177),(0,5,143))
bone('Head','Neck',(0,5,143),(0,6,67))
for s,h in sides:
 bone('Bob'+h,'Head',(s*37,27,94),(s*40,28,148))
 bone('Thigh'+h,'Hips',(s*39,3,392),(s*61,-6,584))
 bone('Shin'+h,'Thigh'+h,(s*61,-6,584),(s*79,9,797))
 bone('Foot'+h,'Shin'+h,(s*79,9,797),(s*84,-45,845))
 bone('Toe'+h,'Foot'+h,(s*84,-45,845),(s*87,-75,846))
 bone('Clavicle'+h,'Chest',(s*13,1,196),(s*55,2,207))
 bone('UpperArm'+h,'Clavicle'+h,(s*55,2,207),(s*90,4,292))
 bone('Forearm'+h,'UpperArm'+h,(s*90,4,292),(s*135,-14,388))
 bone('Hand'+h,'Forearm'+h,(s*135,-14,388),(s*150,-16,424))
 for j,name in [(-1,'Thumb'),(0,'Pinky'),(1,'Ring'),(2,'Middle'),(3,'Index')]:
  p=fingerpath(j,s)
  if j==-1:p=p[1:]
  parent='Hand'+h
  for k in range(3):
   b=name+'.0'+str(k+1)+h
   bone(b,parent,p[k],p[k+1]);parent=b
parent='Chest'
for n,a,b in [('Plait.01',136,163),('Plait.02',163,195),('Plait.03',195,223),('Plait.04',223,252),('Tassel',252,286)]:
 bone(n,parent,bpt(a),bpt(b));parent=n
bone('Satchel','Hips',(-79,-5,357),(-90,-10,438))
def basis(n):return bones[n][1]
def tilt(n):return bones[n][2]-bones[n][1]
class Pose:
 def __init__(self):self.m={}
 def wp(self,n,p):
  R,t=self.get(n)
  return R@p+t
 def get(self,n):
  if n is None:return (I,np.zeros(3))
  if n in self.m:return self.m[n]
  return self.get(bones[n][0])
 def place(self,n,R,head):self.m[n]=(R,head-R@basis(n))
 def fk(self,n,R=I,d=(0,0,0),local=False):
  p=bones[n][0];h=self.wp(p,basis(n))
  self.place(n,(self.get(p)[0]@R if local else R),h+A(d))
 def aim(self,n,d,twist=0):
  self.fk(n,rot(d,twist)@align(tilt(n),d))
 def leg(self,s,h,a,roll,toe=0):
  thigh='Thigh'+h;shin='Shin'+h;foot='Foot'+h
  hip=self.wp('Hips',basis(thigh))
  L1=np.linalg.norm(tilt(thigh));L2=np.linalg.norm(tilt(shin))
  q=a-hip;D=np.linalg.norm(q)
  if D>L1+L2-.05:print('Reach',h,round(D-L1-L2,2))
  ax=norm(q)
  pole=A([.059*s,-1,0]);bend=norm(pole-ax*(ax@pole))
  k=(L1*L1-L2*L2+D*D)/(2*D)
  knee=hip+k*ax+sqrt(max(0,L1*L1-k*k))*bend
  self.aim(thigh,knee-hip)
  self.aim(shin,a-knee)
  self.fk(foot,spin(roll))
  self.fk('Toe'+h,spin(toe))
 def arm(self,s,h,swing,relax=1,elbow=13,wide=10):
  self.fk('Clavicle'+h,spin(x=-1.6,z=s*1.8*sin(swing*pi/180)),local=True)
  q=spin(swing,wide*s,0)@Z
  self.aim('UpperArm'+h,q,-s*22*relax)
  v=spin(swing+elbow,(wide-1)*s,0)@Z
  self.aim('Forearm'+h,v,-s*48*relax)
  v=spin(swing*.82+elbow*.62,(wide-6-(5 if s<0 else 0))*s,0)@Z
  self.aim('Hand'+h,v,-s*74*relax)
  for j,name in [(-1,'Thumb'),(0,'Pinky'),(1,'Ring'),(2,'Middle'),(3,'Index')]:
   for k in range(3):
    b=name+'.0'+str(k+1)+h
    y=s*([14,4,-3,-13,-17][j] if k==0 else 0)*relax
    x=([13,19,10][k] if j>=0 else [9,11,4][k])*relax*(.8+.12*(3-j))
    self.fk(b,spin(x,y),local=True)
 def all(self):return {n:self.get(n)for n in bones}
stride=600
def smooth(f):return f*f*(3-2*f)
def planted(u):
 # design-space Y advances in place, rocker around heel, then toe joint
 v=-165+stride*u
 a=12*(1-smooth(ramp(0,.105,u))) - 33*ramp(.403,.6,u)**1.86
 pivot=A([0,40 if a>0 else -43,866 if a>0 else 845])
 p=pivot+spin(a)@(A([0,9,797])-pivot)
 return A([p[1]+v-9,p[2],a])
a=planted(.6);der=(a-planted(.59999))*1.e5
b=planted(0);end=(planted(.00001)-b)*1.e5
air=CubicHermiteSpline([.6,.702,.78,.918,1],[a,[137,737,-51],[28,750,-33],[-159,778,10],b],[der,[-720,0,0],[-1820,178,395],[-740,200,92],end])
# Clear the satchel as the right wrist passes the hip on either side of the swing.
rightWidth=CubicSpline([0,4,8,10,12,13,16,19,22,24,26,28,30,32],[16,20,25.7,26.5,24.15,21.97,18.5,22.9,28.2,27.55,25.5,21.9,18.7,16],bc_type='periodic')
def walk(t):
 P=Pose()
 m=2*pi*t;si=sin(m);co=cos(m);dy=cos(2*m-.57);bob=cos(2*m-.39)
 P.fk('Hips',spin(-1.6,2.4*si,-6.5*co),(9.6*si,2*sin(2*m),19+11*bob))
 P.fk('Spine.01',spin(-1.3,1.55*si,-3.5*cos(m-.08)))
 P.fk('Spine.02',spin(-2,.7*si,1.8*cos(m-.2)))
 P.fk('Chest',spin(-2.2-.72*dy,-1.5*si,6.5*cos(m-.17)))
 P.fk('Neck',spin(-.7,-.83*si,3.4*cos(m-.31)))
 P.fk('Head',spin(.7-.94*cos(2*m-.95),-.54*sin(m-.53),1.83*cos(m-.45)))
 for s,h in sides:
  u=(t+(.5 if s<0 else 0))%1.
  y,z,angle=planted(u)if u<=.6 else air(u)
  x=33+5*sin(pi*ramp(.6,1,u))**2
  P.leg(s,h,A([s*x,y,z]),angle,0 if u<=.6 else angle*smooth(ramp(.6,.72,u)))
  swing=-s*20.0*cos(m-.21)-5.0
  P.arm(s,h,swing,.92,10.4+3.5*sin(2*m-.88)+4.8*max(0,-s*co),rightWidth((t%1)*32) if s<0 else 12.15+.95*si)
  P.fk('Bob'+h,spin(2.1*sin(2*m-1.5),2.5*cos(m-.88),2*cos(m-.83)),local=True)
 # secondary motion kept in the chest frame
 for j,n in enumerate(['Plait.01','Plait.02','Plait.03','Plait.04','Tassel']):
  v=j*.36
  P.fk(n,spin(-1.8+(1.5+j*.41)*sin(2*m-.74-v),-1.4*si+(1.81+j*.73)*sin(m-.23-v),5.3*cos(m-.24-v*.23)))
 P.fk('Satchel',spin(-1.4+5.8*cos(m-.5),-2.8-2.4*sin(2*m-.32),-5.8*co+2*sin(m-.62)))
 return P.all()
def extra(kind):
 P=Pose()
 if kind=='reach':
  P.fk('Clavicle.L',spin(0,0,-8)@spin(y=34),local=True)
  P.aim('UpperArm.L',A([.32,-.12,-.94]))
  P.aim('Forearm.L',A([.14,-.23,-1]))
  P.aim('Hand.L',A([.18,0,-1]),-42)
 if kind in ['turn','turnback']:
  s=1 if kind=='turn' else -1
  P.fk('Spine.01',spin(z=12*s));P.fk('Spine.02',spin(z=22*s));P.fk('Chest',spin(z=34*s));P.fk('Neck',spin(z=48*s));P.fk('Head',spin(z=69*s))
  for n in ['Plait.01','Plait.02','Plait.03','Plait.04','Tassel']:P.fk(n,spin(z=33*s))
 if kind=='crouch':
  P.fk('Hips',spin(-12),[0,62,112])
  P.fk('Spine.01',spin(-18));P.fk('Spine.02',spin(-25));P.fk('Chest',spin(-25));P.fk('Neck',spin(-14));P.fk('Head',spin(-5))
  for s,h in sides:
   P.leg(s,h,A([s*66,-12*s,797]),0)
   P.arm(s,h,13,elbow=44,wide=17)
 if kind=='run':
  P.fk('Hips',spin(-9,3,-9),[0,0,40])
  P.fk('Chest',spin(-13,0,10));P.fk('Head',spin(-3,0,-3))
  for s,h in sides:
   P.leg(s,h,A([s*40,-202*s,719 if s==1 else 680]),-26 if s==-1 else 11,-23 if s==-1 else 11)
   P.arm(s,h,-32*s-15,elbow=70,wide=17)
 return P.all()
if __name__=='__main__':
 anim=[walk(f/32)for f in range(33)]
 with open('motion.bin','wb')as f:pickle.dump((bones,anim,{n:extra(n)for n in ['reach','turn','turnback','crouch','run']}),f)
 print(len(bones),'joints')
