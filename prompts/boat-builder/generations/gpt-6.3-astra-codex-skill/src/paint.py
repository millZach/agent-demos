"""Surface relief, cavity, patina and fibre maps for the yard clothes."""
import numpy as np,os,json
from PIL import Image,ImageDraw
from scipy import ndimage as nd
from math import pi
from colors import a as ref
from numpy import sin,cos,exp,minimum as mn,maximum as mx
sat=lambda x:np.clip(x,0,1)
def smooth(a,b,x):
    t=sat((x-a)/(b-a));return t*t*(3.-2.*t)
def im(name):return np.array(Image.open(name).convert('RGB'),dtype='f')/255
def img(c):return Image.fromarray(np.round(sat(c)*255).astype('uint8'))
def out(name,c):img(c).save('tex/'+name+'.png')
def bnoise(w,h,s,sy=None):
    n=R.normal(size=(max(2,int(h/(sy or s))),max(2,int(w/s)))).astype('f')
    return np.array(Image.fromarray(n).resize((w,h),Image.Resampling.BICUBIC))
def coord(w,h):
    global u,v,x,y,H,W,noise
    H,W=h,w
    y,x=np.mgrid[0:h,0:w].astype('f')+.5
    u=x/w;v=y/h
    noise=lambda s,t=None:bnoise(w,h,s,t)
def normal(z):
    gy,gx=np.gradient(z)
    return np.stack([-gx,gy,np.ones_like(gx)],-1)/np.sqrt(1+gx*gx+gy*gy)[...,None]*.5+.5
def orm(ao,rough,metal=0):
    return np.stack(np.broadcast_arrays(ao,rough,metal),axis=-1)
def locks():
    coord(512,512)
    # strand direction along V, loose warping for ripples
    p=x+6.8*noise(31,84)+2.37*noise(12,69)+2*sin(v*14+u*8)
    def f(s,t):return nd.map_coordinates(noise(s,t),[y,p],order=1,mode='wrap')
    band=f(19,168); strand=f(3.7,185); fine=f(1,96); glow=noise(56,54)
    z=.52*band+.33*strand+.115*fine+.05*glow
    out('Wave',(np.array([53,40,33])+((band*6.9+strand*12.5+fine*17+glow*4.1)[...,None])*[1,.91,.77])/255)
    out('Wave.n',normal(z*.59));out('Wave.o',orm(.91+.055*band+.038*strand,.69-.031*fine-.055*band))
