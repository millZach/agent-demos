from audit import *
from collections import Counter
import io,hashlib
from PIL import Image
assert len(g['meshes'])==len(g['materials'])==len(g['skins'])==1
assert len(g['meshes'][0]['primitives'])==1
assert len(g['animations'])==2 and {a['name'] for a in g['animations']}=={'Walk','Attack'}
assert 'uri' not in g['buffers'][0] and len(g['buffers'])==1
for im in g['images']:
 v=g['bufferViews'][im['bufferView']];q=buf[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']];img=Image.open(io.BytesIO(q))
 print(im['name'],img.size,img.mode)
 img.verify()
assert len(g['images'])==4
print('Weight bounds',W.min(),W.max(),'max delta',np.max(np.abs(np.sum(W,axis=1)-1)))
ix=arr(p['indices']).reshape(-1,3);q=pos[ix]
area=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)*.5
print('T faces',len(q),'degenerate',sum(area==0),'min',area.min())
print('unit error',np.max(np.abs(np.linalg.norm(attrs['NORMAL'],axis=1)-1)),np.max(np.abs(np.linalg.norm(attrs['TANGENT'][:,:3],axis=1)-1)))
print('minmax extent',pos.min(0),pos.max(0))
for a in g['animations']:
 freq=Counter()
 for s in a['samplers']:
  data=arr(s['output']);t=arr(s['input']).ravel()
  assert (np.diff(t)>0).all()
  assert s.get('interpolation','LINEAR')=='LINEAR' or np.max(abs(data-data[0]))<.001
  freq[(s.get('interpolation','LINEAR'),len(t))]+=1
 print(a['name'],freq)
 m,b=sample(a)
 assert np.max(np.abs(m[-1]-m[0]))<.0001
 if a['name']=='Walk':
  for lr in 'LR':
   f=b[:,ids.index('Foot.'+lr),:3,3]
   changes=np.diff(f,axis=0)
   steps=np.all(np.abs(changes-[0,0,-.0297])<1e-5,axis=-1)
   print('plant',lr,steps.sum(),np.flatnonzero(steps))
   assert steps.sum()==23
