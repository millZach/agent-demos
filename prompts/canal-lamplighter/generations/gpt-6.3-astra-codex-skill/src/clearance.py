from validate import *
from scipy.spatial import cKDTree
dominant=np.array(names)[joints[np.arange(len(joints)),np.argmax(wt,axis=1)]]
first=xyz*1000/2.2;orig=794-first[:,1];x=first[:,0]
get=lambda prefix: np.char.startswith(dominant,prefix)
pants=(get('Thigh')|get('Shin'))&(orig<655)
front=get('Hem.Front')|get('Drape')
sel=(orig>390)&front
print('frame', 'min knee', 'hem vs front knee side')
for f in range(1,13):
 p=world('Walk',f)*1000/2.2
 kd=cKDTree(p[pants])
 head='f %2d '%f
 for h in [421,464,502,536,559,566.5]:
  M=sel&(abs(orig-h)<1.8)
  ds=kd.query(p[M])[0]
  head+=f'{h:5g}={ds.min():4.1f}/{p[M,2].max():4.0f} '
 print(head,'knee',p[pants,2].max().round(1))

