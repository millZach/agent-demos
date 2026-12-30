import bpy, bmesh, math, mathutils, sys, json, os, time
from math import sin,cos,pi,tau,radians,sqrt,atan2,exp
from mathutils import Vector as V, Matrix as M, Quaternion as Q
from collections import defaultdict
os.chdir('/path/to/build')
args=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.fps=24
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1
scene.view_settings.view_transform='Standard'
root=bpy.data.collections.new('CLOCK   /   Character')
scene.collection.children.link(root)
model=bpy.data.collections.new('01   •   Skinned meshes')
root.children.link(model)
S=.0025
def W(p):return V((p[0]*S,p[1]*S,(742-p[2])*S))
def D(p):return V((p[0],p[1],-p[2]))
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
atlas=json.load(open('map.json'))
img=bpy.data.images.load(os.path.abspath('Journeyman.png'))
img.pack()
materials=[]
for title,spec,rough,mt in [('Enamel   /   Painted albedo',.18,.82,0),('Foundry   /   Satin metals',.4,.36,.46),('Optics   /   Smoked glass',.5,.19,.23)]:
 mat=bpy.data.materials.new(title);materials.append(mat)
 mat.use_nodes=True
 bsdf=mat.node_tree.nodes.get('Principled BSDF')
 tex=mat.node_tree.nodes.new('ShaderNodeTexImage')
 tex.location=(-340,300);tex.image=img;tex.label='JOURNEYMAN    •    2048'
 mat.node_tree.links.new(tex.outputs[0],bsdf.inputs['Base Color'])
 bsdf.inputs['Roughness'].default_value=rough
 bsdf.inputs['Metallic'].default_value=mt
 bsdf.inputs['Specular IOR Level'].default_value=spec
 mat.use_backface_culling=True
metal=set('brass buckle gold gleam bronze metal steel silv iron'.split())
def uvcoord(k,u,v):
 x,y,w,h=atlas[k]
 return ((x+w*u)/2048,1-(y+h*v)/2048)
def mix(a,b,t):return a*(1-t)+b*t
def clamp(v,a=0,b=1):return min(b,max(a,v))
def unit(v):return V(v).normalized()
def proj(v,n):return unit(V(v)-V(n)*V(v).dot(V(n)))
def blend(a,b,t):return {a:1-clamp(t),b:clamp(t)}
def lr(s):return '.L' if s>0 else '.R'
def interp(prof,t):
 for a,b in zip(prof,prof[1:]):
  if t<=b[0]:
   return tuple(mix(x,y,clamp((t-a[0])/(b[0]-a[0]))) for x,y in zip(a[1:],b[1:]))
 return prof[-1][1:]
class Part:
 def __init__(self,n,b='head'):
  global obj
  obj=self;self.name=n;self.bone=b
  self.v=[];self.f=[];self.uv=[];self.mats=[];self.sm=[];self.w=[]
  parts.append(self)
 def vert(self,p,b=None):
  b=b or self.bone
  if callable(b):b=b(V(p))
  if isinstance(b,str):b={b:1.0}
  self.w.append(b);self.v.append(W(p));return len(self.v)-1
 def face(self,inds,k,uv=None,smooth=True):
  if uv==None:uv=[(.5,.5)]*len(inds)
  self.mats.append(1 if k in metal else 2 if k=='lens' else 0)
  self.f.append(inds);self.uv.extend(uvcoord(k,u,v) for u,v in uv);self.sm.append(smooth)
 def finish(self):
  if not self.v:return
  me=bpy.data.meshes.new(self.name)
  me.from_pydata(self.v,[],self.f);me.update()
  used=sorted(set(self.mats))
  for i in used:me.materials.append(materials[i])
  uv=me.uv_layers.new(name='Atlas')
  uv.data.foreach_set('uv',[a for b in self.uv for a in b])
  for f,mi,s in zip(me.polygons,self.mats,self.sm):
   f.material_index=used.index(mi);f.use_smooth=s
  bm=bmesh.new();bm.from_mesh(me)
  bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
  bm.to_mesh(me);bm.free()
  me.update()
  ob=bpy.data.objects.new(self.name,me);model.objects.link(ob)
  groups={}
  for vi,weights in enumerate(self.w):
   for name,val in weights.items():
    if val>.000001:
     if name not in groups:groups[name]=ob.vertex_groups.new(name=name)
     groups[name].add([vi],val,'REPLACE')
  self.ob=ob
  print(self.name,len(me.vertices),len(me.loop_triangles))
parts=[]
def grid(rows,tex,wt=None,uv=None,caps=None,wrap=True,smooth=True,flip=False):
 n=len(rows[0]);m=len(rows)
 closed=rows[0] is rows[-1]
 ids=[[obj.vert(p,wt[j][i] if isinstance(wt,list) else wt) for i,p in enumerate(row)] for j,row in enumerate(rows[:-1] if closed else rows)]
 if closed:ids.append(ids[0])
 for j in range(m-1):
  for i in range(n if wrap else n-1):
   k=tex(j,i) if callable(tex) else tex[j] if isinstance(tex,list) else tex
   if not k:continue
   ij=[(j,i),(j,i+1),(j+1,i+1),(j+1,i)]
   if not flip:ij.reverse()
   fn=lambda a,b:uv(a,b,rows[a][b%n]) if callable(uv) else uv[a][b]
   obj.face([ids[a][b%n] for a,b in ij],k,[fn(a,b) for a,b in ij] if uv else None,smooth)
 if caps:
  if type(caps)==str:caps=[caps,caps]
  for j,k,inds in [(0,caps[0],ids[0]),(-1,caps[1],ids[-1][::-1])]:
   if k:
    if flip:inds=inds[::-1]
    if k=='lens' or k=='ear':
     co={idx:(.5+.5*sin(i*tau/n),.5-.5*cos(i*tau/n)) for i,idx in enumerate(ids[j])}
     obj.face(inds,k,[co[idx] for idx in inds],False)
    else:obj.face(inds,k,None,False)
 return ids
