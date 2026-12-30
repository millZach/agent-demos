from review import *
from PIL import Image,ImageDraw
import subprocess
R=Image.open('reference.png').convert('RGB');A=np.array(R)
def panel(name,c,w,y,xo,res,side=0,s=1,refc=None,z=1,im=None):
 h=int(y*res);n=int(w*res)
 if im is None:im=view(r['p'],c,w,h,n,side,aa=3)
 X,Y=(xo+c[0]*s,c[2]) if refc is None else refc
 ref=R.transform((n,h),Image.Transform.AFFINE,(1/res/z,0,X-w*.5/z,0,1/res/z,Y-y*.5/z),Image.Resampling.BICUBIC)
 sheet('pair_'+name,[ref,im],2)
 return im
def compare():
 center=(0,0,386)
 fr=panel('front',center,450,758,246,1.14)
 panel('back',center,453,758,1000,1.14,180)
 panel('profile',center,200,758,608,1.18,90)
 panel('head',(0,0,76),119,128,0,4.46,refc=(1589.5,249+7*4.46),z=1/4.46)
 panel('headside',(0,0,76),117,128,608,4.1,90)
 panel('chest',(0,0,186),264,195,246,2.15)
 panel('reel',(-60,0,327),143,110,246,3.34)
 panel('pouch',(55,0,327),128,110,246,3.34)
 panel('boots',(107,0,682),121,153,246,3.25)
 panel('bootside',(0,0,682),142,153,602,3.25,90)
 panel('cargo',(63,0,434),116,136,246,3.25)
 panel('palmL',(164,0,312),127,195,246,2.8)
 panel('palmR',(-164,0,312),127,195,246,2.8)
 panel('backL',(164,0,312),127,195,1000,2.8,180,-1)
 panel('backR',(-164,0,312),127,195,1000,2.8,180,-1)
 panel('collar',(0,0,138),128,94,246,3.6)
def sample():
 p=r['p'];img=view(p,(0,0,386),450,758*2,900,aa=2)
 tests={'hair':(256,44,2),'fringe':(244,54,2),'cheek':(250,82,3),'neck':(237,116,2),'coat':(287,185,7),'backcloth':(281,236,5),'sleeve':(335,169,9),'cuff':(349,221,5),'arm':(364,263,4),'palm':(406,330,4),'tee':(240,185,5),'belt':(267,296,4),'pouch':(310,340,5),'reel':(167,330,4),'wood':(192,339,3),'leg':(292,423,7),'pocket':(321,442,6),'shin':(318,537,7),'boot':(366,730,3),'sole':(363,745,3)}
 def color(image,x,y,r):return np.median(image[y-r:y+r+1,x-r:x+r+1],axis=(0,1))
 def lab(a):
  a=np.array(a)/255;rgb=np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4)
  xyz=rgb@np.array([[.412456,.21267,.01933],[.357576,.71515,.11919],[.180437,.072175,.950304]])/[.95047,1,1.08883]
  x,y,z=np.where(xyz>.008856,xyz**(1/3),7.787*xyz+16/116).T
  return np.stack([116*y-16,500*(x-y),200*(y-z)],axis=1)
 first=[];second=[]
 for k,(x,y,d) in tests.items():
  first.append(color(A,x,y,d));second.append(color(np.array(img),2*(x-246+225),2*(y-7),2*d))
 dif=lab(second)-lab(first);shift=np.median(dif,axis=0)
 for k,a,b,d in zip(tests,first,second,dif):print(k,a.astype(int),b.astype(int),'dE',round(float(np.linalg.norm(d-shift)),2))
if __name__=='__main__':compare();sample()
