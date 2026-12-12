"""Small assemblies, returns and fastenings seen in the travelling shots."""
from interior import *
from refine import *
def drive_returns():
    # Inboard faces. The return spine and split pipework bridge the gap
    # between the deep terminal casting and the roots of the side fairings.
    for s in (-1,1):
        with space(scale=(1,s,1)):
            with space((-83.3,-22.89,.39),(0,0,pi)):
                panel((0,.62,0),20.431,9.23,1.992,1.1,'ink',.072)
                for x,w in ((-7.22,3.32),(-3.09,4.583),(2.37,5.313),(7.436,4.167)):
                    with space((x,0,.471)):
                        panel((0,-.355,.0),w,6.456,.57,.538,'trim',.052)
                        panel((0,-.647,0),w-.473,5.78,.282,.491,'gun',.039)
                        for dz in (-2.53,2.377):
                            for m in (-1,1):bolt((m*(w*.5-.594),-.799,dz),.112,'Y','metal',True)
                        if x>0:
                            for i in range(5):
                                xx=-w*.314+i*w*.141
                                pipe([(xx,.31,2.42),(xx,-1.062,2.081),(xx,-1.062,-.281),(xx-.406,-1.062,-1.092),(xx-.422,-1.062,-2.07),(xx-.422,.16,-2.44)],.16,'titan' if i==0 else 'trim',.34)
                                connector((xx,-1.062,.48),(xx,-1.062,.92),.221,'gun')
                            box((-.118,-1.204,-1.177),(w*.873,.448,.361),'navy',.034)
                        else:
                            inlay((0,-.811,.66),w*.69,2.05,'ink',.314,.179)
                            for j in range(7):
                                box((0,-1.016,.016+j*.212),(w*.587,.308,.104),'titan',.011,(.34,0,0))
                            box((-.218,-.942,-1.41),(w*.649,.446,1.076),'navy',.061)
                            for u in range(3):box((-.643+.439*u,-1.181,-1.32),(.312,.102,.12),'light' if x< -4 else 'titan')
                    box((x+w*.5,-.862,.219),(.364,.836,8.003),'gun',.033)
                for i in range(3):
                    z=-3.398-i*.325
                    pipe([(-10,.331,z),(-8.56,-1.331,z),(8.768,-1.331,z),(11.2,-.165,z)],.153,'metal' if i==1 else 'trim',.691)
                    for xx in range(-8,9,3):connector((xx,-1.331,z),(xx+.339,-1.331,z),.189,'gun')
                # Rim lighting falls across the first three bays of structure.
                light((11.02,-3.723,.481),(6.29,-.591,0),431,4.56,(.281,.591,1),width=1.427)
            # Lip at the ventral split and survey spars.
            for x,w,y,z,theta in ((56.13,4.41,-18.98,-2.308,.102),(79.76,4.32,-12.87,-2.149,.371),(92.417,2.262,-7.149,-3.263,.433)):
                with space((x,y,z),(0,.034,theta)):
                    box((0,1.633,-.379),(w*.754,2.906,1.053),'gun',.043)
                    panel((0,.99,0),w,.613,2.173,.181,'titan',.06)
                    panel((.036,-.108,-.041),w*.848,.372,.221,.102,'ink',.022)
                    for j in range(3):
                        box((-.392+j*.327,-.227,.012),(.216,.096,.112),'light' if x<85 else 'brass',.016)
                    for xx in (-.347*w,.347*w):bolt((xx,-.211,0),.084,'Y','metal',True)
            for j in range(2):
                x=99.69+j*1.289;y=-1.512+.677*j
                beam((x,y,-10.038),(x+5.2,y,-11.292),.241,.253,'slate',.022)
                cyl((x+3.911,y,-10.985),(x+9.061-j*.65,y,-11.837),.058,'titan',n=10)
                connector((x+4.11,y,-11.014),(x+5.328,y,-11.223),.134,'gun')

def loom(a,b,r=.019,turns=12):
    a=V(a);b=V(b);d=(b-a).normalized()
    cyl(a,b,r*.91,'gasket',n=12)
    for j in range(turns):
        v=a.lerp(b,(j+.5)/turns)
        cyl(v-.129*(b-a)/turns,v+.129*(b-a)/turns,r*1.054,'trim',n=10)
    for p in [a,b]:connector(p-.711*r*d,p+.711*r*d,r*1.26,'titan')

