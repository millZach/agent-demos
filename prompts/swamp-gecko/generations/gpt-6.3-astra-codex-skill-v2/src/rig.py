"""Deformation skeleton and sampled world-space foot targets for Mallow."""
import bpy, math
import numpy as np
from mathutils import Matrix,Vector,Quaternion
from shape import legv,pi,sin,cos,unit,sm,X,Y,Z
from types import SimpleNamespace as NS

def rotation(axis,angle): return Matrix.Rotation(float(angle),4,Vector(axis))
def shift(a):return Matrix.Translation(Vector(a))
def about(p,*rot):
 M=shift(p)
 for r in rot:M=M@r
 return M@shift(-Vector(p))
def Rx(t):return rotation(X,t)
def Ry(t):return rotation(Y,t)
def Rz(t):return rotation(Z,t)
def tr(M,p):return np.array(M@Vector(p))
def rig_asset(parts,asset,size):
 bykey={p.key:p for p in parts}
 data=bpy.data.armatures.new('Mallow • skeleton')
 ob=bpy.data.objects.new('Mallow',data);asset.objects.link(ob)
 bpy.context.view_layer.objects.active=ob;ob.select_set(True)
 bpy.ops.object.mode_set(mode='EDIT')
 bones={}
 def bone(key,head,tail,parent=None,group='Torso'):
  b=data.edit_bones.new(key)
  h=np.asarray(head,dtype='f');t=np.asarray(tail,dtype='f')
  b.head=h*size;b.tail=t*size
  if parent:
   b.parent=data.edit_bones[parent]
   b.use_connect=(b.parent.tail-b.head).length<1.e-5
  bones[key]=NS(h=h,t=t,par=parent,group=group)
 bone('Root',(0,0,0),(0,-.5,0),None,'Root')
 bone('Pelvis',(0,.99,.71),(0,.38,.74),'Root')
 bone('Spine',(0,.38,.74),(0,-.312,.781),'Pelvis')
 bone('Chest',(0,-.312,.781),(0,-.839,1.025),'Spine')
 bone('Head',(0,-.839,1.025),(0,-1.763,1.26),'Chest','Face')
 bone('Jaw',(0,-1.037,.974),(0,-1.875,.741),'Head','Face')
 bone('Tongue',(0,-1.436,.807),(0,-1.907,.793),'Jaw','Face')
 bone('Leaf',(.115,-.785,1.72),(.2,-.74,1.8),'Head','Lily')
 bone('Bloom',(.224,-.725,1.739),(.281,-.814,2.08),'Leaf','Lily')
 taildata=bykey['Mantle'].data[:,:3]
 knots=[10,12,14,16,18,20,22,24,27]
 tails=['Tail.%02d'%(i+1) for i in range(len(knots)-1)]
 for i,k in enumerate(tails):
  bone(k,taildata[knots[i]],taildata[knots[i+1]],tails[i-1] if i else 'Pelvis','Tail')
 legs=[]
 for sign in [1,-1]:
  suf='.L' if sign>0 else '.R'
  eye=bykey['Eye'+suf]
  bone('Eye'+suf,eye.center,eye.center+eye.front*.347,'Head','Face')
  for name in ['Lid.upper','Lid.lower']:bone(name+suf,eye.center,eye.center+eye.side*(.27 if 'upper' in name else -.27),'Head','Face')
  for k in ['Fore','Hind']:
   key=k+suf;part=bykey[key]
   a,b,c,d=part.data[[1,5,10,13],:3]
   parent='Chest' if part.fl else 'Pelvis'
   distal=k+'.lower'+suf;foot=k+'.foot'+suf
   bone(key,a,b,parent,key)
   bone(distal,b,c,key,key)
   bone(foot,c,d,distal,key)
   toes=[]
   for j in range(4):
    digit=k+'.toe'+str(j+1)+suf;toes.append(digit)
    v=bykey[digit].data
    bone(digit,v[1,:3],v[-2,:3],foot,key)
   legs.append(NS(key=key,fl=part.fl,s=sign,distal=distal,foot=foot,a=a,b=b,c=c,d=d,parent=parent,toes=toes))
 bpy.ops.object.mode_set(mode='OBJECT')
 data.display_type='STICK';ob.show_in_front=False
 for key,d in bones.items():
  b=data.bones[key]
  d.rest=b.matrix_local.copy();d.rest.translation/=size
  collection=data.collections.get(d.group) or data.collections.new(d.group)
  collection.assign(b)
  b.color.palette={'Root':'THEME09','Torso':'THEME04','Tail':'THEME03','Face':'THEME02','Lily':'THEME06'}.get(d.group,'THEME01' if key.endswith('.L') else 'THEME04')
  pb=ob.pose.bones[key]
  pb.rotation_mode='QUATERNION'
  pb.lock_scale=(True,)*3
  if key not in ('Pelvis','Root'):pb.lock_location=(True,)*3
 # Envelope weights evaluated on the topology, with analytic falloff at the joints.
 for p in parts:
  obj=p.ob
  weights={}
  v=p.params[:,1]*p.m
  def weights_between(names,trans):
   prev=np.ones(len(v))
   for j,k in enumerate(names):
    follow=sm(*trans[j],v) if j<len(names)-1 else np.zeros(len(v))
    weights[k]=prev-follow
    prev=follow
  if p.group=='body':
   weights_between(['Head','Chest','Spine','Pelvis']+tails,[(.0,3.3),(4.35,7.7),(6.7,9.9)]+[(a-1.62,a+1.62) for a in knots[:-1]])
  elif p.group=='leg':
   v=legv(p.params[:,1])*14
   leg=next(l for l in legs if l.key==p.key)
   weights_between([leg.parent,leg.key,leg.distal,leg.foot],[(.17,2.64),(3.38,7.) if leg.fl else (2.48,8.72),(8.32,11.48)])
  elif p.group=='digit':
   weights_between([p.bone.split('.')[0]+'.foot'+p.bone[-2:],p.bone],[(0,2.7)])
  elif p.group=='jaw':
   influence=sm(-.58,-1.19,p.coords[:,1])
   weights={'Head':1-influence,'Jaw':influence}
  elif p.group=='mouth':
   influence=.82*sm(.922,.789,p.coords[:,2])
   weights={'Head':1-influence,'Jaw':influence}
  else:weights[p.bone]=np.ones(len(v))
  wsum=np.sum(list(weights.values()),axis=0)
  assert np.max(abs(wsum-1))<1.e-5 and np.min(list(weights.values()))>=-1.e-6
  for key,values in weights.items():
   grp=obj.vertex_groups.new(name=key)
   for val in np.unique(values):
    if val>1.e-6:grp.add(np.where(values==val)[0].tolist(),float(val),'REPLACE')
  arm=obj.modifiers.new('Skeleton','ARMATURE');arm.object=ob
  obj.parent=ob
 return NS(ob=ob,bones=bones,legs=legs,bykey=bykey,tails=tails,size=size)

