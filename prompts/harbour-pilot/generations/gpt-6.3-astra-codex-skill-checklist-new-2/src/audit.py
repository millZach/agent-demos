import json,struct,numpy as np,zlib
from pathlib import Path
f=Path('final/pilot.glb').read_bytes()
n=struct.unpack_from('<I',f,12)[0]
gl=json.loads(f[20:20+n]);buf=memoryview(f)[28+n:]
def get(i):
 a=gl['accessors'][i]
 if 'sparse' in a:
  s=a['sparse']
  def read(view,dtype):
   v=gl['bufferViews'][view['bufferView']];offset=v.get('byteOffset',0)+view.get('byteOffset',0)
   return np.frombuffer(buf[offset:offset+v['byteLength']],dtype=dtype)
  idx=read(s['indices'],{5123:'H',5121:'B',5125:'I'}[s['indices']['componentType']])
  assert len(idx)==s['count'] and (idx[1:]>idx[:-1]).all() and idx[-1]<a['count']
  data=np.zeros((a['count'],3),'f')
  data[idx]=read(s['values'],'f').reshape(-1,3)
  return data
 v=gl['bufferViews'][a['bufferView']]
 data=np.frombuffer(buf[v.get('byteOffset',0)+a.get('byteOffset',0):][:v['byteLength']],dtype={5126:'f',5123:'H',5121:'B',5125:'I'}[a['componentType']])
 return data.reshape(a['count'],-1)
print('Images',gl['images']);print('Material',gl['materials'])
print('Skin',[(len(s['joints']),s.get('name','')) for s in gl['skins']])
print('Nodes',len(gl['nodes']))
ntri=0;nv=0
for m in gl['meshes']:
 print(m['name'],len(m['primitives']),m.get('extras'))
 for part in m['primitives']:
  a={k:get(i) for k,i in part['attributes'].items()}
  print([(k,d.shape) for k,d in a.items()])
  print('bad floats',sum((~np.isfinite(z)).sum() for z in a.values()),'norm len',np.linalg.norm(a['NORMAL'],axis=1).min(),'weight range',a['WEIGHTS_0'].sum(1).min(),a['WEIGHTS_0'].sum(1).max())
  if 'TANGENT' in a:print('tangent min len',np.linalg.norm(a['TANGENT'][:,:3],axis=1).min())
  tri=get(part['indices']).reshape(-1,3)
  p=a['POSITION'];tris=p[tri]
  print('degenerate',np.sum(np.linalg.norm(np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]),axis=1)<1e-12),'bounds',p.min(0),p.max(0))
  ntri+=len(tri);nv+=len(p)
print('TOTAL',ntri,nv)
for anim in gl['animations']:
 worst=0
 for sm in anim['samplers']:
  d=get(sm['output']);worst=max(worst,np.max(abs(d[0]-d[-1])))
 print('Action',anim['name'],len(anim['channels']),'channels, duration',max(get(s['input']).max() for s in anim['samplers']),'worst loop error',worst)

