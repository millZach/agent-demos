from interior import *
from refine import *
def service_stairs():
    # The rise is shared by the stair's stringers, risers and both sets of posts.
    # The landing joins the first doorway to the main gangway above the lower deck.
    top=-.722; count=13; span=.289; rise=2.35/count
    x=-1.817
    box((0,2.506,-2.479),(8.3,17,.236),'deck',.011)
    for i in range(10):
        y=top+(i+.5)*1.108
        panel((x,y,-2.36),1.388,1.096,.033,.023,'tread',.004,'Z')
        for v in (-1,1):
            box((x+.693*v,y,-2.357),(.022,1.098,.026),'metal',.003)
            for k in (-1,1):bolt((x+.648*v,y+.49*k,-2.34),.012,'Z','chrome')
    # Landing is carried back to the outer wall and the clamped inboard girder.
    for i in range(4):
        y=top-.463-i*.924
        box((-2.32,y,-.114),(2.871,.928,.185),'navy',.008)
        panel((-1.951,y,-.021),1.906,.911,.043,.035,'deck',.005,'Z')
        for j in range(4):
            u=-2.81+j*.501
            box((u,y,-.002),(.017,.892,.016),'titan',.002)
            for a in (-.42,.42):bolt((u,y+a,.01),.009,'Z','metal',True)
    for s in (-1,1):
        a=x+s*.655
        beam((a,top-.191,-.148),(a,top+span*count,-2.499),.094,.213,'trim',.012)
        box((a,top-.236,-1.212),(.126,.128,2.358),'navy',.009)
        for j in range(count+1):
            y=top+j*span;z=-j*rise
            bolt((a+s*.049,y,z-.133),.024,'X','metal',True)
            if j%3==0 or j==count:
                box((a,y-.04,z+.025),(.079,.096,.092),'brass',.006)
                cyl((a,y-.04,z-.052),(a,y-.04,z+.905),.021,'gold',.003)
                cyl((a,y-.04,z+.818),(a,y-.04,z+.921),.027,'brass',.003)
                bolt((a,y-.089,z+.042),.014,'Y')
        for h in (.903,.473):
            pipe([(a,top-.438,h),(a,top-.04,h),(a,top-.04+span*count,h-2.35),(a,top+.408+span*count,h-2.35),(a,top+.408+span*count,-2.348)],.024 if h>.5 else .014,'gold',.094,16)
        panel((a,top-.439,.031),.116,.102,.084,.02,'brass',.003,'Z')
        cyl((a,top-.439,-.091),(a,top-.439,.903),.02,'gold')
    for j in range(count):
        y=top+(j+.5)*span;z=-(j+1)*rise
        box((x,y,z-.047),(1.329,span+.012,.077),'trim',.006)
        box((x,y-span/2+.03,z+.075),(1.239,.024,rise+.015),'navy',.004)
        panel((x,y+.011,z-.016),1.214,span-.05,.036,.019,'tread',.006,'Z')
        box((x,y+span*.467,z), (1.297,.024,.019),'metal',.003)
        for s in (-1,1):
            bolt((x+s*.578,y+.084,z+.004),.011,'Z','metal',True)
            if j%3==1:box((x+s*.499,y-span/2+.014,z+.108),(.109,.019,.016),'led',.003)
    # Continuous service rack under the grating
    for z in (-.387,-2.195):
        box((-.358,3.2,z),(.249,14.498,.191),'trim',.017)
    for i in range(7):
        y=-2.616+2*i
        box((-.518,y,-1.332),(.257,1.899,2.127),'navy',.016)
        with space((-.699,y,-1.356),(0,0,-pi/2)):
            case((0,0,0),.814,1.318,.381,'ivory' if i%2 else 'trim')
            for j in range(3):
                x=.556+.149*j
                conduit((x,0,-1),(x,0,1.067),.059,'gasket',.579)
                for v in (-.779,.762):box((x,0,v),(.121,.223,.069),'metal',.008)
            grab((-.535,-.058,.039),.56,.015)
        box((-.977,y,-.267),(.62,.231,.111),'trim',.008)
        lamp((-1.069,y,-.392),.158,.679,13)
    for zz in (-1.836,-.967):
        box((-2.827,4.924,zz),(.414,10.044,.154),'trim',.007)
    for y in (1.649,4.778,7.671):
        with space((-2.694,y,-1.133),(0,0,pi/2)):
            lamp((0,-.082,0),.279,.089,7.6,(pi*-.5,0,0))
    light((-2.139,.479,.56),(-1.738,2.143,-1.494),23.71,.634,(1,.754,.479),width=1.366)
