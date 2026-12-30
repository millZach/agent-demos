from validate import *
from PIL import Image
import io
assert struct.unpack_from('<4sII',buf,0)==(b'glTF',2,len(buf))
im=g['images'][0];assert 'uri' not in im and len(g['images'])==1
img=g['bufferViews'][im['bufferView']]
atlas=Image.open(io.BytesIO(binary[img['byteOffset']:img['byteOffset']+img['byteLength']]))
assert atlas.size==(2048,2048) and atlas.format=='PNG'
assert all('KHR_materials_unlit' in mat['extensions'] and not mat.get('doubleSided',False) for mat in g['materials'])
assert len(g['skins'])==1 and len(g['meshes'])==2
assert g['meshes'][1]['extras']['targetNames']==['Blink.L','Blink.R','Talk']
for i in range(len(g['accessors'])):assert np.isfinite(acc(i)).all()
print('GLB',len(buf),'bytes |',len(names),'joints |',len(g['accessors']),'accessors |',atlas.format,atlas.size)
count=0;vert=0;all_xyz=[]
for m in g['meshes']:
 for p in m['primitives']:
  A=p['attributes'];V=acc(A['POSITION']);T=acc(p['indices']).reshape(-1,3);W=acc(A['WEIGHTS_0']);J=acc(A['JOINTS_0'])
  assert T.min()>=0 and T.max()<len(V)
  v1,v2,v3=V[T].transpose(1,0,2)
  assert np.all(np.linalg.norm(np.cross(v2-v1,v3-v1),axis=1)>1e-12)
  assert np.allclose(W.sum(axis=1),1,rtol=1e-5) and W.min()>=0 and W.max()<=1 and W.shape[1]==4 and J.max()<len(names)
  assert 'WEIGHTS_1' not in A
  count+=len(T);vert+=len(V);all_xyz.append(V)
  print(m['name'], g['materials'][p['material']]['name'],len(V),len(T))
print('Total',count,'triangles',vert,'runtime vertices | A pose bounds (m)',np.ptp(np.vstack(all_xyz),axis=0))
assert set(a['name'] for a in g['animations'])=={'Hands','Walk'}
for a in g['animations']:
 for s in a['samplers']:
  tt=acc(s['input']).ravel()
  assert all(np.diff(tt)>0) and tt[0]==0 and tt[-1]==(3 if a['name']=='Hands' else 1)
 assert len(a['channels'])>0
 def pose_all(f):return np.stack([b for b in poses(a['name'],f).values()])
 if a['name']=='Hands':
  for t in (1,21,41,61):
   hold=max(np.max(abs(pose_all(t+i)-pose_all(t))) for i in range(1,13));assert hold<1e-6
   print('Stationary', t,t+12,hold)
   for s in ['L','R']:
    next_t=t+20 if t<61 else 1
    diff=[np.max(abs(poses('Hands',t)[idx[tip+'3.'+s]]-poses('Hands',next_t)[idx[tip+'3.'+s]])) for tip in ['Thumb','Index','Middle','Ring','Little']]
    assert all(q>1e-3 for q in diff)
 else:
  d=np.max(abs(pose_all(1)-pose_all(25)));assert d<1e-6; print('Walk all joint matrix seam',d)
print('passed')
