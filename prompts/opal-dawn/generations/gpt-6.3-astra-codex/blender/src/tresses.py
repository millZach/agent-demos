"""Individually profiled, layered lavender locks with a jointed high ponytail."""
from atelier import *
from portrait import PLANES
from jewelry import *
from math import asin,atan
HAIR='05   /   Moonstone hair'
RIB='06   /   Nightfall bow'
ALABASTER='fce9ff'
DARK='5b3c7d'
LILAC='bb98d7'
SHINE='f3c9ed'
WHITE='fff6fc'
def arclength(points):
    cum=[0]
    for a,b in zip(points,points[1:]): cum.append(cum[-1]+(b-a).length)
    return [x/cum[-1] for x in cum]
def lock(m,coords,width,thick=.53,shine=.4,w='Head',twist=0.,phase=0.,n=None,ribs=14,
         guide=-Y,accents=True,secondary=False,flat=False):
    """A changing lenticular section, with tapered ends, a lit edge and a fine parting."""
    n=n or (len(coords)-1)*5
    p=path(coords,n);last=None;basis=None
    frames=[]
    bright='fff3fc' if shine>.58 else 'e9c0ee'
    for i,v in enumerate(p):
        t=i/n;d=unit(p[min(i+1,n)]-p[max(0,i-1)])
        h=perp(d,basis or guide)
        basis=h
        ht=on(twist,t)
        h=Quaternion(d,ht)@h
        x=unit(h.cross(d))
        r=max(.035,spline(width,t))
        e=r*thick
        bw=on(w,t)
        frames.append((x,h,r,e,bw))
        row=[]
        for j in range(ribs):
            a=TAU*j/ribs
            u,l=cos(a),sin(a)
            rib=.95+.05*cos(5.2*u+phase+sin(t*9))
            k=l*e*rib
            q=v+x*(u*r)+h*k
            crest=.14+.63*abs(l)**.84+.10*sin(phase+u*7+.52*sin(t*7))
            crest-=.12*sin(t*14+phase)+.26*gauss(t,.16)
            crest+=.19*(shine-.5)+.13*gauss(t-.86,.17)
            if l<0: crest-=.069
            c=ramp([(0,'361d4e'),(.19,'583870'),(.39,'714888'),(.64,'a570b2'),(.91,'c799d1'),(1,'ddbaec')],crest)
            beam=.24+sin(phase)*.042+.039*u+.011*cos(7*u+phase)
            if secondary: c=tint(c,'59437c',.21)
            flare=gauss(t-beam,.029)+.73*gauss(t-beam-.48,.048)
            c=tint(c,bright,clamp((.44*flare+gauss(u-.68,.16)*.49+.13*gauss(u+.33,.12))*shine*1.4))
            if flat: c=tint(c,'755096',.22)
            row.append(m.add(q,c,bw))
        if last: m.join(last,row)
        else: m.seal(row,flip=True)
        last=row
    m.seal(last)
    if not accents: return
    def stroke(u,start,end,r,c,mat='Hair'):
        ix0,ix1=round(start*n),round(end*n)
        trail=[]
        for k in range(ix0,ix1+1):
            a,h,q,e,_=frames[k]
            v=u+.045*sin(k/n*7.+phase)
            v=clamp(v,-.98,.98)
            trail.append(p[k]+a*(q*v)+h*(sqrt(1-v*v)*e*.976+.21))
        if len(trail)>=3:
            tube(m,trail,lambda t:r*max(.03,sin(pi*t)**.8),c,
                 lambda t:frames[round(mix(ix0,ix1,t))][4],mat,sides=4)
    wide=max(width)
    if wide>6:
        stroke(.67,.11,.89,min(.91,.084*wide),bright)
        stroke(-.81,.15,.86,min(.56,.05*wide),'774d92')
    if wide>9 and shine>.52:
        stroke(.24,.17+.031*sin(phase),.33+.031*sin(phase),min(1.14,.093*wide),WHITE,'Light')
    if wide>13:
        stroke(-.21,.30,.63,min(.52,.052*wide),'956eb8')
