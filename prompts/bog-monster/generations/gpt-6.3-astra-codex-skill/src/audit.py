import struct,json,os,numpy as np,sys
from scipy.spatial.transform import Rotation
file=open('final/bog.glb','rb')
magic,version,sz,jsize,chunk=struct.unpack('<4s4I',file.read(20));assert magic==b'glTF' and version==2 and sz==os.stat('final/bog.glb').st_size
g=json.loads(file.read(jsize));bs,chunk=struct.unpack('<II',file.read(8));buf=file.read(bs)
def arr(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
 assert 'byteStride' not in v
 k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
 dt={5121:'uint8',5123:'uint16',5125:'uint32',5126:'float32'}[a['componentType']]
 val=np.frombuffer(buf,dtype=dt,count=a['count']*k,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k)
 if a.get('normalized'):val=val/np.iinfo(val.dtype).max
 return val
for i in range(len(g['accessors'])):assert np.isfinite(arr(i)).all(),i
if __name__=='__main__':
 print('Materials',g['materials'])
 print('Images',g['images'])
 print('Total triangles',sum(arr(p['indices']).size//3 for m in g['meshes'] for p in m['primitives']))
 print('Nodes',len(g['nodes']),'joints',len(g['skins'][0]['joints']))
p=g['meshes'][0]['primitives'][0]
attrs={k:arr(i) for k,i in p['attributes'].items()}
skin=g['skins'][0];nodes=g['nodes']
boneids=skin['joints'];ids=[nodes[i]['name'] for i in boneids]
ibm=arr(skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
if __name__=='__main__':print(ids);print({k:v.shape for k,v in attrs.items()})
J=attrs['JOINTS_0'];W=attrs['WEIGHTS_0'];pos=attrs['POSITION']
assert np.max(np.abs(W.sum(axis=-1)-1))<.002
assert J.max()<len(ids)
def sample(a):
 tracks={}
 for ch in a['channels']:
  prop=ch['target']['path'];nodeid=ch['target']['node']
  sam=a['samplers'][ch['sampler']];times=arr(sam['input']).ravel()*30;data=arr(sam['output'])
  tracks[(nodeid,prop)]=(times,data)
 frames=round(max(float(t[-1]) for t,d in tracks.values()))+1
 parents={k:i for i,n in enumerate(nodes) for k in n.get('children',[])}
 matrices={}
 def world(i):
  if i in matrices:return matrices[i]
  def get(key,default):
   if (i,key) in tracks:
    ts,d=tracks[i,key];return np.stack([np.interp(np.arange(frames),ts,val) for val in d.T],axis=1)
   return np.broadcast_to(nodes[i].get(key,default),(frames,len(default)))
  m=np.tile(np.eye(4),(frames,1,1))
  m[:,:3,:3]=Rotation.from_quat(get('rotation',[0,0,0,1])).as_matrix()*get('scale',[1,1,1])[:,None,:]
  m[:,:3,3]=get('translation',[0,0,0])
  if i in parents:m=world(parents[i])@m
  matrices[i]=m
  return m
 bones=np.stack([world(i) for i in boneids],axis=1)
 return bones@ibm,bones
def skinpts(M,where):
 q=pos[where];j=J[where];w=W[where]
 out=0
 for k in range(4):
  m=M[:,j[:,k],:3]
  out=out+(np.einsum('fvab,vb->fva',m[:,:,:,:3],q)+m[:,:,:,3])*w[None,:,k,None]
 return out
if __name__=='__main__':
 for a in g['animations']:
  M,b=sample(a)
  print(a['name'],len(M),len(a['channels']),'loop err',np.max(abs(M[-1]-M[0])))
  if a['name']=='Attack':print('rest matrices',np.max(abs(M[0]-np.eye(4))))
  for s in 'LR':
   sel=(pos[:,1]<.105)&(pos[:,0]*(1 if s=='L' else -1)>0)
   q=skinpts(M,sel)
   sole=q[:,:,1].min(axis=1)
   print('sole',s,round(1000*sole.min(),2),round(1000*sole.max(),2))
   if a['name']=='Walk':
    print('heights mm',(sole*1000).round(1))
    print('swing deltamm',np.round(np.diff(b[:,ids.index('Foot.'+s),2,3])*1000,1))
   for n in ('Palm','Index.03','Thumb.03','Long.03'):
    path=b[:,ids.index(n+'.'+s),:3,3]
    print(s,n,'peak speed',round(np.linalg.norm(np.diff(path,axis=0),axis=1).max()*30,2))