def pose(rig,phase=0,mode='walk',frame=None,save=False):
 bones=rig.bones
 G={'Root':Matrix.Identity(4)}
 h=lambda k:bones[k].h
 t=phase*2*pi
 walk=mode=='walk'
 stress=mode in ('stretch','blink')
 sign=1 if mode=='stretch' else -1
 def turn(k,*r):G[k]=G[bones[k].par]@about(h(k),*r)
 # The ribcage and hips lead alternately; head counter-rotates for gaze stability.
 if walk:
  a=sin(t-.56);b=cos(t-.56)
  G['Pelvis']=shift([.044*a,.007*sin(2*t),.028*sin(2*t-.67)+.009])@about(h('Pelvis'),Rz(-.087*b),Ry(.054*a),Rx(.013*sin(2*t+.29)))
  turn('Spine',Rz(.093*cos(t-.75)),Ry(-.04*a))
  turn('Chest',Rz(.088*cos(t-.78)),Ry(-.07*sin(t-.71)),Rx(-.016*sin(2*t-.7)))
  turn('Head',Rz(-.056*cos(t-.83)),Ry(.033*sin(t-.63)),Rx(-.062+.026*sin(2*t-1.25)))
  turn('Jaw',Rx(.009+.024*sin(2*t-1.69)))
  turn('Tongue',Rx(-.036*sin(2*t-2.)))
  turn('Leaf',Ry(.058*sin(t-1.12)),Rx(.056*sin(2*t-2.38)))
  turn('Bloom',Ry(.085*sin(t-1.58)),Rx(.074*sin(2*t-2.94)))
 elif stress:
  G['Pelvis']=shift([.055*sign,0,-.06])@about(h('Pelvis'),Rz(.1*sign),Ry(.06*sign))
  turn('Spine',Rz(-.179*sign),Ry(-.09*sign))
  turn('Chest',Rz(-.049*sign),Rx(-.054))
  turn('Head',Rz(.48*sign),Ry(-.14*sign),Rx(-.17))
  turn('Jaw',Rx(.29 if sign==1 else -.054))
  turn('Tongue',Rx(-.108),Rz(.17*sign))
  turn('Leaf',Ry(.062*sign));turn('Bloom',Rx(.167))
 for i,k in enumerate(rig.tails):
  if walk:
   turn(k,Rz((.122 if i==0 else .067+.005*i)*cos(t-.27-.50*i)),Rx((.009+.005*i)*sin(2*t-.59*i)+(.013 if i<2 else 0.)),Ry(-.018*cos(t-.42*i)))
  elif stress:turn(k,Rz(sign*.172),Rx(.049),Ry(.027))
 for s in [1,-1]:
  suf='.L' if s>0 else '.R'
  eye=rig.bykey['Eye'+suf]
  if walk:
   squint=.027+.027*sin(2*t-1.25)+(.012 if s==1 else 0)
   turn('Eye'+suf,Rz(-.027*cos(t-.71)),rotation(eye.side,.017*sin(2*t)))
  elif stress:
   squint=1. if mode=='blink' else (.5 if s==1 else .05)
   turn('Eye'+suf,Rz(.17*s),rotation(eye.side,-.128))
  else:squint=0.
  if not walk and not stress:G['Head']=Matrix.Identity(4)
  turn('Lid.upper'+suf,rotation(eye.side,squint*1.11))
  turn('Lid.lower'+suf,rotation(eye.side,-squint*.96))
 for leg in rig.legs:
  if not walk and not stress:continue
  a,b,c,d=leg.a,leg.b,leg.c,leg.d
  H=G[leg.parent]
  A=tr(H,a)
  step=(phase+(.5 if leg.s==-1 else 0.)+(.0 if leg.fl else .572))%1.
  stance=.61
  u=(step-stance)/(1.-stance)
  u=max(0.,min(1.,u))
  swing=sin(pi*u)**2
  dy=.82*(step-stance*.5-sm(0.,1.,u))
  lift=(.205 if leg.fl else .18)*swing
  C=c+[leg.s*.069*swing,dy,lift]
  if stress:
   C=c+[leg.s*.067,-sign*.264 if leg.fl else sign*.182,.178 if leg.s==sign else 0.]
  # Solve the triangle in the space of the spine. Rotate the natural pole
  # towards the target without twisting the shank around its long axis.
  L1=np.linalg.norm(a-b);L2=np.linalg.norm(c-b)
  AC=C-A;D=np.linalg.norm(AC);k=unit(AC)
  r=Vector(tr(H,c)-A).rotation_difference(Vector(AC))
  pole=np.array(r@Vector(tr(H,b)-A))
  p=unit(pole-k*np.dot(pole,k))
  if D>L1+L2-.002:
   print('Reach limit',leg.key,frame,D-L1-L2)
   D=L1+L2-.002;C=A+k*D
  along=(D*D+L1*L1-L2*L2)/(2*D)
  B=A+along*k+math.sqrt(max(0,L1*L1-along*along))*p
  def align(P,q0,q1,r0,r1):
   rot=Vector(tr(P,q1)-tr(P,q0)).rotation_difference(Vector(r1-r0)).to_matrix().to_4x4()
   return shift(r0)@rot@P.to_3x3().to_4x4()@shift(-q0)
  G[leg.key]=align(H,a,b,A,B)
  G[leg.distal]=align(H,b,c,B,C)
  axis=unit(np.cross(Z,d-c))
  roll=.12*sin(2*pi*u)*swing
  yaw=.124*leg.s*swing
  if stress:roll=.152 if leg.s==sign else 0.;yaw=.093*sign
  foot=shift(C)@Rz(yaw)@rotation(axis,roll)@shift(-c)
  G[leg.foot]=foot
  for i,digit in enumerate(leg.toes):
   axis=unit(np.cross(Z,bones[digit].t-h(digit)))
   toe=(.081*sin(2*pi*u-.52)*swing+.018*swing) if walk else (-.26 if leg.s==sign else 0.)
   turn(digit,Rz(-.039*leg.s*(i-1.5)*swing),rotation(axis,toe))
 # Convert absolute transforms into Blender bone basis matrices.
 for k,b in bones.items():
  if k not in G:G[k]=G.get(b.par,Matrix.Identity(4))
  parent=G.get(b.par,Matrix.Identity(4))
  p=rig.ob.pose.bones[k]
  M=b.rest.inverted()@parent.inverted()@G[k]@b.rest
  q=M.to_quaternion()
  if q.w<0:q.negate()
  p.rotation_quaternion=q
  p.location=M.translation*rig.size if k in ('Root','Pelvis') else (0,0,0)
  if save:
   p.keyframe_insert('rotation_quaternion',frame=frame,group=k)
   if k=='Pelvis':p.keyframe_insert('location',frame=frame,group=k)
 return G
