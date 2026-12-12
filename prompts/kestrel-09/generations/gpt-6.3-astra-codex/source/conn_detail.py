from wardrobe import *
def cabin_chair():
    # Stitch the seams along an inset piping on each foam section.
    def stitch(pts,dep,r=.0028):
        line=[V((x,dep,z)) for x,z in pts+[pts[0]]]
        pipe(line,r,'weave',.004,n=7)
        for a,b in zip(line,line[1:]):
            m=max(1,round((b-a).length/.012))
            shift=V((0,-r,0))
            for j in range(m):
                cyl(a.lerp(b,j/m)+shift,a.lerp(b,(j+.556)/m)+shift,.00089,'quilt',n=5)
    with space((0,-.283,1.046),(.132,0,0)):
        # Worn wrap makes an inset horseshoe around the back panel.
        outer=[(-.216,-.34),(.216,-.34),(.27,-.187),(.242,.229),(.172,.337),(-.172,.337),(-.242,.229),(-.27,-.187)]
        loft([[(x*k,y,z*k) for x,z in outer] for k,y in [(1.05,-.063),(1.043,-.103),(1.016,-.134),(.99,-.145),(.96,-.148),(.908,-.147),(.883,-.141),(.874,-.113)]],'leather',s=True,caps=False)
        stitch([(x*.961,z*.961) for x,z in outer],-.149)
        stitch([(x,z+.524) for x,z in ringpts(.321,.129,.031,6)],-.132,.002)
        for x in (-.147,.147):
            for z in (.478,.571):bolt((x,-.135,z),.0045,'Y','titan')
        for s in (-1,1):
            with space(scale=(s,1,1)):
                weave_strap([(.153,-.18,-.227),(.181,-.179,-.224),(.221,-.169,-.189),(.254,-.143,-.161),(.274,-.09,-.15),(.283,-.008,-.147),(.287,.034,-.146),(.279,.134,-.156)],.053)
                weave_strap([(.129,-.181,.159),(.128,-.181,.107),(.134,-.18,.023),(.158,-.176,-.064),(.161,-.18,-.146),(.157,-.181,-.204)],.046,'web')
                panel((.151,-.198,-.223),.087,.094,.033,.028,'metal',.004,'Y',4)
                cyl((.152,-.201,-.223),(.152,-.221,-.223),.03,'trim',.003,24)
                bolt((.152,-.224,-.223),.017,'Y','metal',True)
                for j in range(9):
                    a=tau*j/9
                    bolt((.152+.024*cos(a),-.221,-.223+.024*sin(a)),.003,'Y','metal')
                for z in (.279,.338):
                    for j in range(9):
                        box((.129,-.167,z+.0031*j),(.061,.002,.0014),'leather')
                panel((.126,-.129,.373),.089,.046,.075,.017,'leather',.006)
                rim((.139,-.186,.039),.059,.041,.014,.009,.006,'titan',.002)
                box((.139,-.194,.041),(.058,.009,.005),'metal',.001)
                for j in range(15):
                    box((.303,.115,-.22+j*.03),(.003,.036,.011),'web',.0007)
        # A restrained tactile serial badge sits underneath the painted number.
        inlay((0,-.155,-.065),.133,.047,'leather',.011,.006)
        label((0,-.162,-.063),'V   /   S E R I E S',.011,'quilt')
        for s in (-1,1):
            bolt((s*.057,-.162,-.064),.003,'Y','titan')
    for s in (-1,1):
        with space(scale=(s,1,1)):
            x=.332
            for z,h,w in [(.481,.073,.132),(.574,.057,.091),(.721,.077,.053)]:
                with space((.271,-.331,z)):
                    panel((0,0,0),w,h,.093,.014,'trim',.005)
                    bolt((0,-.05,0),.017,'Y','metal',True)
            panel((.255,-.306,.338),.125,.179,.122,.024,'trim',.009)
            grill((.247,-.356,.341),.076,.116,count=5)
            # bolted seat runners and adjustment handle
            for y in (-.291,.28):
                panel((.332,y,.129),.12,.173,.051,.021,'metal',.005,'Z')
                bolt((.359,y,.157),.017,'Z','gun',True)
            box((.362,0,.118),(.031,.732,.032),'gun',.005)
            conduit((.317,-.024,.331),(.317,.28,.331),.041,'gun',.178)
            for yy in (-.115,.179):
                bolt((.41,yy,.973),.014,'X','chrome',True)
            line=[(.392,-.134,1.044),(.407,-.106,1.054),(.407,.237,1.054),(.392,.279,1.041)]
            pipe(line,.003,'web',.012,7)
            for j in range(27):box((.409,-.102+j*.012,1.054),(.002,.006,.002),'quilt')
            for i in range(5):box((.307,-.152+i*.011,1.054),(.061,.003,.004),'web')
            pipe([(.293,-.224,.923),(.304,-.224,.851),(.328,-.125,.827),(.329,-.135,.682)],.012,'gasket',.048)
            connector((.324,-.137,.704),(.324,-.133,.651),.016)
    for j in range(8):
        box((-.083+j*.023,-.365,.253),(.004,.007,.034),'brass',.001)
