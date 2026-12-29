from play import *
from scipy.spatial import ConvexHull
def chk(d,s):
 def geo(n):return next(v['verts']for name,v in d[1].items()if name[:2]==n)
 a=geo('16');b=geo(s);hull=ConvexHull(a)
 eq=hull.equations
 w=(b@eq[:,:3].T+eq[:,3]).max(axis=1);return min(w),b[w.argmin(0)]
if __name__=='__main__':
 for i in range(32):
  d=deform(walk(i/32))
  for m in ['09','10']:
   p,b=chk(d,m)
   if p<3:print(i,m,round(p.item(),1),np.around(b,1))
