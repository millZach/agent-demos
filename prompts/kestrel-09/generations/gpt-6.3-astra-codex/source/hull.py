from kit import *
from plating import *
import fairing
from projection import basis
def matchcam(cam):
    pose(cam,V(basis(15,21,11)[2])*695,(0,0,0),7.43*695*36/1672,11,-16/1672,-44.5/1672)
def lightship():
    sun=light((68,112,62),(0,0,0),3.49,.128,(1,.912,.829),'SUN')
    light((-77,-114,3),(0,0,0),.324,.276,(.772,.821,1),"SUN")
    light((-40,-70,120),(0,0,0),.826,.49,(.71,.79,1),'SUN')
    light((30,122,36),(0,0,0),127800,96,(1,.91,.8),width=34)
    light((-36,124,88),(0,0,0),52670,67,(.916,.96,1),width=14)
    light((-106,-66,59),(-69,-27,4),5347,27,(.796,.851,1),width=6)
    light((36,111,55),(0,0,1),.887,.035,(1,.912,.79),'SUN')
    return sun
def hull(detail=False):
    group('01   ORBIT')
    sun=lightship()
    fairing.edge_stock()
    fairing.signwriting()
    def shell(profiles,ks,shade='gun',symmetric=True,spine=False):
        rows=[]
        for x,*row in profiles:
            near=[V((x,-y,z)) for y,z in row]
            rows.append(near+([V((x,y,z)) for y,z in row[-2:0:-1]] if symmetric else []))
        backbone=[[(x,y*.991,z*.963) for x,y,z in row] for row in rows]
        if rows[0][0].z<0:
            # On the projecting lower blade the structural core lies below
            # the armour. Shrink it about the local keel, including the tip.
            for j,row in enumerate(rows):
                z0=(max(v.z for v in row)+min(v.z for v in row))*.5
                backbone[j]=[(x,y*.983,z0+.881*(z-z0)) for x,y,z in row]
        if spine:
            count=len(rows[0])
            faces=[]
            for j in range(len(rows)-1):
                for h in range(count):
                    if h==2 and -30<=rows[j][0].x<-12.3:continue
                    u=j*count+h;v=j*count+(h+1)%count
                    faces.append((u,v,v+count,u+count))
            batch(sum(backbone,[]),faces,shade,.048)
        else:loft(backbone,shade,.048)
        for i,(a,c) in enumerate(zip(rows,rows[1:])):
            for j in range(len(a)):
                side=min(j,len(a)-j-1) if symmetric else j
                if side>=len(ks):continue
                spec=ks[side];k=spec[i] if isinstance(spec,list) else spec
                if k is None:continue
                l=(j+1)%len(a)
                q=[a[j],a[l],c[l],c[j]]
                if detail:armor(q,k,i,side)
                else:skin(patch(q,.005,.995,.003,.997),k,.27,.025,.17)
    # Travelling spine and stern outriggers
    shell([(x,(0,t),(w*.56,t-.9),(w,t-5),(w,-7),(w*.6,z),(0,z-.3)) for x,w,t,z in [(-71,6,4,-4),(-57,12,9,-7.8),(-43,17,10,-9),(-29.81,17.71,10,-11.79),(-24,18,10,-13),(-12.24,18.55,9.5,-14.35),(-4,19,9,-15),(14,18,10,-16),(44,15,5,-13),(77,7,1,-11)]],['titan','slate',None,'slate','gun'],'ink',spine=True)
    # upper centre deck
    shell([(x,(0,h),(w*.74,h-.3),(w,h-3.3),(w*.88,b),(0,b)) for x,w,h,b in [(-56,6,13,3),(-48,12,18,6),(-24,14,18.6,11),(3,14,17,11),(27,13,14,8),(47,11,11,5),(69,6,5,1)]],['gun','navy','gun'],'ink')
    # angular shoulders
    shell([(x,(0,h),(u,h-1),(w,z),(w-.6,b),(0,b)) for x,u,w,h,z,b in [(-49,11,27,15,12.4,11),(-28,14,28,17.6,12.6,10),(-8,15,27,18,5.5,4.4),(6,15,25,17.9,6.8,5),(18.68,14,24.8,16.3,7.5,5.8),(30,13,24,14.6,7,5.6),(46,11,21,12,5.5,4),(66,9,17,7.6,2.8,1.5),(86,5,10,2.6,.7,-.6),(100,1.2,2,-.6,-1.5,-2.2)]],
          ['oxblue',['slate','blue','blue','navy','navy','navy','blue','navy','navy'],'slate','ink'],'gun')
    # flank
    shell([(x,(0,h),(w-.1,h),(w,b+1.3),(w-2,b),(0,b)) for x,w,h,b in [(-3,24.8,6,-5.6),(16,24.5,7.3,-5.6),(29,23.4,7.3,-4.5),(40,22.9,7,-4),(60,19,5,-1),(78,13,2,-1),(96,3,.1,-1.9)]], [None,['bone','slate','navy','navy','slate','navy'],'gun','ink'],'ink')
    # Undercut of bow
    shell([(x,(0,h),(w,h-.1),(w*.89,b),(0,b)) for x,w,h,b in [(22,20,4,-8),(56,18,1,-6),(76,13,1,-6),(94,3,-1.3,-5.61)]],[], 'black')
    shell([(x,(0,h),(w-min(.3,w*.18),h),(w,h-min(2.7,.32*(h-b))),(w*.71,b+min(.4,.19*(h-b))),(0,b)) for x,w,h,b in [(-42,19,-6,-9),(-28,23,-6,-11),(-6,24,-6,-13),(0,23,-6,-17),(15,23,-6,-17),(37,22,-5.2,-14.8),(51,20,-3.5,-13.3),(75,15,-2.1,-11.9),(93,7.24,-4.07,-10.79),(101.3,3.67,-6.29,-10.38),(107,.79,-8.475,-9.67)]],['keelcoat','titan','slate','gun'],'ink')
    for side in (1,-1):
        with space(scale=(1,side,1)):
            # exposed ventral longeron
            slab((0,-22,0),[(-43,-8),(-26,-11),(15,-9),(34,-7),(45,-6),(47,-3),(32,-3),(17,-5),(-22,-6),(-41,-5)],2.2,'slate',.11)
            # bifurcation
            slab((0,-20,0),[(-73,-2),(-52,-9),(-37,-5),(-29,9),(-54,10),(-66,6)],14,'ink',.3)
            fairing.pod()
            slab((0,-33,0),[(-73,-7),(-44,-9.5),(-41,-9),(-50,-2),(-66,2)],13,'navy',.16)
            fairing.terminal()
            # raised pods above bridge
            slab((0,-8.3,0),[(-17,17),(31,12),(29,15),(13,18.7),(6,19.3),(4,17),(-8,20.8),(-14,21)],3,'titan',.22)
            for j in range(3):cyl((100,-1+j*.6,-9.83),(109-j,-1+j*.6,-10.01),.075,'metal')
    if detail:
        fittings()
        spandrels()
        lower_runs()
        dorsal()
        from finishing import drive_returns
        drive_returns()
        fairing.sill()
        fairing.knuckle()
    fairing.dihedral()
    flush()
    fairing.surfaces()
    return sun
