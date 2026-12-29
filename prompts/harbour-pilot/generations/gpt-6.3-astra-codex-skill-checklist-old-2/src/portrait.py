from forge import *
# Landmarks in the large portrait. Each row maps from midsagittal profile to the ear.
# portrait height, half-breadth, profile y at x=0, 3, 6, 11, 16, 20, 24, temple
planes=[
(36,19,542,542,543,545,548,551,553,555),
(57,23,532,532,533,534,536,540,546,555),
(72,24.9,527,527,527.3,528,530.5,534.5,540,555),
(89,26.3,524,524,524,525,527,532,538,555),
(106,27.4,522,522,522.1,523,525.5,531,537,555),
(121,28.2,520.8,521,521,522,524,528,535,555),
(132,28.6,520.1,520.1,520,520,522,526,533,555),
(142,28.8,519.55,519.6,519.25,519.5,521,525.2,532,555),
(151,29,520,520.7,521,521,523,528,534,555),
(156,29.1,520.8,522,523.5,523.7,526,530,535,555),
(169,29.4,520,523.3,526,526,528,530.3,535,555),
(178,29.8,518,522.8,526.2,525.2,527.4,529,534.1,555),
(187,30.1,515.9,521.1,524.6,524.8,525,527.3,533,555),
(199,30.4,514.2,519,523.4,523.7,523.6,525.7,532,555),
(208,30.3,512.7,517,522.4,523.3,523.6,525.5,531.6,555),
(219,30,509.95,512.5,518.9,522,523.6,526.3,532.6,555),
(226,29.4,509.3,511.4,515.7,521.8,524,527.6,534,555),
(232,28.8,509.5,512.6,514.8,521.6,525,528.8,535,555),
(237,28.4,510.6,514.6,517.6,521.9,525.6,530,536,555),
(245,27.9,513.2,517.9,519.3,522.2,526,531.3,537.1,555),
(249,27.6,517.1,517.5,518.8,522,526,532,538,555),
(260,27.1,517.3,517.1,518.4,521.8,525.4,532.2,539,555),
(268,26.4,516.8,516.8,518.2,521.4,525.5,532,539.2,554.5),
(273,25.8,517.8,517.8,518.85,521.9,525.6,531.9,539.1,553.7),
(278,25.3,517.45,517.6,518.9,522,525.8,531.6,538.9,552.9),
(284,24.8,516.95,517.35,519.1,522.1,525.9,531.1,538.8,551.9),
(290,24.2,517.5,517.9,519.3,522.25,526,531,538.7,550.6),
(300,23.4,519.1,519.3,519.95,522.35,526.55,531.1,538.2,548.4),
(310,22.4,518.1,518.5,519.5,522.45,526.6,531,537.6,546),
(319,21.2,517,517.35,519.1,522.55,526.6,531.3,537.1,543.9),
(329,19.1,516.8,517.5,519.3,522.8,526.9,531.4,536.5,541.5),
(339,15.7,517.95,518.55,520.2,523.6,527.1,531,534,538.9),
(346,11.5,520.5,520.9,522.5,524.9,528,530,533,537.3),
(350,7.7,523.9,524,525,526.5,528.7,530,532.8,536.8),
(353,5.8,530.1,530.3,530.7,531.3,532,533,534,536.5)]
Xref=np.array([0,1.25,2.4,3.6,4.65,5.7,6.7,7.75,9,10.35,11.7,13.05,14.35,15.55,16.85,18.15,19.7,21.4,23.,24.55,26.2,27.65,28.75,29.4])
fid=np.array(planes)
prof=PchipInterpolator(fid[:,0],fid[:,1:])
def depth(v,x):
    w,*p=prof(v)
    f=abs(x)*29.4/w
    return PchipInterpolator([0,3,6,11,16,20,24,29.4],p)(f)-1.3*g(f-27.7,1.9)
