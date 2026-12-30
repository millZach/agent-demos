from collections import Counter,defaultdict
import numpy as np,pickle
vs,fs,uv,weights,B=pickle.load(open('work/model.dat','rb'))
vs=np.array(vs)
edges=Counter()
for f in fs:
 for i,j in zip(f,[*f[1:],f[0]]):edges[i,j]+=1
print('coincident forward edges',len([e for e in edges if edges[e]>1]))
for e in [e for e in edges if edges[e]>1][:15]:print(e,vs[list(e)],weights[e[0]])
print('loose vertices',set(range(len(vs)))-{i for e in edges for i in e})
