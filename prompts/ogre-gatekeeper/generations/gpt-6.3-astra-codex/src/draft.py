import ctypes,os,sys
from forms import *
from PIL import Image
from scipy.ndimage import map_coordinates as mc,gaussian_filter
lib=ctypes.CDLL('./work/raster.so')
def raster(co,f,w,h,dep=False):
 z=np.full((h,w),1e5,np.float32)
 co=np.ascontiguousarray(co,np.float32);f=np.ascontiguousarray(f,np.int32)
 def ptr(a):return ctypes.c_void_p(a.ctypes.data)
 if dep:
  lib.render(int(w),int(h),len(f),ptr(co),ptr(f),ptr(z),None,None);return z
 fid=np.full(z.shape,-1,np.int32)
 ba=np.empty((h,w,3),np.float32)
 lib.render(int(w),int(h),len(f),ptr(co),ptr(f),ptr(z),ptr(fid),ptr(ba))
 return z,fid,ba
def geometry():
 off=np.cumsum([0]+[len(a.p) for a in parts])
 for i,a in enumerate(parts):a.sl=slice(off[i],off[i+1])
 return np.vstack([a.p for a in parts]),np.vstack([a.n for a in parts]),np.vstack([a.faces+o for a,o in zip(parts,off)]),np.repeat(np.arange(len(parts)),[len(a.faces) for a in parts]),np.vstack([a.uv for a in parts])
def look(ang,elev):
 ang=np.radians(ang);elev=np.radians(elev);sa,ca,se,ce=sin(ang),cos(ang),sin(elev),cos(elev)
 return A([[ca,sa,0],[sa*se,-ca*se,ce],[-sa*ce,ca*ce,se]])
def build():
 import anatomy,head
 anatomy.build();head.build()
 if os.path.isfile('kit.py'):
  import kit
  kit.build()
 stats()
def img(name,ang=0,elev=0,scale=1,w=640,h=730,center=(0,0,356),paint=None,shade=1,aa=1):
 s=scale*aa;w*=aa;h*=aa
 pos,norm,faces,material,uv=geometry()
 rot=look(ang,elev);co=(pos-center)@rot.T*[s,s,1]+[w/2,h/2,0]
 z,fid,bary=raster(co,faces,w,h)
 valid=fid>=0;fi=fid[valid];bc=bary[valid];m=material[fi]
 def interp(a):return (a[faces[fi]]*bc[:,:,None]).sum(1)
 N=unit(interp(norm))
 n=N@rot.T
 P=interp(pos)
 U=(uv[fi]*bc[:,:,None]).sum(1)
 # screen space cavity
 yy,xx=np.nonzero(valid);depth=z[valid];ao=np.zeros(len(depth))
 for r in [4,13]:
  for a in sample(pi*2,6):
   dx,dy=round(s*r*sin(a)),round(s*r*cos(a))
   dz=clip(z[clip(yy+dy,0,h-1),clip(xx+dx,0,w-1)]-depth,-1000,1000)
   ao+=sat((dx*n[:,0]+dy*n[:,1]+dz*s*n[:,2])/sqrt(dx*dx+dy*dy+(dz*s)**2)-.06)*G(dz/(r*4))/12
 col=np.empty_like(P);col[:]=[179,165,145]
 for i,a in enumerate(parts):
  sel=(m==i)
  if not sel.any():continue
  if paint:col[sel]=paint(a,P[sel],N[sel],U[sel])
  else:col[sel]={'eye':[195,205,220],'dark':[42,26,22],'tusk':[240,219,190],'beard':[128,115,105],'cord':[101,65,33],'wart':[183,135,88],'nail':[203,175,155]}.get(a.mat,[181,163,133])
 l=n@unit(A([-.48,-.71,-.68]))
 glow=sat(n@unit(A([.67,-.55,.8])))
 light=(.73+.34*l+.29*glow**3)*(1-1.45*ao)
 col*=broad(mix(1.,clip(light,.29,1.2),shade))
 out=np.full((h,w,3),231,dtype=np.uint8)
 out[valid]=clip(col,0,255).astype(np.uint8)
 im=Image.fromarray(out)
 im=im.resize((w//aa,h//aa),Image.Resampling.LANCZOS)
 im.save('work/'+name+'.png')
 return im
if __name__=='__main__':
 build()
 for i,yaw in enumerate([0,90,180,35]):img('block'+str(i),yaw,0 if i!=3 else 7,w=[650,400,650,650][i])
 img('face',0,0,3.8,740,720,(0,-60,100))
 img('face2',51,0,3.8,800,720,(0,-60,100))
