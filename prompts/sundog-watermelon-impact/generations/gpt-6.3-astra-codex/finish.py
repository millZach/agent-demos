"""Lens finishing on our Cycles plates. Includes the optical match, dust, refraction and halation."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
import numpy as np,cv2,math,json,time,sys,re,argparse
from pathlib import Path
from functools import lru_cache
cv2.setNumThreads(3)
parser=argparse.ArgumentParser()
parser.add_argument('src')
parser.add_argument('dest')
parser.add_argument('--select',default='')
parser.add_argument('--wait',action='store_true')
parser.add_argument('--skip',action='store_true')
args=parser.parse_args()
src=Path(args.src);dest=Path(args.dest);dest.mkdir(exist_ok=True)
def rgb(a,b,c):
    return np.array([c,b,a],dtype='f')
def sat(x):return np.clip(x,0.,1.)
def ss(a,b,x):
    u=sat((x-a)/(b-a))
    out=u*u*(3.-2.*u)
    return float(out) if np.ndim(out)==0 else out
def bell(x):return np.exp(-x*x)
def lerp(a,b,x):return a+(b-a)*x
def read(f):
    file=src/('%04d.png'%f);meta=file.with_suffix('.json')
    while args.wait and not meta.exists():time.sleep(.41)
    im=cv2.imread(str(file))
    if im is None:raise RuntimeError(file)
    return im.astype('f')*(1./255.),json.loads(meta.read_text())
def blur(a,k):
    return cv2.GaussianBlur(a,(0,0),k)
def init(im):
    global H,W,h,w,gridx,gridy,X,Y,U,V,R,grain,surface,vignette,rolloff
    H,W=im.shape[:2];w=min(W,384);h=w*5//4
    gridy,gridx=np.indices((H,W),dtype='f')
    Y,X=np.indices((h,w),dtype='f')
    X=(X+.5)/w;Y=(Y+.5)/h
    U=X-.5;V=(Y-.5)*1.25;R=np.sqrt(U**2+V**2)
    rnd=np.random.default_rng(610)
    grain=rnd.normal(size=(288,288)).astype('f')
    surface=np.zeros((512,512),dtype='f')
    for k in range(3,10):
        n=2**k
        a=rnd.standard_normal((n,n),dtype='f')
        pad=2*(512//n)
        tile=cv2.resize(np.pad(a,2,mode="wrap"),(512+2*pad,512+2*pad),interpolation=cv2.INTER_CUBIC)
        surface+=tile[pad:-pad,pad:-pad]*(.608**(k-3))
    surface/=(surface.std()+1.e-7)
    vignette=up(1-.207*R**2-.147*R**4)
    t=np.arange(256,dtype='f')/255
    rolloff=np.stack([np.interp(t,[0.,.077,.22,.5,.73,.89,1.],y) for y in [
        [.039,.081,.207,.48,.715,.862,.965],
        [.024,.071,.213,.494,.75,.917,.991],
        [.022,.063,.21,.525,.79,.946,1.]
    ]],axis=1).astype('f')
def up(a):
    return a if a.shape[:2]==(H,W) else cv2.resize(a,(W,H),interpolation=cv2.INTER_LINEAR)
def layer(a):return up(a)[:,:,None]
def fog(x,y):
    return cv2.remap(surface,np.asarray(x,dtype='f'),np.asarray(y,dtype='f'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
def flicker(x,y):
    return cv2.remap(grain,np.asarray(x,dtype='f'),np.asarray(y,dtype='f'),cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP)
def refract(im,du,dv):
    return cv2.remap(im,gridx+up(np.asarray(du,dtype='f'))*W,gridy+up(np.asarray(dv,dtype='f'))*W,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
def atmosphere(im,f,meta):
    # Windblown dust, rendered as a low-contrast moving veil against the set.
    if f<=90 or 96<=f<=164 or f>=319:
        p=ss(96,115,f)*(1-ss(144,164,f)) if 90<f<165 else 1.
        y0=.646 if f<91 else .63
        n=fog(161*X-.46*f,475*Y+.059*f)
        veil=bell((Y-y0+.015*n)/.163)*sat(.42+.29*n)*.104*p
        if f>=319:veil*=ss(319,343,f)*.67
        if 90<f<165:veil*=.37
        im=lerp(im,rgb(.974,.761,.533),layer(veil))
    if 1<=f<=38 or 322<=f<=361:
        sun=meta['sun']
        if sun[2]>0 and -.4<sun[0]<1.4:
            dx=X-sun[0];dy=(Y-sun[1])*1.25;dist=np.sqrt(dx*dx+dy*dy)
            glow=.13*bell(dist/.295)+.112*bell(dist/.108)+.084*bell(dist/.034)
            glow+=.022*bell(dy/.0024)*bell(dx/.147)
            a=(.5-sun[0]);b=(.5-sun[1])*1.25
            for pos,diam,strength in [(.79,.022,.033),(1.17,.048,.043),(1.077,.012,.024)]:
                d=np.sqrt((U-pos*a)**2+(V-pos*b)**2)
                glow+=strength*(.4*bell((d-diam)/.009)+.3*bell(d/diam))
            amp=(1-ss(25,38,f)) if f<91 else ss(322,334,f)*(1-ss(338,361,f))
            im+=(1.-im)*layer(glow*amp)*rgb(1.,.691,.343)
    return im
def scope(im,f):
    t=ss(23,52,f)
    if t==0:return im
    # Refraction fluctuates vertically in broad rising bands, plus fine jitter.
    n=flicker(X*5.8+f*.053+2*np.sin(Y*8),Y*71+.33*f)
    n2=flicker(X*6.4-.031*f,Y*42+.288*f)
    amp=(.33+.67*bell(V/.294))*ss(18,55,f)
    radius=.457+.444*(1-t)**1.71
    r=R/radius
    warp=t*.042*r**4
    im=refract(im,U*warp+.00169*amp*n,V*warp+.00257*amp*n2)
    chroma=np.asarray(up(np.clip(r,0,1.2)**4)*t,dtype=np.float32)
    im[:,:,0]=cv2.remap(im[:,:,0],gridx+(gridx-W*.5)*.0057*chroma,gridy+(gridy-H*.5)*.0057*chroma,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
    pupil=(1-ss(.963,1.004,r))*(1-.171*r**3)
    ring=.087*bell((r-1.019)/.015)+.024*bell((r-1.075)/.036)+.016*bell((r-1.19)/.075)
    rim=layer(ring*(.51-.3*np.sin(np.arctan2(V,U)+.721)))*rgb(.815,.907,1.0)
    glass=im*rgb(.961,1.018,1.043)*layer(np.maximum(0,pupil))
    return lerp(im,glass+rim+rgb(.012,.014,.021),float(t))
@lru_cache(maxsize=1)
def scope_end():return scope(atmosphere(read(90)[0],90,read(90)[1]),90)
@lru_cache(maxsize=1)
def glass_start():return read(91)[0]
def glint(im,f,meta):
    if not 161<=f<=197:return im
    x,y,z=meta['flash'];u=X-x;v=(Y-y)*1.25;rad=np.sqrt(u*u+v*v)
    tm=f-165.
    if tm>=-1 and z>0 and x>-.85:
        noise=fog(X*462+f*3.8,Y*506-f*1.73)
        amp=math.exp(-((tm-.59)/1.53)**2)+.49*math.exp(-((tm-3.1)/3.07)**2)
        spread=.081+max(0,tm)*.0066
        side=np.arctan2(v,u)
        burst=bell(rad/(spread*(.99+.161*noise+.159*np.sin(6*side)+.057*np.sin(19*side))))
        burst+=.61*bell((u-.081)/.143)*bell(v/.038)*(1+.119*noise)
        streak=bell(v/.0064)*bell(u/.49)*.26+.54*bell(rad/.28)+.11*bell(rad/.626)
        im+=layer(amp*streak)*rgb(.981,.538,.217)
        im+=layer(amp*burst)*rgb(2.61,1.367,.448)
        im+=layer(amp*bell(rad/.046))*rgb(1.44,1.45,1.37)
    # Amber parallax cloud at the flash, rising, then falling back into the sand.
    r=max(0.,tm)/20
    opacity=ss(163,169,f)*(1-ss(175,196,f))
    if opacity>0:
        cloud=fog((X+.61*r)*301,(Y+.21*r)*323)
        fine=fog((X+.27*r)*725,(Y+.29*r)*724)
        midx=.99-r*.734
        z=.87-.661*r+.297*r*r
        spread=.082+.39*r
        dust=bell((X-midx)/(.13+.69*r))*bell((Y-z+.033*cloud)/spread)
        dust*=sat(.75+.354*cloud+.09*fine)
        smoke=bell((X-midx+.106*r)/(.087+.42*r))*bell((Y-.49+.189*r+.03*cloud)/(.031+.121*r))
        dust=opacity*sat(.72*dust+.42*smoke*sat(.69+cloud*.193))
        im=lerp(im,rgb(.924,.739,.527),layer(dust))
    return im
def wave(im,f,meta):
    # The leading meniscus and wake use the projected position of the cameo.
    amp=ss(172,197,f)*(1-ss(327,348,f))
    if amp<=0:return im
    tx,ty,_=meta['tip'];bx,by,_=meta['tail']
    ax=tx-bx;ay=(ty-by)*1.25
    L=max(.07,math.hypot(ax,ay))
    vx=ax/L;vy=ay/L
    px=X-tx;py=(Y-ty)*1.25
    a=(px*vx+py*vy)/L
    b=(-px*vy+py*vx)/L
    # Draw only outside the copper surface.
    r=(a+.438)**2/.576**2+b*b/.232**2
    outside=ss(1.023,1.485,r)
    bow=a-.082+2.05*b**2
    envelope=bell(b/.552)*outside
    noise=fog(216*X+f*7.1,261*Y+.37*f)
    wake=bell((abs(b)-.248+.018*noise)/.069)*ss(-.29,-.938,a)
    distort=(.021*bell(bow/.035)-.009*bell((bow-.081)/.049))*envelope
    curl=outside*wake*(.004*noise+.0031*np.sin(a*23+.48*f))
    im=refract(im,(distort*vx+curl*vy)*L*amp,(distort*vy+curl*vx)*L*amp)
    rim=(.069*bell((bow-.014)/.0095)-.029*bell((bow+.0045)/.017))*envelope
    im+=layer((rim+.038*wake)*amp)*rgb(.93,.954,1.)
    # A short, horizontal exposure smear is restricted to the distant landscape.
    half=max(1,int(W*.014))
    washed=cv2.blur(im,(half*2+1,1))
    im=lerp(im,washed,layer(outside*.56*amp))
    return im
def aftermath(im,f,meta):
    if f<393:return im
    cx,cy,depth=meta['hero']
    t=meta['time']
    # Fine atomized juice hangs behind the larger solid fragments.
    if 393<=f<=460:
        fogamp=ss(393,430,f)*(1-ss(432,460,f))
        n=fog(X*301+f*.59,Y*344+f*.51)
        d=((X-cx-.097)**2+(1.25*(Y-cy)+.103)**2)**.5
        inner=bell((d-.29-.53*t)/.291)*sat(.58+.31*n)
        im=lerp(im,rgb(.976,.354,.204),layer(.135*fogamp*inner))
    if f>=433:
        a=(f-437)/30
        n=fog(X*317-11*a,Y*558+6.7*a)
        n2=fog(X*661-21*a,Y*1067+8*a)
        z=.787-.139*math.sin(min(1.75,max(0,a))*1.56)+.012*a
        phase=ss(433,455,f)*(1-.83*ss(461,544,f))
        valley=bell((Y-z+.029*n)/.152)
        waft=valley*sat(.38+.317*n+.092*n2)*phase
        im=lerp(im,rgb(.876,.675,.465),layer(waft*.303))
    return im
def grade(im):
    # Low density amber halation, cool blacks, mild optical falloff.
    im=np.asarray(im,dtype=np.float32)
    small=cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA)
    lum=.225*small[:,:,2]+.682*small[:,:,1]+.093*small[:,:,0]
    high=np.maximum(small-.694,0.)*ss(.615,.925,lum)[:,:,None]
    bloom=.346*blur(high,max(1,.0081*w))+.331*blur(high,max(2,.04*w))
    im+=up(bloom)*rgb(1.,.785,.488)
    im*=vignette[:,:,None]
    luma=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
    im=.976*im+.024*luma[:,:,None]
    code=np.uint8(np.clip(255*im+.5,0,255))
    return cv2.LUT(code,np.uint8(rolloff.reshape((256,1,3))*255+.5))
def finish(f,im,meta):
    im=atmosphere(im,f,meta)
    if f<=90:
        im=scope(im,f)
        if f>82:im=lerp(im,glass_start(),float(ss(82,98,f)))
    elif f<98:im=lerp(scope_end(),im,float(ss(82,98,f)))
    im=glint(im,f,meta)
    im=wave(im,f,meta)
    im=aftermath(im,f,meta)
    return grade(im)
if args.select:
    selected=[]
    for s in args.select.split(','):
        if '-' in s:
            a,b=map(int,s.split('-'));selected.extend(range(a,b+1))
        else:selected.append(int(s))
else:selected=range(1,601)
started=time.perf_counter()
for f in selected:
    file=dest/('%04d.png'%f)
    if args.skip and file.exists():continue
    im,meta=read(f)
    if 'W' not in globals():init(im)
    out=finish(f,im,meta)
    assert cv2.imwrite(str(file),out,[cv2.IMWRITE_PNG_COMPRESSION,1])
    if f%20==0 or len(selected)<75:print('finished',f,'time %.2f'%(time.perf_counter()-started),flush=True)

