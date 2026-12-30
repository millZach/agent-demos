import pickle,bpy,numpy as np
from mathutils.bvhtree import BVHTree
from collections import Counter
p,w,f,c,b=pickle.load(open('form.bin','rb'));tr=[];cc=[]
for n,q,uv in f:
 for j in range(2,len(q)):tr.append([q[0],q[j-1],q[j]]);cc.append(n)
t=np.asarray(tr);cc=np.asarray(cc)
tree=BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True)
pairs=np.asarray(tree.overlap(tree))
a,d=pairs[pairs[:,0]<pairs[:,1]].T
mask=(~(t[a][:,:,None]==t[d][:,None,:]).any((1,2)))
a,d=a[mask],d[mask]
print('self intersections')
print(Counter((j,c[j][0]) for j in cc[a[cc[a]==cc[d]]].tolist()).most_common(65))
for j,(tag,*_) in enumerate(c[:44]):
 idx=(cc[a]==j)&(cc[d]<44)
 if idx.any():
  print(j,tag,idx.sum(),Counter(cc[d[idx]].tolist()),'loc', np.median(p[t[a[idx]]].mean(1),axis=0).round(1))
