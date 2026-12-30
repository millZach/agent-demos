from struct import unpack_from as u
import json,os,io
from PIL import Image
import numpy as np
b=open('final/kite.glb','rb').read()
assert u('<4sII',b,0)==(b'glTF',2,len(b))
n=u('<I',b,12)[0]; j=json.loads(b[20:20+n]);bf=b[n+28:]
def view(i):
 q=j['bufferViews'][i];s=q.get('byteOffset',0)
 return bf[s:s+q['byteLength']]
def arr(i):
 a=j['accessors'][i];v=view(a['bufferView'])
 nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
 dt={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]
 return np.frombuffer(v,dt,count=nc*a['count'],offset=a.get('byteOffset',0)).reshape(-1,nc)
assert all(np.isfinite(arr(i)).all() for i in range(len(j['accessors'])))
assert len(j['skins'])==len(j['images'])==1 and len(j['meshes'])==len(j['materials'])==2
tex=view(j['images'][0]['bufferView'])
im=Image.open(io.BytesIO(tex));im.load()
assert im.size==(2048,2048)
print('PNG',im.size,len(tex),'bytes, embedded, identical to atlas',tex==open('kite.png','rb').read())
s=j['skins'][0];print('joints',len(s['joints']),'inverse bind',arr(s['inverseBindMatrices']).shape)
assert all('KHR_materials_unlit' in m['extensions'] and not m.get('doubleSided',False) for m in j['materials'])
assert len([o for o in j['nodes'] if 'mesh'in o and o['skin']==0])==2
T=0
for m in j['meshes']:
 p,=m['primitives'];a={k:arr(v) for k,v in p['attributes'].items()}
 xyz=a['POSITION'].astype('d');indices=arr(p['indices']).reshape(-1,3);T+=len(indices)
 assert indices.max()<len(xyz) and a['JOINTS_0'].max()<len(s['joints'])
 assert np.allclose(a['WEIGHTS_0'].sum(axis=1),1.,atol=1e-6)
 assert (a['WEIGHTS_0']>=0).all() and 'WEIGHTS_1' not in a
 q,r,t=xyz[indices].transpose((1,0,2))
 area=np.linalg.norm(np.cross(r-q,t-q),axis=1)/2
 print(m['name'],len(xyz),'vertices',len(indices),'triangles','bounds',xyz.min(axis=0).round(4),xyz.max(axis=0).round(4),'degenerate',(area<1e-14).sum(), 'zero normals', (np.linalg.norm(a['NORMAL'],axis=1)<.5).sum())
print('triangles total',T)
assert sorted(a['name'] for a in j['animations'])==['Hands','Walk']
for a in j['animations']:
 name=a['name'];last={'Walk':24,'Hands':66}[name]
 playing=[];repeat=[];holds=[]
 for ch in a['channels']:
  sm=a['samplers'][ch['sampler']];x=arr(sm['input'])[:,0]*24;v=arr(sm['output']);node=j['nodes'][ch['target']['node']]['name']
  if ch['target']['path']=='rotation':assert np.allclose(np.linalg.norm(v,axis=1),1,atol=1e-5)
  assert abs(x[0])<1.e-5 and abs(x[-1]-last)<1e-5 and (np.diff(x)>0).all()
  if np.max(np.ptp(v,axis=0))<1.e-5:continue
  playing.append(node)
  assert sm.get('interpolation','LINEAR')=='LINEAR'
  if name=='Walk':
   repeat.append(np.max(np.abs(v[0]-v[-1])))
  else:
   assert node.startswith(('Pinky','Ring','Middle','Index','Thumb'))
   assert np.allclose(x,np.arange(67))
   for k in (0,18,36,54):holds.append(np.max(np.abs(v[k:k+13]-v[k])))
 if name=='Walk':
  print('Walk max channel error',max(repeat));assert max(repeat)<1.e-5
 else:
  print('Hands maximum hold error',max(holds));assert max(holds)<1.e-5
  for side in ['.L','.R']:assert len([x for x in playing if x.endswith(side)])==15
 print(name, last/24,'seconds',len(playing),'channels in motion')
print('verified',len(b),'bytes')
