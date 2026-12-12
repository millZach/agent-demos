# Evaluated at continuous time. This module and geometry.py are packed into final.blend.
import json
import math
import numpy as np
from functools import lru_cache
if 'wire' not in globals():
    from geometry import *
    from score import events
wire=lru_cache(None)(wire)
ORDER='ABCD'
LANES={}
for name in ORDER+'W':
    b=int(name in 'CDW')
    f={'A':.646,'B':.345,'C':.316,'D':.669,'W':.5}[name]
    key=[]
    for e in events:
        if e['lane']==name:
            i=TUNES[b].index(e['pitch'])
            t=e['t']-120
            a,h,n=wire(b,i)
            frac=f+(.043*sin(t*3.41) if name!='W' else 0)
            if name=="C" and i==2:frac=.507
            if name=="B" and i==11:frac=.398
            key.append((t,i,frac,mix(a,h,frac),n,e['velocity']))
    LANES[name]=key
@lru_cache(None)
def source(name):
    if name=='A':return startpos()
    if name=='B':
        p=edge(pi-.51)
        return p,p+V(.17,.024,-.198)
    if name=='C':
        p,d,u,v=section(-.5)
        s=p-.58*u+1.06*v
        return s,s+V(.2,-.018,.142)
    if name=='D':
        p,d,u,v=section(pi+.53)
        s=p-.58*u+1.06*v
        return s,s+V(-.086,-.042,.231)
motion_times={'A':(0,.38,19.37),'B':(3.94,4.61,19.26),'C':(11.45,12.08,20),'D':(12.2,12.92,20)}
PRESS=.090
JOIN=19.55
def strain(t,dt,v):
    amp=(.085 if t<1.3 else .070 if t<2.1 else .093 if t<3.55 else .111 if t<9.8 else .128)*(.57+.43*v)
    if dt<0:return 0
    if dt<PRESS:return amp*sin(dt/PRESS*pi*.5)
    q=dt-PRESS
    # Two full swings in the first half second. A finite tail prevents residual
    # offset on a repeated note.
    return amp*cos(tau*(3.92+.34*sin(2*t))*q)*math.exp(-3.92*q)*(1-S(q,.89,1.1))
def plane(t,b,i):
    a,h,n=wire(b,i)
    transverse=unit(np.cross(unit(h-a),n))
    sign=1 if (b or t<3.55 or 9<t<10.3) else -1
    if b and i==2:sign=-1
    if i==11:sign=1
    return n*.875+sign*transverse*sqrt(1-.875**2)
def basin():
    return atwire(1,7.5,.5)+wire(1,7.5)[2]*.346
def locate(t,name):
    keys=LANES[name]
    origin,tip=source(name)
    beg,free,end=motion_times[name]
    b=int(name in 'CD')
    if t<beg or (not b and t>=end) or b and t>=JOIN:return None
    r=.107 if name=='A' else .092
    if t<free:
        k=S(t,beg,free)
        if name=='A':
            scale=1.
            point=tip+V(-.085,-.035,-.094)*k
        else:
            scale=.04+.96*k
            point=mix(origin,tip,k)
        return point,unit(origin-point) if k or name=='A' else Z,r*scale,0.,k,origin
    t0=free
    q0=tip+(V(-.085,-.035,-.094) if name=='A' else 0)
    n0=keys[0][4];v0=0;w0=0
    first=True
    for t1,i,f,aim,n1,v1 in keys:
        if t<t1:break
        q0=aim;n0=n1;t0=t1;v0=v1;first=False;w0=.0067-.00016*i;i0=i
    else:
        if name in 'AB':
            t1=end;aim=origin;n1=n0;v1=0
        else:
            t1=JOIN
            aim=basin()+Y*(.092 if name=='C' else -.092)
            n1=wire(1,7.5)[2];v1=0
    dur=t1-t0
    dt=t-t0
    u=sat(dt/dur)
    tr=smooth((dt-.091)/(dur-.106))
    n=unit(mix(n0,n1,tr))
    c=0 if first else S(dt,0,.060)*(1-S(dt,.092,.202))
    if name=='A':r=.094+.013*(1-S(t,free,free+.35))
    if v1==0 and name in 'AB':r*=1-S(u,.77,.993)
    if first:
        point=mix(q0,aim+n1*(r+.0067-.00016*i),tr)
        point+=n*.121*sin(pi*u)
    else:
        base=mix(q0,aim,tr)
        height=.199+min(.17,.201*dur)+.029*sin(2.9*t0)
        if v1==0:height=.202
        throw=height*sin(pi*sat((dt-PRESS)/(dur-PRESS)))**1.25
        bend=r*(1-.466*c)
        point=base+n*((bend+mix(w0,.0067-.00016*i,tr))*(1-tr*(v1==0))+throw)
        point-=plane(t0,b,i0)*(strain(t0,dt,v0)*(1-S(dt,.121,.182)))
        point+=unit(np.cross(n,Y))*.052*sin(pi*tr)*sin(pi*u+t0*2.8)
        point+=n*.054*S(dt,PRESS,.19)*(1-S(dt,.19,.36))
    if name=="A":point+=V(-.11,0,-.083)*S(t,4.23,4.86)*(1-S(t,4.97,5.49))
    if name=="C":point+=V(-.256,.032,.071)*S(t,12.68,13.36)*(1-S(t,13.48,14.22))
    # Trailing pole points back along the leap, biased away from the bed.
    direction=unit(q0-aim+n*(.68*u-.24)+.10*np.cross(n,Y))
    stretch=sin(pi*u)**1.4*(.77+.13*sin(t*6.3))
    if first:stretch*=S(u,0,.22)
    else:stretch*=S(dt,.14,.275)
    if u>.81:stretch*=1-S(u,.81,1)
    if not first and dt<.232:
        direction=unit(mix(n,direction,S(dt,.151,.232)))
    if u>.81 and v1:direction=unit(mix(direction,n1,S(u,.81,.99)))
    if not v1 and b:
        # Ease onto a common approach axis while the two surfaces are separate.
        a=S(t,19.235,JOIN)
        direction=unit(mix(direction,Y if name=='C' else -Y,a))
        point=mix(point,aim,a)+Y*(.033 if name=="C" else -.033)*S(t,19.18,19.34)*(1-S(t,19.35,JOIN))
        stretch*=1-S(t,19.24,19.47)
    return point,direction,r,c,stretch,None
