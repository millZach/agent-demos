"""Port and starboard fairings. Inboard return sits one step forward of the lip.
All stations, including both terminals and their frames, use the same hull axes.
"""
from plating import *
import kit
from interior import conduit
from shading import Nodes

def edge_stock():
    for k,src,metal,spec,rough in [('oxblue','navy',.17,.24,.56),('deckcoat','blue',.14,.21,.59),('alloy','pale',.29,.32,.48)]:
        a=materials[k]=materials[src].copy();a.name=k
        g=Nodes(a);g.set(g.p,'Metallic',metal);g.set(g.p,'Specular IOR Level',spec)
        socket=g.p.inputs['Roughness']
        g.set(g.p,'Roughness',g.mix(socket.links[0].from_socket,(rough,)*3+(1,),.812))
    a=materials['keelcoat']=materials['slate'].copy()
    a.name='keelcoat'
    g=Nodes(a);g.set(g.p,'Metallic',.047);g.set(g.p,'Specular IOR Level',.049)
    g.set(g.p,'Roughness',.71)
    mat('land','897E70',.76,.29)
    mat('edgecap','BCB5A3',.81,.246)
def trim_panel(q,points,k,d,band=False):
    # A lapped armour sheet with a broken edge. Each perimeter segment rests
    # on the underlying bilinear facet, including the stepped dovetail.
    n=(q[2]-q[0]).cross(q[3]-q[1]).normalized()
    def at(u,v,t=d):return uv(*q,u,v)+n*t
    p=[at(*a) for a in points]
    loft([[x-n*(.29+d) for x in p],p],k,.036)
    for i,(a,b) in enumerate(zip(p,p[1:]+p[:1])):
        if (b-a).length<1.6:continue
        for t in (.09,.21,.78,.89):
            x=a.lerp(b,t)+(sum(p,V())/len(p)-a.lerp(b,t)).normalized()*.165
            cyl(x-n*.116,x+n*.038,.063,'gun',.009,n=8)
            if t<.13:cyl(x,x+n*.056,.039,'land',n=6)
        if band and i in (0,1):
            beam(a.lerp(b,.083),a.lerp(b,.961),.089,.057,'land',.012)
