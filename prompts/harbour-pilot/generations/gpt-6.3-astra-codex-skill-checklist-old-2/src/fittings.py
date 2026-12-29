from oilskin import *
def hide(x,y,z,u,v):
    a=noise(x+.31*y,z,4)
    b=noise(x+.43*y,z,.63)
    return dict(col=tint([70,43,31],.94+.11*a+.07*b),rough=.54+.073*a,height=.05*a+.056*b)
def belting(x,y,z,u,v):
    mat=hide(x,y,z,u,v)
    t=(1-.13*g(z-285.5,.76)-.16*g(z-304.5,.77)+.15*g(z-287.2,.83)+.14*g(z-302.9,.73))
    for a in [-27,21,37]:
        t-=.42*g(x-a,1.16)*g(z-295.2,1.25)
    mat['col']=tint(mat['col'],t+.19*g(z-286,.33)+.145*g(z-303.3,.56))
    return mat
def twist(x,y,z,u,v):
    angle=u*2*pi*3-v*2*pi*31
    q=angle+noise(u*15,v*70)*.26+.18*np.sin(angle+.82)
    a=noise(u*46,v*288)
    hemp=(.887-.37*g(np.cos(q)+1,.478)+.12*np.sin(q)+.05*np.sin(6*angle)+.046*a)
    return dict(col=tint([172,130,79],hemp),height=.43*np.cos(q)+.078*a,bump=1.4,rough=.79)
def torus(name,C,R,r,n,m,wt,mat=brass):
    t=np.linspace(0,pi*2,n+1)[:,None]
    a=np.linspace(0,pi*2,m+1)[None,:]
    out=R+r*np.cos(a)
    P=cols(out*np.cos(t),r*np.sin(a),out*np.sin(t))+C
    sheet(name,P,mat,(24,44),wt,loop=True)
def belt():
    # backing against the knitted waist
    ring('Belt',[(282.5,0,558,62,47),(282.8,0,558,65,51.2),(285,0,558,66,52),(303,0,558,66,52),(305.8,0,558,65,51.5),(306.5,0,558,63,48)],32,belting,(606,64),torsoWt)
    pts=[(-8,503,284),(-6.2,503,282.9),(9,503,283),(11.4,503,285),(11.4,503,305),(9.65,503,307),(-6.3,503,307),(-8.6,503,305),(-8.6,503,285),(-7.8,503,283.6)]
    line('Buckle',pts,1.78,brass,torsoWt,7,(23,133),axis=[0,1,0],cap=0)
    line('Tongue',[(-10,502,295),(-4,501.7,295),(-3,501.9,295)],1.15,brass,torsoWt,7)
    line('Keeper stud',[(12.9,502,295),(8,501.6,295)],1.03,brass,torsoWt,7)
    for s in (-1,1):
        pts=np.array([(24,515,278),(25,510,281),(26,507,285),(28,507,295),(29,508,303),(30,511,309),(30,517,311)])
        pts[:,0]*=s
        tube('Keeper',np.column_stack((pts,np.full(len(pts),4.4),np.full(len(pts),1.65))),8,hide,(46,84),torsoWt,axis=[1,0,0])
    # Brass pocket telescope. The midsection is wrapped in leather.
    barrel=[(311.2,5.9),(311.65,7.2),(312.7,7.6),(315.1,7.6),(316.1,6.8),(317.15,6.8),(317.9,7.45),(319,7.38),(320,6.46),(339,6.5),(340,7.6),(342,7.61),(344,7.67),(377,8.1),(382,8.2),(394.5,8.15),(395.3,9.39),(398.25,9.5),(399.5,8.86),(400,7.9),(398.5,7.45)]
    def cylinder(st,mat,wt,n=14,name='Telescope'):
        return ring(name,[(z,40.6+(z-314)*.135,502-(z-314)*.022,r,r) for z,r in st],n,mat,(107,155),wt,cap=3)
    cylinder(barrel,brass,'Glass')
    cylinder([(339,8.2),(340,10.8),(344.4,10.7),(346,10.3),(347.25,9.8),(377.8,10.15),(378.8,10.95),(383.1,11.11),(384,10.24)],hide,'Glass',name='Leather case')
    for z in [344,379]:
        cylinder([(z-.86,10.88),(z,11.2),(z+1,10.9)],lambda x,y,z,u,v:tint(hide(x,y,z,u,v)['col'],1.33),'Glass',name='Welt')
    cylinder([(399,7.8),(399.76,7.4)],(30,57,57),'Glass',name='Lens')
    tube('Retainer',[(29,511,301,4,2),(34.5,506,312,4,2),(37.65,501,325,3.9,2),(42,498,347,4.27,2.15)],7,hide,(41,82),'Glass',axis=[1,0,0])
    # Four loops, laid and tucked under a short keeper
    for j in range(4):
        t=np.linspace(0,pi*2,36)
        a=14.85-j*1.82
        h=63-j*4.45
        xx=-42.85+a*np.sin(t)+np.cos(t)*6.15 + 1.21*j + 2.24*np.sin(t*2-.34*j)
        yy=500.1-j*4.45-4.71*np.sin(t+.18)+3*np.cos(t)-1.45*np.cos(2*t)
        # Tuck the return end of each coil behind the lapel.
        xx=np.maximum(xx,-41.8+7.25*np.cos(t)+np.maximum(-np.cos(t),0)*-3.14+np.minimum(np.sin(t),0)*5.12)
        zz=365-j*4.24-h*np.cos(t)-5.1*np.sin(t*2)
        K=cols(xx,yy,zz,4.83-.21*j)
        T=tube('Coiled hawser',K,7,twist,(78,517),'Hawser',cap=0,axis=[0,1,0])
        T.p[-1]=T.p[0]
    tube('Lashing',[(-33,513,287,5,2),(-35,503,292,5,2),(-36,492,294,5,2),(-36,479,298,5,2),(-36,478,307,5,2),(-36,501,315,5,2)],7,hide,(36,77),'Hawser',axis=[1,0,0])
def whistle():
    for s in [-1,1]:
        z=np.linspace(149,192,9)
        x=2+s*(192-z)*.4
        y=chest(z,x)-1.82
        y-=3.4*S(z,184,192)
        line('Tarred cord',cols(x,y,z),.844,(49,31,19),'Chest',6,sz=(12,80),cap=0)
    torus('Ring',(2,503.3,193.53),1.79,.54,12,5,'Whistle')
    def tex(x,y,z,u,v):
        mat=brass(x,y,z,u,v)
        col=sample(np.clip(1492.1+(x-2)*3.73,1482.6,1502),np.clip(674.9+(z-195)*3.29,674,736))
        mat['col']=mix(mat['col'],col,S(y,503,500))
        mat['metal']=.56
        return mat
    ring('Bosun whistle',[(195,2,503,1.6,1.78),(195.3,2,503,2.92,2.92),(199,2,502.6,3.2,3.2),(203,2,502,2.83,2.83),(206,2,501,2.6,2.6),(213.3,2,499.6,2.5,2.5),(214,2,499.5,3.03,3.03),(215,2,499.4,3.04,3.04),(215.2,2,499.4,2.16,2.16)],12,tex,(78,98),'Whistle',cap=3)
    ball('Aperture',(2,499.33,203.3),(2.12,.64,1.09),8,5,(38,22,11),(7,6),'Whistle')
