from loom import *
def twill():
    for n in [0,1]:
        t=Tile('Twill'+str(n),280,352,'f1dfc7',1.55)
        t.box(0,0,280,352,t.grad(['cab298',(.1,'f0dfc6'),(.4,'f2e2ca'),(.75,'eedac1'),'f3e4cc']))
        t.path('M0 0 L33 0 L33 63 L35 72 L30 78 L32 90 L31 83 L52 156 L37 126 L31 181 L13 217 L0 231','ac9075')
        t.path('M34 65 L62 52 L41 62 L35 66 L63 65 L47 71 L74 92 L46 77 L47 81 L27 111 L9 103','ad967a')
        t.path('M35 65 L57 65 L43 71 L54 80 L40 74 L35 83','987f67')
        t.path('M34 66 L55 65 L46 68','d6c0a4')
        t.path('M34 66 L34 69 L33 101 L13 122 L0 133 L0 53','988268')
        t.path('M245 54 Q222 59 201 63 L229 66 L212 83 L232 72 L221 95 L245 75 L259 169 L280 182 L280 54 L246 54','ab937a')
        t.path('M245 63 L223 68 L234 68 L220 79 L245 70 L267 122 L280 123 L255 61','987f67')
        t.path('M98 115 L108 180 L144 187 L151 163 L148 114','ad9476')
        t.path('M101 120 L117 215 L103 190 L98 155 L100 124','cbb79f')
        t.path('M270 0 L280 0 L280 264 L268 225 L260 199 L275 205 L265 158 L252 117 L241 47 M0 177 L32 235 L0 234','b69e80')
        t.line([(140,2),(140,344)],'9e815d',.85);t.line([(142,2),(142,344)],'fff1d9',1)
        if n:
            t.path('M0 167 L52 233 L36 198 L16 182 L12 162 M124 163 L78 242 L86 261 L92 234 M0 242 Q55 262 58 284 Q57 306 20 283 L0 284 M106 322 Q83 331 76 310 L131 257 L147 271 L134 272','a18a71')
            t.path('M162 222 L222 301 Q185 281 178 252 L186 260 M216 174 L272 243 L254 251 L236 225 M207 277 Q210 295 238 310 Q210 309 206 297','ad9479')
        else:
            t.path('M18 163 L85 254 L70 226 L33 178 L56 225 L16 186 M112 171 L124 233 L133 221 M110 237 Q72 258 87 286 L126 270 L106 275 Q116 262 110 237 M2 245 L40 274 L101 309 L57 267','a48d73')
            t.path('M179 175 Q202 229 221 261 Q218 218 179 175 M219 233 L262 177 L279 190 M129 265 L202 313 L185 298 L210 304 M258 267 Q249 295 224 303 Q235 283 258 267','9e876e')
        t.path('M0 312 L31 319 L50 337 Q66 324 98 322 L70 336 Q79 327 118 315 L99 332 L130 341 L170 324 L159 339 Q182 326 199 338 Q206 323 256 302 L242 324 L280 312 L280 352 L0 352','a38d71')
        t.line('M36 6 L36 61 L33 77','71533b',.8)
        if n:
            t.line('M48 10 L48 46 Q48 57 36 60','947655',.9)
            t.line('M50 11 L50 47 Q49 58 37 62','fffae3',1)
        t.line('M245 5 L245 65','967453',.7)
    t=Tile('Rib',140,28,'dfc5aa',1.65)
    t.box(0,0,140,28,t.grad(['bca389','f0dec7','ebd6bb','d6bca0']))
    for x in [0,4,24,28,49,55,78,82,111,115,128]:
        t.line([(x,1),(x-1,14),(x+1,27)],'b99670',1.1)
        t.line([(x+1,1),(x,14),(x+2,27)],'fff0d5',.85)
    for name,base,high,shadow,deep,border in [('Sand','f1e0c8','fff7e2','bda487','8d7356','735441'),('Hide','ad8c52','d3b474','856638','584120','382719')]:
        for typ in ('Pocket','Flap'):
            highflap=typ=='Flap'
            h=44 if highflap else 104
            t=Tile(name+typ,80,h,base,2)
            t.box(0,0,80,h,t.grad([shadow,high,base,base] if highflap else [shadow,base,base,shadow]))
            if not highflap:
                t.path('M0 12 L80 13 L80 38 L44 49 L0 39',shadow)
                t.path('M0 20 L8 18 L5 84 L8 94 L76 94 L77 101 L0 104',shadow)
                t.path('M76 21 L80 18 L80 95 L61 104 L55 101 L73 98',deep)
            t.box(2,2,76,h-4,None,border,1.25)
            t.box(4,4,72,h-8,None,high,1.4)
            t.line([(7,6),(74,6)],high,1.7)
            if highflap:
                t.box(0,h-4,80,4,deep)
                t.line([(0,h-5),(80,h-5)],high,1)
                t.oval(40,h-13,5.1,6.4,deep,border,1.5)
                t.oval(40,h-14,3.3,4,'a18c6e' if name=='Sand' else '524532','3b2418',1)
                t.oval(39,h-15,1.6,1.9,'e7d19b' if name=='Sand' else '99855d')