def arms():
    c=im('tex/Arm.png');coord(c.shape[1],c.shape[0])
    t=(1-v)
    q=smooth(0,.18,t)
    n=noise(2)*1.8+noise(12)*2.+noise(46)*3.3
    # faint pigment and branching tendons
    pig=mx(noise(3)-1.8,0)**1.35*22+mx(noise(1.3)-2.2,0)*19
    for i in range(65):
        xx=R.random(); yy=R.random();pig+=R.uniform(16,42)*exp(-((u-xx)**2+((v-yy)*1.55)**2)/R.uniform(.000003,.000023))
    val=0
    for s in [.73,.85,.24,.39,.53]:
        zz=u-s-.015*sin(13*v+s*65)-.003*sin(45*v+s*65)-.074*(v-.45)
        val+=exp(-(zz/.008)**2)*(.5+.5*sin(v*16+s*41))
    tint=q[...,None]*((n-pig)[...,None]*[.96,1,.95]-val[...,None]*[11,3,2])
    c+=tint/255
    # Fine scattered sun spots over deeper tones and the extensor tendon.
    v2=smooth(.0,.38,t)
    streak=exp(-((u-.75+.06*sin(t*5))/.026)**2)*smooth(.53,.17,t)
    c-=((2.9*streak+1.8*noise(1.8)+mx(0,noise(1.6)-1.81)*19.0)*v2)[...,None]/255
    c+=((-.017*streak+.014*noise(5))*v2)[...,None]*[.4,.9,1.2]
    # Narrow oblique elbow folds and the line over the brachioradialis.
    inner=exp(-((u-.263)/.13)**2)
    elb=(t-.92+.082*sin(u*11))
    fold=(exp(-(elb/.009)**2)*.84+exp(-((elb+.026)/.008)**2)*.43)*inner
    hollow=exp(-((u-.24)/.065)**2-((t-.885)/.147)**2)
    long=exp(-((u-.39-.089*t+.017*sin(9*t))/.016)**2)*sin(t*pi)**2
    c-=(fold*26+hollow*18+long*10)[...,None]*[.81,1.,.98]/255
    c+=((.012*noise(1.9)+.009*noise(7.0))*(1.-q))[...,None]
    # A narrow wrist crease and subtle change of plane immediately above the palm.
    cw=exp(-((t-.023-.013*cos(u*21.))/.005)**2)*exp(-((u-.248)/.12)**2)
    c-=cw[...,None]*[.047,.065,.069]
    out('Arms',c*[.994,.982,.958])
    out('Arms.n',normal(-.22*cw+(noise(1.2)*.032+noise(5)*.071+val*1.18+noise(32,8)*.19+long*1.44-hollow*.61-fold*1.08)*q))
    out('Arms.o',orm(1-.22*smooth(.81,1,t),im('tex/Arm.r.png')[:,:,0]))
    r=im('tex/Hand.r.png')[:,:,0];c=im('tex/Hand.png')
    coord(c.shape[1],c.shape[0])
    mask=im('mesh-wizard/hands/mask1.png')
    fade=im('mesh-wizard/hands/mask2.png')[:,:,2]
    m=mask[...,0]-.5
    d=(noise(1.6)*2.27+noise(6)*2.2+noise(19)*2.09-mx(noise(1.7)-1.92,0)*23)*fade
    d-=((mx(0,noise(3.)-2.02)*21.5+mx(0,noise(2.1)-2.18)*32.)*fade)*(mask[:,:,2]<.3)
    import ast
    lines=ast.literal_eval(open('mesh-wizard/hands/hands.py').read().split('LINES = ')[1].split('# broader')[0].strip())
    surface=Image.new('L',(1024,1024));draw=ImageDraw.Draw(surface)
    for k,l in enumerate(lines):
        if 12<=k<16:continue
        pts=np.array(l,dtype=float)
        for _ in range(3):
            pts=np.concatenate([pts[:1],np.stack((pts[:-1]*.75+pts[1:]*.25,pts[:-1]*.25+pts[1:]*.75),axis=1).reshape(-1,2),pts[-1:]])
        draw.line([tuple(p) for p in pts],fill=178 if k<12 else 130,width=3)
    crease=nd.gaussian_filter(np.array(surface,dtype='f')/255,1.6)
    c=(c+d[...,None]/255.)*[1.,.98,.955]-(crease[...,None]*[.13,.137,.118]+np.maximum(0,m[...,None])*.122)
    c-=((.047*mask[:,:,2]+.018)*fade)[...,None]*[.61,1.04,.90]
    c+=((noise(2.)*.014+noise(5)*.009)*(1.-fade))[...,None]
    # Wrinkle colour, slight ruddiness at distal joints and a pale, worn free edge
    c-=(.29*mx(0,m)*fade)[...,None]*[.42,.66,.6]
    c+=((mask[:,:,1]**2)*-.038)[...,None]
    c+=(smooth(.08,.49,fade)*(.64*mask[:,:,2]+.34))[...,None]*[.036,.068,.075]
    nail_edge=nd.gaussian_filter(mask[:,:,1],4.2)
    c+=(np.maximum(m,0.)*nail_edge*1.1)[...,None]*[.35,.30,.255]
    c+=(nail_edge-mask[:,:,1])[...,None]*[.11,.079,.061]
    out('Hands',c)
    no=im('mesh-wizard/hands/normal.png')
    no+=normal((.048*noise(1.1)+.06*noise(3.5)-crease*.79)*fade)-[.5,.5,1]
    out('Hands.n',no)
    out('Hands.o',orm(1-.52*mx(0,m)*(1.-nail_edge*.62),r))
    rr=im('tex/Face.r.png')[:,:,0]
    c=im('tex/Face.png')
    grey=c.mean(-1);ao=sat(1.+np.minimum(grey-nd.gaussian_filter(grey,4),0)*.46)
    out('Face.o',orm(ao,rr))
if __name__=='__main__':
    R=np.random.default_rng(850)
    locks();arms()
