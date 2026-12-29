import os,sys,pickle,ctypes as ct,cv2,numpy as np,math
from math import cos,sin,pi
cv2.setNumThreads(2)
raster=ct.CDLL('./art/z.so').raster
raster.argtypes=[ct.c_int]*3+[ct.c_void_p]*5
model=pickle.load(open('art/model.bin','rb'))
V,F,G=[model[k] for k in ('V','F','groups')]
I=np.array([(k,0,i,i+1) for k,(face,*_) in enumerate(F) for i in range(1,len(face)-1)])
T=np.array([[F[k][0][i] for i in [a,b,c]] for k,a,b,c in I],np.int32)
def unit(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-7)
def normals(v):
    a,b,c=v[T].transpose(1,0,2);n=unit(np.cross(b-a,c-a))
    N=np.zeros_like(v)
    for i,x in enumerate([a,b,c]):
        angle=np.arccos(np.clip((unit([b,c,a][i]-x)*unit([c,a,b][i]-x)).sum(1),-1,1))
        np.add.at(N,T[:,i],n*angle[:,None])
    return unit(N)
N=normals(V)
def proj(ang,elev=0):
    c,s=cos(ang),sin(ang);b,t=cos(elev),sin(elev)
    return np.array([[c,s,0],[s*t,-c*t,b],[s*b,-c*b,-t]])
def draw(P,w,h,full=True):
    D=np.empty((h,w),np.float32)
    P=np.ascontiguousarray(P,np.float32)
    if full:
        B=np.empty((h,w),np.int32);U=np.zeros((h,w,2),np.float32)
        raster(w,h,len(T),P.ctypes.data,T.ctypes.data,D.ctypes.data,B.ctypes.data,U.ctypes.data)
        return D,B,U
    raster(w,h,len(T),P.ctypes.data,T.ctypes.data,D.ctypes.data,None,None)
    return D
def ambient(count):
    total=np.zeros(len(V));light=total.copy()
    for i in range(count):
        C=proj(2.399963*i,math.asin((i+.5)/count*2-1))
        P=((V-[0,0,350])@C.T)*2.15+[900,900,0]
        D=draw(P,1800,1800,False)
        w=np.clip(N@C[2],0,1);total+=w
        x,y,z=np.rint(P).astype(int).T
        dz=D[y,x]-P[:,2]
        occ=np.where(dz>1.07/(.16+w),np.exp(-np.maximum(dz,0)/151),0)
        light+=occ*w
    return np.clip(1-light/np.maximum(.01,total),0,1)
def render(name,a,e,w,h,s,center=(0,0,350),paint=False):
    C=proj(math.radians(a),math.radians(e));P=(V-center)@C.T*s+[w*.5,h*.5,0]
    D,B,U=draw(P,w,h)
    ok=B>=0
    idx=B[ok]
    t=T[idx];u,v=U[ok].T
    m=np.stack([1-u-v,u,v],1)[:,:,None]
    n=unit((N[t]*m).sum(1))@C.T
    n[n[:,2]<0]*=-1
    light=(np.clip(n@unit(np.array([-.38,-.7,.55])),0,1)*.32+np.clip(n@unit(np.array([.77,-.37,.36])),0,1)*.15+.59)
    light*=(ao[t]*m[:,:,0]).sum(1)**.31
    if paint:
        uv=(UV[idx]*m).sum(1)
        color=tex[np.rint(uv[:,1]).astype(int),np.rint(uv[:,0]).astype(int)]
    else:color=np.array([212,193,170])
    pic=np.full((h,w,3),229,np.uint8)
    pic[ok]=np.clip(color*light[:,None],0,255)
    cv2.imwrite('checks/'+name+'.png',cv2.resize(pic,(w//2,h//2),interpolation=cv2.INTER_AREA)[:,:,::-1])
if __name__=='__main__':
    paint='paint' in sys.argv
    if paint:
        tex=cv2.imread('art/color.png')[:,:,::-1]
        corners=pickle.load(open('art/uv.bin','rb'))
        UV=np.array([[corners[k][i] for i in [a,b,c]] for k,a,b,c in I])*len(tex)-.5
    ao=ambient(30)
    render('rf',0,0,1260,1448,2,paint=paint)
    render('rs',90,0,800,1448,2,paint=paint)
    render('rb',180,0,1260,1448,2,paint=paint)
    render('rq',-38,7,1260,1448,2,paint=paint)
    render('rh',0,0,1232,1344,7,(4,-76,100),paint)
    render('rhp',66,1,1232,1344,7,(4,-60,100),paint)
    render('rhq',-32,7,1232,1344,7,(4,-76,100),paint)
    render('rt',0,90,1400,720,2,paint=paint)

