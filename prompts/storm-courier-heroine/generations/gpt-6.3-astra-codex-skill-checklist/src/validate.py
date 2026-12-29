import struct,numpy as np,json
b=open('final/heroine.glb','rb').read()
magic,version,length,l,typ=struct.unpack('<4s4I',b[:20]);assert magic==b'glTF' and len(b)==length and version==2 and typ==0x4e4f534a
g=json.loads(b[20:l+20]);bin=b[28+l:]
def val(i):
 e=g['accessors'][i];num=e['count'];d=dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4,MAT4=16)[e['type']]
 assert 'sparse' not in e
 v=g['bufferViews'][e['bufferView']];f={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}[e['componentType']]
 return np.frombuffer(bin,dtype=f,count=d*num,offset=v.get('byteOffset',0)+e.get('byteOffset',0)).reshape(-1,d)
if __name__=='__main__':
 print(g['asset'],len(b),'bytes')
 print('Material',g.get('materials'),g.get('extensionsUsed'))
 print('Images',g['images'])
 print('Skins',[(s.get('name'),len(s['joints']))for s in g['skins']])
 print('Animations',[(a['name'],len(a['channels']))for a in g['animations']])
 print('Named nodes', [n.get('name')for n in g['nodes']])
 count=0
 for mesh in g['meshes']:
  for p in mesh['primitives']:
   pos=val(p['attributes']['POSITION']);idx=val(p['indices']).reshape(-1,3)
   print(mesh['name'],len(pos),'vertices',len(idx),'triangles',p['attributes'].keys(),mesh.get('extras',{}))
   assert idx.max()<len(pos)
   tri=pos[idx];areas=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=-1)
   print('Bounds',pos.min(0),pos.max(0),'zero area count',(areas<1.e-12).sum())
   wt=val(p['attributes']['WEIGHTS_0'])
   print('Weights',wt.min(),wt.max(),abs(wt.sum(1)-1).max())
   uv=val(p['attributes']['TEXCOORD_0']);print('UV',uv.min(0),uv.max(0))
   count+=len(idx)
   assert np.isfinite(pos).all() and np.isclose(wt.sum(1),1.).all()
 print('TRIANGLES',count)
 for a in g['animations']:
  worst=0;lengths=set()
  for c in a['channels']:
   sampler=a['samplers'][c['sampler']]
   t=val(sampler['input']);v=val(sampler['output'])
   lengths.add((len(t),t.min().item(),t.max().item()))
   assert np.isfinite(v).all()
   err=np.linalg.norm(v[0]-v[-1])
   if c['target']['path']=='rotation':err=min(err,np.linalg.norm(v[0]+v[-1]))
   worst=max(worst,err)
  print('Loop error',worst,'time samples',lengths)