def wire_shape(t,b,i):
    a,h,n=wire(b,i);axis=unit(h-a)
    x=np.linspace(0,1,81)
    w=mix(a,h,x[:,None]);width=.0067-.00016*i
    sway=np.zeros(len(x))
    for lane in ('CD' if b else 'AB'):
        for t0,j,f,p,d,v in LANES[lane]:
            dt=t-t0
            if i!=j or dt<0 or dt>1.20:continue
            # A travelling kink spreads into the lowest modes after the anchor lets go.
            tri=np.minimum(x/f,(1-x)/(1-f))
            mode=np.sin(pi*x)/max(.79,sin(pi*f))
            damp=1-.79*S(dt,.16,.272) if i==11 else 1.
            pluck=np.exp(-.5*((x-f)*length(h-a)/.252)**2)*np.minimum(1,tri*4)
            curve=mix(pluck,mode,S(dt,PRESS,.284))
            w-=plane(t0,b,i)*(strain(t0,dt,v)*curve*damp)[:,None]
            ring=v*damp*S(dt,PRESS,.15)*math.exp(-4.1*max(0,dt-.15))
            extra=.037*ring*cos(36*(dt-.14))
            w+=np.cross(axis,n)*(extra*np.sin(2*pi*x))[:,None]
            packet=np.exp(-((np.abs(x-f)-2.4*(dt-PRESS))/.087)**2)
            packet*=np.minimum(1,tri*6)
            w+=np.cross(axis,n)*(.031*ring*packet*np.tanh((x-f)/.045))[:,None]
            sway+=ring*(.0047*np.sin(pi*x)+.0065*packet)*(1-S(dt,1,1.2))
    if b and 6<=i<=9:
        s=bow_stress(t,i)
        f=bow_at(min(t,27.5),i)
        tri=np.minimum(x/f,(1-x)/(1-f))
        w-=n*(s*tri)[:,None]
        onset=entry(i)
        env=S(t,onset,onset+.19)*math.exp(-4.8*max(0,t-27.5))
        # Standing waves on the two free spans share a node at the bow.
        osc=.039*env*(.60+.4*S(t,22,25.7))*sin(25*t+i*1.74)
        w+=np.cross(axis,n)*(osc*np.sin(pi*tri)*np.sign(x-f))[:,None]
        sway+=.0028*env*np.sin(pi*tri)**2
    phi=np.arange(10)*tau/10
    out=w[:,None,:]+(width+sway)[:,None,None]*(n*np.cos(phi)[:,None]+np.cross(n,axis)*np.sin(phi)[:,None])
    return out
