"""Inspect the bytes shipped to the engine, without reading any Blender state."""
import sys,struct,json,io,hashlib
from PIL import Image
import numpy as np
from pathlib import Path
dest=Path(sys.argv[1] if len(sys.argv)>1 else 'final')
raw=(dest/'gecko.glb').read_bytes()
magic,version,total,jsize,tag=struct.unpack_from('<4sIII4s',raw,0)
assert magic==b'glTF' and version==2 and total==len(raw) and tag==b'JSON'
doc=json.loads(raw[20:20+jsize])
size,btag=struct.unpack_from('<I4s',raw,20+jsize)
blob=raw[28+jsize:]
assert size==len(blob) and btag==b'BIN\0' and len(doc['buffers'])==1
print('GLB',total,'bytes',doc['asset'])
def view(i):
 v=doc['bufferViews'][i]
 start=v.get('byteOffset',0)
 return blob[start:start+v['byteLength']]
def get(idx):
 a=doc['accessors'][idx]
 dtype=np.dtype({5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']])
 dim={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
 buf=view(a['bufferView']);v=doc['bufferViews'][a['bufferView']]
 stride=v.get('byteStride',dtype.itemsize*dim)
 arr=np.ndarray((a['count'],dim),dtype,buf,offset=a.get('byteOffset',0),strides=(stride,dtype.itemsize))
 if a.get('normalized'):arr=arr/np.iinfo(dtype).max
 assert np.all(np.isfinite(arr))
 return arr
for k in ['meshes','skins','animations','materials','images']:
 print(k,len(doc[k]),[x.get('name','') for x in doc[k]])
assert len(doc['meshes'])==len(doc['skins'])==len(doc['animations'])==len(doc['materials'])==1
assert len(doc['meshes'][0]['primitives'])==1
assert 'cameras' not in doc and 'KHR_lights_punctual' not in doc.get('extensionsUsed',[])
assert len(doc['images'])==3
for im in doc['images']:
 assert 'uri' not in im and 'bufferView' in im
 I=Image.open(io.BytesIO(view(im['bufferView'])))
 print('texture',im['name'],I.size,I.mode)
 assert I.size==(2048,2048)
 I.verify()
mat=doc['materials'][0]
print('material',mat)
pbr=mat['pbrMetallicRoughness']
assert pbr['metallicRoughnessTexture']['index']==mat['occlusionTexture']['index']
assert 'baseColorTexture' in pbr and 'normalTexture' in mat
skin=doc['skins'][0];bones=[doc['nodes'][j]['name'] for j in skin['joints']]
print(len(bones),'bones',bones)
assert get(skin['inverseBindMatrices']).shape==(len(bones),16)
prim=doc['meshes'][0]['primitives'][0]
attrs={k:get(v) for k,v in prim['attributes'].items()}
indices=get(prim['indices']).reshape(-1,3)
P=attrs['POSITION'];uv=attrs['TEXCOORD_0']
print('Vertices',len(P),'triangles',len(indices),'extents',P.min(0),P.max(0),'size',np.ptp(P,axis=0))
print('attributes',list(attrs))
assert indices.max()<len(P) and len(np.unique(indices))==len(P)
assert (uv>=0.).all() and (uv<=1.).all()
tri=P[indices]
area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=-1)*.5
print('smallest triangle',area.min())
assert np.all(area>1.e-12)
assert np.max(abs(np.linalg.norm(attrs['NORMAL'],axis=-1)-1))<.0002
assert np.max(abs(np.linalg.norm(attrs['TANGENT'][:,:3],axis=-1)-1))<.0002
joints=attrs['JOINTS_0'];weights=attrs['WEIGHTS_0']
print('min / max weight count',min((weights>0).sum(1)),max((weights>0).sum(1)),'sum err',np.max(abs(weights.sum(1)-1)))
assert np.all(joints<len(bones)) and np.min(weights)>=0 and 'WEIGHTS_1' not in attrs
assert np.max(abs(weights.sum(1)-1))<.0001
ani=doc['animations'][0]
assert ani['name']=='Walk'
animated=set();dur=0
for chan in ani['channels']:
 sam=ani['samplers'][chan['sampler']]
 t=get(sam['input']).flatten();out=get(sam['output'])
 assert abs(t[0])<.000001 and np.all(np.diff(t)>0) and len(t)==len(out)
 dur=max(dur,t[-1])
 path=chan['target']['path'];name=doc['nodes'][chan['target']['node']]['name']
 if np.ptp(out,axis=0).max()>.001:animated.add(name)
 if path=='rotation':assert abs(np.dot(out[0],out[-1]))>.999999
 else:assert np.allclose(out[0],out[-1],atol=1.e-6)
 if name=='Root':assert np.ptp(out,axis=0).max()<1.e-5
print('CLIP',dur,'seconds',len(ani['channels']),'channels',len(animated),'joint motions')
assert abs(dur-32/30)<.00001 and set(['Fore.L','Hind.R','Tail.08','Head','Pelvis','Jaw','Leaf']).issubset(animated)
print('PASS',hashlib.sha256(raw).hexdigest()[:20])
