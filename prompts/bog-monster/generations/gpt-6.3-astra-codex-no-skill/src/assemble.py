import bpy, sys, os, pickle, math, numpy as np
from mathutils import Vector,Quaternion,Matrix
from math import pi
from collections import defaultdict
D=os.path.dirname(os.path.abspath(__file__))
os.chdir(D)
args=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.fps=24
sc.unit_settings.system='METRIC'
B=.0045
def xyz(p):return Vector((float(p[0])*B,(float(p[1])-660)*B,(675-float(p[2]))*B))
def rgb(s):
 return tuple((c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4) for c in [int(s[i:i+2],16)/255 for i in (0,2,4)])+(1,)
def mat(n,s,rough=.5):
 m=bpy.data.materials.new(n); m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF')
 p.inputs['Base Color'].default_value=m.diffuse_color=rgb(s)
 p.inputs['Roughness'].default_value=rough
 return m
def links(obj):sc.collection.objects.link(obj);return obj
clrs=dict(body='776d53',arm='645c45',leg='645c45',finger='a68963',palm='957e5c',toe='93775a',foot='766348',tail='645943',claw='493e33',head='615842',jowl='7f704e',brow='554f3b',socket='231b12',eye='ffce69',pupil='150c06',white='fff1c7',teeth='ebcca0',lip='796447',mouth='4b2426',tongue='a4544c',horn='b1926e',scute='987c58',armor='775d44',scar='d4ad92',moss='6e692a',fungus='b96c31',stem='caa16b',ridge='736247',nose='281a10',scale='726046')
with open('work/sculpt.pkl','rb') as fp:bones,shapes=pickle.load(fp)
textured='paint' in args or 'final' in args
mats={}
if textured:
 exec(open('paint_nodes.py').read())
vs=[];fs=[];fmat=[];fuv=[];ws=[]
def grid(g):
 p=g['p'];m,n=p.shape[:2]
 name=g['name']
 pos=len(vs)
 vs.extend(xyz(pt) for pt in p.reshape(-1,3))
 ws.extend(w for row in g['w'] for w in row)
 key=g['mat']
 if not textured:
  if key not in mats:mats[key]=mat(key,clrs.get(key,'907760'))
  ma=mats[key]
 else:
  ma=select_mat(g)
 # face winding via derivative dot 
 du=np.roll(p,-1,axis=1)-np.roll(p,1,axis=1)
 dv=np.gradient(p,axis=0)
 flip=np.sum(np.cross(du,dv)*(p-p.mean(axis=1,keepdims=True)))>0
 def emit(f,tex):
  if flip:f=f[::-1];tex=tex[::-1]
  fs.append([pos+i for i in f]);fmat.append(ma)
  if textured:fuv.extend(tex)
 if textured:
  uvs=uvs_for(g)
 for j in range(m-1):
  for i in range(n):
   a=n*j+i;b=n*j+(i+1)%n
   tex=[uvs[j,i],uvs[j,i+1],uvs[j+1,i+1],uvs[j+1,i]] if textured else []
   emit([a,b,b+n,a+n],tex)
 for j in [0,m-1]:
  f=[j*n+i for i in range(n)]
  tex=[]
  if textured:
   center=(uvs[j,0]+uvs[j,-1])*.5
   center[1]+=(2.27 if j==0 else -2.27)/2048
   tex=[center+np.array((math.sin(2*pi*i/n),math.cos(2*pi*i/n)))*1.41/2048 for i in range(n)]
  if j==0:f=f[::-1];tex=tex[::-1]
  emit(f,tex)
for g in shapes:grid(g)
mesh=bpy.data.meshes.new('Bog • Hide')
mesh.from_pydata(vs,[],fs)
mesh.update()
mob=links(bpy.data.objects.new('Bog',mesh))
for m in mats.values():mesh.materials.append(m)
midx={m:i for i,m in enumerate(mats.values())}
mesh.polygons.foreach_set('material_index', np.array([midx[m] for m in fmat],dtype=np.int32))
mesh.polygons.foreach_set('use_smooth',np.ones(len(fs),dtype=bool))
if textured:
 layer=mesh.uv_layers.new(name='Paint')
 layer.uv.foreach_set('vector',np.array(fuv,dtype=np.float32).ravel())
mesh.update();mesh.calc_loop_triangles()
print('BOG:',len(mesh.vertices),len(mesh.loop_triangles),len(mesh.materials),flush=True)
if 'rig' in args or 'final' in args:exec(open('rig.py').read())
if 'final' in args:exec(open('export.py').read())
if 'qa' in args:exec(open('qa.py').read())
if 'test' in args:exec(open('contacts.py').read())
if 'render' in args:exec(open('render.py').read())
