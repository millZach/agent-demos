import sys; sys.path[:0]=["/root/work/wideopen/src","/root/work/wideopen/people"]
import numpy as np, eyes, cast
from body import IX
for t in (58.2,58.6,59,59.5,60,60.5,61,61.5,62,62.4,62.8,63.2,63.6,64,64.5,65,65.4,65.8,66.3,66.8,67.3,68):
    e=eyes.eye(t); print(t, "pos", np.round(e["pos"],2), "yaw %.0f pitch %.0f hfov %.0f"%(e["yaw"],e["pitch"],e["hfov"]), " ".join(f"{k}:({w[0]:.2f},{w[1]:.2f},{w[2]:.2f})" for k in (2,9,3) for w in [ (lambda W:(W[IX['head']][:3,:3]@np.array([0,0,1.55])+W[IX['head']][:3,3]))(cast.world(k,t)) ]))
