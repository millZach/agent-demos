from review import *
import time
from scipy.ndimage import maximum_filter1d
from collections import Counter
from scipy import ndimage as ndi
D=int(sys.argv[1]) if len(sys.argv)>1 else 3072
pad=max(4,round(D/460))
def layout(density):
    stack=np.zeros(D,dtype=int)
    sizes=[]
    for k,g in enumerate(G):
        factor={'face':1.25,'cloth':.8,'oldiron':.77,'glass':.66,'sash':.91,'belt':1.1,'plate':1.14,'leather':1.14}.get(g['mat'],1)
        w,h=np.maximum(7,np.ceil(g['size']*density*factor).astype(int))+2*pad
        sizes.append((max(w,h),w*h,k,w,h))
    pos={}
    for _,__,k,w,h in sorted(sizes,reverse=True):
        best=None
        for j,(a,b) in enumerate([(w,h),(h,w)]):
            if a>D:continue
            heights=maximum_filter1d(stack,size=a)[a//2:D-a+1+a//2]
            x=np.argmin(heights);y=heights[x]
            value=y+b
            if best is None or value<best[0]:best=(value,x,y,j,a,b)
        if best is None or best[0]>D:return
        val,x,y,j,a,b=best
        stack[x:x+a]=val
        pos[k]=(x+pad,y+pad,w-2*pad,h-2*pad,j)
    return pos
for density in np.arange(D/1580,.2,-.025):
    packing=layout(density)
    if packing:break
print('density',density,'under',D,flush=True)
AO=ambient(92)
color=np.zeros((D,D,3),np.uint8)
normal=np.zeros_like(color)+np.array([128,128,255],np.uint8)
orm=np.zeros_like(color)+np.array([255,176,0],np.uint8)
UV=[None]*len(F)
def gaussian(x,sigma):return cv2.GaussianBlur(x,(0,0),sigma)
def remap(pic,u,v,border=cv2.BORDER_REFLECT_101):
    return cv2.remap(pic,np.ascontiguousarray(u,np.float32),np.ascontiguousarray(v,np.float32),cv2.INTER_LINEAR,borderMode=border)
def sat(x):return np.clip(x,0,1)
def smooth(x):x=sat(x);return (3-2*x)*x*x
def mix(a,b,t):
    if isinstance(t,np.ndarray) and t.ndim==2 and max(np.ndim(a),np.ndim(b)) in (1,3):t=t[...,None]
    return a+(b-a)*t
def g(x,c=0,w=1):return np.exp(-((x-c)/w)**2)
def rgb(*c):return np.array(c,np.float32)
def loadmod(name):exec(compile(open(name+'.py').read(),name+'.py','exec'),globals())
loadmod('paint')
def layer(k):
    global Gcur,u,v,x,y,z,nx,ny,nz,h,w,idx,cat,mat,meta,kind,detail,hf,mm,qq
    group=G[k];Gcur=group["size"]
    x0,y0,w,h,flip=packing[k]
    idx,cat,mat,meta=[group[key] for key in ('idx','cat','mat','meta')]
    kind=model['tags'][idx[len(idx)//2,len(idx[0])//2]]
    u,v=np.meshgrid(np.linspace(0,1,w,dtype=np.float32),np.linspace(0,1,h,dtype=np.float32))
    a=u*(idx.shape[1]-1);b=v*(idx.shape[0]-1)
    P=remap(V[idx].astype(np.float32),a,b)
    NN=unit(remap(N[idx].astype(np.float32),a,b))
    x,y,z=P.transpose(2,0,1);nx,ny,nz=NN.transpose(2,0,1)
    occ=remap(AO[idx].astype(np.float32),a,b)
    detail,mm,qq=grain()
    hf=0
    albedo,rough,metal=shade()
    lum=np.mean(albedo,axis=2).astype(np.float32)
    residual=lum-gaussian(lum,1.4)
    emboss={'skin':.014,'face':.009,'cloth':.017,'plate':.016,'leather':.012,'eye':.001,'lock':.003,'hair':.004}.get(mat,.008)
    hill=gaussian(residual*emboss+hf,.56)
    dy,dx=np.gradient(hill)
    dx/=np.maximum(.32,np.linalg.norm(np.gradient(P,axis=1),axis=-1))
    dy/=np.maximum(.32,np.linalg.norm(np.gradient(P,axis=0),axis=-1))
    if flip:dx,dy=dy,dx
    bump=unit(np.stack([-dx,dy,np.ones_like(hill)],axis=-1))*127+128
    packed=np.stack([1-(1-occ)*.83,rough+lum*0,metal+lum*0],axis=2)*255
    for atlas,pic in zip([color,orm,normal],[albedo,packed,bump]):
        pix=np.clip(pic+.5,0,255).astype(np.uint8)
        if flip:pix=pix.transpose(1,0,2)
        px=cv2.copyMakeBorder(pix,pad,pad,pad,pad,cv2.BORDER_REPLICATE)
        atlas[y0-pad:y0-pad+px.shape[0],x0-pad:x0-pad+px.shape[1]]=px
    umat,vmat=np.meshgrid(np.linspace(.5,w-.5,idx.shape[1]),np.linspace(.5,h-.5,idx.shape[0]))
    if flip:umat,vmat=vmat,umat
    uv=np.stack([umat+x0,vmat+y0],axis=2)/D
    for j in group['faces']:
        UV[j]=[uv[t] for t in F[j][1]]
for k in range(len(G)):
    layer(k)
    if k%50==0:print('patch',k,'of',len(G),flush=True)
pickle.dump(UV,open('art/uv.bin','wb'))
for name,pic in [('color',color),('orm',orm),('normal',normal)]:
    if name=='color':
        from PIL import Image
        Image.fromarray(pic).save('art/color.jpg',quality=97,subsampling=0,optimize=True)
    else:
        d=2048 if name=='normal' else 1536
        pic=cv2.resize(pic,(d,d),interpolation=cv2.INTER_AREA)
        if name=='normal':
            pic=np.clip(unit(pic.astype(np.float32)-128)*127+128.5,0,255).astype(np.uint8)
    cv2.imwrite('art/'+name+'.png',pic[:,:,::-1])

