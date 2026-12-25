import cv2,numpy as np,sys
from multiprocessing import Pool
# swap.py : for every pair n,n+1: follow the movement with optical flow, what is left over is something that came, went or changed at once
cv2.setNumThreads(1)
def g(n):
    a=cv2.imread(f'out/fnf/{n:06d}.jpg',cv2.IMREAD_REDUCED_COLOR_4); return cv2.GaussianBlur(a,(3,3),0)
def f(n):
    a,b=g(n),g(n+1); D=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    A,B=[cv2.cvtColor(x,cv2.COLOR_BGR2GRAY) for x in (a,b)]; fl=D.calc(B,A,None); h,w=A.shape
    X,Y=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32))
    c=cv2.remap(a,X+fl[...,0],Y+fl[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(np.float32); d=b.astype(np.float32)
    # a wildly different flow is also a sign: take the difference without flow where the flow is far from the usual one there
    m=cv2.medianBlur(fl.astype(np.float32)[...,0],5); r=np.abs(c-d).mean(2); r=cv2.blur(r,(16,16))[8:-8,8:-8]; e=cv2.blur(np.abs(a.astype(np.float32)-d).mean(2),(16,16))[8:-8,8:-8]
    r2=r[4::8,4::8]; e2=e[4::8,4::8]
    return n,r2.astype(np.float32),e2.astype(np.float32)
if __name__=='__main__':
    with Pool(24) as p: L=p.map(f,range(0,2891),chunksize=8)
    np.savez('out/chk/swap.npz',r=np.stack([l[1] for l in L]),e=np.stack([l[2] for l in L])); print('SAVED',L[0][1].shape)
