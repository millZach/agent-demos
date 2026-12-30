import numpy as np, json, struct, sys, io
from PIL import Image
from scipy.spatial.transform import Rotation
from view import render,sheet
path='work/test.glb' if 'stress' in sys.argv else 'final/kite.glb'
data=open(path,'rb').read();length,=struct.unpack_from('<I',data,12);g=json.loads(data[20:20+length]);B=data[28+length:]
def buf(k):
 v=g['bufferViews'][k];p=v.get('byteOffset',0)
 return B[p:p+v['byteLength']]
def acc(i):
 a=g['accessors'][i];ar=np.frombuffer(buf(a['bufferView']),dtype={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],offset=a.get('byteOffset',0))
 return ar.reshape(a['count'],-1)
def extract():
 global TX,inds,wts,joi,uv,pos,base,rig,inv,animated,par,order,axes,names
 TX=np.array(Image.open(io.BytesIO(buf(g['images'][0]['bufferView']))).convert('RGB'))
 gl=g['meshes'][0]['primitives'];P=[];T=[];J=[];W=[];F=[];count=0
 for p in gl:
  a=p['attributes'];V=acc(a['POSITION']);P.append(V);T.append(acc(a['TEXCOORD_0']));J.append(acc(a['JOINTS_0']));W.append(acc(a['WEIGHTS_0']));F.append(acc(p['indices']).astype(int).reshape(-1,3)[:,::-1]+count);count+=len(V)
 inds=np.vstack(F);wts=np.vstack(W);joi=np.vstack(J);uv=np.vstack(T)*[1,-1]+[0,1];pos=np.column_stack([np.vstack(P),np.ones(count)])
 rig=g['skins'][0];inv=acc(rig['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
 base={x:np.array([n.get(x,d) for n in g['nodes']],float) for x,d in [('translation',[0,0,0]),('rotation',[0,0,0,1]),('scale',[1,1,1])]}
 par={};order=[];names={n.get('name',''):i for i,n in enumerate(g['nodes'])}
 def walk(i):
  order.append(i)
  for j in g['nodes'][i].get('children',[]):
   par[j]=i;walk(j)
 for j in g['scenes'][0]['nodes']:walk(j)
 animated={}
 for a in g['animations']:
  channels=[];name=a['name']
  for c in a['channels']:
   s=a['samplers'][c['sampler']];times=acc(s['input']).ravel();out=acc(s['output']).copy()
   channels.append((c['target']['node'],c['target']['path'],times,out))
  animated[name]=channels
  print(name,len(channels),max(x[2].max() for x in channels))
 print('texture',TX.shape,len(g['images']),'verts',len(pos),'tri',len(inds),'max weight error',abs(wts.sum(1)-1).max())
 print('nodes',names)
def evaluate(clip='Rest',frame=1):
 data={k:v.copy() for k,v in base.items()}
 secs=(frame-1)/24
 for ix,k,t,v in animated.get(clip,[]):
  b=min(len(t)-1,np.searchsorted(t,secs));a=max(0,b-1)
  if a==b or secs>=t[-1]:r=v[b]
  else:
   f=(secs-t[a])/(t[b]-t[a]);u=v[a]
   if k=='rotation' and u@v[b]<0:u=-u
   r=u*(1-f)+v[b]*f
  data[k][ix]=r
 M=np.repeat(np.eye(4)[None],len(order),axis=0)
 M[:,:3,:3]=Rotation.from_quat(data['rotation']).as_matrix()*data['scale'][:,None,:]
 M[:,:3,3]=data['translation']
 for i in order:
  if i in par:M[i]=M[par[i]]@M[i]
 Skin=M[rig['joints']]@inv
 ve=sum(np.einsum('nij,nj->ni',Skin[joi[:,j],:3],pos)*wts[:,j,None] for j in range(4))
 def toref(v):return v[:,[0,2,1]]*[1/.00246,-1/.00246,-1/.00246]+[0,0,750.4]
 return toref(ve),{k:pt for k,pt in zip(names,toref(M[list(names.values()),:3,3]))}
def pose(clip='Rest',f=1):
 V,co=evaluate(clip,f)
 return np.column_stack([V,uv])[inds],co
def views():
 extract()
 for a,frames in [('Walk',[1,4,7,10,13,16,19,22]),('Hands',[1,19,37,55])]:
  images=[]
  for f in frames:
   tri,co=pose(a,f)
   r=lambda name=None,*arg,**kw:render(tri,TX,name,*arg,**kw)
   if a=='Walk':
    print(f,'stance',co['Foot.L'],co['Foot.R'],co['Hand.R'])
    imgs=[r(None,yaw,0,c=(0,0,383),sz=(340,770),zoom=.8) for yaw in [0,90,180]]
    images.extend(imgs)
    if f in [1,7,13,19]:
     for y in [0,90,180,-90,35]:r('w%d_%d'%(f,y),y,0,c=(0,0,380),sz=(440,790),zoom=1.44)
   else:
    h=co['Hand.L'];c=h+[22,-10,31]
    for y in [0,50,180,-90]:images.append(r('h%d_%d'%(f,y),y,0,c=c,sz=(145,150),zoom=2.6))
  if a=='Walk':
   for i in range(3):sheet('walk'+str(i),images[i::3],4)
  else:sheet('hands',images,4)
if __name__=='__main__':views()
