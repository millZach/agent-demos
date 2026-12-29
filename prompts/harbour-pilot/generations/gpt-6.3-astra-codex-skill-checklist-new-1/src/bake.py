import os, numpy as np, pickle, math
from PIL import Image
from scipy.ndimage import map_coordinates, gaussian_filter
N,bones,patches=pickle.load(open('work/model.bin','rb'))
img=np.array(Image.open('reference.png'),np.float32)
rng=np.random.default_rng(855)
def ip(x,a,b):return np.clip((x-a)/(b-a),0,1)
def sm(x,a,b):
    u=ip(x,a,b);return u*u*(3.-2*u)
def ramp(x,*pairs):return np.interp(x,*zip(*pairs)).astype(np.float32)
def mix(a,b,t):
    if np.ndim(t)==2:t=t[...,None]
    return np.asarray(a)*(1-t)+np.asarray(b)*t
def remap(I,a,b):
    a,b=np.broadcast_arrays(a,b)
    I=np.asarray(I,np.float32)
    coords=np.array([b,a],np.float32)
    if I.ndim==2:return map_coordinates(I,coords,order=1,mode='nearest')
    return np.stack([map_coordinates(d,coords,order=1,mode='nearest') for d in I.transpose(2,0,1)],axis=2)
def sample(a,b):return remap(img,a,b)
def gain(a,b):return a*b[...,None]
def grain(c,amt):return c+rng.normal(0,amt,c.shape[:2])[...,None]
def solid(rgb):return np.broadcast_to(np.asarray(rgb,np.float32),x.shape+(3,)).copy()
def ga(t,w):return np.exp(-((t/w)**2))
def fixcolor(c,fallback,confidence):
    return mix(fallback,c,np.clip(confidence,0,1))
def clampcolor(c,low,hi):
    return gain(c,np.clip(c.mean(2),low,hi)/c.mean(2).clip(1))
def haircoll(c):
    ok=sm(c[:,:,0]-c[:,:,2],60,28)*sm(c[:,:,0]-c[:,:,2],3,18)
    return fixcolor(c,[154,139,125],ok)
def texture():
    rough=.73;metal=0;rel=.75
    if tex=='face':
        a,b=ex.transpose(2,0,1)
        # extend the portrait around the jaw with clear skin
        edge=ramp(b,(48,47),(72,54),(116,77),(156,89),(200,95),(242,90),(287,83),(310,79),(328,60),(340,38),(350,30),(353,64))
        bb=np.minimum(b,342-np.maximum(X-7,0)**1.31*.86)
        c=sample(1485+np.sign(a-1485)*np.minimum(abs(a-1485),edge),bb)
        # reduce streaking on the sides
        temple=sample(1485+np.sign(a-1485)*(80-10*np.sin(.18*y)),np.clip(b+np.sin(y*.29)*3,149,300))
        c=mix(c,temple,sm(y,534,546)*sm(h,47,62))
        clean=sample(1485+np.sign(x)*(66+5*np.sin(y*.49)),np.clip(4*(h-17.5),83,284))
        c=mix(clean,c,np.maximum(1-sm(X,19,23),sm(c[:,:,0]-c[:,:,2],28,51)))
        neck=sample(1485+np.sign(a-1485)*np.minimum(abs(a-1485),52),np.minimum(359+np.sin(y*.18)*8+(h-104)*2,383))
        c=mix(c,neck,np.maximum(sm(b,343,353),sm(y,535,555)*sm(h,90,101)))
        side=sample(540+ping(.8*y-5,11),np.maximum(64,np.minimum(h,86)))
        side=clampcolor(side,88,137)
        c=mix(c,side,sm(y,530,546)*sm(h,72,96)*.62)
        temple=sample(1485+np.sign(x)*(40+ping(y*.85+x*.21,15)),np.clip(4*(h-17.5),88,121))
        c=mix(c,temple,sm(X,11,19)*sm(h,52,48)*sm(y,524,533))
        weak=1-sm(c[:,:,0]-c[:,:,2],31,53)
        c=mix(c,side,weak*sm(h,74,88))
        q=sm(h,73,94)*sm(y,531,542)
        c=mix(c,[137,86,54],q*.38)
        nape=sample(1485+np.sin(x/18)*52,np.clip(341+(h-103)*3.25+np.sin(y*.25)*6,351,389))
        c=mix(c,nape,sm(h,101,106)*sm(y,558,543)*.68)
        c=gain(c,1+q*(.054*np.cos(x*1.62+h*.51)+.035*np.sin(y*2)))
        c=gain(c,1-.052*ga(h-41,6)+.078*ga(X-7,10)*ga(h-67,5))
        c=grain(c,1.64);rough=.62;rel=.67
    elif tex=='eye':
        center,s=meta
        dx=x-center[0];dz=h-center[2];d=np.hypot(dx,dz)
        an=np.arctan2(dz,dx)
        iris=solid([87,72,54])+(np.sin(an*27)*8+np.sin(an*47+d*7)*7+dz*9)[...,None]
        iris=mix(iris,[41,30,25],sm(d,1.86,2.22))
        iris=mix(iris,[14,12,11],sm(d,.96,.69))
        c=mix(iris,[142,111,89],sm(d,2.15,2.37))
        c=mix(c,[254,245,224],ga(dx+.50,.48)*ga(dz+.67,.40))
        c=mix(c,[192,192,179],ga(dx-.37,.16)*ga(dz-.75,.14))
        c=gain(c,.44+.56*sm(dz,-1.68,.67));c=mix(c,[245,242,230],ga(dx+.43,.35)*ga(dz+.61,.26));rough=.32;rel=.08
    elif tex in ['tear','lash','mouth']:
        c=solid({'mouth':[52,22,19],'lash':[57,34,26],'tear':[144,82,59]}[tex])
    elif tex in ('ivory','tongue'):
        if tex=='tongue':c=solid([118,52,46])
        else:c=gain(solid([187,158,129]),1-.28*ga(np.sin(u*pi*8),.21)-.17*ga(v,.08))
        rough=.55
    elif tex=='ear':
        c=sample(1485+np.sign(x)*np.clip(4*X,94,119),np.clip((h-17.5)*4,209,265))
        c=fixcolor(c,[132,78,46],sm(c[:,:,0]-c[:,:,2],28,60))
    elif tex in ['hair','hairlock','bun','strand','curl']:
        w=ramp(h,(20,45),(25,68),(35,93),(49,123),(60,141),(68,152),(81,149),(89,131),(100,86))
        hairline=ramp(h,(30,2),(35,56),(44,74),(56,100),(63,113),(71,126),(79,137))
        a=np.minimum(np.maximum(4*X,hairline),w)
        f=haircoll(sample(1485+np.sign(x)*a,np.clip(4*(h-17.5),22,282)))
        sid=haircoll(sample(np.maximum(y,ramp(h,(20,543),(32,535),(45,542),(58,552),(70,574),(78,579),(91,570))),np.clip(h,23,94)))
        back=haircoll(sample(910-np.sign(x)*np.minimum(X,ramp(h,(22,6),(31,20),(43,29),(58,34),(80,32),(98,19))),np.clip(h,23,95)))
        c=mix(f,sid,sm(y,539,562))
        c=mix(c,back,sm(y,579,597))
        if tex=='bun' or (tex=='hairlock' and np.mean(y)>599):
            c=mix(haircoll(sample(np.minimum(y,618),h)),haircoll(sample(910-x*.93,h)),sm(y,603,613))
        if tex=='hair':
            a=4*X
            outer=ramp(a,(0,68),(10,66),(30,66),(51,69),(72,91),(84,119),(97,139),(116,178),(132,211),(150,243))
            b=np.minimum((h-17.5)*4,outer-2)
            crown=ramp(a,(0,23),(29,23),(65,35),(92,50),(110,62),(130,98),(155,171))
            b=np.maximum(b,crown)
            refhair=haircoll(sample(1485+np.sign(x)*a,b))
            c=mix(c,refhair,sm(y,548,533))
            c=gain(c,1+sm(y,531,565)*(.082*np.sin(v*210+3*np.sin(u*7)+.5*np.sin(43*u))+.06*np.sin(v*445+u*5)))
            c=gain(c,1+.102*ga(X-23,10)*ga(h-42,9)*sm(y,561,535)-.16*ga(X,1.4)*sm(h,55,33))
        elif tex=='hairlock':
            c=gain(c,.98+.092*np.sin(u*27+v*4)+.055*np.sin(u*55+v*7)+.08*np.cos(v*6+meta))
        elif tex=='curl':
            c=solid([177,162,147])
            c=gain(c,1+.125*np.sin(u*27+v*4)+.123*np.sin(u*14+v)-.22*v-.056*np.cos(v*7+meta)-.13*ga(X,1.7))
        elif tex=='strand':c=solid([168,149,131])*(1.15 if meta%2 else .87)
        c=grain(c,2.8);rel=.95;rough=.61
    else:
        c,rough,metal,rel=cloth()
    return np.clip(c,2,253),rough,metal,rel
