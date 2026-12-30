from model import *
import shirt
from shirt import tailor
# The skirt hangs from the belt. A pair of auxiliary bones controls each side of the vent.
def skirt_w(p):
    x,y,h=p
    # separate front panels, one shared back
    front=ramp(618,576,y)
    tilt=ramp(323,438,h)
    if h<298:return upper(p)
    s='L' if x>0 else 'R'
    s2='R' if x>0 else 'L'
    overlap=ramp(0,1,abs(x)/(1+34*ramp(434,388,h)))
    q=blend('Apron.'+s2,'Apron.'+s,.5+.5*overlap)
    b=blend('Hem.'+s2,'Hem.'+s,.5+.5*ramp(0,59,abs(x)))
    skirt=blend(b,q,front)
    return blend('Pelvis',skirt,tilt)
skirt_table=[
# h, radius, front, back, corner exponent
(277,60,544,644,.99),(286,61,544,644,.99),(297,64,542,646,.99),(307,67,541,650,.99),
(322,73,541,655,.985),(346,80,539,660,.965),(372,86,537,661,.95),(397,90,536,661,.945),
(419,93,535,662,.94),(433,95,535,662,.94),(454,98,534,663,.94),(485,102,534,663,.944),
(509,105,533,664,.946),(520,106,533,664,.95),(527,107,533,664,.95),(529,107,533,664,.95)]
skinter=PchipInterpolator(a(skirt_table)[:,0],a(skirt_table)[:,1:])
def surface(t,h):
    r,f,b,e=skinter(h);sx,c=sin(t),cos(t)
    s=(b-f)*.5;d=(b+f)*.5
    q=ramp(421,530,h);a0=ramp(281,338,h)
    fl=(.9*sin(13*t+.016*h)+1.5*sin(t*7+.017*h)+.47*cos(23*t+.038*h))*(.18+.75*a0)
    fl+=.55*sin(t*11+.088*h)+.99*ramp(.82,.975,c)*ramp(345,445,h)*sin(17*t+.024*h)
    x=(r+fl)*np.sign(sx)*abs(sx)**e
    y=d-(s+fl)*np.sign(c)*abs(c)**e
    h+=.81*sin(3*t)+.68*sin(5*t+.67)*q+q*(6.11*max(0,c)**3+2*max(0,-c)**2-1.4*sin(t)**2)+c*5*(1-ramp(300,361,h))
    return a([x,y,h])
