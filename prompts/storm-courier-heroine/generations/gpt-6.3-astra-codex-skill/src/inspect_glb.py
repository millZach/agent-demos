import struct,json,numpy as np,sys
raw=open(sys.argv[1],'rb').read()
tag,ver,flen,jlen,kind=struct.unpack_from('<4s4I',raw)
assert tag==b'glTF' and ver==2 and len(raw)==flen
j=json.loads(raw[20:20+jlen]);b=memoryview(raw)[28+jlen:]
def arr(id):
 a=j['accessors'][id];v=j['bufferViews'][a['bufferView']]
 dt=np.dtype({5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']])
 ct={'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16,'SCALAR':1}[a['type']]
 return np.ndarray((a['count'],ct),dt,buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',dt.itemsize*ct),dt.itemsize))
print('images',j.get('images'))
print('materials',j.get('materials'))
print('skins',[(s.get('name'),len(s['joints'])) for s in j.get('skins',[])])
for s in j.get('skins',[]):print([j['nodes'][i]['name'] for i in s['joints']])
tri=0
for m in j['meshes']:
 for p in m['primitives']:
  a=p['attributes'];xyz=arr(a['POSITION']);w=arr(a['WEIGHTS_0']);joints=arr(a['JOINTS_0']);ind=arr(p['indices']).reshape(-1,3)
  tri+=len(ind);assert np.isfinite(xyz).all() and ind.max()<len(xyz)
  print(m['name'],'vertices',len(xyz),'triangles',len(ind),'bounds',xyz.min(0),xyz.max(0),'weight error',abs(w.sum(1)-1).max(),'max influences',(w>1e-6).sum(1).max())
  assert abs(w.sum(1)-1).max()<2e-5
  p0,p1,p2=xyz[ind].transpose(1,0,2)
  area=np.linalg.norm(np.cross(p1-p0,p2-p0),axis=1)
  print('Zero area',np.sum(area<1e-13),'min',area.min())
print('Total',tri)
for a in j['animations']:
 samples=a['samplers']
 print(a['name'],len(samples),'duration',max(arr(s['input'])[-1,0] for s in samples),'frames',max(len(arr(s['input'])) for s in samples))
 for c in a['channels']:
  s=samples[c['sampler']];x=arr(s['output'])
  assert np.isfinite(x).all()
  delta=abs(x[-1]-x[0]).max()
  if delta>1e-5: print('Loop error',j['nodes'][c['target']['node']].get('name'),c['target']['path'],delta)
