from atlas import *
from scipy.spatial.transform import Rotation as Rot
import json
FPS=24
FRAMES=32
scale=.004
def world(p):return A(p)*A([1,1,-1])+[0,0,697.5]
def normal(n):return n*[1,1,-1]
bones={}
def bone(name,par,head,tail):
 assert name not in bones
 bones[name]=dict(parent=par,head=world(head),tail=world(tail))
def skeleton():
 bone('Root',None,[0,0,697.5],[0,70,697.5])
 bone('Pelvis','Root',[0,3,383],[0,5,306])
 bone('Spine','Pelvis',[0,5,306],[0,14,215])
 bone('Chest','Spine',[0,14,215],[0,5,109])
 bone('Neck','Chest',[0,5,109],[0,-32,89])
 bone('Head','Neck',[0,-32,89],[0,-51,21])
 bone('Beard','Head',[0,-104,112],[0,-106,188])
 bone('Pauldron','Chest',[104,11,71],[167,10,116])
 bone('Lantern','Pelvis',[-111,-110,348],[-114,-126,463])
 bone('Keys','Pelvis',[116,-110,350],[120,-135,472])
 for s in [-1,1]:
  j=ids(s)
  bone('Eye'+j,'Head',[20*s,-82.9,61.37],[20*s,-102,61.37])
  bone('Clavicle'+j,'Chest',[26*s,10,119],[133*s,9,130])
  bone('UpperArm'+j,'Clavicle'+j,[133*s,9,130],[192*s,22,235])
  bone('Forearm'+j,'UpperArm'+j,[192*s,22,235],[243*s,-14,364])
  bone('Hand'+j,'Forearm'+j,[243*s,-14,364],[251*s,-27,423])
  for i,(key,x,d,end,dx) in enumerate([('Index',223,-25,489,-14),('Middle',244,-30,507,-2),('Ring',266,-29,505,4),('Little',286,-23,484,6),('Thumb',217,-18,436,-32)]):
   start=392 if i==4 else 420
   mid=[s*(x+.46*dx),d+1,(start+end)/2]
   bone(key+j,'Hand'+j,[x*s,d,start],mid)
   bone(key+'Tip'+j,key+j,mid,[(x+dx)*s,d+12,end])
  bone('Thigh'+j,'Pelvis',[73*s,6,382],[108*s,-16,525])
  bone('Shin'+j,'Thigh'+j,[108*s,-16,525],[121*s,12,641])
  bone('Foot'+j,'Shin'+j,[121*s,12,641],[131*s,-71,675])
  bone('Toes'+j,'Foot'+j,[131*s,-71,675],[131*s,-119,681])
  bone('Drape'+j,'Pelvis',[90*s,-71,357],[97*s,-92,497])
  bone('Train'+j,'Pelvis',[90*s,70,344],[97*s,93,497])