def plenum():
    # Each bend passes into a flanged neck in the top plate.
    cx=.354
    for z,w,l,h,k in [(2.496,1.49,.717,.117,'gun'),(2.58,1.437,.618,.187,'trim'),(2.644,1.482,.66,.046,'metal')]:
        panel((cx,9.917,z),w,l,h,.073,k,.011,'Z',3)
    for s in (-1,1):
        x=cx+s*.682
        box((x,10.217,2.575),(.134,.769,.257),'navy',.012)
        beam((x+(.231*s),9.718,2.476),(x+.231*s,10.486,2.276),.094,.095,'titan',.009)
        box((x+.109*s,9.823,2.489),(.356,.273,.111),'trim',.012)
        plate((x+.231*s,10.437,2.371),.198,.322,'metal',.184,.032)
        for dz in [-.121,.103]:bolt((x+.231*s,10.337,2.371+dz),.018,'Y','gun',True)
    for j in range(4):
        x=-.156+j*.34;z=4.98-j*.287;r=.141 if j<=1 else .124
        k='ivory' if j else 'titan'
        # Separate vertical tails return through a shared rear penetrator.
        endx=2.722+.243*j
        pipe([(x,9.829,2.598),(x,9.829,z),(endx,9.829,z),(endx,10.697,z)],r,k,.495,28,16)
        for dx in (1.693,2.374):
            cyl((dx-.056,9.829,z),(dx+.044,9.829,z),r*1.099,'trim',.006)
            cyl((dx-.024,9.829,z),(dx-.011,9.829,z),r*1.134,'metal',.003)
        for ht in (2.676,2.832,3.247,3.597):
            cyl((x,9.829,ht),(x,9.829,ht+.083),r*1.114,'trim',.005)
            cyl((x,9.829,ht+.029),(x,9.829,ht+.057),r*1.149,'metal',.003)
            box((x,9.687,ht+.042),(.052,.082,.066),'titan',.005)
            bolt((x,9.642,ht+.042),.014,'Y','metal',True)
        cyl((x,9.829,2.618),(x,9.829,2.714),.165,'titan',.006,24)
        plate((x,9.593,2.549),.314,.123,'metal',.103,.019)
        for d in (-.117,.115):bolt((x+d,9.539,2.549),.013,'Y','gun',True)
        inlay((x,9.537,2.546),.134,.047)
        label((x,9.528,2.547),'IN %02d'%(7-j),.032)
        conduit((x,10.026,2.534),(x,10.549,2.534),.103,'gun',.274)
    for z in (2.869,3.287):
        box((cx,10.147,z),(1.55,.296,.09),'titan',.009)
        for s in (-1,1):beam((cx+.687*s,10.18,z),(cx+.687*s,10.52,z),.147,.218,'trim',.014)
    for j in range(5):
        x=-.553-j*.085
        pipe([(x,10.146,5.578),(x,10.146,2.76),(-.536,10.146,2.562),(-.308,9.944,2.546)],.031,'copper' if j==2 else 'gasket',.173)
        for z in (2.883,3.576,4.387,5.166):
            cyl((x,10.146,z),(x,10.146,z+.057),.044,'metal',.003)
            box((x,10.336,z+.03),(.083,.311,.056),'trim',.007)
    for y in (9.887,):
        with space((-1.538,y,.923)):
            box((0,.41,.142),(.452,.37,1.342),'navy',.023)
            plate((0,.209,.286),.398,.773,'trim',.068,.035)
            grill((0,.157,.341),.293,.26)
            console((0,.139,-.009),.234,.183)
            conduit((-.132,.31,.547),(-.132,.31,1.436),.052,'gasket',.36)
            box((-.132,.479,1.361),(.234,.334,.228),'metal',.013)
            for dx in (-.137,.125):
                conduit((dx,.404,-1.076),(dx,.404,-.429),.042,'trim',.381)
    # Blackout the panel expansion joints and light the metal lids.
    for x in (-2.559,1.856):box((x,10.89,1.525),(3.109,.179,8.06),'gun')
    for z in (-1.632,4.033):box((0,10.902,z),(3.81,.188,3.239),'gun')
    light((-.032,8.96,2.864),(.084,9.931,2.597),4.27,.488,warm,width=.135)

