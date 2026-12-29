from shape import *
for p in parts(2):
 if p.key.endswith('.R'):continue
 v,u=np.mgrid[0.:1.:complex(p.m+1),0.:1.:complex(p.n+1)]
 co=p.f(u,v)
 along=np.diff(co,axis=0)
 centers=co[:,:-1].mean(1)
 tests=(along*unit(np.diff(centers,axis=0))[:,None,:]).sum(-1)
 print(p.key,np.round(np.min(tests,axis=1),3),np.round([np.ptp(co[i],axis=0).max() for i in (0,-1)],2))