def armor(q,k,i,side):
    a,b,c,d=q
    w=((a-d).length+(b-c).length)*.5;h=((a-b).length+(d-c).length)*.5
    num=max(1,round(w/rnd.uniform(6.5,10)))
    shoulder=abs(b.y)>23.9 and b.z>=5.38 and -8<=b.x<=20 and side==1 and a.z>14
    upper=side==0 and k=='oxblue' and a.z>0
    cheek=side==1 and a.z>10.88 and abs(a.y)>10 and abs(b.y)>20 and -30<b.x<=46
    if shoulder or (cheek and i==5) or (upper and i in (2,3,4,5)):
        k='registry'
    if shoulder or cheek:num=1 if i in (2,4,6) else 2
    elif upper:num=1
    if cheek or upper:
        u=.009 if cheek else .981
        A=uv(*q,u,.008);D=uv(*q,u,.992)
        normal=(c-a).cross(d-b).normalized()
        beam(A+normal*.203,D+normal*.203,.174,.178,'land' if i%2 else 'metal',.033)
        if cheek:
            for start,end in ((.031,.166),(.583,.698),(.748,.839)):
                beam(A.lerp(D,start)+normal*.316,A.lerp(D,end)+normal*.316,.091,.074,'edgecap',.023)

    for j in range(num):
        qq=patch(q,.038/h,1-.038/h,(j+.044*num/w)/num,(j+1-.044*num/w)/num)
        if (shoulder or cheek) and num==2:
            if j==0:qq[2]=uv(*q,1-.038/h,.612-.044/w);qq[3]=uv(*q,.038/h,.428-.044/w)
            else:qq[1]=uv(*q,1-.038/h,.612+.044/w);qq[0]=uv(*q,.038/h,.428+.044/w)
        mid=uv(*qq,.5,.5)

        lift=.19 if shoulder else .18+.074*sin((i*12.3+j*31.63+side*.25)*2.61)
        flank=side==1 and k in ('bone','patina') and abs(b.y)>22 and b.z<0
        bowed=(side==1 and a.z>7 and abs(b.y)>6 and b.z>0 and b.x>25)
        if k=="bone" and (abs(b.y)>31 or flank):k="patina"
        n=rolled(qq,k,.49+lift,lift) if shoulder or bowed else skin(qq,k,.41+lift,.033,lift)
        if shoulder or flank or (bowed and h>5) or (b.x<-51 and abs(b.y)>31 and b.z>3):
            seam_wash(qq,n,lift,k,i+j,w/num,h)
        if flank or (bowed and h>5 and w/num>4 and (j+2*i)%3==1):
            armour_access(qq,n,lift,k,i,j,flank)
        if w>3 and h>2 and not shoulder and not bowed and abs((a-d).normalized().dot((b-c).normalized()))>.9985:
            skin(patch(q,.016/h,1-.016/h,(j+.016*num/w)/num,(j+1-.016*num/w)/num),'gasket',.268,.023,lift-.116)
        if (shoulder or (abs(b.y)>21 and a.z>5)) and w>6 and h>4:
            for v in (.012,.988):
                for aa,cc in [(.12,.29),(.46,.58),(.793,.886)]:
                    P=uv(*qq,aa,v)+n*(lift+.039)
                    Q=uv(*qq,cc,v)+n*(lift+.039)
                    beam(P-n*.033,Q-n*.033,.093,.086,'gun',.012)
                    for pos in [P,Q]:
                        cyl(pos-n*.052,pos+n*.031,.083,'titan',.008,8)
            for u in (.12,.37,.63,.817):
                p=uv(*qq,u,.046)+n*(lift+.026)
                with space(p,axes(d-a,n)):
                    box((0,0,0),(.091,.294,.088),'ink',.009)
                    box((.006,-.02,.031),(.043,.091,.054),'metal',.004)
                    for step in range(2):
                        box((.116+.082*step,0,.009),(.034,.152,.04),'titan')
        if shoulder:
            for edge in (.025,.973):
                p=uv(*qq,edge,.5)+n*.255
                with space(p,axes(qq[3]-qq[0],n)):
                    for j1 in range(4):
                        x=(j1-1.53)*1.22
                        panel((x,0,.02),.68,.21,.17,.047,'gun',.025,'Z')
                        for v in (-.22,.22):bolt((x+v,0,.116),.052,'Z','bright',True)
            if i==4:
                with space(uv(*qq,.618,.397)+n*.241,axes((1,.092,-.104),n)):
                    label((0,0,.02),'KESTREL    /    ORBITAL      0 9',.32,'gun',(-pi/2,0,0))
        if abs(b.y)>17 and a.z>2 and w>4 and not (shoulder and i==4):
            for u in (.1,.83):
                v=.07 if rnd.random()>.5 else .93
                p=uv(*qq,u,v)+n*.239
                with space(p,axes(d-a,n)):
                    box((0,0,.032),(.54,.75,.131),'gun',.04)
                    for off in (-.19,.19):
                        bolt((.01,off,.1),.085,'Z','metal',True)
                    for t in range(4):
                        box((.53+t*.065,.2,.055),(.035,.33,.085),'bone' if t else 'brass')
        if w<2 or h<1.2:continue
        for u in (.06,.94):
            for v in (.077,.923):
                if rnd.random()<.25:continue
                p=uv(*qq,u,v)+n*(lift+.012)
                with space(p,axes(d-a,n)):
                    bolt((0,0,0),rnd.uniform(.069,.118),'Z',rnd.choice(['metal','gun','brass']))
                    if rnd.random()<.39:box((.19,.018,.02),(.57,.28,.061),'gun',.02)
        if h>3 and not (shoulder and i==4):
            size=min(w/num,h)
            u=rnd.choice([.2,.76])
            p=uv(*qq,u,rnd.uniform(.28,.69))+n*(lift+.019)
            with space(p,axes(d-a,n)):
                if rnd.random()<.54:
                    panel((0,0,.003),size*.27,size*.173,.081,.086,'ink',.014,'Z')
                    panel((0,0,.054),size*.247,size*.15,.05,.075,rnd.choice([k,'gun','titan']),.009,'Z')
                    for v in range(4):box((size*(.06-v*.026),0,.084),(.033,size*.091,.017),'ink')
                for f in range(rnd.randint(1,4)):
                    box((-.45+f*.102,.28,.012),(.062,.21,.027),rnd.choice(['brass','gun','bone']))
