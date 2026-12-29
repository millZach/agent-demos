from forms import *
from mathutils import Euler
import numpy as np
tailidx=[14,17,20,23,26,29,32]
sides=[(1,'.L'),(-1,'.R')]
def tailname(i):return 'Tail.%02d'%(1+i)
def legnames(h,suf):return [z+suf for z in (('Thigh','Shin','Foot','HindDigits') if h else ('UpperArm','Forearm','Hand','ForeDigits'))]
def skeleton():
 arm=bpy.data.armatures.new('Ripple • skeleton')
 o=bpy.data.objects.new('Ripple',arm);bpy.context.collection.objects.link(o);only(o)
 arm.display_type='OCTAHEDRAL';o.show_in_front=True
 bpy.ops.object.mode_set(mode='EDIT')
 def bone(name,a,b,parent=None):
  e=arm.edit_bones.new(name);e.head=a;e.tail=b
  if parent:e.parent=arm.edit_bones[parent]
  return e
 bone('Root',(0,0,0),(0,-.38,0))
 bone('Pelvis',axis(13),axis(9),'Root')
 bone('Chest',axis(9),axis(4),'Pelvis')
 bone('Head',(0,-.504,1.044),(0,-1.534,1.176),'Chest')
 c,n,_,_=padframe();bone('Lily',c,c+n*.36,'Head')
 for d,s in sides:
  c,n,_,_=orbit();bone('Eye'+s,mirror(c,d),mirror(c+n*.385,d),'Head')
  for h in (0,1):
   j,f,r=limb(h);names=legnames(h,s)
   ends=j+[j[2]+f*.206-V((0,0,.082)),j[2]+f*.524-V((0,0,.115))]
   for k,name in enumerate(names):bone(name,mirror(ends[k],d),mirror(ends[k+1],d),names[k-1] if k else ('Pelvis' if h else 'Chest'))
 for i,(a,b) in enumerate(zip(tailidx,tailidx[1:])):bone(tailname(i),axis(a),axis(b),'Pelvis' if i==0 else tailname(i-1))
 bpy.ops.object.mode_set(mode='OBJECT')
 for name,color,bones in [('Core','THEME04',['Root','Pelvis','Chest','Head']),('Face & flower','THEME03',['Lily','Eye.L','Eye.R']),('Tail','THEME09',[tailname(i) for i in range(6)])]+[('Limbs'+s,'THEME01' if d==1 else 'THEME02',legnames(0,s)+legnames(1,s)) for d,s in sides]:
  bc=arm.collections.new(name)
  for b in bones:bc.assign(arm.bones[b]);arm.bones[b].color.palette=color
 return o
def blendweights(plan):
 # cubic transitions between adjacent controls
 a=plan[0][0];out={}
 for b,w in plan[1:]:
  if w<=.0002:break
  if w>.9998:a=b;continue
  return {a:1-w,b:w}
 return {a:1.}
