"""Laces her hands: every finger goes between two fingers of the other hand and lies over its back. -> clasp.json, read by take.py laced(a). About 60 s, numpy and scipy only.
  ./W -p -m 1 -t 2 src/woman/clasp.py
a = how far both hands point down (0 = palms flat up, 60 = palms nearly together). Solved for 24, 32, 46, 60 and 72 degrees, each from its neighbour, so that one can go from one to the other without a finger changing its place.
Bones are rods with the thickness of the real fingers, the skin between the fingers is a row of balls. What decides is the measurement on the real skin afterwards (movecheck.py: hands): at most 2 to 3 mm of pressed skin.
Start: the hands lie apart by little (DX) and the fingers are thin, then both grow. Without that a finger slips to the wrong side."""
import json, os, sys
sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Ro
from woman import pose
HR, MIR, S = pose.HR, pose.MIR, pose.SIZE; DX, PADH = .022, .004; DXN, WK = [DX], [1.]
FN = ["mc1", "pp1", "dp1"] + [a + i for i in "2345" for a in ("pp", "mp", "dp")]; ALL = FN + ["mc2", "mc3", "mc4", "mc5"]
RAD = {"mc1": 11.0, "pp1": 9.6, "dp1": 8.0, "pp2": 8.6, "mp2": 7.6, "dp2": 6.5, "pp3": 8.7, "mp3": 7.7, "dp3": 6.6, "pp4": 8.2, "mp4": 7.3, "dp4": 6.2, "pp5": 7.3, "mp5": 6.4, "dp5": 5.6, "mc2": 5.5, "mc3": 5.5, "mc4": 5.0, "mc5": 4.5}
PAR = [("mc1", 0), ("mc1", 1), ("pp1", 0), ("dp1", 0)] + [(b + i, k) for i in "2345" for b, k in (("pp", 0), ("pp", 1), ("mp", 0), ("dp", 0))]; NP = 6 + len(PAR)


def prior(a):
    tot=2*a+4; mcp=max(a-23,4); pip=.74*(tot-mcp); dip=.26*(tot-mcp)
    return pose.fingers(i=(mcp,12,pip,dip),m=(mcp,3,pip,dip),r=(mcp,-7,pip,dip),p=(mcp+4,-17,pip,dip),t=(6,2,0,14,12))
DX=float(os.environ.get("DX",".024")); DXN=[DX]; WK=[1.]


def base(a,dx=None,side="R"):
    dx=DXN[0]
    r=np.radians(a); y=np.array([-np.cos(r),0,-np.sin(r)]); z=np.array([np.sin(r),0,-np.cos(r)]); R=pose.frame(y,z); kn=np.mean([HR.fingers(prior(a))[f"pp{i}"][:3,3] for i in "2345"],0); off=.0045 if side=="R" else -.0045
    if side=="L": R=np.diag([-1.,1,1])@R@np.diag([-1.,1,1]); return pose.mat(R,np.array([-dx,off,0])-R@(kn*[-1,1,1]))
    return pose.mat(R,np.array([dx,off,0])-R@kn)


def put(a,s,x):
    H=base(a,side=s).copy(); H[:3,3]+=x[:3]*1e-3; H[:3,:3]=H[:3,:3]@Ro.from_rotvec(x[3:6],degrees=True).as_matrix(); f={k:list(v) for k,v in prior(a).items()}
    for (b,i),v in zip(PAR,x[6:]): f[b][i]+=v
    return H,{k:tuple(v) for k,v in f.items()}


def bones(H,f,s):
    if s=="L": b=HR.fingers(f,MIR@H@MIR); return {q:MIR@m@MIR for q,m in b.items()}
    return HR.fingers(f,H)


def rods(b,qs,n=6):
    P,Rr,I=[],[],[]
    for q in qs:
        m=b[q]; e=HR.length[q]-(.0066 if q[0]=="d" else 0)
        for t in np.linspace(0,1,n): P.append(m[:3,3]+m[:3,1]*e*t-m[:3,2]*.001); Rr.append(RAD[q]*S*.93e-3); I.append(int(q[2]))
    return np.array(P),np.array(Rr),np.array(I)


def pads(b): return np.array([b[f"dp{i}"][:3,3]+b[f"dp{i}"][:3,1]*(HR.length[f"dp{i}"]-.0095)-b[f"dp{i}"][:3,2]*.0060 for i in "12345"])


