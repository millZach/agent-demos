import numpy as np,pickle
_,P=pickle.load(open('work/model.p','rb'))
for i,p in enumerate(P):
    q=p['points']
    a=np.cross(q[:-1,1:]-q[:-1,:-1],q[1:,:-1]-q[:-1,:-1])*(-1 if p['rev'] else 1)
    c=np.mean(q,axis=(0,1))
    r=q[:-1,:-1]-c
    f=(a*r).sum(-1)
    mn=a.mean((0,1))
    print('%3d %-20s'% (i,p['name']),np.round(c,1), 'dot',int((f>0).mean()*100),'mag',round(f.sum()/1e3,2),'avg',np.round(mn/(np.linalg.norm(mn)+.0001),2))