def instrumentation(which):
    # Split instrument functions between booster, separator and return.
    with space((.757,-.221,1.332),(0,0,-.758)):
        if which>0:
            box((0,.19,-.052),(.311,.361,.537),'trim',.009)
            plate((0,0,0),.314,.592,'metal',.099,.047)
            if which==1:
                inlay((0,-.053,.062),.256,.378,'gun',.094,.022)
                inlay((0,-.104,.071),.194,.312,'screen',.031,.018)
                for i in range(3):
                    x=-.06+i*.06
                    for j in range([6,8,4][i]):
                        box((x,-.122,-.021+j*.026),(.032,.005,.021),'phosphor' if i else 'dial')
                label((0,-.126,-.062),'SEPARATOR',.028,'ivory')
                for i in (-1,1):
                    connector((.056*i,-.03,-.175),(.056*i,-.097,-.175),.039)
                    bolt((.056*i,-.101,-.175),.021,'Y','gun',True)
            else:
                grill((0,-.057,.125),.209,.169,count=5)
                connector((0,-.051,-.119),(0,-.163,-.119),.066)
                cyl((0,-.132,-.119),(0,-.175,-.119),.051,'brass',.005)
                grab((0,-.171,-.119),.176,.012,'gold',True)
            for j in range(3):
                x=-.099+.101*j
                pipe([(x,.019,-.187),(x,-.011,-.447),(-.218,-.011,-.507),(-.24,-.011,-.643),(-.031,.142,-.819)],.018,'gasket',.067)
        else:
            cable_ladder((.143,.042,-.316),(.143,.042,.291),.014,3,(.037,0,0))
            for z in (-.259,.125,.263):
                plate((.175,.048,z),.141,.047,'titan',.109,.012)
    for j in range(2):
        x=.548+.106*j
        # Supply and return lines flare into the mounting foot.
        pipe([(x,-.532,.113),(x,-.532,-.147),(x+.773,-.535,-.147)],.043,'gun',.081)
        connector((x,-.532,-.061),(x,-.532,.102),.071)
    for j in range(6):
        x=.469+j*.103
        bolt((x,-.253,.017),.014,'Y','metal',True)
    for z in (1.072,1.34):
        t=-1.491+z*.147
        for i in range(3):
            y=.589+.833*i
            with space((2.264+1.347*sin(t),y,1.22+1.347*cos(t)),(0,t,0)):
                panel((0,0,.018),.135,.236,.044,.023,'titan',.006,'Z')
                fasteners(.081,.17,.041,.013,'Z','metal',True)
    # low jacket drain elbows
    for i in range(4):
        x=.596+.053*i;z=(.463,.684,.927,1.13)[i]-.206
        for y in (.197,2.803):
            cyl((x,y,z-.021),(x,y,z+.073),.074,'trim',.005)
            box((x+.13,y,z-.042),(.383,.177,.108),'metal',.009)
            bolt((x-.062,y-.094,z-.043),.014,'Y','gun',True)
    for j in range(3):
        y=.521+j*.918
        box((.961,y,.009),(.725,.906,.289),'navy',.009)
        with space((.592,y,.164),(0,0,-pi/2)):
            inlay((0,0,0),.831,.253,'trim',.084,.041)
            for x in (-.283,.301):
                plate((x,-.05,-.053),.138,.268,'titan',.061,.015)
                for v in (.022,-.13):bolt((x,-.088,v),.018,'Y','metal',True)
            grill((0,-.037,.005),.314,.112,count=3)
    # Different junctions on the bank to the right
    if which in (1,2):
        with space((.468,1.416,.862),(0,0,-pi/2)):
            if which==1:
                plate((0,0,0),.432,.604,'navy',.142,.033)
                plate((0,-.076,.114),.349,.308,'trim',.057)
                grill((0,-.112,.124),.233,.14,count=4)
                label((0,-.078,-.121),'B  /  02',.048,'white')
            else:
                panel((0,0,.113),.528,.834,.179,.034,'gun',.015)
                case((0,-.033,.177),.44,.539,.216,'ivory')
            for x in (-.109,.113):conduit((x,0,-.312),(x,0,-.782),.033,'gasket',.103)
def upper_detail(y):
    # Transverse box beam with buttress, uninterrupted bolts and return loom
    for v in (-1.203,1.32):
        box((2.294,y+v,2.971),(2.918,.179,.162),'blue',.011)
        for x in (.898,3.711):
            beam((x,y+v,2.954),(x+.38*(1 if x<1 else -1),y+v,3.17),.163,.152,'titan',.009)
            plate((x,y+v-.086,3.003),.163,.223,'blue',.051,.023)
            for z in (2.939,3.065):bolt((x,y+v-.116,z),.019,'Y','metal')
    cable_ladder((1.146,y-1.5,2.993),(1.146,y+1.5,2.993),.027,3,(.074,0,0))
    for i in (0,1):
        v=y-.819+1.531*i
        plate((1.472,v,4.719),.317,.586,'trim',.183,.024)
        box((1.314,v,4.639),(.149,.097,1.179),'trim',.018)
        for z in (4.187,4.495,4.845):
            conduit((1.28,v,z),(1.28,v,z+.242),.032,'titan',.2)
            box((1.52,v,z+.118),(.496,.064,.09),'metal',.007)
            bolt((1.279,v-.05,z+.118),.012,'Y')
    panel((1.66,y,3.37),1.012,.781,.217,.038,'trim',.014,'Z')
    box((-1.828,y,5.232),(.593,1.292,.571),'gun',.025)
    box((.28,y,5.478),(.397,1.41,.199),'trim',.008)
    for x in (-1.516,-2.144):
        conduit((x,y-1.5,4.881),(x,y+1.5,4.881),.048,'titan',.419)
    for j in (-1,1):
        box((-.506,y+j*1.357,5.22),(5.775,.201,.295),'navy',.014)
        for i in range(6):
            x=-2.762+i*.602
            bolt((x,y+j*1.357-.107,5.222),.034,'Y','metal',True)
