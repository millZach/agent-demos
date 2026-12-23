import numpy as np, sys
D=np.load("out/face/stranger.npz"); sys.path[:0]=["face","src"]
import shape, muscles
V=D["skin_v"]/1.0
print("skin",V.min(0).round(0),V.max(0).round(0))
z=V[:,2]
for a,b in ((-15,-20),(-20,-25),(-25,-30),(-30,-35),(-35,-40),(-40,-45),(-45,-50)):
    m=(z<a)&(z>=b)&(V[:,0]>50); h,e=np.histogram(V[m,0],bins=np.arange(50,92,3)); y=[V[m&(V[:,0]>=q)&(V[:,0]<q+3),1] for q in e[:-1]]
    print(a,b," ".join(f"{int(q)}:{len(k)}({k.min():.0f}..{k.max():.0f})" if len(k) else f"{int(q)}:0" for q,k in zip(e,y)))
for s in ("hair","beard","down"):
    P=D[f"h_{s}_p"]; r=P[:,0]; m=(np.abs(r[:,0])>64)&(r[:,2]<-15)&(r[:,2]>-48); print(s,"roots near the lobe",m.sum(), "x",r[m,0].min().round() if m.any() else "", "y", (r[m,1].min().round(),r[m,1].max().round()) if m.any() else "")
