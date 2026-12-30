import json,struct,numpy as np,os,sys
file=sys.argv[-1] if sys.argv[-1].endswith('.glb') else 'test/preview.glb'
f=open(file,'rb')
assert f.read(4)==b'glTF'
v,total=struct.unpack('<II',f.read(8));assert total==os.path.getsize(file)
n=struct.unpack('<I',f.read(4))[0];f.read(4);d=json.loads(f.read(n));n,magic=struct.unpack('<I4s',f.read(8));buf=f.read(n)
def get(i):
 a=d['accessors'][i];b=d['bufferViews'][a['bufferView']];t={5126:'f4',5123:'u2',5125:'u4',5121:'u1'}[a['componentType']];k={'VEC2':2,'VEC3':3,'VEC4':4,'SCALAR':1,'MAT4':16}[a['type']]
 return np.ndarray((a['count'],k),t,buf,b.get('byteOffset',0)+a.get('byteOffset',0),strides=(b.get('byteStride',np.dtype(t).itemsize*k),np.dtype(t).itemsize))
if __name__=='__main__':
 print(file,len(d['skins']),len(d['skins'][0]['joints']))
 print([d['nodes'][k]['name']for k in d['skins'][0]['joints']])
 triangles=draws=verts=deg=shell=0
 for m in d['meshes']:
  for p in m['primitives']:
   ids=get(p['indices']).reshape(-1,3);A=p['attributes']
   V=get(A['POSITION']);N=get(A['NORMAL']);W=get(A['WEIGHTS_0']);J=get(A['JOINTS_0']);UV=get(A['TEXCOORD_0'])
   assert max(abs(W.sum(axis=-1)-1))<1e-5
   assert len(V)==len(W) and J.max()<len(d['skins'][0]['joints'])
   assert np.isfinite(np.concatenate((V,N,W,UV),axis=1)).all()
   assert ids.max()<len(V)
   area=np.linalg.norm(np.cross(V[ids[:,1]]-V[ids[:,0]],V[ids[:,2]]-V[ids[:,0]]),axis=1)*.5
   bad=(area<1.e-12).sum()
   if bad or len(d['meshes'])<2:print(m['name'],p['material'],len(V),len(ids),'degenerate',bad,'norm',np.linalg.norm(N,axis=1).min(), 'uv',UV.min(),UV.max())
   triangles+=len(ids);verts+=len(V);deg+=bad;draws+=1
   if 'Ink' in d['materials'][p['material']]['name']:shell+=len(ids)
 print('total',triangles,'outline',shell,'verts',verts,'degenerate',deg,'primitives',draws)
 for a in d['animations']:
  hist={};ends=[];holds=[];tmax=0; tmin=100
  for c in a['channels']:
   s=a['samplers'][c['sampler']];time=get(s['input']).flatten();w=get(s['output'])
   assert np.isfinite(w).all()
   assert (np.diff(time)>0).all()
   key=s['interpolation'];hist[key]=hist.get(key,0)+1
   ends.append(np.max(abs(w[-1]-w[0])))
   tmax=max(tmax,time[-1]);tmin=min(tmin,time[0])
   if a['name']=='Hands':
    for t in [0,.75,1.5,2.25]:
     sel=w[(time>=t)&(time<=t+.5)]
     if len(sel):holds.append(np.ptp(sel,axis=0).max())
  print(a['name'],hist,tmin,tmax,'loop',max(ends),'hold',max(holds or [0]))