def pod():
    # Crown, upper arris, chine, drip edge, underside, inside return, ridge.
    # Cross-sections are raked individually. The lowest lip extends past
    # the recess while the top ridge steps back from the aft corner.
    stations=[
    [(-100,32,12.97),(-99.6,37.2,12.29),(-102.7,40.73,8.31),(-101.4,39.93,6.85),(-100.2,32,6.29),(-101.09,23.423,8.52),(-103,22.76,10.76),(-101.52,26.7,12.85)],
    [(-96,32,13.25),(-96.8,38.45,12.55),(-99.1,42.32,8.2),(-98.5,42.16,6.19),(-97.1,32,5.75),(-98.61,22.47,7.76),(-99.7,21.93,9.73),(-96.9,25.54,12.74)],
    [(-80.7,32,14),(-81.6,39.7,13.37),(-83.9,44,6.2),(-84,43.61,4.93),(-81,32,3.88),(-84.01,20.45,5.74),(-83.9,20.01,7.47),(-81.2,24.57,14.09)],
    [(-71.7,32,14.17),(-72.7,39.6,13.43),(-74.18,44.7,5.69),(-74.8,44.15,4.44),(-73,32,3.55),(-75.3,20.13,4.55),(-74.8,19.63,5.85),(-72.85,24.54,14.76)],
    [(-58.84,32,14.32),(-55.1,38.27,13.68),(-60.52,43.7,4.47),(-60.6,43.54,3.08),(-58,32,2.63),(-61,21.57,3.26),(-60.13,20.82,5.05),(-56.11,25.51,14.859)],
    [(-54.3,30,14.57),(-52.25,38.11,13.26),(-51.41,40.8,3.94),(-51.66,40.3,2.7),(-51.98,32,2.54),(-48.3,22.28,4.76),(-47.38,21.86,6.54),(-52.06,23.17,14.67)],
    [(-40.7,26,12.04),(-37.41,31,11.34),(-39.78,32.7,8.05),(-40.21,32,6.54),(-41.6,27,5.96),(-38.62,22.1,6.33),(-38,21,7.8),(-39.81,22.26,11.43)]]
    rows=[[V((x,-y,z)) for x,y,z in station] for station in stations]
    loft([[(x,-32+(y+32)*.981,8+(z-8)*.928) for x,y,z in row] for row in rows],'ink',.055)
    for i,(row,end) in enumerate(zip(rows,rows[1:])):
        for j in range(8):
            j1=(j+1)%8
            q=[row[j],row[j1],end[j1],end[j]]
            k=['deckcoat',['blue','navy','patina','navy','blue','navy'][i],'gun','ink','ink','gun','navy','oxblue'][j]
            off=.191+.049*sin(9.6*i+1.46*j)
            outer=j in (1,6)
            if j==6 and i in (2,4):k='blue'
            if j in (1,6) and i in (1,3):
                def local(u,v):return (u if j==1 else 1-u,v)
                seam=[(.007,.563),(.282,.546),(.352,.611),(.991,.614)] if i==1 else [(.007,.927),(.273,.741),(.311,.732),(.994,.344)]
                aft=[(.007,.004),(.993,.004)]+list(reversed(seam))
                fore=[(u,v+.008) for u,v in seam]+[(.993,.995),(.007,.995)]
                for idx,pattern in enumerate([aft,fore]):
                    poly=[local(*uv) for uv in pattern]
                    trim_panel(q,poly if j==1 else poly[::-1],k if not idx else 'oxblue' if i==1 else 'slate',off+idx*.109,i==1)
            else:
                qq=patch(q,.007,.993,.004,.996)
                n=rolled(qq,k,.556,off)
                if outer:seam_wash(qq,n,off,k,22+i+j,(q[3]-q[0]).length,8.)
            n=(q[2]-q[0]).cross(q[3]-q[1]).normalized()
            def at(u,v,d=.034):return uv(*q,u,v)+n*(off+d)
            if j in (0,7):
                u=.972 if j==0 else .026
                beam(at(u,.007),at(u,.994),.143,.106,'land' if (i+j)%3 else 'edgecap',.027)
                for t in (.12,.26,.83):
                    p=at(u,t)
                    with space(p,axes(q[3]-q[0],n)):
                        box((0,0,.013),(.311,.358,.199),'gun',.024)
                        bolt((0,.019,.12),.074,'Z','metal')
            if outer:
                u=.979 if j==1 else .021
                beam(at(u,.018),at(u,.983),.134,.165,'gun',.028)
                if i in (1,2,3,5):
                    for t in (.058,.937) if i!=1 else (.064,.128,.517):
                        for a in (.217,.672,.834):
                            p=at(a,t)
                            with space(p,axes(q[3]-q[0],n)):
                                panel((0,0,-.063),.482,.677,.248,.08,'trim',.023,'Z')
                                for b in (-.191,.191):bolt((.03,b,.061),.069,'Z','metal',True)
                    if i==2:
                        for t in (.041,.083,.812):
                            qq=patch(q,.018,.971,t,t+(.019 if t<.06 else .058))
                            rolled(qq,'land' if t==.083 else 'gun',.196,off+.033)
                if i==0:
                    for j2 in range(6):
                        a=.156+j2*.139
                        beam(at(a,.174),at(a,.814),.119,.121,'titan',.021)
            if j in (2,5):
                beam(at(.362,.009),at(.362,.993),.229,.217,'trim',.05)
                beam(at(.73,.044),at(.73,.971),.131,.086,'metal' if i in (0,2) else 'gun',.014)
    # Nested cutback inside the overhanging hood
    for i,k in enumerate(('gun','slate','trim')):
        h=6.38-i*.457
        slab((-100.461+i*.741,-32,h),[(-1.46,-6.63),(-1.46,6.8),(-.16,8.21),(2.46,7.41),(2.46,-7.11),(-.18,-8.097)],.57,k,.065,'Z')
    # Tapered underbody. The last structural ring sits several metres
    # back from the end of the upper cowl, with a rising heel below.
    loft([[(x+dx,-32+max(0,(x+58))*.396+w*y,z0+dz*(z1-z0)) for dx,y,dz in ((0,0,1),(0,-.92,1),(.12,-1,.57),(.83,-.91,.17),(1.75,-.65,0),(1.75,.63,0),(-.18,.94,.16),(-.92,1,.86),(-.71,.81,1))]
          for x,w,z0,z1 in [(-98.08,7.46,-3.01,6.61),(-92,9,-5.57,7.34),(-71,9,-7.49,6.13),(-57,8,-8.87,6.43),(-43,5.27,-8.8,6.991)]],'ink',.073)
    for y in (-38.34,-26.27):
        slab((0,y,0),[(-94,-3.91),(-92,-5.78),(-72,-7.52),(-58,-9),(-55,-6.41),(-80,-5.25)],3.37,'slate',.116)
