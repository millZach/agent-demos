import pickle,numpy as np
shapes=pickle.load(open('work/sculpt.pkl','rb'))[1]
for g in shapes:
 p=g['p'];m,n=p.shape[:2]
 du=np.roll(p,-1,axis=1)-np.roll(p,1,axis=1)
 dv=np.gradient(p,axis=0)
 flip=np.sum(np.cross(du,dv)*(p-p.mean(axis=1,keepdims=True)))>0
 fs=[]
 for j in range(m-1):
  for i in range(n):
   a=n*j+i;b=n*j+(i+1)%n
   fs+=((a,b,a+n),(a+n,b,b+n))
 for i in range(1,n-1):
  a=(m-1)*n
  fs+=((i+1,i,0),(a,a+i,a+i+1))
 pts=p.reshape(-1,3)
 tv=(pts-pts.mean(0))[np.array(fs)]
 vol=np.linalg.det(tv).sum()/6*(1 if flip else -1)
 if vol<.1:print(g['name'],vol)
