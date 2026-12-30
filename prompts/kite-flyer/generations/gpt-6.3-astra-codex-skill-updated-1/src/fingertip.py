import numpy as np
from collections import defaultdict
def smooth(H,p,f,uv,w):
 q=p.copy();q[:,2]=752-q[:,2]
 selected=np.zeros(len(f),'bool')
 for finger in ('Thumb','Index','Middle','Ring','Little'):
  h,t,_=H['bones'][finger+'3'];ax=t-h
  d=(q-h)@ax/(ax@ax)
  selected|=(d[f].mean(1)>(.95 if finger=='Thumb' else .875))&(H['weights'][finger+'3'][f].mean(1)>.55)
 point=p.tolist();faces=[];tex=[];W=w.copy()
 centers=p[f].mean(1)
 edges={};near=defaultdict(list);nearby=defaultdict(set)
 def edge(a,b):return tuple(sorted((a,b)))
 for j,vs in enumerate(f):
  for a,b in zip(vs,np.roll(vs,-1)):
   near[edge(a,b)].append(j);nearby[a].add(b);nearby[b].add(a)
 def add(pos,ids):
  point.append(pos);ww=defaultdict(float)
  for i in ids:
   for k,v in w[i].items():ww[k]+=v/len(ids)
  W.append(dict(sorted(ww.items(),key=lambda j:-j[1])[:4]));return len(point)-1
 for j in np.nonzero(selected)[0]:
  for a,b in zip(f[j],np.roll(f[j],-1)):
   k=edge(a,b)
   if k not in edges:edges[k]=add((p[a]+p[b]+centers[near[k]].sum(0))*.25,[a,b])
 for a in set(i for key in edges for i in key):
  ring=list(nearby[a]);facets=list({j for i in ring for j in near[edge(a,i)]})
  point[a]=(.5*p[a]+.5*(centers[facets].mean(0)+p[ring].mean(0)+(len(ring)-2)*p[a])/len(ring))
 for j,(vs,st) in enumerate(zip(f,uv)):
  mid=[edges.get(edge(a,b)) for a,b in zip(vs,np.roll(vs,-1))]
  u=(st+np.roll(st,-1,axis=0))*.5
  if selected[j]:
   c=add(centers[j],vs)
   for i in range(4):
    faces.append([vs[i],mid[i],c,mid[i-1]]);tex.append([st[i],u[i],st.mean(0),u[i-1]])
  else:
   F=[];U=[]
   for i in range(4):
    F.append(vs[i]);U.append(st[i])
    if mid[i] is not None:F.append(mid[i]);U.append(u[i])
   faces.append(F);tex.append(U)
 return np.asarray(point),faces,tex,W
