# GLB audit independent of Blender's action evaluation
import json,struct,numpy as np,os,sys
path='final/woman.glb'
b=open(path,'rb').read()
magic,ver,size,J,tag=struct.unpack_from('<4sIII4s',b)
assert magic==b'glTF' and ver==2 and size==len(b) and tag==b'JSON'
g=json.loads(b[20:20+J])
L,T=struct.unpack_from('<I4s',b,20+J)
assert T==b'BIN\0'
base=28+J
print('Binary',len(b),'bytes')
def get(a):
 A=g['accessors'][a];B=g['bufferViews'][A['bufferView']]
 dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[A['componentType']])
 n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[A['type']]
 return np.ndarray((A['count'],n),dt,b,offset=base+A.get('byteOffset',0)+B.get('byteOffset',0),strides=(B.get('byteStride',n*dt.itemsize),dt.itemsize))
for k in range(len(g['accessors'])):assert np.isfinite(get(k)).all()
print('extensions',g.get('extensionsUsed'))
print('materials',g['materials'])
print('skins',[(s['name'],len(s['joints'])) for s in g['skins']])
print('images',[(im.get('name'),im['mimeType'],g['bufferViews'][im['bufferView']]['byteLength']) for im in g['images']])
assert 'uri' not in g['buffers'][0]
assert all('uri' not in im for im in g['images'])
tri=0
for mesh in g['meshes']:
 for p in mesh['primitives']:
  assert p.get('mode',4)==4
  A=p['attributes']
  v=get(A['POSITION']);idx=get(p['indices']).reshape(-1,3);tri+=len(idx)
  assert idx.max()<len(v)
  a,b0,c=v[idx].transpose(1,0,2)
  sizes=np.linalg.norm(np.cross(b0-a,c-a),axis=-1)
  wt=get(A['WEIGHTS_0']);ji=get(A['JOINTS_0'])
  print('primitive',len(v),'verts',len(idx),'tris','zero areas',np.sum(sizes<1e-14),'max influences',np.sum(wt>0,axis=1).max(),'weights',min(wt.sum(1)),max(wt.sum(1)),'bounds',v.min(0),v.max(0))
  assert np.allclose(wt.sum(1),1)
  assert ji.max()<len(g['skins'][0]['joints'])
  assert (get(A['TEXCOORD_0'])>=0).all() and (get(A['TEXCOORD_0'])<=1).all()
  assert np.allclose(np.linalg.norm(get(A['NORMAL']),axis=1),1,atol=.001)
print('triangle count',tri)
print('actions',[(a['name'],len(a['channels'])) for a in g['animations']])
for a in g['animations']:
 T=[];loopdiff=[];holddiff=[];paths={}
 for c in a['channels']:
  s=a['samplers'][c['sampler']];inp=get(s['input']).reshape(-1);k=get(s['output'])
  assert np.all(np.diff(inp)>0)
  T+=list(inp)
  n=g['nodes'][c['target']['node']]['name']
  path=c['target']['path'];paths[n,path]=(inp,k)
  if path=='rotation':
   assert np.allclose(np.linalg.norm(k,axis=-1),1,atol=.001)
   loopdiff.append(min(np.linalg.norm(k[0]-k[-1]),np.linalg.norm(k[0]+k[-1])))
  else:loopdiff.append(np.linalg.norm(k[0]-k[-1]))
  if a['name']=='Hands':
   for j in range(4):
    mask=(inp-inp[0]>=j*20/24-.001)&(inp-inp[0]<=(j*20+12)/24+.001)
    if np.sum(mask)>1:holddiff.append(np.abs(np.diff(k[mask],axis=0)).max())
 print(a['name'],'t',min(T),max(T),'elapsed',max(T)-min(T),'end delta',max(loopdiff),'holds',max(holddiff or [0]))
 if a['name']=='Walk':
  assert max(loopdiff)<.0001 and abs(max(T)-min(T)-26/24)<.001
 if a['name']=='Hands':
  assert max(holddiff)<.0001 and abs(max(T)-min(T)-72/24)<.001
  for side in 'LR':
   for n in ['Little','Middle','Ring','Index','Thumb']:
    for k in [.01,.02,.03]:
     name=n+format(k,'.2f')[1:]+'.'+side
     times,q=paths[name,'rotation']
     assert np.max(np.ptp(q,axis=0))>.01,name
assert sorted(a['name'] for a in g['animations'])==['Hands','Walk']
print('OK')
assert len(g['meshes'])==len(g['skins'])==len(g['materials'])==1
assert len(g['meshes'][0]['primitives'])==1 and len(g['images'])==3
assert len(g['skins'][0]['joints'])==64
assert {'TANGENT','TEXCOORD_0','NORMAL','JOINTS_0','WEIGHTS_0','POSITION'}<=set(A.keys())
N=get(A['NORMAL'])
t=get(A['TANGENT'])
print('tangent lengths',np.percentile(np.linalg.norm(t[:,:3],axis=1),[0,1,100]),'dot max',np.max(np.abs((t[:,:3]*N).sum(axis=1))))
assert np.isfinite(t).all() and np.max(np.abs((t[:,:3]*N).sum(axis=1)))<.002
assert tri==48620
assert len(g['nodes'])==66
for im in g['images']:
 q=base+g['bufferViews'][im['bufferView']].get('byteOffset',0)
 assert struct.unpack_from('>II',b,q+16)==(2048,2048)
print('Full audit passed')
