"""Discard covered interiors, not changing the silhouettes or the deformation loops."""
from core import *
from mathutils.bvhtree import BVHTree
def prune():
 points=[];faces=[];base={}
 for m in (head,hair,gear,body):
  b=len(points);base[m]=b;points.extend(m.p);faces.extend([[b+i for i in f] for f in m.f])
 tree=BVHTree.FromPolygons([p.tolist() for p in points],faces)
 cnt=64
 angles=[Vector([sqrt(1-z*z)*cos(t),sqrt(1-z*z)*sin(t),z]) for i in range(cnt) for z,t in [((i+.5)*2/cnt-1,2*pi*i*.6180339887)]]
 def check(p):
  v=Vector(p)
  for d in angles:
   if tree.ray_cast(v+d*.055,d)[0] is None:return True
  return False
 for m in (hair,out):
  hidden=set()
  for i,p in enumerate(m.p):
   x,y,z=p
   if z<93 and m in [hair,out]:pass
   elif m==out and 117<z<272 and abs(x)<77:pass
   elif m==gear and 281<z<375:pass
   elif m==body and 110<z<278 and abs(x)<80:pass
   elif m==out and 643<z<737:pass
   else:continue
   if not check(p):hidden.add(i)
  old=0;fs=[];uvs=[]
  for f in m.f:
   drop=all(i in hidden for i in f) and not check(sum((m.p[i] for i in f))/len(f))
   if not drop:
    fs.append(f);uvs.extend(m.uv[old:old+len(f)])
   old+=len(f)
  print('pruned',m.name,sum(len(f)-2 for f in m.f)-sum(len(f)-2 for f in fs))
  ids=sorted(set(i for f in fs for i in f));mp={k:i for i,k in enumerate(ids)}
  m.p=[m.p[i] for i in ids];m.w=[m.w[i] for i in ids];m.f=[[mp[i] for i in f] for f in fs];m.uv=uvs
