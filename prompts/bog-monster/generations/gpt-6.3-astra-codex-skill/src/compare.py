from PIL import Image,ImageDraw
import numpy as np
import sys
from scipy import ndimage as nd
sheet=Image.open('reference.png')
def white(path):
 a=Image.open('look/'+path+'.png').convert('RGBA')
 out=Image.new('RGB',a.size,(232,230,231))
 out.paste(a,mask=a.getchannel(3))
 return out
def grid(fps,w,h,cols,name):
 out=Image.new('RGB',(w*cols,h*((len(fps)+cols-1)//cols)),(232,230,231))
 for i,im in enumerate(fps):
  if isinstance(im,str):im=white(im)
  if im.width>w or im.height>h:im.thumbnail((w,h))
  out.paste(im,(i%cols*w+(w-im.width)//2,i//cols*h+(h-im.height)//2))
 out.save('look/'+name+'.jpg',quality=96)
def lab(a):
 a=a/255
 c=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
 m=c@np.array([[.412456,.357576,.180437],[.212673,.715152,.072175],[.019334,.119192,.950304]]).T/[.95047,1,1.08883]
 x,y,z=np.cbrt(m)
 return np.array([116*y-16,500*(x-y),200*(y-z)])
def measure():
 d={}
 for name,x0,spots in [('front',0,dict(pec=(287,216,10),stomach=(242,273,8),neck=(243,163,7),arm=(371,261,6),thigh=(324,396,9),palm=(463,448,8),fingers=(460,496,6),scute=(391,194,8),toe=(338,651,5),scale=(438,343,5))),('side',444,dict(horn=(605,56,5),brow=(535,71,4),chin=(521,110,4),scalp=(581,65,5),dorsal=(766,162,8),elbow=(651,250,8),ankle=(692,609,8),foot=(666,658,6),tail=(809,474,14),mushroom=(646,144,5))),('back',1048,dict(upperback=(1239,191,10),waist=(1255,282,7),calf=(1387,496,9),heel=(1400,650,9),spine=(1299,251,7),moss=(1386,178,6)))]:
  im=np.asarray(white(name)).astype(float)
  ref=np.asarray(sheet).astype(float)
  for k,(x,y,r) in spots.items():
   a,b=[np.median(arr[y-r:y+r,x-o-r:x-o+r],axis=(0,1)) for arr,o in [(ref,0),(im,x0)]]
   d[k]=(a,b,lab(b)-lab(a))
 mean=np.median([q[2] for q in d.values()],axis=0)
 print('shared shift',mean)
 for k,(a,b,c) in d.items():print(f'{k:12s}',a.round().astype(int),b.round().astype(int),'change',c.round(1),'error',round(float(np.linalg.norm(c-mean)),1))
if __name__=='__main__':
 measure()
 for tag,x,w in [('front',0,500),('side',444,600),('back',1048,500)]:
  grid([sheet.crop((x,0,x+w,724)),tag],w,724,2,tag+'pair')