def cap():
    m=Mesh('Crown   /   brushed to a high knot',HAIR,'Hair')
    last=None;rows=[]
    for v in sample(30):
        row=[]
        for t in sample(96,True):
            a=t*TAU;b=min(a,TAU-a)
            z0=table([(0,1712),(.18,1717),(.43,1712),(.76,1696),(1.0,1665),(1.25,1644),(1.5,1631),(1.74,1598),(2.1,1599),(2.62,1593),(pi,1580)],b)[0]
            z=mix(z0,1770,1-(1-v)**1.43)
            if z<1750:
                x,f,h,n=table(PLANES,z)
                rx=x+7.2+3.9*v
                ry=(f*(1+.19*sin(a)**2) if cos(a)>0 else h)+6.1+4.3*v
            else:
                q=clamp((z-1750)/20)
                rx=46.8*sqrt(max(.002,1-q))
                ry=(45+6*max(0,-cos(a)))*sqrt(max(.002,1-q))
            push=1.02*sin(14*a+2*v)+.63*cos(24*a+6*v)
            p=V(((rx+push)*sin(a),-(ry+push)*cos(a),z))
            # Taper inward at the nape. Keep the ear lobe and ear jewellery visible.
            if b>1.51 and z<1618:
                k=smooth(1618,1574,z)*smooth(1.51,2.2,b)
                p.x*=1-.23*k
                p.y+=8*k
            c=tint('624474','b18ac8',.34+.27*cos(a*17+4*v)+.23*v)
            c=tint(c,'51345d',.56*smooth(.19,0,v))
            row.append(m.add(p,c))
        if last: m.join(last,row)
        else: first=row
        rows.append(row)
        last=row
    m.seal(last)
    edge=[]
    for k in first:
        p=m.points[k].copy()
        p.x*=.84;p.y*=.84;p.z+=4.
        edge.append(m.add(p,'68446e'))
    m.join(edge,first)
    m.create()
    m=Mesh('Temples and gathered crown',HAIR,'Hair')
    for sg,side in SIDES:
        for i in range(6):
            x=sg*(8+i*11)
            start=V((x,-88+4*i,1719-7*i))
            arc=[start,(sg*(30+7*i),-63+6*i,1749-8*i),(sg*(47+6.8*i),-11+6*i,1759-13*i),
                 (sg*(37+6*i),41+5*i,1762-12*i),(-25+sg*22,79,1753-5*i),(-37,92,1753)]
            lock(m,arc,[3,16,18,21,14,2],.48,.53,phase=i+sg,guide=unit((sg,0,1)),n=26,ribs=12)
        for i in range(4):
            arc=[(-9,-81,1726),(sg*(32+7*i),-74,1732-9*i),(sg*(62+5*i),-48,1719-9*i),
                 (sg*(80+3*i),-7,1710-10*i),(sg*(75+i),33,1704-11*i),
                 (sg*(52-5*i),75,1725-13*i),(-28,95,1756)]
            lock(m,arc,[4,14,20,21,22,16,1],.51,.58,phase=sg+i*.89,guide=unit((sg,0,.32)),n=31,ribs=13)
        for j in range(5):
            arc=[(sg*(71-j*7),37+j*11,1603-5*j),(sg*(78-j*8),52+j*10,1631-4*j),
                 (sg*(78-j*9),61+j*10,1668-3*j),(sg*(60-j*7),80+j*5,1719-4*j),
                 (-27+sg*19,91,1751)]
            lock(m,arc,[2,15,19,17,6],.46,.38,phase=2.3*j,guide=Y,n=19,ribs=10)
    for sg,side in SIDES:
        # Gathers follow the temple and wrap behind the exposed pearl.
        for j in range(4):
            arc=[(sg*(67+3*j),-49+6*j,1663-9*j),(sg*(83+j*1.7),-11+4*j,1650-7*j),
                 (sg*(83-j),24+j*4,1641-j*7),(sg*(75-4*j),64+3*j,1657-j*7),
                 (sg*(47-4*j),93,1697-5*j),(-25,90,1748)]
            lock(m,arc,[2,12,14,16,14,.5],.45,.49,phase=sg*j*.59,guide=unit((sg,.11,.13)),ribs=12,n=24)
        for j in range(3):
            arc=[(sg*(58-15*j),46+9*j,1586-5*j),(sg*(60-12*j),63+7*j,1597+4*j),
                 (sg*(60-12*j),77+9*j,1625-3*j),(sg*(62-12*j),87+6*j,1662-4*j),
                 (sg*(57-16*j),92+3*j,1703),(-31,92,1755)]
            lock(m,arc,[.04,9.,14.,15.,13.,.5],.54,.48,phase=sg*1.23+j,guide=unit((sg,.73,.0)),ribs=10,n=24)
    for j in range(-3,4):
        q=j/3
        arc=[(q*31,54,1572+15*abs(q)+5*sin(8*q)),(q*40,92-11*abs(q),1601),
             (q*46,109-16*abs(q),1652),(q*42-11,107-14*abs(q),1697),
             (q*32-23,97,1733),(-32,85,1759)]
        lock(m,arc,[.05,16,19,21,14,2],.54,.54,phase=3*q,guide=Y,n=24,ribs=10)
    m.create(True)
