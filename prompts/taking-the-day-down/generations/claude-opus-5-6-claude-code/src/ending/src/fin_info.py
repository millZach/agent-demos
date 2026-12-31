import numpy as np
from layout import *
from silks import summit
Q=np.load(f'{DATA}/silk_band.npz'); print({k:(Q[k].shape,Q[k].dtype) for k in Q.files}); X=Q['X']; s=Q['back'][:,0]-6.8
print('summit',summit()); Z=np.load(f'{DATA}/strip.npz'); print({k:(Z[k].shape, Z[k] if Z[k].size<5 else '') for k in Z.files})
for v in (-6.8,-4,-2,0,2,5,10,14,20,40,100,400,1000,5000,20000,60000): j=int(np.argmin(np.abs(s-v))); print(v,j,s[j].round(2),X[j].mean(0).round(1),'width',np.linalg.norm(X[j,-1]-X[j,0]).round(1),'t',Q['along'][j,-1].round(2))
r=np.load(f'{DATA}/rocks_horn.npz')['V']; print('horn',r.min(0),r.max(0))
for n in ('rocks_peak','rocks_peak_band','rocks_peak_moon'):
    q=np.load(f'{DATA}/{n}.npz'); print(n,{k:q[k].shape for k in q.files}, q['V'].min(0), q['V'].max(0))
for n in ('band','moon'):
    import json; c=SHOTS[n]; v=summit()-np.array(c['pos']); print(n,'dist',np.linalg.norm(v[:2]),'bearing',np.degrees(np.arctan2(v[0],v[1])),'el',np.degrees(np.arctan2(v[2],np.hypot(*v[:2]))))
T=np.load(f'{DATA}/trees.npz')['T']; print('trees',T.shape,T[:,:2].min(0),T[:,:2].max(0))
m=np.load(f'{DATA}/moon.npz',allow_pickle=True); print({k:m[k].shape for k in m.files})
q=np.load(f'{DATA}/peak.npy'); x0,y0,d,nx,ny=grid('peak')
S=summit()
for a in range(170,360,15):
    print(a,[int(q[int((S[1]+r*np.cos(np.radians(a))-y0)/d),int((S[0]+r*np.sin(np.radians(a))-x0)/d)]) for r in (10,20,40,80,120,175,220,260,311,360)])
