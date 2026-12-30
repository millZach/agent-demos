import bpy,os,sys,math,json,numpy as np
from math import sin,cos,pi,sqrt,radians as rad,tan,atan2,acos,degrees
from mathutils import Vector, Matrix, Quaternion, Euler
from collections import defaultdict
sys.dont_write_bytecode=True
ROOT='/path/to/kite'
os.chdir(ROOT)
sys.path.insert(0,ROOT+'/src')
sys.path.append('~/.agents/skills/blender-game-assets/hands')
import hands
A=lambda x:np.asarray(x,float)
def unit(x):
 x=A(x);return x/max(1e-12,np.linalg.norm(x))
def ease(t):
 t=min(1,max(0,t));return t*t*(3-2*t)
def mix(a,b,k):return A(a)*(1-k)+A(b)*k
def cr(pts,t):
 pts=A(pts);n=len(pts)-1;t=min(n,max(t,0));i=min(int(t),n-1);u=t-i
 a,b,c,d=pts[max(0,i-1)],pts[i],pts[i+1],pts[min(n,i+2)]
 return b+.5*u*(c-a+u*(2*a-5*b+4*c-d+u*(3*b-a-3*c+d)))
def samples(path,count=2):
 return np.array([cr(path,i/count) for i in range((len(path)-1)*count+1)])
def rotate(axis,angle):
 a=unit(axis);c=cos(rad(angle));s=sin(rad(angle));return c*np.eye(3)+(1-c)*np.outer(a,a)+s*np.cross(a,-np.eye(3))
def spin(a,b):
 a,b=unit(a),unit(b);return rotate(np.cross(a,b),degrees(acos(np.clip(np.dot(a,b),-1,1))))
X,Y,Z=np.eye(3);mirror=A([-1,1,1]);scale=.00252
def world(p):return (A(p)-[0,0,752])*[scale,scale,-scale]
def screen(p):return A(p)/[scale,scale,-scale]+[0,0,752]
def side(k,s=-1):return k if s==1 else k.replace('.L','.~').replace('.R','.L').replace('.~','.R')
def wt(b):
 if type(b)==str:return {b:1}
 if type(b)==tuple:
  u,v,k=b;return {u:1-k,v:k}
 return b
def normwt(w):
 w={k:v for k,v in sorted(wt(w).items(),key=lambda x:-x[1])[:4] if v>1e-5}; sm=sum(w.values());return {k:v/sm for k,v in w.items()}
def combine(a,b,t):
 a,b=wt(a),wt(b);return {k:a.get(k,0)*(1-t)+b.get(k,0)*t for k in set(a)|set(b)}
def wby(z,*rows):
 if z<=rows[0][0]:return wt(rows[0][1])
 for (za,wa),(zb,wb) in zip(rows,rows[1:]):
  if z<zb:return combine(wa,wb,(z-za)/(zb-za))
 return wt(rows[-1][1])
