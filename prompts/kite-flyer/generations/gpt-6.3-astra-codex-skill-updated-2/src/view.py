import ctypes as C
import numpy as np
from PIL import Image
draw=C.CDLL('./work/raster.so').draw
def render(tris,tex,name,yaw=0,el=0,c=(0,0,385),sz=(500,790),zoom=1,ss=2,persp=0):
 a,b=np.radians([yaw,el]);ca,sa,cb,sb=np.cos(a),np.sin(a),np.cos(b),np.sin(b)
 M=np.array([[ca,sa,0],[-sa*sb,ca*sb,cb],[-sa*cb,ca*cb,-sb]])
 pts=tris.copy()
 W,H=[int(round(i*zoom)) for i in sz];w,h=W*ss,H*ss
 pts[:,:,:3]=(pts[:,:,:3]-np.array(c))@M.T
 sc=zoom*ss/(1+pts[:,:,2:3]*persp)
 pts[:,:,:2]=pts[:,:,:2]*sc+[w/2,h/2]
 px=np.full((h,w,3),220,'u1');d=np.full((h,w),1e6,'f4')
 pts=np.ascontiguousarray(pts,dtype='f4');tex=np.ascontiguousarray(tex,dtype='u1')
 ptr=lambda ar:C.c_void_p(ar.ctypes.data)
 draw(w,h,ptr(px),ptr(d),len(pts),ptr(pts),tex.shape[0],ptr(tex))
 im=Image.fromarray(px).resize((W,H),Image.Resampling.LANCZOS)
 if name:im.save('work/'+name+'.png')
 return im
def sheet(name,ims,n):
 w=max(i.width for i in ims);h=max(i.height for i in ims)
 im=Image.new('RGB',(w*n,h*((len(ims)+n-1)//n)),'#dcdcdc')
 for j,i in enumerate(ims):im.paste(i,((j%n)*w,(j//n)*h))
 im.save('work/'+name+'.png')
