from kit import *
from shading import *
warm=(1,.601,.323)
day=(.55,.74,1.)
def cabin_mats():
    for spec in [('ivory','BCB4A5',.25,.42),('frost','DDDBD4',.18,.4),('deck','55535A',.54,.4),('trim','3C4755',.56,.35),('chrome','ADADAC',.87,.25),('foil','A6A1A0',.79,.35),('web','77654F',.08,.67),('weave','282628',.03,.62),('quilt','AFA294',.06,.67),('leather','383537',.09,.54),('visor','513E28',.83,.069),('gasket','161719',.15,.41),('dial','ECA74C',.2,.36,.391),('phosphor','8E997E',.2,.32,.287),('screen','121A18',.1,.22,.17),('signal','F18F35',0,.3,1.6)]:mat(*spec)
    surf(['ivory','frost','deck','trim','chrome','foil','gold','brass','copper','web','weave','quilt','leather','gasket','rubber','fabric'])
    a=mat('canopy','131D29',.42,.175)
    g=Nodes(a);mix=g.nn('MixShader')
    g.set(mix,0,.813);g.set(mix,1,g.p.outputs[0]);g.set(mix,2,g.nn('BsdfTransparent').outputs[0]);g.set(g.t.nodes['Material Output'],0,mix.outputs[0])
    a=mat('tread','302D2B',.28,.57);g=Nodes(a)
    v=g.nn('TexCoord').outputs['Object']
    vn=g.nn('TexVoronoi');g.set(vn,'Vector',g.vec(v,(1,1,0)));g.set(vn,'Scale',37);g.set(vn,'Randomness',0.)
    pattern=g.ramp(vn.outputs[0],[(.19,.92),(.31,.05)])
    grain=g.noise(v,136,3)
    g.bump(g.mix(pattern,grain,.23),.0028,.73)
    g.set(g.p,'Base Color',g.mix(g.ramp(grain,[(.24,'121313'),(.72,'464342')]),g.ramp(pattern,[(.1,.63),(.52,1.12),(.92,.91)]),1,'MULTIPLY'))
    wear=g.noise(g.vec(v,(3.1,.62,1)),3.7,5,.64,.407)
    patches=g.ramp(g.mix(wear,grain,.36),[(.32,.24),(.469,.05),(.597,.0)])
    old=g.p.inputs['Base Color'].links[0].from_socket
    g.set(g.p,'Base Color',g.mix(old,(.14,.112,.094,1),patches))
    g.set(g.p,'Roughness',g.mix(g.ramp(pattern,[(.2,.54),(.63,.366)]),g.ramp(wear,[(.327,.228),(.698,.643)]),.47))
def fasteners(w,h,y,r=.01,ax='Y',k='metal',deep=False):
    for i in (-w/2,w/2):
        for j in (-h/2,h/2):
            bolt((i,y,j) if ax=='Y' else (i,j,y),r,ax,k,deep)
def plate(p,w,h,k='trim',d=.036,c=.028,bolts=True,N=1):
    with space(p):
        panel((0,0,0),w,h,d,c,k,min(.005,d*.21),'Y',N)
        if bolts:
            r=min(.009,w*.043,h*.042)
            fasteners(w-5*r,h-5*r,-d/2,r)
def grill(p,w,h,ax='Y',count=9):
    with space(p,(pi/2,0,0) if ax=='Z' else (0,0,0)):
        panel((0,0,0),w,h,.04,.023,'gasket',.006)
        rim((0,-.022,0),w+.044,h+.044,.044,.03,.028,'titan',.005)
        for i in range(count):
            z=(i+.5)*h/count-h*.5
            box((0,-.032,z),(w-.016,.03,.27*h/count),'trim',.003,(.42,0,0))
        for i in (-.42,0,.42):box((i*w,-.045,0),(.011,.02,h-.014),'gun',.002)