def fittings():
    # stern rings, cable trays, service plates and heat exchangers
    for side in (1,-1):
        with space(scale=(1,side,1)):
            for x0,x1,y,z0,z1 in [(-94,-71,-41.12,-4.55,5),(-70,-52,-39.7,-5.1,2.8),(-46,-30,-18.7,-5.5,9.6),(-12,-4,-20,-5,4.29),(-30,-12,-20,4.62,10.73),(-65,-42,-17,9,12),(-47,-5,-14.1,11.8,14.6),(6,46,-13,10.8,12)]:
                h=z1-z0;w=x1-x0
                if z1<12:box(((x1+x0)/2,y+.73,(z1+z0)/2),(w,2,h),'ink',.11)
                n=ceil(w/3.3)
                for i in range(n):
                    x=x0+(i+.5)*w/n
                    for j in range(max(round(h/3.4),1)):
                        t=h/max(round(h/3.4),1);z=z0+(j+.5)*t
                        with space((x,y-rnd.uniform(.15,.84),z)):
                            panel((0,.53,0),w/n-.17,t-.28,1.4,.29,rnd.choice(['gun','slate','ink']),.074)
                            if (i+j)%4==0:
                                panel((0,-.18,0),w/n*.75,t*.55,.14,.11,'black',.024)
                                for a in range(5):box((0,-.27,(a-2)*t*.088),(w/n*.65,.11,.054),'gun')
                            else:
                                for a in (-1,1):
                                    box((a*w/n*.34,-.23,0),(.23,.35,t*.7),'titan',.037)
                                if i%3==0:
                                    for ch in (-.34,.03,.4):
                                        cyl((ch,-.409,-t*.376),(ch,-.409,t*.376),.134,'titan',.014,10)
                                elif j%2:
                                    panel((0,-.32,0),w/n*.46,t*.71,.326,.179,'gun',.036)
                                    for off in (-.26,.26):bolt((off,-.511,-.196),.081,'Y','metal')
                                else:
                                    inlay((0,-.302,.17),1.76,.429,'black',.411,.129)
                                    for l in (-1,0,1):
                                        box((l*.53,-.514,.17),(.301,.051,.081),'light' if i%4==1 else 'chrome')
                            if rnd.random()<.22:
                                for a in range(rnd.randint(1,3)):
                                    box((-.8+a*.59,-.28,t*.29),(.39,.16,.112),'light')
                for z in (z0,z1):
                    for a in (0,.31):
                        cyl((x0,y-.65,z+a),(x1,y-.65,z+a),.124,'gun' if a else 'titan',n=9)
                        for x in range(x0+1,x1,4):cyl((x,y-.65,z+a),(x+.24,y-.65,z+a),.185,'metal',n=9)
                for x in range(x0+2,x1,7):box((x,y-1,(z1+z0)*.5),(.4,.65,h+.05),'gun',.065)
            for x in (-69,-64,-58,-51,-46):
                if x<-56:
                    # Web joins each outer hinge to the centre spine below
                    # the level of the exposed roof. Fit a crosshead at both ends.
                    beam((x,-24.31,3.361),(x+2,-16,9.261),1.8,2.3,'slate',.115)
                    beam((x+2,-16,9.261),(x+5.83,-6.441,4.637),1.8,2.3,'gun',.115)
                    panel((x+2,-16,9.147),2.24,3.79,1.074,.424,'navy',.093,'Z')
                    for u in (-.613,.613):
                        for dy in (-.929,.929):bolt((x+2+u,-16+dy,9.728),.127,'Z','titan',True)
                else:beam((x,-21,3),(x+2,-16,13),1.8,2.3,'slate',.115)
                for i in range(3):
                    pipe([(x-3,-23,5+i*.77),(x+1,-23,5+i*.77),(x+1,-14,5+i*.77),(x+6,-14,5+i*.77)],.31,'titan',1.35,10)
            for x in (-93,-84,-75,-68):
                panel((x,-31,13.94 if x<-78 else 14.42),6.76,2,.48,.36,'gun',.06,'Z')
                for j in range(10):box((x-2.72+.59*j,-31,14.16 if x<-78 else 14.64),(.29,1.73,.094),'titan',.025)
            for x0,x1,y,z in [(-92,-70,-42,-1),(-70,-48,-40,1),(-47,-30,-20,2),(-46,-14,-19,8),(-8,28,-23,-7),(27,55,-19,-5),(-31,-14,-26,-6)]:
                for i in range(3):
                    z1=z+i*.39
                    cyl((x0,y,z1),(x1,y,z1),.104,['gun','titan','ink'][i],n=8)
                    for x in range(x0+1,x1,3):
                        cyl((x,y,z1),(x+.18,y,z1),.157,'titan',n=8)
                        if i==1:
                            box((x,y,z1),(.29,.52,2.35),'slate',.032)
                            for j in range(3):
                                box((x+.77+j*.42,y,z1+.78),(.24,.22,.096),'led' if (x+j)%7==0 else 'metal')
            # recessed bay and illuminated threshold
            if side==1:
                bay_front()
            else:
                panel((-21,-20,-.41),17.61,9.36,1.74,.79,'navy',.056)
                rim((-21,-21,-.41),17.3,9.09,.55,.68,.27,'gun',.057)
                for i in range(6):
                    panel((-28+2.8*i,-21.1,-.41),2.67,7.88,.341,.32,'trim',.032)
            flanks()
            # Keel service spine and running lights
            for j in range(13):
                x=-39+j*6
                z=-9.13-min((x+40)*.092,6.05)
                panel((x,-16.6,z),5.7,1.84,3,.48,'gun',.12)
                if j%3==1:box((x,-18.18,z),(.85,.22,.19),'light')
            for x in (47,60,75,89):
                y=-19+(x-48)*.29
                for j in range(3):box((x+.79*j,y,(-2 if x<75 else -4)),(.55,2.3,.14),'light')
            for x in (2,5,6):cyl((x,-18,-15),(x,-18,-19),.128,'metal')
            # Dorsal observation cupola and hull utilities
            for x,z in [(-41,18.3),(-28,18.6),(-17,18.6),(-5,18.1),(8,17),(19,16.6),(32,14.4),(43,12.2),(56,9.7)]:
                for j in range(4):
                    panel((x+1.14*j,-5,z-.17*j),1,3.3,.42,.16,rnd.choice(['gun','titan','slate']),.05,'Z')
                pipe([(x-4,-6,z-.3),(x-4,-9,z+.26),(x+3,-9,z-.44)],.12,'gun',.46)
            for x,z in [(-30,19),(7,18.7),(49,11.8)]:
                cyl((x,-7,z-.91),(x,-7,z+1.66),.62,'gun',.068)
                cyl((x,-7,z+1.6),(x,-7,z+4.08),.076,'metal')
                if x==7:
                    for y in (-7,-7.9):
                        cyl((x-4,y,z+3.37),(x+7,y,z+3.37),.055,'titan',n=8)
            for j in range(2):
                cyl((97,-1+j,-.72),(106+j,-1+j,-.86),.055,'titan',n=7)
    for z,r,k in [(17.1,4.18,'slate'),(17.81,3.79,'black'),(18.29,3.6,'titan')]:
        cyl((-3,0,z),(-3,0,z+1),r,k,.091,12,r*.87,False)
    for j in range(-2,3):box((-3+j*.92,-3.54,18.36),(.59,.48,.37),'glass',.05)
    # Stepped row of forward skylights
    for j in (-1,0,1):
        panel((30,j*3.15,14.16),2.91,.77,.58,.192,'ink',.042,'X')
        panel((30.31,j*3.15,14.18),2.57,.565,.19,.125,'glass',.027,'X')
