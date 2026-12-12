from interior import *
from refine import *
def cloth(rows,k,depth=.89,folds=.05,side=0,pieces=()):
    # Build close-spaced, continuous contours. Sagging diagonal folds fan out
    # from opposing seams, pinched where the cloth is caught in a strap.
    shape=[];count=60;start=rows[0][0];end=rows[-1][0]
    ring=[]
    for i,(a,b) in enumerate(zip(rows,rows[1:])):
        m=max(2,ceil((b[0]-a[0])/.009))
        ring.extend(tuple(u+(v-u)*j/m for u,v in zip(a,b)) for j in range(m))
    for z,r,x,y in ring+[rows[-1]]:
        u=(z-start)/(end-start)
        out=[]
        for j in range(count):
            a=j*tau/count
            phase=.48*side
            crease=sin(6*a+.63*sin(18*z))+.52*cos(11*a-10*z+phase)+.31*sin(17*a+8*z)
            v=z+.026*sin(a*2+z*13)+.019*cos(3*a-7*z)+.009*sin(5*a-6*z)+.012*sin(phase+3*a+15*z)+.008*side
            roll=.5+.5*cos(106*v+.82*cos(60*z+a)+1.73*sin(4*a))
            crush=.5+.5*cos(32*z+3*a+.39*sin(9*a))
            hem=(.35+.65*crush)*roll**3
            delta=folds*(crease*.837+1.64*hem-.556*roll+.41*cos(8*a+22*z))
            delta-=.067*max(0,sin(52*v+4*a))**7*(.4+.6*crush)
            # Compress folds where the kneecaps bear on the fabric.
            under=max(0,min(1,(.129-abs(z-.482))/.048)) if k=='weave' else 0
            factor=1.73 if k in ('weave','quilt') and r>.063 else 1
            f=r*(1+delta*factor*(1-.435*under))
            if k=='quilt' and start>.7:
                # tuck the gathered sleeve into the lower and upper pressure rings
                d=min(1,max(0,(z-.798)/.034),max(0,(1.136-z)/.037))
                f=f*d+(1-d)*(.058 if z<.924 else .077)
                mid=min(1,max(0,min(z-.88,1.015-z)/.02))
                f=(1-mid)*f+mid*min(f,.079)
            out.append(V((x+cos(a)*f,y+sin(a)*f*depth,z+.0056*sin(3*a+z*8)+.003*cos(a*7+z*4))))
        shape.append(out)
    loft(shape,k,s=True)
    for patch in pieces: inset(shape,ring+[rows[-1]],depth,side,*patch)
    for idx in (33,55):
        path=[]
        for section,(_,_,x,y) in zip(shape,ring+[rows[-1]]):
            pt=section[idx];n=V((pt.x-x,pt.y-y,0)).normalized()
            path.append(pt+n*.0014)
        pipe(path,.0023,'web' if k=='quilt' else 'leather',n=5)
        for j in range(0,len(path)-1,2):
            cyl(path[j],path[j+1],.00091,'quilt' if k!='quilt' else 'web',n=5)
def hand(p,angle=0):
    with space(p,(-.06,.09,angle)):
        cloth([(-.054,.04,0,-.006),(-.039,.055,0,-.004),(.019,.054,-.003,0),(.049,.046,.004,.004),(.064,.048,0,0)],'quilt',.651,.056)
        panel((0,-.03,.005),.089,.061,.015,.018,'web',.003,'Y',3)
        for i in range(4):
            x=(1.5-i)*.024
            length=(.079,.101,.106,.093)[i]
            bend=.019+i*.009
            pts=[V((x,-.002,-.032)),V((x*1.054,-.017,-.048)),V((x*1.122,-.012,-.049-.456*length)),V((x*1.096,bend*.28,-.044-.8*length)),V((x*.945,bend,-.043-length))]
            pipe(pts,.0118,'quilt',.011,12)
            orb(pts[1],(.0128,.0145,.015),'web',12)
            orb(pts[-1],(.0124,.0136,.0143),'gasket',12)
            for j in (2,3):
                d=(pts[j+1]-pts[j-1]).normalized()
                cyl(pts[j]-d*.0034,pts[j]+d*.0034,.0127,'leather',n=12)
            box((x,-.041,.004),(.014,.014,.042),'leather',.003)
        pipe([(-.034,-.003,.011),(-.059,-.012,-.018),(-.067,-.006,-.053),(-.066,.015,-.081)],.015,'quilt',.017)
        orb((-.066,.015,-.081),(.014,.014,.016),'gasket',12)
        for z,r,k in [(.046,.055,'fabric'),(.06,.061,'gasket'),(.078,.057,'metal')]:
            cyl((0,0,z),(0,0,z+.018),r,k,.003,18)
