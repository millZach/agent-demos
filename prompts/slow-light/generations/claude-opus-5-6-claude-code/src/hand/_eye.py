import sys, math, time, numpy as np
t0=time.time(); sys.path[:0]=['take','src']; import path, plan
sys.path.insert(0,'hand'); import motion as M
S=M.S
MINE = "--theirs" not in sys.argv                                                       # without the take's own raise and pool arms, as it will be when path.body calls arms.film
if MINE:
    plan.HAND_UP=[(-12,0),(26,0)]; _old=path.mixed; path.mixed=lambda a,b,k: a if isinstance(b,dict) and b.get("curl")==.75 and b.get("spread")==.55 else _old(a,b,k)
def cam(P,t):
    """points in metres (world) -> pixels in the film's picture at time t"""
    C=path.matrix(t); q=(np.atleast_2d(P)-C[:3,3])@C[:3,:3]; z=-q[:,2]; return np.stack([960+960*q[:,0]/z,540-960*q[:,1]/z,z],1)
def world(P,te):
    b=path.body(te); h=math.radians(b["heading"]); c,s=math.cos(h),math.sin(h); P=np.atleast_2d(P)*.01; return np.stack([P[:,0]*c+P[:,1]*s,-P[:,0]*s+P[:,1]*c,P[:,2]],1)+np.array(b["at"])
if __name__=="__main__":
    for t in (1.0,1.5,2.0,2.5,3.0,3.5,4.0,4.5,5.0,5.5,6.0):
        e,y,a,r=path.eye(t); te=t-.25; b=path.body(te); v=b["values"]; I=M.info({k:x for k,x in v.items() if k in M.S.STAND})["R"]; j=M.joints(I); w=cam(world(j["wrist"],te),t)[0]; f=cam(world(j["f1"][-1:],te),t)[0]; R=I["Rf"]@S.rot(I["z0"],I["t"])@I["Rs"]; fore=S.unit(j["wrist"][0]-j["elbow"][0]); ang=math.degrees(math.acos(np.clip(fore@(R@S.Z_H),-1,1)))
        print(f"{t:4.1f} eye {e.round(2)} yaw {y:5.1f} tilt {a:5.1f} roll {r:4.1f} heading {b['heading']:5.1f}  wrist {np.round(v['hand_R'],1)} px {w.round(0)} f1 tip {f.round(0)} wrist bend {ang:3.0f}")
    print(round(time.time()-t0,1),"s")
