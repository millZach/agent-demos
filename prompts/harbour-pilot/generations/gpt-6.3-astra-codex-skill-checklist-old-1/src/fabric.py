"""Fine paint pass. No changes to UVs, skeleton, or modeled surfaces."""
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates,gaussian_filter
from pathlib import Path
import pickle
exec(open('build.py').read().split('# One skinned draw')[0])
_,_,atlas=pickle.load(open('work/patterns.bin','rb'))
maps=['Paint','Relief','ORM']
out=[np.array(Image.open('work/base/'+name+'.png')) for name in maps]
def edit(m,fn,depth=.45,small=0,rough=None,replace=False):
    X,Y,W,H=atlas[m]
    x,y,w,h=round(X*2048-.5),round((1-Y)*2048-.5),round(W*2048)+1,round(-H*2048)+1
    im,norms,texture=[o[y:y+h,x:x+w].astype('f') for o in out]
    U,V=gridxy(w,h)
    canvas=fn(U,V,im)
    if isinstance(canvas,tuple):canvas,bump=canvas
    else:bump=grey(canvas-im)
    prev=norms/127.5-1
    if replace:prev[:]=[0,0,1]
    gy,gx=np.gradient(gaussian_filter(bump,.62)*depth/24)
    n=unit(prev+np.stack([-gx,gy,np.zeros_like(gx)],-1))
    if rough is not None:texture[:,:,1]=rough*255
    if small:
        high=np.minimum(0,bump-gaussian_filter(bump,5))
        texture[:,:,0]*=np.clip(1+small*high/250,.7,1)
    for buf,part in zip(out,[canvas,(n+1)*127.5,texture]):
        buf[y-6:y+h+6,x-6:x+w+6]=np.pad(np.clip(part+.5,0,255).astype('uint8'),((6,6),(6,6),(0,0)),mode='edge')
    Image.fromarray(out[0][y:y+h,x:x+w]).save('work/'+m+'_panel.png')
def knit(u,v,im):
    # Alternating twisted Aran cables. Cord depth sorts each crossing.
    pos=(u-.5)*10
    idx=np.floor(pos+.5)
    x=pos-idx
    t=v*2*pi*5.4+.6*sin(idx*2)
    c=t+.08*sin(t*2)+.042*noise(u,22,8)
    sense=np.where(idx%2==0,1.,-1.)
    base=-17-13*G((abs(x)-.403)/.06)+8*cos(pos*2*pi*9)+7*sin(v*2*pi*48+pos*19)
    base+=16*G((abs(x)-.456)/.028)*sin(2*pi*v*56+abs(x)*76)
    for sign in [-1.,1.]:
        layer=sign*np.where(cos(c)>0,1,-1)
        center=layer*.183*sin(c)*sense
        distance=(x-center)/(.174+.026*cos(c)**2)
        phi=2*pi*(v*51+distance*.63*layer*sense)
        braid=4*cos(distance*8)+5*sin(phi*1.1)+9*cos(phi+.4*sin(distance*12))+6*cos(18*distance+cos(phi*.96))
        value=17-25*distance**2-7*distance+braid-17*G((abs(distance)-.9)/.21)
        value-=12*G((distance+.28)/.13)
        value+=3*cos(distance*28+sin(v*253+idx))
        # occlude the rear strand only near crossings
        if sign<0:value-=15*abs(cos(c))**5
        base=mix(base,value,smooth((1.15-abs(distance))/.26))
    light=base*1.24+grain(u,3.35)+noise(u,94,174)*2.3
    wool=a([204,182,151])+ch(light)
    return rgbmix(wool,im,.21),light
edit('wool',knit,.73,.44,.9,True)
def sleeve(u,v,im):
    angle=2*pi*u+3.65
    t=146+193*v
    z=t-(.14+.27*smooth((t-154)/60))*21*sin(angle)
    center=70+.433*(t-163)
    w=21-7*smooth((173-t)/25)
    x=221.7-center-3.8*smooth((190-z)/43)+9-w*sin(angle)
    front=sample(x,z)
    back=sample(910-center-2.-w*sin(angle),z+3.)
    side=sample(571+18*sin(v*pi)-24*cos(angle),z)
    P=rgbmix(back,front,smooth((cos(angle)+.46)/.88))
    P=rgbmix(P,side,smooth((sin(angle)-.68)/.25))
    # Suppress paper, piping from other pieces, and areas beyond the rolled cuff.
    mask=smooth((P[:,:,0]-59)/26)*smooth((P[:,:,0]-P[:,:,2]-23)/23)*smooth((t-152)/17)*smooth((324-z)/20)
    mask*=1-smooth((.43-u)/.15)*smooth((.42-v)/.19)
    raw=grey(P)
    detail=(raw-gaussian_filter(raw,(9,9)))*.92+.49*(raw-105)
    # Weathered ridges in the crook of the elbow.
    crease=t-254+8*cos(angle*2.0)-3*sin(angle*3+v*4)
    crease=(G((crease-16)/3)-.66*G((crease-9)/3))*G((v-.6)/.22)*9
    f=mask*np.clip(detail,-47,58)+crease
    torso=im+[5,2,-2]+ch(f*.89)
    return torso,f