def weights(a):
 x,d,h=a.p.T;ax=abs(x);b=a.bone
 side=b[-2:]
 idx=list(bones)
 w=np.zeros((len(a.p),len(idx)),float)
 def setg(name,value):w[:,idx.index(name)]=value
 if b=='Body':
  # waist straps follow the underlying ribs
  bot=sm((h-254)/74);top=sm((248-h)/98)
  neck=sm((133-h)/69)*sm((88-ax)/67)*sm((61-d)/71)
  setg('Pelvis',bot);setg('Spine',1-top-bot);setg('Chest',top*(1-.64*neck));setg('Neck',top*neck*.64)
 elif b.startswith('Arm.'):
  # use ring direction rather than projected height at elbow
  chord=h+.41*(ax-192)
  shoulder=sm((163-h)/93)*sm((194-ax)/72)
  elbow=sm((chord-214)/45)
  wrist=sm((h-347)/38)
  setg('Chest',shoulder*.32);setg('Clavicle'+side,shoulder*.68)
  setg('UpperArm'+side,1-shoulder-elbow);setg('Forearm'+side,elbow-wrist);setg('Hand'+side,wrist)
 elif b.startswith('Leg.'):
  k=sm((h-493)/62)
  if a.mat in ['hide','stud','shield']:k=.53
  if a.mat=='wrap':k=sm((h-493)/62)
  ankle=sm((h-613)/48)
  setg('Thigh'+side,1-k);setg('Shin'+side,k-ankle);setg('Foot'+side,ankle)
 elif b.startswith('Foot.'):
  ankle=sm((650-h)/36)*sm((d+54)/38)
  toe=sm((-d-61)/47)
  setg('Shin'+side,ankle);setg('Foot'+side,1-ankle-toe);setg('Toes'+side,toe)
 elif b.startswith('Toes.'):
  toe=sm((-d-62)/25);setg('Foot'+side,1-toe);setg(b,toe)
 elif b=='Skirt':
  t=sm((h-357-20*sm((63-ax)/55))/62)
  m=sm((x+57)/114);k=sm((d+63)/126)
  setg('Pelvis',1-t)
  for s in [1,-1]:
   side=ids(s);z=m if s>0 else 1-m
   setg('Drape'+side,t*(1-k)*z)
   setg('Train'+side,t*k*z)
 elif b.startswith(('Thumb','Index','Middle','Ring','Little')):
  start=697.5-bones[b]['head'][2];mid=697.5-bones[b]['tail'][2]
  root=sm((h-start+10)/23)
  joint=sm((h-mid+10)/19)
  setg('Hand'+side,1-root);setg(b,root-joint);setg(b[:-2]+'Tip'+side,joint)
 elif b=='Beard':
  k=sm((h-115)/36)
  setg(b,k);setg('Head',1-k)
 else:setg(b,1.)
 ind=np.argsort(-w,axis=1)[:,:4]
 val=np.take_along_axis(w,ind,1)
 val[val<.003]=0
 return ind,val/val.sum(axis=1,keepdims=True)
def R(x=0,y=0,z=0):return Rot.from_euler('xyz',[x,y,z],degrees=True).as_matrix()
def tra(v):
 m=np.eye(4);m[:3,3]=v;return m
def rot(r,c):
 m=np.eye(4);m[:3,:3]=r;return tra(c)@m@tra(-c)
def loc(name):return bones[name]['head']
def at(t,p):return t[:3,:3]@p+t[:3,3]
def from_to(v,w):
 n=unit(v);p=unit(w)
 a=np.cross(n,p)
 return Rot.from_rotvec(unit(a)*np.arctan2(length(a),np.dot(n,p))).as_matrix()
soles={}
def grounded(s,p,pitch,toeangle):
 if s not in soles:
  pts=[];wt=[]
  for a in parts:
   if a.mat not in ('toe','foot') or not a.bone.endswith(ids(s)):continue
   idx,val=weights(a)
   sel=a.p[:,2]>670
   pts.extend(world(a.p[sel]));wt.extend(np.sum(val[sel]*(idx[sel]==list(bones).index('Toes'+ids(s))),1))
  soles[s]=(A(pts),A(wt))
 ps,ws=soles[s];toe=loc('Toes'+ids(s))
 a=ps+broad(ws)*((ps-toe)@R(toeangle).T+toe-ps)
 z=(a-p)@R(pitch)[2]+p[2]
 return np.min(z)
