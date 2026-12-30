import numpy as np
from scipy.interpolate import CubicSpline
m=26
# step length, contact phase and heel pitch
stride=552
def curve(pts):return CubicSpline(*zip(*pts),bc_type='periodic')
pitch=curve([(0,11),(.041,5),(.103,0),(.275,0),(.35,-2),(.414,-8.4),(.5,-27),(.585,-52),(.65,-58),(.726,-43),(.82,-14),(.9,5.8),(.97,13.5),(1,11)])
def ankle(p):
 def rotate(angle,y,z):
  r=np.radians(angle)
  return y*np.cos(r)-z*np.sin(r),y*np.sin(r)+z*np.cos(r)
 r=pitch(p)
 roll=np.clip(-r,0,29)
 toe=(r+roll)
 if r>=0:
  pivot=25,784
  yy,zz=rotate(r,3-pivot[0],727-784)
  yy+=pivot[0];zz+=784
 else:
  yy,zz=rotate(r,49,-40)
  y1,z1=rotate(toe,20,-17)
  yy+=y1-66;zz+=z1+784
  if toe==0:zz+=0
 return yy+stride*(p-.27),zz
def base(p):return 12.7+8.95*np.cos(4*np.pi*(p-.061))
a,b=ankle(.58);c,d=ankle(0)
x=curve([(0,c),(.064,ankle(.064)[0]),(.118,ankle(.118)[0]),(.284,ankle(.284)[0]),(.36,ankle(.36)[0]),(.43,ankle(.43)[0]),(.5,ankle(.5)[0]),(.58,a),(.637,a-5),(.7,89),(.78,20),(.86,-71),(.93,c-2),(.962,c-8),(1,c)])
z=curve([(0,d),(.05,ankle(.05)[1]),(.1,727),(.27,727),(.36,ankle(.36)[1]),(.43,ankle(.43)[1]),(.5,ankle(.5)[1]),(.58,b),(.65,675),(.709,666),(.797,685),(.86,704),(.94,718),(.98,d-2),(1,d)])
positions=[]
for j in range(m+1):
 p=j/m
 hipD=365+base(p)-2*np.sin(p*2*np.pi)
 hipY=-8-4.67*np.cos(2*np.pi*p)
 y,d=ankle(p) if p<.58 else (x(p),z(p))
 y2,d2=ankle(p) if p<.58 else (x(p),z(p))
 r=pitch(p);turn=min(max(-r,0),29)
 if p>=.58:turn*=max(0,1-(p-.58)*7.81)
 def pivot(y,d,t):return y*np.cos(t)-d*np.sin(t),y*np.sin(t)+d*np.cos(t)
 by,bz=pivot(-49,40,np.radians(r));ty,tz=pivot(-20,16,np.radians(turn+r))
 H=np.hypot(hipY-y,hipD-d)
 angle=np.rad2deg(np.arccos(np.clip((H**2-196.15**2-168.25**2)/(2*196.15*168.25),-1,1)))
 print(j,*(round(float(v),1) for v in [p,hipD,y,d,r,turn,d+bz+tz,H,angle]))
 positions.append([float(v) for v in [y,d,r,turn,base(p)]])
open('work/contacts','w').write(repr(positions))
