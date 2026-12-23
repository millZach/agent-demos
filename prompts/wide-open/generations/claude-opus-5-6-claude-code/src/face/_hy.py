import numpy as np, sys
sys.path[:0]=["face","src"]
import shape, hair
h=shape.head("stranger"); r=shape.mesh(h,1.6,2.4,2); v=r["sym"]; an=np.degrees(np.arctan2(np.abs(v[:,0]),v[:,1]+60)); rim=np.interp(an,*hair.LINE["stranger"])
for a in (3,20,40,55,65,75):
    m=(abs(an-a)<3)&(abs(v[:,2]-rim)<4); print("angle",a,"hairline z",rim[m].mean().round(1),"y",v[m,1].mean().round(1),"x",abs(v[m,0]).mean().round(1))
print("top of the skull z",v[:,2].max().round(1),"at y",v[v[:,2].argmax(),1].round(1))
