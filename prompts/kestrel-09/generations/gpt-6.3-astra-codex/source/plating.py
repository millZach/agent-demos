from refine import *
def rolled(q,k,dep,lift):
    a,b,c,d=q
    n=(c-a).cross(d-b).normalized();num=8;s=num+1;sz=s*s
    vs=[];fs=[];ss=[]
    for z in (lift,lift-dep):
        for i in range(s):
            for j in range(s):vs.append(uv(*q,j/num,i/num)+z*n)
    for i in range(num):
        for j in range(num):
            m=i*s+j;f=(m,m+1,m+s+1,m+s)
            fs.extend([f,tuple(e+sz for e in reversed(f))]);ss.extend([True,False])
        for p,r in [(i,i+1),(i*s+num,(i+1)*s+num),(sz-1-i,sz-2-i),((num-i)*s,(num-i-1)*s)]:
            fs.append((p,p+sz,r+sz,r));ss.append(False)
    batch(vs,fs,k,.019,ss)
    return n
def armour_access(q,n,lift,palette,i,j,flank):
    a,b,c,d=q
    # Hairline relief strips along long edges, plus local inspection panels.
    if flank:
        for u in (.126,.841):
            pa=uv(*q,u,.038)+n*(lift+.015)
            pb=uv(*q,u,.962)+n*(lift+.015)
            for v in range(8):
                t=v/7;p=pa.lerp(pb,t)
                cyl(p-n*.018,p+n*.014,.034,'gun',n=10)
                cyl(p,p+n*.028,.022,'titan',n=6)
            if j%2==0 and u>.5:beam(pa,pb,.032,.029,'titan',.004)
        p=uv(*q,.568 if j else .29,.764 if j else .23)+n*(lift+.026)
        with space(p,axes(d-a,n)):
            panel((0,0,0),1.747,1.228,.14,.168,'gun',.019,'Z')
            panel((0,0,.048),1.621,1.122,.137,.136,palette,.019,'Z')
            panel((0,0,.111),1.223,.662,.054,.07,'titan',.006,'Z')
            for z in (-.406,.41):
                for x in (-.67,.67):bolt((x,z,.124),.036,'Z','gun',True)
            for x in (-.469,.483):
                panel((x,0,.163),.157,.407,.098,.053,'ink',.016,'Z')
                box((x,.057,.207),(.095,.174,.046),'metal',.007)
            label((0,.087,.144),'U T   /   0 4' if j else 'H Q   /   6',.108,'black',(-pi/2,0,0))
            for f in range(9):
                box((-.274+.065*f,-.129,.151),(.036,.14,.026),'ink',.004)
            for i in range(4):box((.909+.116*i,.031,.025),(.067,.328,.023),'gun',.002)
        if j==1:
            p=uv(*q,.58,.119)+n*(lift+.043)
            qd=uv(*q,.66,.119)+n*(lift+.043)
            with space(p,axes(d-a,n)):
                panel((.6,0,.0),1.473,1.826,.163,.128,'trim',.023,'Z')
                for h in (-.68,.68):
                    for dx in (.089,1.134):bolt((dx,h,.086),.056,'Z','titan',True)
            for idx in range(4):
                p=uv(*q,.511+.032*idx,.119)+n*(lift+.131)
                v=(d-a).normalized()
                cyl(p-v*.401,p+v*1.382,.078,'gun',.016)
                for r in (-.248,.627,1.172):cyl(p+v*r,p+v*(r+.147),.103,'titan',.015)
    else:
        p=uv(*q,.337,.513)+n*(lift+.043)
        with space(p,axes(d-a,n)):
            panel((0,0,.0),2.079,.563,.121,.077,'gun',.027,'Z')
            panel((0,0,.087),1.951,.461,.11,.066,palette,.019,'Z')
            for v in (-.844,.844):bolt((v,0,.144),.058,'Z','chrome',True)
            for h in range(4):box((-.281+.154*h,.02,.143),(.101,.157,.045),'gun',.006)
def lower_runs():
    # Throat of the lower wall. Recessed duct bundles descend into a braced return.
    for x,y,z in [(-10.276,-23.048,-6.32),(-32.63,-24.11,-5.911)]:
        with space((x,y,z)):
            slab((0,0,0),[(-1.718,-.883),(.204,-1.026),(1.631,-.624),(1.812,.479),(.088,1.203),(-1.386,1.024)],3.258,'navy',.074)
            panel((.163,-1.641,-.136),2.372,1.138,.216,.133,'trim',.027)
            for s in (-1,1):
                box((s*.716,-1.887,-.084),(.412,.546,.949),'gun',.057)
                for z in (-.311,.184):bolt((s*.716,-2.17,z),.079,'Y','metal',True)
            for j in range(4):
                connector((-.34,-1.821,-.451+j*.219),(.274,-1.821,-.451+j*.219),.091)
    for j in range(4):
        t=-6.43+.329*j-.273
        connector((-12.698,-25.619,t-.046),(-12.204,-25.125,t-.123),.136,'metal')
    # Spaced covers leave views of the cable trays between them
    for x,y,z,l in [(-41.3,-27.85,-3.899,6.412),(-87,-42.91,-3.43,8.654),(-64.08,-40.823,-3.017,6.157),(19.7,-23.292,-5.378,9.677)]:
        with space((x,y,z)):
            slab((0,.363,0),[(-.48*l,-.904),(.26*l,-.901),(.45*l,-.027),(.42*l,.768),(-.38*l,.806),(-.48*l,.371)],1.612,'slate',.108)
            panel((-.024*l,-.462,.073),.71*l,1.106,.193,.172,'gun',.029)
            panel((-.031*l,-.563,.072),.64*l,.867,.176,.119,'black',.033)
            for j in range(8):
                u=-.298*l+j*l*.078
                box((u,-.679,.061),(.062*l,.186,.586),'titan' if j%5==0 else 'trim',.026,(.52,.0,0))
                box((u,-.747,.156),(.047*l,.041,.069),'light' if j in (2,3,6) else 'ink',.009)
    for i in (-1,1):
        with space((-21+i*6.851,-26.83,3.061)):
            panel((0,-.051,0),.872,.879,.787,.216,'gun',.079)
            for j in range(2):
                panel((0,-.462,.166-j*.293),.599,.172,.068,.056,'light',.011)
            light((0,-.476,.132),(0,-1,-.573),119,.331,(1,.564,.246),width=.112)
    # Two warm practical strips wash the landing threshold.
    for x in (-23.68,-18.32):
        light((x,-26.836,2.995),(-21,-24.591,-3.654),352,2.919,(1,.56,.282),width=.163).visible_glossy=False