def terminal():
    # The aft lattice meets the outer return. Individual ceramic
    # separators meet the forward rim without crossing either side lamp.
    with space((-99.506,-32,1.11),(0,.016,-.034)):
        for x,w,h,k in [(1.22,16.91,9.43,'gun'),(.624,15.63,8.75,'navy'),(.186,14.46,7.47,'titan'),(-.021,13.94,6.88,'ink')]:
            rim((x,0,0),w,h,1.138,.976,.561,k,.081,'X')
        panel((.326,0,.04),13.51,6.52,.68,.747,'ink',.062,'X')
        for z in (-2.19,-.752,.692,2.14):
            box((-.373,0,z),(.338,12.94,.799),'drive',.071)
            box((-.603,0,z-.708),(.541,13.48,.283),'trim',.04)
        for y in (-6.33,-4.283,-2.131,-.037,2.072,4.213,6.32):
            box((-.595,y,0),(.64,.253,6.42),'trim',.049)
            for z in (-2.774,0,2.772):
                box((-.921,y,z),(.373,.481,.314),'gun',.046)
                bolt((-1.137,y,z),.088,'X','titan')
        light((-3,0,-.16),(-1,0,0),239,6.31,(.31,.624,1),width=2.861)
    for x,y,z,s in [(-94.24,-42.42,1.069,1),(-97.99,-22.14,3.046,-1)]:
        with space((x,y,z),(0,0,0 if s==1 else pi)):
            panel((0,1.91,0),5.64,7.27,3.96,.843,'gun',.111)
            rim((0,-.161,0),5.39,6.88,.73,.78,.395,'navy',.061)
            rim((0,-.492,0),4.494,5.96,.489,.46,.234,'titan',.041)
            panel((0,-.541,.071),4.086,5.31,.597,.611,'ink',.068)
            for hz in (-1.299,0,1.299):
                panel((0,-.934,hz),2.97,.682,.479,.163,'drive',.046)
                beam((-1.933,-1.11,hz-.658),(1.917,-1.11,hz-.658),.151,.128,'gun',.031)
            for u in (-2.266,2.266):
                box((u,-.646,0),(.411,1.025,5.557),'trim',.072)
                for zz in (-2.29,-1.16,0,1.16,2.29):bolt((u,-1.186,zz),.093,'Y','metal',True)
                for j in range(2):
                    xx=u*1.183+j*.293
                    conduit((xx,-.329,-1.893),(xx,-.349,2.319),.126,'titan',1.46)
            for s2 in (-1,1):
                box((s2*1.768,-1.096,.0),(.128,.157,4.036),'metal',.023)
                box((s2*1.829,-1.217,.021),(.095,.213,3.675),'gun',.016)
            light((0,-2.22,.07),(0,0,0),249,1.74,(.37,.672,1),'POINT')
            light((2.58,-1.89,.343),(2,0,.59),188,1.33,(.32,.647,1),'POINT')
            # Segmented flanges and a heat-stained, milled return at the
            # aft end of each lamp, with light catching both inside edges.
            for h in (-2.234,2.236):
                for j in range(6):
                    p=(-1.441+.561*j,-1.068,h)
                    box(p,(.489,.384,.57),'titan',.049)
                    bolt((p[0],-1.277,h),.096,'Y','bright',True)
            for t in (-1,1):
                with space((t*2.6,-1.061,.18)):
                    panel((0,-.03,0),.457,5.48,1.006,.194,'navy',.051)
                    for zz in (-1.94,-1.57,.862,1.591,2.03):
                        box((0,-.611,zz),(.584,.424,.209),'metal',.027)
                    box((0,-.576,-.251),(.21,.443,1.469),'gun',.031)
                    cyl((0,-.889,-.846),(0,-.889,.417),.095,'titan',n=10)
            for a in (-1,1):
                panel((0,-.134,3.323*a),4.88,1.022,1.947,.214,'gun',.064)
                panel((0,-1.13,3.323*a),3.72,.529,.292,.115,'trim',.031)
                for j in range(9):box((-1.436+j*.361,-1.32,3.323*a),(.129,.129,.291),'titan',.014)
    for j in (0,1):
        with space((-95.3+3*j,-39.613,.321)):
            slab((0,0,0),[(-.54,-4),(.58,-3.13),(.572,3.55),(-.29,4.921),(-.88,4.57)],2.53,'navy',.089)
