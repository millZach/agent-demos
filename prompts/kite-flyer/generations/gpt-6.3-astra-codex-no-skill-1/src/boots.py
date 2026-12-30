from loom import *
def bootpaint():
    t=Tile('Leather',280,140,'26393b',2)
    t.box(0,0,280,140,t.grad(['233638','263b3e','2c4245','1d2d30']))
    def side():
        t.path('M0 0 L60 0 L45 50 L67 65 L59 73 L78 88 L51 80 L60 86 L30 89 L22 86 L0 89','1a2a2c')
        t.path('M0 79 Q45 76 46 136 L0 140','26393b','0f171d',2.2)
        t.line('M0 82 Q39 79 43 138','395052',1.3)
        t.path('M0 0 L33 0 L25 55 L35 64 L14 62 L27 79 L0 77','1f3034')
        t.line('M19 0 L15 55 L19 77','121f23',1)
        t.path('M140 0 L105 0 L107 44 L96 56 L104 67 L96 85 L106 107 L140 112','1a292b','111a20',1.7)
        t.path('M140 0 L113 0 L110 44 L105 55 L112 67 L104 85 L118 105 L140 106','27383a')
        t.path('M62 49 L90 53 L71 56 L80 59 L66 58 L53 55','1a292e')
        t.path('M85 90 Q59 109 60 140 L64 140 Q59 112 85 90','131d22')
        t.path('M81 101 Q140 80 142 93 L142 140 L87 142 Q100 120 81 101','283c3f','101c22',1.65)
        t.line('M84 102 Q120 89 140 94','405659',1.8)
        t.path('M88 129 L104 134 L140 134 L140 140 L90 140','1b2a2e')
        t.path('M115 112 Q117 105 140 105 L140 114 Q126 115 115 112','485d60')
    t.both(side)
    t.box(137.5,94,5,45,t.grad(["283c3f","283c3f","283c3f"],(0,94),(0,139)))
    t.box(137.5,105,5,9,"485d60")
    t.box(138,134,4,6,"1b2a2e")
    t=Tile('Tread',300,32,'363335',1.75)
    t.box(0,0,300,32,t.grad(['201c1e','4b4849','343133','302d30']))
    t.box(0,3,300,2,'646061')
    t.box(0,29,300,3,'211f24')
    for x in (8,22,50,64,90,113,137,146,167,185,210,236,247,278,293):
        t.path([(x,32),(x-1,20),(x+2,19),(x+3,32)],'151416')
        t.box(x+3,21,1,8,'585553')
    t=Tile('Tongue',140,30,'212e33',2)
    t.box(0,0,140,30,t.grad(['364649','263b3e','213335']))
    t.box(2,2,136,25,None,'131f25',1.4)
    t.box(2,4,136,1,'405254')
    t.box(55,0,31,30,'182528')
    t=Tile('Lace',32,32,'dc5714',2)
    t.box(0,0,32,32,t.grad(['51240f','974111','f98120','ff8a25','b44210','341c14'],(0,0),(32,0)))