def bind(rig,c,auto=False):
 o=c.ob
 if auto:
  only(rig);o.select_set(True)
  bpy.ops.object.parent_set(type='ARMATURE_AUTO')
 else:
  md=o.modifiers.new('Skin','ARMATURE');md.object=rig;o.parent=rig
 weights=[]
 for v,tag in zip(o.data.vertices,c.tags):
  suf='.L' if v.co.x>=0 else '.R'
  if c.kind=='body':
   code,i,a,b=tag
   if code==0:
    trans=sm((i-8.1)/4.9)
    plan=[('Head',0),('Chest',sm((i+1)/4.8)),('Pelvis',sm((i-6.2)/5.9))]
    for k,t in enumerate(tailidx[:-1]):plan.append((tailname(k),sm((i-(t-2))/4)))
    w=blendweights(plan)
    if (2<=i<=6 or 10<=i<=14) and abs(a)>.77:
     h=int(i>8);upper=legnames(h,suf)[0]
     fac=.138*sm((abs(a)-.765)/.225)
     w={b:v*(1-fac) for b,v in w.items()};w[upper]=fac
   else:
    h=int(abs(code)==2);suf='.L' if code>0 else '.R'
    names=legnames(h,suf)
    w=blendweights([('Pelvis' if h else 'Chest',0),(names[0],sm((i+.57)/3.05)),(names[1],sm((i-2.30)/3.52)),(names[2],sm((i-8.)/3.50)),(names[3],sm((i-11.84)/2.93))])
  elif c.kind=='eye':w={'Eye'+suf:1.}
  elif c.kind in ('pad','petals','gold'):w={'Lily':1.}
  else:w={'Head':1.}
  weights.append(w)
 if c.kind=='body':
  # distribute the strain across the inner shoulder and haunch
  adj=[set() for _ in c.tags]
  for e in o.data.edges:
   a,b=e.vertices;adj[a].add(b);adj[b].add(a)
  for step in range(10):
   new=[]
   for i,(w,t) in enumerate(zip(weights,c.tags)):
    a,j,z,_=t
    fac=0.
    if a==0 and 0<=j<16:fac=sm((abs(z)-.465)/.36)*.79
    elif a:fac=sm((5.-j)/2.3)*.79
    if fac>0.:
     ww={k:v*(1-fac) for k,v in w.items()}
     for u in adj[i]:
      for k,v in weights[u].items():ww[k]=ww.get(k,0)+v*fac/len(adj[i])
     w=dict(sorted(((k,v) for k,v in ww.items() if v>.0006),key=lambda item:-item[1])[:4])
     den=sum(w.values());w={k:v/den for k,v in w.items()}
    new.append(w)
   weights=new
 o.vertex_groups.clear()
 for b in rig.data.bones:
  if any(b.name in w for w in weights):
   group=o.vertex_groups.new(name=b.name)
   for i,w in enumerate(weights):
    if w.get(b.name,0)>0:group.add([i],w[b.name],'REPLACE')
 assert all(abs(sum(g.weight for g in v.groups)-1)<1e-5 and 1<=len(v.groups)<=4 for v in o.data.vertices)
def attach(auto=False):
 rig=skeleton()
 for c in parts.values():bind(rig,c,auto and c.kind=='body')
 return rig
def rot(x,y,z):return Euler((x,y,z),'XYZ').to_matrix().to_4x4()
I=Matrix.Identity(4)
T=Matrix.Translation
def pivot(q,r):return T(q)@r@T(-q)
def footmap(p,h,d,stride,test):
 contact=.60
 j,f,_=limb(h);s=unit((-f.y,f.x,0))
 swing=sat((p-contact)/(1-contact));lift=sin(swing*pi)**2
 slide=stride*(p-contact*.5-sm(swing))
 vert=(.182 if not h else .153)*lift
 lateral=(.128 if h else .111)*lift
 wrist=j[2]
 roll=(.31 if not h else .22)*sin(tau*swing)*sin(pi*swing)
 if test:
  slide*=1.22;vert*=1.62;lateral*=1.30;roll*=1.45
 # Rotations are about the across-palm axis
 footrot=Matrix.Rotation(roll,4,s)@Matrix.Rotation(.155*lift,4,'Z')
 m=T(V((lateral,slide,vert)))@pivot(wrist,footrot)
 tip=m@pivot(wrist+f*.206-V((0,0,.082)),Matrix.Rotation(-roll*.75-.092*lift,4,s))
 if d<0:
  mirrorX=Matrix.Diagonal((-1.,1.,1.,1.))
  m=mirrorX@m@mirrorX;tip=mirrorX@tip@mirrorX
 return m,tip
def solve(a,b,c,start,end):
 ab=b-a;bc=c-b;ad=c-a
 target=end-start
 axis=target.normalized();al=ab.length;bl=bc.length;dist=target.length
 assert dist < al+bl and dist>abs(al-bl),dist
 # Carry the outward elbow or knee pole with the diagonal
 rest=ad.normalized();pole=(ab-rest*ab.dot(rest)).normalized()
 pole=rest.rotation_difference(axis)@pole
 u=(al*al-bl*bl+dist*dist)/(2*dist)
 mid=start+axis*u+pole*sqrt(max(0,al*al-u*u))
 def swing(a,b,p,q):return T(p)@(b-a).rotation_difference(q-p).to_matrix().to_4x4()@T(-a)
 return swing(a,b,start,mid),swing(b,c,mid,end)