def dihedral():
    # Offset is taken up by the tapered root gussets. Deform the assembled
    # metalwork and its lights together so every strut joins the same skin.
    def lift(x,y,z):
        def ease(t):
            t=max(0.,min(1.,t));return t*t*(3-2*t)
        # Rising inboard chine below the finned heat return. Preserve the
        # terminal and the crown stations, plus both ends of the saddle.
        root=ease((-x-43)/32)*ease((abs(y)-13.)/7.5)
        chine=ease((x+98.26)/12.77)*ease((-x-52.9)/16)*ease((39-abs(y))/9.5)
        return root*((2.12 if y>0 else -.28)+chine*.397*max(0,4.97-z))
    for vs,*rest in kit.batches.values():
        for v in vs:
            if v.x<-43:v.z+=lift(v.x,v.y,v.z)
    for obj in kit.col.objects:
        if obj.type=='LIGHT' and -110<obj.location.x<-43:obj.location.z+=lift(*obj.location)


def signwriting():
    # Coats use the plate's physical coordinates, measured along the folded
    # upper edge and down the bevel. Hinges, latches and gaskets are unpainted.
    a=materials['registry']=materials['navy'].copy();a.name='registry'
    g=Nodes(a);p=g.p
    def base(label):return p.inputs[label].links[0].from_socket
    v=g.nn('TexCoord').outputs['Object']
    split=g.nn('SeparateXYZ');g.set(split,0,v)
    x,y,z=split.outputs
    mul=g.math
    def add(a,b):return mul(a,b,'ADD')
    def sub(a,b):return mul(a,b,'SUBTRACT')
    def low(a,b):return mul(a,b,'MINIMUM')
    def high(a,b):return mul(a,b,'MAXIMUM')
    def absolute(a):return mul(a,0,'ABSOLUTE')
    def pos(a):return mul(a,0,'GREATER_THAN')
    def slope(x,m,c):return add(mul(x,m),c)
    def band(x,mid,r):return pos(sub(r,absolute(sub(x,mid))))
    r=sub(absolute(y),z)
    rag=g.noise(v,14,4,.61,.226)
    peel=g.noise(g.vec(v,(1,.35,.238)),5,5,.666,.343)
    long=g.noise(g.vec(v,(1,.07,.08)),2.1,5,.641,.131)
    surface=g.mix(peel,rag,.49)
    flake=g.ramp(surface,[(.391,.092),(.502,.569),(.61,.98)])
    err=mul(sub(g.mix(surface,long,.338),.5),.49)
    xx=add(x,err);rr=add(r,err)
    # Fold, trailing lance and undercut meet on the same paint boundary
    left=low(slope(rr,1.67,9.34),slope(rr,-1.293,19.43))
    point=low(slope(rr,1.138,26.64),slope(rr,-.676,33.093))
    heel=high(slope(xx,-1.535,43.34),slope(xx,-.212,16.863))
    dist=low(low(sub(xx,left),sub(point,xx)),low(sub(heel,rr),add(rr,2.641)))
    coat=pos(dist)
    # Stencil coordinates, including the gap in the centre of the zero.
    # Map on the rolled plate so the digits share paint thickness and wear.
    u=mul(sub(add(x,mul(err,.49)),22.611),.224)
    t=mul(sub(add(r,err),5.814),.151)
    def bevel(cx,cy,rx,ry,cut):
        U=absolute(sub(u,cx));T=absolute(sub(t,cy))
        return pos(low(low(sub(rx,U),sub(ry,T)),sub(rx+ry-cut,add(U,T))))
    zero=sub(bevel(-.337,0,.273,.5,.121),bevel(-.337,0,.102,.329,.041))
    zero=mul(zero,sub(1,band(u,-.337,.012)))
    nine=sub(bevel(.337,0,.273,.5,.121),bevel(.337,-.176,.102,.154,.052))
    nine=mul(nine,sub(1,high(mul(pos(sub(.431,u)),band(t,.209,.107)),mul(pos(sub(.206,u)),band(t,.292,.051)))))
    number=high(zero,nine)
    stripe=add(add(x,mul(rr,.02)),mul(err,.96))
    gold=high(band(stripe,4.031,.342),high(band(stripe,4.882,.123),band(stripe,15.339,.379)))
    gold=mul(gold,high(pos(sub(14.89,rr)),pos(sub(x,8.04))))
    gold=mul(gold,pos(add(rr,1.65)))
    breakage=g.noise(g.vec(v,(3.1,.318,.267)),1.97,4,.611,.169)
    gold=mul(gold,g.ramp(g.mix(breakage,surface,.397),[(.353,.071),(.479,.383),(.537,1.)]))
    gold=mul(gold,g.ramp(g.mix(surface,long,.46),[(.365,.0),(.418,.28),(.524,.85),(.609,1.)]))
    uvmap=g.nn('UVMap',uv_map='Seam')
    uvsep=g.nn('SeparateXYZ');g.set(uvsep,0,uvmap.outputs[0])
    edge=high(absolute(uvsep.outputs[0]),absolute(uvsep.outputs[1]))
    worn=g.ramp(edge,[(.619,.0),(.91,.213),(.993,.814)])
    scuff=g.ramp(surface,[(.576,.0),(.628,.475),(.697,.989)])
    dirt=high(mul(flake,worn),mul(scuff,.761))
    paint=g.mix(color('CFC7B9'),color('9C9A8E'),g.math(1,flake,'SUBTRACT'))
    paint=g.mix(paint,color('474A50'),number)
    paint=g.mix(paint,base('Base Color'),dirt)
    c=g.mix(base('Base Color'),paint,coat)
    c=g.mix(c,g.mix(color('8E693D'),color('AE8053'),long),mul(gold,sub(1,dirt)))
    c=g.mix(c,g.ramp(long,[(.289,.50),(.466,.93),(.63,1.1)]),.64,'MULTIPLY')
    oily=mul(worn,g.ramp(peel,[(.291,1.),(.549,.28),(.677,.073)]))
    c=g.mix(c,color('191919'),oily)
    g.set(p,'Base Color',c)
    rou=g.ramp(surface,[(.28,.322),(.55,.445),(.716,.615)])
    g.set(p,'Roughness',g.mix(base('Roughness'),rou,mul(coat,.682)))
    g.set(p,'Metallic',g.mix((.34,.34,.34,1),(.196,.196,.196,1),coat))


