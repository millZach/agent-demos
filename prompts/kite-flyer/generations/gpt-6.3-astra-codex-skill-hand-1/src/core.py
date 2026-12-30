import sys,os,json,bpy,numpy as np
from mathutils import Vector,Matrix,Quaternion
from math import *
from palette import pal
A=np.asarray
def norm(v):return np.linalg.norm(v)
def unit(v):return np.array(v)/max(norm(v),1.e-10)
def clamp(v):return min(1.,max(0.,v))
def interp(t,a,b):return (1-t)*np.asarray(a)+t*np.asarray(b)
def ramp(v,a,b):return clamp((v-a)/(b-a))
def sm(v,a,b):
 t=ramp(v,a,b);return t*t*(3-2*t)
def pol(t):return np.array([sin(t),-cos(t),0])
def axis(t):return np.array([cos(t),sin(t),0])
def mirror(v,s):return np.array(v)*[s,1,1]
def dz(z):return np.array([0.,0.,z])
def right(x):return np.array([x,0.,0.])
def back(y):return np.array([0.,y,0.])
def wmix(a,b,t):
 if t<=0:return a
 if t>=1:return b
 d={}
 for key,weight in ((a,1-t),(b,t)):
  for n,w in ({key:1.} if isinstance(key,str) else key).items():d[n]=d.get(n,0)+w*weight
 return d
S=.0025
def world(v):return Vector((v[0]*S,v[1]*S,(752-v[2])*S))
def vector(v):return Vector((v[0],v[1],-v[2]))
sides=[(1,'.L'),(-1,'.R')]
bones={}
def bone(name,p,q,parent=None,z=None):
 bones[name]=(world(p),world(q),parent,z)
 return name
boxes=json.load(open('tex/boxes.json'))
def uv(k,p=None):
 if k=='HAND':return p
 (x,y,w,h),(u,v,a,b)=boxes[k]
 if p is None:return (u+.5*a,1-v-.5*b)
 return (u+a*(p[0]-x)/w,1-v-b*(p[1]-y)/h)
