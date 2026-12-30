import os,glob,numpy as np
from scipy.spatial import cKDTree
os.chdir('/path/to/kite')
for f in sorted(glob.glob('check/*_reference.npy')):
 a,b=np.load(f),np.load(f.replace('reference','reimport'))
 s=max(cKDTree(a).query(b)[0].max(),cKDTree(b).query(a)[0].max())
 print(os.path.basename(f),'max error (mm)',round(s*1000,5));assert s<.00001