def surfaces():
    # The upper exposed paint is oxidised. Retain the machined edges' narrow
    # reflections while the deposits on large panels scatter low sunlight.
    for k,mix in (('oxblue',.884),('deckcoat',.97),('keelcoat',.931),('ink',.859),('registry',.58),('alloy',.52),('gun',.908),('titan',.725),('blue',.871),('navy',.519),('patina',.42),('slate',.416)):
        a=materials['orbit '+k]=materials[k].copy();a.name='orbit '+k
        g=Nodes(a)
        v=g.nn('TexCoord').outputs['Object']
        rough=g.noise(g.vec(v,(.337,1.02,1.1)),6.9,3,.66,.179)
        grain=g.noise(v,13.11,3,.576,.241)
        scrape=g.noise(g.vec(v,(1.,.227,.133)),3.5,5,.694,.347)
        rain=g.noise(g.vec(v,(.46,.121,.032)),1.66,4,.611,.136)
        score=g.ramp(g.mix(scrape,grain,.396),[(.583,.0),(.637,.184),(.743,.512)])
        fine=g.ramp(rough,[(.627,.0),(.676,.094),(.738,.302)])
        layer=g.ramp(rain,[(.271,.546),(.49,.97),(.67,1.274)])
        albedo=g.p.inputs['Base Color'].links[0].from_socket
        wash=g.mix(g.mix(albedo,layer,.744,'MULTIPLY'),color('937E68') if k not in ('registry','patina') else color('4A392B'),score)
        wash=g.mix(wash,color('A29683'),fine)
        if k in ('deckcoat','gun','oxblue','titan'):
            wash=g.mix(wash,(1.217,1.196,1.118,1),.82,'MULTIPLY')
        g.set(g.p,'Base Color',wash)
        n=g.nn('BsdfDiffuse')
        g.set(n,'Color',wash);g.set(n,'Roughness',.746)
        g.set(n,'Normal',g.p.inputs['Normal'].links[0].from_socket)
        mixnode=g.nn('MixShader')
        g.set(mixnode,0,mix);g.set(mixnode,1,g.p.outputs[0]);g.set(mixnode,2,n.outputs[0])
        g.set(g.t.nodes['Material Output'],0,mixnode.outputs[0])
    for ob in kit.col.objects:
        if ob.type!='MESH':continue
        for ix,m in enumerate(ob.data.materials):
            name='orbit '+m.name
            if name in materials:ob.data.materials[ix]=materials[name]

