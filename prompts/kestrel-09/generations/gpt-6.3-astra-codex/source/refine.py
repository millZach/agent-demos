"""Common high-frequency build details. All distances in metres."""
from kit import *
def window_glass():
    from shading import Nodes
    for key in ('canopy','glazing'):
        a=materials.get(key) or mat(key,'343a41')
        g=Nodes(a)
        # Limit visible reflection to the two coated interfaces, keep transmissions sharp.
        p=g.p
        g.set(p,'Roughness',.047 if key=='canopy' else .009)
        g.set(p,'Base Color',(.106,.123,.144,1) if key=='canopy' else (.006,.008,.011,1))
        g.set(p,'Metallic',1.)
        lightpath=g.nn('LightPath')
        tr=g.nn('BsdfTransparent')
        g.set(tr,0,(.929,.952,.966,1) if key=='canopy' else (.937,.96,.985,1))
        ad=g.nn('AddShader');g.set(ad,0,tr.outputs[0]);g.set(ad,1,p.outputs[0])
        g.set(g.t.nodes['Material Output'],0,ad.outputs[0])
    for m,val in [('light',4.1),('led',2.45),('cold',4.25)]:
        g=Nodes(materials[m])
        g.set(g.p,'Emission Strength',g.mix((val,val,val,1),(.54,.54,.54,1),g.nn('LightPath').outputs['Is Glossy Ray']))
def inlay(p,w,h,k='gun',depth=.006,c=.012):
    panel(p,w,h,depth,min(c,h*.2,w*.2),k,min(depth*.22,c*.28))
def screwline(a,b,n,r=.01,k='chrome',ax='Y'):
    for i in range(n):
        bolt(V(a).lerp(V(b),i/max(n-1,1)),r,ax,k,True)
def connector(a,b,r,k='chrome'):
    a=V(a);v=V(b)-a
    cyl(a,b,r,k,r*.05,12)
    for i in (.06,.41,.84):
        cyl(a+v*i,a+v*(i+.096),r*1.081,'gasket' if i<.5 else 'metal',n=12)
def score(p,w,h,count,scale=.51):
    # stamped wear at handling height, constrained to the edge
    with space(p):
        for i in range(count):
            x=rnd.uniform(-.44,.44)*w
            z=(rnd.random()**3)*h
            box((x,0,z),(.028*scale*rnd.uniform(.21,1.61),.0013,.0045*scale*rnd.uniform(.31,1.91)),rnd.choice(('metal','gun','brass')),0,(0,rnd.uniform(-.39,.39),0))
def cable_ladder(a,b,r=.014,n=4,sep=None):
    a=V(a);b=V(b);v=b-a;d=v.normalized()
    if sep is None:sep=(0,0,2.36*r)
    s=V(sep)
    for i in range(n):
        p=a+s*i
        cyl(p,p+v,r,('gasket','trim','gasket','metal')[i%4],n=10)
        for j in range(max(1,ceil(v.length/(34*r)))):
            u=p+d*(.14+j*34)*r
            cyl(u,u+2.23*r*d,r*1.179,'titan',n=10)
