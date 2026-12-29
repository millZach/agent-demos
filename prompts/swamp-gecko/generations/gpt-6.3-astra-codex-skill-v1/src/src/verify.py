import json,struct,numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from PIL import Image
from io import BytesIO
data=open('final/gecko.glb','rb').read()
magic,v,length,js,jt=struct.unpack_from('<4sII I4s',data)
assert (magic,v,length,jt)==(b'glTF',2,len(data),b'JSON')
doc=json.loads(data[20:20+js]);size,typ=struct.unpack_from('<I4s',data,20+js)
buf=data[28+js:];assert typ==b'BIN\x00' and len(buf)==size
def view(i):
 a=doc['bufferViews'][i];off=a.get('byteOffset',0)
 assert off+a['byteLength']<=size and a.get('buffer',0)==0
 return buf[off:off+a['byteLength']]
def acc(i):
 a=doc['accessors'][i]
 cols={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
 types={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}
 tp=types[a['componentType']]
 if 'bufferView' in a:r=np.frombuffer(view(a['bufferView']),tp,cols*a['count'],a.get('byteOffset',0)).reshape(-1,cols)
 else:
  r=np.zeros((a['count'],cols),tp);s=a['sparse'];j=s['indices']
  ids=np.frombuffer(view(j['bufferView']),types[j['componentType']],s['count'])
  assert np.all(ids[1:]>ids[:-1])
  r[ids]=np.frombuffer(view(s['values']['bufferView']),tp,s['count']*cols).reshape(-1,cols)
 assert np.isfinite(r).all()
 return r
for i in range(len(doc['accessors'])):acc(i)
assert len(doc['meshes'])==len(doc['meshes'][0]['primitives'])==len(doc['skins'])==len(doc['materials'])==len(doc['animations'])==1
assert not any('uri' in o for o in doc['images']+doc['buffers'])
for im in doc['images']:
 image=Image.open(BytesIO(view(im['bufferView'])));print(im['name'],image.size);image.verify()
assert doc['meshes'][0]['weights']==[0,0]
prim=doc['meshes'][0]['primitives'][0]
att={k:acc(i) for k,i in prim['attributes'].items()}
p=att['POSITION']
ids=acc(prim['indices']).reshape(-1,3)
assert ids.max()<len(p) and len(ids)==14176
A,B,C=p[ids].transpose(1,0,2)
area=np.linalg.norm(np.cross(A-B,C-B),axis=1)/2
print('triangles',len(ids),'vertices',len(p),'min area',area.min(),'zero',sum(area==0))
for key in ['TANGENT','NORMAL']:
 mag=np.linalg.norm(att[key][:,:3],axis=1)
 print(key,mag.min(),mag.max())
 assert np.max(abs(mag-1))<.0001
weights=att['WEIGHTS_0']
joints=att['JOINTS_0']
skin=doc['skins'][0]
bind=acc(skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
assert np.max(abs(weights.sum(1)-1))<.00001 and weights.min()>=0 and joints.max()<len(skin['joints'])
print('bones',len(skin['joints']),'influences per vertex',np.bincount((weights>0).sum(axis=1)))
A=doc['animations'][0];print('Action',A['name'])
sample={}
for c in A['channels']:
 s=A['samplers'][c['sampler']]
 t=acc(s['input'])[:,0]
 assert np.all(np.diff(t)>0) and abs(t[0])<1e-5 and abs(t[-1]-32/30)<1e-5
 y=acc(s['output']);assert np.max(abs(y[0]-y[-1]))<1e-5
 assert len(t) in [2,33]
 if len(t)==2:assert np.max(abs(y[0]-y[1]))<1e-5
 sample[c['target']['node'],c['target']['path']]=y
def frame(k):
 glob={}
 def tr(i,M):
  node=doc['nodes'][i]
  def value(key,default):
   m=sample.get((i,key))
   return node.get(key,default) if m is None or k<0 else m[min(k,len(m)-1)]
  mat=np.eye(4);mat[:3,3]=value('translation',[0]*3)
  mat[:3,:3]=Rotation.from_quat(value('rotation',[0,0,0,1])).as_matrix()@np.diag(value('scale',[1]*3))
  glob[i]=M@mat
  for j in node.get('children',[]):tr(j,glob[i])
 for root in doc['scenes'][0]['nodes']:tr(root,np.eye(4))
 bones=np.array([glob[i] for i in skin['joints']])@bind
 return np.einsum('ijk,ik->ij',np.sum(bones[joints]*weights[:,:,None,None],axis=1)[:,:3,:],np.c_[p,np.ones(len(p))])
print('bind error',np.max(abs(p-frame(-1))))
q=np.array([frame(i) for i in range(33)])
assert np.array_equal(q[0],q[-1])
print('Walk duration',t[-1],'s. Identical endpoints.')
def compare(a,b):
 dur=[]
 for x,y in zip(a,b):
  dist=np.max(cKDTree(x).query(y)[0]);dur.append(dist)
 print('worst gap in mm',max(dur)*1000);assert max(dur)<1e-5
b=np.load('build/blendcheck.npy');g=np.load('build/glbcheck.npy')
print('Blend vs glTF skinning')
compare(b,q[:,:, [0,2,1]]*[1,-1,1])
print('Blend vs Blender import')
compare(g,b);compare(b,g)
for d in [-1,1]:
 for h in [0,1]:
  feet=(p[:,1]<.006)&(p[:,0]*d>.10)&(p[:,2]*(1-2*h)>0)
  errors=[]
  for i in range(32):
   phase=(i/32+(.5 if d<0 else 0)+(.433 if h else 0))%1.
   if phase<.60-1/32:
    errors.append(np.max(np.linalg.norm(q[i+1,feet]-q[i,feet]+[0,0,.916*.2/32],axis=1)))
  print('foot',d,h,feet.sum(),'stance samples',len(errors),'max error mm',max(errors)*1e3)
print('All checks passed')