def framing():
    m=Mesh('Forelock   /   crescent fringe',HAIR,'Hair')
    for sg,side in SIDES:
        name=bone('Fringe.'+side,(sg*16,-74,1733),(sg*68,-72,1649),'Head',-Y)
        name2=bone('Curl.'+side,(sg*74,-39,1649),(sg*88,-45,1522),name,-Y)
        w=lambda t:weights('Head',name,smooth(.05,.68,t))
        curl=lambda t:weights(name,name2,smooth(.04,.59,t))
        # Full outer swept masses and a second layer running to the nape.
        lock(m,[(-10,-79,1717),(sg*26,-83,1733),(sg*51,-80,1710),
                (sg*68,-61,1689),(sg*90,-31,1666),(sg*88,23,1660),(sg*58,77,1680),(-20,94,1740)],
             [7,18,20,19,23,15,12,3],.71,.66,w,lambda t:.1+sg*t*.47,sg*.62,37,16)
        lock(m,[(-9,-81,1715),(sg*22,-91,1733),(sg*51,-89,1704),(sg*71,-74,1674),
                (sg*84,-57,1658),(sg*102,-32,1634),(sg*114,8,1639),(sg*103,46,1653),(sg*88,56,1666)],
             [5,14,17,13,11,8,5,2,.045],.55,.83,w,lambda t:-sg*t*.47,sg*1.26,38,16)
        lock(m,[(sg*29,-86,1728),(sg*48,-87,1703),(sg*59,-84,1680),
                (sg*70,-73,1652),(sg*88,-58,1630),(sg*116,-34,1615),(sg*124,-9,1597),(sg*114,4,1592),(sg*108,4,1601)],
             [3,8,10,7.7,5.9,4,2.2,1,.025],.57,.77,w,-.14*sg,3+sg,33,12)
        # Face-framing locks sweep just outside the lash line and curl back over the cheek.
        lock(m,[(sg*76,-53,1677),(sg*66,-68,1640),(sg*61,-72,1624),(sg*54,-79,1617),(sg*41,-84,1612)],
             [5,6,4.2,2.5,.035],.65,.48,curl,.18*sg,.7*sg,24,10)
        lock(m,[(sg*76,-44,1650),(sg*72,-46,1626),(sg*81,-35,1596),(sg*89,-36,1557),
                (sg*87,-45,1523),(sg*72,-52,1494),(sg*66,-47,1472),(sg*77,-22,1463)],
             [6,9.4,10,8.9,6.4,3.8,2.1,.03],.67,.74,curl,.4*sg,1.+sg,34,12)
        lock(m,[(sg*73,-41,1650),(sg*70,-49,1612),(sg*73,-45,1598),
                (sg*68,-59,1587),(sg*55,-68,1575),(sg*42,-70,1571)],
             [3,7.9,6.1,3.2,1.6,.02],.53,.73,curl,.45,.8*sg,25,10)
        # Fine flyaways in front of the lower ear and a loose neck crescent.
        lock(m,[(sg*74,-36,1658),(sg*94,-37,1603),(sg*101,-23,1563),(sg*95,1,1530),
                (sg*76,19,1521),(sg*64,28,1539),(sg*76,26,1549)],
             [1.5,2.1,1.9,1.5,1.,.7,.02],.65,.61,curl,0,sg*2.2,33,8)
        lock(m,[(sg*70,24,1638),(sg*66,24,1594),(sg*48,31,1569),(sg*49,43,1534),
                (sg*68,46,1511),(sg*59,29,1489)],
             [4.,7.,3.9,2.8,1.8,.04],.6,.57,curl,0,3.5*sg,24,9)
        strand(m,[(-8,-92,1721),(sg*21,-99,1746),(sg*61,-85,1707),(sg*91,-72,1674),(sg*122,-51,1661),(sg*121,-30,1684)],
               .72,ALABASTER,w,'Hair',n=36,sides=4)
    # The asymmetric part, two distinct crescent bangs and the fine crossover strand.
    w=lambda t:weights('Head','Fringe.L',smooth(.02,.88,t))
    lock(m,[(-9,-88,1713),(-3,-98,1733),(6,-102,1741),(15,-106,1730),(21,-106,1705),
            (19,-107,1683),(12,-107,1661),(4,-108,1648),(-11,-103,1637)],
         [4,7.6,10,11.3,9.2,7,5.1,3.3,.025],.57,.78,w,lambda t:.3*sin(6*t),1.95,41,16)
    lock(m,[(2,-90,1738),(14,-100,1737),(26,-103,1717),(28,-105,1689),
            (23,-105,1666),(10,-104,1647),(4,-100,1645)],
         [2.5,6,7,4.6,3.5,1.85,.04],.56,.76,w,-.2,1.5,32,12)
    lock(m,[(15,-94,1733),(32,-98,1719),(37,-92,1697),(37,-92,1675),(40,-92,1656)],
         [2,6.8,5.4,2.4,.025],.53,.8,w,.1,2.8,24,10)
    w=lambda t:weights('Head','Fringe.R',smooth(.01,.72,t))
    lock(m,[(-9,-87,1712),(-17,-96,1731),(-29,-97,1731),(-40,-97,1713),(-49,-94,1689),
            (-58,-92,1666),(-64,-87,1644),(-76,-69,1626),(-87,-47,1620)],
         [4,12,12,11,10,8.8,5.2,3,.02],.6,.72,w,.27,1.34,39,14)
    lock(m,[(-12,-95,1717),(-23,-99,1723),(-31,-103,1709),(-31,-100,1686),
            (-25,-100,1669),(-17,-100,1657)],
         [1,2.4,2.1,1.8,1.37,.03],.61,.87,w,.07,.3,31,10)
    lock(m,[(-44,-92,1716),(-48,-98,1699),(-59,-91,1674),(-72,-80,1648),(-89,-72,1635)],
         [1.5,3.3,3.9,2.2,.04],.47,.58,w,.12,3.2,22,9)
    for sg,side in SIDES:
        curl=lambda t:weights('Fringe.'+side,'Curl.'+side,smooth(0,.42,t))
        lock(m,[(sg*69,30,1642),(sg*78,37,1609),(sg*68,42,1576),(sg*49,42,1555),
                (sg*41,49,1532),(sg*57,58,1511),(sg*54,66,1498)],
             [3.2,4.8,3.1,1.6,1.,.7,.02],.56,.61,curl,.23,sg*1.23,32,8)
    m.create(True)