def seam_wash(q,n,depth,k,idx,w,h):
    # Riveted lap joints and the narrow changes of paint along each fastening.
    # Keep scratches within a hand's breadth of the joins.
    rng=random.Random(840+idx*77+int(q[0].x*511))
    for e in [0.,1.]:
        def point(u,v):return uv(*q,u,v)+n*(depth+.018)
        pos=e*.983+.008
        a=point(.046,pos);b=point(.94,pos)
        for j in range(15):
            p=point(.079+.06*j,pos)
            cyl(p-n*.026,p+n*.012,.027,'titan',n=7,s=False)
        if idx%2==0 and not e:
            for u in (.162,.726):
                with space(point(u,pos),axes(q[3]-q[0],n)):
                    box((.056,0,-.034),(.328,.452,.149),'titan',.019)
                    box((.097,0,.041),(.201,.271,.036),'gun',.008)
                    for v in (-.067,.067):bolt((.094,v,.069),.039,'Z','metal',True)
        for j in range(6):
            u=.068+rng.random()*.811
            for m in range(rng.randint(3,9)):
                f=u+rng.uniform(-.017,.017)
                l1=rng.uniform(.004,.031);l2=rng.uniform(.007,.132)
                du=rng.uniform(.009,.067)/h
                u2=min(.996,f+du)
                groove=[point(f,abs(e-l1)),point(u2,abs(e-l1)),point(u2,abs(e-l2)),point(f,abs(e-l2))]
                if (e==1)==(l1<l2):groove.reverse()
                batch(groove,[(0,1,2,3)],rng.choice(('gun','slate','bone') if k in ('white','bone','patina') else ('trim','titan','gun')))
def dorsal():
    # Multiple layers of access hardware along the visible deck step.
    for s in (-1,1):
        with space(scale=(1,s,1)):
            for x,y,z,l,rot in [(-38,-11.221,18.034,12.214,-.02),(-17.182,-11.822,17.67,11.94,.059),(7.44,-10.55,16.063,12.147,.126),(25.427,-9.28,13.989,12.814,.143),(53.19,-6.44,9.048,8.214,.263)]:
                with space((x,y,z),(0,rot,-.018)):
                    for j in range(3):
                        yy=.284*j
                        pipe([(-.49*l,yy,-1.692),(-.49*l,yy,.174),(.361*l,yy,.173),(.416*l,yy,-.069),(.46*l,yy,-.069),(.46*l,yy,-1.78)],.093,['metal','gun','brass'][j],.198)
                        for u in (-.442,-.246,.081,.234):
                            connector((l*u,yy,.174),(l*u+.284,yy,.174),.108,'gun')
                    for i in range(3):
                        x=l*(-.366+.305*i)
                        panel((x,.281,-.066),.86,1.337,.852,.116,'trim',.058,'Z')
                        panel((x,.281,.366),.621,1.134,.177,.096,'navy',.034,'Z')
                        for y in (-.108,.683):bolt((x,y,.462),.096,'Z','titan',True)
                    panel((.077,1.802,.127),l*.383,1.322,.592,.174,'gun',.03,'Z')
                    for i in range(9):
                        box((l*(-.164+i*.044),1.806,.427),(.22,1.038,.122),'titan',.021,(0,.28,0))
            # Stepped fillets fold in at the ends of the drive cowls
            for x,z,rot in [(-94,13.311,-.057),(-83,13.904,-.057),(-71,14.091,-.017),(-59,13.927,.015)]:
                with space((x,-33.121,z),(0,rot,.019)):
                    slab((0,0,.01),[(-4.623,-1.95),(2.651,-1.951),(4.11,-.962),(4.36,1.883),(-4.428,1.88)],.634,'blue',.053,'Z')
                    for y in (-1.747,1.571):
                        box((-.356,y,.31),(7.788,.067,.121),'gun',.016)
                        for i in range(9):bolt((-3.931+.829*i,y+.109,.351),.061,'Z','metal',True)
                    if x<-80:
                        panel((-.694,.011,.319),3.722,1.238,.187,.143,'metal',.028,'Z')
                        for j in range(6):box((-1.9+.484*j,.012,.426),(.131,.979,.077),'gun',.012)
            for x in (-46.67,-43.219,-40.044):
                beam((x,-26.87,2.71),(x+.961,-21.9,8.93),.923,.773,'trim',.091)
                pipe([(x+.47,-27.11,2.363),(x+.665,-28.684,2.023),(x+.665,-28.932,5.465),(x+.664,-21.197,8.763)],.183,'gun',.44,12)
