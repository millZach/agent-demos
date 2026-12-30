import os,sys,math,json,bpy,numpy as np
from math import sin,cos,pi,atan2,acos,asin,sqrt,radians as rad,degrees as deg,tau
from mathutils import Vector as Vec, Quaternion as Quat, Matrix as Mat, Euler
sys.dont_write_bytecode=True
sys.path.insert(0,"~/.agents/skills/blender-game-assets/hands")
import hands
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.fps=24
sc.frame_start=1;sc.frame_end=25
sc.view_settings.view_transform='Standard'
sc.render.image_settings.file_format='PNG'
sc.render.film_transparent=True
sc.render.engine='BLENDER_WORKBENCH'
shade=sc.display.shading
shade.light='FLAT';shade.color_type='TEXTURE';shade.show_backface_culling=True
shade.show_specular_highlight=False;shade.show_cavity=False;shade.show_shadows=False
sc.display.render_aa='16'
S=.0022
def V(x,y,h):return Vec((x,y,-h))
def pos(p):return (p+Vec((0,0,794)))*S
U=Vec((0,0,1));X=Vec((1,0,0));Y=Vec((0,1,0));F=-Y
def clamp(x,a=0,b=1):return min(max(x,a),b)
def sm(a,b,x):
 t=clamp((x-a)/(b-a));return t*t*(3-2*t)
def lerp(a,b,t):return a+(b-a)*t
def get(a,*args):return a(*args) if callable(a) else a
def sample(arr,x):
 if x<=arr[0][0]:return arr[0][1:]
 for a,b in zip(arr,arr[1:]):
  if x<=b[0]:
   t=(x-a[0])/(b[0]-a[0]);return [lerp(l,r,t) for l,r in zip(a[1:],b[1:])]
 return arr[-1][1:]
def mix(a,b,t):
 t=clamp(t);return {a:1-t,b:t}
def wm(x,*rows):
 if x<=rows[0][0]:return rows[0][1]
 for a,b in zip(rows,rows[1:]):
  if x<=b[0]:return mix(a[1],b[1],(x-a[0])/(b[0]-a[0]))
 return rows[-1][1]
def weights(w):
 if isinstance(w,str):return {w:1}
 w={k:v for k,v in w.items() if v>.00015};w=dict(sorted(w.items(),key=lambda t:-t[1])[:4]);return {k:v/sum(w.values()) for k,v in w.items()}