edit('sleeve',sleeve,.31,.38,.68)
def trouser(u,v,im):
    theta=u*2*pi+pi/2
    t=335+341*v
    x=265+34*v+28*sin(theta)
    p=sample(x,t)
    mask=smooth((t-434)/74)*smooth((657-t)/32)*smooth((87-p[:,:,0])/38)
    diff=grey(p)-grey(soften(p,13))
    f=mask*np.clip(diff,-22,18)
    line=sin(942*v+u*71+2*sin(theta*4+v*15))
    w=sin(692*u-217*v+2*sin(v*40))
    f+=grain(u,2.15)+line*1.6+w*1.45
    return im+ch(f)+[.3,.3,2]
edit('denim',trouser,.49,.48,.79)
def oil(u,v,im):
    d=(u*(188+v*114))
    bottom=(1-v)*481
    f=.008*v*497
    fold=cos(12*pi*u+sin(v*3)-v*2.9)*6+cos(23*pi*u-v*2.34)*3.5
    crease=G((u-.84+.038*sin(3.1*v))/.034)*smooth((v-.25)/.28)*-12
    crease+=G((u-.877+.038*sin(3.1*v))/.032)*smooth((v-.27)/.31)*9
    worn=8*G((bottom-3)/4)+9*G((d-1.8)/2.3)-16*G((d-5)/1.25)
    thread=19*G((d-4.8)/.9)*smooth((sin(v*2*pi*133)+.1)*7)
    worn+=thread+15*G((bottom-5)/1.04)*smooth((cos(u*2*pi*103)+.19)*8)
    worn+=20*G((1-u)/.004)-19*G((1-u-.009)/.004)
    # Deepen pigment in fold valleys without changing the apparent light direction.
    f=fold+crease+worn
    return (im-[120,78,38])*[1.14,1.10,1.06]+[123,81,35]+ch(f),f
for s in (1,-1):edit('coat'+str(s),oil,.27,.3,.675)
def collar(u,v,im):
    edge=np.minimum.reduce([u,1-u,v*.99,(1-v)*.99])
    dist=(edge-.065)*74
    thread=26*G(dist/.86)*smooth((sin(93*u+145*v)+.48)*9)
    f=20*G((dist+1.7)/2)-26*G(dist/1.1)+thread
    return im+ch(f)+[0,-2,-4],f
edit('lapel',collar,.37,.58)
def cuff(u,v,im):
    pal=sample(575+49*(u-.5),309+37*v)
    detail=grey(pal)-grey(soften(pal,12))
    return im+ch(np.clip(detail,-24,27)*.55)+[3,0,-2]
edit('cuffs',cuff,.41)
def marine(u,v,im):
    p=sample(1555+61*u,545+159*v)
    f=grey(p)-grey(soften(p,6))
    return im+ch(f)+[0,1,0]
edit('scarf',marine,.9,.55)
def face(u,v,im):
    x=abs(u*380-190);t=v*408+25
    # Stipple the sun-browned jaw and temple into the neck with colour variations.
    a1=sample(1521+23*abs(np.sin(x*.072+v*4)),197+20*np.sin(v*21+.084*x))
    d=grey(a1-soften(a1,3))
    f=smooth((x-66)/39)*smooth((t-132)/42)*smooth((378-t)/30)
    new=im+ch(f*(noise(u,53,42)*5+4*sin((x+t*.33)*.54)+d*.51+grain(u,3.1)))
    band=smooth((x-73)/19)*smooth((t-212)/19)*smooth((355-t)/40)
    toned=soften(new,21)+.59*(new-soften(new,2.25))+ch(.68*d+noise(u,72,58)*3.6)
    new=rgbmix(new,toned,band)
    new+=ch(-11*G((t-151)/16)*G((x-42)/31))
    new+=ch(1.5*grain(u))
    return new+[.5,-1.4,-3]
edit('portrait',face,.12)
def eyes(u,v,im):
    x=(u-.5)*57;y=(v-.5)*57
    r=np.hypot(x,y)
    f=(1.-smooth((r-7)/2))*(-10)+7*G((r-7)/1.3)
    glint=G(np.hypot(x+2.35,y+1.91)/1.73)
    return rgbmix(im+ch(f),[255,250,219],glint)
edit('iris',eyes,.01)
for name,im in zip(maps,out):Image.fromarray(im).save('work/'+name+'.png',compress_level=6)
