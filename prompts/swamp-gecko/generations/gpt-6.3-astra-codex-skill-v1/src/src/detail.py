import numpy as np,os
from scipy.spatial import cKDTree
root=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','build'))
def smooth(x):
 t=np.clip(x,0,1)
 return t*t*(3-2*t)
def granulate(p,freq,seed):
 # A field of rounded scales. Each cell has its own radius and height.
 rng=np.random.default_rng(seed)
 a=np.random.default_rng(seed).random((64,64,64,4),dtype=np.float32)
 o=np.zeros(len(p),np.float32)
 s=p*freq;cell=np.floor(s).astype(np.int32)
 from itertools import product
 for offset in product((-1,0,1),repeat=3):
  n=cell+offset;h=a[tuple((n%64).T)]
  v=s-n-(.19+.62*h[:,:3])
  x=np.sum(v*v,axis=1)/(.38+.25*h[:,3])**2
  o=np.maximum(o,np.clip(1-x,0,1)**1.9*(.65+.42*h[:,3]))
 return o
def curved(p,f):
 a,b,c,d=f.T
 n=np.cross(p[c]-p[a],p[d]-p[b]);v=np.zeros_like(p)
 for k in f.T:np.add.at(v,k,n)
 return v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-7)
def detail(k):
 data=np.load(os.path.join(root,k+'_base.npz'))
 p=data['vertices'];f=data['faces']
 norm=curved(p,f)
 x,y,z=p.T
 q=p.copy()
 q[:,0]=np.abs(q[:,0])
 tree=cKDTree(q)
 # landmark scales along the back and down the long outside curve of the tail
 brushes=[]
 def dab(center,r,h):
  nearest=tree.query(center)[1]
  brushes.append((*q[nearest],r,h))
 if k=='body':
  for cx,cy,cz,r in [(0,.03,1.51,.09),(0,.299,1.48,.113),(0,.589,1.41,.126),(0,.856,1.29,.104),(0,1.12,1.18,.09),(0,1.341,1.012,.081),(0,1.562,.88,.071),(.032,1.801,.87,.077),(.067,2.06,.901,.081),(.152,2.27,.864,.091),(.264,2.478,.87,.076),(.41,2.64,.81,.066),(.586,2.79,.765,.06)]:dab((cx,cy,cz),r,r*.245)
  for cx,cy,cz,r in [(.422,.141,1.37,.102),(.511,.357,1.37,.081),(.421,.588,1.318,.103),(.348,.79,1.268,.077),(.285,1.03,1.16,.082),(.23,1.219,1.051,.066),(.716,.064,1.15,.073),(.781,.25,1.14,.091),(.766,.46,1.105,.067),(.695,.677,1.089,.095),(.579,.895,1.066,.057),(.532,1.038,1.013,.045),(1.037,.668,.721,.078),(.914,.759,.799,.068),(.991,.867,.656,.063),(.991,-.336,.684,.067),(1.081,-.197,.609,.052)]:dab((cx,cy,cz),r,r*.174)
  mask=smooth((z-.25)/.41)
  strength=.0053*mask+.0006
 else:
  for cx,cy,cz,r in [(1.22,-1.03,1.29,.065),(1.18,-.90,1.348,.048),(1.172,-.816,1.255,.056),(.99,-.494,1.405,.074),(.889,-.407,1.456,.045),(.836,-.413,1.528,.041),(.204,-1.33,1.824,.05),(.11,-1.46,1.80,.042),(.062,-1.279,1.84,.046),(.477,-.415,1.695,.069),(.339,-.34,1.678,.049),(.245,-.24,1.636,.037)]:dab((cx,cy,cz),r,r*.182)
  mask=smooth((z-.96)/.40)
  strength=.0031*mask+.00067
 brushes=np.array(brushes)
 bumps=np.zeros(len(p))
 for a,b,c,r,h in brushes:
  idx=tree.query_ball_point([a,b,c],r*1.18)
  u=np.sum(((q[idx]-[a,b,c])/r)**2,axis=1)
  bumps[idx]+=h*(np.maximum(1-u,0)**1.75-.070*np.exp(-((u-.92)*3.2)**2))
 np.save(os.path.join(root,k+'_bumps.npy'),brushes)
 grain=granulate(p,16,21)
 off=bumps+strength*(grain-.11)
 np.savez(os.path.join(root,k+'_hi'),vertices=(p+norm*off[:,None]).astype('f'),faces=f)
 print(k,len(p),np.percentile(off,[0,50,100]))
if __name__=='__main__':
 detail('body');detail('head')
