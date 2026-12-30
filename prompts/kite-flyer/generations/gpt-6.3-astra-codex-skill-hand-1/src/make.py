import os,sys
sys.dont_write_bytecode=True
sys.path.insert(0,os.getcwd())
from core import *
from head import *
init()
bone('Root',(0,0,752),(0,0,700))
bone('Pelvis',(0,0,339),(0,0,288),'Root')
bone('Spine',(0,0,288),(0,0,215),'Pelvis')
bone('Chest',(0,0,215),(0,0,130),'Spine')
bone('Neck',(0,0,130),(0,2,94),'Chest')
bone('Head',(0,2,94),(0,2,39),'Neck')
face()
hair()
from top import *
armature()
tee()
jacket()
collar()
arms()
from lower import *
legbones()
pants()
pockets()
belt()
spool()
pouch()
footwear()
arm=rig()
from motion import *
animate(arm)
from stance import stance
stance(arm)
if 'delivery' in sys.argv:
 from delivery import deliver
 deliver(arm,'final/kite' if 'final' in sys.argv else 'test/candidate')
else:export(save=True)
