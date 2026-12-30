import json,sys,struct,numpy as np
fname=sys.argv[1]
with open(fname,'rb') as f:
 head=f.read(12);f.seek(0,2);total=f.tell();f.seek(12)
 assert struct.unpack('<4sII',head)==(b'glTF',2,total)
 n,kind=struct.unpack('<II',f.read(8));g=json.loads(f.read(n));nb,k=struct.unpack('<II',f.read(8));binary=f.read()
 assert len(binary)==nb and kind==0x4e4f534a and k==0x004e4942
def access(idx):
 a=g['accessors'][idx]
 v=g['bufferViews'][a['bufferView']]
 off=a.get('byteOffset',0)+v.get('byteOffset',0)
 d=np.dtype({5126:'f4',5121:'u1',5123:'u2',5125:'u4'}[a['componentType']])
 dim={'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16,'SCALAR':1}[a['type']]
 data=np.ndarray((a['count'],dim),d,buffer=binary,offset=off,strides=(v.get('byteStride',d.itemsize*dim),d.itemsize))
 assert np.isfinite(data).all()
 if a.get('normalized'):data=data/np.iinfo(d).max
 return data
assert all('uri' not in im for im in g['images'])
v=g['bufferViews'][g['images'][0]['bufferView']];p=v['byteOffset'];print('texture',struct.unpack('>II',binary[p+16:p+24]))
assert len(g['skins'])==1
joints=g['skins'][0]['joints']
assert len(set(joints))==len(joints)==64
assert np.isfinite(access(g['skins'][0]['inverseBindMatrices'])).all()
tris=0;verts=0
for m in g['meshes']:
 for pr in m['primitives']:
  attrs={k:access(v) for k,v in pr['attributes'].items()}
  indices=access(pr['indices']).ravel()
  weights=attrs['WEIGHTS_0']
  assert 'WEIGHTS_1' not in attrs and np.max(abs(weights.sum(1)-1))<1.e-5
  assert attrs['JOINTS_0'].max()<len(joints)
  assert indices.max()<len(weights) and len(indices)%3==0
  tris+=len(indices)//3;verts+=len(weights)
  print(m['name'],g['materials'][pr['material']]['name'],len(indices)//3,'tris',max((weights>0).sum(1)),'influences')
  mtri=attrs['POSITION'][indices].reshape(-1,3,3)
  areas=np.linalg.norm(np.cross(mtri[:,1]-mtri[:,0],mtri[:,2]-mtri[:,0]),axis=1)
  print('degenerate triangles',len(np.where(areas<1.e-13)[0]),'normals min',np.min(np.linalg.norm(attrs['NORMAL'],axis=1)))
assert {a['name'] for a in g['animations']}=={'Walk','Hands'}
for a in g['animations']:
 moving=[]
 for ch in a['channels']:
  s=a['samplers'][ch['sampler']]
  t=access(s['input']).ravel();q=access(s['output']);tar=ch['target'];node=g['nodes'][tar['node']]['name']
  assert (np.diff(t)>0).all()
  if np.max(np.ptp(q,axis=0))<1e-6:continue
  moving.append(node)
  if tar['path']=='rotation':assert np.max(abs(np.linalg.norm(q,axis=1)-1))<1e-5
  assert abs(t[0])<1e-6 and abs(t[-1]-(1 if a['name']=='Walk' else 3))<1e-6
  if a['name']=='Walk':assert np.max(abs(q[0]-q[-1]))<1.e-5
  else:
   for start in [0,20,40,60]:
    h=q[(t*24>=start-.01)&(t*24<=start+12.01)]
    assert np.max(np.ptp(h,axis=0))<1.e-5
 print(a['name'],len(set(moving)),'animated joints')
 if a['name']=='Hands':assert len(set(moving))==30
print('PASS',tris,'triangles',verts,'vertices',total,'bytes')
