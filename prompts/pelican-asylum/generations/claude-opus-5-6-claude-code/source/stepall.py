"""every picture against its neighbours. change: patches that change far more INTO this picture than around it (a light or part switching on or off).
blip: patches where this picture is off from BOTH neighbours while those agree. Composed pictures would hide the raw passes, so the finished film is read."""
import subprocess, sys, numpy as np
from concurrent.futures import ThreadPoolExecutor
film=sys.argv[1]
def part(k):
    a=k*225-6; a0=max(0,a); n=225+12
    r=subprocess.run(["ffmpeg","-v","error","-threads","4","-ss","%.5f"%(a0/60+ (0.004 if a0 else 0)),"-i",film,"-frames:v",str(n),"-vf","scale=384:216:flags=area,format=gray16le","-f","rawvideo","-"],capture_output=True).stdout
    x=np.frombuffer(r,np.uint16).reshape(-1,216,384).astype(np.float32)/257
    return a0,x.reshape(-1,27,8,48,8).mean((2,4))
got={}
with ThreadPoolExecutor(16) as p:
    for a0,x in p.map(part,range(16)):
        for i,v in enumerate(x): got.setdefault(a0+(1 if a0 else 0)+i if a0 else i,v)
N=max(got)+1; X=np.stack([got[i] for i in range(min(N,3600))]); print("pictures",len(X))
D=np.abs(np.diff(X,axis=0,prepend=X[:1])); S=[];B=[]
for f in range(4,len(X)-4):
    around=np.max([D[f+k] for k in (-3,-2,-1,1,2,3)],0); e=D[f]-around; S.append(((e>2).sum(),e.max(),f))
    b=np.minimum(np.abs(X[f]-X[f-1]),np.abs(X[f]-X[f+1]))-1.5*np.abs(X[f+1]-X[f-1])-np.maximum(D[f-1],D[f+2]); b=np.where(np.sign(X[f]-X[f-1])==np.sign(X[f]-X[f+1]),b,0); B.append(((b>1.5).sum(),b.max(),f))
for n,T in (("change",S),("blip",B)):
    print(n); print("  ".join("%d(%.2fs):%d/%.0f"%(f,f/60,c,m) for c,m,f in sorted(T,reverse=True)[:40]))