def dance(f,test=False):
 stride=.916
 x=tau*f
 # Pairs of steps roll the hips and ripple forward into the head
 bob=-.010-.028*cos(2*x-.38)
 mm=1 if not test else 1.54
 if test:bob-=.023
 pel=T(V((.046*sin(x-.66)*mm, .018*sin(2*x+.55),bob)))@pivot(axis(13),rot(.011*cos(2*x+.62),.047*sin(x-1.2)*mm,.110*cos(x-.42)*mm))
 chest=pel@pivot(axis(9),rot(-.014*cos(2*x-.6),-.088*sin(x-1.26)*mm,-.202*cos(x-.61)*mm))
 head=chest@pivot(V((0,-.504,1.044)),rot(-.025+.025*cos(2*x-1.05),.079*sin(x-1.18)*mm,.059*cos(x-.97)*mm+(.36*sin(x) if test else 0)))
 out={'Root':I,'Pelvis':pel,'Chest':chest,'Head':head,'Lily':head@pivot(padframe()[0],rot(.052*sin(2*x-.85)*mm,.064*sin(x-1.9)*mm,0))}
 for d,suf in sides:
  out['Eye'+suf]=head@pivot(mirror(orbit()[0],d),rot(-.015*sin(x*2-.35)*mm,0,.046*cos(x+.36)*mm))
  for h in (0,1):
   u,l,w,dig=legnames(h,suf)
   p=(f+(.5 if d<0 else 0)+(.433 if h else 0))%1
   out[w],out[dig]=footmap(p,h,d,stride,test)
   a,b,c=[mirror(v,d) for v in limb(h)[0]]
   out[u],out[l]=solve(a,b,c,(pel if h else chest)@a,out[w]@c)
 prev=pel
 for i,t in enumerate(tailidx[:-1]):
  q=axis(t)
  yaw=(.103+.012*i)*cos(x-.55-i*.91)*mm
  pitch=(.022+.004*i)*sin(2*x-.5-i*.91)
  # absolute (world-space) lift, preserves each tail segment length
  if i==0:pitch+=.047 if not test else .068
  prev=prev@pivot(q,rot(pitch,.012*sin(x-i*.85),yaw));out[tailname(i)]=prev
 return out
def setpose(rig,mats,frame=None,scale=1.):
 for pb in rig.pose.bones:
  b=pb.bone
  p=b.parent
  tr=mats[b.name].copy();tr.translation*=scale
  if p:
   par=mats[p.name].copy();par.translation*=scale
   tr=par.inverted()@tr
  tr=b.matrix_local.inverted()@tr@b.matrix_local
  pb.rotation_mode='QUATERNION';pb.rotation_quaternion=tr.to_quaternion()
  pb.location=tr.translation if b.name=='Pelvis' else V((0,0,0))
  if frame:
   pb.keyframe_insert('rotation_quaternion',frame=frame,group=b.name)
   if b.name=='Pelvis':pb.keyframe_insert('location',frame=frame,group=b.name)
 bpy.context.view_layer.update()
def walk(rig,scale):
 sc=bpy.context.scene;sc.render.fps=30;sc.frame_start=1;sc.frame_end=32;sc.frame_set(1)
 for i in range(33):setpose(rig,dance(i/32),i+1,scale)
 act=rig.animation_data.action;act.name='Walk'
 for layer in act.layers:
  for strip in layer.strips:
   for bag in strip.channelbags:
    for fc in bag.fcurves:
     for pt in fc.keyframe_points:pt.interpolation='LINEAR'
     fc.modifiers.new('CYCLES')
 sc.frame_set(1);bpy.context.view_layer.update()
