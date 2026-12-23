"""python eye/dry.py: runs pour.py and veil.py on the laptop with a make-believe Blender, so that slips in the code show before a job waits in the queue. Prints what the camera meets on its way."""
import sys, types
from unittest.mock import MagicMock
sys.path[:0]=["src","eye"]
for n in ("bpy","mathutils","bmesh","bpy_extras","mathutils.bvhtree","mathutils.noise"): sys.modules[n]=MagicMock()
import numpy as np, lib, look
got={}
def mesh(name,v,f,*a,**k): got[name]=(np.asarray(v,float).reshape(-1,3),np.asarray(k.get("loc",(0,0,0)),float)); return MagicMock()
lib.mesh=mesh; lib.G=lambda *a,**k: MagicMock(); look.keys=lambda *a,**k: None
if not isinstance(getattr(look,"noise",None),types.FunctionType): look.noise=lambda p,o=1: np.sin(p).sum(1)*.2
import pour; pour.G=lib.G; pour.mesh=mesh; pour.world7_gold=lambda g: MagicMock(); pour.S=MagicMock()

def ico(n):
    m=4000; i=np.arange(m)+.5; z=1-2*i/m; a=i*2.399963; r=np.sqrt(1-z*z); return np.stack([r*np.cos(a),r*np.sin(a),z],1), np.zeros((4,3),int)
pour.ico=ico; pour.area=lambda *a,**k: MagicMock()
import veil; veil.G=lib.G; veil.mesh=mesh; veil.S=MagicMock()
h=pour.build("rough"); pour.animate(h,3420,3440); veil.build(); veil.animate(3380,3450)
import path as w
P=np.array([w.pour(t)["m"][:3,3]-w.OP for t in np.arange(56.95,58.5,.02)])
for n,(v,l) in got.items():
    if n.startswith(("eye_throat","eye_ribbons","eye_heart","eye_curtain", "eye_threads")):
        v=v+(l-w.OP if np.abs(l).sum() else pour.HEART); v=v[::max(1,len(v)//60000)]; d=np.array([np.linalg.norm(v-p,axis=1).min() for p in P]); print(f"{n:22s} nearest {d.min():.2f} at {56.95+.02*d.argmin():.2f} s, box {np.round(v.min(0),1)} {np.round(v.max(0),1)}")