def oval(center,u,v,n=16,pow=1,ang=0):
 def power(k):return math.copysign(abs(k)**pow,k)
 return [V(center)+V(u)*power(sin(i*tau/n+ang))-V(v)*power(cos(i*tau/n+ang)) for i in range(n)]
def loft(profile,tex,n=24,wt=None,power=1,uv=None,cap=None,ang=0,smooth=True):
 rows=[oval((x,y,z),X*w,Y*d,n,power,ang) for z,x,y,w,d in profile]
 grid(rows,tex,wt,uv,cap or (tex if type(tex)==str else (tex[0],tex[-1])),smooth=smooth)
def ball(c,r,k,n=10,m=6,wt=None,axes=(X,Y,Z)):
 if type(r) in [float,int]:r=(r,r,r)
 u,v,w=[a*t for a,t in zip(axes,r)]
 rows=[]
 for j in range(m):
  a=(j+.21)/(m-.58)*pi
  rows.append(oval(V(c)-cos(a)*w,sin(a)*u,sin(a)*v,n))
 grid(rows,k,wt,caps=k)
def lathe(c,u,v,axis,rings,tex,n=16,wt=None,cap=None,smooth=True):
 rows=[oval(V(c)+V(axis)*h,V(u)*r,V(v)*r,n) for h,r in rings]
 grid(rows,tex,wt,caps=cap or (tex if type(tex)==str else (tex[0],tex[-1])),smooth=smooth)
def button(c,axis,r=4,k=None,n=12,wt=None):
 d=unit(axis);u=proj(X if abs(d.x)<.9 else Z,d);v=d.cross(u)
 h=r
 lathe(c,u*r,v*r,d*h,[(-.34,.91),(.06,1),(.2,.92),(.28,.76),(.49,.62),(.62,.34)],k or ['ink','bronze','gold','buckle','brass'],n,wt,('ink','gold'))
def tangent(path,j):
 return unit(V(path[min(j+1,len(path)-1)])-V(path[max(0,j-1)]))
def tube(points,r,k,n=7,wt=None,up=None,closed=False,uv=None,smooth=True):
 path=list(map(V,points));rows=[]
 for j,c in enumerate(path):
  d=tangent(path,j) if not closed else unit(path[(j+1)%len(path)]-path[(j-1)%len(path)])
  if up==None:up=X if abs(d.x)<.9 else Y
  up=proj(up,d)
  rad=r[j] if type(r)==list else r
  rows.append(oval(c,up*rad,d.cross(up)*rad,n))
 if closed:rows.append(rows[0])
 grid(rows,k,wt,uv,(k,k) if not closed else None,smooth=smooth)
def cat(path,sub=2):
 p=[V(t) for t in path];out=[]
 for j in range(len(p)-1):
  a,b,c,d=p[max(j-1,0)],p[j],p[j+1],p[min(len(p)-1,j+2)]
  for i in range(sub):
   t=i/sub
   out.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t*t*t))
 return out+[p[-1]]
def lock(points,width,normal,shade=0,sub=2):
 path=cat(points,sub)
 rows=[]
 for j,c in enumerate(path):
  t=j/(len(path)-1)
  d=tangent(path,j)
  a=j//sub;b=min(a+1,len(points)-1);f=(j%sub)/sub
  w,h=[max(.045,mix(u,v,f)) for u,v in zip(width[a],width[b])]
  N=proj(mix(V(normal[a]),V(normal[b]),f) if type(normal)==list else normal,d)
  U=unit(N.cross(d))
  rows.append([c+U*w*sin(tau*i/8)-N*h*cos(tau*i/8) for i in range(8)])
 grid(rows,'lock'+str(shade),uv=lambda j,i,p:(i/8,j/(len(rows)-1)),caps=('hair3','brun'))
def rectangle(rx,ry,r,sub=2):
 return [(x*(rx-r)+r*cos((i+u/sub)*pi/2),y*(ry-r)+r*sin((i+u/sub)*pi/2)) for i,(x,y) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]) for u in range(sub+1)]
def block(c,u,v,w,rx,ry,rd,rad,bvl,k,n=2,wt=None,uv=None,cap=None):
 rows=[[V(c)+x*u+y*v+d*w for x,y in rectangle(rx-o,ry-o,max(.1,rad-o),n)] for o,d in [(bvl,-rd),(0,-rd+bvl),(0,rd-bvl),(bvl,rd)]]
 grid(rows,k,wt,uv,caps=cap or (k if type(k)==str else (k[0],k[-1])))
def run(n):exec(compile(open(n+'.py').read(),n+'.py','exec'),globals())
run('head')
if os.path.exists('body.py'):run('body')
if os.path.exists('hands.py'):run('hands')
for o in parts:o.finish()
print('Total tris',sum(len(ob.data.loop_triangles) for ob in model.objects))
if os.path.exists('rig.py'):run('rig')
run('review')