def weave_strap(pts,w,material='web'):
    # Rectangular cross-section webbing with a continuous bound edge.
    points=list(map(V,pts));rows=[];dim=.004
    for i,p in enumerate(points):
        v=(points[min(i+1,len(points)-1)]-points[max(i-1,0)]).normalized()
        cross=v.cross(V((0,-1,0))).normalized()
        rows.append([p+cross*w*u+V((0,t*dim,0)) for u,t in [(-.5,-1),(.5,-1),(.5,1),(-.5,1)]])
    loft(rows,material,.001)
    for j in (0,1):pipe([row[j] for row in rows],.0014,'quilt',n=5)
def kitbag():
    # Shoulder straps, webbing waist harness, cartridge holders and hoses.
    for s in (-1,1):
        with space(scale=(s,1,1)):
            weave_strap([(.112,-.077,1.426),(.153,-.123,1.382),(.177,-.134,1.325),(.203,-.129,1.234),(.192,-.138,1.174),(.164,-.154,1.127),(.114,-.168,1.061),(.096,-.187,.985)],.047,'web')
            for z,x,y,angle in [(1.34,.166,-.144,-.237),(1.096,.14,-.171,.596),(.98,.111,-.19,.09)]:
                with space((x,y,z),(0,angle,0)):
                    rim((0,0,0),.063,.051,.016,.011,.008,'chrome',.0017,'Y',3)
                    box((0,-.008,0),(.049,.013,.009),'metal',.001)
            for j in range(6):
                a=-1.36+j*.226
                with space((.201*cos(a),.201*sin(a),.973),(0,0,a+pi/2)):
                    box((0,0,0),(.036,.02,.075),'weave' if j%2 else 'web',.003)
                    box((0,-.012,.019),(.029,.006,.009),'chrome',.001)
                    bolt((0,-.012,-.019),.005,'Y','metal')
            pipe([(.131,-.097,1.419),(.224,-.081,1.359),(.249,-.083,1.289),(.239,-.097,1.137),(.182,-.143,1.091),(.16,-.144,.992)],.009,'gasket',.044)
            for j in range(4):
                t=j*.03
                cyl((.246-t*.08,-.091-t*.044,1.174+t),(.246-t*.08,-.091-t*.044,1.182+t),.011,'web',n=10)
            # Side hinge with knurled axial boss
            cyl((.19,-.039,1.61),(.218,-.039,1.61),.055,'titan',.003,32)
            cyl((.218,-.039,1.61),(.222,-.039,1.61),.045,'leather',.002,32)
            for j in range(8):
                a=j*tau/8
                bolt((.221,-.039+.036*cos(a),1.61+.036*sin(a)),.0041,'X','metal')
            connector((.117,-.115,1.415),(.138,-.139,1.415),.02)
            with space((.198,-.045,1.585),(0,0,pi/2)):
                grab((0,0,0),.087,.005,'trim')
            for j in range(6):
                a=-1.465+j*.219
                with space((.189*cos(a),.189*sin(a),1.427),(0,0,a+pi*.5)):
                    box((0,0,0),(.024,.012,.023),'gun',.002)
                    bolt((0,-.009,.001),.004,'Y','metal',True)
    # Centre placket, ballast buckle and safety pull
    for j in range(16):
        z=1.01+.0124*j
        box((-.004*(-1)**j,-.149,z),(.017,.013,.009),'titan',.001)
    pipe([(.014,-.17,1.221),(.036,-.177,1.172),(.047,-.152,1.086),(.038,-.159,1.023)],.006,'leather',.015)
    panel((0,-.222,.973),.084,.055,.017,.009,'gun',.002)
    box((0,-.233,.974),(.057,.012,.021),'chrome',.002)
    for x in (-.097,.097):
        for z in (1.221,1.354):
            bolt((x,-.21,z),.008,'Y','chrome',True)
    box((0,-.212,1.295),(.192,.018,.004),'gun')
    label((0,-.216,1.237),'P R E S S      /      O2    0 4',.012,'gun')
    # stitched ribbed brows at common helmet seal
    for j in (-1,1):
        pts=[]
        for i in range(21):
            t=.245+(pi-.49)*i/20
            pts.append((.179*cos(t),-.139-.013*abs(sin(t)),1.611+.153*j*sin(t)))
        pipe(pts,.0051,'metal',n=9)
        for pt in pts[1:-1:4]:bolt(pt,.0042,'Y','metal')