def skin(x,y,z,u,v):
    px=x*4.08;py=(z-18)*4.05
    limit=ip(py,(0,18),(68,33),(88,55),(135,78),(174,88),(206,96),(239,91),(277,78),(307,75),(326,60),(340,35),(347,16),(365,10))
    pu=np.clip(px,-limit,limit)
    skin=sample(1486.6+pu,np.minimum(346,py))
    alt=sample(1486.6+np.sign(px)*(50+19*np.sin(y*.087+z*.017)),np.clip(218+(z-70)*2.35+np.sin(y*.12)*6,180,255))
    q=sample(np.clip(y,529,554),np.clip(z-.5,48,91))
    alt=mix(alt*.9,q,.74)
    alt=tint(alt,.96+.032*noise(y,z,1.3)+.024*noise(y,z,.34))
    fade=S(y,528,538)*.935
    fade=np.maximum(fade,S(abs(x),19.35,22.75)*S(py,115,140)*S(py,185,155))
    skin=mix(skin,alt,fade)
    skin=tint(skin,1+.057*noise(y+z*.276,z,.72)*fade)
    # Warm bounced light below the jaw and at the ears
    under=sample(1486+np.clip(x,-14,14)*4,np.clip(368+(z-105)*2,354,400))
    skin=mix(skin,under,S(py,347,355))
    skin=skin*.945*np.array([1,.985,.95])+2.4
    skin=skin+(skin-gaussian_filter(skin,(1.65,1.65,0)))*.51
    return dict(col=skin,rough=.64-.11*g(x,6)*g(py-225,40),bump=.48)
def lidval(f,s):
    # upper and lower waterline
    up=ip(f,(5.7,171),(7.75,165),(10.35,160.2),(13,160.1),(15.55,164.4),(16.85,168.7))
    dn=ip(f,(5.7,171),(9.,173.8),(11.7,175.25),(14.35,174.2),(16.85,168.7))
    return up-s*.85+1.36,dn-s*.85-1.33
def jaw(P):
    q=P.copy()
    x,y,z=q.T
    t=S(z,84.6,88.8)*S(y,570,527)
    q[...,2]+=4*t
    q[...,1]+=(z-78)*.085*t
    return q