def sill():
    # Recessed root with a double-layer keel plate, folded rails above
    # it and four flexible return lines passing between the castings.
    for s in (-1,1):
        with space(scale=(1,s,1)):
            profile=[(-74.,-5.21),(-67.1,-7.121),(-45.83,-9.293),(-42.76,-8.646),(-51.57,-3.47),(-62.21,-2.78),(-72.63,-2.976)]
            for y,k,dx in [(-37.53,'gun',.73),(-38.68,'slate',.0)]:
                slab((dx,y,.02),profile,2.94,k,.165)
            q=[V(a) for a in [(-70.44,-40.37,-3.104),(-72.41,-40.242,-5.337),(-46.191,-38.572,-9.112),(-52.166,-39.868,-4.022)]]
            for i,(start,end,k) in enumerate(((.0,.21,'navy'),(.214,.657,'slate'),(.661,1.,'blue'))):
                qq=patch(q,.0,1,start,end)
                n=rolled(qq,k,.829,.216)
                seam_wash(qq,n,.211,k,i,8.,4.572)
                for u in (.169,.822):
                    for t in (.133,.698,.847):
                        p=uv(*qq,u,t)+n*.233
                        cyl(p-n*.21,p+n*.062,.117,'gun',.022,n=9)
            q=[V(a) for a in [(-70.44,-40.47,-2.97),(-71.65,-40.79,-3.671),(-52.307,-40.141,-5.191),(-53.29,-40.144,-4.)]]
            for v in (0,.321,.659):
                skin(patch(q,.0,1,v,v+.315),'patina',.297,.025,.064)
            for i in range(4):
                z=-1.81+.411*i
                pipe([(-58,-36,z),(-54,-37,z),(-51,-35,z),(-46,-31,z+.8),(-46,-25,z+1.1)],.162,'gun' if i!=2 else 'titan',.674)
                connector((-52.41,-36.06,z),(-51.997,-35.748,z),.219,'metal')
            light((-51.25,-44.37,-2.3),(-53,-38,-2.18),163,4.31,(.621,.754,.965),width=1.5)
            for j in (0,1,3):
                x=-54.861+j*.553
                box((x,-39.73,-1.613),(.379,1.919,.712),'gun',.058)
                box((x,-40.714,-1.644),(.246,.08,.082),'light',.017)
            beam((-60.6,-40.87,3.263),(-52.74,-39.465,3.104),.426,.384,'trim',.069)
            for x,y in [(-48.9,-32.13),(-50.983,-33.776)]:
                beam((x,y,-2.474),(x-.701,y,6.733),.774,1.881,'gun',.13)
            # Abraded ridges pick up the small angular source.
            for a,b in [((-14.004,-9.739,20.824),(-8,-9.738,20.58)),((7.286,-9.732,19.09),(12.36,-9.73,18.57)),((13.461,-9.71,18.487),(28.891,-9.686,14.972))]:
                beam(a,b,.131,.103,'edgecap',.031)