def boot(s):
    a=side(s);calf='Shin'+a;foot='Foot'+a;toe='Toe'+a
    m=meshes['06   Switchback  /  high-tops']
    ang=rad(16)
    def tr(p):
        u,v,z=p
        return A([s*(95+u*cos(ang)+(11-v)*sin(ang)),11+u*sin(ang)+(v-11)*cos(ang),z])
    rr=[(647,17.5,-11,30),(656,18,-12,32),(672,18,-12,31),(682,18,-15,31),(688,18,-17,32),(693,19,-22,30),(701,19,-30,35),(709,21,-44,37),(714,23,-59,38),(719,24,-69,39),(724,25,-73,39),(733,25,-74,39),(739,25,-74,39)]
    vs=[0,13,32,49,56,63,73,86,94,101,109,126,140]
    rows=[];ws=[]
    def pos(i,t):
        z,w,front,back=rr[i]
        y=(front+back)/2+sp(cos(t),.64)*(back-front)/2
        x=sp(sin(t),.8)*w*(1-min(1,max(0,(i-5)/4))*.215*max(0,cos(t)))
        z=z+(.7*cos(2*t)*sin(i) if i<9 else 0)
        return (x,y,z)
    def wt(y,h):
        if h<693:return mix(calf,foot,np.clip((h-646)/38,0,1))
        return mix(foot,toe,np.clip((-y-29)/25,0,1))
    for i in range(len(rr)):
        pts=[pos(i,j*2*pi/20) for j in range(20)]
        rows.append([tr(p) for p in pts])
        ws.append([wt(y,h) for x,y,h in pts])
    m.strip(rows,ws,wrap('Leather',20,vs),ink=.84,inkcol='10151a',capcol='162126')
    # toe spring and raised waist under arch
    tread=[];tws=[]
    for k,(z,d) in enumerate([(736,1),(738,1.063),(748,1.067),(752,1)]):
        row=[];ww=[]
        for j in range(24):
            t=j*2*pi/24
            u=26*d*sp(sin(t),.71)*(1-.23*max(0,cos(t)))
            y=-17+sp(cos(t),.64)*56*d
            ht=z-(8.4 if k>=2 and -21<y<8 else 0)-max(0,-58-y)*.21
            row.append(tr((u,y,ht)));ww.append(wt(y,z))
        tread.append(row);tws.append(ww)
    m.strip(tread,tws,wrap('Tread',24,[0,5,24,32]),ink=.73,inkcol='171417',capcol=['10171b','282426'])
    path=[tr([0,11,h]) for h in [646,648,664,666]]
    def cuff(i,j,p,t,u,v):
        x=sp(sin(t),.87)*[19,21,20.5,19][i]
        y=10+sp(cos(t),.87)*[21,24,23,21][i]
        return tr([x,y,[646,648,664,666][i]])
    m.tube(path,1,[calf,mix(calf,foot,.08),mix(calf,foot,.48),mix(calf,foot,.54)],wrap('Tongue',16,[0,4,27,30]),n=16,fn=cuff,ink=.85,inkcol='10161a',capcol='18272b')
    m.tube([tr((0,-9,h)) for h in (642,644,653,676)],[(9,3),(11,4),(12,6),(12,5)],[calf,calf,mix(calf,foot,.24),mix(calf,foot,.8)],'25393d',n=8,axis=(s*cos(ang),sin(ang),0),ex=.56,ink=.6,inkcol='0f1a1f')
    # floating stitched eyelet rows and physical cross laces
    eye=[(656,-15,10.5),(669,-12.7,10),(681,-14.7,10),(692,-20,10.5),(701,-30.2,11),(708,-42,11),(712,-50,11.5)]
    # padded tongue rising off the vamp
    m.tube([tr((0,y+2.8,h)) for h,y,x in eye],[(12,4.6),(12,4.5),(12,4),(12,4),(12,3.3),(12.5,3),(12.5,2.5)], [wt(y,h) for h,y,x in eye],'29393d',n=8,axis=(s*cos(ang),sin(ang),0),ex=.56)
    def cord(pts,r=1.7):
        ww=[wt(y,h) for x,y,h in pts]
        m.tube([tr(p) for p in pts],r,ww,wrap('Lace',6,list(np.linspace(0,32,len(pts)))),n=6,axis=(0,0,1),capcol='783213')
    for k in [-1,1]:
        for i,(h,y,x) in enumerate(eye):
            if i<6:
                # outline socket with dark leather backing
                m.tube([tr((k*x,y+6,h+1)),tr((k*x,y-1.3,h-.2))],(3.25,3.4),wt(y,h),'101a1e',n=7,axis=(s,0,0),capcol=['121a20','613822'])
            if i<5:
                nh,ny,nx=eye[i+1]
                offset=.8 if k>0 else .1
                cord([(k*x,y-1,h),(.4,.5*(y+ny)-2.6-offset,.5*(h+nh)-offset*.75),(-k*nx,ny-.9,nh)],1.77)
        cord([(0,-19,656),(k*6,-20,658),(k*10,-19,664)],1.9)
    cord([(-11,-43,708),(1,-48,706),(11,-43,708)],1.9)
    cord([(-11,-52,713),(0,-55,711),(11,-52,713)],1.9)
    cord([(-10,-15,654),(-6,-19,654),(0,-20,655),(7,-19,654),(10,-15,654)],1.9)
    m.ball(tr((0,-20,655)),(3.3,2.6,3.9),wt(-20,655),'ee681c',n=7,k=4,ink=.53,inkcol='482016')
def boots():
    bootpaint()
    Chunk('06   Switchback  /  high-tops')
    boot(-1);boot(1)