def bow_fraction(t):
    q=t-20
    # A long draw, return and rising last stroke that finishes at the original release.
    return .5+(.166+.064*S(q,.32,2.8)*(1-S(q,6.2,7.5))-.009*S(q,6.2,7.5))*sin(q*1.46)*S(q,0,1.08)
def bow_at(t,i):
    j=(i-7.5)/1.5
    bow=(.052+.035*sin(2.05*t))*(j*j-.36)
    drag=.033*j*cos(1.46*(t-20))+.012*sin(3.2*t+1.2*j)
    return bow_fraction(t)+(bow+drag)*S(t,JOIN,19.94)
def entry(i):
    return next(t for t,j,*_ in LANES['W'] if i==j)
def bow_stress(t,i):
    start=entry(i)
    if t<start:return 0.
    if t>=27.5:
        dt=t-27.5
        return .067*cos(26*dt)*math.exp(-4.05*dt)
    pulse=.008*sin(10*t+.7*i)+.014*sin(2.92*t+1.14*i)
    hold=.067+(.024*(S(t,21.,25.55)-1)+pulse)*(1-S(t,27.14,27.5))
    return (hold+.018*math.exp(-6*(t-start)))*S(t,start,start+.118)
def shape_axes(axis):
    side=unit(np.cross(axis,Y if abs(axis[1])<.94 else X))
    return side,np.cross(axis,side)
def circ(axis,nk=60):
    a,h=shape_axes(axis)
    z=np.arange(nk)*tau/nk
    return a*np.cos(z)[:,None]+h*np.sin(z)[:,None]
def remnant(t,name):
    origin,tip=source(name)
    free=motion_times[name][1]
    if t<free or t>free+.143:return None
    u=S(t,free,free+.143)
    if name=='A':tip=tip+V(-.085,-.035,-.094)
    d=unit(tip-origin)
    v=np.linspace(0,1,35)
    q=(.022*np.exp(-6*v)+.0055*(1-v**6)+.004*np.sin(pi*v))*np.sqrt(1-u)
    return (origin+d*(length(tip-origin)*.59*(1-u)*v)[:,None])[:,None,:]+q[:,None,None]*circ(d,24)
def bead_shape(t,name):
    data=locate(t,name)
    if data is None or data[2]<.001 or (name in 'CD' and t>=JOIN):return None
    p,d,r,c,k,stem=data
    if stem is None:
        # Pear surface with an attenuated capillary ridge and a thinning tail.
        eta=np.linspace(0,pi,87)
        x=-np.cos(eta);perp=np.sin(eta)
        side=circ(d,72)
        if c>0:
            # Compression along the magnetic normal sends a pulse down the wire.
            u,v=shape_axes(d)
            side=(side@u)[:,None]*u*(1+.64*c)+(side@v)[:,None]*v*(1-.48*c)
        s=(x+1)*.5
        tip=s**5.4
        xx=r*((1-.466*c)*x+k*(.19*x+(2.18+.41*sin(12*t))*tip))
        profile=perp*r*(1-.18*k)*(1-k*(.54*x+.44*tip)+.10*k*np.cos(21*x)*tip)
        lift=unit(np.cross(d,X))
        spine=p+d*xx[:,None]+lift*(r*k*.49*tip*sin(15*t))[:,None]
        return spine[:,None,:]+profile[:,None,None]*side
    # A capillary throat, with a smooth blend to the free surface and a pinching saddle.
    side=circ(d,72)
    x=np.linspace(0,1,87)
    dist=length(stem-p)
    eta=np.linspace(0,2.36,61)
    xx=-np.cos(eta)*r;rr=np.sin(eta)*r
    tail=x[61:];v=(tail-x[60])/(1-x[60])
    d0=xx[-1]
    if dist<r*1.12:
        eta=np.linspace(0,pi,87);xx=-np.cos(eta)*r;rr=np.sin(eta)*r
    else:
        pinch=(.023*(1-k)**.6+.0015)*r/.1
        q=1-np.exp(-3*v)
        dx=(dist-d0)*(v*.18+v**2*.82)
        neck=pinch+(rr[-1]-pinch)*np.exp(-dx/(.62*r))
        neck+=(.03*r/.1)*np.exp(-(1-v)*8)
        neck*=1-.83*k**4*np.exp(-((v-.46)/.14)**2)
        xx=np.r_[xx,d0+dx];rr=np.r_[rr,neck]
    return (p+xx[:,None]*d)[:,None,:]+rr[:,None,None]*side