PONY=[(-36,80,1758),(-106,123,1791),(-190,134,1667),(-218,133,1519),
      (-272,111,1358),(-288,108,1212),(-241,138,1091),(-293,150,963),(-269,119,874)]
def trailing(t):
    q=t*(len(PONY)-1)
    if q<.3: return weights('Head','Pony.00',smooth(.0,.3,q))
    k=min(len(PONY)-2,max(0,int(q-.5)))
    return weights(numbered(k,'Pony'),numbered(min(k+1,len(PONY)-2),'Pony'),smooth(k+.50,k+1.5,q))
def ponytail():
    for i,(u,v) in enumerate(zip(PONY,PONY[1:])):
        bone(numbered(i,'Pony'),u,v,'Head' if i==0 else numbered(i-1,'Pony'),-Y)
    # Explicitly separated waves let the night sky read between the curls.
    # Listed as x, depth, height. The thin strands share the same section controls.
    root=(-36,83,1757)
    arcs=[
    [root,(-111,110,1790),(-173,127,1701),(-204,123,1536),(-256,141,1363),(-201,151,1221),(-181,157,1102),(-234,130,1011),(-266,133,1034)],
    [root,(-115,108,1788),(-173,158,1674),(-219,156,1527),(-284,132,1380),(-249,140,1244),(-227,146,1121),(-213,155,1038),(-251,156,975)],
    [root,(-126,168,1802),(-206,168,1674),(-231,161,1513),(-264,172,1381),(-325,146,1235),(-316,165,1101),(-276,145,1007),(-305,160,957)],
    [root,(-101,101,1784),(-182,94,1666),(-235,104,1517),(-280,107,1379),(-302,99,1223),(-276,113,1096),(-280,144,949),(-351,118,902)],
    [root,(-94,115,1810),(-189,122,1712),(-212,151,1573),(-246,177,1395),(-206,166,1238),(-214,123,1131),(-299,117,1024),(-345,137,1045)],
    [root,(-115,141,1799),(-197,159,1687),(-237,173,1558),(-304,149,1390),(-340,136,1262),(-310,129,1158),(-259,136,1080),(-266,155,1023)],
    [root,(-126,85,1808),(-205,91,1674),(-251,104,1553),(-324,86,1407),(-367,100,1265),(-318,88,1159),(-271,99,1024),(-310,102,965)],
    [root,(-95,69,1815),(-174,92,1723),(-196,104,1578),(-254,91,1451),(-322,90,1316),(-298,99,1148),(-216,86,1027),(-247,96,940)],
    [root,(-114,143,1825),(-182,153,1717),(-189,146,1541),(-215,137,1401),(-203,136,1283),(-234,119,1147),(-308,119,1049),(-366,143,1070)],
    [root,(-123,85,1812),(-211,120,1668),(-206,124,1486),(-222,132,1358),(-283,119,1191),(-317,114,1068),(-262,122,938),(-321,92,900)],
    [root,(-127,89,1815),(-204,111,1694),(-227,128,1511),(-300,86,1406),(-370,84,1295),(-291,83,1148),(-162,99,1078),(-223,141,983)],
    [root,(-104,112,1828),(-191,151,1734),(-246,128,1582),(-302,99,1424),(-343,132,1278),(-364,98,1140),(-282,98,1031),(-299,110,960)],
    [root,(-138,142,1810),(-206,178,1669),(-195,181,1515),(-264,178,1368),(-308,163,1203),(-269,177,1088),(-284,164,961),(-348,146,922)]]
    widths=[39.,32.,33.,34.,24.,28.,21.,20.,16.,19.,13.,12.,10.]
    for layer in range(3):
        m=Mesh(['Ponytail   /   body','Ponytail   /   undulations','Ponytail   /   silver tracery'][layer],HAIR,'Hair')
        for i,p in enumerate(arcs):
            if (0 if i<5 else 1 if i<10 else 2)!=layer: continue
            width=widths[i]
            w=[.41*width,1.0*width,.92*width,1.02*width,1.06*width,.88*width,.65*width,.45*width,.03]
            turn=lambda t:.32*sin(t*7+i*2.4)+.4*sin(t*16+i)+.20*cos(i*7)
            lock(m,p,w,.79 if layer==0 else .61 if layer==1 else .43,.43+.23*layer,trailing,turn,i*1.8,59,16,guide=Y if i%4==0 else -Y,secondary=layer==0)
        if layer==2:
            turns=[
            [root,(-123,96,1814),(-189,83,1699),(-239,77,1519),(-298,78,1381),(-378,67,1257),
             (-328,66,1149),(-219,96,1095),(-199,109,1015),(-249,107,962),(-286,102,1002)],
            [root,(-133,119,1793),(-195,106,1692),(-243,75,1546),(-312,88,1398),(-390,54,1321),
             (-346,55,1201),(-227,94,1147),(-192,110,1070),(-232,117,1027),(-275,112,1043)],
            [root,(-81,151,1811),(-174,163,1695),(-229,176,1555),(-291,168,1415),(-260,188,1310),
             (-195,181,1226),(-239,160,1137),(-355,134,1078),(-363,149,995),(-306,155,970)]]
            for j,pts in enumerate(turns):
                width=[11.,5.6,14.][j]
                lock(m,pts,[2.,width,width*.7,width*.89,width*.83,width,width*.82,width*.7,width*.38,.03],
                     .49,.85,trailing,lambda t:.6*sin(t*15.+j),j*1.26,67,11,guide=-Y if j<2 else Y)
            for i in range(11):
                arc=arcs[(i*3+7)%len(arcs)]
                offset=V((-1 if i%3 else 1,(-1 if i%2 else 1)*.68,0))*(19+(i%4)*9)
                p=[V(a)+offset*sin(pi*(k/8)**.6)*(1+.7*cos(k+i)) for k,a in enumerate(arc)]
                p[-2]+=offset*.9
                p[-1]+=V((19*cos(i),-18,36*sin(2*i)))
                width=[3.1,7.,2.1,5.2,1.8][i%5]
                lock(m,p,[.6,width,width*.8,width,width*.87,width*.71,.06],.51,.85,trailing,lambda t:.51*cos(19*t+i),i*.98,53,8,guide=-Y,accents=False)
        m.create(True)
