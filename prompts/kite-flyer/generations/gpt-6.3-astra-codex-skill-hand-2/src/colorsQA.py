from PIL import Image
import numpy as np
def lab(v):
 c=np.array(v)/255;c=np.where(c>.04045,((c+.055)/1.055)**2.4,c/12.92)
 z=(np.array([[.4124564,.3575761,.1804375],[.2126729,.7151522,.072175],[.0193339,.119192,.9503041]])@c)/[.95047,1,1.08883]
 x,y,z=np.where(z>.00885645,z**(1/3),7.787*z+16/116)
 return np.array([116*y-16,500*(x-y),200*(y-z)])
def pick(im,x,y,r):return np.median(im[y-r:y+r+1,x-r:x+r+1,:3],axis=(0,1)).astype(int)
a,b=(np.array(Image.open(f)) for f in ['reference.png','check/pose0.png'])
pairs=[('skin',238,82,231,91,4),('forearm',377,270,368,277,5),('palm',399,319,392,329,3),('neck',246,121,239,130,3),('hair',257,42,250,52,9),('lid',237,66,230,76,1),('shirt',236,189,230,196,5),('sleeve',324,162,321,172,6),('blouson',208,185,202,195,6),('cuff',130,218,125,231,4),('belt',227,295,224,306,3),('bag',310,341,305,350,3),('reel',171,336,154,350,3),('trousers',283,397,276,407,5),('gathers',335,634,331,642,4),('boot',134,728,127,738,4),('sole',129,746,122,756,3)]
r=[]
for name,x,y,u,v,rad in pairs:
 av=pick(a,x,y,rad);bv=pick(b,u,v,rad)
 r.append((name,av,bv,lab(av)-lab(bv)))
shift=np.median(np.array([p[-1] for p in r]),axis=0)
for n,a,b,l in r:print(n,a,b,round(np.linalg.norm(l-shift),2))
print('median shift',shift)