def lamp(p,w,l,power,rot=(0,0,0),cool=False):
    # -Z emitting side
    with space(p,rot):
        panel((0,0,.052),w+.16,l+.13,.114,.055,'trim',.009,'Z',3)
        panel((0,0,.003),w+.09,l+.062,.06,.044,'metal',.006,'Z',3)
        panel((0,0,-.022),w+.031,l+.03,.039,.039,'gasket',.005,'Z',3)
        panel((0,0,-.039),w,l,.018,.035,'cold' if cool else 'light',.004,'Z',3)
        if power:light((0,0,-.055),(0,0,-1),power,w,day if cool else warm,width=l)
        for i in (-1,1):
            for j in (-.42,0,.42):
                cyl((i*(w*.5+.061),j*l,-.002),(i*(w*.5+.061),j*l,-.011),.009,'ink',n=8)
        for i in range(int(l*42)):
            box((0,i*.0238-l/2+.011,-.049),(.91*w,.0024,.002),'bone')
def conduit(a,end,r,k='gasket',gap=.72):
    a=V(a);v=V(end)-a;d=v.normalized()
    cyl(a,end,r,k,n=18)
    for i in range(ceil(v.length/gap)):
        b=a+d*(i*gap+.047)
        cyl(b-d*.026,b+d*.026,r*1.125,'titan',.003,14)
        cyl(b-d*.014,b+d*.014,r*1.154,'metal',n=16)
def console(p,w=.14,h=.28):
    with space(p):
        plate((0,0,0),w,h,'metal',.072,.012)
        panel((0,-.04,0),w*.76,h*.78,.047,.009,'gun',.005)
        for j in range(3):
            panel((0,-.067,(.25-j*.208)*h),w*.58,h*.125,.022,.005,['led','ink','titan'][j],.002)
        label((0,-.082,.033*h),'ACCESS',w*.129)
        cyl((0,-.059,-.283*h),(0,-.083,-.283*h),.085*w,'gold',.002,12)
def grab(p,h=.71,r=.019,k='gold',hor=False):
    with space(p,(0,pi/2,0) if hor else (0,0,0)):
        for i in (-h/2,h/2):
            plate((0,0,i),r*4.7,r*6.8,'brass',.024,.012)
            cyl((0,0,i),(0,-r*2,i),r*1.5,'titan',.003)
        pipe([(0,0,-h/2),(0,-r*5.3,-h/2),(0,-r*5.3,h/2),(0,0,h/2)],r,k,r*2.42,16)
def case(p,w,h,depth=.34,k='ivory'):
    with space(p):
        panel((0,0,0),w,h,depth,.045,k,.011)
        with space((0,-depth/2,0)):
            plate((0,-.012,0),w*.93,h*.87,k,.055,.026)
            for s in (-1,1):
                plate((s*w*.39,-.036,h*.212),.053,.116,'gun',.05,.009)
                box((s*w*.39,-.066,h*.207),(.029,.018,.075),'metal',.004)
                box((0,-.048,s*h*.25),(w*.46,.023,.018),'titan',.003)
            panel((0,-.048,0),w*.3,h*.22,.016,.01,'ink',.003)
            label((0,-.057,0),'C   48    •    09',min(w,h)*.048)
def handrail(p,length,height=.986,step=1.24):
    with space(p):
        for j in range(round(length/step)+1):
            x=length*j/round(length/step)
            box((x,0,.071),(.082,.069,.134),'gold',.008)
            box((x,0,.01),(.13,.104,.027),'gun',.004)
            cyl((x,0,.052),(x,0,height),.022,'gold',.004,n=12)
            for z in (height,.46):
                cyl((x,0,z-.051),(x,0,z),.029,'brass',n=12)
                bolt((x,-.031,z-.03),.009)
        for z,r in [(height,.026),(.46,.015)]:
            cyl((-.012,0,z),(length+.012,0,z),r,'gold',.004,16)