def switch_marks():
    # ENG and ENV switch panels, numbered guards, scales, knurled trim wheels
    with space((0,.922,.858),(-1.23,0,0)):
        legends=[('TRIM','PITCH','YAW','SYNC'),('AUX','DOCK','COMP','VENT'),('HEAT','SUIT','O2','FANS'),('BUS 1','BUS 2','INV','TEST'),('AFT','FORE','REC','DISP'),('UP','DOWN','LOCK','AUX')]
        for i in (-3,-2,-1,1,2,3):
            x=copysign(.318+(abs(i)-1)*.451,i)
            idx=abs(i)-1+3*(i<0)
            for j in range(4):
                p=x-.158+j*.105
                for n in range(2):
                    u=-.047+n*.151
                    label((p,-.179,u+.067),legends[idx][j] if n else ('A','B','C','D')[j],.017 if n else .017,'ivory')
                    inlay((p,-.167,u+.067),.092,.024,'gun',.014,.004)
                    for d in (-1,1):
                        panel((p+d*.041,-.186,u),.004,.09,.038,.002,'titan',.00091)
                    bolt((p,-.22,u-.014),.004,'Y','metal')
                if j%3==0:
                    for z in (.171,-.173):bolt((p+.014,-.163,z),.006,'Y','bright',True)
                if abs(i)==1:
                    box((p,-.161,-.138),(.081,.004,.028),'leather')
                    label((p,-.165,-.138),['1','2','3','4'][j],.016)
                else:
                    cyl((p,-.159,-.134),(p,-.184,-.134),.021,'metal',.002,12)
                    cyl((p,-.184,-.134),(p,-.218,-.134),.016,'gun',.002,14)
                    for m in range(12):
                        a=tau*m/12
                        cyl((p+.016*cos(a),-.187,-.134+.016*sin(a)),(p+.016*cos(a),-.216,-.134+.016*sin(a)),.0019,'titan',n=6)
                    box((p,-.221,-.131),(.003,.004,.015),'bone',.001,(0,j*.76-.54,0))
            for j in range(3):
                zz=.234
                panel((x-.137+j*.139,-.134,zz),.118,.031,.024,.004,'gun',.002)
                label((x-.137+j*.139,-.149,zz),['M A N','A U T O','D I M'][j],.012,'bone')
        for i in (-1,1):
            for j in range(12):
                z=-.143+j*.026
                box((i*.077,-.182,z),(.014 if j%3==0 else .006,.008,.002),'white')
                if j%3==0:label((i*.082,-.183,z+.008),str(3-j//3),.009,'white')
            for j in range(10):
                x=(.017+j*.01)*i
                cyl((x,-.33,.085),(x+.002*i,-.33,.085),.038,'trim',n=18)
            bolt((.117*i,-.33,.085),.017,'X','metal',True)
            panel((.07*i,-.18,-.208),.033,.022,.041,.005,'metal',.003)
    for s in (-1,1):
        with space((s*.449,1.424,1.368),(-.19,0,0)):
            panel((0,-.194,-.202),.802,.041,.051,.009,'trim',.003)
            for y in (-.223,):
                screwline((-.381,y,-.201),(.381,y,-.201),5,.006)
            for z in (.204,-.204):
                for x in (-.399,.399):bolt((x,-.209,z),.009,'Y','titan',True)
            for i in range(4):
                x=-.292+i*.057
                inlay((x,-.215,-.198),.034,.016,'ink',.011)
                box((x,-.224,-.199),(.023,.007,.008),'led' if i==1 else 'metal',.001)
            label((.248,-.217,-.201),'STA  04    /    DIGITAL',.012,'ivory')
            panel((0,-.188,.221),.834,.033,.136,.012,'trim',.006)
            for xx in (-.327,.33):
                for j in range(3):bolt((xx+j*.017,-.256,.219),.004,'Y','metal')
    with space((0,.677,.411)):
        plate((0,.015,-.225),.513,.128,'gun')
        label((0,-.012,-.219),'G Y R O    /    A C C E S S',.02,'quilt')
        for x in (-.219,.22):
            for z in (-.219,.168):bolt((x,-.007,z),.017,'Y','metal',True)
            for i in range(5):box((x,-.008,-.086+.019*i),(.072,.038,.007),'gasket',.001)
        for j in range(5):
            box((-.159+j*.079,-.053,.323),(.069,.061,.117),'trim',.007)
            bolt((-.159+j*.079,-.09,.318),.012,'Y','metal',True)

def canopy_fittings():
    # Moulded liners, conduit carriers and recessed maintenance hatches
    for s in (-1,1):
        with space(scale=(s,1,1)):
            for y in (.177,1.279):
                box((.944,y,2.517),(1.771,.09,.12),'trim',.006)
                for i in range(7):
                    x=.241+i*.18
                    cyl((x,y,2.469),(x,y,2.436),.011,'metal',n=8)
            for y in (-1.194,-.466,.359):
                panel((.414,y,2.527),.312,.691,.031,.027,'titan',.006,'Z')
                panel((.414,y,2.494),.28,.635,.048,.026,'trim',.004,'Z')
                for a in (-.115,.115):
                    for d in (-.284,.284):
                        cyl((.414+a,y+d,2.478),(.414+a,y+d,2.456),.009,'metal',n=10)
                box((.426,y-.19,2.457),(.153,.071,.024),'gun',.003)
                box((.426,y-.19,2.439),(.113,.03,.013),'metal',.002)
            pipe([(.446,.296,2.454),(.446,.191,2.307),(.741,.191,2.307),(.816,.263,2.307),(.816,1.161,2.307),(.816,1.353,2.445)],.023,'gun',.094,16)
            for y in (.471,.99):
                cyl((.816,y,2.307),(.816,y+.062,2.307),.032,'metal',.002)
                box((.816,y+.023,2.405),(.059,.054,.181),'trim',.004)
            with space((.632,.819,2.36),(pi/2,0,0)):
                plate((0,0,0),.273,.357,'gun',.075,.023)
                grill((0,-.041,0),.166,.205,count=6)
            with space((.753,1.548,2.322)):
                plate((0,.043,0),.23,.147,'titan',.213,.018)
                grill((0,-.063,.0),.145,.072,count=3)
            # Straps secure the window seals at both ends.
            for x in (.762,.996):
                with space((x,1.693,2.048),(0,-.291 if x<.9 else .228,0)):
                    panel((0,0,0),.065,.47,.122,.011,'trim',.003)
                    for z in (-.175,.177):bolt((0,-.065,z),.011,'Y','metal',True)
            box((.612,-1.66,1.312),(.101,.035,.184),'trim',.007)
            box((.612,-1.682,1.307),(.043,.022,.116),'gun',.003)
            for z in (1.242,1.38):bolt((.612,-1.684,z),.008,'Y','metal')
            for j in range(10):
                y=-1.45+j*.206
                panel((.455,y,.009),.071,.197,.023,.012,'trim',.003,'Z')
                bolt((.457,y-.071,.023),.009,'Z','metal',True)
                bolt((.457,y+.071,.023),.009,'Z','metal',True)
            conduit((.683,.716,.08),(.683,.716,.753),.04,'brass',.193)
            for j in range(3):
                v=.727+j*.079
                pipe([(v,.794,.818),(v,.605,.702),(v,.628,.172),(v,.771,.061)],.028,'gasket',.089)
        for i in range(5):
            x=s*(.128+.109*i)
            for side in (-1,1):
                z=2.025+side*.244;y=1.715-side*.071
                panel((x,y,z),.069,.039,.045,.005,'trim',.004)
                bolt((x,y-.026,z),.009,'Y','metal',True)
    panel((0,.773,2.514),.679,.471,.124,.04,'gun',.008,'Z')
    pipe([(-.798,1.412,2.489),(-.798,1.412,2.344),(.819,1.412,2.344),(.819,1.412,2.494)],.027,'gun',.048)
    for x in (-.7,-.316,.316,.698):
        connector((x-.043,1.412,2.344),(x+.034,1.412,2.344),.031)
        box((x,1.412,2.437),(.061,.062,.203),'titan',.009)
    # Real aperture and louvres beneath a roof practical cast a moving patch.
    with space((.154,.055,2.397),(0,0,.616)):
        panel((0,0,.092),.226,.193,.083,.026,'gun',.006,'Z')
        rim((0,0,.012),.193,.172,.093,.02,.016,'gun',.004,'Z')
        for y in (-.056,-.017,.039,.063):
            box((0,y,0),(.191,.008,.009),'metal',.002,(-.289,0,0))
        for s in (-1,1):box((s*.09,0,.052),(.018,.145,.218),'trim',.004)
    with space((.159,.038,2.219),(0,0,.674)):
        for s in (-1,1):
            cyl((s*.025,-.053,.027),(s*.025,-.043,.027),.008,'metal',n=12)
            cyl((s*.025,-.053,.114),(s*.025,-.043,.114),.008,'metal',n=12)
            box((0,-.051,.077),(.086,.009,.032),'gun',.001)
            box((0,-.058,.076),(.056,.006,.009),'brass',.001)
            box((s*.047,.002,.064),(.009,.099,.141),'gun',.002)
            box((0,s*.046,.064),(.096,.009,.144),'trim',.002)
            box((0,s*.024,.007),(.094,.033,.009),'metal',.002)
        box((-.022,0,.007),(.033,.052,.011),'trim',.001)
        box((0,.002,.011),(.048,.0047,.008),'gun',.001)
    shaft=light((.164,.057,2.308),(.079,-.416,.021),1573,.01,(1,.796,.622),'SPOT')
    shaft.visible_glossy=True;shaft.data.shadow_soft_size=.0011;shaft.data.spot_size=.342;shaft.data.spot_blend=.53
    for f,x in [(600,.154),(748,.166)]:
        shaft.location.x=x;shaft.keyframe_insert('location',frame=f)
    light((-.048,.496,1.253),(.035,.84,1.061),5.32,1.197,(1,.858,.677),width=.172)
    light((.122,.081,1.978),(.04,.973,1.129),11.61,1.22,(1,.828,.721),width=.322)
    light((.338,-1.346,1.343),(.158,-.409,.12),6.61,.713,(1,.812,.668),width=.319)
    # Wide reflected light and instrument wash, hidden emitters are not part of the window view.
    light((-.027,.438,1.641),(.012,.947,.952),8.62,.982,(1,.77,.524),width=.114)
    light((-.717,.005,2.231),(.276,1.122,1.126),7.41,.47,(1,.819,.659),width=.183)
    light((1.222,-.668,1.999),(.212,-.09,.272),6.62,.622,(1,.814,.639),width=.294)
    light((.023,-1.055,2.251),(.046,.281,2.449),6.47,.742,(1,.737,.52),width=.304)
    light((.432,-1.291,1.112),(-.334,.656,.441),4.26,.772,(1,.712,.52),width=.482)
    light((-.272,-1.8,1.752),(.064,-.166,1.112),11.43,1.08,(1,.81,.599),width=.484)
def prediction():
    # A slow-moving computed position on the upper orbit and heading scale.
    import kit
    for i in (0,1):
        ob=empty('Position estimate' if not i else 'Flight director')
        with node(ob):
            cyl((0,0,0),(0,-.001,0),.0058 if not i else .0033,'dial',n=16)
            if not i:
                for j in (-1,1):
                    box((.012*j,-.001,0),(.006,.0014,.0017),'dial')
            else:
                box((0,-.001,.003),(.005,.002,.027),'dial',.0006)
        for f in range(600,751,3):
            u=(f-600)/150
            a=.281+.344*u if not i else 1.847+.148*sin(pi*u)
            x=(.205*cos(a)*cos(.351)-.087*sin(a)*sin(.351)-.084) if not i else -.071+.204*cos(a)
            z=(.205*cos(a)*sin(.351)+.087*sin(a)*cos(.351)) if not i else -.081+.193*sin(a)
            ob.location=V((i*.891-.445,1.424,1.368))+M.Rotation(-.19,3,'X')@V((x,-.276,z))
            ob.rotation_euler=(-.19,0,0)
            ob.keyframe_insert('location',frame=f)
