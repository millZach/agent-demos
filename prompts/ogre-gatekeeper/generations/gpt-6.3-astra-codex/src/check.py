import struct,json,numpy as np,io
from PIL import Image
from pathlib import Path
blob=Path('final/ogre.glb').read_bytes()
magic,version,total,jslen,ft=struct.unpack_from('<IIIII',blob)
assert magic==0x46546c67 and version==2 and len(blob)==total
model=json.loads(blob[20:20+jslen])
buf=memoryview(blob)[28+jslen:]
def view(i):
 v=model['bufferViews'][i]
 assert 'byteStride' not in v
 s=v.get('byteOffset',0)
 return buf[s:s+v['byteLength']]
def data(i):
 a=model['accessors'][i]
 tp={5121:'<u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
 return np.frombuffer(view(a['bufferView']),dtype=tp,offset=a.get('byteOffset',0)).reshape(a['count'],-1)
p=model['meshes'][0]['primitives'][0];at={k:data(i) for k,i in p['attributes'].items()}
idx=data(p['indices']).ravel()
anim=model['animations'][0]
if __name__=='__main__':
 print('Mesh count',len(model['meshes']),'draws',len(model['meshes'][0]['primitives']),'triangles',len(idx)//3)
 print('nodes',len(model['nodes']),'skins',len(model['skins']),len(model['skins'][0]['joints']))
 print('attributes',[(k,v.shape) for k,v in at.items()])
 print('conditions',np.isfinite(at['POSITION']).all(),np.min(at['WEIGHTS_0']),np.max(abs(at['WEIGHTS_0'].sum(1)-1)),np.max(at['JOINTS_0']))
 print('bounds',at['POSITION'].min(0),at['POSITION'].max(0))
 print('animations',len(model['animations']),anim['name'],len(anim['channels']))
 times=[data(s['input']).ravel() for s in anim['samplers']]
 print('duration',min(t.min() for t in times),max(t.max() for t in times),'keys',max(map(len,times)))
 errors=[]
 for i,s in enumerate(anim['samplers']):
  v=data(s['output']);err=np.max(abs(v[0]-v[-1]))
  errors.append((err,i))
 print('loop mismatch',max(errors))
 for a in model['images']:
  im=Image.open(io.BytesIO(view(a['bufferView'])))
  print(a.get('name'),im.size,im.mode)
 print(model['materials'])
