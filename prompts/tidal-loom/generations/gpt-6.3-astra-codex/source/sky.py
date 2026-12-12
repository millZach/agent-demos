"""Procedural emission and dust maps for the celestial dome. No images required."""
import os
os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'
import numpy as np, cv2
cv2.setNumThreads(2)
from pathlib import Path
r=np.random.default_rng(79122)
F=np.float32
Path('assets').mkdir(exist_ok=True)
def write(name,buf):
    cv2.imwrite('assets/'+name+'.exr',buf[...,::-1],[cv2.IMWRITE_EXR_TYPE,cv2.IMWRITE_EXR_TYPE_HALF])
    tone=np.power(np.maximum(0,buf)/(1.0+buf),.45)
    cv2.imwrite('studies/'+name+'.jpg',(255*cv2.resize(tone[...,::-1],(900,int(900*buf.shape[0]/buf.shape[1])),interpolation=cv2.INTER_AREA)).astype(np.uint8))
def fbm(x,y,n=6,freq=8,persist=.68):
    a=0
    for i in range(n):
        m=r.standard_normal((448,448),dtype=F)
        a+=cv2.remap(m,x*freq+217,y*freq+213,cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP)*(persist**i)
        freq*=2.13
    return a
def stars(pic,N,weights=None,strength=1,major=False):
    h,w=pic.shape[:2]
    if weights is None:
        x=r.integers(w,size=N); y=r.integers(h,size=N)
    else:
        y,x=divmod(r.choice(h*w,size=N,p=(weights/weights.sum(dtype='d')).ravel()),w)
    c=np.array([[.21,.5,1],[.49,.74,1],[.95,.94,1],[1,.68,.36],[1,.42,.25]],F)[r.choice(5,N,p=[.12,.45,.25,.14,.04])]
    a=np.clip((.00025+r.uniform(size=N))**(-.82)*.28,0,125)*strength
    buf=np.zeros_like(pic)
    np.add.at(buf,(y,x),c*a[:,None])
    pic+=cv2.GaussianBlur(buf,(0,0),.68)
    if major:
        pic+=.38*cv2.GaussianBlur(buf,(0,0),2)
        for i in np.argsort(a)[-250:]:
            if a[i]<4:continue
            X,Y=x[i],y[i];s=34
            if X<s or Y<s or X+s>=w or Y+s>=h:continue
            u,v=np.mgrid[-s:s+1,-s:s+1].astype(F)
            d=np.sqrt(u*u+v*v)
            glow=(np.exp(-.21*d)*.009+np.exp(-1.5*abs(v)-.15*abs(u))*.01+np.exp(-1.4*abs(u)-.14*abs(v))*.008)
            pic[Y-s:Y+s+1,X-s:X+s+1]+=glow[:,:,None]*c[i]*a[i]
def galaxy(n=3072):
    out=np.zeros((n,n,3),F)
    # Evaluate the disk in strips. Dust lanes advect more slowly than hot blue sites.
    grid=np.linspace(-1.14,1.14,n,dtype=F)
    mass=np.zeros((n,n),F)
    state=r.bit_generator.state
    for j in range(0,n,192):
        r.bit_generator.state=state
        u,v=np.meshgrid(grid,grid[j:j+192])
        x,y=u+.018*np.sin(v*9),v+.04*np.sin(3*u)
        d=np.hypot(x,y)
        theta=np.arctan2(y,x)
        roll=2.40*np.log(d+.118)+.72*d+.172*np.sin(6*theta+4*d)*d
        phi=theta-roll
        p,q=np.cos(phi)*d,np.sin(phi)*d
        off=fbm(p,q,7,6,.56)
        top=fbm(x,y,7,12,.76)
        phi+=.16*off+.055*top
        g=np.cos(2*phi+.15*np.sin(7*d))*.85+np.cos(3*phi+1.44*d)*.29+.27*np.sin(5*phi+6*d)+.11*np.sin(8*phi-7*d)
        main=np.clip(.39+.52*g,0,1.4)**3.0
        clump=fbm(p,q,7,26,.79)
        grains=fbm(x,y,6,90,.85)
        fissure=fbm(p,q,7,11,.73)
        veins=fbm(x,y,6,36,.75)
        dust=np.exp(-np.maximum(0,(fissure*.53+veins*.42+.37*top+.26*grains+np.cos(2*phi+.84)*.9-.05))**1.35*np.minimum(1,d*19))
        hazy=np.exp(-3.8*d**1.5)*np.clip((1.065-d)*9,0,1)**2
        gases=main*np.exp(.42*clump+.21*grains+.16*top)*hazy
        knots=np.maximum(clump*.29+grains*.21+.22*veins-.52,0)**2.65*gases
        pink=np.maximum(top*.33+veins*.25+.21*grains+.25*off-.94,0)**3*gases
        red=np.exp(-d*7.2)*1.6 + 5*np.exp(-d*20)+30*np.exp(-d*85)
        warm=(red+.062*hazy+.19*gases)*(.17+.83*dust)
        cold=(.049*hazy+.39*gases+knots)*(.06+.94*dust)*np.minimum(1,d*9)
        pic=out[j:j+len(v)]
        for i in range(3):
            pic[:,:,i]=warm*[1,.63,.35][i]+cold*[.20,.92,3.25][i]+pink*[3,.18,.5][i]+.017*hazy*[.22,.23,1][i]
        mass[j:j+len(v)]=(gases*.83+.1*hazy)*dust+.1*knots
    stars(out,730000,mass,.50)
    stars(out,17800,mass,1.35,True)
    stars(out,22900,None,.42,True)
    write('spiral',out)
def field(h=1792):
    x,y=np.meshgrid(np.linspace(-2,2,2*h,dtype=F),np.linspace(-1,1,h,dtype=F))
    a=fbm(x,y,9,3,.68)
    nebula=(.002+.010*np.exp(-5*(y+.28*np.sin(x*4)+a*.035)**2)*np.exp(.59*a))
    sky=nebula[:,:,None]*np.array([.27,.46,1],F)
    stars(sky,33000,None,1.05,True)
    write('deep',sky)
galaxy()
field()
