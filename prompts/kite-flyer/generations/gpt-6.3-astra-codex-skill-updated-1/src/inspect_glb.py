import json,struct,numpy as np,sys,os
src=sys.argv[1] if len(sys.argv)>1 else 'final/kite.glb'
f=open(src,'rb').read();n=struct.unpack_from('<I',f,12)[0];j=json.loads(f[20:20+n]);buf=f[28+n:]
def read(k):
 a=j['accessors'][k];b=j['bufferViews'][a['bufferView']]
 return np.frombuffer(buf,dtype={5126:'<f4',5123:'<u2',5125:'<u4',5121:'<u1'}[a['componentType']],count=a['count']*{'VEC2':2,'VEC3':3,'VEC4':4,'SCALAR':1,'MAT4':16}[a['type']],offset=b.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],-1)
print('Joints',len(j['skins'][0]['joints']),'textures',len(j['images']),j['extensionsUsed'])
print('Weights')
for p in j['meshes'][0]['primitives']:
 v=read(p['attributes']['POSITION']);w=read(p['attributes']['WEIGHTS_0']);t=read(p['indices']).reshape(-1,3)
 ar=np.linalg.norm(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]),axis=-1)
 print(j['materials'][p['material']]['name'],len(v),len(t),w.sum(axis=1).min(),w.sum(axis=1).max(),len(np.where(ar<=1.e-11)[0]))
for a in j['animations']:
 print(a['name'],len(a['channels']),read(a['samplers'][0]['input']).ravel())
 for c in a['channels']:
  target=j['nodes'][c['target']['node']]['name'];values=read(a['samplers'][c['sampler']]['output'])
  if a['name']=='Walk':
   if abs(values[0]-values[-1]).max()>1.e-5:print('loop error',target)
   if np.max(np.abs(np.diff(values,axis=0)))>.28:print('jump',target)
  else:
   if any(np.ptp(values[i:i+13],axis=0).max()>1.e-5 for i in [0,18,36,54]):print('hold err',target)
