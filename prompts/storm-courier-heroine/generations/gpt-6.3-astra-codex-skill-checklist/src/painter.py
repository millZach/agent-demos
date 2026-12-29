from PIL import Image,ImageDraw
import numpy as np
BORDER_REPLICATE=0
INTER_AREA=3
def resize(a,size,interpolation=3):return np.asarray(Image.fromarray(a).resize(size,Image.Resampling.LANCZOS))
def copyMakeBorder(a,l,r,t,b,*args):return np.pad(a,((l,r),(t,b),(0,0)),mode='edge')
def imwrite(path,a):Image.fromarray(a[:,:,::-1]).save(path)
def fillPoly(a,p,c,**kw):
 im=Image.fromarray(a)
 ImageDraw.Draw(im).polygon([tuple(x) for x in p[0]],c)
 a[:]=np.asarray(im)
def polylines(a,p,closed,c,w,**kw):
 im=Image.fromarray(a)
 ImageDraw.Draw(im).line([tuple(x) for x in p[0]],c,w,joint='curve')
 a[:]=np.asarray(im)
def ellipse(a,xy,r,xx,yy,zz,c,*args,**kw):
 im=Image.fromarray(a)
 x,y=xy;rx,ry=r
 ImageDraw.Draw(im).ellipse((x-rx,y-ry,x+rx,y+ry),fill=c)
 a[:]=np.asarray(im)