if os.path.exists('paint.py'):exec(open('paint.py').read())
base=np.zeros((N,N,3),np.uint8);norm=np.zeros_like(base);orm=np.zeros_like(base)
norm[:]=[128,128,255];orm[:]=[255,172,0]
ao=pickle.load(open('work/ao.bin','rb')) if os.path.exists('work/ao.bin') else {}
for idx,p in enumerate(patches):
    tex=p['tex'];meta=p['meta']
    i,j=p['xy'];w,ht=p['size']
    u,v=np.meshgrid(np.linspace(0,1,w,dtype='f'),np.linspace(0,1,ht,dtype='f'))
    a,b=[np.interp(coord*q[-1],q,np.arange(len(q))) for coord,q in [(u,p['u']),(v,p['t'])]]
    ex=remap(p['extra'],a,b) if p['extra'] is not None else None
    x,y,h=remap(p['v'],a,b).transpose(2,0,1);X=abs(x)
    c,rough,metal,rel=texture()
    # depth from painted creases and fibre grain
    lum=c.mean(2).astype('f')
    l=np.log(lum+18)
    htfield=gaussian_filter(l,.52)-gaussian_filter(l,3.1)
    gy,gx=np.gradient(htfield*rel*1.34)
    n=np.stack([-gx,gy,np.ones_like(gx)],axis=2)
    n=n/np.linalg.norm(n,axis=2,keepdims=True)
    occ=remap(ao[idx],a,b) if idx in ao else np.ones((ht,w))
    mapped=np.stack([occ,np.clip(rough-.17*htfield,.19,.97),np.broadcast_to(metal,x.shape)],axis=2)
    for dst,src in [(base,c),(norm,(n+1)*127.5),(orm,mapped*255)]:
        dst[j-5:j+ht+5,i-5:i+w+5]=np.pad(np.clip(src+.5,0,255).astype('uint8'),((5,5),(5,5),(0,0)),mode="edge")
for d,key in [(base,'Pigment'),(norm,'Relief'),(orm,'Surface')]:Image.fromarray(d).save('work/'+key+'.png',compress_level=3)

