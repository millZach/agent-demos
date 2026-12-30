group('11   Leather roll • fittings')
# bedroll, carried transversely against left rear hip
O=V((40,45.5,330));axis=V((.846,-.533,0)).normalized();rad=V((-axis.y,axis.x,0));dn=V((0,0,1))
def casept(u,r=0,h=0):return O+axis*u+rad*r+dn*h
def lp(u,r,t):return casept(u,r*cos(t),r*sin(t))
def roll(rows,c,w='Hips',n=14):
    tube([(*casept(u),r,r) for u,r in rows],c,w,n,axis=rad,shade=.36)
roll([(-48,14),(-47.4,16.3),(-45,17.9),(-28,18.3),(2,18.6),(27,18.5),(45,17.9),(47,16.4),(47.8,14.4)],'66392c')
for d in [1,-1]:
    roll(sorted([(d*u,r) for u,r in [(41,17.8),(42.3,18.6),(45,18.4),(47.5,17),(48,15.7)]]),'41231d')
    roll(sorted([(d*48,12.9),(d*48.3,13.1)]),'895440')
    # rolled spiral ends
    stroke([lp(d*48.5,13.4-i*.38,i*.355+.6) for i in range(30)],.71,'522c20','Hips',4)
    l=18.9*d
    roll([(l-5,18.4),(l-4.5,19.9),(l+4.5,19.9),(l+5,18.45)],'3c241b')
    roll([(l-3.71,19.6),(l-3.55,20.3),(l+3.55,20.3),(l+3.71,19.6)],'85523c')
    bandpath([casept(l+x,20.6,y) for x,y in [(-5,-3.8),(-3,-5.4),(3,-5.4),(5,-3.8),(5,2.5),(3,4.4),(-3,4.4),(-5,2.5)]],1.13,brass,'Hips',5)
    stroke([casept(l,21.3,k) for k in (-4.5,1.15)],.82,gold,'Hips',5)
    # back straps attach to sash
    tube([(*casept(l,y,h),4.15,2) for y,h in [(3,-17),(0,-21),(-9,-24),(-24,-23)]],hide,'Hips',8,axis=axis)
# hip belt loop, oval carrying ring
def ring(center,u,v,r,col,w,n=18,m=5):
    stroke([V(center)+V(u)*cos(2*pi*i/n)+V(v)*sin(2*pi*i/n) for i in range(n+1)],r,col,w,m)
tube([(-43,-23,309,5.5,3),(-48,-33,316,6.4,3.1),(-51,-42,322,6,3.3),(-54,-41,326,5.5,3.6),(-55,-33,325,5.6,2.4)],hide,'Hips',8,axis=(1,-.5,0))
ring((-59,-42,331),(9.4,-3.8,2),(2.5,0,-13.6),2.35,'855328','Lamp',18,6)
ring((-59,-42.9,331),(9.75,-3.85,2),(2.5,0,-14.1),1.05,gold,'Lamp',18,4)
ring((-62,-50.5,346),(1.5,4,0),(0,0,6),1.7,'915022','Lamp',12,5)
ball((-63,-54,352),(4,4,3.8),gold,'Lamp',8,4)
group('12   Travelling light • cage')
def lampP(h):return V((-63-.068*(h-350),-55-13.5*sstep((h-350)/21)-.07*(h-350),h))
def lantern(profile,color,n=16,style=None):
    return stack([(h,*tuple(lampP(h))[:2],rx,rx) for h,rx in profile],color,'Lamp',n,style=style,shade=.33)
lantern([(351,3),(352,7),(355,9),(360,11.5),(362,17.8),(364,20.4),(367,20.6),(368,18)],lambda u,t,p:mix('74411c','c08233',.5+.49*sin(3*t+.13)))
lantern([(357.6,10.8),(359.1,13.35),(360.6,13.45),(361,12.5)],'643815')
lantern([(364,20.5),(365.1,21.5),(367,20.7),(368.7,19)],lambda u,t,p:['55331b','cd913d','9e6326','532e17'][round(u*3)])
lantern([(393,19),(394.4,20),(396,20),(398,16.6),(402.2,11),(404,10.3),(405.4,5.6),(407,5),(408,2)],'885423')
lantern([(393,20.2),(394.2,20.6),(395.6,20.3),(396,17.6)],'dc9938')
for j in range(6):
    t=(j+.5)*pi/3
    pts=[]
    for h,r in [(366,18.4),(371,21.5),(377,23.1),(383,23.25),(389,21.7),(395,16.6)]:
        p=lampP(h)+V((sin(t),-cos(t),0))*r
        pts.append(p)
    stroke(pts,1.65,'75421b','Lamp',6)
    stroke([p+V((sin(t),-cos(t),0))*1.35 for p in pts],.56,'e0a149','Lamp',4)
group('13   Lantern • ember',lightmat)
lantern([(367,17.8),(370,19.9),(375,21.3),(380,21.85),(385,21.2),(390,19.25),(394.3,16.3)],white,20,lambda u,t,p:panel(0,.125+.24*math.acos(clamp(cos(t*4),-1,1))/pi,u))