def boot():
    for z,w,h,k in ((.036,.195,.322,'rubber'),(.059,.199,.332,'gasket'),(.066,.191,.323,'leather')):
        panel((0,-.043,z),w,h,.014,.052,k,.002,'Z',5)
    for i in range(9):
        y=-.174+i*.03
        box((0,y,.018),(.18,.014,.022),'gasket',.003)
    for i in range(5):
        z=.124+.019*i;y=-.143+.018*i
        pipe([(-.083,y+.061,z-.025),(-.057,y,z),(.053,y,z+.012),(.077,y+.072,z+.015)],.0044,'web',.019,n=6)
        for x in (.057,-.057):bolt((x,y-.001,z+.004),.0066,'Y','metal')
    # Scuffed leather upper and turned binding above the sole
    for j in range(2):
        arc=[(.089*sin(u),-.112-.081*cos(u),.095+.018*j+.011*cos(2*u)) for u in [i*pi/36 for i in range(-18,19)]]
        pipe(arc,.0025,'web' if j==0 else 'leather',n=6)
    for j in range(4):
        z=.134+.019*j;y=-.149+.018*j
        pipe([(-.062,y,z),(-.004,y-.018,z+.004),(.064,y+.017,z+.027)],.0034,'leather',.01,n=7)
    for v in (-1,1):
        pipe([(.088*v,-.06,.09),(.081*v,-.031,.154),(.072*v,.005,.221)],.008,'web',.012,n=7)
def tether():
    for j in range(4):
        wr=.111+j*.003
        pts=[]
        for i in range(69):
            t=tau*i/68
            pts.append(V((.653+wr*cos(t)+.009*sin(t*3+j*.51),.091-.029*j+.017*sin(2*t+j),-.55+.245*sin(t)+.019*cos(2*t+.97*j))))
        pipe(pts,.0141,'weave',n=10)
        # braided tracer
        tracer=[]
        for i in range(281):
            t=i*68/280
            p=pts[int(t)].lerp(pts[min(int(t)+1,68)],t-int(t))
            a=i*tau/8
            tracer.append(p+V((.013*cos(a)*cos(i*tau/280),.013*sin(a),.013*cos(a)*sin(i*tau/280))))
        pipe(tracer,.00235,'brass',n=5)
    for x in (.549,.769):
        panel((x,-.035,-.534),.079,.064,.134,.012,'web',.004)
        rim((x,-.108,-.534),.066,.042,.012,.009,.006,'metal',.001)
        bolt((x,-.115,-.535),.009,'Y','metal',True)
        box((x,.224,-.534),(.041,.548,.05),'trim',.005)
    pipe([(.756,-.033,-.529),(.765,-.063,-.661),(.709,-.116,-.787),(.614,-.07,-.786)],.011,'gasket',.058)
    connector((.725,-.091,-.772),(.675,-.084,-.79),.017)
    for j in range(2):
        with space((.645,-.073,.007+j*.324),(0,.091-.17*j,-.135),(1.12,1.15,1.096)):
            hand((0,0,0))
            box((0,.264,.078),(.102,.518,.054),'trim',.003)
            box((0,-.064,.071),(.136,.034,.04),'leather',.005)
            rim((.036,-.081,.068),.05,.041,.022,.006,.006,'metal',.001)
            bolt((-.046,-.083,.074),.009,'Y','chrome')
    case((.653,.078,.649),.323,.203,.242,'ivory')
    box((.653,.404,.648),(.145,.447,.111),'gun',.006)
    light((.723,-.413,.539),(.616,.141,.044),2.4,.119,(1,.731,.518),width=.529)
