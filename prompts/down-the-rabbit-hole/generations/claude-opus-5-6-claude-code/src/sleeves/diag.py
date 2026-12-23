import numpy as np, sys, os
C=os.environ.get('SLV_C','/root/work/alice/cache/sleeves/'); a,s=sys.argv[1:3]; m=np.load(C+'%s_%s_meta.npz'%(a,s)); nv=int(m['NV']); x=np.memmap(C+'%s_%s.f32'%(a,s),'f4','r').reshape(-1,nv,160,3); st=m['st']; arm=m['arm']; print('frames',len(x),'rows',nv)
fr=[int(q) for q in sys.argv[3].split(',')] if len(sys.argv)>3 else range(5,len(x),max(1,len(x)//14))
for f in fr:
    y=x[f]; d=np.linalg.norm(np.diff(y,axis=0),axis=-1)/m['hv'][:,None]; w=np.unravel_index(d.argmax(),d.shape); d2=np.linalg.norm(np.roll(y,-1,1)-y,axis=-1)/(m['cu'][:,None]/160); w2=np.unravel_index(d2.argmax(),d2.shape)
    # depth inside the arm
    best=np.full(y.shape[:2],9.)
    for k in range(3,len(arm)-1):
        c0,c1=st[f,k,0],st[f,k+1,0]; ax=c1-c0; t=((y-c0)@ax)/(ax@ax); ok=(t>=0)&(t<=1); t=np.clip(t,0,1)[...,None]; q=st[f,k][None,None]*(1-t[...,None])+st[f,k+1][None,None]*t[...,None]; e=y-q[...,0,:]; r=arm[k,1:3]*(1-t)+arm[k+1,1:3]*t; M=np.sqrt(((e*q[...,1,:]).sum(-1)/r[...,0])**2+((e*q[...,3,:]).sum(-1)/r[...,1])**2); best=np.where(ok,np.minimum(best,M),best)
    wm=np.unravel_index(best[3:-3].argmin(),best[3:-3].shape); print(f,'along %.2f'%d.max(),(int(w[0]),int(w[1])),'rs %.3f'%m['rs'][w[0]],'round %.2f'%d2.max(),(int(w2[0]),int(w2[1])),'rs %.3f'%m['rs'][w2[0]],'| in arm: min %.2f row %d, n<.97: %d'%(best[3:-3].min(),wm[0]+3,(best[3:-3]<.97).sum()),'rows>1.4:',np.unique(np.where(d>1.4)[0])[:10])
