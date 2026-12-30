"""Linen yoke, sleeves cut into the shoulder, rolled turnbacks and fall collar."""
from model import *
profile=a([
#  h  half chest  front back   modulation in h
[123,24,585,632,8],
[128,34,582,635,6],
[134,50,576,640,3],
[141,67,567,645,2],
[150,70.5,560,649,0],
[164,71,554,652,0],
[180,69,548,654,0],
[194,65.7,543,655,0],
[209,64.8,540.5,655.5,0],
[220,64,541,655,0],
[232,63,544,654.,0],
[244,61.5,545,650,0],
[250,60,545,648,0],
[256,60.5,545,648,0],
[261,61.5,546,648,0],
[265,61.5,547,644,0],
[269,59.5,548,642,0],
[273,58,548,644,0],
[277,56.5,548,641,0],
[282,56,548,637,0],
[290,54.5,548,635,0],
[299,53,550,632,0]],float)
interp=PchipInterpolator(profile[:,0],profile[:,1:])
def row(h,t):
    w,f,b,delta=interp(h)
    cs=cos(t);sn=sin(t)
    x=w*sn
    z=h+delta*cs
    d=(b-f)/2
    # a little fullness at each side of the placket
    y=(b+f)/2-d*cs
    y-=exp(-((h-205)/34)**2)*exp(-((abs(x)-33)/17)**2)*4.1*max(cs,0)
    phase=(.5*sin(t*3)+.3*sin(t*5))*1.2
    bunch=ramp(206,250,h)*ramp(286,268,h)
    full=ramp(128,169,h)
    wrinkle=1.2*sin(13*t+sin(h*.087)+.02*h)*full+.72*cos(18*t+.031*h)
    wrinkle*=.36+.6*abs(sn)
    wrinkle+=bunch*(2.77*sin((h+7*sin(t*2.4+1))*.45+phase)+1.23*cos(t*16+h*.11))
    y-=cs*wrinkle;x+=sn*wrinkle
    return np.array([x,y,z])
def upper_at(x,h,back=False):
    t=(pi if back else 0)
    hh=h
    for _ in range(4):
        rad=math.asin(np.clip(x/interp(hh)[0],-1.,1.))
        t=pi-rad if back else rad
        p=row(hh,t)
        hh+=h-p[2];hh=min(max(123,hh),298)
    p[2]=h;return p
def tailor(p):
    x,y,h=p
    s='L' if x>0 else 'R'
    a=upper(p)
    b=ramp(32,71,abs(x))*ramp(216,142,h)
    return blend(a,blend('Clavicle.'+s,'UpperArm.'+s,ramp(44,86,abs(x))),b*.7)