class Geo:
 def __init__(self,name,bind='',outline=0):
  self.name=name;self.bind=bind;self.V=[];self.W=[];self.F=[];self.T=[];self.K=[];self.L=[];self.outline=outline
 def v(self,p,w=None,l=None):
  i=len(self.V);self.V.append(np.array(p,dtype=float));self.W.append(w or self.bind);self.L.append(self.outline if l==None else l);return i
 def face(self,ids,k,co=None,flip=False):
  if flip:ids=ids[::-1];co=co[::-1] if co is not None else co
  self.F.append(list(ids));self.K.append(k)
  self.T.append([uv(k,x) for x in co] if co is not None else [uv(k)]*len(ids))
 def join(self,rows,k,coords=None,close=True,flip=False,caps=False,reverse=False):
  # rows from top down, ring order counterclockwise in XY
  n=len(rows[0])
  for j,(a,b) in enumerate(zip(rows,rows[1:])):
   for i in range(n if close else n-1):
    h=(i+1)%n
    face=[a[i],b[i],b[h],a[h]]
    pts=[(j,i),(j+1,i),(j+1,i+1),(j,i+1)]
    col=k(j,i) if callable(k) else k
    if col is None:continue
    if col in pal:tc=None
    elif callable(coords):tc=[coords(jj,ii) for jj,ii in pts]
    else:tc=[coords[jj][ii] for jj,ii in pts]
    self.face(face,col,tc,flip)
  if caps:
   for q in (0,-1):
    kk=caps if isinstance(caps,str) else (k if caps==True else caps[q])
    if kk:self.face(rows[q],kk,None,(q==-1)^flip)
  return rows
 def sweep(self,P,o,r,k,n=12,w=None,l=None,caps=True,flip=False,coords=None):
  # offset axes localized to each row
  rows=[]
  for j,pt in enumerate(P):
   a,b=o(j)
   rows.append([self.v(pt+(cos(2*pi*i/n)*a+sin(2*pi*i/n)*b)*r[j],w(j,i) if w else None,l(j,i) if l else None)for i in range(n)])
  return self.join(rows,k,coords,True,flip,caps)
 def tube(self,path,r,k,n=8,up=(0,0,1),w=None,caps=True,coords=None):
  P=np.array(path);N=len(P)
  tang=[unit(P[min(j+1,N-1)]-P[max(j-1,0)]) for j in range(N)]
  ori=[]
  for v in tang:
   a=unit(np.cross(up,v))
   if norm(a)<.99:a=unit(np.cross((0,1,0),v))
   b=unit(np.cross(v,a));up=b;ori.append((a,b))
  return self.sweep(P,lambda j:ori[j],r if isinstance(r,(list,tuple,np.ndarray)) else [r]*N,k,n,w,caps=caps,coords=coords)
 def body(self,rows,k,n=16,weight=None,shape=1,cap=True,coord=None,modify=None,angle=0,flip=False):
  R=[];UV=[]
  for j,(d,x,y,a,b,*etc) in enumerate(rows):
   ri=[];ui=[]
   for i in range(n+1):
    t=2*pi*i/n+angle
    e=shape if type(shape)!=list else shape[j]
    f=lambda v:copysign(abs(v)**e,v)
    p=A([x+a*f(sin(t)),y-b*f(cos(t)),d])
    if modify:p=modify(j,i,t,p)
    if i<n:ri.append(self.v(p,weight(j,i,t,p) if weight else None))
    if coord:ui.append(coord(j,i,t,p))
   R.append(ri);UV.append(ui)
  return self.join(R,k,UV,True,flip,cap)
 def block(self,center,axes,dims,bevel,k,edge=None,steps=1,uvfn=None,w=None,warp=None,flip=None):
  # rounded bevelled rectangle, first axis right, second away, third down. rings along depth, front first
  a,b,d=map(np.asarray,axes);x,y,z=np.array(dims)*.5;r=min(bevel,x*.85,z*.85); bevel=min(bevel*.4,y*.8)
  if flip==None:flip=np.dot(np.cross(a,d),b)<0
  rows=[];uvs=[]
  for j,(q,f) in enumerate([(-y,bevel),(-y+bevel,0),(y-bevel,0),(y,bevel)] if bevel else [(-y,0),(y,0)]):
   corners=[];us=[]
   for i in range(4):
    for m in range(steps+1 if r else 1):
     t=(i+m/steps)*pi/2
     u=(x-r)*(1 if i in [0,3] else -1)+(r-f)*cos(t)
     v=(z-r)*(1 if i<2 else -1)+(r-f)*sin(t)
     if warp:u,q1,v=warp(u,q,v)
     else:q1=q
     pt=center+a*u+b*q1+d*v
     corners.append(self.v(pt,w(pt) if callable(w) else w))
     if uvfn:us.append(uvfn(u,v))
   rows.append(corners);uvs.append(us)
  self.join(rows,edge or k,flip=flip)
  self.face(rows[0],k,uvs[0] or None,flip);self.face(rows[-1],edge or k,None,not flip)
 def build(self):
  vs=np.array([world(p) for p in self.V],float);faces=self.F[:];ws=self.W[:]
  mats=[int(k=='HAND') for k in self.K];uvs=sum(self.T,[]) if len(faces)<50 else [v for f in self.T for v in f]
  if max(self.L)>0:
   # draw a restrained ink silhouette using a second, reversed skin
   normals=np.zeros_like(vs);outline=[]
   for face in self.F:
    if max(self.L[i] for i in face)<=0:continue
    arr=vs[face];d=np.roll(arr,-1,axis=0)-arr;e=np.roll(arr,1,axis=0)-arr
    d/=np.maximum(np.linalg.norm(d,axis=1)[:,None],1e-9);e/=np.maximum(np.linalg.norm(e,axis=1)[:,None],1e-9)
    c=np.cross(d,e);normals[face]+=c
    outline.append(face)
   used=np.unique(np.asarray([i for f in outline for i in f]))
   mapping={i:len(vs)+j for j,i in enumerate(used)}
   n=normals[used]
   n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1.e-8)
   vs=np.vstack([vs,vs[used]+n*np.array(self.L)[used,None]*S*(1.4 if self.name.startswith(('04','02','01')) else 1.95 if self.name.startswith(('11','12','13','10')) else 2.2 if self.name.startswith(('09','06','14')) else 1.95)])
   for f in outline:
    faces.append([mapping[i] for i in reversed(f)]);mats.append(2);uvs.extend([uv('ink')]*len(f))
   ws+=[ws[i] for i in used]
  me=bpy.data.meshes.new(self.name);me.from_pydata(vs.tolist(),[],faces)
  obj=bpy.data.objects.new(self.name,me);bpy.context.scene.collection.objects.link(obj)
  for mat in materials:me.materials.append(mat)
  me.polygons.foreach_set('material_index',np.array(mats,'i'));me.polygons.foreach_set('use_smooth',np.ones(len(faces),'?'))
  me.uv_layers.new(name='Paint').data.foreach_set("uv",np.asarray(uvs,'f4').ravel())
  groups={}
  for i,w in enumerate(ws):
   if isinstance(w,str):w={w:1.}
   w=sorted(w.items(),key=lambda r:-r[1])[:4]
   total=sum(e for k,e in w if e>1e-5)
   for k,e in w:
    if e>1.e-5:groups.setdefault(k,{}).setdefault(round(e/total,6),[]).append(i)
  for k,v in groups.items():
   assert k in bones,(k,self.name)
   group=obj.vertex_groups.new(name=k)
   for e,ids in v.items():group.add(ids,e,'REPLACE')
  me.update()
  print(self.name,'triangles',sum(len(f)-2 for f in faces))
  return obj