def bib():
    cloth=obj('Apron | bib')
    G=[]
    for h,end in [(172,.794),(174,.805),(184,.876),(198,.95),(213,1.005),(228,1.075),(241,1.17),(252,1.30),(258,1.44),(264,1.62),(270,1.91),(274,2.27),(275.6,2.67),(276,pi),(281,pi),(286,pi),(295,pi)]:
        row=[]
        for j in range(-14,15):
            r=j/14;t=end*r
            if end>1.28:t=1.18*r+(end-1.18)*r**3
            s,c=sin(t),cos(t)
            z=h+min(1,1-ramp(172,198,h))*3*r*r
            x,y,_=shirt.row(h,t)
            # room over the bust, the folded side lies against the ribcage
            off=2.28+2.8*exp(-((h-203)/29)**2)*max(c,0)**3
            x+=s*off;y-=c*off
            if h>239:
                fr=ramp(239,266,h)
                ang=h*.43+4.1*sin(3*t)+sin(6*t)
                fl=(1.42*sin(ang)+.48*cos(3*ang))*fr
                fl+=1.06*sin(t*12+h*.05)*fr
                x+=s*(fl+.5*fr)
                y-=c*(fl+1.9*fr)+max(0,c)**2*fr*(1.4*sin(3.52*t+h*.29)+1.77*cos(8.65*t+h*.21))
                z+=1.37*fr*sin(4*t+h*.15)
            if h>=270:
                old=surface(t,max(h,277))
                u=ramp(267,279,h)
                x,y=lerp([x,y],old[:2],u*.65)
            if h>=276:
                q=surface(t,max(277,h))
                x,y=lerp([x,y],q[:2],ramp(276,288,h))
            row.append([x,y,z])
        G.append(row)
    G=a(G)
    # avoid sharp buckles on the way round to the back
    G[1:-1,1:-1]=.6*G[1:-1,1:-1]+.2*(G[1:-1,2:]+G[1:-1,:-2])
    G[-6:,:,1]+=(G[-6:,:,1]-596)*.025
    for _ in range(3):
        G[7:-2,:,0]=.52*G[7:-2,:,0]+.24*(G[6:-3,:,0]+G[8:-1,:,0])
    G[7:,:,0]=np.sign(G[7:,:,0])*np.minimum(abs(G[7:,:,0]),63.+np.maximum(0.,269.-G[7:,:,2])*.14)
    # Offset from the pocket, small diagonal bunches where the belt draws in.
    X,Y,Z=G.transpose(2,0,1)
    F=ramp(257,268,Z)*ramp(294,282,Z)*ramp(576,558,Y)
    Y-=F*(2.53*np.sin(.37*Z+.117*X)+1.7*np.cos(.28*Z-.20*X)+1.34)
    # Pleats caused by the stiff leather strap pressing against the gathered waist.
    Z+=ramp(245,262,Z)*ramp(289,279,Z)*ramp(593,563,Y)*2.82*np.cos(X*.081+Z*.077)
    Y[7:13]=.52*Y[7:13]+.24*(Y[6:12]+Y[8:14])
    G[8:-1,1:-1,1]=.6*G[8:-1,1:-1,1]+.20*(G[8:-1,:-2,1]+G[8:-1,2:,1])
    grid(G,'bib',upper,uv=lambda u,v,p:(u,sat((p[2]-172)/120)))
    for n,P in enumerate((G[0],G[:,0],G[:,-1])):
        down=[]
        for p in P:down.append(p+unit([-p[0],601-p[1],16 if n==0 else 2])*3.5)
        grid([P,down],'bib',upper,flip=n!=1,uv=lambda u,v,p:(u,v*.012))
    front=patchsurf(cloth)(1,-1)
    pocket=obj('Apron | divided bib pocket')
    G=[]
    for j,h in enumerate([198.5,200,207,219,231,243,254,262.2,264.]):
        row=[]
        for x0 in (-40,-38,-32,-23,-13,-6,0,6,13,23,32,38,40):
            x=x0*(1-.089*(h-198)/66);h1=h-(1.45 if j==8 and abs(x0)==40 else 0)
            p=front([x,0,h1]);r=1.46+1.05*exp(-((abs(x)-22)/10)**2)*sin(pi*(h-198)/66)
            row.append([x,p-r+.56*ramp(260,264,h),h1])
        G.append(row)
    G=a(G)
    grid(G,'pocket',upper,uv=lambda u,v,p:((p[0]/(1-.089*(p[2]-198)/66)+40)/80,(p[2]-198.5)/65.5))
    for n,P in enumerate((G[0],G[-1],G[:,0],G[:,-1])):
        grid([P,P+[0,2.2,0]],'pocket',upper,flip=n in (0,3),uv=lambda u,v,p:(u,.002+v*.01))
    return front

def hem():
    ob=obj('Apron | vented canvas')
    n=44;G=[];W=[]
    for j,(h,*_) in enumerate(skirt_table):
        row=[];ww=[]
        for i in range(n+1):
            t=i/n*tau
            dr=sat((h-433)/96)
            t+=.088*dr*cos(t/2)*(1-abs(sin(t/2)))**3
            p=surface(t,h)
            if i in [0,n]:
                if dr==0:p[0]=0
                p[1]-=.5
            if j==0:p[0]*=.956;p[1]=596+(p[1]-596)*.93;p[2]-=1.
            if j==len(skirt_table)-1:p[1]+=.15
            row.append(p)
            ww.append(skirt_w(p))
        G.append(row);W.append(ww)
    G=a(G)
    grid(G,'canvas',W,uv=lambda u,v,p:(u,sat((p[2]-272)/264)))
    # folded hem and split, including the thickness visible from the side
    for n0,P in enumerate([G[-1],G[9:,0],G[9:,-1]]):
        N=a([unit([p[0],p[1]-601,0]) for p in P])
        grid([P,P-1.48*N,P-1.84*N+[0,0,-1.28]],'canvas',skirt_w,flip=n0==2,uv=lambda u,v,p:(u,.993-v*.012))
    return ob