def tender_body():
    # Forward crash structure with flush diagnostic panel and two matched catches.
    panel((0,-3.921,.942),1.041,.326,.036,.067,'ivory',.007)
    rim((0,-3.943,.942),.976,.245,.017,.043,.014,'titan',.002)
    panel((0,-3.951,.942),.928,.205,.015,.03,'bone',.003)
    for x in (-.361,.361):
        plate_stud=(x,-3.963,.942)
        panel(plate_stud,.116,.107,.022,.013,'trim',.004)
        bolt((x,-3.981,.942),.025,'Y','chrome',True)
    label((0,-3.966,.97),'UT    –    04',.069,'gun')
    for i in range(11):
        box((-.142+i*.028,-3.968,.895),(.012,.004,.026),'gun')
    # Back door, recessed docking umbilicals and aft lamps.
    with space((0,3.348,1.638),(0,0,pi)):
        for y,w,h,k in [(0,1.888,1.523,'trim'),(-.073,1.578,1.359,'titan'),(-.12,1.381,1.287,'gasket'),(-.149,1.22,1.178,'bone')]:
            panel((0,y,0),w,h,.094,.175,k,.012)
        rim((0,-.201,0),1.089,1.062,.039,.131,.029,'trim',.004)
        inlay((0,-.218,.193),.678,.343,'gun',.052,.054)
        inlay((0,-.254,.198),.604,.261,'glass',.041,.041)
        mark((0,-.222,-.234),.136,'gun')
        for si in (-1,1):
            for z in (-.344,.249):
                inlay((si*.746,-.176,z),.218,.115,'gun',.107)
                box((si*.746,-.235,z),(.11,.044,.045),'led' if z<0 else 'light',.005)
            for j in range(7):
                bolt((si*.524,-.225,-.398+j*.134),.017,'Y','metal')
            for z in (-.343,.0,.343):
                inlay((si*1.056,-.062,z),.214,.299,'titan',.059)
                connector((si*1.056,-.074,z),(si*1.056,-.17,z),.069,'gun')
    # Switch panels and inset visors on the two unoccupied pilot stations.
    for si in (-1,1):
        with space((si*.411,-1.258,0)):
            for x in (-.185,.185):
                panel((x,-.172,2.024),.077,.441,.147,.035,'weave',.022,'Y',3)
                box((x*.706,-.208,2.081),(.058,.023,.296),'web',.006)
                rim((x*.706,-.225,2.032),.078,.05,.023,.009,.008,'metal',.002)
            for z in (1.921,2.005,2.092,2.176):
                panel((0,-.154,z),.237,.079,.069,.024,'weave',.016)
            box((0,-.109,2.341),(.318,.079,.193),'leather',.032)
            for q in (-.117,-.082,.082,.117):
                box((q,-.151,2.347),(.002,.006,.132),'web')
        for z in [1.864,2.284]:
            box((si*.973,-.471,z),(.371,.12,.269),'titan',.014)
            box((si*.973,-.536,z),(.312,.024,.16),'gasket',.007)
        inlay((si*.921,-1.042,2.117),.059,.467,'gun',.088)
        inlay((si*.921,-1.12,2.117),.026,.351,'reading',.085)
        # dashboard binnacles, angled and shaded
        with space((si*.421,-2.422,1.839),(-.12,0,si*.063)):
            inlay((0,0,-.021),.72,.216,'trim',.273,.042)
            panel((0,0,.094),.742,.332,.066,.037,'gasket',.012,'Z')
            inlay((0,-.142,0),.407,.116,'gun',.016,.012)
            for j in range(6):
                x=-.151+j*.061
                box((x,-.154,.021),(.028,.006,.018),'led' if j%3 else 'metal')
                box((x,-.157,-.016),(.024,.006,.005),'white')
            for x in (-.26,.26):
                cyl((x,-.113,.015),(x,-.167,.015),.041,'metal',.004)
                cyl((x,-.166,.015),(x,-.17,.015),.033,'gasket')
            for x in (-.221,-.123,.154,.273):
                box((x,.005,.14),(.053,.08,.049),'titan',.006)
        frame_x=si*.749
        beam((frame_x,-3.064,1.74),(si*.861,-2.11,2.617),.04,.043,'metal',.006)
        for z in (1.944,2.24,2.48):
            t=(z-1.74)/.877
            p=V((si*(.749+.112*t),-3.064+.954*t,z))
            cyl(p,p+V((.009*si,-.064,.036)),.015,'titan',.002,8)
    inlay((0,-.468,2.135),.557,.683,'gasket',.116,.065)
    inlay((0,-.529,2.182),.454,.52,'gun',.081,.06)
    for z in (2.151,2.24,2.329):box((0,-.582,z),(.257,.027,.03),'titan',.002)
    box((0,-.592,2.545),(.687,.128,.046),'reading',.012)
    light((-.276,-2.779,2.087),(0,-1.26,2.186),13.03,.35,(1,.728,.485),width=.094).visible_glossy=False
    # Rigid connections housed behind side casings
    for s in (-1,1):
        with space(scale=(s,1,1)):
            for j in range(5):
                box((1.915,-.079,1.675+.176*j),(.703,.067,.027),'titan',.003)
            for x in (1.48,2.334):
                for z in (1.63,2.42):bolt((x,-.06,z),.021,'Y','chrome',True)
            for y in (.54,1.344,2.66):
                for i in range(3):
                    box((2.446,y+.132*i,2.137),(.034,.076,.293),'gun',.004)
                    box((2.467,y+.132*i,2.128),(.016,.052,.154),'chrome',.004)
            # leading corner service bay
            with space((1.351,-2.36,1.34),(0,-.136,1.298)):
                inlay((0,0,0),.438,.232,'metal',.072,.032)
                inlay((0,-.046,0),.349,.174,'gasket',.061,.031)
                for j in (-1,1):inlay((.08*j,-.084,0),.111,.056,'brass' if j>0 else 'chrome',.028)
            for y,z in ((-.56,1.363),(.22,1.303),(1.996,1.694)):
                panel((1.643,y,z),.247,.206,.042,.018,'trim',.009,'X')
                for n in (-1,1):bolt((1.67,y+.072*n,z),.022,'X','metal',True)
            for y in (-2.28,2.04):
                for x in (.92,1.263):
                    pipe([(x,y+.181,.68),(x,y-.109,.609),(x,y-.179,.432),(x,y-.127,.396),(1.094,y-.105,.39)],.016,'gasket',.061)
                connector((1.088,y,.349),(1.088,y,.482),.123,'titan')
                bolt((1.226,y,.423),.053,'X','chrome',True)
                box((1.086,y-.104,.504),(.103,.071,.081),'brass',.008)
