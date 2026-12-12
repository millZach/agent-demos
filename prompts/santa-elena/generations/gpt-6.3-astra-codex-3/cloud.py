"""Tileable density field for the ray-marched storm front."""
from pathlib import Path
from scipy.ndimage import map_coordinates
import numpy as np
from scipy.spatial import cKDTree
rng=np.random.default_rng(21035)
n=96
p=np.stack(np.mgrid[:n,:n,:n]).astype('f')/n
def value(size,co=p):
    return map_coordinates(rng.standard_normal((size,)*3).astype('f'),co*size,mode='grid-wrap',order=3)
def puff(q,points):
    d,index=cKDTree(rng.random((points**3,3)),boxsize=1.).query(q.reshape(3,-1).T%1.)
    d=d.reshape((n,)*3)*points
    return np.maximum(0.,1.04-d)
warp=p+.026*np.stack([value(4)+.46*value(9) for _ in range(3)])
h=.383*puff(warp,5)+.168*puff(warp,11)+.095*puff(warp,22)+.052*puff(warp,42)
h+=.106*value(3)+.059*value(6,warp)+.037*value(12,warp)+.026*value(26)+.012*value(48)
field=np.clip(128+278*(h-np.mean(h)),0,255).astype('u1')
print(field.std(),np.percentile(field,[5,50,95]))
Path('film/vapor.bin').write_bytes(field.tobytes())