def straps(front):
    tshirt=objects['Shirt | linen'];get=patchsurf(tshirt)
    ff=get(1,-1);fb=get(1,1);top=get(2,-1); obj('Harness | cross back')
    for sg in (1,-1):
        P=[]
        # From the double rivet on the bib, over the shoulder, to the opposite hip
        for h in (193,191,184,178,175,172,169,165,160,154,148,143,140,137,135):
            row=[]
            for i in (-1,-.88,0,.88,1):
                x=sg*(39.7+.031*(193-h))+i*6.67
                p=[x,0.,h-.45*sg*i]
                y0=ff(p)
                if y0 is None:continue
                y=front(p) if h>=172 else None
                y=min(y0,y if y is not None else y0)
                if 168<h<=175:y=min(y,front([x,0.,176])-min(2.,(h-171)*.19))
                p[1]=y-1.85
                if h<=143:p[1]-=1.7*(143-h)/8
                row.append(p)
            if len(row)==5:P.append(row)
        for y in (584,590,598,606,613,620,626,631,635):
            row=[]
            for i in (-1,-.88,0,.88,1):
                x=sg*(41-.017*(y-584))+i*6.75
                h=top([x,y,0])
                if h is None:continue
                row.append([x,y,h-1.67])
            if len(row)==5 and np.mean(row,0)[1]>np.mean(P[-1],0)[1]+1:P.append(row)
        for h in (136,140,144,150,158,166,177,186,194,201,208,216,227,238,249,256,261,265,269,272,276,280,282):
            row=[]
            for i in (-1,-.88,0,.88,1):
                x=sg*(40-.567*(h-135))+i*7.55
                p=[x,0.,h]
                y=fb(p);y1=patchsurf(objects['Apron | bib'])(1,1)(p) if h>260 else None
                if y1:y=max(y,y1)
                if h>268:
                    y2=patchsurf(objects['Apron | vented canvas'])(1,1)(p)
                    if y2:y=max(y,y2)
                p[1]=y+1.98+1.95*(sg>0)*ramp(24,11,abs(h-206))
                row.append(p)
            if np.mean(row,0)[1]>np.mean(P[-1],0)[1] or h>=145:P.append(row)
        P=a(P)
        # Ease over gathered linen, no concertina folds in thick leather
        for _ in range(3):
            old=P.copy()
            for k in range(1,len(P)-1):
                if P[k,2,2]>228:
                    P[k,:,1]=np.maximum(old[k,:,1],.47*old[k-1,:,1]+.06*old[k,:,1]+.47*old[k+1,:,1])
                if P[k,2,1]<565:
                    P[k,:,1]=np.minimum(old[k,:,1],.33*old[k-1,:,1]+.34*old[k,:,1]+.33*old[k+1,:,1])
        P[:5,:,1]+=.47
        # The rivets pin the ends down
        P[-5:,:,1]+=.23
        P[4:10,:,1]+=.15
        P[3:10,:,1]=.5*P[3:10,:,1]+.25*(P[2:9,:,1]+P[4:11,:,1])
        P[-12:-2,:,1]-=.52
        P[-3:,:,1]-=1.15
        P[12:22,:,2]+=.58
        # Keep the top and rear shoulder transition tangent. Seat the strap edges under load.
        sel=np.logical_and(P[:,2,1]>616.,P[:,2,2]<159.)
        for i in np.where(sel)[0]:
            P[i,0]=.54*P[i,0]+.46*(P[i,1]+(P[i,1]-P[i,2])*.136)
            P[i,4]=.54*P[i,4]+.46*(P[i,3]+(P[i,3]-P[i,2])*.136)
        for _ in range(2):
            j=np.where(sel)[0]
            P[j]=.48*P[j]+.26*(P[j-1]+P[j+1])
        P[0,[0,4],2]-=1.35
        # Strap has a rolled edge on each side. Upper surface spans the full leather width.
        d=unit(np.cross(np.gradient(P,axis=1),np.gradient(P,axis=0)))
        d=-d
        D=d.copy()
        P-=.37*d*(np.array([1,0,0,0,1])[None,:,None])
        # outward face is reverse to order of P
        L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P[:,2],axis=0),axis=1))];L/=L[-1]
        uv=[[(u,v) for u in (0,.055,.5,.945,1)] for v in L]
        grid(P,'strap',tailor,flip=True,uv=uv)
        for j,k in enumerate((0,4)):
            grid([P[:,k],P[:,k]-D[:,k]*2.2],'strap',tailor,flip=j==0,uv=lambda u,v,p:(.021*v,u))
        for j,k in enumerate((0,-1)):
            grid([P[k],P[k]-D[k]*2.2],'strap',tailor,flip=j==0,uv=lambda u,v,p:(u,.012*v))
        for j in [2,4,-3]:
            p=P[j,2];stud(p,D[j,2],2.6,1.73,tailor(p),'brass',8)
def build():
    front=bib();hem();straps(front)
    ob=objects['Shirt | linen']
    for j,p in enumerate(ob.verts):
        x,y,h=p
        t=np.arctan2(abs(x),597-y)
        if abs(x)>70 or (abs(x)>58 and h<216):continue
        cover=np.interp(h,[172,184,207,234,241,252,260,268,274,280],[.7,.79,.93,1.05,1.14,1.26,1.46,1.74,2.1,3.5])
        w=max(ramp(cover+.06,cover-.21,t)*ramp(168,193,h),ramp(271,278,h))
        if h>220 and t>1.82 and h<279:
            c=abs(abs(x)-abs(40-.567*(h-135)))
            w=max(w,.46*ramp(14,5,c)*ramp(216,251,h))
        q=p-unit([x,y-600,0])*w*6.
        if 226<h<293:q[0]=np.sign(q[0])*min(abs(q[0]),61.7+max(0,247-h)*.13)
        ob.verts[j]=q

