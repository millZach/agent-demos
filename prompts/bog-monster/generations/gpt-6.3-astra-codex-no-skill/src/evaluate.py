import os,struct,json,io,collections
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from PIL import Image
f=open('final/bog.glb','rb')
magic,ver,length,sz,typ=struct.unpack('<4sIIII',f.read(20))
assert magic==b'glTF' and ver==2 and os.fstat(f.fileno()).st_size==length
g=json.loads(f.read(sz))
sz,typ=struct.unpack('<II',f.read(8))
buf=f.read(sz)
assert len(buf)==sz
def acc(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
 t={5120:'i1',5121:'u1',5122:'i2',5123:'u2',5125:'u4',5126:'f4'}[a['componentType']]
 d={'SCALAR':1,'VEC3':3,'VEC2':2,'VEC4':4,'MAT4':16}[a['type']]
 assert 'byteStride' not in v or v['byteStride']==np.dtype(t).itemsize*d
 data=np.frombuffer(buf,t,a['count']*d,offset=a.get('byteOffset',0)+v.get('byteOffset',0)).reshape(-1,d)
 assert np.isfinite(data).all()
 return data
for im in g['images']:
 assert 'uri' not in im
 v=g['bufferViews'][im['bufferView']]
 raw=buf[v['byteOffset']:v['byteOffset']+v['byteLength']]
 img=Image.open(io.BytesIO(raw));img.load()
 print(im['name'],img.size,img.mode,img.getextrema())
assert len(g['skins'])==len(g['meshes'])==1
assert len(g['images'])==3
assert {'Walk','Attack'}=={a['name'] for a in g['animations']}
skin=g['skins'][0]
joints=skin['joints'];ibm=acc(skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
print('joints',len(joints),'materials',len(g['materials']))
V=[];J=[];W=[];tris=0
for p in g['meshes'][0]['primitives']:
 a={k:acc(v) for k,v in p['attributes'].items()}
 P=a['POSITION'];V.append(P);J.append(a['JOINTS_0']);W.append(a['WEIGHTS_0'])
 t=acc(p['indices']).reshape(-1,3);tris+=len(t)
 assert t.max()<len(P) and t.min()>=0
 pa,pb,pc=P[t].transpose(1,0,2)
 area=np.linalg.norm(np.cross(pb-pa,pc-pa),axis=1)
 uv=a['TEXCOORD_0'];ua,ub,uc=uv[t].transpose(1,0,2)
 area2=np.abs(np.linalg.det(np.stack((ub-ua,uc-ua),-1)))
 print('primitive',p['material'],'tris',len(t),'vertices',len(P),'degenerate',sum(area<1e-10),'degenerate UV',sum(area2<1e-12))
 for k in ('NORMAL','TANGENT'):
  v=a[k][:,:3];print(k,'length',np.linalg.norm(v,axis=1).min(),np.linalg.norm(v,axis=1).max())
 assert np.all(np.logical_and(uv>=0,uv<=1))
 print('tangents',np.unique(a['TANGENT'][:,3],return_counts=True),'orthog',np.max(abs(np.sum(a['NORMAL']*a['TANGENT'][:,:3],axis=1))))
V=np.vstack(V);J=np.vstack(J);W=np.vstack(W)
print('total',tris,'vertices',len(V),'max influences',(W>0).sum(1).max(),'weight deviation',abs(W.sum(1)-1).max(),'size',np.ptp(V,axis=0))
assert np.allclose(W.sum(1),1) and np.all(W>=0) and J.max()<len(joints)
assert tris==47704
nodes=g['nodes']
def init():
 return [{k:node.get(k,default) for k,default in [('translation',[0,0,0]),('rotation',[0,0,0,1]),('scale',[1]*3)]} for node in nodes]
def matrices(state):
 globalT=np.empty((len(nodes),4,4))
 def visit(i,parent):
  d=state[i]
  l=np.eye(4);l[:3,:3]=Rotation.from_quat(d['rotation']).as_matrix()@np.diag(d['scale'])
  l[:3,3]=d['translation']
  globalT[i]=parent@l
  for q in nodes[i].get('children',[]):visit(q,globalT[i])
 for j in g['scenes'][g['scene']]['nodes']:visit(j,np.eye(4))
 return globalT
def run(state):
 m=matrices(state)[joints]@ibm
 p=np.zeros_like(V)
 for k in range(W.shape[1]):
  M=m[J[:,k]]
  p+=W[:,k,None]*(np.einsum('ijk,ik->ij',M[:,:3,:3],V)+M[:,:3,3])
 return p[:,[0,2,1]]*np.array([1,-1,1])
bind=run(init())
base=np.load('work/blendAttack.npy')[0]
error,index=cKDTree(base).query(bind)
print('rest pose max distance',error.max())
for action in g['animations']:
 name=action['name'];print(name)
 framePos=np.load('work/blend'+name+'.npy')
 state=init()
 channels=[]
 for ch in action['channels']:
  node=ch['target']['node'];k=ch['target']['path']
  s=action['samplers'][ch['sampler']]
  t=acc(s['input'])[:,0];values=acc(s['output'])
  assert np.all(np.diff(t)>0) and len(t)==len(values)
  assert t[0]==0 and round(t[-1]*24)==len(framePos)-1
  if k=='rotation':assert np.allclose(np.linalg.norm(values,axis=1),1,atol=1e-5)
  channels.append((node,k,t,values))
 pp=[];errs=[]
 for f in range(len(framePos)):
  for node,k,t,v in channels:
   if len(t)==len(framePos):state[node][k]=v[f]
   else:state[node][k]=np.array([np.interp(f/24,t,x) for x in v.T])
  p=run(state);pp.append(p)
  if name=="Attack" and f==0:
   err0,index=cKDTree(framePos[0]).query(p)
   print("match",err0.max(),len(np.unique(index)))
  errs.append(np.linalg.norm(p-framePos[f,index],axis=1))
 pp=np.array(pp);errs=np.array(errs)
 print('frames',len(pp),'error median/p99/max',np.percentile(errs,[50,99,100]),'max floor error',np.abs(pp[:,:,2].min(axis=1)).max(),'end mismatch',abs(pp[0]-pp[-1]).max())
 print('worst',np.unravel_index(errs.argmax(),errs.shape), 'verts',sum(errs.max(0)>1.e-4))
 assert np.allclose(pp[0],pp[-1],atol=1.e-5)
 assert np.abs(pp[:,:,2].min(axis=1)).max()<.0001
