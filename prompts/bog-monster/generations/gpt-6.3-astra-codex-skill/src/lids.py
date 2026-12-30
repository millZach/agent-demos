from audit import *
M,b=sample(next(a for a in g['animations'] if a['name']=='Attack'))
def w(n):return skinpts(M,np.any((J==ids.index(n)) & (W>.2),axis=1))
V=np.array([.64,.085,.764]);V/=np.linalg.norm(V)
U=np.cross(V,[0,1,0]);U/=np.linalg.norm(U)
T=np.cross(U,V)
for n in ['Eye.Inner.L','Lid.Inner.L']:
 p=w(n)
 for f in [0,6,7]:
  mm=np.linalg.inv(M[f,ids.index('Skull')])
  q=((p[f]@mm[:3,:3].T+mm[:3,3])/.0045-[30.6,674-82.55,662-524.7])@np.stack([U,T,V]).T
  print(n,f,'range',np.round([q.min(axis=0),q.max(axis=0)],2),'center',np.unique(q[abs(q[:,0])<.69].round(1),axis=0))