def helm_accessories():
    # The handset is in a sprung cradle. The lead terminates below the switch deck.
    for sign in (-1,1):
        with space((sign*.568,.588,.745)):
            box((0,.091,.033),(.159,.196,.221),'trim',.017)
            plate((0,-.021,.023),.132,.189,'metal',.031,.017)
            inlay((0,-.041,.019),.106,.13,'gun',.019,.012)
            for v in (-.032,.031):
                bolt((v,-.045,.058),.009,'Y','chrome',True)
            label((0,-.052,.003),'AUX    PTT' if sign>0 else 'COMM',.016,'ivory')
            connector((0,-.039,-.037),(0,-.088,-.037),.029)
            pipe([(0,-.048,-.034),(0,-.105,-.034),(0,-.123,-.104),(-.064*sign,-.103,-.13),(-.096*sign,-.051,-.105),(-.096*sign,.223,-.098)],.009,'gasket',.04)
        with space((sign*.281,.613,.538)):
            plate((0,.053,0),.068,.158,'trim',.083,.007)
            box((0,.008,0),(.021,.032,.091),'titan',.005)
            for z in (-.057,.057):bolt((0,.01,z),.008,'Y','metal',True)
    with space((.53,.68,.957),(-.315,0,.11)):
        panel((0,0,0),.127,.245,.098,.024,'trim',.01)
        panel((0,-.054,0),.116,.233,.059,.024,'metal',.007)
        panel((0,-.083,.005),.099,.191,.038,.023,'gasket',.011)
        for z in (-.061,.062):
            panel((0,-.104,z),.105,.081,.04,.024,'trim',.009)
            for j in range(-2,3):box((0,-.127,z+.011*j),(.057,.007,.004),'ink',.001)
        for x in (-.058,.058):box((x,-.093,.006),(.018,.05,.038),'chrome',.003)
        connector((0,-.081,-.079),(0,-.081,-.152),.013)
        pipe([(0,-.081,-.127),(0,-.077,-.172),(.046,-.075,-.19)],.008,'rubber',.028)
        lead=[]
        for j in range(241):
            u=j/240; t=tau*u*16
            lead.append((.046+.354*u,-.075+.018*sin(t),-.209-.067*sin(pi*u)+.019*cos(t)))
        pipe(lead,.0056,'gasket',n=8)
        pipe([lead[-1],(.437,-.075,-.176),(.437,-.036,-.136),(.437,.071,-.137)],.007,'gasket',.039)
        connector((.437,-.015,-.138),(.437,.126,-.139),.017)
    # Engraved edge scales and deflected bolts on the monitor surrounds.
    with space((0,1.424,1.368),(-.19,0,0)):
        for c in [-.445,.446]:
            for s in (-1,1):
                x=c+.372*s
                for z in (-.132,.0,.132):
                    bolt((x,-.242,z),.006,'Y','metal',True)
                for z in (-.172,.17):
                    for i in range(4):
                        box((c+s*(.281+i*.014),-.27,z),(.009,.001,.002),'metal')
            for i in range(3):
                z=.074-i*.066
                box((c+.237,-.27,z-.033),(.161,.002,.0011),'titan')
            for j in range(8):
                for i in range(5):
                    x=c-.294+j*.059
                    z=-.106+.052*i
                    box((x,-.269,z),(.004,.001,.0016),'titan')
    light((1.446,.38,1.85),(.099,.793,.907),14.7,.471,(1,.73,.496),width=.059).visible_glossy=False

def casings():
    for j in range(3):
        y=j*3.05
        with space((0,y,0)):
            for n in range(2):
                x=.739+n*.065
                pipe([(x,.337,.21),(x,-.049,.24),(x-.155,-.256,.483),(x-.155,-.256,1.152),(x-.062,-.145,1.403),(1.143,-.145,1.484)],.031,'gasket',.121,12)
                loom((x-.155,-.256,.515),(x-.155,-.256,1.081),.035,27)
                connector((x-.155,-.256,.692),(x-.155,-.256,.75),.041,'metal')
            box((.614,-.161,.723),(.192,.176,.054),'titan',.005)
            for m,z in enumerate((.463,.684,.927,1.13)):
                x=.596+.053*m
                for yy in (.31,1.09,1.964,2.66):
                    rr=.0596 if m!=3 else .0426
                    cyl((x,yy-.011,z),(x,yy+.012,z),rr,'brass' if m in (1,2) else 'metal',.002,20)
                    cyl((x,yy+.017,z),(x,yy+.021,z),rr,'gun',n=18)
            for v in (.58,1.47,2.267):
                with space((.545,v,.795),(0,.19,-pi/2)):
                    for h in [-.231,.122]:
                        plate((0,-.019,h),.113,.105,'metal',.032,.008)
                        for x in [-.033,.033]:bolt((x,-.038,h),.012,'Y','gun',True)
                    for x in [-.044,.044]:box((x,-.026,-.046),(.009,.009,.117),'gun',.002)
            if not j:
                for z in (.491,.571):
                    connector((.898,-.537,z),(.898,-.537,z+.044),.055,'copper')
    # Expansion clamps bear directly on the upper pipe runs.
    for j in range(4):
        z=4.98-j*.287; x=-.156+j*.34
        r=.141 if j<2 else .124
        for dx in (1.046+j*.178,1.632):
            if dx>1.576:continue
            cyl((dx-.032,9.829,z),(dx+.031,9.829,z),r*1.05,'metal',.004,24)
        for zz in (3.112,3.463):
            cyl((x,9.829,zz),(x,9.829,zz+.019),r*1.053,'metal',.003,24)
    with space((-.952,10.084,3.473)):
        case((0,.118,0),.419,.627,.286,'bone')
        plate((0,.363,0),.496,.807,'trim',.193,.061)
        for i in (-1,1):
            loom((.101*i,.104,-.612),(.101*i,.104,-.308),.034,17)
            pipe([(.101*i,.104,-.522),(.101*i,.104,-.71),(.101*i,.369,-.71)],.031,'gun',.102)
    light((.154,8.748,4.898),(.23,9.833,4.254),16.2,1.22,(.71,.831,1),width=.138)