lay=json.load(open('art/layout.json'));pal=json.load(open('art/palette.json'))
def tx(key,u=.5,v=.5):
 if isinstance(key,int):u=((key%8)+.5)/8;v=((key//8)+.5)/8;key='palette'
 x,y,w,h=lay[key];return ((x+clamp(u)*w)/2048,1-(y+clamp(v)*h)/2048)
im=bpy.data.images.load(os.path.abspath('art/Evenfall.png'));im.pack()
def create_mat(name):
 m=bpy.data.materials.new(name);m.use_nodes=True;m.use_backface_culling=True;m.use_backface_culling_shadow=True
 n=m.node_tree.nodes;n.clear()
 t=n.new('ShaderNodeTexImage');t.image=im;t.location=(-510,100)
 bg=n.new('ShaderNodeBackground');bg.location=(-150,100)
 o=n.new('ShaderNodeOutputMaterial');o.location=(120,100)
 m.node_tree.links.new(t.outputs[0],bg.inputs[0]);m.node_tree.links.new(bg.outputs[0],o.inputs['Surface']);n.active=t
 return m
base=create_mat('Evenfall • Painted silk');outline=create_mat('Evenfall • Ink')
bones={}
def bone(n,a,b,par=None,z=None):bones[n]=(a,b,par,z)
bone('Root',V(0,0,794),V(0,-70,794))
bone('Hips',V(0,2,358),V(0,2,295),'Root')
bone('Spine',V(0,2,295),V(0,0,230),'Hips')
bone('Chest',V(0,0,230),V(0,4,164),'Spine')
bone('Neck',V(0,4,164),V(0,0,116),'Chest')
bone('Head',V(0,0,116),V(0,0,41),'Neck')
HEAD='Head';HIP='Hips';CHEST='Chest'
class Part:
 def __init__(self,name,ink=0):
  global pt
  pt=self;parts.append(self)
  self.name=name;self.v=[];self.f=[];self.w=[];self.uv=[];self.r=[];self.ink=[];self.col=ink;self.shape={}
 def vert(self,p,w,r=0):
  self.v.append(p.copy());self.w.append(weights(w));self.r.append(r);self.ink.append(self.col)
  return len(self.v)-1
 def face(self,idx,key,uv=None,flip=False):
  if len(idx)<3:return
  if uv is None:uv=[(.5,.5)]*len(idx)
  idx=list(idx)
  if flip:idx=idx[::-1];uv=uv[::-1]
  self.f.append(idx);self.uv+= [tx(key,*p) for p in uv]
 def object(self,arm):
  if not self.f:return
  v=self.v;w=self.w;f=self.f;uv=self.uv
  o_start=len(f)
  if max(self.r)>0:
   tmp=bpy.data.meshes.new('_');tmp.from_pydata(v,[],f);tmp.update()
   d={}
   for i,r in enumerate(self.r):
    if r>0:d[i]=len(v);v.append(v[i]+tmp.vertices[i].normal*r);w.append(w[i])
   for q in f[:]:
    if all(i in d for i in q):
     f.append([d[i] for i in q[::-1]])
     uv += [tx(self.ink[i]) for i in q[::-1]]
   bpy.data.meshes.remove(tmp)
  me=bpy.data.meshes.new(self.name);me.from_pydata([pos(x) for x in v],[],f);me.update()
  me.materials.append(base)
  if len(f)>o_start:
   me.materials.append(outline)
   me.polygons.foreach_set('material_index',np.asarray([0]*o_start+[1]*(len(f)-o_start),'i'))
  me.polygons.foreach_set('use_smooth',[True]*len(f))
  me.uv_layers.new(name='Paint').data.foreach_set('uv',np.array(uv,'f').ravel())
  ob=bpy.data.objects.new(self.name,me);sc.collection.objects.link(ob)
  for k in sorted(set(k for g in w for k in g)):
   assert k in bones,k
   vg=ob.vertex_groups.new(name=k)
   for i,d in enumerate(w):
    if k in d:vg.add([i],d[k],'REPLACE')
  if self.shape:
   ob.shape_key_add(name='Basis')
   for k,vals in self.shape.items():
    sh=ob.shape_key_add(name=k,from_mix=False);sh.value=0
    for i,p in vals.items():sh.data[i].co=pos(p)
  ob.parent=arm;ob.modifiers.new("Deform","ARMATURE").object=arm
  me.calc_loop_triangles();print(self.name,len(me.loop_triangles),'tris')
  return ob
parts=[]
def grid(R,n,fn,key,w,r=0,uv=lambda u,t,p:(u,t),wrap=True,caps=False,flip=False,inside=None,capkey=None):
 # row input label, 0..1 across. moving down in v and right in u
 rows=[]
 for j,t in enumerate(R):
  row=[]
  for i in range(n if wrap else n+1):
   u=i/n;p=fn(u,t)
   row.append(pt.vert(p,get(w,u,t,p),get(r,u,t,p)))
  rows.append(row)
 for j in range(len(R)-1):
  for i in range(n):
   q=[(j,i),(j+1,i),(j+1,i+1),(j,i+1)]
   idx=[rows[a][b%len(rows[a])] for a,b in q]
   coords=[uv(b/n,R[a],pt.v[v]) for (a,b),v in zip(q,idx)]
   pt.face(idx,get(key,(i+.5)/n,j),coords,flip)
   
 if inside!=None:
  copies={i:pt.vert(pt.v[i],pt.w[i]) for row in rows for i in row}
  for j in range(len(R)-1):
   for i in range(n):
    l=(i+1)%len(rows[j])
    q=[(j,i),(j+1,i),(j+1,i+1),(j,i+1)]
    idx=[rows[a][b%len(rows[a])] for a,b in q]
    coords=[uv(b/n,R[a],pt.v[v]) for (a,b),v in zip(q,idx)]
    pt.face([copies[k] for k in idx],inside,coords,flip=not flip)
 if caps:
  for j in ([0,-1] if caps==True else caps):
   pt.face(rows[j],get(key,.5,0) if capkey is None else capkey,flip=flip^(j!=0))
 return rows
def orb(c,r,key,w,ink=.5,n=12,m=7,rot=None):
 def fn(u,v):
  a=(u-.5)*tau;b=(.5-v)*pi
  p=Vec((r[0]*cos(b)*sin(a),-r[1]*cos(b)*cos(a),r[2]*sin(b)))
  return c+(rot@p if rot!=None else p)
 return grid([(i+.38)/(m-.24) for i in range(m)],n,fn,key,w,ink,caps=True)
def cat(C,steps=2):
 a=np.asarray(C,dtype=float);A=np.concatenate(([a[0]],a,[a[-1]]),0);out=[]
 for i in range(len(a)-1):
  q,b,d,e=A[i:i+4]
  for j in range(steps):
   t=j/steps;out.append(b+.5*t*(d-q+t*(2*q-5*b+4*d-e+t*(-q+3*b-3*d+e))))
 return np.array(out+[a[-1]])
def tube(C,key,w,ink=.55,n=8,steps=2,normal=F,caps=True,uv=None,offset=0):
 adaptive_t=pt.name.startswith(('03','04')) and steps==2
 if adaptive_t:
  dense=cat(C,6)
  def refine(l,r):
   if r-l<=1:return [l]
   linear=np.linspace(dense[l],dense[r],r-l+1);err=np.linalg.norm(dense[l:r+1]-linear,axis=1);j=np.argmax(err)
   tol=.337 if pt.name.startswith("03") else .558
   if err[j]>tol or np.linalg.norm(dense[r,:3]-dense[l,:3])>18:
    j=l+(r-l)//2 if err[j]<=tol else l+j;return refine(l,j)+refine(j,r)
   return [l]
  indices=refine(0,len(dense)-1)+[len(dense)-1];a=dense[indices]
 else:a=cat(C,steps)
 ps=[V(*q[:3]) for q in a];L=len(ps);basis=[];last=None
 for i,P in enumerate(ps):
  z=(ps[min(i+1,L-1)]-ps[max(0,i-1)]).normalized()
  N=get(normal,i/(L-1),P)
  if N is None:N=last if last!=None else F
  if abs(z.dot(N.normalized()))>.998:N=last if last!=None else X
  if last!=None and pt.name.startswith(('03','04')):
   nrm=N.normalized();tr=prev.rotation_difference(z)@last;val=nrm-z*nrm.dot(z)
   if val.dot(tr)<0 and val.length<.4:val=-val
   N=tr.lerp(val.normalized(),.53*sm(.1,.8,val.length)).normalized()
  b=N.cross(z).normalized();N=z.cross(b).normalized();last=N;prev=z
  basis.append((b,N))
 def fn(u,i):
  x,y=basis[i];q=a[i];ang=(u-.5)*tau+offset
  def prof(v):return math.copysign(abs(v)**.49,v) if key=='ribbon' else v
  return ps[i]+x*(max(.07,q[3])*prof(sin(ang)))+y*(max(.07,q[4] if len(q)>4 else q[3])*prof(cos(ang)))
 def rad0(u,i,p):return min(get(ink,u,i/(L-1),p),max(.08,a[i][3]*.65))
 return grid(range(L),n,fn,key,lambda u,i,p:get(w,u,i/(L-1),p),rad0,uv=lambda u,i,p: (u,indices[i]/(len(dense)-1) if adaptive_t else i/(L-1)) if not uv else uv(u,i/(L-1),p),caps=caps)
def cord(C,r,key,w,ink=0,n=5,steps=2,normal=None):
 return tube([(*p,r) for p in C],key,w,ink,n,steps,normal)
def stitch(p0,p1,key,w):
 i=pt.vert(p0[0],w);j=pt.vert(p1[0],w)
 for p,q in zip(p0[1:],p1[1:]):
  a=pt.vert(p,w);b=pt.vert(q,w);pt.face([i,j,b,a],key);pt.face([i,j,b,a],key,flip=True);i,j=a,b
def execute(path):exec(compile(open(path).read(),path,'exec'),globals())
execute('face.py')
execute('hair.py')
execute('body.py')
execute('props.py')
execute('rig.py')