def build():
    ob=obj('Shirt | linen')
    n=40
    top=[row(j,tau*i/n) for j in profile[:,0] for i in range(n)]
    G=a(top).reshape(-1,n,3)
    grid(G,'red',tailor,True,uv=lambda u,v,p:(u,sat((p[2]-115)/184)),skip=lambda j,i:3<=j<9 and 7<=i%20<13)
    for sg,s in [(1,'L'),(-1,'R')]:
        def seam(j,i):return G[j,(i*sg)%n]
        circle=[seam(3,i) for i in range(10,13)]+[seam(j,13) for j in range(3,9)]+[seam(9,i) for i in range(13,7,-1)]+[seam(j,7) for j in range(9,3,-1)]+[seam(3,i) for i in range(7,10)]
        A=unit([.922*sg,0,-.392]);B=a([0,1.,0]);T=unit([.392*sg,0,.922])
        def sleevepoint(t,q,r,ry=0,fold=0):
            C=a([sg*66,610,162])+q*T
            ray=A*cos(t)+B*sin(t)
            phase=sg*.82
            wave=sin(t*6+q*.057+.8*sin(q*.12)+phase)+.67*cos(t*10+.16*q)
            W=sin(.43*q+.7*sin(t*3+phase)+2.2*sin(t+q*.042))+sin(.27*q+2.51*sin(2*t-phase))
            D=ramp(0,36,q)
            return C+ray*(r+(.62+1.18*D)*wave+W*fold)+B*(sin(t)*ry)+T*(2.5*sin(t*3+phase)+sin(5*t+q*.073))*D
        ts=np.arange(len(circle))*tau/len(circle)
        G2=[circle];W2=[[tailor(p) for p in circle]]
        for q,r,ry,fold in [(2,24,5,0),(12,26.5,4,.2),(23,27.1,2.5,.55),(35,27.7,1.4,1.2),(42,29.1,1,1.5),(49,28.7,0,1.9),(54,27,1.,1.6),(59,30,.4,2.1),(65,29.2,.6,1.25),(70,26.,.5,1.6),(75,24.5,0,.5),(81,22,0,0)]:
            pts=[];ww=[]
            for i,t in enumerate(ts):
                z=(1-cos(t))*.5;f=(q+3)/84
                a0=(1-f)*z**1.01
                # upper sleeve runs diagonally from shoulder to armpit
                X=sleevepoint(t,q+51*a0,r,ry,fold)
                b=ramp(0,.39+.25*z,f)
                a1=a(circle[i])
                c=a1*(1-b)+X*b
                if q<23:c=lerp(lerp(a1,sleevepoint(t,23+35*z,29,2),f*3.27),X,.17+f*2.)
                c[0]+=sg*max(0,cos(t))*(1-ramp(2,27,q))*1.5
                pts.append(c)
                ww.append(blend(tailor(a1),'UpperArm.'+s,ramp(.01,.4+.23*z,f)))
            G2.append(pts);W2.append(ww)
        G2=a(G2)
        G2[1:]=.62*G2[1:]+.19*(np.roll(G2[1:],1,axis=1)+np.roll(G2[1:],-1,axis=1))
        G2[1:-1]=.68*G2[1:-1]+.16*(G2[2:]+G2[:-2])
        for j in range(1,11):
            b=ramp(1,4,j)*ramp(10,6,j)
            G2[j,:,0]-=sg*(1.18+1.3*np.cos(2*ts+.18*sg))*np.maximum(0,np.cos(ts))*b
            G2[j,:,1]+=.98*b*np.sin(4.*ts+.39*j+sg*.75)
        grid(G2,'sleeve',W2,True,flip=sg<0)
        obj('Shirt | double turn')
        C=a([sg*96.5,611,228])
        A=unit([.866*sg,0,-.5]);T=unit([.5*sg,0,.866])
        G3=[]
        for j,(d,r) in enumerate([(-9,22),(-13,26),(-12.5,28.7),(-10.5,29.4),(-6,29.8),(-2.2,27.1),(.2,30.3),(4.5,30.8),(8,29.6),(10.7,26.5),(10.7,21.8),(8,18.2),(-1,17.9)]):
            pts=[]
            for t in ts:
                q=t+sg*.79;f=ramp(19,27,r)
                fall=(2.3*sin(q*3+d*.08)+1.85*sin(q+d*.06)+1.2*sin(q*6+.18*d))*(.54+.46*f)
                rr=r+f*(sin(q*3+d*.18)+.7*cos(q*7-d*.32)+sin(q*4-d*.43)+.63*cos(q*9+d*.33))
                pts.append(C+T*(d+fall*1.1)+(A*cos(t)+B*sin(t))*rr)
            G3.append(pts)
        G3=a(G3)
        G3=.52*G3+.24*(np.roll(G3,1,axis=1)+np.roll(G3,-1,axis=1))
        G3=.66*G3+.17*(np.roll(G3,1,axis=1)+np.roll(G3,-1,axis=1))
        G3[5]+=unit(C-G3[5])*2.55
        G3[9]+=unit(C-G3[9])*.72
        G3[2:5,:]+=np.sin(3*ts+sg*.83)[None,:,None]*T*1.63
        G3[4,:,2]+=1.22;G3[6,:,2]-=.65
        G3[6,:,2]+=np.sin(2*ts+sg*.72)*1.15
        # Smooth the two folded edges circumferentially without losing their overlap.
        G3=.70*G3+.15*(np.roll(G3,1,axis=1)+np.roll(G3,-1,axis=1))
        G3=CubicSpline(np.arange(25),np.concatenate([G3,G3[:,0:1]],axis=1),axis=1,bc_type='periodic')(np.arange(32)*24/32)
        grid(G3,'cuff','UpperArm.'+s,True,wrap=True,flip=sg<0,uv=lambda u,v,p:(u,sat((v-.08)*1.23)))
        obj('Shirt | linen')
    # weld sleeve armholes and remove any unreferenced points
    def weld(o):
        seen={};ids={};V=[];W=[];F=[]
        for f in o.f:
            new=[]
            for i in f:
                key=tuple(np.round(o.verts[i],5))
                if key not in seen:seen[key]=len(V);V.append(o.verts[i]);W.append(o.w[i])
                new.append(seen[key])
            F.append(new)
        o.f,o.verts,o.w=F,V,W
    weld(ob)
    obj('Shirt | placket and collar')
    P=[]
    for h in (127,131,134,140,149,158,167,180):
        P.append([upper_at(x,h)-a([0,o,0]) for x,o in [(-6.6,-.3),(-6.,1.4),(0,1.62),(6.,1.37),(6.4,-.4)]])
    grid(P,'fly','Chest')
    # Stand band beneath the folded collar
    def collar(t,off,z):
        return a([(24.+off)*sin(t),608-(23.5+off)*cos(t),118+10*cos(t)+z])
    G=[]
    for dr,dh in [(-2,6),(-1,1),(.55,-.5),(1.65,1),(2.1,6),(2.3,11)]:
        G.append([collar(t,dr,dh) for t in np.arange(32)*tau/32])
    grid(G,'collar','Chest',True)
    for sg in (1,-1):
        P=[]
        for f in (0,.09,.42,.89,1.,1.045):
            row0=[]
            for j,t in enumerate([.061,.11,.29,.48,.71,1.,1.32,1.57,1.87,2.22,2.55,2.85,3.08,pi]):
                q=t+f*.38*max(0,1-t/1.5)
                dh=f*(11.3+3.2*ramp(1.4,2.7,t)+6.5*exp(-t*2.3))
                o=1.1+2*min(1,6*f)+f*(4.39-2.32*ramp(1.6,2.5,q))
                p=collar(q*sg,o,dh)
                if q<1.4:
                    p[1]=min(p[1],upper_at(p[0],p[2])[1]-2.)
                    p[1]-=max(0,1-q/1.4)*.95
                if f>1:p+=a([-sg*sin(q),cos(q),-.14])*1.7
                row0.append(p)
            P.append(row0)
        grid(P,'collar','Chest',flip=sg<0,uv=lambda u,v,p:(u*.5,.02+.96*v))
    p=upper_at(0,135.)-[0,1.7,0]
    stud(p,(0,-1,-.75),2.92,1.45,'Chest','brass',12)
    stud(p+unit([0,-1,-.75])*1.08,(0,-1,-.75),1.72,.64,'Chest','brass',10)
