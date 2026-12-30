import bpy,os,sys,numpy as np, math, collections
from mathutils import Matrix,Vector,Quaternion,Euler
from math import sin,cos,tan,sqrt,radians,pi,atan2,acos,asin
from swatch import *
bpy.ops.wm.read_factory_settings(use_empty=True)
S=1/400
C=bpy.context
sc=C.scene
D=bpy.data
def arr(p):return np.array(p,float)
def v(x,y,z):return arr((x,y,z))
X,Y,Z=np.eye(3)
def norm(P):return np.linalg.norm(P)
def unit(p):return arr(p)/max(norm(p),1.e-9)
cross=np.cross
def world(t):return (t[0]*S,t[1]*S,(742-t[2])*S)
def direction(t):return (t[0],t[1],-t[2])
def mix(a,b,t):return a+(b-a)*t
def clamp(t):return max(0,min(1,t))
def sm(t):t=clamp(t);return t*t*(3-2*t)
def signpow(a,b):return math.copysign(abs(a)**b,a)
def lin(p,x):return tuple(np.interp(x,*a) for a in [(p[:,0],p[:,j]) for j in range(1,p.shape[1])])
def bez(ps,t):
 A=arr(ps)
 while len(A)>1:A=A[:-1]*(1-t)+A[1:]*t
 return A[0]
def spline(ps,t):
 p=arr(ps);n=len(p);t=clamp(t)*(n-1);i=min(n-2,int(t));t-=i
 a,b,c,d=p[max(0,i-1)],p[i],p[i+1],p[min(n-1,i+2)]
 return (b*2+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)*.5
def mat(name,ink=False):
 m=D.materials.new(name);m.use_nodes=True;m.use_backface_culling=True
 N=m.node_tree.nodes;L=m.node_tree.links;N.clear()
 tx=N.new('ShaderNodeTexImage');tx.location=(-590,170);tx.image=atlas;tx.interpolation="Linear";N.active=tx
 em=N.new('ShaderNodeEmission');em.location=(-260,170);L.new(tx.outputs[0],em.inputs[0])
 o=N.new('ShaderNodeOutputMaterial');o.location=(230,95)
 tr=N.new('ShaderNodeBsdfTransparent');tr.location=(-260,0)
 geo=N.new('ShaderNodeNewGeometry');geo.location=(-550,0)
 mx=N.new('ShaderNodeMixShader');mx.location=(0,95)
 L.new(geo.outputs['Backfacing'],mx.inputs[0]);L.new(em.outputs[0],mx.inputs[1]);L.new(tr.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],o.inputs[0])
 m.diffuse_color=(.02,.01,.01,1) if ink else (.68,.43,.23,1)
 return m
atlas=D.images.load(os.path.abspath('pigments.png'));atlas.name="Clocksmith • painted silk";atlas.pack()
flat=mat("Gouache • unlit");ink=mat("Ink • reverse hull",True)
groups={}
def group(n):
 global B
 B=groups.setdefault(n,dict(p=[],w=[],f=[],uv=[],r=[],sh=[]))
def weight(w,P):
 w=w(P) if callable(w) else w
 if isinstance(w,str):return {w:1.}
 a=sorted([(val,key) for key,val in w.items() if val>1.e-5],reverse=True)[:4];total=sum(v for v,k in a)
 return {k:v/total for v,k in a}
def vert(P,w='Head',r=0):
 i=len(B['p']);B['p'].append(arr(P));B['w'].append(weight(w,P));B['r'].append(r);return i
def fc(I,c='skin',out=None,rev=False,shell=True):
 I=list(I)
 if len(set(I))<3:return
 u=[pig[c]]*len(I) if type(c)==str else list(c)
 if out is not None:
  P=B['p'];a,b,h=P[I[0]],P[I[1]],P[I[-1]]
  rev=np.dot(cross(b-a,h-a),out)<0
 if rev:I.reverse();u.reverse()
 B['f'].append(I);B['uv'].extend(u);B['sh'].append(shell)
def double(I,c):
 fc(I,c);fc(I,c,rev=True,shell=False)
def grid(G,c,w='Head',r=0,wrap=False,rev=False,cap=None,out=None):
 N=len(G);M=len(G[0])
 ids=[[vert(P,w(P,i,j) if callable(w) and getattr(w,'rows',False) else w,r(P,i,j) if callable(r) else r) for j,P in enumerate(row)] for i,row in enumerate(G)]
 k=M if wrap else M-1
 if out is not None:
  i=(N-1)//2;j=0 if wrap else k//2
  rev=cross(G[i][(j+1)%M]-G[i][j],G[i+1][j]-G[i][j])@out<0
 for i in range(N-1):
  for j in range(k):
   b=(j+1)%M
   I=[ids[i][j],ids[i][b],ids[i+1][b],ids[i+1][j]]
   if type(c)==str:col=c
   elif type(c)==list:col=c[i]
   else:col=c(i,j,[(i,j),(i,j+1),(i+1,j+1),(i+1,j)])
   fc(I,col,rev=rev)
 if cap:
  if cap[0]:fc(ids[0],cap[0],rev=not rev)
  if cap[1]:fc(ids[-1],cap[1],rev=rev)
 return ids
def uvgrid(key,n,m,u0=0,v0=0,us=1,vs=1):
 return lambda i,j,I:[uv(key,u0+b/m*us,v0+a/n*vs) for a,b in I]
def ribbon(P,Q,c,w='Head',out=-Y,r=0,two=False):
 G=[[arr(a),arr(b)] for a,b in zip(P,Q)]
 ids=grid(G,c,w,r,out=out)
 if two:
  grid(G,c,w,0,out=-out)
 return ids
