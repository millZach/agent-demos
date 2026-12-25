"""slices of the point cloud around our tree, to find the stem and the crown"""
import numpy as np, cv2, sys; cv2.setNumThreads(4)
d=np.load('near.npz'); p=d['p']; print(p.shape, 'z0', d['z0']); ims=[]
def plan(lo,hi,R=22,s=20):
    m=(p[:,2]>lo)&(p[:,2]<hi)&(np.abs(p[:,0])<R)&(np.abs(p[:,1])<R); h=np.zeros((2*R*s//4,)*2,np.float32); np.add.at(h,(((R-p[m,1])*s/4).astype(int),((p[m,0]+R)*s/4).astype(int)),1); im=np.uint8(np.clip(h/np.percentile(h[h>0],97)*255,0,255)) if m.any() else np.uint8(h); im=cv2.resize(im,(440,440),interpolation=cv2.INTER_NEAREST); cv2.putText(im,f'{lo}-{hi}m n={m.sum()}',(5,18),0,.55,255,1); cv2.circle(im,(220,220),4,255,1); return im
rows=[np.hstack([plan(*q) for q in ((1,6),(6,14),(14,24),(24,34))]),np.hstack([plan(*q) for q in ((34,44),(44,54),(54,64),(64,88))])]
def side(k,R=22):
    o=1-k; m=(np.abs(p[:,o])<12)&(np.abs(p[:,k])<R); s=10; h=np.zeros((900,440),np.float32); np.add.at(h,(np.clip(899-(p[m,2]*s).astype(int),0,899),((p[m,k]+R)*s).astype(int)),1); return np.uint8(np.clip(h*60,0,255))
cv2.imwrite('out/slices.png',np.vstack(rows)); cv2.imwrite('out/sides.png',np.hstack([side(0),side(1)]))
for lo,hi in ((1,4),(4,10),(10,16),(16,24),(24,32),(32,38)):
    m=(p[:,2]>lo)&(p[:,2]<hi)&(np.hypot(p[:,0],p[:,1])<9); q=p[m]; print(lo,hi,len(q),'median',np.round(np.median(q[:,:2],0),2) if len(q) else '', 'p5-p95', np.round(np.percentile(q[:,:2],[5,95],axis=0),1).tolist() if len(q) else '')
