"""Decode the delivered binary as a game importer would."""
from check import *
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
import itertools
nodes=model['nodes']
skin=model['skins'][0]
joint_ids=skin['joints']
bind=data(skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
parents={child:i for i,n in enumerate(nodes) for child in n.get('children',[])}
positions=at['POSITION']
j=at['JOINTS_0'];w=at['WEIGHTS_0']
def perframe(frame):
 r={}
 q=frame/24
 for ch in anim['channels']:
  t=ch['target']
  s=anim['samplers'][ch['sampler']]
  ts=data(s['input'])[:,0]
  v=data(s['output'])
  k=np.argmin(abs(ts-q))
  if abs(ts[k]-q)>1e-5:
   assert np.allclose(v,v[0],atol=1.e-5), (ts,v)
  r[t['node'],t['path']]=v[k]
 gl={}
 def world(i):
  if i in gl:return gl[i]
  n=nodes[i]
  local=np.eye(4)
  local[:3,:3]=Rotation.from_quat(r.get((i,'rotation'),n.get('rotation',[0,0,0,1]))).as_matrix()@np.diag(r.get((i,'scale'),n.get('scale',[1,1,1])))
  local[:3,3]=r.get((i,'translation'),n.get('translation',[0,0,0]))
  gl[i]=world(parents[i])@local if i in parents else local
  return gl[i]
 matrices=np.array([world(i) for i in joint_ids])@bind
 affine=np.sum(w[:,:,None,None]*matrices[j],axis=1)
 return np.einsum('nij,nj->ni',affine[:,:3,:3],positions)+affine[:,:3,3]
def verify():
 assert len(model['animations'])==len(model['skins'])==len(model['meshes'])==1
 assert len(model['meshes'][0]['primitives'])==1 and len(model['materials'])==1
 assert len(model['images'])==3 and all('bufferView' in im and 'uri' not in im for im in model['images'])
 assert all(np.isfinite(a).all() for a in at.values())
 assert np.max(j)<len(joint_ids) and (w>=0).all() and np.max(abs(w.sum(1)-1))<1e-5
 assert idx.max()<len(positions) and len(idx)%3==0 and np.min(at['TEXCOORD_0'])>0 and np.max(at['TEXCOORD_0'])<1
 for im in model['images']:
  t=Image.open(io.BytesIO(view(im['bufferView'])))
  t.load()
  assert t.size==(2048,2048)
  print(im['name'],'identical',np.array_equal(np.array(t),np.array(Image.open('work/'+im['name']+'.png'))))
 print('Normals',np.min(np.linalg.norm(at['NORMAL'],axis=1)),np.max(np.linalg.norm(at['NORMAL'],axis=1)))
 print('Tangents',np.min(np.linalg.norm(at['TANGENT'][:,:3],axis=1)),np.max(np.linalg.norm(at['TANGENT'][:,:3],axis=1)))
 tri=positions[idx.reshape(-1,3)]
 area=np.linalg.norm(np.cross(tri[:,2]-tri[:,0],tri[:,1]-tri[:,0]),axis=1)
 print('Area min',area.min(),'zero area',(area<1.e-10).sum())
 source=np.load('work/body.npz')
 toG=lambda p:p[:,[0,2,1]]*[1,1,-1]
 start=source['p']
 d,k=cKDTree(toG(start)).query(positions)
 print('geometry matching errors:',d.max(),np.mean(d))
 print('frame step velocity at stance, minimum contact, error versus source')
 err=[];feet=[];steps=[]
 for f in range(33):
  pts=perframe(f)
  assert np.isfinite(pts).all()
  feet.append(pts[:,1].min())
  v=source['motion'][f]
  m=np.sum(source['weights'][:,:,None,None]*v[source['boneid']],1)
  src=toG(np.einsum('nij,nj->ni',m[:,:3,:3],start)+m[:,:3,3])
  err.append(np.max(np.linalg.norm(src[k]-pts,axis=1)))
  steps.append(pts)
 print('ground distance min/max (mm)',np.min(feet)*1000,np.max(feet)*1000)
 print('Max position error (mm)',np.max(err)*1000,'loop mismatch',np.max(abs(steps[0]-steps[-1])))
 v=np.diff(steps,axis=0)
 print('max frame speed (m/s) %.3f'%np.max(np.linalg.norm(v,axis=-1)*24))
 print('max frame acceleration at seam',np.linalg.norm(v[0]-v[-1],axis=-1).max(),'overall',np.max(np.linalg.norm(np.diff(v,axis=0),axis=-1)))
 assert np.max(err)<.0001 and np.max(abs(steps[0]-steps[-1]))<1.e-5
if __name__=='__main__':verify()
