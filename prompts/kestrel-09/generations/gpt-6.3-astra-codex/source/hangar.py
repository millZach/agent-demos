from dock_detail import *
from finishing import tender_trim,tender_glass,deck_hardware
from refine import *
def shuttle(name,full=True):
    carrier=empty(name)
    with node(carrier):
        body=empty(name+' | sprung cabin')
        with node(body):
            tender_body()
            # aircraft sections from radome to rear apron
            sections=[(-3.89,.61,.96,1.14,.76),(-3.06,1.22,1.76,1.43,.58),(-2.11,1.47,2.62,1.62,.58),(-1.18,1.6,2.8,1.94,.58),(.42,1.63,2.84,1.93,.58),(2.22,1.52,2.77,1.84,.68),(3.26,1.37,2.43,1.72,.89)]
            loops=[]
            for y,w,h,m,z in sections:
                l=[(w*.568,y,h),(w*.84,y,h-.15),(w,y,min(h-.19,m)),(w*.96,y,z+.38),(w*.74,y,z)]
                if y< -3.8:l=[(.464,y,1.145),(.55,y,1.126),(.61,y,1.032),(.581,y,.88),(.512,y,.75)]
                loops.append([V(p) for p in l+[(-x,y,t) for x,y,t in l[::-1]]])
            for i,(a,b) in enumerate(zip(loops,loops[1:])):
                for j in range(10):
                    d=(j+1)%10
                    q=[a[j],a[d],b[d],b[j]]
                    glass=i==1 and j in (9,0,1,7,8) or i==2 and j in (1,7)
                    if glass:
                        skin(q,'canopy',.012)
                        tender_glass(q)
                        for u,v in zip(q,q[1:]+q[:1]):
                            cyl(u,v,.042,'trim',.003,n=8)
                        continue
                    skin(q,'gun',.088,.006)
                    count=2 if i>=3 or (j==9 and i==0) else 1
                    for ix in range(count):
                        qq=patch(q,.009,.991,(ix+.006)/count,(ix+.994)/count)
                        n=skin(qq,'ivory' if j not in (3,4,5) else 'bone',.068,.009,.036)
                        tender_trim(qq,n,j,i)
                        if full and (qq[1]-qq[0]).length>.31:
                            for u in (.09,.91):
                                for v in (.073,.927):
                                    P=uv(*qq,u,v)+n*.043
                                    cyl(P-n*.014,P+n*.005,.014,'gun',n=7)
            loft([loops[0],[(u.x,-3.918,u.z) for u in loops[0]]],'bone',.006)
            loft([loops[-1],[(u.x,3.34,u.z) for u in loops[-1]]],'gun',.014)
            if full:
                box((0,-.38,1.87),(2.84,.14,1.68),'gun',.06)
                box((0,-1.4,1.42),(2.71,2.46,.14),'ink',.03)
                box((0,-2.78,1.674),(1.59,.331,.21),'trim',.041)
                for i in range(3):
                    box((-.48+i*.48,-2.82,1.792),(.37,.22,.041),'ink',.016)
                for j in (-1,1):
                    with space((j*.395,-1.24,0)):
                        panel((0,0,1.966),.51,.67,.19,.082,'ink',.039)
                        panel((0,-.084,1.978),.426,.55,.16,.068,'leather',.035)
                        panel((0,0,2.342),.361,.247,.202,.057,'fabric',.047)
                        for i in (-1,1):
                            box((i*.14,-.18,2.03),(.05,.026,.406),'web',.009)
                box((0,-1.48,2.72),(.69,.121,.058),'reading',.02)
                light((0,-2.19,2.466),(0,-1.24,1.6),8,.63,warm,width=.16)
            panel((0,.69,2.864),1.45,3.61,.244,.24,'ivory',.042,'Z')
            panel((0,1.28,3.036),1.05,1.73,.169,.11,'trim',.03,'Z')
            panel((0,1.28,3.114),.875,1.53,.075,.091,'bone',.014,'Z')
            panel((0,-1.53,2.827),.861,.504,.155,.098,'bone',.022,'Z')
            grill((0,-1.781,2.832),.46,.074,count=3)
            for s in (-1,1):
                with space(scale=(s,1,1)):
                    with space((.826,-3.515,1.016),(0,-.07,.635)):
                        panel((0,0,0),.463,.172,.19,.035,'gun',.014)
                        panel((0,-.097,0),.349,.092,.035,.014,'light',.006)
                    panel((1.58,1.48,1.843),.951,1.197,.26,.165,'trim',.022,'X')
                    panel((1.721,1.48,1.855),.784,.98,.048,.116,'bone',.007,'X')
                    with space((1.617,-.51,1.537),(0,0,pi/2)):
                        plate((0,0,0),.43,.216,'trim')
                        with space(scale=(s,1,1)):label((0,-.021,0),'UT   /   04',.069,'frost')
                    box((1.578,1.268,2.03),(.69,2.776,.817),'gun',.08)
                    panel((1.911,1.775,2.045),1.011,1.382,3.412,.197,'trim',.059)
                    for y in (.175,.787,2.03,3.34):
                        rim((1.911,y,2.045),1.092,1.452,.182,.235,.084,'metal' if y==.787 else 'gun',.024)
                    panel((1.911,.064,2.045),.86,1.188,.13,.167,'black',.021)
                    for j in range(12):
                        box((1.911,-.024,1.58+.084*j),(.653,.09,.03),'gun',.005,(.28,0,0))
                    panel((1.911,1.7,2.759),.868,2.816,.183,.137,'bone',.026,'Z')
                    panel((1.911,1.7,2.853),.589,1.753,.108,.104,'gun',.019,'Z')
                    panel((1.911,3.56,2.045),.864,1.181,.119,.184,'ink',.021)
                    for z in (1.76,2.04,2.32):
                        box((1.911,3.625,z),(.69,.042,.175),'run' if z!=2.04 else 'trim',.024)
                    if full:
                        for j in range(7):
                            bolt((2.449,.23+j*.5,1.82),.028,'X','metal')
                            bolt((2.449,.23+j*.5,2.38),.028,'X','metal')
                        for y in (-2.28,2.04):
                            panel((.995,y,.647),.464,.48,.209,.07,'trim',.027,'Z')
                            beam((.92,y,.716),(1.128,y,.322),.137,.174,'metal',.012)
                            cyl((1.091,y,.326),(1.091,y,.644),.107,'trim',.009)
                            bolt((1.22,y,.467),.069,'X','bright',True)
        if full:
            for s in (-1,1):
                for y in (-2.28,2.04):
                    with space((1.09*s,y,0)):
                        tender_pad()
                        panel((0,0,.161),.486,.551,.131,.072,'ink',.017,'Z')
                        panel((0,0,.227),.393,.417,.044,.046,'titan',.008,'Z')
                        cyl((0,0,.23),(0,0,.528),.074,'chrome',.005)
                        for j in (-1,1):
                            panel((.118*j,0,.286),.23,.19,.061,.052,'gun',.007,'X')
                            cyl((.17*j,0,.285),(.09*j,0,.285),.052,'titan',.005)
    return carrier,body
