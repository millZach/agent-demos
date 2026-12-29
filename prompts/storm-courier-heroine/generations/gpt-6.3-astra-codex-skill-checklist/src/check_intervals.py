from motion import *
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation,Slerp
parts=pickle.load(open('model.bin','rb'));needed=['16','10','09']
parts={k[:2]:p for k,p in parts.items() if k[:2] in needed}
weight={k:{n:(np.array([i for i,w in enumerate(m['weights']) if n in w]),A([w[n]for w in m['weights']if n in w])[:,None])for n in bones} for k,m in parts.items()}
def positions(g,motion):
 b=parts[g]['verts'];p=np.zeros_like(b)
 for n,(idx,W)in weight[g].items():
  if idx.size==0:continue
  R,t=motion[n];p[idx]+=W*(b[idx]@R.T+t)
 return p
est={k:[]for k in ['10','09']}
for j in range(128):
 P=walk(j/128)
 bag=positions('16',P)
 eq=ConvexHull(bag).equations
 for k in est.keys():
  cloud=positions(k,P)
  cloud=cloud[(cloud[:,0]<0)&(cloud[:,2]>330)]
  margin=(cloud@eq[:,:3].T+eq[:,3]).max(1).min()
  est[k].append(margin*2.1)
for k,v in est.items():
 print('Part',k,'min separation',np.min(v),'mm at frame',np.argmin(v)/4)
