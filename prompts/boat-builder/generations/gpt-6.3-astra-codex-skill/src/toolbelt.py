"""A brass buckle, apron ring, ash joiner's mallet and two socket chisels."""
from model import *
def belt(t,off=0,drop=0):
    x=66.6*sin(t)
    y=594.25-55.3*cos(t)
    h=296.7+5.64*cos(t)-1.3*sin(t)+.84*cos(3*t-.8)
    return a([x+sin(t)*off+drop*sin(t)*.21,y-cos(t)*off-drop*cos(t)*.096,h+drop])
def buckle():
    obj('Belt | harness leather')
    G=[]
    ts=np.arange(48)*tau/48-pi
    # rolled and bevelled edges
    F=[(-9.4,-2.6),(-9.45,0),(-8.42,1.68),(0,1.43),(8.72,1.93),(9.62,.52),(9.5,-2.63)]
    for z,r in F:G.append([belt(t,r,z) for t in ts])
    grid(G,'belt','Pelvis',True,wrap=True,uv=[[(i/48,sat((z+10)*.05)) for i in range(49)] for z,r in F+[F[0]]])
    obj('Belt | brass')
    pts=[]
    for x,h,ang in [(7,8,0),(-7,8,90),(-7,-8,180),(7,-8,270)]:
        for i in (0,45,90):
            t=radians(ang+i);xx=x+2*cos(t);hh=h+2*sin(t)
            pts.append([xx+1,534+xx*xx/153-.125*hh,302.5+hh-xx*.064])
    pts=a(pts);T=unit(np.roll(pts,-1,axis=0)-np.roll(pts,1,axis=0))
    D=unit(np.cross(T,[0.,1.,0.]));G=[]
    for j,p in enumerate(pts):
        G.append([p+D[j]*x+[0,y,0] for x,y in [(1.45,-.7),(.88,-1.51),(-.79,-1.51),(-1.5,-.64),(-1.5,1.49),(1.5,1.49)]])
    grid(G,'brass','Pelvis',True,wrap=True)
    tube([(-9,534,303),(-8,532,303),(-6,532.2,303),(-1.68,535,302.6),(-.59,537.6,302.6)],1.1,'brass','Pelvis',7,cap=True)
    for s in (-1,):
        G=[]
        for z,r in [(-8,-4),(-11.3,-1),(-11.5,2.1),(-9,4.1),(6,4.15),(10,3),(12,1.6),(13,-3)]:
            G.append([belt(s*.716+x,r,z) for x in (-.075,-.059,0,.059,.075)])
        grid(G,'frog','Pelvis',uv=lambda u,v,p:(u,v*.48))
def roundbox(c,A,B,dim,bvl,tile,w,end=None,n=1):
    A=unit(A);B=unit(B);N=unit(np.cross(A,B))
    x,y,z=a(dim)*.5
    ring=[]
    for ix,iy,ang in [(1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)]:
        for t in np.linspace(0,pi/2,n+1):
            ang0=radians(ang)+t
            ring.append((ix*(x-bvl),iy*(y-bvl),cos(ang0),sin(ang0)))
    G=[]
    for h,d in [(-z,.16),(-z+bvl*.32,.71),(-z+bvl,1.),(z-bvl,1.),(z-.32*bvl,.71),(z,.16)]:
        row=[a(c)+N*h+A*(dx+sx*d*bvl)+B*(dy+sy*d*bvl) for dx,dy,sx,sy in ring]
        G.append(row)
    grid(G,tile,w,True,cap=True,capmat=end or tile)
