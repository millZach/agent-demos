import numpy as np,json,struct
from pathlib import Path
data=Path('final/clock.glb').read_bytes()
magic,ver,nb,ln,typ=struct.unpack_from('<4sIII4s',data)
assert magic==b'glTF' and ver==2 and nb==len(data) and typ==b'JSON'
g=json.loads(data[20:20+ln])
binlen,typ=struct.unpack_from('<I4s',data,20+ln)
assert len(data)==28+ln+binlen and typ==b'BIN\x00'
buf=memoryview(data)[28+ln:]
def get(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
 dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5120:'i1',5122:'<i2'}[a['componentType']])
 cols={'VEC2':2,'VEC3':3,'VEC4':4,'SCALAR':1,'MAT4':16}[a['type']]
 off=a.get('byteOffset',0)+v.get('byteOffset',0)
 arr=np.ndarray((a['count'],cols),dtype=dt,buffer=buf,offset=off,strides=(v.get('byteStride',cols*dt.itemsize),dt.itemsize))
 assert np.isfinite(arr).all()
 if a.get('normalized'):return arr.astype(float)/np.iinfo(dt).max
 return arr
print(len(data),'bytes',g['asset'],len(g['meshes']),'mesh',len(g['nodes']),'nodes',len(g['skins']),'skins',len(g['skins'][0]['joints']),'joints')
for ac in range(len(g['accessors'])):get(ac)
print(g.get('images'),g.get('extensionsUsed'))
for m in g['materials']:print('MAT',m['name'],m.get('pbrMetallicRoughness'))
tris=0;points=0
for m in g['meshes']:
 for pr in m['primitives']:
  att=pr['attributes'];p=get(att['POSITION']);tr=get(pr['indices']).reshape((-1,3));tris+=len(tr);points+=len(p)
  print('draw',len(p),len(tr),att)
  assert tr.max()<len(p)
  w=get(att['WEIGHTS_0']);j=get(att['JOINTS_0']);uv=get(att['TEXCOORD_0']);n=get(att['NORMAL'])
  print('weights', np.min(w.sum(1)),np.max(w.sum(1)),'uv',np.min(uv),np.max(uv),'normal',np.min(np.linalg.norm(n,axis=1)),np.max(np.linalg.norm(n,axis=1)))
  assert np.allclose(w.sum(1),1,atol=1.e-5) and j.max()<len(g['skins'][0]['joints'])
  assert 'WEIGHTS_1' not in att
  a,b,c=p[tr].transpose(1,0,2);print('zero',np.count_nonzero(np.linalg.norm(np.cross(b-a,c-a),axis=1)<1.e-12))
print('TOTAL',tris,points)
for ani in g['animations']:
 times=[get(x['input']).ravel() for x in ani['samplers']]
 print(ani['name'],len(ani['channels']),'channels',set((min(v),max(v),len(v)) for v in times))
 print('target count',len({x['target']['node'] for x in ani['channels']}))
 assert all((np.diff(v)>0).all() for v in times)
