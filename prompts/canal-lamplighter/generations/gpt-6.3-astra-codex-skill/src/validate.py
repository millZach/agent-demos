from read import *
from scipy.spatial.transform import Rotation
idx={n['name']:i for i,n in enumerate(g['nodes'])}
def poses(act,frame):
 a=next((i for i in g['animations'] if i['name']==act),None)
 pose=[dict(n) for n in g['nodes']]
 if a:
  for ch in a['channels']:
   t=ch['target'];s=a['samplers'][ch['sampler']]
   j=np.argmin(abs(acc(s['input']).reshape(-1)*24-frame+1))
   pose[t['node']][t['path']]=acc(s['output'])[j]
 obj={}
 def descend(i,M):
  node=pose[i];m=np.eye(4)
  m[:3,:3]=Rotation.from_quat(node.get('rotation',[0,0,0,1])).as_matrix()*node.get('scale',[1]*3)
  m[:3,3]=node.get('translation',[0]*3)
  obj[i]=M@m
  for j in node.get('children',[]):descend(j,obj[i])
 for i in g['scenes'][0]['nodes']:descend(i,np.eye(4))
 return obj
sk=g['skins'][0];names=[g['nodes'][j]['name'] for j in sk['joints']]
ibm=acc(sk['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
P=g['meshes'][0]['primitives'][0]['attributes']
joints,wt,xyz=map(lambda k:acc(P[k]),['JOINTS_0','WEIGHTS_0','POSITION'])
base=np.c_[xyz,np.ones(len(xyz))]
def world(act,frame):
 obj=poses(act,frame);mat=np.array([obj[j] for j in sk['joints']])@ibm
 return np.einsum('ij,ijkl,il->ik',wt,mat[joints],base)[:,:3]
if __name__=='__main__':
 assert set(a['name'] for a in g['animations'])=={'Walk','Hands'}
 print('Rest delta',np.max(abs(world(None,0)-xyz)))
 for a in g['animations']:
  print(a['name'],np.unique([s['interpolation'] for s in a['samplers']],return_counts=True))
 print('Walk seam max world delta (mm)',1000*np.max(abs(world('Walk',1)-world('Walk',25))))
 print('feet in mm left fwd/+Z, up/+Y. Toe and heel reference points')
 print('frame / left heel z y lowest.y / right heel z y lowest.y')
 for f in range(1,26):
  W=world('Walk',f)*1000
  txt=[]
  for s in (1,-1):
   foot=(xyz[:,0]*s>0)&(xyz[:,1]<.136)
   toe=foot&(xyz[:,2]>.074)
   heel=foot&(xyz[:,2]<-.013)
   txt+= [f'{W[heel,2].min():5.1f}',f'{W[heel,1].min():4.1f}',f'{W[toe,2].max():5.1f}',f'{W[toe,1].min():4.1f}',f'{W[foot,1].min():5.1f}']
  print(f'{f:2}',*txt[:5],' | ',*txt[5:])
 for start in [1,21,41,61]:
  positions=world('Hands',start)
  diffs=[np.max(abs(world('Hands',f)-positions)) for f in range(start+1,start+13)]
  print('hold',start,'to',start+12,'max delta mm',max(diffs)*1000)
 for a in g['animations']:
  for s in a['samplers']:assert np.isfinite(acc(s['output'])).all()

