from forge import *
from garb import tri
digits=['Pinky','Ring','Middle','Index','Thumb']
# MCP, PIP, DIP and tips
joints=np.array([
 [(148.35,575,391),(147.9,574.8,405),(147.4,574.2,416),(147.15,572.6,425.3)],
 [(158.85,575.4,392),(163.9,575,410),(167,574,422.7),(170.65,571.9,432.25)],
 [(169.75,575,389.4),(177.7,575.1,407.4),(183.55,573.4,419.4),(188.7,570.6,428.15)],
 [(179.5,574,383.35),(189.8,574.5,395.3),(197.6,572.5,404.8),(205.6,569.8,412.35)],
 [(164,568,356),(180.6,569.4,357.1),(192.3,571.3,357.9),(202.2,573.8,354.2)]])
def handtex(x,y,z,u,v):
    dx=abs(x)
    a=sample(232+dx,z)
    b=sample(910-dx,z)
    q=sample(376+tri(y*.09)*23,364+tri((z-334)*.047)*13)
    base=mix(a,b,S(y,571,577))
    base=mix(base,q,np.maximum(S(base[...,2],127,166),S(base[...,0],136,99)))
    return dict(col=tint(base*.97+.85,1+.042*noise(x+y,z,.63)),rough=.68,bump=.59)
def digitweight(s,k,hand=False):
    name=digits[k]
    def weight(x,y,z,u,v):
        if hand:
            return Wpair('Forearm'+side(s),'Hand'+side(s),S(z+.33*(abs(x)-146),335,362))
        # longitudinal parameters of the supporting loops
        suf=side(s)
        if v<.285:return Wpair('Hand'+suf,name+'1'+suf,S(v,-.015,.178))
        if v<.659:return Wpair(name+'1'+suf,name+'2'+suf,S(v,.28,.512))
        return Wpair(name+'2'+suf,name+'3'+suf,S(v,.642,.812))
    return weight
def yawhand(p):
    x,y,z=p[...,0],p[...,1],p[...,2]
    return cols(x,y-.49*(abs(x)-145.-.397*(z-344))*S(z,332,370),z)
