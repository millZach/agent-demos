from loom import *
import json
def skinpaint():
    t=Tile('Forearm',160,125,'ffc296',2.5)
    t.box(0,0,160,125,t.grad(['b66b4d','fac194','ffc79e','ffc59a','f9b88f']))
    t.path('M0 0 L160 0 L160 27 Q125 20 107 35 L96 26 Q61 19 0 30','b6684b')
    t.path('M0 14 L72 11 L52 19 L89 23 L59 23 L41 71 L51 28 L29 27 L0 41','a95940')
    t.path('M19 21 L24 43 L21 90 L24 76 L24 117 L0 117 L0 18','d88b66')
    t.path('M0 32 L10 73 L12 96 L15 124 L0 125','efa87e')
    t.path('M36 92 L28 118 L26 123 L28 115','a45139')
    t.path('M36 90 L33 109 L30 114','ffc69e')
    t.path('M119 22 L135 40 L143 67 L136 29 L160 49 L160 0','d9865b')
    t.path('M120 87 L127 109 L122 120 L133 114','df8c68')
    t.path('M75 33 L91 69 L85 37','f4b68d')
    t.path('M38 113 Q45 111 53 117 Q45 114 38 114','a95c42')
    t.box(0,122,160,3,'fdbe95')
    t=Tile('Palm',46,54,'ffc49b',8)
    c=t.ctx;c.translate(23,5)
    t.box(-23,-5,46,54,t.grad(['ffbe95','ffbd94','ffbf98','fcb68c'],(0,-5),(0,47)))
    t.path('M-17 4 Q-14 9 -14 22 Q-12 33 -17 34 L-23 42 L-23 -5 L-11 -5','d77e5b')
    t.path('M-15 10 Q-10 24 -7 26 L-13 24 Q-12 27 -15 28','f6a780')
    t.path('M5 4 Q-4 17 0 22 Q2 29 13 28 L19 18 L20 30 L17 31 L9 30 L4 35 L6 29 L-3 26 L-10 30 L-6 25 L-5 22 L-2 24 Q-4 13 5 4','db8660')
    t.path('M-4 21 L2 20 Q8 26 15 22 L12 26 Q5 29 -4 21','b86144')
    t.path('M2 10 Q-3 20 3 22 Q-1 16 6 10','ffe0b6')
    t.path('M-16 29 Q-11 33 -4 32 L11 30 L18 32 Q11 31 3 33 Q-12 35 -16 29','b5674e')
    t.path('M-8 26 L-3 32 L-5 26 L-9 24','b96444')
    t.path('M6 26 Q3 28 3 34 Q2 29 6 26 M-3 33 L-1 37 L0 33 L0 39','cc7655')
    t.path('M-8 5 Q1 1 7 5 Q2 2 -8 6 M-11 3 Q-8 0 3 1 Q-6 1 -11 4','b96e51')
    for x,z in [(-13,35),(-5,38),(4,39),(13,37)]:
        t.path([(x-3.5,z-3),(x-.3,z-1),(x+3,z-2),(x+.7,z-.95),(x-1,z-.65)],'d27e5b')
        t.path([(x+3,z+4),(x+4,z-3),(x+5,z+5)],'c67350')
    t=Tile('Dorsum',46,54,'ffc79f',7)
    t.ctx.translate(23,5)
    t.box(-23,-5,46,54,t.grad(['fbba91','ffc397','ffc79e','f4a87d'],(0,-5),(0,49)))
    t.path('M-12 0 L-13 9 Q-16 25 -19 26 L-21 14 L-20 -4 L-12 -5 M14 2 L21 32 L19 15 L17 0','dc8d67')
    for x,z in [(-13,33),(-5,37),(4,38),(13,36)]:
        t.path([(x*.28,-1),(x-1,z-10),(x-2,z-6)],'eb9a6b')
        t.path([(x*.28+1,7),(x,z-4),(x+2,z-8)],'ffdab4')
        t.oval(x,z-2,2.5,1.65,'ffddb3')
        t.path([(x-2,z-1),(x-1.6,z+.3),(x+2,z+1),(x-1.8,z+1)],'da815d')
        t.path([(x-4,z+5),(x-4,z-2),(x-3,z+3)],'be6747')
    t=Tile('Finger',96,156,'ffc39b',2.15)
    t.box(0,0,96,156,t.grad(['ffbf95','ffc89e','ffbe93','ffc19a','f5ad86']))
    for y in [0,56,103]:
        if y:
            t.path([(6,y-6),(23,y-1),(37,y-4),(27,y+2),(11,y+3),(3,y+4)],'de8863')
            t.line('M10 '+str(y-1)+' Q23 '+str(y+2)+' 35 '+str(y-2),'ae5f45',1.5)
            t.line([(59,y-4),(65,y-1),(78,y),(82,y-2)],'cc7859',1.25)
            t.line([(63,y+3),(74,y+4),(81,y+3)],'e38e6a',1)
        t.path([(0,y),(5,y+2),(2,y+32),(4,y+47),(0,y+54)],'dc895e')
        t.path([(39,y),(48,y+4),(52,y),(45,y+35),(41,y+49)],'faad80')
        t.path([(90,y+5),(96,y+22),(96,y+50),(92,y+42)],'e5956f')
    t.path('M57 141 L58 119 Q61 111 72 112 Q86 111 86 119 L87 141 Q84 149 72 149 Q61 148 57 141',t.grad(['ed9876','ffc3aa','ffc6b2'],(0,111),(0,149)),'c07455',1.35)
    t.path('M60 139 Q72 145 84 139 L82 145 Q72 149 61 144','ffe1c7')
    t.path('M65 117 Q72 113 78 117 L79 119 Q73 117 65 117','ffddc2')
    t.line('M65 124 L65 134','ffe2c7',1.8)
    t.oval(24,130,10,14,'ffc196')
    t=Tile('Thumb',96,156,'ffbf93',2)
    t.box(0,0,96,156,t.grad(['ec966e','ffc59b','ffc49c','fcb289']))
    t.path('M0 0 L12 0 Q5 26 22 43 L5 39 Q10 61 6 92 L2 109 L0 109 M39 0 L51 0 L52 47 Q47 52 44 86 L40 66','d9815a')
    t.path('M8 60 Q19 72 31 65 Q23 75 8 60 M10 97 Q22 101 36 95 Q26 104 10 97 M62 92 Q76 96 82 92 Q78 98 62 92','bb6947')
    t.path('M56 141 L57 112 Q61 104 72 104 Q86 104 88 113 L88 141 Q84 149 72 149 Q61 148 56 141',t.grad(['ed9876','ffc3aa','ffc6b2'],(0,106),(0,149)),'bd704e',1.35)
    t.path('M58 139 Q72 145 86 139 L84 145 Q72 149 60 144','ffe1c7')
    t.line('M65 119 L65 130','ffe2c7',1.9)

