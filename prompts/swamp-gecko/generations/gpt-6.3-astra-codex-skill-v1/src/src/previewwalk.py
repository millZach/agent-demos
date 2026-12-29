import os,sys
sys.path.insert(0,os.path.dirname(__file__))
from finish import *
import mathutils
model(True)
sc=setup(clay=False,samples=6)
cam=sys.argv[-1]
for i in range(0,32,3):
 sc.frame_set(i+1)
 f='step%s%02d'%(cam,i)
 if cam=='rear':
  render(f,(-.3,6.98,4.3),(0,.29,.87),6.43,(384,304))
 elif cam=='front':
  render(f,(1.53,-7.3,3.62),(0,.013,.64),4.84,(400,328))
 else:
  render(f,(7,-1.2,2.1),(0,.580,1.),6.2,(480,252))
