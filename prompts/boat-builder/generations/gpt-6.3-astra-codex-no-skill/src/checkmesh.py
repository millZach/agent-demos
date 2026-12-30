import numpy as np,pickle,collections
V,F,UV,S,B=pickle.load(open('work/model.dat','rb'));names=pickle.load(open('work/groups','rb'))
V=np.array(V);UV=np.array(UV)
print('vertex count',len(V), 'polys',len(F),'UV',len(UV))
print('bounds',np.min(V,axis=0),np.max(V,axis=0))
print('median weights',np.median([len(s) for s in S]))
print('orphan bones',set(B)-{n for s in S for n,v in s})
group=collections.Counter(max(s,key=lambda t:t[1])[0] for s in S);print('weights per bone',group)
def check():
 tri=[];t=[];idx=0;gn=[]
 for f,g in zip(F,names):
  for i in range(2,len(f)):
   tri.append([f[0],f[i-1],f[i]]);t.append([idx,idx+i-1,idx+i]);gn.append(g)
  idx+=len(f)
 G=V[tri];U=UV[t];normal=np.cross(G[:,1]-G[:,0],G[:,2]-G[:,0])
 area=np.linalg.norm(normal,axis=1)
 print('small/degen',len(area),np.percentile(area,[0,1,5,50,75,99,100]),collections.Counter(np.array(gn)[area<.00001]))
 print('0-uv',np.percentile(np.abs(np.linalg.det(U[:,1:,:]-U[:,0:1,:])),[0,1,5,50,75,99,100]))
check()
