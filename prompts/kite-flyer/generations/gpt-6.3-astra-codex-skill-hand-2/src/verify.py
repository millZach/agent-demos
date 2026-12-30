import numpy as np, os,json,struct,sys,io
from PIL import Image
os.chdir('/path/to/kite')
raw=open('final/kite.glb' if 'final' in sys.argv else 'check/proof.glb','rb').read()
magic,ver,length,js,typ=struct.unpack_from('<4sIII4s',raw)
assert (magic,ver,length,typ)==(b'glTF',2,len(raw),b'JSON')
d=json.loads(raw[20:20+js]);b=raw[28+js:]
assert len(b)>=d['buffers'][0]['byteLength'] and len(d['buffers'])==1
assert d['extensionsUsed']==['KHR_materials_unlit']
assert not d['materials'][0].get('doubleSided') and d['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['index']==0
def arr(idx):
 a=d['accessors'][idx];v=d['bufferViews'][a['bufferView']];n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];dt=np.dtype({5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']])
 q=np.ndarray((a['count'],n),dt,b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',n*dt.itemsize),dt.itemsize))
 assert np.isfinite(q).all();return q
im=d['images'][0];v=d['bufferViews'][im['bufferView']];img=Image.open(io.BytesIO(b[v.get('byteOffset',0):][:v['byteLength']]));img.load()
print('texture',img.size,im['mimeType'],'materials',len(d['materials']))
assert len(d['skins'])==1;skin=d['skins'][0];nodes=[n.get('name') for n in d['nodes']];bones=[nodes[j] for j in skin['joints']]
print('joints',len(bones));assert len(set(bones))==len(bones)
allv=[];tris=0
for mesh in d['meshes']:
 for p in mesh['primitives']:
  a=p['attributes'];points=arr(a['POSITION']);ix=arr(p['indices']).reshape(-1,3)
  uv=arr(a['TEXCOORD_0']);w=arr(a['WEIGHTS_0']);j=arr(a['JOINTS_0'])
  assert ix.max()<len(points) and ix.min()>=0 and w.min()>=0 and np.allclose(w.sum(1),1,atol=1e-5) and j.max()<len(bones)
  assert 'WEIGHTS_1' not in a
  assert uv.min()>=0 and uv.max()<=1
  q=points[ix];area=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)
  print(mesh['name'],len(points),len(ix),'degenerate',sum(area<1.e-13))
  if 'targets' in p:print('morph',mesh['extras']['targetNames'],mesh['weights']);assert max(mesh['weights'])==0
  tris+=len(ix);allv.append(points)
pts=np.concatenate(allv)
print('tris',tris,'vertices',len(pts),'height',np.ptp(pts[:,1]),'bounds',pts.min(0),pts.max(0))
if 'final' in sys.argv:assert sorted(a['name'] for a in d['animations'])==['Hands','Walk']
for a in d['animations']:
 pose={};T=0
 for ch in a['channels']:
  s=a['samplers'][ch['sampler']];t=arr(s['input'])[:,0];v=arr(s['output']);T=max(T,t[-1]);assert np.all(np.diff(t)>0)
  if a['name']=='Walk':assert np.allclose(v[0],v[-1],atol=2.e-6),ch
  if ch['target']['path']=='rotation':
   assert np.allclose(np.linalg.norm(v,axis=1),1,atol=.00001)
   pose[nodes[ch['target']['node']]]=(t,v)
 print(a['name'],'duration',T,'seconds')
 if a['name']=='Hands':
  assert abs(2.75-T)<1e-6
  for s in 'LR':
   for finger in ['Middle','Thumb','Ring','Index','Little']:
    for k in '123':
     name=finger+k+'.'+s
     t,q=pose[name]
     assert np.ptp(q,axis=0).max()>.01
     for start in [0,18,36,54]:
      section=q[(t>=start/24-.0001)&(t<=(start+12)/24+.0001)]
      assert len(section)>0 and np.max(np.ptp(section,axis=0))<1.e-5,(name,start,np.ptp(section,axis=0))
  print('All 30 fingers joints move and all 4 0.5-second holds pass.')
 if a['name']=='Walk':assert T==1