bpy.ops.wm.read_factory_settings(use_empty=True)
slots=json.load(open('src/slots.json'));colors=json.load(open('src/colors.json'))
def uv(tex,u=.5,v=.5):
 if tex not in slots:
  idx=colors.index(tex);u=((idx%16)+.5)/16;v=(idx//16+.5)/16;tex='palette'
 x,y,w,h=slots[tex];return ((x+.5+u*(w-1))/2048,1-(y+.5+v*(h-1))/2048)
ink='1b1218';skin='fec59e'
class Model:
 def __init__(self,name):
  self.name=name;self.p=[];self.w=[];self.f=[];self.uv=[];self.keys=defaultdict(dict)
 def v(self,p,w,keys=None):
  i=len(self.p);self.p.append(A(p));self.w.append(normwt(w(p) if callable(w) else w))
  if keys:
   for k,pos in keys.items():self.keys[k][i]=A(pos)
  return i
 def face(self,ids,c,coords=None,flip=False):
  if coords is None:tex=[uv(c)]*len(ids)
  else:tex=[uv(c,*q) for q in coords]
  self.f.append(list(reversed(ids)) if flip else list(ids));self.uv.extend(reversed(tex) if flip else tex)
 def bridge(self,aa,bb,c,v0=0,v1=1,close=True,flip=False,us=None):
  n=len(aa) if close else len(aa)-1
  if us is None:us=np.linspace(0,1,n+1)
  for i in range(n):
   j=(i+1)%len(aa)
   self.face([aa[i],aa[j],bb[j],bb[i]],c if type(c)==str else c[i],[(us[i],v0),(us[i+1],v0),(us[i+1],v1),(us[i],v1)],flip)
 def cap(self,ids,c,flip=False):
  self.face(ids,c,None,flip)
 def mark(self):return len(self.p),len(self.f)
 def mirror(self,mark):
  start,k=mark;n=len(self.p)-start;i0=sum(map(len,self.f[:k]));u=i0
  for i in range(start,len(self.p)):
   self.v(self.p[i]*mirror,{side(k):v for k,v in self.w[i].items()},{side(b):v[i]*mirror for b,v in list(self.keys.items()) if i in v})
  for f in self.f[k:]:
   self.f.append([i+n for i in f[::-1]]);self.uv.extend(self.uv[u:u+len(f)][::-1]);u+=len(f)
 def stroke(self,path,w,c,front=-Y,div=1,bias=0.,keys=None):
  # ribbon, from x,y,z,width
  p=samples(path,div);ls=[]
  for i,(*pt,width) in enumerate(p):
   tangent=p[min(i+1,len(p)-1),:3]-p[max(0,i-1),:3]
   normal=unit(front(pt) if callable(front) else front)
   across=unit(np.cross(tangent,normal))
   ls.append([self.v(A(pt)+bias*normal+across*width*d,w) for d in [-.5,.5]])
  for a,b in zip(ls,ls[1:]):self.bridge(a,b,c,close=False)
  return ls
 def tube(self,path,w,c,n=7,across=None,div=1,caps=True):
  p=samples(path,div);l=[]
  for i,q in enumerate(p):
   tang=unit(p[min(i+1,len(p)-1),:3]-p[max(0,i-1),:3])
   if across is None:across=X if abs(tang[0])<.88 else Y
   perp=unit(np.cross(tang,across));across=unit(np.cross(perp,tang))
   l.append([self.v(q[:3]+across*q[3]*cos(a)+perp*q[-1]*sin(a),w) for a in np.arange(n)*2*pi/n])
  for i in range(len(l)-1):self.bridge(l[i],l[i+1],c,i/(len(l)-1),(i+1)/(len(l)-1))
  if caps:
   self.cap(l[0],c if type(c)==str else c[0],True);self.cap(l[-1],c if type(c)==str else c[0])
  return l
 def hull(self,mark,r,c=ink,dest=None,override=None,skip=None):
  if dest is None:dest=out
  start,k=mark;N=np.zeros((len(self.p)-start,3))
  for f in self.f[k:]:
   a,b,d=(self.p[f[i]] for i in [0,1,-1]);normal=unit(np.cross(b-a,d-a))
   for i in f:N[i-start]+=normal
  ids={}
  for i,normal in enumerate(N,start):
   m=self.p[i];delta=unit(normal)*(r(m) if callable(r) else r)
   if override:delta=override(i,m,delta)
   ids[i]=dest.v(m+delta,self.w[i])
  for f in self.f[k:]:
   if skip and skip(f):continue
   dest.face([ids[i] for i in f[::-1]],c)
 def create(self,rig,mat):
  if not self.p:return
  me=bpy.data.meshes.new(self.name);me.from_pydata(world(self.p).tolist(),[],[f[::-1] for f in self.f]);me.update()
  offset=0;uvs=[]
  for f in self.f:uvs.extend(self.uv[offset:offset+len(f)][::-1]);offset+=len(f)
  assert len(uvs)==len(me.loops) and len(uvs)==len(self.uv)
  me.uv_layers.new(name='Paint').data.foreach_set('uv',np.array(uvs,'f4').ravel())
  me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
  ob=bpy.data.objects.new(me.name,me);bpy.context.scene.collection.objects.link(ob);ob.data.materials.append(mat)
  groups={}
  for i,weights in enumerate(self.w):
   for k,value in weights.items():
    assert k in rig.data.bones,k
    if k not in groups:groups[k]=ob.vertex_groups.new(name=k)
    groups[k].add([i],value,'REPLACE')
  ob.parent=rig;ob.modifiers.new('Deform','ARMATURE').object=rig
  if self.keys:
   ob.shape_key_add(name='Basis')
   for name,points in self.keys.items():
    key=ob.shape_key_add(name=name,from_mix=False);key.value=0
    for i,p in points.items():key.data[i].co=world(p)
  print(self.name,len(me.vertices),'v',sum(len(f)-2 for f in self.f),'tri')
  return ob
body=Model('Tailoring');hair=Model('Windswept');head=Model('Complexion');face=Model('Expression');gear=Model('Rigging');out=Model('Brush outline');limbs=Model('Fingers to elbow')
models=[body,hair,head,face,gear,out,limbs]
bones={}
def bone(name,h,t,p=None,roll=None):
 bones[name]=(A(h),A(t),p,roll)
def pair(name,h,t,p=None,roll=None):
 bone(name,h,t,p,roll);bone(side(name),A(h)*mirror,A(t)*mirror,side(p) if p else p,A(roll)*mirror if roll is not None else None)
def joins(m,rings,tex,vs=None,us=None,close=True,flip=False,caps=None):
 if vs is None:vs=np.linspace(0,1,len(rings))
 for i in range(1,len(rings)):m.bridge(rings[i-1],rings[i],tex if isinstance(tex,str) else tex[i-1],vs[i-1],vs[i],close,flip,us)
 if caps:
  if caps[0]:m.cap(rings[0],caps[0],not flip)
  if caps[1]:m.cap(rings[-1],caps[1],flip)
 return rings
def sp(v,e=1):return math.copysign(abs(v)**e,v)
def circ(a,e=1):return sp(sin(a),e),-sp(cos(a),e)
def rings(m,rows,w,tex,n=16,e=1,func=None,xf=None,vs=None,caps=None,start=0):
 lines=[]
 for j,row in enumerate(rows):
  x,y,z,rx,ry,*extra=row;l=[]
  for i in range(n):
   a=(i/n+start)*2*pi;u,v=circ(a,extra[0] if extra else e);p=A([x+u*rx,y+v*ry,z])
   if func:p=func(p,a,j)
   if xf:p=xf(p)
   l.append(m.v(p,w))
  lines.append(l)
 return joins(m,lines,tex,vs,caps=caps)
def rig_create():
 ar=bpy.data.armatures.new('Kite • FK');ob=bpy.data.objects.new('Kite',ar);bpy.context.scene.collection.objects.link(ob);bpy.context.view_layer.objects.active=ob;ob.select_set(True)
 bpy.ops.object.mode_set(mode='EDIT')
 for n,(a,b,p,z) in bones.items():
  e=ar.edit_bones.new(n);e.head=world(a);e.tail=world(b)

  if z is not None:e.align_roll(A(z)*[1,1,-1])
 for n,(_,_,p,_) in bones.items():
  if p:ar.edit_bones[n].parent=ar.edit_bones[p]
 bpy.ops.object.mode_set(mode='OBJECT');ar.display_type='STICK';ob.show_in_front=False
 for s in ['L','R']:ob['hand_shape_'+s]=.32
 return ob