def footgoal(s,f):
 # rolling heel contact, fixed sole during support, then high toe clearance
 # stance occupies 58% of gait. The moving ground travels 252 units / cycle.
 p=loc('Foot'+ids(s));total=252;end=.58;reach=end*total*.5
 if f<=end:
  dy=(f-end*.5)*total
  lift=0
  pitch=-7*sm((.084-f)/.084)+17*sm((f-.445)/.135)
  lateral=0
 else:
  u=(f-end)/(1-end)
  dy=reach-2*reach*sm(u)+(1-end)*total*u*(1-u)*(1-2*u)
  pitch=17+7*sm(u/.24)-33*sm((u-.23)/.55)+2*sm((u-.78)/.22)
  lift=25*sin(pi*u)**1.6
  lateral=8*sin(pi*u)**2
 # pivot heel or approximate toe contact
 theta=np.radians(pitch)
 yy=theta>0 and -120 or 59
 y0=yy-p[1]
 clearance=p[2]*(cos(theta)-1)-y0*sin(theta)
 shift=y0*(1-cos(theta))-p[2]*sin(theta)
 # blend pivot displacement off the ground
 t=1 if f<=end else 1-sin(pi*u)**2
 pos=p+A([lateral*s,dy+t*shift,clearance+lift+.7])
 # Resolve the rocker against the skinned sole. Keep the planted foot at ground height.
 toeangle=-.37*max(0,pitch)*sm((.65-f)/.08)
 # Include the toe hinge in the displacement so the forefoot rolls in place.
 anchor=world([121*s,-105 if pitch>0 else 48,697.5])
 mid=loc('Toes'+ids(s))
 adj=mid+R(toeangle)@(anchor-mid)
 moved=p+R(pitch)@(adj-p)
 pos[1]=p[1]+dy+(anchor[1]-moved[1])*t
 sole=grounded(s,p,pitch,toeangle)
 pos[2]=p[2]+lift-sole+.08
 return pos,pitch
def motion(phase):
 pose={}
 wave=phase*pi*2
 sway=sin(wave-.13);travel=cos(wave)
 drop=9+5*cos(2*wave-.97)
 def place(name,r=None,move=None):
  par=bones[name]['parent']
  g=pose[par] if par else np.eye(4)
  if r is not None:g=g@rot(r,loc(name))
  if move is not None:g=tra(move)@g
  pose[name]=g
 place('Root')
 place('Pelvis',R(1.4+.7*sin(2*wave),-2.3*sway,-5.3*travel),[22*sway,-1.8*cos(2*wave),-drop])
 place('Spine',R(.4,-.22*sway,4.9*travel))
 place('Chest',R(1.2*sin(2*wave-.56),2.2*sway,5.7*cos(wave-.22)))
 place('Neck',R(-.7*cos(2*wave),.75*sway,-3.9*cos(wave-.32)))
 place('Head',R(1.6*sin(2*wave-.99),.89*sin(wave-.3),-.87*cos(wave)))
 place('Beard',R(3.4*sin(2*wave-1.22),4.7*sin(wave-.83),-1.2*travel))
 place('Pauldron',R(2.6*cos(wave-.49),-.65,0))
 place('Lantern',R(-12+6*cos(wave+.61)+2*sin(2*wave),4+4*sin(wave-.77),5*sin(wave+.3)))
 place('Keys',R(-8-7*cos(wave+.56)+2*sin(2*wave-.21),-3+5*sin(wave-.8),-7*cos(wave)))
 for s in (1,-1):
  f=(phase+(.5 if s<0 else 0))%1
  j=ids(s);a=f*2*pi
  place('Eye'+j)
  place('Clavicle'+j,R(1.1*sin(a),.8*s*cos(a),.8*s*cos(a)))
  place('UpperArm'+j,R(11.1*cos(a-.45)+2,(-1.45-1.9*sin(a-.33))*s,-s*1.2))
  place('Forearm'+j,R(-5-4*sin(a-.74),-s*.8,s*2))
  place('Hand'+j,R(-1-5*sin(a-.45),2*s*sin(a-.53),s*4))
  for i,key in enumerate(['Index','Middle','Ring','Little','Thumb']):
   rotamt=3+i*1.75+1.9*cos(a-.4)
   place(key+j,R(rotamt))
   place(key+'Tip'+j,R(rotamt*.9))
  # fitted cloth arcs. Front and back panels lift separately.
  place('Drape'+j,R(-7-15*sm((cos(a+.76)+.77)/1.46),-s*(2.1+10*sm((cos(a+1.57)+.37)/1.31)),1.4*s*sin(a)))
  place('Train'+j,R(2.8+8*sm((.7-cos(a-.73))/1.58),-s*(2.0+9*sm((cos(a+1.57)+.37)/1.31)),-2*s*sin(a)))
  thigh,shin,foot,toes=[k+j for k in ('Thigh','Shin','Foot','Toes')]
  # analytic 2-bone solve for a wide gait, knee led out slightly
  hip,knee,ankle=map(loc,[thigh,shin,foot])
  th=at(pose['Pelvis'],hip)
  ta,pitch=footgoal(s,f)
  r1=length(knee-hip);r2=length(ankle-knee)
  le=length(ta-th);along=unit(ta-th)
  pole=A([.11*s,-1,.0])
  pole=unit(pole-along*np.dot(pole,along))
  if le>r1+r2-.7:
   print('stride limit',s,phase,le-(r1+r2-.7))
   ta=th+along*(r1+r2-.7);le=r1+r2-.7
  mid=(r1*r1+le*le-r2*r2)/(2*le)
  tk=th+mid*along+np.sqrt(max(0,r1*r1-mid*mid))*pole
  pose[thigh]=tra(th-hip)@rot(from_to(knee-hip,tk-th),hip)
  pose[shin]=tra(tk-knee)@rot(from_to(ankle-knee,ta-tk),knee)
  pose[foot]=tra(ta-ankle)@rot(R(pitch),ankle)
  place(toes,R(-.37*max(0,pitch)*sm((.65-f)/.08)))
 return A([pose[b] for b in bones])