def knuckle():
    # Sloping heel fairing: the half-height strip finishes in a folded
    # diagonal over the lower services. Only the opening between two
    # spars exposes the cables behind it.
    for s in (-1,1):
        with space(scale=(1,s,1)):
            q=[V(a) for a in [(-68.5,-43.15,1.879),(-70.54,-42.078,-5.23),(-53.18,-41.232,-7.547),(-53.841,-41.927,1.051)]]
            n=rolled(q,'ink',3.36,.008)
            for u,v,k in [(.008,.329,'patina'),(.34,.981,'navy')]:
                for i,(a,b) in enumerate(((.003,.47),(.476,.676),(.683,.997))):
                    skin(patch(q,u,v,a,b),k,.434,.033,.176)
                    for f in (.09,.868):
                        p=uv(*q,u+.05,a+(b-a)*f)+n*.177
                        cyl(p-n*.221,p+n*.08,.087,'gun',.011,n=8)
            for i in (.079,.115,.136,.721,.747,.781,.797):
                beam(uv(*q,.016,i)+n*.217,uv(*q,.32,i)+n*.21,.132,.086,'gun' if i<.77 else 'land',.012)
            qq=[q[3],q[2],V((-42.81,-34.76,-8.701)),V((-46.73,-35.16,-4.332))]
            rolled(qq,'slate',3.791,.08)
            trim_panel(qq,[(.022,.021),(.956,.024),(.942,.979),(.461,.973)],'blue',.195)
            trim_panel(qq,[(.013,.046),(.439,.982),(.024,.982)],'gun',.173)
            for z in (.83,1.251):
                pipe([(-51,-37,z),(-49,-35,z),(-47,-34,z+.087),(-44,-31,z+1.12)],.182,'titan',.53)
            for j in range(4):
                x=-52.83+j*.729
                panel((x,-38.262+j*.446,.671),.666,.521,1.054,.071,'gun',.061)
                box((x,-38.838+j*.446,.677),(.313,.278,.073),'light' if j in (0,1) else 'metal',.012)
            for x in (-44.190,-46.21):
                beam((x,-31.67,-4.08),(x-.97,-33.191,4.97),.608,1.784,'slate',.047)