def rx(deg):
    a=rad(deg)
    return A([[1,0,0],[0,cos(a),-sin(a)],[0,sin(a),cos(a)]])
def ry(deg):
    a=rad(deg)
    return A([[cos(a),0,sin(a)],[0,1,0],[-sin(a),0,cos(a)]])
def localframe(s):return np.diag([s,1,1])@ry(27.5)@rx(10.8)
digits=['Little','Ring','Middle','Index','Thumb']
base=[-13.15,-5,4,13]
zm=[33.4,36.7,38,36.3]
lengths=[[16.3,9.7,9.1],[20,12.4,10.2],[21,13.5,11.2],[19.6,12.0,10.25]]
fan=[-9,-3,2,8.5]
def hand(s):
    m=Chunk('08   Hands  /  '+ ('left' if s==1 else 'right'))
    a=side(s);arm='Arm'+a;fa='Forearm'+a;hand='Hand'+a
    origin=A([154*s,-8,311]);Q=localframe(s)
    def tr(p):return origin+Q@A(p)
    def vertex(p,w):return m.vert(tr(p),w)
    bone(hand,origin,tr((0,0,37)),fa,Q[:,1])
    sec=[(-105,18,17),(-91,19.6,18.5),(-78,20,18.6),(-67,20.6,18),(-55,19,16.7),(-40,16,14.2),(-26,13.6,12),(-13,11.5,9.4),(-7,11.3,8.4),(-3,11.2,8.5),(0,11.3,8.25),(5,12,8.8),(9,13.6,9.0),(16,15.9,8.7),(25,17.4,7.5),(32,17.7,6.5)]
    rows=[];wt=[]
    for i,(z,w,d) in enumerate(sec):
        row=[];weights=[]
        for j in range(20):
            t=2*pi*j/20
            x=-sp(cos(t),.9 if z<5 else .76)
            y=-sp(sin(t),.94 if z<5 else .82)
            v=max(0,-(z+10)/84)
            u=x*w-5.2*v
            v=y*d+1.3*v
            if z>=5:
                v+=1.25*(z/32)*(-x*x+.36)
                if y<0:v-=(1.35*max(0,x)*min(1,(z-4)/9))
            row.append(A([u,v,z]))
            if z<-62:w0=mix(arm,fa,min(1,.37+(z+105)/45*.73))
            else:w0=mix(fa,hand,min(1,max(0,(z+7)/14)))
            if i in (12,13,14) and 8<=j<=10:w0=mix(hand,'Thumb1'+a,[.04,.30,.26][i-12])
            weights.append(w0)
        rows.append(row);wt.append(weights)
    webs=[-17.1,-9.2,-.55,8.6,17.35]
    webZ=[36.5,39.5,41.1,40,39.2]
    knz=[36.5,40.5,41.9,40]
    y0=[-1.4,-.16,.18,-.73]
    row=[];ww=[]
    for j in range(20):
        jj=min(j,20-j)
        d=-1 if j<10 else 1
        if jj==0 or jj==10:
            k=0 if jj==0 else 4;u=webs[k];v=-1.5 if not k else -1.1;z=webZ[k]
        elif jj%2==0:
            f=jj//2-1;u=base[f];v=y0[f]+d*[4.2,4.8,5.1,4.75][f];z=knz[f]
        elif jj in (1,9):
            u=webs[0]+.85 if jj==1 else webs[-1]-.8
            v=(-1.4 if jj==1 else -1)+d*3.37;z=webZ[0 if jj==1 else -1]
        else:
            k=jj//2;u=webs[k];v=[-.8,.0,-.25][k-1]+d*3.35;z=webZ[k]
        row.append(A([u,v,z]));w0={hand:.4}
        for f in range(4):
            factor=max(0,1-abs(u-base[f])/8.85)
            if factor>.001:w0[digits[f]+'1'+a]=factor*.6
        ww.append(w0)
    rows.append(row);wt.append(ww)
    for j in range(20):
        rows[-2][j]=lerp(rows[-2][j],row[j],.46)
        rows[-2][j][2]=row[j][2]-6.35
        wt[-2][j]={hand:.81}
        for k,v in ww[j].items():
            if k!=hand:wt[-2][j][k]=v*.32
    for ir in (12,13,14):
        for j,u in zip(range(6,11),[2.6,4.35,6.2,11.2,rows[ir][10][0]]):
            rows[ir][j][0]=u
        for j in [8,9]:
            rows[ir][j][1]-=2.1
        rows[ir][8][1]-=.5
    rows[13][8]+=A([-.85,-.6,0])
    rows[14][8][2]+=1.1
    rows[14][9][2]-=2.3
    rows[14][9][1]+=1.9
    rows[14][10][2]-=2.6
    rows[14][10][1]+=1.6
    ii=[[vertex(p,w) for p,w in zip(r,weights)] for r,weights in zip(rows,wt)]
    def stitch(one,two,j,tex):
        k=(j+1)%len(one)
        m.face([one[j],one[k],two[k],two[j]],tex,s<0)
    vs=[0,13,25,37,50,68,85,103,112,118,125]
    for i in range(len(rows)-1):
        for j in range(20):
            if i in [12,13] and j in [8,9]:continue
            k=(j+1)%20
            if i<10:tex=[uv('Forearm',8*l,vs[b]) for l,b in ((j,i),(j+1,i),(j+1,i+1),(j,i+1))]
            else:tex=[uv('Palm' if j<10 else 'Dorsum',p[0]+23,p[2]+5) for p in [rows[i][j],rows[i][k],rows[i+1][k],rows[i+1][j]]]
            stitch(ii[i],ii[i+1],j,tex)
    first=ii[-1]
    web=[first[0]]
    for j in [3,5,7]:
        p=lerp(row[j],row[20-j],.5);p[2]+=.12
        web.append(vertex(p,ww[j]))
    web.append(first[10])

    def digit(start,f,axis,rest,rs,tex):
        name=digits[f];bn=[name+str(j)+a for j in range(1,4)]
        prev=hand
        for j in range(3):
            def pivot(idx):return tr(rest[idx]+axis[:,1]*(-.53 if idx>0 and f!=4 else 0))
            bone(bn[j],pivot(j),pivot(j+1),prev,Q@axis[:,1]);prev=bn[j]
        prev=start
        for k,(z,r,d,wp,vt) in enumerate(rs):
            idx=min(2,int(wp));fac=wp-idx
            w=mix(bn[idx],bn[min(2,idx+1)],fac)
            cur=[]
            for j in range(8):
                t=2*pi*j/8
                x=-sp(cos(t),.84)
                y=-sp(sin(t),.84)
                if y<0 and vt>114:y*=1.08
                if y>0 and vt>112:y*=.90
                if f==4 and y>0 and k<4:y*=[.69,.75,.90,.96][k]
                p=rest[0]+axis@A([r*x,d*y,z])
                cur.append(vertex(p,w))
            for j in range(8):
                t0=rs[k-1][-1] if k else 0
                stitch(prev,cur,j,[uv(tex,l*12,v0) for l,v0 in [(j,t0),(j+1,t0),(j+1,vt),(j,vt)]])
            prev=cur
        m.face(prev,'f6ab85',s<0)
    for f in range(4):
        i=2+2*f
        start=[web[f],first[i-1],first[i],first[i+1],web[f+1],first[19-i],first[20-i],first[21-i]]
        r=[3.87,4.39,4.51,4.37][f]
        L=lengths[f];p,q,t=np.cumsum(L)
        z=zm[f];center=A([base[f],y0[f],z]);axis=ry(fan[f])
        rest=[center+axis[:,2]*v for v in (0,p,q,t)]
        rs=[(6.4,r,r*1.08,0,12),(p-5,r*.95,r,.105,39),(p,r*.985,r*1.07,.5,56),(p+5,r*.93,r*.97,.9,73),
            (q-3.4,r*.86,r*.90,1.055,87),(q,r*.87,r*.925,1.5,102),(q+3.3,r*.84,r*.88,1.945,117),
            (t-4.3,r*.82,r*.89,2,131),(t-2.25,r*.74,r*.79,2,143),(t-.65,r*.53,r*.55,2,151),(t,r*.25,r*.27,2,156)]
        digit(start,f,axis,rest,rs,'Finger')
    loop=[ii[12][8],ii[12][9],ii[12][10],ii[13][10],ii[14][10],ii[14][9],ii[14][8],ii[13][8]]
    w=unit([.39,-.44,.83])
    v=unit([.33,.93,.21]);u=unit(cross(v,w));v=unit(cross(w,u));axis=np.stack([u,v,w],axis=1)
    center=A([8.5,-4.1,11])
    start=min([loop[k:]+loop[:k] for k in range(8)],key=lambda row:sum(np.linalg.norm(m.v[j]-tr(center+axis@[-6*cos(i*pi/4),-6*sin(i*pi/4),6])) for i,j in enumerate(row)))
    rest=[center+w*z for z in (0,14,25.8,36.4)]
    rs=[(9.6,6.05,5.6,.41,24),(11.4,5.95,5.7,.38,43),(14,5.5,5.5,.5,58),(17,5.18,5.25,.95,65),
        (22.6,4.72,4.64,1,83),(25.8,4.75,4.69,1.5,96),(28,4.65,4.57,1.97,106),(32,4.5,4.4,2,126),
        (34.5,3.91,3.86,2,141),(36,2.6,2.49,2,152),(36.4,1.25,1.2,2,156)]
    digit(start,4,axis,rest,rs,'Thumb')
    m.ink((0,0),lambda i,p:.64 if p[2]<302 else (.4 if p[2]<340 else .37),'542725')
def hands():
    skinpaint()
    for s in [-1,1]:hand(s)
    json.dump(dict(fan=fan,base=base,zm=zm,lengths=lengths,digits=digits,Q=localframe(1).tolist()),open('work/hand.json','w'))

