import sys,numpy as np,pickle,os
from collections import defaultdict,Counter
from form import *
def clean():
 # drop unused vertices and consistently orient surfaces from signed volume
 used=sorted(set(i for c,f,uv in F for i in f))
 assert None not in used
 verts=np.array([P[i] for i in used])
 weights=[W[i] for i in used]
 ids={j:i for i,j in enumerate(used)}
 edges=defaultdict(list)
 for k,(c,f,uv) in enumerate(F):
  f[:]=[ids[i] for i in f]
  for i,j in zip(f,f[1:]+f[:1]):edges[min(i,j),max(i,j)].append((k,i<j))
 sites=[(verts[i],verts[j],len(ff)) for (i,j),ff in edges.items() if len(ff)!=2]
 print('bad edges',len(sites),sites[:6])
 adj=defaultdict(list)
 for ff in edges.values():
  if len(ff)==2:
   (a,d),(b,e)=ff;adj[a].append((b,d==e));adj[b].append((a,d==e))
 seen={};islands=[]
 for k in range(len(F)):
  if k in seen:continue
  q=[k];seen[k]=False
  for i in q:
   for j,flip in adj[i]:
    if j in seen:assert seen[i]^flip==seen[j],str(j)
    else:seen[j]=seen[i]^flip;q.append(j)
  islands.append(q)
 tri=[];fi=[]
 for i,(c,f,uv) in enumerate(F):
  for s in range(2,len(f)):tri.append([f[0],f[s-1],f[s]]);fi.append(i)
 v=verts[np.array(tri)]
 volume=np.bincount(fi,weights=(v[:,0]*np.cross(v[:,1],v[:,2])).sum(1))
 # V will become minus Z
 for q in islands:
  flip=sum((-1 if seen[i] else 1)*volume[i] for i in q)>0
  for i in q:
   if seen[i]^flip:F[i][1].reverse();F[i][2].reverse()
 print('parts',len(islands),'verts',len(verts),'tris',len(tri),'charts',len(C),'area',int(sum(u*v for _,u,v in C)))
 print(Counter([C[F[i][0]][0] for i in fi]))
 pickle.dump((verts,weights,F,C,B),open('form.bin','wb'))
clean()