def bay_front():
    # Cutout surrounds the 12.13 m outer collar at Y=-26.65 m.
    with space((-21,-26.71,-.565)):
        for y,w,h,d,c,t,k in [(.926,18.81,10.1,2.78,1.12,1.022,'slate'),(.852,17.82,9.44,2.539,.928,.517,'trim'),(.698,16.98,8.937,1.916,.844,.35,'gun'),(.627,16.238,8.615,1.423,.791,.173,'metal')]:
            rim((0,y,0),w,h,d,c,t,k,.038)
        for s in (-1,1):
            with space(scale=(s,1,1)):
                panel((6.859,.714,.118),1.997,8.13,1.522,.445,'gun',.073)
                for z in (-3.14,-1.78,.63,2.774):
                    plate_height=1.47 if z>.31 else .966
                    panel((6.103,-.183,z),.43,plate_height,.794,.087,'pale',.041)
                    for j in (-.3,.3):
                        bolt((6.09,-.577,z+j*plate_height),.076,'Y','metal',True)
                for i in range(3):
                    x=6.78+i*.259
                    pipe([(x+.29,.22,-3.689),(x+.23,-.332,-2.788),(x,-.368,-2.23),(x,-.368,2.841),(x,0,3.732)],.092,['titan','brass','gun'][i],.276)
                    for j in (-2.114,-.947,.638,1.873):
                        connector((x,-.365,j),(x,-.365,j+.286),.119,'metal')
                for z in (-2.85,-.327,2.284):
                    panel((7.681,-.34,z),.756,1.317,.558,.114,'trim',.035)
                    for zh in (z-.336,z+.336):
                        box((7.68,-.625,zh),(.53,.101,.161),'gasket',.015)
                        box((7.68,-.686,zh),(.331,.051,.057),'led' if z<1 else 'metal',.009)
                for z in (-3.31,3.35):
                    beam((5.15,-.127,copysign(4.067,z)),(5.97,-.121,z),.284,.556,'chrome',.035)
                for z in (-4.546,4.508):
                    beam((.011,-.369,z),(8.064,-.369,z),.394,.341,'navy',.048)
                    for j in range(5):
                        x=.873+j*1.492
                        panel((x,-.537,z),1.324,.602,.32,.107,'trim' if j in (1,2) else 'gun',.037)
                        for v in (-.497,.497):bolt((x+v,-.704,z),.066,'Y','metal',True)
                        box((x,-.708,z),(.62,.084,.143),'black',.021)
                        if j in (0,2,3):box((x,-.759,z),(.512,.046,.085),'light',.011)
        for i in (-4.55,-1.51,1.51,4.55):
            box((i,-.104,3.842),(1.89,.647,.29),'gun',.046)
            box((i,-.431,3.768),(1.129,.049,.106),'light',.018)
            light((i,.187,3.604),(i,1.31,-2.64),41,1.413,(1,.563,.274),width=.218)
        label((0,-.704,4.567),'B A Y     /     0 9',.243,'bone')