def lastpos(t):
    mid=atwire(1,7.5,bow_fraction(27.5))+wire(1,7.5)[2]*.03
    q=t-27.5
    return mid+.111*Z*(1-math.exp(-19*max(0,q)))*math.exp(-3*max(q,0))+V(1.84,.074,.64)*S(q,.03,2.26)+V(.03,-.09,.285)*sin(pi*sat(q/2.22))+.075*Z*(1-math.exp(-5*max(0,q)))
def bow_shape(t):
    if t<JOIN:return None
    after=max(0.,t-27.5)
    T=min(27.5,t)
    u=-np.cos(np.linspace(0,pi,169))
    phi=np.arange(64)*tau/64
    # The initial section is two tangent spheres. A single smooth throat opens
    # at the contact plane. The same rings become the entire working surface.
    turn=S(t,JOIN,20.)
    neck=.31*S(t,JOIN,19.744)**.53
    dist=.184*np.sqrt((u*u+neck*neck)/(1+neck*neck))
    lens=np.sqrt(np.maximum(0.,dist*(.184-dist)))
    join=basin()-.184*Y*u[:,None]
    # At working pressure, four cross sections have a tangency constraint on
    # their lower pole. A free shoulder and hemispherical end continue each tip.
    xx=7.5+2.040*u
    x=np.clip(xx,6,9)
    seg=np.minimum(np.floor(x-6).astype(int),2)
    z=(x-6-seg)[:,None]
    w=z*z*(3-2*z)
    P=[];N=[]
    for i in range(6,10):
        n=wire(1,i)[2]
        h=(.0067-.00016*i)-.991*bow_stress(T,i)
        h+=[.0,.042,.061,.081][i-6]*(1-S(T,entry(i)-.51,entry(i)))
        P.append(atwire(1,i,bow_at(T,i))+n*h)
        N.append(n)
    P=np.array(P);N=np.array(N)
    # Hermite tangents are horizontal along the polished contacts. Extend only
    # along the spine at each end to prevent a sheared or sliced tip.
    slopes=np.gradient(P,axis=0)
    slopes[0]*=.24;slopes[3]*=.24
    slopes[:,1]=np.gradient(P[:,1])
    slopes-=N*(slopes*N).sum(axis=1)[:,None]
    base=mix(P[seg],P[seg+1],w)+z*(1-z)*((1-z)*slopes[seg]-z*slopes[seg+1])
    tail=slopes[np.where(u<0,0,3)].copy()
    tail[:,::2]*=(1-abs(xx-x)[:,None]/1.08)
    base+=(xx-x)[:,None]*tail
    n=unit(mix(N[seg],N[seg+1],w))
    across=unit(np.cross(Y,n))
    tips=np.clip(abs(xx-x)/.540,0,1)
    cap=np.sqrt(np.maximum(0,1-tips*tips))
    ripple=np.sin(6.45*x-8.6*T)+.45*np.sin(10*x+6*T)
    shoulder=np.exp(-((abs(xx-7.5)-1.53)/.43)**2)
    pulse=.0027*ripple+.004*np.cos(3*x-5.3*T)
    width= .042+.016*shoulder+pulse
    depth=.047+.015*shoulder-.43*pulse
    dome=(.0065+.003*ripple)*np.sin(pi*x)**2
    base+=n*(depth+dome)[:,None]
    width*=cap;depth*=cap
    centers=mix(join,base,turn)
    width=mix(lens,width,turn)
    depth=mix(lens,depth,turn)
    if t>27.5:
        relax=S(after,0,.91)
        wobble=math.exp(-max(0,after-.72)*3.4)*sin(16*(after-.9))*.204
        sphere=.129*(1-u*u)**.5
        new=lastpos(t)
        centers=mix(centers+(new-lastpos(27.5)),new-Y*u[:,None]*.129*(1+wobble),relax)
        width=mix(width,sphere/np.sqrt(1+wobble),relax)
        depth=mix(depth,sphere/np.sqrt(1+wobble),relax)
    # Rotate the local normal smoothly back to the single sphere's meridian.
    ref=wire(1,7.5)[2]
    n=unit(mix(ref,n,turn*(1-S(after,0,.91))))
    across=unit(np.cross(Y,n))
    return centers[:,None,:]+across[:,None,:]*(width[:,None]*np.cos(phi))[:,:,None]+n[:,None,:]*(depth[:,None]*np.sin(phi))[:,:,None]
def liquid(t):
    return [bead_shape(t,l) for l in ORDER]+[bow_shape(t)]+[remnant(t,l) for l in ORDER]
