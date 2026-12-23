"""The gesture in the film's picture, as numbers: python hand/_path.py [from to step], for example 5.4 6.3 .0333 = every film frame.
px = how far the tip of f1 moves in the picture since the line before, jerk = how much that step changed (a jump shows as a single large one)."""
import sys, math, numpy as np
sys.path.insert(0,'hand'); from _eye import *; import gesture as G, late
def base(te):
    """body values without the take's own raise"""
    k=plan.HAND_UP; plan.HAND_UP=[(-12,0),(26,0)]
    try: return path.body(te)["values"]
    finally: plan.HAND_UP=k
last=None; a_=[float(x) for x in sys.argv[1:4]] or [1.2,6.65,.1]; was=stp=None; worst=(0,0)
for t in np.arange(*a_):
    te=t-.27; v=G.raised(base(te),te); I=M.info({k:x for k,x in v.items() if k in S.STAND})["R"]; j=M.joints(I); R=I["Rf"]@S.rot(I["z0"],I["t"])@I["Rs"]; fore=S.unit(j["wrist"][0]-j["elbow"][0]); ang=math.degrees(math.acos(np.clip(fore@(R@S.Z_H),-1,1)))
    p={n:cam(world(j[n][-1:],te),t)[0] for n in ("wrist","t1","f1","f2","t2")}; step=0 if last is None else np.linalg.norm(j["f1"][-1]-last)/a_[2]/100; last=j["f1"][-1]
    xy=np.array(p["f1"][:2]); new=None if was is None or p["f1"][2]<.05 else xy-was; jerk=0 if new is None or stp is None else float(np.linalg.norm(new-stp)); px=0 if new is None else float(np.linalg.norm(new)); worst=max(worst,(jerk,t)); was,stp=xy,new
    print(f"{t:5.2f} te {te:4.2f}", " ".join(f"{n} ({q[0]:5.0f},{q[1]:5.0f})" if 5e-2<q[2] and abs(q[0])<9999 else f"{n} (behind)" for n,q in p.items()), f"{p['wrist'][2]*100:4.0f} cm  wrist bend {ang:3.0f} twist {I['t']:4.0f} tip {step:4.1f} m/s  {px:4.0f} px  jerk {jerk:4.0f}")

print(f"largest change of step {worst[0]:.0f} px at {worst[1]:.2f} s")
