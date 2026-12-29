import numpy as np,pickle
from collections import Counter
m=pickle.load(open('art/model.bin','rb'))
for g,ms in m.items():
 vv=[];ff=[];names=[]
 for name,v,f,uv,w in ms:
  ff.extend(tuple(i+len(vv) for i in q) for q in f)
  names.extend([name]*len(f));vv+=v
 v,idx=np.unique(np.round(vv,4),return_inverse=True,axis=0)
 d=Counter((idx[i],idx[j]) for q in ff for i,j in zip(q,q[1:]+q[:1]) if idx[i]!=idx[j])
 bdry=sum((b,a) not in d for a,b in d)
 print(g,'verts',len(v),'boundary',bdry,'inconsistent',sum(n>1 for _,n in d.items()))
 if g.startswith('05'):
  print(Counter(n for n,q in zip(names,ff) for i,j in zip(q,q[1:]+q[:1]) if d[(idx[i],idx[j])]>1))
  print(Counter(n for n,q in zip(names,ff) for i,j in zip(q,q[1:]+q[:1]) if d[(idx[j],idx[i])]==0))