def flanks():
    # Longitudinal structural ledges, castellated coupling frames, and return lines.
    for x,y,z,length in [(-92,-42.34,.79,18.2),(-72,-41.32,1.596,11.79),(-49,-26.71,.273,16.31),(-11.484,-23.88,-.316,8.05)]:
        with space((x,y,z)):
            for ht in (-2.249,1.536):
                for j in range(3):
                    r=[.122,.09,.069][j]
                    pipe([(.1,1.76,ht-.44),(.441,-.231,ht),(.879,-.318,ht),(length*.667,-.318,ht),(length*.727,-.318,ht+.293),(length-.433,-.318,ht+.293),(length,1.316,ht+.293)],r,['gun','titan','brass'][j],.282,9)
                    ht+=r*2.61
                for i in range(ceil(length/2.33)):
                    u=.761+2.24*i
                    box((u,.661,ht-.37),(.166,2.083,1.227),'slate',.028)
                    box((u,-.498,ht-.37),(.256,.183,1.059),'trim',.052)
                    for d in (-.312,.31):bolt((u,-.601,ht-.37+d),.054,'Y','metal')
            for i in range(int(length/5)):
                u=2.061+5.1*i
                with space((u,-.39,0)):
                    panel((0,.681,0),3.399,1.758,1.84,.249,'gun',.051)
                    if i%2:
                        for s in (-1,1):
                            connector((-1.2,-.369,.333*s),(1.2,-.369,.333*s),.167,'titan')
                        box((.755,-.481,0),(.35,.348,1.638),'navy',.033)
                    else:
                        panel((0,-.316,0),2.78,1.287,.251,.258,'black',.036)
                        for off in (-.983,.978):bolt((off,-.469,0),.146,'Y','metal',True)
                        for off in (-.566,0,.566):
                            box((off,-.433,.226),(.382,.243,.118),'light',.014)
                            box((off,-.511,-.265),(.382,.156,.239),'titan',.022)
            for i in range(int(length/4)):
                u=2.762+i*4
                slab((u,.633,0),[(-.714,-3.611),(.178,-3.611),(.227,-.126),(.78,1.883),(.789,3.29),(-.388,3.18),(-.301,1.68),(-.735,.226)],1.037,'slate',.05)
                if x>-50:
                    for k in (-1.647,-.947,.697,1.128):bolt((u,-.216,k),.101,'Y','titan')
    # angled service wedges with recessed seals
    for x,y,z in [(-48,-29,4.32),(-36.3,-25.15,-3.619),(-6.547,-24.122,-3.534),(36,-22.37,-2.44)]:
        with space((x,y,z)):
            slab((0,.442,0),[(-5.85,-1.547),(1.862,-1.32),(4.35,-.267),(6.981,-.267),(7.54,.884),(-1.337,1.832),(-3.85,.73)],3.539,'navy',.102)
            slab((0,-1.336,.08),[(-4.84,-1.312),(1.331,-1.108),(3.011,-.222),(-.92,1.485),(-3.51,.383)],.201,'trim',.039)
            panel((4.19,-1.337,.516),4.77,.479,.328,.069,'black',.047)
            for off in (-1,0,1):
                box((4.14+off*.756,-1.529,.528),(.231,.072,.091),'led')
            screwline((-4.213,-1.45,-.923),(1.351,-1.45,-.755),7,.069,'titan')
    # Staggered top louvres
    for x,y,z in [(-43,-10,18.56),(-18,-11.213,18.43),(1.57,-12.4,16.62),(21.21,-10.883,15.81)]:
        with space((x,y,z),(0,.065,0)):
            panel((0,0,0),6.64,1.653,.691,.286,'gun',.086,'Z')
            panel((0,0,.313),6.051,1.351,.197,.212,'black',.033,'Z')
            for i in range(13):
                box((-2.612+i*.43,0,.456),(.137,1.23,.148),'titan',.034,(0,.52,0))