def tender_pad():
    for i in (-1,1):
        for j in (-1,1):
            x=.173*i;y=.197*j
            bolt((x,y,.231),.023,'Z','metal',True)
            cyl((x,y,.104),(x,y,.166),.052,'gasket',.004,12)
        beam((i*.151,-.127,.198),(i*.063,-.056,.329),.049,.049,'trim',.006)
        beam((i*.151,.127,.198),(i*.063,.056,.329),.049,.049,'trim',.006)
        bolt((i*.151,-.143,.202),.022,'Y','metal')
        # Bolted toe plate catches the low reflection as the foot seats.
        with space((0,i*.273,.181)):
            panel((0,0,0),.315,.056,.026,.011,'metal',.003)
            for x in (-.122,.122):bolt((x,i*.016,0),.013,'Y','gun',True)
            for u in range(4):box((-.079+.051*u,i*.016,.0),(.022,.012,.039),'trim',.002,(0,.22,0))
        cyl((.178*i,-.087,.284),(.178*i,-.121,.284),.049,'chrome',.004,12)
        bolt((.178*i,-.122,.284),.033,'Y','trim',True)
    panel((0,0,.126),.492,.553,.056,.063,'titan',.006,'Z')
def deck_detail():
    # Segmented docking bed, guide clamps with travel stops and keeper pins
    for y in (-2.28,2.04):
        for x in (-1.09,1.09):
            with space((x,y,0)):
                for si in (-1,1):
                    for sj in (-1,1):
                        bolt((si*.342,sj*.361,.084),.026,'Z','chrome',True)
                        panel((si*.357,sj*.212,.125),.132,.164,.142,.024,'trim',.009,'Z')
                        bolt((si*.357,sj*.212,.204),.022,'Z','chrome',True)
                    box((si*.322,0,.181),(.096,.197,.053),'gold',.009)
                    for j in range(4):box((si*.322,-.066+j*.037,.211),(.087,.02,.014),'brass',.003)
                inlay((0,-.444,.056),.451,.059,'chrome',.021,.005)
                inlay((0,-.461,.057),.349,.048,'gun',.014,.004)
                for j in range(3):box((-.101+j*.101,-.476,.054),(.048,.014,.015),'led')
    for side in (-1,1):
        with space(scale=(side,1,1)):
            for j in range(9):
                with space((2.031,-4+j*1.465,0)):
                    panel((0,0,.086),.187,.467,.103,.044,'gun',.009,'Z')
                    panel((0,0,.14),.148,.348,.036,.017,'metal',.004,'Z')
                    panel((0,0,.165),.086,.282,.022,.012,'light',.004,'Z')
                    for x in (-.214,.252):
                        for y in (-.542,.524):
                            bolt((x,y,.07 if x<0 else .151),.021,'Z','chrome',True)
                    for k in range(6):
                        box((-.13,.2+k*.072,.078),(.17,.028,.016),'trim',.002)
                    panel((0,-.529,.096),.214,.188,.069,.032,'trim',.008,'Z')
                    bolt((0,-.521,.133),.036,'Z','metal',True)
                    box((.423,-.512,.053),(.193,.157,.024),'brass' if j%2 else 'titan',.005)
                    for t in range(3):box((.374+.041*t,-.511,.071),(.015,.138,.016),'gun')
            for j in range(5):
                y=-4.825+j*2.17
                for x in (2.747,3.672):
                    screwline((x,y,.003),(x,y+1.72,.003),5,.017,'titan','Z')
                panel((3.622,y,.009),.283,.454,.024,.042,'gun',.004,'Z')
                panel((3.622,y,.027),.23,.407,.025,.023,'deck',.003,'Z')
                box((3.622,y,.041),(.062,.196,.014),'gasket')
                for off in (-.154,.154):bolt((3.622,y+off,.041),.016,'Z','titan')
            for x in (.625,1.481):
                box((x,-4.219,.043),(.814,.024,.029),'chrome',.004)
    for y in (-7.13,-8.387):
        for x in (.317,3.965):
            panel((x,y,.072),.146,.276,.031,.027,'titan',.005,'Z')
            panel((x,y,.089),.078,.172,.023,.024,'gasket',.003,'Z')
            box((x,y,.102),(.042,.084,.014),'metal',.002)
            for dy in (-.109,.109):bolt((x,y+dy,.094),.009,'Z','metal')
        for q in (-.552,.559):screwline((.223,y+q,.074),(4.063,y+q,.074),7,.014,'titan','Z')
    # Closed inboard service wall, visible deep in the bay from orbit
    with space((0,-14.873,0),(0,0,pi)):
        box((0,.236,4.078),(14.69,.395,8.593),'navy',.061)
        for i in range(6):
            x=(i-2.5)*2.3
            for z in (1.302,4.231,7.123):
                panel((x,-.041,z),2.207,2.703,.184,.164,'trim',.041)
                rim((x,-.135,z),1.997,2.491,.07,.16,.048,'titan',.007)
                for j in range(7):
                    box((x,-.224,z+.63-.091*j),(1.413,.141,.046),'gun',.006)
                if z<6:
                    box((x,-.224,z-.893),(.858,.083,.143),'gasket',.007)
                    box((x,-.296,z-.886),(.651,.103,.051),'led',.005)
            for j in range(3):
                conduit_x=x-.967+j*.121
                cyl((conduit_x,-.189,0),(conduit_x,-.189,8.34),.051,'titan')
        light((0,-4,4.6),(0,0,3.8),238,4.24,(1,.561,.287),width=1.443)
    for y in (-8.2,-5.01,-1.99,1.21,4.568,7.327):
        for x in (1.0,3.198,-3.75):
            box((x,y,7.816),(.547,.143,.652),'trim',.017)
            box((x,y,7.533),(.596,.194,.076),'titan',.009)
            for off in (-.211,.211):bolt((x+off,y-.093,7.568),.017,'Y','metal')
        for x in (5.408,-5.408):
            pipe([(x,y,7.835),(x,y,7.285),(.97*x,y-.529,7.19),(.97*x,y-.879,7.33),(.935*x,y-.963,7.677)],.079,'gasket',.146)
            connector((x,y,7.495),(x,y,7.767),.12)
    for x in (-3.75,1,3.03,3.34):
        pipe([(x,7.282,7.695),(x,7.755,7.695),(x,7.755,8.468)],.109 if x<3 else .084,'gasket',.187)
        panel((x,7.755,8.24),.292,.291,.241,.03,'trim',.009,'Z')
        panel((x,-8.517,7.862),.281,.197,.889,.042,'trim',.009,'Z')
    for j in range(2):
        cable_ladder((-6.667,8.126-j*.333,6.53),(-6.667,-9.126,6.53),.04,4)
    for x in (-5.421,5.421):
        for z in (.668,2.296,5.328,6.696):
            panel((x,9.664,z),.294,.763,.449,.064,'trim',.028)
            for y in (9.409,9.939):
                for h in (-.254,.254):bolt((x,y,z+h),.043,'Y','metal',True)
    for x in (-4.228,-2.103,0,2.103,4.228):
        panel((x,9.483,7.717),1.957,.303,.431,.034,'trim',.021)
        box((x,9.195,7.676),(.83,.063,.052),'light',.009)