def bake():
 skeleton();build();improve();pack(2048)
 p,n,f,mat,_=geometry()
 joint,weight=[np.vstack(i) for i in zip(*(weights(a) for a in parts))]
 print('weights',np.min(weight),np.max(weight),np.sum((weight>0),1).max())
 uv=(np.vstack([a.st for a in parts])+.5)/2048
 uv[...,1]=1-uv[...,1]
 # Preserve finite tangent frames across end fans with a narrow bleed into the padded gutter.
 offset=0
 for a in parts:
  piece=uv[offset:offset+len(a.faces)]
  offset+=len(a.faces)
  axis=0 if a.box[-1] else 1
  vals=piece[:,:,axis]
  fans=np.ptp(vals,axis=1)<1.e-10
  if fans.any():
   center=(vals.min()+vals.max())*.5
   vals[fans,2]+=np.sign(vals[fans,2]-center)*1.05/2048
 # ensure mesh has no slack verts or zero-area faces
 good=length(np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]))>1.e-5
 f=f[good]
 valid=np.unique(f)
 tri=np.searchsorted(valid,f)[:,::-1].copy()
 assert np.all(good)
 merge=np.concatenate([np.arange(len(a.faces))<2*a.quads for a in parts])
 motion_mats=A([motion(i/FRAMES) for i in range(FRAMES+1)])
 motion_mats[:,:,:3,3]*=scale
 print('postprocess',len(tri),'tri',len(valid),'points',len(bones),'bones. loop mismatch',np.max(abs(motion_mats[0]-motion_mats[-1])))
 np.savez('work/body.npz',p=world(p[valid])*scale,n=normal(n[valid]),f=tri,uv=uv[good,::-1],boneid=joint[valid],weights=weight[valid],motion=motion_mats,mat=mat[good],merge=merge)
 info=dict(fps=FPS,frames=FRAMES,parts=[a.name for a in parts],bones={k:dict(parent=a['parent'],head=(a['head']*scale).tolist(),tail=(a['tail']*scale).tolist()) for k,a in bones.items()})
 json.dump(info,open('work/rig.json','w'))
if __name__=='__main__':bake()
