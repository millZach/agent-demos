import os,sys
sys.path.insert(0,os.path.dirname(__file__))
from finish import *
from face import *
model();importkeys();setup(clay=False,samples=12)
for i,(a,b) in enumerate(((1.,1.),(.59,.36),(1.,0.),(.80,.92))):
 wink(a,b);render('emote%d'%i,(.05 if i!=2 else 2.6,-7.,1.63),(0,-1.442,1.36),2.99,(760,493))
wink(1.,.5);render('emoteside',(6.,-2.54,1.137),(.78,-1.392,1.36),1.91,(628,515))
