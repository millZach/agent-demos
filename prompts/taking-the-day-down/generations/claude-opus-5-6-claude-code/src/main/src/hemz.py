import sys,glob,os,numpy as np
sys.path.insert(0,'src')
from cover import lake_dist
tag=sys.argv[1]
fs=sorted(glob.glob(f'data/pull/{tag}/x_*.npy'))
for f in fs:
    T=int(os.path.basename(f)[2:-4])/60
    if T<10.2 or T>14.3 or abs(T*5-round(T*5))>.05: continue
    X=np.load(f); h=X[0]; dl=lake_dist(h[:,0],h[:,1]); on=dl<-3
    X_=X[:60]; d2=lake_dist(X_[...,0],X_[...,1])<-3
    if on.any():
        z=h[on,2]; print(f'{T:5.2f} s: {on.sum():4d} points of the hem over the lake, x {h[on,0].min():6.0f} .. {h[on,0].max():6.0f}, y {h[on,1].min():6.0f} .. {h[on,1].max():6.0f}, height lowest {z.min():5.1f}, middle {np.median(z):5.1f}, highest {z.max():6.1f}; below 1.5 m: {(z<1.5).mean():.2f}; cloth over the lake {np.median(X_[...,2][d2]):.0f} m in the middle')
    else: print(f'{T:5.2f} s: none')
