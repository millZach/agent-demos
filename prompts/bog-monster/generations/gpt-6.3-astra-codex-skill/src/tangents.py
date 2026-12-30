# At a few closed poles MikkTSpace can return a zero vector. Recover those 
# frames from the largest UV derivative in each local triangle fan.
import numpy as np,json,struct,sys
from pathlib import Path
def polish(path):
 path=Path(path)
 raw=bytearray(path.read_bytes())
 size=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+size])
 offset=28+size
 def read(a,n):
  k=j['accessors'][a];v=j['bufferViews'][k['bufferView']]
  assert 'byteStride' not in v and 'sparse' not in k
  dt={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[k['componentType']]
  return np.frombuffer(raw,dt,k['count']*n,offset+v.get('byteOffset',0)+k.get('byteOffset',0)).reshape(-1,n)
 for mesh in j['meshes']:
  for p in mesh['primitives']:
   at=p['attributes']
   norm=read(at['NORMAL'],3).astype(float);tt=read(at['TANGENT'],4)
   tan=tt[:,:3].astype(float)
   pos=read(at['POSITION'],3).astype(float)
   uv=read(at['TEXCOORD_0'],2).astype(float)
   f=read(p['indices'],1).reshape(-1,3)
   assert (abs(tt[:,3])==1).all()
   tan-=norm*(tan*norm).sum(1)[:,None]
   fix=np.where(np.linalg.norm(tan,axis=1)<1e-6)[0]
   for i in fix:
    tri=f[(f==i).any(axis=1)]
    a,b,c=pos[tri].transpose(1,0,2)
    x,y,z=uv[tri].transpose(1,0,2)
    du,dv=(y-x).T;eu,ev=(z-x).T
    delta=du*ev-dv*eu
    g=(ev[:,None]*(b-a)-dv[:,None]*(c-a))/delta[:,None]
    g-=norm[i]*np.sum(g*norm[i],axis=1)[:,None]
    tan[i]=g[np.argmax(np.linalg.norm(g,axis=1))]
   tt[:,:3]=tan/np.linalg.norm(tan,axis=1)[:,None]
   assert np.isfinite(tt).all() and np.max(abs(np.sum(tt[:,:3]*norm,axis=1)))<1.e-5
   print('unit tangents restored at',len(fix),'UV poles',flush=True)
 temp=path.with_suffix('.repack')
 temp.write_bytes(raw);temp.replace(path)
if __name__=='__main__':
 for path in sys.argv[1:]:polish(path)