def cost(X, a, X0=None, k_=1.):
    o=[]; bb={}
    for k,s in enumerate("RL"):
        x=X[k*NP:(k+1)*NP]; H,f=put(a,s,x); bb[s]=bones(H,f,s); w=np.full(len(PAR),1/11.); 
        for j,(b_,i_) in enumerate(PAR):
            if b_[:2]=="pp" and i_==1: w[j]=1/9.
            if b_[2]=="1": w[j]=1/16.
        o+=[x[:1]/3,x[1:2]/5,x[2:3]/6,x[3:6]/7,x[6:]*w]
        o.append([(f["dp"+i][0]-.38*f["mp"+i][0])/9 for i in "2345"]); fl=[f["pp"+i][0] for i in "2345"]; o.append(np.diff(fl)/9); fl=[f["mp"+i][0] for i in "2345"]; o.append(np.diff(fl)/10); o.append([min(f[q+i][0]-lo,0)*.4 for i in "2345" for q,lo in (("mp",6),("dp",2),("pp",-8))])
        P,Rr,I=rods(bb[s],FN)
        for i in range(2,5):
            A,C=P[I==i],P[I==i+1]; d=np.linalg.norm(A[:,None]-C[None],axis=2)-(Rr[I==i][:,None]+Rr[I==i+1][None])*.95; o.append(np.minimum(d[6:,6:].min(1),0)*350)
        A=P[I==1][6:]; C=P[I==2]; d=np.linalg.norm(A[:,None]-C[None],axis=2)-(Rr[I==1][6:,None]+Rr[I==2][None])*.95; o.append(np.minimum(d.min(1),0)*350)
    o.append((X[1]-0*X[1+NP],)); o.append(((X[2]-X[2+NP])/3,(X[0]+X[NP])/3))
    WB={}
    for s in "RL":                                                                  # the skin between two fingers reaches nearly to the middle of the first joint
        P=[]
        for i in "234":
            A,C=bb[s]["pp"+i],bb[s]["pp"+str(int(i)+1)]
            for t in (0,.2,.40): P.append((A[:3,3]+A[:3,1]*HR.length["pp"+i]*t+C[:3,3]+C[:3,1]*HR.length["pp"+str(int(i)+1)]*t)/2)
        WB[s]=np.array(P)
    PR,RR,IR=rods(bb["R"],ALL); PL,RL,IL=rods(bb["L"],ALL)
    d=np.linalg.norm(PR[:,None]-PL[None],axis=2)-(RR[:,None]+RL[None])*k_; o+=[np.minimum(d.min(1),0)*600,np.minimum(d.min(0),0)*600]
    for P_,R_,W_ in ((PR,RR,WB["L"]),(PL,RL,WB["R"])): e=np.linalg.norm(P_[:,None]-W_[None],axis=2)-R_[:,None]*WK[0]-.0055*WK[0]; o.append(np.minimum(e.min(0),0)*600)
    for s,q in (("R","L"),("L","R")):                                                    # the pads of the fingers lie on the back of the other hand
        p=pads(bb[s])[1:]; M=bb[q]["hand"]; Q=(p-M[:3,3])@M[:3,:3]; o.append((Q[:,2]-PADH)*220); o.append(np.maximum(Q[:,1]-.080*S,0)*150); o.append((np.maximum(Q[:,0]-.027,0)+np.minimum(Q[:,0]+.024,0))*160)
    tR,tL=pads(bb["R"])[0],pads(bb["L"])[0]; o.append(((tR[1]-tL[1]-.0)*60,(tR[2]-tL[2]-.016)*90,(tR[0]-tL[0]-.004)*60))                                                       # thumbs beside each other
    if X0 is not None: o.append((X-X0)*.10)
    return np.concatenate([np.ravel(q) for q in o])


def main(path):
    solve = lambda X, a, X0, k: least_squares(cost, X, args=(a, X0, k), max_nfev=8, x_scale="jac").x; X = np.zeros(2 * NP); d = {}
    for k, dx, wk in ((.5, .015, 0.), (.7, .017, .3), (.85, (.017 + DX) / 2, .6), (.95, DX, .85), (1., DX, 1.)): DXN[0], WK[0] = dx, wk; X = solve(X, 46., None, k)
    d[46] = X
    for L in ((32, 24), (60, 72)):
        Y = X
        for a in L: Y = d[a] = solve(Y, float(a), Y, 1.)
    A = sorted(d); o = dict(a=[float(a) for a in A], pR=[], pL=[], RR=[], RL=[], fR={}, fL={})
    for a in A:
        H = {s: put(float(a), s, d[a][k * NP:(k + 1) * NP]) for k, s in enumerate("RL")}; m = (H["R"][0][:3, 3] + H["L"][0][:3, 3]) / 2; print(a, {s: {q: [round(v) for v in H[s][1][q][:2]] for q in FN if q[0] != "d"} for s in "RL"})
        for s in "RL":
            o["p" + s].append((H[s][0][:3, 3] - m).tolist()); M = np.eye(4); M[:3, :3] = H[s][0][:3, :3]; o["R" + s].append(M.tolist())
            for k, v in H[s][1].items(): o["f" + s].setdefault(k, []).append([float(q) for q in v])
    with open(path + ".new", "w") as f: json.dump(o, f)
    os.replace(path + ".new", path)


if __name__ == "__main__": main(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)) + "/clasp.json")
