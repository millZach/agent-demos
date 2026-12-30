import struct, json,sys,numpy as np
buf=open(sys.argv[1] if len(sys.argv)>1 else 'final/lamp.glb','rb').read()
n=struct.unpack_from('<I',buf,12)[0]
g=json.loads(buf[20:20+n]);binary=memoryview(buf)[28+n:]
def acc(i):
 a=g['accessors'][i];kinds={5121:'u1',5123:'u2',5125:'u4',5126:'f4'};dtype=kinds[a['componentType']]
 w=dict(SCALAR=1,VEC4=4,VEC3=3,VEC2=2,MAT4=16)[a['type']]
 def array(d,dt,n,width):
  if 'bufferView' not in d:return np.zeros((n,width),dtype=dt)
  b=g['bufferViews'][d['bufferView']]
  return np.frombuffer(binary,dtype=dt,count=n*width,offset=b.get('byteOffset',0)+d.get('byteOffset',0)).reshape(n,width)
 q=array(a,dtype,a['count'],w)
 if 'sparse' in a:
  d=a['sparse'];idx=array(d['indices'],kinds[d['indices']['componentType']],d['count'],1).ravel()
  assert len(idx)==len(np.unique(idx)) and idx.max()<len(q)
  q=q.copy();q[idx]=array(d['values'],dtype,d['count'],w)
 return q
if __name__=='__main__':
 print('size',len(buf));print(g.keys());print('images',g.get('images'));print('materials',g.get('materials'))
 print('skins',[(s['name'],len(s['joints'])) for s in g['skins']]);print('animations')
 for a in g['animations']:
  print(a['name'],len(a['channels']),min(acc(t['input']).min() for t in a['samplers']),max(acc(t['input']).max() for t in a['samplers']),max(len(acc(t['input'])) for t in a['samplers']))
 print('meshes')
 total=0
 for m in g['meshes']:
  print(m['name'],m.get('extras',''))
  for p in m['primitives']:
   attrs=p['attributes'];xyz=acc(attrs['POSITION']);tri=acc(p['indices']).reshape(-1,3);total+=len(tri)
   X,Y,Z=xyz[tri].transpose(1,0,2)
   print(p['material'],len(xyz),'vertices',len(tri),'triangles',len(np.where(np.linalg.norm(np.cross(Y-X,Z-X),axis=1)<1.e-12)[0]),'degenerate',attrs.keys(),np.max(abs(acc(attrs['WEIGHTS_0']).sum(axis=-1)-1)))
 print(total)

