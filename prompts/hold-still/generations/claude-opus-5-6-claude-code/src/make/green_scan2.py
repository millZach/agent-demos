"""trees from the scan: canopy height map, tops, crowns, trunks. -> trees_raw.npz, chm.png"""
import numpy as np, sys, time, cv2; sys.path.insert(0,'src'); cv2.setNumThreads(4)
from scipy import ndimage as nd
W=320; t=time.time(); a=np.load('scan.npy',mmap_mode='r'); m=(np.abs(a[:,0])<W)&(np.abs(a[:,1])<W)&(a[:,3]!=7)&(a[:,3]!=18); a=np.asarray(a[m]); print(a.shape,round(time.time()-t,1))
g=a[a[:,3]==2]; S=.5; n=int(2*W/S); ij=lambda q:(np.clip(((q[:,1]+W)/S).astype(int),0,n-1),np.clip(((q[:,0]+W)/S).astype(int),0,n-1))
gz=np.full((n,n),np.inf); np.minimum.at(gz,ij(g),g[:,2]); bad=~np.isfinite(gz); gz=gz[tuple(nd.distance_transform_edt(bad,return_distances=False,return_indices=True))]; gz=nd.gaussian_filter(gz,1.5)
z0=gz[n//2-14:n//2+14,n//2-14:n//2+14].mean(); i,j=ij(a); h=a[:,2]-gz[i,j]; ok=(h>-1)&(h<100); a=a[ok]; h=h[ok]; i=i[ok]; j=j[ok]; np.savez_compressed('near.npz',p=np.c_[a[:,:2],h,a[:,5]].astype(np.float32)[(np.hypot(a[:,0],a[:,1])<45)],gz=gz.astype(np.float32),z0=z0)
chm=np.zeros((n,n),np.float32); np.maximum.at(chm,(i,j),h); fill=nd.grey_closing(chm,3); sm=nd.gaussian_filter(fill,1.1)
r=np.clip(.055*sm/S,2,9); mx=sm.copy(); best=np.zeros_like(sm,bool)
for k in range(2,10): f=np.hypot(*np.mgrid[-k:k+1,-k:k+1])<=k; q=nd.maximum_filter(sm,footprint=f); best|=(sm==q)&(np.round(r)==k)
best&=sm>4; y,x=np.where(best); from scipy.ndimage import watershed_ift
mk=np.zeros((n,n),np.int32); mk[y,x]=np.arange(len(y))+1; lab=mk.copy()
# grow the crowns downhill from the tops
o=np.argsort(-sm.ravel()); L=lab.ravel(); s=sm.ravel()
for p in o:
    if L[p] or s[p]<3: continue
    c=[p-1,p+1,p-n,p+n,p-n-1,p-n+1,p+n-1,p+n+1]; b=0;bs=-1
    for q in c:
        if 0<=q<n*n and L[q] and s[q]>bs: bs=s[q]; b=L[q]
    if b and s[p]>.35*sm[y[b-1],x[b-1]]: L[p]=b
area=np.bincount(L,minlength=len(y)+1)[1:]*S*S; H=np.array([fill[max(0,p-2):p+3,max(0,q-2):q+3].max() for p,q in zip(y,x)]); X=x*S-W+S/2; Y=y*S-W+S/2; R=np.sqrt(area/np.pi)
np.savez('trees_raw.npz',x=X,y=Y,h=H,r=R,z=gz[y,x]-z0,lab=L.reshape(n,n).astype(np.int16),W=W,S=S); D=np.hypot(X,Y); print(len(X),'trees; within 60 m',(D<60).sum(),'time',round(time.time()-t,1))
for k in np.argsort(D)[:26]: print(f'{X[k]:7.1f} {Y[k]:7.1f} dist {D[k]:5.1f} az {np.degrees(np.arctan2(X[k],Y[k]))%360:4.0f} h {H[k]:5.1f} r {R[k]:4.1f}')
im=cv2.applyColorMap(np.uint8(np.clip(fill/90*255,0,255)),cv2.COLORMAP_VIRIDIS)
for p,q,hh in zip(y,x,H): cv2.circle(im,(int(q),int(p)),2,(255,255,255) if hh<62 else (0,0,255),-1)
im=cv2.flip(im,0); cv2.circle(im,(n//2,n//2),6,(0,0,255),2); cv2.imwrite('out/chm.png',im); print(np.histogram(H,bins=[0,8,15,25,35,45,55,65,75,100]))