def face():
    for s in [1,-1]:
        suf=side(s)
        rows=[36,57,72,89,106,121,132,142,151,156,159,161,162,174,175,178,184,188,199,208,219,226,232,237,244,248,260,266,270,272,274,276,280,285,290,300,310,319,329,339,346,350,353]
        points=[];blink=[];opened=[]
        for k,v in enumerate(rows):
            W=prof(v)[0]
            f=Xref
            x=f/29.4*W
            py=np.full(len(f),v,dtype=float)
            y=depth(v,x)
            up,dn=lidval(f,s)
            a=I(f,4.65,5.7)*I(f,18.15,16.85)
            h=clamp((f-5.7)/11.15)
            top=np.minimum(up,dn)
            # Place the edge loops over the eyeball and meet at both canthi
            hinge=525.2+.108*(f-10.75)**2+.18*(f-10.75)
            if v in (156,159,161,162,174,175,178,184):
                pos={156:top-6.9,159:top-3.55,161:top-.85,162:top,174:dn,175:dn+1.1,178:dn+3.9,184:dn+8.25}[v]
                dy={156:-1.7,159:-1.22,161:-.76,162:.36,174:.36,175:-.69,178:-.46,184:-.25}[v]
                if v in (162,174):
                    py[:]=168
                    y=depth(168,f/29.4*prof(168)[0])
                    x=f/29.4*prof(168)[0]
                    y-=2.6*g(f-2,2)*0
                py=lerp(py,pos,a)
                y=lerp(y,hinge+dy,a)
            # Skin folds, with sharper creases either side of the nose
            y+=.5*g(f-2.45,1.15)*g(v-143,14)
            y-=.38*g(f-1.45,.65)*g(v-260,5)
            y+=.96*g(f-(7.75+(v-230)*.143),.84)*g(v-250,29)
            y+=.74*g(f-14.35,.69)*g(v-286,18)
            y+=.56*g(f-5.9,.96)*g(v-236,3.)
            y+=.91*g(f-7.75,.68)*g(v-231,10)
            y-=.89*g(f-6.05,1.22)*g(v-228,8)
            if 260<=v<=285:
                m=I(13.05-f,0,2.7)
                arc=1.7*g(x,2.4)-.7*g(x-6,2.35)-1.25*g(x-10,2.)
                py+=arc*m
                if v in (272,274):
                    x=f/29.4*prof(273)[0]
                    y=depth(273,x)+.73*g(f-14,.83)+.75*g(f,10.7)
                    py=273+(v-273)*m*.52+arc*m
            z=18+py/4.05
            P=cols(x*s,y,z)
            B=P.copy()
            if 156<=v<=184:
                amount={156:.06,159:.42,161:.91,162:1,174:-.0,175:-.12,178:-.13,184:-.03}[v]
                if v==174:amount=0
                B[:,2]+=a*(dn-top)/4.05*amount*.94
                if v==174:B[:,2]-=a*(dn-top)/4.05*.06
                if v in (162,174):B[:,1]-=a*.7
            M=P.copy()
            if v>=274:
                d=S(552-y,0,24)*S(v,271,299)
                d=np.maximum(d,I(13.05-f,0,6.2))
                M[:,2]+=d*4.65;M[:,1]+=d*(.35+.06*(v-274)/4.)
            if v in (272,274):
                edge=f>=13.05
                M[edge]=P[edge]
            points.append(P);blink.append(B);opened.append(M)
        split=[0,rows.index(162),rows.index(174),rows.index(272),rows.index(274),len(rows)-1]
        # central slit rows only connect skin outside the openings
        for l,(a,b) in enumerate(zip(split,split[1:])):
            if b-a==1:continue
            p=sheet('Weathered skin',points[a:b+1],skin,(224,[244,0,197,0,154][l]),'Head',rev=s<0,joint='dermis')
            if l<3:p.shape('Blink'+suf,blink[a:b+1])
            if l>2:p.shape('Mouth_Open',opened[a:b+1])
        # the skin folds back, forming inner lips and the mucosa
        for k in [rows.index(272),rows.index(274)]:
            edge=np.array(points[k][:12])
            A=np.stack([edge,edge+[0,3,0]])
            M=np.stack([opened[k][:12],opened[k][:12]+[0,3,0]])
            sheet('Vermilion',A,(78,35,28),(36,6),'Head',rev=(s<0)^(k==rows.index(274)),joint='dermis').shape('Mouth_Open',M)
        # back of head, shaped from the same rows, below the occiput taper under jaw
        edge=np.array(points)[:,-1,:]
        t=np.linspace(0,pi/2,6)[None,:]
        xx,yy,zz=edge.T[:,:,None]
        back=ip(zz,(26,572),(40,588),(60,594),(78,587),(88,580),(96,561),(105,538),(106,537))
        skull=cols(xx*np.cos(t),yy+(back-yy)*np.sin(t),zz-7*np.sin(t)*S(zz,79,100))
        sheet('Jaw • temple',np.concatenate([skull[:21:3],skull[21:]]),skin,(74,118),'Head',rev=s<0,joint='dermis')
        # Sclera and iris surface. Curved reverse surface lives in the socket
        i=np.linspace(4.1,18.45,15)[None,:]
        j=np.linspace(-1,1,9)[:,None]
        P=cols(i*s,525.12+.108*(i-10.75)**2+.18*(i-10.75)+1.7*j*j,59.34-.23*s+j*3.75)
        def iris(x,y,z,u,v):
            X=abs(x)-11.04;Z=z-58.87+np.sign(x)*.2
            r=np.sqrt(X*X+Z*Z)
            a=np.arctan2(Z,X)
            whites=tint([183,147,116],1-.34*S(abs(X),1.6,5.6)-.18*S(Z,-.55,-1.9))
            iris=tint([107,92,73],.97+.18*np.sin(26*a+r)+.14*np.cos(37*a-r*2)+.18*Z)
            iris=mix(iris,[39,29,23],S(r,1.84,2.47))
            iris=mix(iris,[20,16,11],S(r,1.23,.95))
            iris=mix(iris,[251,234,211],g(X-.44,.4)*g(Z+.56,.32))
            iris=mix(iris,[229,236,222],.65*g(X-.03,.12)*g(Z+.75,.17))
            return mix(whites,iris,S(r,2.74,2.38))
        sheet('Grey hazel',P,iris,(92,50),'Eye'+suf,rev=s<0,rough=.38,bump=.06)
        # lashes following the upper margin, with blink target
        lashes=points[rows.index(161)][5:15].copy();lashes[:,1]-=.12
        l=line('Lash',lashes,.155,(50,30,21),'Head',5,(12,48))
        l.shape('Blink'+suf,l.p+(blink[rows.index(161)][5:15]-points[rows.index(161)][5:15])[:,None,:])
        # ear shell and helix
        def ear(x,y,z,u,v):
            p=sample(1486+np.sign(x)*(86+np.clip((y-552)*1.35+10,4,30)),np.clip((z-18)*4.05,207,264))
            return tint(mix(p,[147,91,55],.36),1-.27*g(y-558.4,2.44)*g(z-73,4.9))
        RR=np.array([[.79*s,-.613*s,0],[.613,.79,0],[0,0,1]])
        ball('Ear',(27.65*s,559.4,73.4),(4.95,6.6,10.65),12,9,ear,(70,75),'Head',rot=RR,rev=s<0)
        line('Helix',[(28*s,556,71),(30.75*s,555.7,68),(31.56*s,557.4,66),(31.5*s,562.7,66.3),(31*s,565.6,70),(30*s,565,75),(28.9*s,561,81)],1.07,(160,103,71),'Head',6,steps=13)
        ball('Tragus',(29.72*s,555.3,74),(1.6,2.1,2.8),7,5,(155,94,56),(12,15),'Head')
        line('Antihelix',[(29*s,553,73),(31*s,554.3,71),(32*s,555,75),(31.4*s,555.7,78.2),(29*s,557,80.7)],.794,(154,93,59),'Head',5)
        ball('Concha',(31.29*s,555.02,74.83),(1.27,1.66,2.24),8,5,(79,39,22),(16,22),'Head')
    ball('Mouth cavity',(0,523.6,86.8),(10.25,3.5,4.9),16,8,(49,18,14),(12,12),'Head')
    ball('Upper teeth',(0,521.35,85.14),(8.5,1.15,1.67),16,6,(177,136,103),(20,10),'Head')
    teeth=ball('Lower teeth',(0,521.35,86.9),(8.1,1.11,1.25),16,6,(154,120,94),(20,10),'Head')
    teeth.shape('Mouth_Open',teeth.p+[0,.36,4.3])
    # throat, sternocleidomastoid tendons
    def necktex(x,y,z,u,v):
        p=sample(1486.5+x*3.43,np.clip(354+(z-99)*2.0-.92*abs(x),350,384-abs(x)*.84))
        q=sample(1486.5+x*2.3,np.clip(353+(z-98)*1.66+4*np.sin(y*.13),350,385))
        return tint(mix(p,q,S(y,539,558)),.94+.055*noise(y,z,.74)+.048*noise(x,y+z,1.4))
    def tendons(x,y,z,t,v,st):
        b=1.47*g(abs(t)-(.9-.64*v),.13)+.67*g(t,.19)
        return x+np.sin(t)*b,y-np.cos(t)*b,z
    ring('Neck',[(82,0,559,16,13),(88,0,558,20.5,20),(96,0,556,19,23),(101,0,555.8,18.2,21.6),(106,0,556,17.6,20.2),(111,0,557.5,17.7,19.7),(118,0,559.8,18.9,20),(128,0,562,20,23),(147,0,564,23,27)],26,necktex,(220,100),lambda x,y,z,u,v:Wpair('Head','Neck',S(z,94,109)),mod=tendons,cap=3)
