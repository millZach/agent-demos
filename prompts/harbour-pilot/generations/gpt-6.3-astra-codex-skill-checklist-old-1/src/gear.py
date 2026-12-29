cat='Details'
def leatherpaint(u,v):
    val=noise(u,12,12)*4+noise(u,76,38)*2.8+grain(u,3)
    val+=.7*seam(v*30-4,u*119)+.7*seam(26-v*30,u*119)
    return a([76,48,34])+ch(val)
tile('leather',(232,122),leatherpaint,.53,0,.48)
def brass(u,v):
    p=sample(1484+19*u,710+20*v)
    p=grade(p,[204,145,67],.35)
    c=noise(u,16,10)*3.2+grain(u,3)+noise(u,30,50)*2.2
    return p+ch(c+14*cos(u*pi*2))
tile('brass',(124,102),brass,.37,.68,.19)
def ropetex(u,v):
    a1=2*pi*(u*3+v*26)
    f=cos(a1)+.55*sin(a1+.48)
    t=cos(a1*5+v*106+sin(a1))
    c=20*f-50*G((f+1.07)/.21)+grain(u,3)+noise(u,47,176)*4+7*t
    return a([169,126,78])+ch(c)
tile('rope',(102,594),ropetex,.87,0,.76)
flat('stitch',[131,97,65],.73)
flat('edge',[98,62,38],.63)
flat('cord',[57,36,21],.8)
flat('lens',[32,52,46],.21,.32)
# Lathed fittings use deliberate bevels and rolled rims.
def lathe(start,end,rows,W,n=14,capmat=None,vec=None):
    start=a(start);end=a(end)
    p=a([mix(start,end,z) for z,r,m in rows])
    r=a([r for z,r,m in rows])
    return tube(p,r,lambda i,j:rows[i][2],W,n,vec=vec,capmat=capmat or rows[-1][-1])
# Two banks of three stamped brass buttons sit on the slope of the coat.
for s in (-1,1):
    for k,(t,u,size) in enumerate([(244,.138,8.9),(312,.119,9.36),(391,.101,9.77)]):
        C=coatPt(t,u,s)+[0,-.7,0]
        U=unit(coatPt(t,u+.011,s)-coatPt(t,u-.011,s))
        V=unit(coatPt(t+2,u,s)-coatPt(t-2,u,s))
        N=unit([s*.28,-1,.045])
        W=coatW(s,u,t)
        p=C-N*2
        Q=lathe(p,p+N*8.32,[(0,size*.72,'patina'),(.24,size,'bronze'),(.44,size,'edgegold'),(.56,size*.93,'patina'),(.55,size*.73,'bronze'),(.68,size*.69,'brass'),(.91,size*.51,'gold'),(1,size*.25,'brass')],W,n=14,capmat='gold',vec=U)
        for j in [-1,1]:
            oval(C+6.4*N+U*j*1.19,[.68,.66,.68],'patina',W,5,3)
# Belt at the natural waist
ang=2*pi*np.arange(36)/36+pi
def strap(t,x,y,ry,rx):
    return np.stack([x+rx*np.sign(sin(ang))*abs(sin(ang))**.86,y-ry*np.sign(cos(ang))*abs(cos(ang))**.86,t+sin(ang)*.9],-1)
P=a([strap(z,0,-4,46.7*f,61*f) for z,f in ((283,.94),(282.8,1),(285,1.025),(296,1.023),(305,1.024),(308,1),(309,.94))])
beltW=body((0,0,296))
patch(P,'leather',beltW,True,uv=linearuv(37,[0,.03,.12,.5,.88,.97,1]))
for k in (1,5):tube(P[k],1.06,'cord',beltW,4,True,vec=[0,0,1])
for s in (1,-1):
    R=a([[s*21,-46,280],[s*22,-51,285],[s*24,-52,296],[s*26,-51,306],[s*27,-46,312],[s*28,-43,317]])
    tube(R,(5.17,2.39),'leather',beltW,8,vec=[1,0,0])
    tube(R+[-s*3.2,-2.1,0],.57,'stitch',beltW,4)
    tube(R+[s*3.2,-2.1,0],.57,'stitch',beltW,4)
    for j in range(3):oval([s*(15+10*j),-51+(15+10*j)**2*.005,296],[1.28,.72,1.26],'hole',beltW,7,4)