def patch(P,c,w='Head',out=-Y,r=0):
 I=[vert(a,w,r) for a in P];fc(I,c,out=out);return I
def twig(P,R,c,w='Head',n=6,r=0,cap=True,guide=None,closed=False):
 P=arr(P);G=[];k=len(P)
 for i,a in enumerate(P):
  d=unit(P[(i+1)%k if closed else min(i+1,k-1)]-P[(i-1)%k if closed else max(i-1,0)])
  if i==0 and guide is None:guide=np.eye(3)[np.argmin(abs(d))]
  f=unit(cross(d,guide));guide=cross(f,d)
  h=R[i] if type(R) in (list,tuple,np.ndarray) else R
  G.append([a+(guide*cos(t)+f*sin(t))*h for t in np.arange(n)*2*pi/n])
 if closed:G.append(G[0])
 return grid(G,c,w,r,True,False,(c,c) if cap and type(c)==str and not closed else None)
def section(O,A,B,E,profiles,c,w='Head',n=16,r=.5,cap=None,power=1):
 # axis E, radial directions A and B
 O,A,B,E=map(arr,[O,A,B,E]);G=[]
 for d,x,y in profiles:G.append([O+E*d+A*(x*signpow(cos(t),power))+B*(y*signpow(sin(t),power)) for t in np.arange(n)*2*pi/n])
 return grid(G,c,w,r,True,cross(A,B)@E<0,cap)
def disk(O,A,B,key,w='Head',n=16,out=-Y,r=0):
 a=vert(O,w,r);I=[];U=[]
 for i in range(n):
  t=i*2*pi/n;I.append(vert(O+A*cos(t)+B*sin(t),w,r));U.append(uv(key,.5+.5*cos(t),.5+.5*sin(t)))
 for i in range(n):fc([a,I[i-1],I[i]],[uv(key,.5,.5),U[i-1],U[i]],out)
def finalize(arm,merge=False):
 if merge:
  allg=list(groups.items());groups.clear();group('Clocksmith')
  for name,g in allg:
   n=len(B['p']); B['f'] += [[i+n for i in f] for f in g['f']]
   for k in ['p','w','sh','r','uv']:B[k]+=g[k]
 total=0
 for name,b in groups.items():
  P=arr(b['p']);F=b['f'];W=b['w'];U=b['uv'];R=arr(b['r'])*(1.14 if name[:2] in ['01','03','04'] else 1.32);N=np.zeros_like(P)
  for k in set(len(f) for f in F):
   I=np.array([f for f,s in zip(F,b['sh']) if s and len(f)==k])
   if len(I)==0:continue
   ps=P[I];nor=cross(ps,np.roll(ps,-1,axis=1)).sum(1);nor/=np.maximum(1.e-8,np.linalg.norm(nor,axis=1,keepdims=True))
   for j in range(k):np.add.at(N,I[:,j],nor)
  N=N/np.maximum(1.e-6,np.linalg.norm(N,axis=1,keepdims=True))
  shellF=[f[::-1] for f,s in zip(F,b['sh']) if s and max(R[f])>0]
  T=sorted(set(j for f in shellF for j in f))
  if T:
   I={j:i+len(P) for i,j in enumerate(T)}
   P=np.concatenate([P,P[T]+N[T]*R[T,None]]);W=W+[W[i] for i in T];shellF=[[I[j] for j in f] for f in shellF]
  UV=np.array(U+[pig['ink']]*sum(map(len,shellF)),dtype='f')
  # handedness flips when converting from drawing space
  M=D.meshes.new(name)
  M.from_pydata([world(p) for p in P],[],F+shellF)
  M.uv_layers.new(name="Pigments").data.foreach_set("uv",UV.ravel())
  M.materials.append(flat);M.materials.append(ink)
  M.polygons.foreach_set('material_index',[0]*len(F)+[1]*len(shellF))
  M.polygons.foreach_set('use_smooth',[True]*len(M.polygons));M.flip_normals()
  ob=D.objects.new(name,M);sc.collection.objects.link(ob)
  vg={}
  for j,w in enumerate(W):
   for b,a in w.items():
    if b not in vg:vg[b]=ob.vertex_groups.new(name=b)
    vg[b].add([j],float(a),'REPLACE')
  if arm:
   ob.parent=arm;ob.modifiers.new('Deform','ARMATURE').object=arm
   assert set(vg)<=set(arm.data.bones.keys()),set(vg)-set(arm.data.bones.keys())
  M.update();
  if M.validate(verbose=True):print('FIXED DATA',name)
  M.calc_loop_triangles();total+=len(M.loop_triangles)
  print(name,len(M.loop_triangles))
 print('TOTAL',total)
bones={}
def bone(name,a,b,par=None,roll=None):
 bones[name]=(a,b,par,roll)
def skeleton():
 data=D.armatures.new('Clocksmith • skeleton');arm=D.objects.new('Clocksmith • rig',data);sc.collection.objects.link(arm);C.view_layer.objects.active=arm
 arm.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
 for n,(a,b,pa,roll) in bones.items():
  j=data.edit_bones.new(n);j.head=world(a);j.tail=world(b)
  if roll is not None:j.align_roll(Vector(direction(roll)))
  if pa:j.parent=data.edit_bones[pa]
 bpy.ops.object.mode_set(mode='OBJECT');data.display_type='OCTAHEDRAL';arm.show_in_front=False;arm.select_set(False)
 return arm

