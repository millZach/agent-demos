"""Bake repeatable material inputs for the Three.js shaders, no reference frames."""
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter
from PIL import Image
out=Path(__file__).parent/'film'
rng=np.random.default_rng(71181)
N=1024
v,u=np.mgrid[:N,:N].astype('f')/N
def noise(nx,ny=None,x=u,y=v):
    ny=ny or nx
    return map_coordinates(rng.standard_normal((ny,nx)).astype('f'),[y*ny,x*nx],mode='grid-wrap',order=3)
def fbm(n,it=6,x=u,y=v,k=.56):
    return sum((k**i)*noise(n<<i,None,x,y) for i in range(it))
def save(name,rgb):
    a=np.stack(rgb,axis=-1)
    Image.fromarray(np.clip(a,0,255).astype('uint8')).save(out/name,quality=94,subsampling=0)
# Red is coherent cloud density. Green is a second world field for detail.
# Blue describes the warped edges between cells of sea foam.
f=fbm(5,7)
g=fbm(12,6)
x=(u+.018*fbm(6,k=.61))*24;y=(v+.018*fbm(6,k=.61))*24
a=np.floor(x).astype(int);b=np.floor(y).astype(int)
pt=rng.random((24,24,2)).astype('f')
m1=m2=np.ones_like(u)*10
for i in [-1,0,1]:
    for j in [-1,0,1]:
        px,py=pt[(b+j)%24,(a+i)%24].transpose(2,0,1)
        d=(a+i+px-x)**2+(b+j+py-y)**2
        m2=np.minimum(m2,np.maximum(m1,d));m1=np.minimum(m1,d)
edge=np.sqrt(m2)-np.sqrt(m1)
save('ocean.png',[128+45*f,128+41*g,255*np.exp(-10*edge)])
# Raised grain, split ends, chipped pitch seams and square-cut plank nails.
y=v+.006*noise(3,8)+.0014*noise(9,18)
grain=noise(6,215,u,y)*9+noise(21,380,u,y)*7+noise(38,640)*6
grain+=3*np.sin(1850*y)+7*noise(4,28,u,y)+noise(65,495)*4
for i in range(30):
    cx,cy=rng.random(2); dx=(u-cx+.5)%1-.5;dy=(y-cy+.5)%1-.5
    r=np.sqrt(dx**2+dy**2*12)
    grain-=np.exp(-r*55)*(65+29*np.cos(1000*r))
k=(v*16).astype(int); pl=np.mod(v*16,1); s=np.mod(u*2+.381966*k,1)
grain+=rng.normal(0,10,(16,2))[k,((u*2+.381966*k)%2).astype(int)]
grain-=np.clip((.045-np.minimum(pl,1-pl))*28,0,.81)*110
grain+=np.where((pl>.034)&(pl<.055),24,0)
grain-=np.clip((.005-np.minimum(s,1-s))*280,0,.8)*95
grain-=np.where(((np.minimum(s,1-s)-.018)**2+((abs(pl-.5)-.24)*.125)**2)<.005**2,55,0)
save('oak.jpg',[145+grain,98+.84*grain,65+.72*grain])
# A closely stitched bolt of sailcloth, with mottling and salt worn hems.
p=np.mod(u*18,1)
l=211+f*9+g*7+noise(55,5)*7+noise(260,65)*5+noise(600)*6
l-=np.exp(-np.minimum(p,1-p)*26)*61
l-=np.where((abs(p-.075)<.012)&(np.sin(v*1050)>0),50,0)
l-=np.where((abs((v*4)%1-.54)<.012),19,0)
l-=np.clip((.085-np.minimum.reduce([u,v,1-u,1-v]))*720,0,49)
l+=6*np.sin(113*u+noise(6,4))
save('linen.jpg',[l+11,l,l-24])
# The caustic pattern is refracted light concentrated by two wave fields.
from scipy.ndimage import sobel
height=fbm(7,4,k=.36)
x=u+sobel(height,axis=1,mode='wrap')*.069
y=v+sobel(height,axis=0,mode='wrap')*.069
den=np.histogram2d(y.ravel()%1,x.ravel()%1,bins=N,range=[[0,1],[0,1]])[0]
caust=gaussian_filter(den,1.75,mode='wrap')
Image.fromarray(np.clip(caust*90-46,0,255).astype('uint8')).save(out/'caustic.jpg',quality=95)
