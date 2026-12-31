import sys,glob,os,numpy as np
sys.path.insert(0,'src'); os.environ['FLY']='whole'
from layout import *
tag=sys.argv[1]
for f in sorted(glob.glob(f'data/pull/{tag}/x_*.npy')):
    T=int(os.path.basename(f)[2:-4])/60
    if T<9.7 or T>14.8 or abs(T*5-round(T*5))>.05: continue
    X=np.load(f); h=X[0]; c=flight(T); k=np.abs(h[:,0])<520; i=np.nonzero(k)[0][h[k,1].argmin()]
    at=lambda x: h[np.abs(h[:,0]-x).argmin()]
    print(f'{T:5.2f} s camera y {c["pos"][1]:5.0f} z {c["pos"][2]:4.0f} | rearmost point of the hem x {h[i,0]:5.0f} y {h[i,1]:5.0f} z {h[i,2]:4.0f}, {h[i,1]-c["pos"][1]:5.0f} m ahead | hem at x -300: {at(-300)[1]:5.0f}, -100: {at(-100)[1]:5.0f}, 0: {at(0)[1]:5.0f}, 100: {at(100)[1]:5.0f}, 250: {at(250)[1]:5.0f}, 400: {at(400)[1]:5.0f}')
