import sys, math, types
sys.path[:0]=["face","src"]
import numpy as np
for m in ("bpy","mathutils","look","build"): sys.modules[m]=types.ModuleType(m)
sys.modules["build"].G=sys.modules["build"].material=None
import manbody, acting, eyes, clock
for t in [float(x) for x in sys.argv[1].split(",")]:
    M=manbody.frame(t); C=manbody.frame(t,"chest"); H=M[:3,3]; e=np.array(eyes.eye(t)["m"],float)[:3,3]; f=M[:3,1]; az=lambda v: math.degrees(math.atan2(v[0],v[1])); el=lambda v: math.degrees(math.asin(v[2]/np.linalg.norm(v)))
    g=acting.target(t)-H; print("%.2f his head %s us %s | face %4.0f/%3.0f  to us %4.0f/%3.0f  chest %4.0f  eyes to %4.0f/%3.0f  healer %4.0f | beat %.2f"%(t,H.round(2),e.round(2),az(f),el(f),az(e-H),el(e-H),az(C[:3,1]),az(g),el(g),az(np.array([0,3.7,1.6])-H),(t/clock.MUSIC)%1))
