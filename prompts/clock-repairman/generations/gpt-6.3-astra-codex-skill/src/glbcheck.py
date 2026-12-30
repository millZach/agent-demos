import numpy as np,struct,json,sys
f=open(sys.argv[1] if len(sys.argv)>1 else 'final/clock.glb','rb').read()
n=struct.unpack_from('<I',f,12)[0];g=json.loads(f[20:20+n]);B=memoryview(f)[28+n:]
def get(i):
 a=g['accessors'][i];view=g['bufferViews'][a['bufferView']];c=a['count'];d={5121:'<u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
 cols=dict(VEC2=2,VEC3=3,VEC4=4,MAT4=16,SCALAR=1)[a['type']]
 return np.frombuffer(B,d,count=c*cols,offset=view.get('byteOffset',0)+a.get('byteOffset',0)).reshape(c,-1)
if __name__=='__main__':
 print(len(f),len(g['meshes']),len(g['skins']),len(g['nodes']),g['images'],g['textures'])
 for mesh in g['meshes']:
  total=0
  for p in mesh['primitives']:
   a=p['attributes']
   w=get(a['WEIGHTS_0']);pos=get(a['POSITION']);T=get(p['indices']).reshape(-1,3);uv=get(a['TEXCOORD_0'])
   print('Primitive',p['material'],len(pos),'vertices',len(T),'tris',a,'limits',pos.min(0),pos.max(0),'UV',uv.min(0),uv.max(0))
   print('Max deviation',np.max(abs(w.sum(1)-1)),'influences',np.max((w>0).sum(1)),'weightless',np.sum(w.sum(1)<.001))
   tri=pos[T];N=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=-1);print('zero or tiny', (N<=1e-11).sum(),N.min())
   total+=len(T)
  print('total',total)
 for act in g['animations']:
  C=act['channels'];S=act['samplers']
  print(act['name'],len(C),'channels',max(get(s['input']).max() for s in S),max(len(get(s['input'])) for s in S))
  for c in C:
   t=c['target'];s=S[c['sampler']];A=get(s['output']);f=get(s['input']).ravel()
   if act['name']=='Walk' and np.max(abs(A[0]-A[-1]))>1.e-4:print('mismatch',g['nodes'][t['node']]['name'],t['path'],A[0],A[-1])
   if g['nodes'][t['node']]['name']=='Index1.L' and t['path']=='rotation':print('index motion',f[(np.abs(np.diff(A,axis=0)).max(1)>1.e-5).nonzero()[0]]*24)