def pouch(m,name,origin,basis,w,h,d,wt,style='Sand',slant=.0):
    U,V,D=map(A,basis)
    def tr(x,v,z):return A(origin)+U*(x+slant*z)+V*v+D*z
    edge='4b382d' if style=='Sand' else '32201a'
    shadow='c6af94' if style=='Sand' else '866336'
    dark='927a5a' if style=='Sand' else '604524'
    main='eedac1' if style=='Sand' else 'a08148'
    def pad(flap):
        title=style+('Flap' if flap else 'Pocket')
        hh=h*(.37 if flap else 1);dep=d*(.44 if flap else 1)
        width=w*(1.02 if flap else 1)
        v0=d-.62 if flap else 0
        z0=-1 if flap else 0
        if style=='Hide' and flap:hh*=1.32
        poly=[(-.84,0),(.82,0),(.96,.033),(1,.10),(1,.89),(.92,.963),(.78,.99),(0,1),(-.78,.99),(-.94,.966),(-1,.91),(-1,.09),(-.95,.035)]
        rr=[];uvs=[]
        for sc,v in [(.89,0),(1,dep*.24),(1,dep*.76),(.93,dep)]:
            row=[];tex=[]
            for x,z in poly:
                p=(z-.5)*sc+.5
                row.append(tr(x*width*sc/2,v+v0,z0+hh*p+(1-abs(x))*p**3*(4.5 if flap else 0)))
                tex.append(uv(title,(x+1)*40,z*tiles[title].h))
            rr.append(row)
            uvs.append(tex)
        start=m.start()
        ii=m.strip(rr,wt,[edge,shadow,main],cap=(True,False),capcol=dark)
        # cap is textured in the plane of flap
        tri=np.cross(rr[-1][1]-rr[-1][0],rr[-1][2]-rr[-1][0])
        m.face(ii[-1],uvs[-1],np.dot(tri,V)<0)
        m.ink(start,.93 if not flap else .75,edge)
    pad(False);pad(True)
