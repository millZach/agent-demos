# Adjust the base hand to the straighter, easy fan in the turnaround.
import numpy as np,pickle,os
from scipy.spatial.transform import Rotation
def unit(v):return np.array(v)/np.linalg.norm(v)
def align(a,b):
 u=unit(a);v=unit(b);w=np.cross(u,v)
 return Rotation.from_rotvec(unit(w)*np.arccos(np.clip(u@v,-1,1))).as_matrix()
def basis(d,Z):
 y=unit(d);x=unit(np.cross(y,Z));z=np.cross(x,y)
 return np.array([x,y,z]).T
def rebind(H,s):
 p=H['verts'];p[:,2]=752-p[:,2]
 wrist=np.array([s*148,-11,443])
 a=unit([s*.46,-.11,-.886]);x=unit(np.cross(a,[0,1,0]))
 d=(p-wrist)@a
 # slimmer tendon area, slightly longer fingers
 width=np.where(d<0,np.interp(d,[-73,-45,-13,0],[1.0,.974,.885,.88]),np.interp(d,[0,5,14,26,36,48],[.88,.91,.97,1.,1.,1]))
 p+=(((p-wrist)@x)*(width-1))[:,None]*x
 out=np.zeros_like(p);changes={};new={};bind={};bend={}
 # thumb tucks alongside index and tips extend slightly
 aim={'Index':(.556,-.07,-.837),'Middle':(.448,-.06,-.901),'Ring':(.414,-.07,-.91),'Little':(.355,-.085,-.94)}
 for n,(head,tail,z) in H['bones'].items():
  weights=H['weights'][n][:,None]
  if not n[-1].isdigit():
   out+=p*weights;new[n]=head,tail,z;changes[n]=np.eye(3);continue
  old=basis(tail-head,z)
  m=int(n[-1]);fam=n[:-1];parent=fam+str(m-1) if m>1 else 'Hand'
  h1=new[parent][1] if m>1 else head
  base=tail-head
  if fam=='Thumb':
   desired=[(.51,-.51,-.665),(.63,-.17,-.748),(.73,.07,-.68)][m-1]
  else:
   dx,dy,dz=aim[fam];desired=(dx,dy-(m-1)*.075,dz)
  target=unit(np.array(desired)*[s,1,1])
  change=align(base,target)
  t1=h1+change@base
  out+=weights*((p-head)@change.T+h1)
  changes[n]=change
  q=Rotation.from_matrix(old.T@changes[parent].T@change@old).as_quat()
  bind[n]=q[[3,0,1,2]].tolist()
  new[n]=h1,t1,change@z
 out[:,2]=752-out[:,2];H['verts']=out;H['bones']=new;H['rest']=bind
 return H
for side,s in [('L',1),('R',-1)]:
 source='work/'+side+'.pkl'
 H=pickle.load(open('work/orig'+side+'.pkl','rb'))
 H=rebind(H,s)
 pickle.dump(H,open(source,'wb'))