def hatch(y,x=0,closed=False):
    with space((x,y,1.14)):
        for v,w,h,d,c,t,k in [(.02,1.62,2.48,.33,.298,.21,'navy'),(-.148,1.39,2.26,.086,.24,.088,'trim'),(-.199,1.26,2.153,.064,.23,.042,'gasket'),(-.228,1.185,2.081,.046,.196,.033,'metal'),(-.238,1.124,2.024,.023,.162,.022,'ink')]:
            rim((0,v,0),w,h,d,c,t,k,.007,'Y',6)
        for s in (-1,1):
            with space((s*.66,-.19,0)):
                for z in (-.78,-.5,-.15,.11,.4,.79):
                    bolt((0,0,z),.014,'Y','metal',True)
                for z in (-.38,.66):
                    for i in (-1,1):box((.021*i,-.008,z),(.02,.007,.088),'bone',0,(0,.29,0))
        console((.672,-.211,.272),.127,.224)
        lamp((0,.21,1.042),.296,.08,3)
        if closed:
            panel((0,.015,0),1.18,2.1,.116,.19,'bone',.013,'Y',5)
            rim((0,-.046,0),.98,1.88,.024,.14,.021,'titan',.004,'Y',6)
            grill((0,-.075,.45),.413,.355)
            grab((-.394,-.09,0),.23,.016)
            plate((.163,-.07,-.5),.436,.27,'ivory')
            label((.163,-.092,-.5),'HOLD   /   02',.045,'gun')
        else:
            box((-.506,.02,.002),(.141,.166,2.089),'trim',.018)
        box((0,-.071,-1.096),(1,.41,.085),'metal',.014)
def platefloor(y0,y1,width,runner=True,z=0):
    box((0,(y0+y1)/2,z-.113),(width,y1-y0,.20),'gasket')
    for j in range(ceil((y1-y0)/.88)):
        y=y0+(j+.5)*.88
        panel((0,y,z-.018),width-.008,.876,.036,.028,'deck',.004,'Z')
        for side in (-1,1):
            for x in (.46,width*.486):
                for dy in (-.401,.401):bolt((side*x,y+dy,z),.009,'Z','titan')
        if runner:
            panel((0,y,z+.002),.796,.868,.019,.023,'tread',.004,'Z')
            for i in (-1,1):
                box((i*.412,y,z+.006),(.014,.876,.014),'metal',.003)
                panel((i*.527,y,z),.089,.18,.017,.013,'gun',.003,'Z')
                box((i*.527,y,z+.012),(.038,.127,.009),'black')
def wallpanels(y0,y1,x=0,height=2.43,rail=True):
    # wall along +Y, facing inwards to port
    with space((x,y0,0),(0,0,-pi/2)):
        w=y1-y0
        box((-w/2,.108,height/2),(w,.195,height),'gun')
        m=ceil(w/1.06);u=w/m
        for i in range(m):
            xx=-u*(i+.5)
            for z1,z2,k in [(.188,.857,'bone'),(.862,1.392,'ivory'),(1.396,1.692,'frost'),(1.697,height,'ivory')]:
                plate((xx,.004,(z1+z2)/2),u-.007,z2-z1,k,.045,.019)
                if z2-z1>.36:
                    panel((xx+.21*u,-.021,z2-.094),.06,.11,.01,.008,'titan',.002)
                    panel((xx+.21*u,-.03,z2-.094),.034,.069,.016,.004,'ink')
                    box((xx+.21*u,-.042,z2-.076),(.028,.018,.012),'metal',.002)
            panel((xx,-.004,.084),u-.005,.166,.065,.018,'trim',.004)
            if i%2==0:
                panel((xx,-.041,.088),.184,.094,.043,.017,'ink',.005)
                box((xx,-.066,.088),(.147,.014,.059),'light',.006)
                light((xx,-.087,.093),(xx,-.64,-.26),.82,.14,warm,width=.054)
        if rail:
            for i in range(m+1):
                xx=-w*i/m
                plate((xx,-.034,.968),.073,.16,'gold',.025,.017)
                cyl((xx,-.042,.993),(xx,-.128,.993),.023,'gold',.004)
                cyl((xx-.018,-.128,.993),(xx+.018,-.128,.993),.031,'gold',.003)
            cyl((-w,-.128,.993),(0,-.128,.993),.023,'gold',.003)