def spandrels():
    # High and low service channels surrounding the bay
    for x,sg in [(-32.78,-1),(-9.146,1)]:
        with space((x,-26.184,-.331),scale=(sg,1,1)):
            for z in (-2.322,2.376):
                beam((-.846,.283,z),(1.62,.437,z+copysign(.567,z)),.571,1.137,'slate',.071)
                box((1.624,.688,z+copysign(.568,z)),(.686,2.731,1.243),'gun',.069)
                bolt((1.633,-.71,z+copysign(.564,z)),.161,'Y','metal',True)
            for i in range(5):
                y=-.151+.051*i
                dx=.09+i*.183
                pipe([(-1.396,1.636,3.127-.184*i),(-1.104,y,3.12-.184*i),(dx,y,3.124-.184*i),(dx,y,1.05-.184*i),(-.279+dx,y,.636-.184*i),(-.279+dx,y,-1.802),(-.814,1.628,-2.298)],.073,'brass' if i==2 else 'titan',.28)
                for z in (-1.659,-.561):
                    connector((dx-.279,y,z),(dx-.279,y,z+.226),.084)
            for z in (-1.811,.12,2.456):
                panel((-.611,-.302,z),.439,.812,.92,.067,'trim',.026)
                panel((-.611,-.772,z),.267,.532,.088,.056,'gun',.016)
                for dz in (-.162,0,.162):box((-.61,-.828,z+dz),(.191,.045,.071),'led' if dz==0 else 'titan',.006)
            box((-.236,1.852,0),(3.432,2.776,7.275),'ink',.162)
    for k in range(4):
        p=-6.43+k*.329
        pipe([(-32,-24.41,p-.24),(-30.33,-26.159,p),(-22,-26.222,p),(-21,-25.921,p-.273),(-13,-25.921,p-.273),(-9,-22,p-.614)],.112,('gun','titan','ink','metal')[k],.382)
    for i in range(6):
        x=-29.423+3.163*i
        box((x,-25.456,-6.058),(.366,1.952,2.001),'trim',.036)
        bolt((x,-26.467,-6.484),.104,'Y','titan',True)
    for x,h,w in [(-34,9,9.54),(-26,7.782,5.382),(-20,6.94,5.782),(-15,5.852,3.141)]:
        # grouped ducts tuck into the upper bevel
        for i in range(3):
            z=h-i*.312
            pipe([(x-w*.5,-20.272,z),(x-w*.39,-24.409,z),(x+w*.39,-24.409,z),(x+w*.5,-20.272,z-.328)],.139,'titan' if i==1 else 'gun',.38)
            for dx in (-.194,.204):
                xx=x+w*dx
                connector((xx,-24.409,z),(xx+.29,-24.409,z),.154,'trim')
        for s in (-1,1):
            panel((x+s*w*.326,-23.789,h-.234),.39,1.494,1.869,.061,'slate',.024)
            for v in (-.437,.437):bolt((x+s*w*.326,-24.731,h-.256+v),.076,'Y','metal',True)
    # port side service spine includes spliced armoured joints
    for x in (-44.516,-39.187,-36.273):
        panel((x,-27.238,-.179),2.128,5.551,1.437,.375,'trim',.068)
        panel((x,-28.009,-.267),1.844,4.72,.31,.285,'gun',.047)
        for z in (1.147,-1.142):
            rim((x,-28.254,z),1.47,1.627,.161,.21,.081,'titan',.021)
            panel((x,-28.231,z),1.25,1.393,.181,.072,'slate',.026)
            for off in (-.412,.412):
                bolt((x+off,-28.337,z+.421),.096,'Y','metal',True)
            for j in range(4):box((x,-28.341,z-.516+j*.139),(.809,.082,.077),'gasket',.007)
    # long grazing highlights from reflected planet
    light((-12,-49,-2.21),(-22,-22,-1),1075,16,(.67,.771,1),width=7)
    light((-35,-32,1.854),(-35,-20,.416),98,4.254,(1,.618,.32),width=1.112)
    light((-12,-31,3.223),(-12,-22,4.616),66,3,(1,.615,.298),width=.418)
    for x in (-29.973,-12.03):
        light((x,-27.91,-.265),(x,-23,-.795),66,.384,(1,.538,.255),width=2.976)
    for xx in (-56,-37,-12,12,40):
        for y in (1.75,-1.75,3.4,-3.4):
            z=17.992-(max(xx,0)*.12)
            if xx<-52:z=13
            panel((xx,y,z+.283),5.582,1.341,.743,.129,'trim',.057,'Z')
            for j in range(5):
                bolt((xx+j-1.859,y,z+.671),.073,'Z','metal',True)
                box((xx+j-1.839,y+.34,z+.692),(.667,.118,.159),'gun',.021)
    # Sequenced shutter vanes in each nacelle.
    for s in (-1,1):
        with space(scale=(1,s,1)):
            for x in (-62.22,-51.3):
                for z in (.207,1.79):
                    box((x,-40.317,z),(3.924,.673,.96),'slate',.084)
                    box((x,-40.692,z),(3.603,.217,.439),'ink',.022)
                    for a in range(7):box((x-1.422+.472*a,-40.821,z),(.107,.121,.321),'metal',.012)
            for i in range(4):
                x=52.4+i*6.96
                y=-(19.16-i*1.411)
                with space((x,y,-.662),(0,.031,.191)):
                    panel((0,0,0),6.947,.884,.724,.167,'gun',.033)
                    panel((0,-.391,.002),5.68,.512,.282,.087,'black',.027)
                    for j in range(8):
                        box((-2.411+j*.687,-.584,.002),(.102,.13,.462),'trim',.024)
                    if i==1:
                        for j in range(4):box((-1.123+.582*j,-.567,.098),(.251,.089,.113),'light',.012)