def hangcam(cam):
    pose(cam,(5.51,-13.31,2.61),(-1.16,0,1.955),42,0,focus=13.25,stop=5.4)
def hangar():
    group('03   DOCK')
    import foundry
    foundry.nonskid()
    mat('reading','FAC784',.15,.42,.73)
    foot,sprung=shuttle('Tender 04')
    box((-2.392,-2.126,7.973),(2.894,.462,.685),'trim',.046)
    lamp((-2.414,-2.092,7.548),2.371,.213,66)
    box((-5.506,3.71,2.798),(1.369,.471,.273),'gun',.044)
    lamp((-5.507,3.718,2.631),.236,.818,34.1)
    for z in (1.076,1.258):
        light((-5.404,3.891,z),(-6.56,3.77,.929),13.1,.64,(1,.623,.326),width=.161)
    foot.scale.z=1.116
    deck_detail()
    deck_hardware()
    berthing()
    # cast and machined surfaces
    box((0,-2,-.24),(15.5,29,.38),'gun')
    for j in range(14):
        for i in range(-4,5):
            with space((i*1.702,9.34-j*2,0)):
                panel((0,0,-.04),1.696,1.995,.08,.073,'landing',.008,'Z')
                fasteners(1.55,1.87,.003,.013,'Z')
                for u in (-.61,.61):
                    box((u,-.74,.001),(.102,.19,.009),'gun',.009)
                    box((u,-.74,.009),(.029,.123,.012),'titan')
    for y in (-2.28,2.04):
        for x in (-1.09,1.09):
            panel((x,y,.039),.893,.919,.078,.138,'trim',.009,'Z')
            panel((x,y,.084478),.71,.737,.0442,.077,'titan',.006,'Z')
            for a in (-1,1):
                box((x+.321*a,y,.129),(.097,.62,.104),'brass',.018)
                for i in (-.224,.224):bolt((x+.321*a,y+i,.186),.026,'Z','ink')
    panel((0,0,.019),3.182,8.41,.038,.32,'tread',.006,'Z')
    for y in (-7.13,-8.387):
        panel((2.14,y,.044),3.831,1.234,.049,.047,'stepplate',.006,'Z')
        for x in (.17,4.119):
            box((x,y,.047),(.103,1.225,.06),'metal',.009)
            bolt((x,y-.42,.082),.021,'Z','gun',True)
    for s in (-1,1):
        with space(scale=(s,1,1)):
            for x,k,w in [(2.03,'gun',.677),(1.611,'titan',.133),(2.47,'titan',.262),(3.99,'gold',.065)]:
                box((x,1.978,.024 if x<3 else -.009),(w,12.92,.056 if x<3 else .026),k,.006)
            for j in range(9):
                y=-4+j*1.465
                panel((2.032,y,.044),.561,1.371,.047,.06,'ink',.007,'Z')
                box((2.201,y,.092),(.091,1.31,.12),'metal',.009)
                box((2.059,y,.094),(.097,.297,.096),'trim',.009)
                panel((3.14,y,.011),.272,.17,.031,.026,'trim',.005,'Z')
                pipe([(3.07,y,.026),(3.07,y,.073),(3.21,y,.073),(3.21,y,.026)],.014,'metal',.045)
            box((1.93,-4.719,.011),(.108,.74,.021),'ivory')
            box((1.73,-5.04,.011),(.508,.109,.021),'ivory')
            box((7.1,-2,4.22),(.21,27,8.62),'gun')
            for i in range(8):
                y=8-i*3
                for z in (1.4,4.21,7.023):
                    panel((6.96,y,z),2.83,2.747,.124,.123,'trim',.026,'X')
                    for j in range(4):box((6.834,y-.98+j*.58,z+.936),(.116,.343,.105),'metal',.012)
                for x,z,r in [(5.42,7.71,.249),(5.,7.66,.09),(6.52,4.8,.13)]:conduit((x,y-1.5,z),(x,y+1.5,z),r,'gasket',1.4)
                if i%2==1:lamp((4.81,y,7.47),.296,1.36,37,(0,.342,0))
    box((0,-2,8.506),(14.5,28,.39),'gun')
    for i in range(7):
        y=9-i*3.45
        rim((0,y,3.88),14.47,9.4,.55,1.19,.513,'navy',.043)
        rim((0,y-.29,3.88),14.18,9.15,.116,1.13,.176,'titan',.026)
        for s in (-1,1):
            for x in (5.4,2.8,1.16):
                plate((s*x,y-.366,7.924),1.017,.316,'trim',.071,.053)
            for z in (1.1,2.7,4.2,6.3):
                plate((s*6.763,y-.31,z),.382,1.39,'trim',.081,.086)
        if i%2==1:lamp((-.7,y,7.859),1.01,.327,36)
    for y,w in [(8.41,13.89),(8.93,13.42),(9.44,12.6),(10.05,12.13)]:
        rim((0,y,3.84),w,8.99,.458,.938,.446,'trim',.032)
        rim((0,y-.216,3.84),w-.556,8.671,.139,.75,.136,'gun',.021)
        for s in (-1,1):
            for z in (1.11,3.93,6.53):
                plate((s*(w*.5-.22),y-.237,z),.353,1.77,'navy',.05,.044)
                for j in (-1,1):
                    box((s*(w*.5-.217)+j*.084,y-.281,z),(.096,.03,.437),'white',.002,(0,.313,0))
    box((0,9,-.081),(11.86,2.32,.264),'titan',.027)
    for idx,y in enumerate((-6.7,-3.91,-.7,2.66,5.73)):
        for x in (-2.62,1.87,3.94):
            panel((x,y,7.886),1.64,2.49,.249,.137,'gun',.026,'Z')
            if (x==3.94 and idx==1) or (x==1.87 and idx%2==0) or (x==-2.62 and idx%2==1):
                lamp((x,y-.24,7.72),.272,1.23,21.3)
            else:
                grill((x,y-.461,7.736),.646,.913,'Z',count=12)
            grill((x,y+.678,7.724),.63,.405,'Z')
        for x in (-3.75,1,3.03,3.34):
            conduit((x,y-1.74,7.695),(x,y+1.74,7.695),.115 if x<3 else .087,'gasket',1.13)
    # gallery, stowed cases and access hatch
    box((-5.97,-2.48,3.083),(2.243,19.96,.249),'trim',.032)
    with space((-4.931,-12.31,3.221),(0,0,pi/2)):
        handrail((0,0,0),19.58,1.06,1.17)
    with space((-6.41,3.72,0),(0,0,pi/2)):
        hatch(0,closed=True)
        lamp((0,-.4,2.71),.81,.277,30)
        light((0,-1.8,1.87),(0,0,.74),14,1,warm)
        for j in range(4):
            case((-2.9+j*.76,-.52,3.63),.707,.771,.84)
            case((-2.37,-.48,.391+j*.746),.74,.696,.72,'trim')
        panel((0,-.048,5.413),4.67,.86,.27,.134,'bone',.036)
        mark((0,-.201,5.413),.587,'gun',.018)
    for i in range(6):
        lamp((-5.544,6-i*3,2.873),.446,.582,33)
        case((-5.427,-.812-i*.771,.392),.872,.731,.718,'trim' if i%2 else 'bone')
    for y in (-4.864,-.61,3.644):
        for x in (-4.817,4.817):
            panel((x,y,.145),.609,.673,.291,.063,'trim',.019,'Z')
            panel((x,y,.04),.711,.766,.077,.073,'gun',.012,'Z')
            for j in (-1,1):
                for l in (-1,1):bolt((x+.306*j,y+.304*l,.087),.021,'Z','chrome',True)
            box((x,y-.334,.157),(.283,.067,.197),'gasket',.012)
            for j in range(3):box((x,y-.371,.117+j*.045),(.179,.017,.029),'light',.002)
            box((x,y,.311),(.312,.484,.075),'navy',.011)

    for j in range(5):
        with space((-6.321,-4.33+j*2.901,5.519),(0,0,pi/2)):
            plate((0,0,0),.468,1.874,'gun',.142,.071)
            console((0,-.113,-.398),.29,.612)
            for u in (-.75,.75):
                panel((u,-.041,.498),.237,.386,.436,.02,'gun',.016)
                bolt((u,-.268,.576),.027,'Y','metal')
            conduit((-1.47,-.18,.498),(1.47,-.18,.498),.086,'gasket',.361)
    # inward lock, with grip at the lens edge
    with space((3.697,-9.79,0),(0,0,.323)):
        rim((0,0,2.491),4.14,5.211,.476,.48,.493,'navy',.047)
        rim((0,-.24,2.491),3.41,4.66,.086,.258,.124,'metal',.017)
        for z in (1.58,3.41):
            box((-1.374,-.335,z),(.519,.082,.203),'trim',.019)
            bolt((-1.339,-.381,z+.067),.025)
        grab((-1.216,-.389,2.492),1.823,.051)
        for i in range(10):
            for s in (-1,1):bolt((s*1.859,-.252,.297+i*.384),.033,'Y','metal',True)
        box((0,-.17,.025),(3.51,1.58,.049),'stepplate',.015)
    light((0,9.53,4.43),(1,-5,.2),628,9,day,width=6)
    light((1.11,-5.61,5.62),(1,0,1.4),324,5,(1,.859,.735),width=2)
    light((-4,-3,3.79),(0,0,1.74),151,2.74,warm,width=4.17)
    light((0,5,7.2),(-2,-1,0),224,5,(1,.803,.59))
    # keep softboxes off the coated windows, practical bulbs still reflect
    import kit
    for o in kit.col.objects:
        if o.type=='LIGHT' and o.data.type=='AREA':
            o.visible_glossy=False
    for xx in (-2.68,2.68):
        light((xx,-4.213,.319),(.786*xx,-1.168,.227),14.94,1.586,(1,.641,.41),width=.132)
    light((.533,-4.751,4.942),(0,-2.913,1.832),13.58,1.971,(1,.728,.448),width=.184)
    light((3.997,-3.312,3.261),(.361,.124,1.545),117.9,1.936,(.678,.823,1),width=3.937)
    light((4.157,-12.464,3.712),(2.553,-9.918,2.272),39.7,1.931,(1,.694,.448),width=.384)
    light((-1.97,3.571,6.428),(-1,-2,0),74,3.871,(1,.785,.536),width=1.793)
    # Use only the narrow practical strip for the moving highlight in the canopy.
    # The emissive lamp lenses and deck markers are still visible in reflections.
    for source in kit.col.objects:
        if source.type=='LIGHT' and abs(source.data.energy-13.58)>.001:
            source.visible_glossy=False
    foundry.apron()
    flush()
    # Confine low reflected light to the berth, jambs and unsprung gear.
    # The flight deck has its own coated-glass reflection and overheads.
    receivers=bpy.data.collections.new('Berth lights | floor and mounts')
    moving=set(sprung.children_recursive)
    for ob in kit.col.objects:
        if ob.type=='MESH' and ob not in moving:receivers.objects.link(ob)
    foundry.spill(receivers)
    flush()
    return foot,sprung
