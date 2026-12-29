from PIL import Image
import numpy as np
import pickle
from scipy.ndimage import gaussian_filter,map_coordinates
_,data,atlas=pickle.load(open('work/patterns.bin','rb'))
occ,weights,hiVis=pickle.load(open('work/occlusion.bin','rb'))
size=2048
accum=np.zeros((size,size),dtype='f');samples=accum.copy()
for name,d in data.items():
    vals=occ[name]
    for idx,(f,(m,coords)) in enumerate(zip(d['faces'],d['uv'])):
        if m not in weights or len(f)>4:continue
        x,y,w,h=atlas[m]
        uv=(np.array(coords)*[w,-h]+[x,1-y])*size-.5
        for i in range(1,len(f)-1):
            a,b,c=uv[[0,i,i+1]]
            low=np.minimum(np.minimum(a,b),c);high=np.maximum(np.maximum(a,b),c)
            u0,v0=np.ceil(low).astype(int);u1,v1=np.floor(high).astype(int)
            if u1<u0 or v1<v0:continue
            ax,ay=a;bx,by=b-a;cx,cy=c-a
            det=bx*cy-by*cx
            if abs(det)<1e-5:continue
            Y,X=np.ogrid[v0:v1+1,u0:u1+1];Y=Y-ay;X=X-ax
            u=(cy*X-cx*Y)/det;v=(bx*Y-by*X)/det
            keep=(u>=-.001)&(v>=-.001)&(u+v<=1.001)
            za,zb,zc=vals[[f[0],f[i],f[i+1]]]
            visibility=(1-u-v)*za+u*zb+v*zc
            if idx in hiVis[name]:
                sub=hiVis[name][idx]
                params=[u+v,v] if i==1 else [u,u+v]
                visibility=map_coordinates(sub,(len(sub)-1)*np.array(params),order=1,mode='nearest')
            amount=weights[m]*(1-visibility)
            sl=np.s_[v0:v1+1,u0:u1+1]
            accum[sl]+=keep*amount
            samples[sl]+=keep
ao=1.-gaussian_filter(accum,2.4)/np.maximum(gaussian_filter(samples,2.4),.2)
ao=np.clip(ao,.46,1)
im=np.array(Image.open('work/ORM.png'))
im[:,:,0]=np.clip(im[:,:,0]*ao+.5,0,255).astype('uint8')
Image.fromarray(im).save('work/ORM.png',compress_level=4)
Image.fromarray(im[:,:,0]).resize((720,720)).save('work/occlusion.png')
print('Mean occlusion',np.mean(ao))
