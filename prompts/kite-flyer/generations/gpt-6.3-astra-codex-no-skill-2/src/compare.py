from glcheck import *
import os
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
import numpy as np
from PIL import Image
from io import BytesIO
def raw(k):
 b=g['bufferViews'][k];start=b.get('byteOffset',0)
 return buf[start:start+b['byteLength']]
def arr(i):
 a=acce[i];dt={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
 w={'VEC3':3,'VEC4':4,'SCALAR':1,'VEC2':2,'MAT4':16}[a['type']]
 v=np.frombuffer(raw(a['bufferView']),dt,count=w*a['count'],offset=a.get('byteOffset',0)).reshape(-1,w)
 assert np.isfinite(v).all()
 return v
image=np.array(Image.open(BytesIO(raw(g['images'][0]['bufferView']))))
assert np.array_equal(image[:,:,:3],np.asarray(Image.open('atlas.png'))[:,:,:3])
primitive=g['meshes'][0]['primitives'][0]
attrs={k:arr(v) for k,v in primitive['attributes'].items()}
pts=attrs['POSITION'];tris=arr(primitive['indices']).reshape(-1,3)
wt=attrs['WEIGHTS_0'];js=attrs['JOINTS_0']
skin=g['skins'][0]
assert js.max()<len(skin['joints'])
assert tris.max()<len(pts)
assert np.allclose(wt.sum(1),1,atol=1e-5)
assert np.allclose(np.linalg.norm(attrs['NORMAL'],axis=1),1,atol=1e-5)
print(attrs['TEXCOORD_0'].min(0),attrs['TEXCOORD_0'].max(0));assert attrs['TEXCOORD_0'].min()>=0 and attrs['TEXCOORD_0'].max()<=1
print('weight bounds',wt.min(),wt.max(),'max influences',max((wt>0).sum(1)))
ibm=arr(skin['inverseBindMatrices']).reshape(-1,4,4).transpose((0,2,1))
nodes=g['nodes']
parents={k:i for i,n in enumerate(nodes) for k in n.get('children',[])}
base=np.load('review/base.npy')
d,link=cKDTree(base).query(pts)
print('rest errors m',max(d),'unique vertices mapped',len(set(link)),len(base))
def skinning(overrides):
 matrices={}
 def solve(i):
  if i in matrices:return matrices[i]
  n=nodes[i]
  def get(k,default):return overrides.get((i,k),n.get(k,default))
  m=np.eye(4)
  m[:3,:3]=Rotation.from_quat(get('rotation',[0,0,0,1])).as_matrix()*np.asarray(get('scale',[1,1,1]))
  m[:3,3]=get('translation',[0,0,0])
  if i in parents:m=solve(parents[i])@m
  matrices[i]=m
  return m
 trans=np.array([solve(i) for i in skin['joints']])@ibm
 mat=np.einsum('vw,vwkl->vkl',wt,trans[js])
 return np.einsum('vij,vj->vi',mat[:,:3,:3],pts)+mat[:,:3,3]
print('rest skin diff',abs(pts-skinning({})).max())
def gltf_frame(animation,t):
 over={}
 for ch in animation['channels']:
  s=animation['samplers'][ch['sampler']]
  times=arr(s['input']).ravel()
  assert all(np.diff(times)>0)
  assert s.get('interpolation','LINEAR') in ('LINEAR','STEP')
  values=arr(s['output'])
  i=np.searchsorted(times,t)
  if s.get('interpolation')=='STEP':r=values[max(0,np.searchsorted(times,t+1.e-6)-1)]
  elif i>=len(times):r=values[-1]
  elif i==0:r=values[0]
  else:
   a=(t-times[i-1])/(times[i]-times[i-1])
   x,y=values[i-1],values[i]
   if len(y)==4 and x@y<0:y=-y
   r=x+(y-x)*a
  over[(ch['target']['node'],ch['target']['path'])]=r
 return skinning(over)
for a in g['animations']:
 name=a['name'];source=np.load('review/'+name+'.npy',mmap_mode='r')
 N=len(source)
 maxdiff=[];errimp=[];allposes=[]
 assert N=={'Hands':73,'Walk':25}[name]
 for k in range(N):
  model=gltf_frame(a,k/24)
  allposes.append(model)
  diff=np.linalg.norm(source[k,link]-model,axis=1);maxdiff.append(diff.max())
  fn='review/reimport'+name+str(k)+'.npy'
  if os.path.exists(fn):
   other=np.load(fn);errimp.append(cKDTree(other).query(model)[0].max())
 print(name,'max GLB vs saved Blend (m)',max(maxdiff),'peak frame',np.argmax(maxdiff)+1,'max GLB vs reimport (m)',max(errimp))
 if name=='Walk':
  print('closure (m)',abs(allposes[0]-allposes[-1]).max())
 else:
  for start in [0,20,40,60]:
   print('hold',start+1,start+13,'max (m)',np.max(abs(np.asarray(allposes[start:start+13])-allposes[start])))
 assert max(maxdiff)<.00005 and max(errimp)<.00005
