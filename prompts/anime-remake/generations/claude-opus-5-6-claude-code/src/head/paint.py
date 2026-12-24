"""paint.py - draws the pictures that lie on the skin and in the iris (runs anywhere with PIL)."""
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
N=4096;X0,Z0,W=-.1,1.50,.2     # metres covered: x -0.1..0.1, z 1.50..1.70
px=lambda x,z:((x-X0)/W*N,(1-(z-Z0)/W)*N)
def crv(K,n=60):
    from face import crv as c; return c(np.array(K,float),np.linspace(0,1,n))
def poly(d,P,v): d.polygon([px(*p) for p in P],fill=v)
def stroke(d,K,w,v=255,taper=(0,0),n=80):
    """tapered line; w in metres at the thickest"""
    P=crv(K,n);u=np.linspace(0,1,n);T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1)[:,None];M=np.stack([-T[:,1],T[:,0]],1)
    a,b=taper;h=w/2*np.clip(np.where(u<.5,a+(1-a)*np.sin(np.pi*u)**.7,b+(1-b)*np.sin(np.pi*u)**.7),0,1)[:,None]
    poly(d,np.r_[P+M*h,(P-M*h)[::-1]],v)
def L(): im=Image.new('L',(N,N),0);return im,ImageDraw.Draw(im)
def blur(im,m): return im.filter(ImageFilter.GaussianBlur(m/W*N))
def skin():
    # R: designed shade (drawn, hard edge)  G: warmth (soft)  B: ink
    R,r=L();G,g=L();B,b=L()
    # under the nose: small triangle leaning to one side
    poly(r,[(-.0066,1.6012),(-.0030,1.6018),(.0030,1.6018),(.0068,1.6012),(.0036,1.5970),(.0006,1.5945),(-.0040,1.5975)],255)
    # under the lower lip
    K=crv([(-.0080,1.5640),(0,1.5630),(.0080,1.5640)]);K2=crv([(.0080,1.5640),(0,1.5610),(-.0080,1.5640)]);poly(r,np.r_[K,K2],150)
    # eye sockets: a thin shade between brow and lid
    for s in (1,-1):
        K=crv([(s*.0125,1.6440),(s*.0160,1.6520),(s*.026,1.6560),(s*.042,1.6560),(s*.054,1.6480)]);K2=crv([(s*.054,1.6480),(s*.040,1.6525),(s*.026,1.6520),(s*.0175,1.6455),(s*.0125,1.6440)])
        poly(r,np.r_[K,K2],150)
        # warmth on the cheek, ear side and nose
        x,z=px(s*.040,1.6120);g.ellipse([x-300,z-130,x+300,z+130],fill=120)
    x,z=px(0,1.606);g.ellipse([x-170,z-90,x+170,z+90],fill=90)
    G=blur(G,.006)
    # nostrils, philtrum hint
    for s in (1,-1): stroke(b,[(s*.0024,1.5980),(s*.0046,1.5990),(s*.0066,1.6012)],.0012,255)
    Image.merge('RGB',(R.filter(ImageFilter.GaussianBlur(3)),G,B.filter(ImageFilter.GaussianBlur(1.5)))).save('tx_skin.png')
    # marks: R war paint, G scar, B upper lip tone
    R,r=L();G,g=L();B,b=L()
    for s in (1,-1):
        for z0,l,w in ((1.6190,.021,.0052),(1.6085,.016,.0044)):
            K=np.array([(.0330+.001*(z0<1.61),z0),(.0330+l*.5,z0+.0020),(.0330+l,z0+.0062)]);P=crv(K,40);u=np.linspace(0,1,40)
            h=w/2*np.where(u<.12,(u/.12)**.5*.85,.85+.15*np.sin(u*2))*(1-np.clip((u-.45)/.55,0,1)**1.7)
            T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1)[:,None];M=np.stack([-T[:,1],T[:,0]],1)
            P=np.r_[P+M*h[:,None],(P-M*h[:,None])[::-1]]*[s,1];poly(r,P,255)
    # scar through his right brow (our left)
    stroke(g,[(-.0465,1.6780),(-.0440,1.6700),(-.0425,1.6600)],.0016,255)
    # small lights: nose, lower lip
    stroke(b,[(-.0012,1.6150),(-.0016,1.6110),(-.0010,1.6078)],.0022,255)
    Image.merge('RGB',(R.filter(ImageFilter.GaussianBlur(2)),G.filter(ImageFilter.GaussianBlur(2)),B)).save('tx_marks.png')
def iris():
    S=1536;y,x=np.mgrid[0:S,0:S]/(S-1)*2-1;y=-y;r=np.hypot(x,y);a=np.arctan2(y,x)
    h=lambda s:np.array([int(s[i:i+2],16) for i in (1,3,5)],float)/255
    st=lambda v,e,s:np.clip((v-e+s)/(2*s),0,1)
    c=np.ones((S,S,3))*h('#e88a1e')
    def over(m,col): 
        nonlocal c;c=c*(1-m[...,None])+h(col)*m[...,None]
    over(st(y,-.05+.10*np.cos(a*1),.30)*.9,'#9a3c14')            # darker towards the lid
    over(st(y,.42,.05),'#4a1420')                             # hard shade from the lid
    # crescent of light below
    cr=st(.80-np.hypot(x,(y+.02)),0,.02)*st(np.hypot(x,(y-.42)/1.02)-.86,0,.03);over(cr,'#ffd463')
    cr=st(.72-np.hypot(x,(y+.02)),0,.02)*st(np.hypot(x,(y-.42)/1.02)-.98,0,.03);over(cr,'#fff3b0')
    # a few rays
    rays=(np.sin(a*17+1.3)*np.sin(a*7+.4)>.45)*st(r,.42,.03)*st(.78-r,0,.02)*(y<.35);over(rays*.45,'#ffc24a')
    # slit of darker ring and pupil
    over(st(r,.405,.012)*st(.47-r,0,.012)*.55,'#7a2a14')
    over(st(.36-np.hypot(x*1.12,y),0,.015),'#1d0a1c')
    over(st(r,.86,.02),'#33101f')                              # outline
    Image.fromarray((np.clip(c,0,1)*255).astype(np.uint8)).resize((768,768),Image.LANCZOS).save('tx_iris.png')
if __name__=='__main__':
    skin();iris()