def pants():
    twill()
    m=Chunk('05   Flight  /  twill')
    # each half shares midline from waist through seat
    top=A([(0,0),(0,-.52),(0,-1),(.25,-.98),(.49,-.91),(.70,-.78),(.86,-.59),(.965,-.31),(1,0),(.975,.32),(.884,.61),(.74,.80),(.54,.94),(.27,.986),(0,1),(0,.55)])
    pairs={}
    for s in [-1,1]:
        a=side(s);th='Thigh'+a;calf='Shin'+a
        rows=[];ws=[]
        for i,(w,d,y,h) in enumerate([(44,34,0,290),(52,40,1,303),(59,43,0,317),(66,45,0,343),(69,43,-1,362)]):
            row=[];wt=[]
            for j,(x,v) in enumerate(top):
                ht=h+(1-abs(v))*max(0,1-3*x)*max(0,i-3)*10
                row.append([s*x*w,y+d*v,ht])
                wt.append(mix('Hips',th,[0,0,.08,.33,.52][i]*(.4+.6*x)))
            rows.append(row);ws.append(wt)
        # leg curves and cloth stacks
        leg=[(36,-2,379,36,42),(41,-3,401,36,40),(49,-4,437,36,39),(60,-5,480,37,39),(64,-6,497,36,39),
        (67,-6,511,34,40),(71,-4,526,35,37),(76,0,546,37,41),(79,2,558,36,40),(82,4,578,32,34),(86,6,595,34,39),(88,7,605,37,40),(89,8,615,31,34),(91,8,623,24,28),(92,9,630,20,23)]
        for i,(x,y,h,w,d) in enumerate(leg):
            row=[];wt=[]
            for j in range(16):
                a0=2*pi*j/16
                vx=-sp(cos(a0),.89);vy=-sp(sin(a0),.89)
                dx=(.85*sin(a0*3+.68*i))*(1.6 if i>4 else .7)
                ht=h+vx*(i>3)*2.6*sin(1.28*i)+(i>4)*sin(a0*2+1.2*i)*2
                p=A([s*(x+w*vx+dx),y+d*vy,ht])
                if i==0:p=lerp(rows[-1][j],p,.75);p[2]=ht
                if i==1:p=lerp(rows[-1][j],p,.91);p[2]=ht
                if s<0 and i in [7,8,10,11]:p+=A([-1.2,2,4*sin(i)])
                if i<5 and vx<0:
                    p[0]+=s*max(0,-vx)**2*[4.6,5.5,5.4,3.4,1.7][i]
                row.append(p)
                fac=[.68,.93,1,1][i]-max(0,-vx)**2*[.38,.36,.18,.04][i] if i<4 else 1
                wt.append(mix('Hips',th,fac) if i<4 else mix(th,calf,min(1,max(0,(ht-475)/68))))
            rows.append(row);ws.append(wt)
        vs=[0,16,31,53,68,87,108,144,186,204,220,234,254,268,288,303,313,323,335,352]
        col=wrap('Twill'+str(int(s==1)),16,vs)
        start=m.start()
        ii=m.strip(rows,ws,col,cap=False)
        # drop covered centre walls
        ii0=start[1]
        for j in range(4*16-1,-1,-1):
            if j%16 in (0,1,14,15):del m.f[ii0+j],m.uv[ii0+j]
        # weld both halves of rise before adding contour
        seam=[ii[k][j] for k in range(4) for j in (2,14)]+[ii[4][j] for j in (14,15,0,1,2)]
        for j in seam:
            k=tuple(np.round(m.v[j],4))
            m.w[j]=mix('Hips','Thigh.L',0)
            if k not in pairs:pairs[k]=j
        m.ink(start,.89,'38271e')
        if s==1:
            remap={v:pairs[tuple(np.round(m.v[v],4))] for v in seam}
            for f in m.f:
                for i,v in enumerate(f):f[i]=remap.get(v,v)
        m.loft([(s*x,y,h,w,d) for x,y,h,w,d in [(91,8,621,19,22),(92,9,625,20,24),(93,9,639,19,23),(93,9,643,18,21)]],calf,wrap('Rib',14,[0,4,23,28]),n=14,ex=.83,ink=.73,inkcol='4d3726',capcol='a78c68')
        m.loft([(s*93,10,639,16,19),(s*95,11,662,16,18)],calf,'865237',n=12)
        # raised gusset pocket follows outside plane of thigh
        v=unit([s*.84,-.50,-.17])
        u=unit([s*.50,.84,0]);d0=unit([s*.217,-.032,1])
        pouch(m,'Cargo',(s*68,-12,393),(u,v,d0),51,83,11.7,th)

