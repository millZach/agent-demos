import sys, numpy as np; sys.path.insert(0,'/root/work/insideyou/spine'); sys.argv=['x']
from molecule import *; from scipy.spatial import cKDTree
def table(i):
    D={}; L=[]
    for ch in opm(i)[0]:
        if ch.name not in 'ABCD': continue
        for r in ch:
            for a in r:
                if a.element.name=='H': continue
                if r.name in('GLU','CYZ','ZK1') and r.het_flag=='H': L.append((ch.name,r.name,a.pos.tolist())); continue
                D[(ch.name,r.seqid.num,a.name)]=a.pos.tolist()
    return D,L
O,LO=table('5weo'); C,LC=table('5wek')
import itertools
best=None
for m in itertools.permutations('ABCD'):
    mp=dict(zip('ABCD',m)); k=[q for q in O if q[1]<821 and q[2]=='CA' and (mp[q[0]],q[1],'CA') in C]
    a=np.array([C[(mp[q[0]],q[1],'CA')] for q in k]); b=np.array([O[q] for q in k]); tm=np.abs(b[:,2])<16; R,t=fit(a[tm],b[tm]); d=np.linalg.norm(a@R.T+t-b,axis=1); e=(np.sqrt((d[tm]**2).mean()),np.sqrt((d**2).mean()),m)
    if best is None or e<best[0]: best=(e,R,t,mp)
print(best[0],'tilt',np.degrees(np.arccos(best[1][2,2])).round(2),'turn',np.degrees(np.arctan2(best[1][1,0],best[1][0,0])).round(1),'t',best[2].round(2))
e,R,t,mp=best; k=[q for q in O if q[1]<821 and (mp[q[0]],q[1],q[2]) in C]; a=np.array([C[(mp[q[0]],q[1],q[2])] for q in k])@R.T+t; b=np.array([O[q] for q in k]); d=a-b; res=np.array([q[1] for q in k]); chn=np.array([q[0] for q in k])
for n,(lo,hi) in dict(NTD=(10,380),S1=(390,505),preM1=(505,520),M1=(520,549),M2=(565,600),M3=(600,630),S2=(632,775),preM4=(776,790),M4=(790,821)).items():
    for c in 'ABCD': 
        m=(res>=lo)&(res<hi)&(chn==c); print(n,c,'z',b[m][:,2].min().round(),b[m][:,2].max().round(),'move mean',d[m].mean(0).round(1),'size',np.linalg.norm(d[m],axis=1).mean().round(1),np.linalg.norm(d[m],axis=1).max().round(1))
for c,n in sorted({(c,n) for c,n,_ in LO}): print(c,n,np.mean([p for x,y,p in LO if (x,y)==(c,n)],0).round(1))
X=np.array(list(O.values())); Y=np.array(list(C.values()))@R.T+t
for nm,A in (('open',X),('closed',Y)):
    T=cKDTree(A); print(nm)
    for z in range(-24,60,4):
        g=np.stack(np.meshgrid(np.arange(-12,12.1,.5),np.arange(-12,12.1,.5)),-1).reshape(-1,2); q=T.query(np.c_[g,np.full(len(g),z)])[0]-1.7; m=np.hypot(*g.T)<6; i=np.argmax(np.where(m,q,-9)); print(z,'free radius near axis',q[i].round(1),'at',g[i],'on axis',q[np.argmin(np.hypot(*g.T))].round(1))
