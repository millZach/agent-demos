import random,time
from collections import Counter
from mathutils.bvhtree import BVHTree
import bpy
exec(open('build.py').read())
arm_code=open('animate.py').read().split('walkact=action')[0]
arm_code=arm_code.replace('[51.45,123,206][j]+(i-1)*[-.05,.61,.21][j]', 'bend[j]+(i-1)*diff[j]').replace('(i-1)*[.026,.028,.063][j]','(i-1)*widen[j]')
arm_code=arm_code.replace('D*[.687,.84,-.158][j]+U*[.436,.561,.626][j]+Z*[.735,-.282,-.776][j]','D*td[j]+U*tu[j]+Z*tz[j]')
exec(arm_code)
verts,weights,F,C,B=pickle.load(open('form.bin','rb'))
idx=np.where((verts[:,0]>113)&(verts[:,2]>397)&(verts[:,2]<566)&(verts[:,1]<636))[0]
p3=(verts[idx]-[0,662,674])*[1,1,-1]*scl
idxmap={q:i for i,q in enumerate(idx)}
skinA={}
for i,q in enumerate(idx):
 for n,val in weights[q].items():skinA.setdefault(n,[]).append((i,val))
skinA={n:(np.array([v[0] for v in li]),np.array([v[1] for v in li]).reshape(-1,1)) for n,li in skinA.items()}
parts={}
for c,f,uv in F:
 if 18<=c<=29 and all(i in idxmap for i in f):
  for j in range(2,len(f)):
   parts.setdefault(c,[]).append([idxmap[i] for i in [f[0],f[j-1],f[j]]])
print({k:(C[k][0],len(v)) for k,v in parts.items()})
tri=[f for c in parts for f in parts[c]]
cc=np.array([c for c in parts for f in parts[c]])
triarr=np.array(tri);p0=p3[triarr].mean(axis=1)
label=np.array([0 if c<22 else c//2-10 for c in cc])
for n in B:place(n,rot())
D=np.array([-.78,-.625,0]); Z=np.array([0,0,1]); U=np.array([.625,-.78,0])
def eval_pose(k=1,spread=.0,pr=False):
 digits(1,spread,k,0)
 P=np.zeros_like(p3)
 for n,(p,w) in skinA.items():P[p]+=((p3[p]-np.asarray(head0[n]))@np.asarray(world[n].to_matrix()).T+np.asarray(joint[n]))*w
 tree=BVHTree.FromPolygons(P.tolist(),tri,all_triangles=True)
 pairs=np.asarray(tree.overlap(tree))
 a,b=pairs[pairs[:,0]<pairs[:,1]].T
 filt=(label[a]!=label[b]) & (np.linalg.norm(p0[a]-p0[b],axis=1)>.079)
 a,b=a[filt],b[filt]
 if pr:
  print('collide',len(a),Counter(zip(cc[a].tolist(),cc[b].tolist())))
  print('at',[(c,np.round(((P[triarr[a[cc[b]==c]]].mean((0,1))-np.array(head0['Palm.L']))@np.stack([U,D,Z]).T)/scl,2)) for c in set(cc[b])])
 return len(a)
def evaluate(v,pr=False):
 global td,tu,tz,bend,diff,widen
 bend,diff,widen,td,tu,tz=np.split(v,6)
 return eval_pose(pr=pr)
rng=np.random.default_rng(28)
v=np.array([55,136,209,2,2,4,.013,.013,.013,.86,.95,.04,.385,.43,.66,.42,-.21,-.86])
print('starting',v,evaluate(v,True),flush=True)

v=np.array([51.45,123,206,-.05,.61,.21,.026,.028,.063,.687,.84,-.158,.436,.561,.626,.735,-.282,-.776])
evaluate(v,True)
best=12.
for i,n in enumerate([3.,4,5,3,3,3,.025,.045,.085,.12,.09,.22,.12,.12,.12,.15,.13,.11]):
 for k in [1,-1,2,-2,3,-3,.66,-.66,1.5,-1.5]:
  vv=v.copy();vv[i]+=n*k
  if evaluate(vv)==0:
   if sum(eval_pose(p,(1-p)*.64) for p in [.93,.96,.98,.995])==0:
    print('success',i,round(k,3),'becomes',round(vv[i],4))
    break
