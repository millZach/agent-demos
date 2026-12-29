import os,sys
sys.path.insert(0,os.path.dirname(__file__))
from studio import *
from forms import *
clean();trunk()
clay=mat('clay',(.48,.45,.425))
for c in parts.values():
 c.ob.data.materials.append(clay)
setup(ground=False);render('lower',(-.25,.07,-5),(0,0,.21),4.35,(940,830));render('arm',(4,-1,2),(.97,-.5,.45),1.8,(640,480));render('leg',(4,-1,2),(1.2,.85,.26),2,(640,550))
