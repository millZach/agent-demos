import os,sys
sys.path.insert(0,os.path.dirname(__file__))
from finish import *
clean();low();rig=attach();walk(rig,1.)
sc=bpy.context.scene
o=next(iter(parts.values())).ob
def transform(b):return b.matrix@b.bone.matrix_local.inverted()
for i in range(33):
 sc.frame_set(i+1)
 mats=dance(i/32)
 pb=rig.pose.bones
 def err(b):return max(abs(a-c) for x,y in zip(mats[b.name],transform(b)) for a,c in zip(x,y))
 worst=max(pb,key=err)
 eo=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
 q=np.array([v.co[:] for v in eo.data.vertices])
 tags=np.array(next(iter(parts.values())).tags)
 print('%02d   %s   %.7f  '%(i+1,worst.name,err(worst)), 'toe heights', [round(float(q[(tags[:,0]==a)&(tags[:,1]>14),2].min()),4) for a in [1,-1,2,-2]],'shoulder',pb['UpperArm.L'].head,'wrist',pb['Hand.L'].head,'tail %.3f'%q[(tags[:,0]==0)&(tags[:,1]>16),2].min())