def hand(s):
    first=len(mesh)
    suf=side(s)
    # back and palm meet in a single ring under the cuff
    rings=[(140.1,576,332,11.4,10.8),(143,575,340,11.6,11.15),
     (146.2,574,347,12.7,11.75),(149.1,573,353.4,13.65,11.95),
     (153.2,573,360.2,17.35,11.72),(156,573.4,366,18.9,10.85),
     (158.9,574.2,373,19.9,9.07),(161.6,574.8,379.8,20.85,7.62)]
    P=[]
    for j,(x,y,z,w,d) in enumerate(rings):
        t=np.arange(33)/16*pi
        a=-np.cos(t)
        # shallow cup, fleshy thenar and hypothenar
        f=-np.sin(t)
        X=x+w*a*.943
        Y=y+d*f+.86*a*a
        Z=z-w*a*.338
        Y-=2.72*g(j-4.4,1.4)*g(a-.6,.33)*S(-f,0,.63)
        Y+=1.64*g(j-5,1.4)*g(a,.46)*S(-f,.1,.57)
        P.append(cols(s*X,Y,Z))
    # first webbing row
    ends=np.array([(143,576.55,389.65),(153.4,575.5,392.1),(164.57,575.85,391.25),(175.14,575,387.34),(184.4,574.6,379.76)])
    end=np.empty((33,3))
    for i in range(17):
        j=min(3,i//4)
        a=i/4-j
        C=lerp(ends[j],ends[j+1],a)
        h=(4.72+(.62 if j in [1,2] else 0))*sin(a*pi)**.52
        T=C.copy();T[0]*=s
        end[i]=T+[0,-h,0]
        end[32-i]=T+[0,h,0]
    P[-1]=lerp(P[-1],end-[s*2.5,0,7],.69)
    P[-2]=lerp(P[-2],end-[s*5.,0,13.3],.28)
    P.extend([lerp(P[-1],end,.61),end]);P=np.array(P)
    wt=digitweight(s,0,True)
    shared='Glove'+suf
    for j1,j2,i1,i2 in [(0,3,0,32),(3,5,0,14),(3,5,18,32),(5,len(P)-1,0,32)]:
        sheet('Palm',P[j1:j2+1,i1:i2+1],handtex,(int(5.8*(i2-i1)),int(16.8*(j2-j1))),wt,rev=s<0,joint=shared)
    for k in range(5):
        if k==4:
            indices=[(3,14),(3,15),(3,16),(3,17),(3,18),(4,18),(5,18),(5,17),(5,16),(5,15),(5,14),(4,14),(3,14)]
            start=np.array([P[j,i] for j,i in indices])
        else:
            start=np.array([end[i] for i in list(range(k*4,k*4+5))+list(range(32-k*4-3,32-k*4+1))])
        A=joints[k].copy();A[:,0]*=s
        # Resample at the knuckles, keep round loops for flexion
        values=[.21,.63,.88,1.,1.19,1.66,1.91,2.06,2.33,2.69,2.883,2.985]
        r=[4.39,4.81,5.05,4.97,6.65][k]
        radii=np.array([1,.984,.952,.957,.887,.844,.847,.81,.774,.744,.589,.288])*r
        centers=CubicSpline([0,1,2,3],A)(values)
        tangent=unit(np.gradient(centers,axis=0))
        cross=unit(np.cross([0,1,0],tangent))*s
        dorsal=unit(np.cross(tangent,cross))*s
        if k==4:
            # choose cyclic correspondence to thumb opening by minimal squared distance 
            a=np.linspace(0,pi*2,13)
            best=1.e10
            for sign in [-1,1]:
                for ang in np.arange(12)*pi/6:
                    test=centers[0]+r*(cross[0]*np.cos(a*sign+ang)[:,None]+dorsal[0]*np.sin(a*sign+ang)[:,None])
                    err=np.linalg.norm(test-start)
                    if err<best:best=err;theta=a*sign+ang;rev=(s*sign<0)
        else:
            theta=np.linspace(pi,3*pi,9);rev=s<0
        V=centers[:,None,:]+radii[:,None,None]*(cross[:,None,:]*np.cos(theta)[None,:,None]+dorsal[:,None,:]*np.sin(theta)[None,:,None]*1.015)
        V[0]=lerp(start,V[0],.82)
        def fingertex(x,y,z,u,v,k=k):
            xx=abs(x)
            f=handtex(x,y,z,u,v)['col']
            c=sample(374+tri((y+x*.05)*.086)*21,365+tri((z-336)*.042)*14)
            # sun-freckled dorsal surface, creases and inset shell nails
            L=(g(v-.33,.012)+g(v-.65,.014))*.135
            f=mix(f,c,S(v,.22,.41)*.22)
            if k!=4:
                delta=(u-.75)*2*pi
                nail=S((delta/.86)**4+((v-.862)/.109)**4,1.4,.68)
                f=mix(f,[192,142,119],nail*.74)
                f=tint(f,1+.18*g(v-.953,.014)*nail)
            f=tint(f,1-L)
            return dict(col=f,bump=.66,rough=.67)
        sheet('Jointed '+digits[k],np.concatenate([start[None],V]),fingertex,(70,118),digitweight(s,k),rev=rev,loop=True,cap=2,joint=shared)
    for patch in mesh[first:]:
        original=patch.tex
        patch.p=yawhand(patch.p)
        def painted(x,y,z,u,v,original=original):
            yo=y+.49*(abs(x)-145.-.397*(z-344))*S(z,332,370)
            info=original(x,yo,z,u,v)
            c=info['col']
            info['col']=c+(c-gaussian_filter(c,(2.8,2.8,0)))*.62
            return info
        patch.tex=painted