def gear():
    # Leather frogs gathered round the belt at two hips. The loops are separate from the tools.
    for sg,name in [(-1,'Mallet'),(1,'Chisels')]:
        obj('Belt | hangers')
        cols=(-1,-.84,0,.84,1)
        G=[];W=[]
        for h,w,d in [(287,5,-2.8),(288,6,1),(290,6,3.4),(296,6,3.86),(306,6,3.62),(309,6,1),(313,8,.2),(323,11,.1),(335,13,.1),(349,14,.1),(362,14,0)]:
            row=[]
            f=ramp(300,357,h)
            for k in cols:
                p=belt(sg*.983+k*w/63,d,h-299.)
                p[0]+=sg*f*8.1
                p[1]-=f*7.18
                p[2]=h
                row.append(p)
            G.append(row);W.append([blend('Pelvis',name,ramp(302,321,h))]*len(row))
        G=a(G)
        grid(G,'frog',W,uv=lambda u,v,p:(u,sat((p[2]-283)/78.)))
        for j,k in enumerate((0,-1)):
            grid([G[:,k],G[:,k]+[-sg*1.4,1.7,0]],'edge',[a(W)[:,k],a(W)[:,k]],flip=j==1,uv=lambda u,v,p:(.1+.2*v,u))
        stud(G[7,2],[sg*.68,-.74,0],2.28,1.56,name,'brass',8)
    obj('Tools | ash mallet')
    T=unit([-.162,.076,1])
    c=a([-81.1,557.4,322]);A=unit([1,.59,.126]);B=unit(np.cross(A,T));A=unit(np.cross(T,B))
    # rounded ash striking block, end grain and a long worn handle
    roundbox(c,T,B,(31,30,46),5.1,'block','Mallet','end',n=2)
    P=[c+T*t for t in [13,18,25,39,67,93,110.3,112,112.45]]
    tube(P,[10,8.5,7.65,7.19,7.46,7.76,8.45,7.9,6.4],'wood','Mallet',11,cap=True,squash=.927,capmat='end')
    # folded keeper wrapped around handle
    C=c+T*36
    G=[]
    for z,d in [(-8.65,-.9),(-8.5,.61),(-7.45,1.),(7.25,1.),(8.45,.72),(8.6,-1.)]:
        g=[]
        for t in np.arange(14)*tau/14:
            g.append(C+T*z+A*(14.7+d)*sin(t)+B*(10.8+d)*cos(t))
        G.append(g)
    grid(G,'edge','Mallet',True,flip=True,uv=lambda u,v,p:(v,u))
    stud(C+unit([.57,-1,.17])*12.,[.57,-1,.17],2.13,1.42,'Mallet','brass',7)
    obj('Tools | two firmer chisels')
    C=a([83.,557.5,374.]);T=unit([.116,.06,1])
    A=unit([1,.52,-.136]);B=unit(np.cross(T,A));A=unit(np.cross(B,T))
    for sg in (-1,1):
        c=C+A*sg*8.36-T*(61+sg*.95)
        s=unit(T-A*sg*.082)
        for vals,tile in [([(-1.,3.9),(-.7,5.6),(2.13,5.69),(2.7,5.5)],'iron'),([(2.5,5.61),(3.25,6.5),(6,6.95),(14,6.45),(24,5.35),(30,5.)],'wood'),([(29,5.1),(30,5.35),(34,5.1),(35,3.69),(44,3.69)],'iron')]:
            tube([c+s*t for t,r in vals],[r for t,r in vals],tile,'Chisels',9,cap=True)
    obj('Belt | twin tool case')
    # box pleat, raised twin sockets and welted lip
    G=[]
    vals=[(-25,0),(-24.7,1.62),(-23,1.92),(-18,1.41),(-4,.56),(11,.41),(21,.06),(24,-1.4),(25,-3.)]
    for t,r in vals:
        row=[]
        for k in [-20,-19,-16,-10,-3,0,3,10,16,19,20]:
            q=abs(k)/20
            d=9.6-3.14*q**6+1.66*sin(q*pi)+r
            row.append(C+A*k*(.989+.012*t/25-.064*ramp(21,25,t))-B*d+T*t)
        G.append(row)
    G=a(G)
    grid(G,'pouch','Chisels',uv=[[(.5+k/40,(t+25)/50) for k in [-20,-19,-16,-10,-3,0,3,10,16,19,20]] for t,r in vals])
    back=G+B*17.
    for j,k in enumerate([0,-1]):
        grid([G[:,k],G[:,k]+B*3,back[:,k]],'edge','Chisels',flip=j==1,uv=lambda u,v,p:(v,u))
    grid([G[-1],back[-1]],'edge','Chisels',flip=True)
    grid([back[0],back[-1]],'pouch','Chisels',flip=True)
    for k in (2,-3):stud(G[2,k]+T*.95,-B,1.42,.94,'Chisels','brass',7)
    # stitched edge binding and corner rivets
    for k in [1,-2]:
        tube(G[:,k]-B*.69,.87,'edge','Chisels',5,uv=lambda u,v,p:(.086+u*.19,v))
    tube(G[-3]-B*.53,.87,'edge','Chisels',5,uv=lambda u,v,p:(.086+u*.19,v))
    for k in (2,-3):stud(G[-3,k]-T*.99,-B,1.32,.91,'Chisels','brass',6)
def build():
    buckle();gear()
    # Rear stays join the carrying loops on the outboard side
    from apron import surface,skirt_w
    for sg,name in [(-1,'Mallet'),(1,'Chisels')]:
        obj('Belt | rear stays')
        G=[];W=[]
        for j,(theta,h,offset,wid) in enumerate([(2.33,279,-3,5.8),(2.33,278,1.,6.),(2.33,280,3.,6.),(2.33,288,4.4,6.4),(2.33,300,4.3,6.4),(2.32,304,1.8,6.4),(2.29,309,0,7.),(2.22,317,0,9.1),(2.08,326,0,10.),(1.9,335,0,10.),(1.68,341,0,10.),(1.51,346,0,10.),(1.32,350,0,10.),(1.15,355,0,10.),(1.,357,0,10.),(.959,357,0,9.8)]):
            row=[];b=ramp(307,349,h)
            for k in [-1,-.83,0,.83,1]:
                t=theta*sg+k*wid/65*(1-.84*b)
                if h<=304:
                    p=belt(t,offset,h-292);p[2]=h
                else:
                    p=surface(t,h+sg*k*wid*b)
                    p+=a([sin(t),-cos(t),0])*(2.2+b*1.1)
                    p[1]-=ramp(1.54,.945,theta)*4.
                    p[0]+=sg*ramp(1.54,1.06,theta)*(16.46 if sg>0 else 13.82)
                row.append(p)
            W.append([blend(skirt_w(e),name,ramp(1.72,1.10,theta)) for e in row]);G.append(row)
        G=a(G);grid(G,'frog',W)
        for i in (0,4):
            grid([G[:,i],G[:,i]-unit(G[:,i]-[0,597,330])*2.], 'edge',[a(W)[:,i],a(W)[:,i]],flip=i==4,uv=lambda u,v,p:(v*.12,u))
        stud(G[7,2],(sg*.82,.7,0),1.87,1.29,W[7][2],'brass',7)
