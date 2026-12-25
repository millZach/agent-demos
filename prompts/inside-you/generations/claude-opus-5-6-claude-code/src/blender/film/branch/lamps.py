"""where the lamps stand against the membranes, by time: nm inside the inner membrane field and the outer one. python lamps.py"""
import sys, json; R="/root/work/insideyou"; sys.path[:0]=[R+"/film/branch", R+"/film"]; import numpy as np, path, over, re, ast
s=open(R+"/lead/look.py").read(); i=s.index("DETAIL = "); D=eval(s[i+9:s.index("}", i)+1]); G=R+"/film/branch/out/g"; M=json.load(open(G+"/meta.json")); I=np.load(G+"/inner.npy",mmap_mode="r"); B=np.load(G+"/body.npy",mmap_mode="r"); lo=np.array(M["lo"]); C=np.array([800.,60,20])
def f(F,p): i=np.round((p*100+C-lo)/M["h"]).astype(int); return float(F[tuple(i)]) if (i>=0).all() and (i<np.array(F.shape)).all() else 999.
for t in np.arange(21.0,26.3,1/24):
    c=path.camera(t); v=np.array(c["target"])-c["pos"]; d=c["d"]; v=v/np.linalg.norm(v); r=np.cross(v,[0,0,1.]); r/=np.linalg.norm(r); u=np.cross(r,v); o=[]
    for k,(w,wide,p,_) in D.items(): q=np.array(c["target"])+(r*w[0]+u*w[1]-v*w[2])*d*.56; o.append("%s y%+.2f in %4.0f out %5.0f"%(k,q[1],f(I,q),f(B,q)))
    n=round(t*24); 
    if n%6==0 or 530<n<546: print(n,"%.2f"%t," | ".join(o))
