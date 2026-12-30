import numpy as np
import clearparams as cp
cp.setup()
for f in [18,50,51,34]:
 for d in [-3,0,2,4,6,8,10,12,14]:
  v=cp.evaluate(f,{'Thumb1':[0,0,d]})
  print(f,d,*np.round(v[4:6],2))