def tender_trim(q,n,j,i):
    # Follow the local corners of each formed skin with small rivets,
    # joggled lap joints and quarter-turn access catches.
    def pos(u,v):return uv(*q,u,v)+n*.0365
    for u in (.064,.926):
        start=pos(u,.03);end=pos(u,.96)
        cnt=round((start-end).length/.129)
        if cnt<4:continue
        for k in range(1,cnt):
            p=pos(u,k/cnt)
            cyl(p-.0021*n,p+.0028*n,.0084,'titan',n=8)
            cyl(p,p+.0036*n,.0038,'gun',n=6)
    if j in (9,2,6) and i in (0,2,3,4):
        v=pos(.27,.937)-pos(.27,.066)
        if v.length<.33:return
        for x in (.175,.825):
            p=pos(x,.784)
            with space(p,axes(v,n)):
                panel((0,0,-.002),.096,.059,.019,.012,'titan',.003,'Z')
                panel((0,0,.011),.074,.041,.011,.008,'gun',.002,'Z')
                box((0,.006,.018),(.039,.011,.008),'metal',.002)
def tender_glass(q):
    # Black elastomeric gaskets seated inside the canopy retainer
    q=list(map(V,q));norm=(q[2]-q[0]).cross(q[3]-q[1]).normalized()
    for u,v in zip(q,q[1:]+q[:1]):
        d=(v-u).normalized();m=norm.cross(d)
        p=u+m*.044+norm*.006;r=v+m*.044+norm*.006
        cyl(p+.012*d,r-.012*d,.012,'gasket',n=8)
        cyl(u+.023*norm+.024*d,v+.023*norm-.024*d,.021,'titan',n=8)
        cnt=max(3,ceil((r-p).length/.19))
        for j in range(cnt):
            b=u.lerp(v,(j+.5)/cnt)+norm*.041
            cyl(b-.007*norm,b+.006*norm,.0127,'chrome',n=7)
            cyl(b+.005*norm,b+.007*norm,.0064,'gasket',n=6)
def deck_hardware():
    with space((3.697,-9.79,0),(0,0,.323)):
        for z in (1.58,3.41):
            for off in (-.067,.067):
                bolt((-1.267,-.494,z+off),.023,'Y','chrome',True)
        for j in range(3):
            z=2.264+j*.073
            cyl((-1.216,-.658,z),(-1.216,-.658,z+.022),.053,'brass',.003,20)
    for v in (-1,1):
        with space(scale=(v,1,1)):
            for idx,y in enumerate((-4.766,-2.92,-.417,1.668,3.601,5.672,7.404)):
                # inspection ports set into the docking rails
                for x in (1.538,2.37):
                    panel((x,y,.054),.109,.423,.018,.012,'gun',.004,'Z')
                    for yy in (-.16,.16):bolt((x,y+yy,.061),.016,'Z','chrome',True)
                    for i in range(4):box((x,y-.064+i*.046,.064),(.076,.018,.008),'titan',.002)
            for y in [-3.514,.032,3.584]:
                for xx in [1.267,1.364,1.461]:
                    panel((xx,y,.044),.073,.463,.012,.012,'deck',.003,'Z')
                    for j in [-.19,.19]:bolt((xx,y+j,.05),.009,'Z','titan')
            for x in (2.681,3.309):
                for y in (-4.381,-1.627,.816,3.958,6.518):
                    panel((x,y,.012),.257,.16,.023,.031,'metal',.004,'Z')
                    panel((x,y,.022),.223,.117,.012,.022,'gasket',.002,'Z')
                    for j in (-1,1):bolt((x+j*.097,y,.029),.011,'Z','titan')
                    pipe([(x-.064,y,.027),(x-.051,y-.016,.061),(x+.051,y-.016,.061),(x+.064,y,.027)],.012,'chrome',.028,n=10)
    # Light skims the scratched wear strip in front of the docking shock mounts
    light((-.455,-3.405,.967),(.688,-4.714,0),22,.624,(1,.637,.377),width=.066).visible_glossy=False
    light((-.961,-1.811,1.924),(-3.557,-5.031,.053),13.2,.857,(1,.672,.456),width=.106).visible_glossy=False
