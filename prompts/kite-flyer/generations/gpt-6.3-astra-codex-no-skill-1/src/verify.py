import numpy as np,json,struct,os,io
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from PIL import Image
f=open('final/kite.glb','rb');data=f.read()
magic,version,n,jlen,jid=struct.unpack_from('<5I',data)
assert magic==0x46546c67 and version==2 and n==len(data) and jid==0x4e4f534a
j=json.loads(data[20:20+jlen]);sz,typ=struct.unpack_from('<II',data,20+jlen)
assert sz+jlen+28==n and typ==0x004e4942
binary=memoryview(data)[28+jlen:]
def buf(i):
 b=j['bufferViews'][i];p=b.get('byteOffset',0);return binary[p:p+b['byteLength']]
def acc(i):
 a=j['accessors'][i];b=j['bufferViews'][a['bufferView']]
 d={5126:'<f',5121:'u1',5123:'<u2',5125:'<u4'}[a['componentType']]
 w={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
 assert b.get('byteStride',np.dtype(d).itemsize*w)==np.dtype(d).itemsize*w
 return np.frombuffer(buf(a['bufferView']),d,a['count']*w,a.get('byteOffset',0)).reshape(a['count'],w)
assert len(j['meshes'])==len(j['skins'])==len(j['materials'])==len(j['images'])==1
mat=j['materials'][0]
assert not mat.get('doubleSided') and 'KHR_materials_unlit' in mat['extensions']
assert len(j['meshes'][0]['primitives'])==1
im=Image.open(io.BytesIO(buf(j['images'][0]['bufferView'])));im.load()
assert im.size==(2048,2048)
pr=j['meshes'][0]['primitives'][0];a={k:acc(v) for k,v in pr['attributes'].items()};faces=acc(pr['indices']).reshape((-1,3))
assert faces.max()<len(a['POSITION']) and len(set(faces.ravel()))==len(a['POSITION'])
assert pr.get('mode',4)==4 and pr['material']==0
s=j['skins'][0];js=a['JOINTS_0'];w=a['WEIGHTS_0']
assert js.max()<len(s['joints']) and np.allclose(w.sum(1),1,atol=1e-6) and w.min()>=0
assert all(np.isfinite(x).all() for x in a.values())
tri=a['POSITION'][faces]
area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
assert area.min()>1e-12
v=np.column_stack([a['POSITION'],np.ones(len(w))]);bind=acc(s['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
nodes=j['nodes'];names={x['name']:i for i,x in enumerate(nodes)}
print('GLB',len(faces),'triangles',len(v),'vertices',n,'bytes',im.size,'atlas',len(s['joints']),'joints',np.count_nonzero(w>0,1).max(),'influences')
assert len(j['animations'])==2 and {x['name'] for x in j['animations']}=={'Hands','Walk'}
def pose(act,t):
 n=len(nodes)
 tr=np.array([m.get('translation',[0,0,0]) for m in nodes],float)
 sc=np.array([m.get('scale',[1,1,1]) for m in nodes],float)
 rot=np.array([m.get('rotation',[0,0,0,1]) for m in nodes],float)
 if act:
  for ch in act['channels']:
   s0=act['samplers'][ch['sampler']]
   key=acc(s0['input']).ravel();values=acc(s0['output'])
   idx=np.searchsorted(key,t+1e-6,'right')-1
   assert (np.diff(key)>0).all() and idx>=0
   if len(key)>2:assert abs(key[idx]-t)<2e-5
   target=ch['target'];p=target['path'];d=target['node']
   {'rotation':rot,'scale':sc,'translation':tr}[p][d]=values[idx]
 assert np.max(np.abs(np.linalg.norm(rot,axis=1)-1))<1e-4
 m=np.tile(np.eye(4),(n,1,1))
 m[:,:3,:3]=Rotation.from_quat(rot).as_matrix()*sc[:,None,:]
 m[:,:3,3]=tr
 def recur(i):
  for k in nodes[i].get('children',[]):
   m[k]=m[i]@m[k];recur(k)
 for index in j['scenes'][0]['nodes']:recur(index)
 return m
def skin(m):
 mat=m[s['joints']]@bind
 return sum(np.einsum('ijk,ik->ij',mat[js[:,i],:3,:],v)*w[:,i,None] for i in range(4))[:,[0,2,1]]*[1,-1,1]
base=pose(None,0);assert np.abs((base[s['joints']]@bind)-np.eye(4)).max()<2e-5
for act in j['animations']:
 name=act['name']
 tmax=max(float(acc(sam['input']).max()) for sam in act['samplers']);print(name,tmax)
 assert abs(tmax-(3 if name=='Hands' else 1))<1e-6
 src=np.load('work/source_'+name+'.npy',mmap_mode='r')
 ms=[];error=0;ground=[]
 for i in range(1+round(tmax*24)):
  m=pose(act,i/24);vs=skin(m);ms.append(m)
  delta=np.max(cKDTree(src[i]).query(vs)[0]);error=max(error,delta)
  ground.append(vs[:,2].min())
 print('Worst positional error over all frames vs source, mm',round(1000*error,5))
 assert error<2.5e-5
 ms=np.array(ms)
 if name=='Walk':
  print('loop closure',abs(ms[-1]-ms[0]).max(),'floor mm',np.round(np.array(ground)*1000,5))
  assert abs(ms[-1]-ms[0]).max()<1e-5 and max(abs(x) for x in ground)<1e-5
 else:
  for t in range(0,61,20):
   assert abs(ms[t:t+13]-ms[t]).max()<1e-5
  for side in ['.R','.L']:
   flex=[]
   for t in [0,20,40,60]:
    palm=ms[t,names['Hand'+side],:3,1]
    angle=lambda n:round(np.degrees(np.arccos(np.clip(palm@ms[t,names[n+side],:3,1],-1,1))))
    flex.append([angle(k+'2') for k in ['Little','Ring','Middle','Index']])
   print('Middle phalanx angles relative to palm',side,flex)
   assert min(flex[1])>150 and min(flex[2][:3])>150 and flex[2][3]<15
   assert max(flex[0])<30 and max(flex[-1])<60
print('PASS')