def bow():
    bone('Tie.Crown',(-24,63,1756),(-24,63,1791),'Head',-Y)
    m=Mesh('Star atlas   /   silk bow and long tails',RIB,'Luster','Tie.Crown')
    anchor=V((-36,12,1774))
    out=unit((-.34,-.90,.30))
    x,y,z=setting(out,.12)
    def point(q):
        i,j,k=q
        return anchor+i*x+j*y+k*z
    def ribbon(path_,wids,w,turn,n=29):
        p=path(list(map(point,path_)),n)
        old=None;left=[];right=[];line=[]
        guide=out
        for i,center in enumerate(p):
            t=i/n;d=unit(p[min(i+1,n)]-p[max(0,i-1)])
            ax=perp(d,guide);guide=ax
            ax=Quaternion(d,on(turn,t))@ax
            lat=ax.cross(d)
            r=spline(wids,t)
            row=[]
            for v in sample(8):
                a=2*v-1
                fold=2.7*(1-a*a)+1.85*sin(7*a+3*t)
                pos=center+lat*(r*a)+ax*fold
                co=ramp([(0,'28101f'),(.26,'422931'),(.50,'583f40'),(.74,'352025'),(1,'180c18')],v)
                row.append(m.add(pos,co,on(w,t)))
            left.append(m.points[row[0]]);right.append(m.points[row[-1]])
            line.append(m.points[row[4]]+ax*.68)
            if old: m.join(old,row,loop=False)
            old=row
        for pts in (left,right): tube(m,pts,.81,GOLD,w,'Gold',5)
        tube(m,[m.points[k] for k in old],.76,PALE,on(w,1),'Gold',5)
        tube(m,line,.4,GOLD,w,'Gold',4)
        for k in range(3,n-1,6):
            goldbead(m,line[k],1.65,on(w,k/n),PALE,6,4)
            goldbead(m,(line[k]+left[k])*.5,1.10,on(w,k/n),PALE,6,4)
    for sg in (-1,1):
        for j in range(2):
            h=13-22*j
            ribbon([(0,-10,1),(sg*24,-8,h*.64),(sg*(56+j*4),-8,h),(sg*(72+6*j),2,h-1),
                    (sg*61,16,h-1),(sg*36,14,h*.7),(sg*4,8,1)],[7,12,15,15,13,9,5],'Head',lambda t:sg*.62*sin(5*t),22)
    for j in range(2):
        q=[(0,-2,5),(-39,-3,-3),(-69,-5,-34),(-84,3,-72),(-104,5,-100),(-125,9,-126)] if j==0 else [(0,-2,4),(-31,-6,-9),(-54,-17,-35),(-58,-12,-82),(-78,-4,-113),(-74,-1,-153)]
        name=bone('Ribbon.'+str(j+1),point(q[0]),point(q[3]),'Tie.Crown',out)
        tip=bone('Ribbon.End.'+str(j+1),point(q[3]),point(q[-1]),name,out)
        w=lambda t:weights(weights('Head',name,smooth(0,.34,t)),tip,smooth(.48,.82,t))
        ribbon(q,[7,15,18,13,14,19],w,lambda t:.16+.72*sin(t*7+j*2),31)
    q=path([point(v) for v in [(0,5,6),(-47,10,-5),(-73,10,-37),(-76,12,-88),(-84,14,-129)]],39)
    w=lambda t:weights('Ribbon.1','Ribbon.End.1',smooth(.43,.76,t))
    chain(m,q,w,1.,8.1)
    for i in (19,32,36,39): goldbead(m,q[i],2.7,w(i/39),PALE,n=8,k=5)
    p=q[-1]
    for k in (-1.,0.,1.):
        tube(m,path([p,p-Z*13+X*k*1.3,p-Z*27+X*k*3.8],10),lambda t:.89+1.3*t,GOLD,w(1),'Gold',6)
    butterfly(m,anchor+out*19.,out,1.11,'Tie.Crown',False,.17)
    m.weights=['Tie.Crown' if a=='Head' else ({('Tie.Crown' if k=='Head' else k):v for k,v in a.items()} if isinstance(a,dict) else a) for a in m.weights]
    m.create(True)
def tresses():
    cap();framing();ponytail();bow()
