import glcheck as gl
from scipy.spatial import cKDTree
import numpy as np
gl.extract()
joint=np.array(gl.rig['joints'])[gl.joi[np.arange(len(gl.joi)),gl.wts.argmax(1)]]
masks=[]
for item,side in [('Reel','R'),('Pouch','L')]:
 ma=joint==gl.names[item]
 mb=np.isin(joint,[i for k,i in gl.names.items() if k.endswith('.'+side) and k.split('.')[0] not in ('Toe','Shin','Foot','Thigh','Clavicle')])
 masks.append((item,ma,mb))
mins=[1e6,1e6]
for f in np.arange(1,25,.25):
 pts,n=gl.evaluate('Walk',f)
 for k,(item,ma,mb) in enumerate(masks):
  a,b=pts[ma],pts[mb]
  d,j=cKDTree(a).query(b)
  x=d.argmin()
  if d[x]<mins[k]:
   mins[k]=d[x]
   print(item,f, np.round(2.46*d[x],2),'mm',a[j[x]].round(2),b[x].round(2))
