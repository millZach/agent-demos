# small crested scales along the outer corners of each orbital arch
def bud(surface,c,azimuth,span,width,height,scale,material,weight,n=9):
    f=norm(azimuth)
    aa=norm(span-span.dot(f)*f)
    bb=f.cross(aa)
    rings=[]
    for t,r in [(0,0),(.21,.913),(.53,.92),(.803,.53),(1,0)]:
        cc=c+f*(t*scale)
        rings.append(surface.ring(cc,aa*(width*r),bb*(height*r),n,weight) if r else [surface.vert(cc,weight)]*n)
    surface.loft(rings,material)
for s in [-1,1]:
    e,n,a,b=eyes[s]
    for i,angle in enumerate([.51,.83,1.136]):
        radial=(-s*a*sin(angle)+b*cos(angle))
        tangent=norm(n.cross(radial))
        basep=e-n*.172+radial*.529+b*.074
        bud(skin,basep,radial*.625-n*.7,tangent,.124-.011*i,.157-.012*i,.327-i*.029,'crest','Head',9)
# Dorsal pearls, gently swept toward the tail
for j,(idx,radius) in enumerate([(6,.116),(8,.162),(10,.152),(12,.126),(14,.099),(16,.079),(18,.066),(20,.056)]):
    a,b,f=bodybasis(idx)
    co=centers[idx]+b*(back[idx][4]-.033)
    bud(skin,co-f*radius*.35,b*.67+f*.73,a,radius*.77,radius*.84,radius*1.65,'beads',bw(idx),9)
# One softly curled lily pad, scalloped at its notch. A separate removable part.
anchor=V((-.239,-1.161,2.268))
ln=norm((-.25,-.302,1))
la=norm(X-ln*ln.dot(X))
lb=ln.cross(la)
def local(x,y,z):return anchor+x*la+y*lb+z*ln
def padco(ang,r,z):
    rad=r*(1+.048*sin(3*ang+.41)+.025*cos(6*ang-.31))
    return local(.828*rad*cos(ang),.714*rad*sin(ang),z+.125*r*r+.049*r**3*cos(4*ang+.3)+.034*sin(3*ang)*r**2)
nb=38
loops=[]
for r,h in [(0,-.057),(.47,-.047),(.904,-.035),(.994,-.01),(1,.025),(.936,.052),(.678,.057),(.272,.046),(0,.028)]:
    if not r:rr=[lily.vert(anchor+ln*h,'Lily')]*nb
    else:
        rr=[]
        for i in range(nb):
            angle=2*pi*i/nb+2.462
            fac=.18 if i==0 else (.89 if i in (1,nb-1) else 1)
            rr.append(lily.vert(padco(angle,r*fac,h),'Lily'))
    loops.append(rr)
lily.loft(loops,'leaf',[0,.114,.25,.365,.449,.525,.689,.875,1.])
# Two rows of cup-shaped petals
flower=local(-.098,.047,.024)
def petal(phi,L,W,H,centre):
    fw=cos(phi)*la+sin(phi)*lb
    across=-sin(phi)*la+cos(phi)*lb
    loops=[]
    for f,r in [(0,0),(.248,.687),(.51,1),(.745,.854),(.912,.456),(1,0)]:
        c=centre+fw*L*f+ln*(f**1.65*H+sin(pi*f)*.026)
        if not r:
            rr=[lily.vert(c,'Bloom')]*8
        else:
            rr=[]
            for k in range(8):
                t=2*pi*k/8
                rr.append(lily.vert(c+across*(cos(t)*W*r)+ln*(.057*r*sin(t)+r*cos(t)**2*.047),'Bloom'))
        loops.append(rr)
    lily.loft(loops,'petal')
for k in range(6):petal(k*2*pi/6-.12,.54,.176,.305+.044*cos(k*2*pi/3),flower)
for k in range(5):petal(k*2*pi/5+.19,.329,.146,.426+.034*sin(k*2*pi/5),flower+ln*.028)
lily.blob(flower+ln*.217,la*.173,lb*.173,ln*.162,'Bloom','nectar',12,7)