def material(name,file):
 m=bpy.data.materials.new(name);m.use_nodes=True;m.use_backface_culling=True
 nd=m.node_tree.nodes;nd.clear();link=m.node_tree.links.new
 im=nd.new('ShaderNodeTexImage');im.image=bpy.data.images.load(os.path.abspath('tex/'+file+'.png'),check_existing=True);im.location=(-430,0)
 if not im.image.packed_file:im.image.pack()
 bs=nd.new('ShaderNodeBackground');bs.location=(-40,0);link(im.outputs[0],bs.inputs[0])
 out=nd.new('ShaderNodeOutputMaterial');out.location=(250,0);link(bs.outputs[0],out.inputs[0]);nd.active=im
 return m
def init():
 global materials
 bpy.ops.wm.read_factory_settings(use_empty=True)
 materials=[material('Saffron | painted cel','courier'),material('Palm | painted cel','hand'),material('Ink | reverse shell','courier')]
def rig():
 arm=bpy.data.objects.new('Kite',bpy.data.armatures.new('Kite • Deform'));scene=bpy.context.scene;scene.collection.objects.link(arm)
 bpy.context.view_layer.objects.active=arm;arm.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
 for name,(p,q,parent,z) in bones.items():
  b=arm.data.edit_bones.new(name);b.head=p;b.tail=q
  if z is not None:b.align_roll(Vector(z))
  if parent:b.parent=arm.data.edit_bones[parent]
 bpy.ops.object.mode_set(mode='OBJECT')
 arm.data.display_type='STICK';arm.show_in_front=False
 for obj in scene.objects:
  if obj.type=='MESH':
   obj.parent=arm;obj.modifiers.new('Kite • linear skin','ARMATURE').object=arm
 return arm
def export(path='test/preview',save=False):
 scene=bpy.context.scene;scene.render.fps=24;scene.view_settings.view_transform='Standard'
 if save:
  bpy.context.preferences.filepaths.save_version=0
  bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path+'.blend'))
 bpy.ops.export_scene.gltf(filepath=os.path.abspath(path+'.glb'),export_format='GLB',export_image_format='AUTO',export_animations=True,export_animation_mode='ACTIONS',export_rest_position_armature=True,export_anim_slide_to_zero=True,export_force_sampling=True,export_optimize_animation_keep_anim_armature=True)