# Timed dolly path. Cubic interpolation with chord-length limited tangents.
def tween(times,points,t):
    i=max(0,min(len(times)-2,np.searchsorted(times,t,side='right')-1))
    def tangent(k):
        if k==0 or k==len(times)-1:return 0.
        a,b=times[k]-times[k-1],times[k+1]-times[k]
        return ((points[k]-points[k-1])*(b/a)+(points[k+1]-points[k])*(a/b))/(a+b)
    dur=times[i+1]-times[i];u=sat((t-times[i])/dur)
    return mix(points[i],points[i+1],smooth(u))+dur*u*(1-u)*((1-u)*tangent(i)-u*tangent(i+1))
def controls():
    o,p=startpos()
    h=lastpos(30)
    return [
    (0,p+V(.1,-.12,-.815),p,79,5.5,2.26),
    (.34,p+V(.139,-.135,-.97),p+V(-.061,-.023,-.07),70,5.5,2.16),
    (.68,V(1.195,.642,-.92),V(.797,1.108,.171),56,6.9,1.92),
    (1.11,V(.978,.041,-1.095),V(.61,1.21,.126),50,8,1.64),
    (1.91,V(1.176,.031,-1.166),V(.745,1.58,.133),53,7,1.34),
    (3.12,V(2.025,.401,-1.02),V(.80,1.39,.047),57,6.8,1.06),
    (4.06,V(2.209,1.746,-1.652),V(.19,1.17,-.34),42,8,.842),
    (4.54,V(2.111,2.013,-2.066),V(.178,1.19,-.325),43,9,.741),
    (5.20,V(2.087,2.16,-2.22),V(.31,1.215,-.21),48,10,.63),
    (6.72,V(1.49,2.43,-2.298),V(.43,1.34,-.203),49,12,.33),
    (8.17,V(.285,2.09,-2.85),V(.38,1.398,-.187),55,13,.124),
    (9.25,V(-.38,.905,-2.73),V(.35,1.264,-.15),53,12,-.11),
    (9.966,V(-.83,.23,-2.34),V(.27,1.167,-.098),42,10,-.39),
    (10.317,V(-1.602,.078,-1.455),V(.16,1.012,-.047),33,10,-.56),
    (10.695,V(-2.198,.106,.012),V(.183,1.022,.022),32,10,-.63),
    (11.22,V(-2.43,-.112,1.295),V(.241,1.101,.069),36,12,-.55),
    (11.85,V(-2.27,-.451,2.481),V(.212,.89,.123),35,14,-.379),
    (12.61,V(-1.689,-.506,3.94),V(.124,.28,.063),37,20,-.165),
    (13.55,V(-.774,-.28,4.726),V(.019,.266,.038),42,30,-.096),
    (14.72,V(.178,.282,5.465),V(0,.164,.012),43,42,-.09),
    (16.3,V(.93,.65,6.83),V(0,0,0),42,50,-.08),
    (17.78,V(-.21,-.19,7.14),V(0,0,0),43,50,.08),
    (18.67,V(-.83,-.569,6.28),V(-.065,-.47,.065),43,42,.148),
    (19.66,V(-1.404,-1.22,3.804),V(-.284,-1.394,.19),51,22,.33),
    (20.63,V(-1.44,-1.886,2.48),V(-.286,-1.55,.10),63,13,.57),
    (22.43,V(-.78,-2.58,1.68),V(-.363,-1.56,.09),69,10,.86),
    (23.9,V(.28,-3.02,1.476),V(-.523,-1.54,.075),70,9,1.04),
    (25.35,V(1.263,-2.65,1.943),V(-.254,-1.48,.07),59,12,.85),
    (26.83,V(1.97,-2.04,2.67),V(-.18,-1.498,.008),58,13,.51),
    (27.52,V(2.067,-1.671,2.44),V(-.309,-1.526,.088),61,14,.34),
    (28.3,V(2.129,-1.47,1.43),V(.08,-1.587,.61),62,12,.07),
    (29.09,V(2.25,-1.544,.42),V(.791,-1.54,.776),65,8,-.2),
    (29.84,h+V(.20,-.165,-1.04),h,81,5.6,-.44),
    (30,h+V(.155,-.16,-1.00),h,82,5.6,-.45)]
control=controls()
times=np.array([r[0] for r in control])
points=np.array([np.r_[r[1],r[2],r[3:]] for r in control])
def camera(t):
    k=tween(times,points,t)
    eye,at=k[:3],k[3:6]
    if 20<t<27.5:
        follow=.135*sin((t-20)*1.46)*S(t,20,21)*(1-S(t,26.,27.5))
        at=at+V(.964,0,-.261)*follow
    if t>27.5:at=mix(at,lastpos(t),S(t,27.49,28.45))
    return eye,at,*k[6:]
