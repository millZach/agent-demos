import numpy as np
import clearparams as c
c.setup()
c.ids.extend([(np.unique(y),c.faces[np.all(np.isin(c.faces,x),axis=1)]) for x,y in c.ids[4:]])
for f in np.r_[np.arange(16.5,19.1,.25),np.arange(31,37.1,.25),np.arange(49,51.6,.25)]:
 p,_=c.gl.evaluate('Hands',f)
 vals=[c.test(*row,p) for row in c.ids]
 print('%4.2f'%f,*['%5.2f'%v for v in vals])