def inset(shape,rings,depth,side,z0,z1,mid,span,material,thick,edge='web',skew=0):
    # Cut each fabric reinforcement from its underlying sleeve or leg, following
    # the actual contoured garment on the bias. Turn both ends under a bound edge.
    import bisect
    heights=[r[0] for r in rings]
    n=len(shape[0])
    def point(u,v):
        # u from -1 to 1, v from 0 to 1, ring zero points along +x
        zone=1-max(0,1-abs(u))**.5
        cut=zone*(.021+.043*abs(2*v-1))*(1-2*v)
        z=z0+(z1-z0)*(v+cut)+skew*u+.002*side*cos(5*u+v*3)
        i=max(0,min(len(rings)-2,bisect.bisect_right(heights,z)-1))
        t=max(0,min(1,(z-heights[i])/(heights[i+1]-heights[i])))
        w=1-.14*abs(2*v-1)**5+.024*sin(v*8+side)
        a=mid+span*w*u+.047*cos(v*3.5+side)
        j=(.75+a/tau)*n
        ia=floor(j);q=j-ia
        def pt(index):return shape[index][ia%n].lerp(shape[index][(ia+1)%n],q)
        base=pt(i).lerp(pt(i+1),t)
        normal=V((sin(a),-cos(a)/depth,0)).normalized()
        zone=max(0,(1-u*u)*4*v*(1-v))**.46
        return base+normal*(.0047+thick*zone*(.91+.131*sin(12*v+side+2.39*u))+.0009*sin(23*v+u*9))
    m=max(8,ceil((z1-z0)/.006));ncols=max(12,ceil(32*span))
    surf=[[point(2*i/ncols-1,j/m) for i in range(ncols+1)] for j in range(m+1)]
    loft(surf,material,s=True,closed=False,caps=False)
    for path in [surf[0],surf[-1],[row[0] for row in surf],[row[-1] for row in surf]]:
        pipe(path,.00395,edge,n=6)
        for j in range(0,len(path)-1,2):
            a,b=path[j:j+2]
            cyl(a,b,.00427,'web' if edge!='web' else 'quilt',n=6)
    if z0<.5 and z1>.51:
        for v in (.123,.874):
            pipe([point(t/12,v) for t in range(-11,12)],.00196,'leather',n=5)
        for u in (-.849,.849):
            pipe([point(u,t/25) for t in range(3,23)],.00209,'leather',n=5)
        for j in range(4):
            v=.365+j*.082
            pipe([point(t/9,v) for t in range(-6,7)],.00291,'web',n=5)
    # Recessed welt across the upper part of the pouch
    if thick>.012:
        for v,rad,mat in ((.716,.0047,'gasket'),(.743,.0052,edge)):
            pipe([point(t/12,v) for t in range(-11,12)],rad,mat,n=7)
        for sign in (-1,1):
            at=point(.629*sign,.834)
            orb(at,(.007,.006,.007),'titan',10)
