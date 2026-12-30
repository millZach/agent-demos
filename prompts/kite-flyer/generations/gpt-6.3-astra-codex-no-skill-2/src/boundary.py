import pickle,collections
for name,(vs,w,polys,uvs,m) in pickle.load(open('mesh.dat','rb')).items():
 arcs=set()
 for p in polys:
  for i,j in zip(p,p[1:]+p[:1]):
   if (j,i) in arcs:arcs.remove((j,i))
   else:arcs.add((i,j))
 if arcs:
  print(name,len(arcs),len(set(a for a,b in arcs)))
  nx=dict(arcs)
  while nx:
   a,b=nx.popitem()
   r=[a]
   while b in nx:r.append(b);b=nx.pop(b)
   print(len(r),r if len(r)<70 else r[:10])