buckle=rectpath(np.array([1,-54.6,296]),[1,0,0],[0,0,1],11,13,2.6)
tube(buckle,2.1,'brass',beltW,8,True,vec=[0,1,0])
for s in [-1,1]:tube([[1+s*13,-54,296],[1+s*10,-56,296],[1+s*6,-55,296]],1.24,'gold',beltW,7)
# Four full turns of laid rope. The gathers compress beneath a leather keeper.
rope=bone('Hawser',(-44,-51,296),(-51,-64,429),'Hips')
for j in range(4):
    t=np.linspace(0,2*pi,30,endpoint=False)
    x=-43.6+(13.75+1.24*j)*sin(t)+3.7*cos(t)+1.8*sin(2*t)-1.6*j
    y=-55.7+2.2*j-2.5*cos(t)-8.2*sin(t)-3*sin(t)**2
    z=343+6.4*j-(47+5.7*j)*cos(t)+2.8*sin(t+.6*j)
    # Push lower turns forward and tip the loops across the hip
    y-=(1-cos(t))*1.2*j
    y+=2.3*smooth((-x-49)/10)
    p=np.stack([x,y,z],-1)
    tube(p,5.14,'rope',rope,7,True,vec=np.tile([0,1,0],(len(t),1)))
tube([[-41,-48,285],[-42,-60,284],[-43,-65,289],[-43,-66,300],[-45,-66,306],[-48,-60,313],[-48,-49,310]],(5.7,2.24),'leather',beltW,8,vec=[1,0,0])
# Collapsible brass telescope with raised barrel ferrules, and its hanging loop.
glass=bone('Spyglass',(42,-52,300),(58,-65,403),'Hips')
tube([[29,-47,284],[35,-48,301],[41,-55,312],[44,-58,328],[46,-59,346],[50,-55,354]],(5.7,2.8),'leather',beltW,8,vec=[1,0,0])
origin=a([41,-58,312])
tip=a([55.8,-66,403])
Q=lathe(origin,tip,[
 (0,5.9,'brass'),(.017,7.7,'gold'),(.049,7.7,'patina'),(.063,6.51,'edgegold'),(.088,7.49,'brass'),(.104,6.58,'brass'),
 (.285,6.58,'bronze'),(.304,8.14,'gold'),(.326,9.62,'leather'),(.366,9.8,'edge'),(.378,10.1,'bronze'),(.401,9.87,'cord'),
 (.43,9.42,'leather'),(.738,9.78,'edge'),(.754,10.22,'bronze'),(.766,10.30,'patina'),(.8,10.1,'leather'),
 (.826,10.0,'bronze'),(.845,8.22,'brass'),(.937,8.22,'bronze'),(.952,9.6,'edgegold'),(.966,9.8,'gold'),(.992,9.71,'bronze'),(1,8.5,'patina'),(.985,7.0,'lens')],glass,16,'lens',vec=[1,0,0])
tube(Q[12:15,0],.55,'stitch',glass,4)
# Polished signal whistle and cord
whistle=bone('Whistle',(0,-55,192),(0,-61,216),'Chest')
for s in [-1,1]:
    tube([[s*18,-37,148],[s*15,-45,156],[s*9,-51.4,171],[s*4,-54,184],[0,-55.5,193]],.95,'cord','Chest',6)
torus([0,-55.8,193.7],2.35,.79,'gold',whistle,n=12,m=5)
lathe([0,-56.1,195.6],[0,-62,216],[(0,1.85,'bronze'),(.03,3.65,'brass'),(.1,3.79,'gold'),(.34,3.7,'edgegold'),(.38,3.51,'brass'),(.91,3.47,'gold'),(.941,3.83,'brass'),(1,3.73,'patina')],whistle,12)
patch([[[-2.6,-61.2,201.9],[0,-61.9,201.9],[2.6,-61.2,201.9]],[[-2.6,-62.1,205.1],[0,-62.75,205.1],[2.6,-62.1,205.1]]],'hole',whistle)
tube([[-2.6,-62.1,205.3],[0,-62.75,205.3],[2.6,-62.1,205.3]],.33,'edgegold',whistle,4)
