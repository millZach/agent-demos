"""Single connected skin. Hand / forearm loops and phalanges use Mesh Wizard."""
from atelier import *
from mathutils.bvhtree import BVHTree
PART='01   /   Anatomy'
SKIN='fcd0cc'
ROSE='ea8b82'
BLOOM='f6a395'
PEACH='ffd4cb'
SEAM='bf6962'
N=80
TORSO=[
    (855,179,91,109,3),(884,199,102,116,4),(913,204,106,120,4),
    (946,202,107,124,4),(986,187,104,117,6),(1024,153,95,103,8),
    (1060,131,86,89,8),(1103,114,77,78,7),(1126,112,75,75,6),
    (1160,119,78,77,5),(1200,128,83,77,4),(1240,134,86,80,3),
    (1270,141,90,86,3),(1300,148,93,90,3),(1340,147,94,88,3),
    (1365,144,90,85,3),(1390,147,84,81,4),(1415,150,75,76,4),
    (1430,153,68,70,4),(1450,156,60,62,4),(1462,151,54,59,4),
    (1477,134,50,55,4),(1487,78,45,53,5),(1500,53,43,49,6),
    (1512,42,40,41,6),(1532,38,39,40,6),(1555,39,40,41,6),
    (1580,43,45,47,6),(1600,45,48,51,6)]
def frame(p=(0,0,0)):
    bone('Root',(0,0,0),(0,0,180))
    bone('Pelvis',(0,5,899),(0,6,1035),'Root')
    bone('Waist',(0,6,1035),(0,4,1160),'Pelvis')
    bone('Spine',(0,4,1160),(0,2,1284),'Waist')
    bone('Chest',(0,2,1284),(0,3,1456),'Spine')
    bone('Neck',(0,3,1456),(0,0,1577),'Chest')
    bone('Head',(0,0,1577),(0,0,1742),'Neck')
    bone('Jaw',(0,-7,1601),(0,-60,1559),'Head')
    for s,side in SIDES:
        bone('Eye.'+side,(s*34,-61,1648),(s*34,-90,1648),'Head',Z)
        bone('Lid.'+side,(s*34,-62,1649),(s*34,-86,1654),'Head',Z)
def spine(z):
    if z<1095: return weights('Pelvis','Waist',smooth(968,1094,z))
    if z<1220: return weights('Waist','Spine',smooth(1096,1220,z))
    if z<1342: return weights('Spine','Chest',smooth(1220,1342,z))
    if z<1505: return weights('Chest','Neck',smooth(1456,1505,z))
    return weights('Neck','Head',smooth(1530,1586,z))
def bust(x,z):
    return 94*exp(-abs((abs(x)-69)/76)**2.34-abs((z-1327)/80)**2.4)*(1-.32*gauss(x,7.7))
def base(theta,z):
    a,b,d,cy=table(TORSO,z)
    sn,cs=sin(theta),cos(theta)
    x=a*sn;y=cy-(b if cs>0 else d)*cs
    if cs>0:
        y-=bust(x,z)*smooth(0,.65,cs)
        y-=1.9*gauss(z-1449+abs(x)*.045,5.)*gauss(abs(x)-70,53)
        y+=1.9*gauss(z-1448,8)*gauss(x,18)
    else:
        y-=5.3*gauss(x,12)*gauss(z-1280,236)*(-cs)
        y+=4*gauss(abs(x)-65,30)*gauss(z-1370,66)*(-cs)
    return V((x,y,z))
def bodyweight(p):
    x,y,z=p
    w=spine(z)
    if z>1358 and abs(x)>69:
        side='L' if x>0 else 'R'
        return weights(w,'Clavicle.'+side,.62*smooth(69,142,abs(x))*smooth(1364,1450,z))
    return w
def skincolor(p):
    x,y,z=p
    c=tint(SKIN,PEACH,.44*smooth(980,1440,z))
    if z>1430:
        c=tint(c,'da8a81',.45*smooth(1492,1560,z)*smooth(8,-40,y))
        c=tint(c,'dd8476',.14*gauss(z-1445+abs(x)*.045,7.)*gauss(abs(x)-67,59)*smooth(0,-46,y))
    if y<0:
        c=tint(c,'c3575a',.48*gauss(x,9)*gauss(z-1326,56))
    else:
        c=tint(c,'d9806d',.32*gauss(x,10)*gauss(z-1312,190))
        d=abs(x)-(.37*(z-1391)+59)
        c=tint(c,'d88773',.24*gauss(d,11)*gauss(z-1370,55))
        c=tint(c,'ffdcd1',.42*gauss(abs(x)-46,23)*gauss(z-1362,69))
    return c
def trunk(mesh):
    zlist=[884,904,924,946,968,988,1009,1028,1046,1065,1086,1106,1125,1148,1171,1193,1212,1228,1243,1257,1270,1282,1295,1308,1321,1333,1345,1355,1365,1378,1391,1405,1419,1433,1448,1462,1477,1482,1487,1493,1500,1507,1518,1529,1540,1550]
    lo=zlist.index(1365);hi=zlist.index(1477)
    rows=[]
    centers=(N//4,3*N//4)
    for j,z in enumerate(zlist):
        row=[]
        for i in range(N):
            if lo<j<hi and any(abs(i-k)<6 for k in centers):
                row.append(None);continue
            theta=i*TAU/N
            p=base(theta,z)
            if z<=924: p.z-=21*smooth(924,884,z)*abs(cos(theta))**5
            row.append(mesh.add(p,skincolor(p),bodyweight(p)))
        if rows:
            last=rows[-1]
            for i in range(N):
                k=(i+1)%N
                q=[last[i],last[k],row[k],row[i]]
                if None not in q: mesh.face(q)
        rows.append(row)
    edges={}
    for (sg,side),k in zip(SIDES,centers):
        edge=[rows[lo][a] for a in range(k-6,k+6)]+[rows[j][k+6] for j in range(lo,hi)]+[rows[hi][a] for a in range(k+6,k-6,-1)]+[rows[j][k-6] for j in range(hi,lo,-1)]
        for i,ix in enumerate(edge):
            a=(i-6)/40*TAU
            p=V((sg*(136-6*cos(a)),3+sg*45*sin(a),1421-56*cos(a)))
            mesh.points[ix]=p
            mesh.weights[ix]=weights(bodyweight(p),'UpperArm.'+side,.16+.11*(1-cos(a)))
        edges[side]=edge
    return rows[0],rows[-1],edges

def leg(mesh,sg,side,edge):
    thigh='Thigh.'+side;calf='Shin.'+side;ankle='Foot.'+side;ball='Ball.'+side
    bone(thigh,(94*sg,6,912),(92*sg,-21,468),'Pelvis',-Y)
    bone(calf,(92*sg,-21,468),(91*sg,12,80),thigh,-Y)
    bone(ankle,(91*sg,12,80),(91*sg,-112,31),calf,Z)
    bone(ball,(91*sg,-112,31),(91*sg,-171,26),ankle,Z)
    def bind(z,x):
        if z>816: return weights(thigh,'Pelvis',smooth(798,927,z)*smooth(-5,49,abs(x))*.77)
        if z>330: return weights(calf,thigh,smooth(416,524,z))
        return weights(ankle,calf,smooth(46,134,z))
    def legcolor(p):
        z=p.z
        c=tint(SKIN,PEACH,.12)
        c=tint(c,'eb897f',.26*gauss(z-465,43)*smooth(9,-42,p.y))
        c=tint(c,'eb897f',.28*gauss(z-79,37))
        return c
    n=len(edge)
    for ix in edge:
        p=mesh.points[ix]
        mesh.weights[ix]=bind(p.z,p.x) if abs(p.x)>1 else 'Pelvis'
    shape=[(80,91,12,25,30),(103,91,12,24,30),(137,91,13,25,32),
           (179,92,13,29,35),(244,94,12,39,47),(305,94,10,48,54),
           (346,91,4,51,56),(385,88,-5,48,51),(422,91,-16,43,42),(451,93,-21,45,43),
           (470,94,-21,48,45),(500,93,-17,50,49),(544,92,-14,61,59),(588,92,-10,70,69),
           (648,93,-5,84,81),(699,93,-1,92,90),(752,95,0,94,96),(788,97,2,96,101),
           (821,97,4,98,102),(852,98,4,100,103),(888,101,4,101,105)]
    last=edge
    for z in [848,834,818,802,783,763,739,713,686,659,632,603,576,551,527,508,493,480,468,456,444,432,416,396,375,352,327,302,275,246,218,190,163,141,124,109,96,84,77]:
        cx,cy,a,b=table(shape,z)
        row=[]
        for i in range(n):
            t=TAU*(i-7)/n
            sn,cs=sin(t),cos(t)
            x=sg*max(1,cx+a*sn)
            y=cy-b*cs
            y-=max(cs,0)**5*gauss(z-466,17)*4.1
            y+=max(-cs,0)**6*gauss(z-458,17)*(-3.)
            x+=sg*copysign(1,sn)*gauss(z-(80+6*sn),11)*abs(sn)**6*3
            p=V((x,y,z))
            if z>802: p=p.lerp(mesh.points[edge[i]],.53*smooth(803,856,z))
            row.append(mesh.add(p,legcolor(p),bind(p.z,p.x)))
        mesh.join(last,row);last=row
    # Bend the ankle into the instep, then divide its perimeter into five open digit loops.
    last=last[-6:]+last[:-6]
    for y,z,a,b,d in [(7,65,26,31,5),(4,53,27,37,10),(-3,43,28,42,19),(-13,37,30,43,26),(-25,34,31,38,29),(-43,31,33,32,30),(-60,29,37,22,28),(-82,27,41,14,26),(-102,24,44,6,23),(-116,22,45,0,20)]:
        row=[]
        for i in range(n):
            sn,cs=sin(TAU*i/n-pi/2),cos(TAU*i/n-pi/2)
            p=V((sg*(90+a*sn),y-b*cs,z+d*copysign(abs(cs)**.76,cs)))
            p.z=max(1,p.z)
            w=weights(bind(p.z,p.x),ball,smooth(-72,-132,p.y)*.83)
            row.append(mesh.add(p,legcolor(p),w))
        mesh.join(last,row);last=row
    starts=[0,6,11,16,21,26]
    splits={}
    for i in starts:
        a=mesh.points[last[i]];b=mesh.points[last[-i]]
        splits[i]=[mesh.add(a.lerp(b,t),SKIN,ball) for t in (.3333,.6667)] if i not in (0,26) else []
    for i,(l,r) in enumerate(zip(starts,starts[1:])):
        xx=[-34,-14,3,19,34][i]
        radius=[10.4,8.5,8.1,7.2,6.5][i]
        end=[-186,-187,-178,-165,-151][i]
        name=bone(f'Toe{i+1}.{side}',(sg*(90+xx),-128,19),(sg*(90+xx),end,16),ball,Z)
        group=last[l:r+1]+splits[r]+[last[-a] for a in range(min(r,25),max(l,1)-1,-1)]+splits[l][::-1]
        a0=-pi/2 if l==0 else -pi*.32
        for v in (.14,.27,.4,.56,.68,.77,.86,.93,.975,.997):
            row=[]
            for j in range(len(group)):
                t=a0+TAU*j/len(group)
                scale=(1-.12*v)*sqrt(max(.005,1-max((v-.76)/.24,0)**2))
                p=V((sg*(90+xx+radius*scale*sin(t)),mix(-116,end,v),radius+2+(radius+.7)*scale*cos(t)))
                if v<.28: p=p.lerp(mesh.points[group[j]],.5*smooth(.28,.10,v))
                w=weights(ball,name,smooth(.13,.51,v))
                row.append(mesh.add(p,tint(SKIN,BLOOM,.18*v),w))
            mesh.join(group,row);group=row
        mesh.seal(group)
def legs(mesh,edge):
    bridge=[edge[N//2]]
    for j in range(1,12):
        f=j/12
        p=(0,mix(113,-95,f),863-39*sin(pi*f)**.9)
        bridge.append(mesh.add(p,SKIN,'Pelvis'))
    for sg,side in SIDES:
        half=edge[:N//2] if sg==1 else [edge[0]]+edge[:N//2:-1]
        leg(mesh,sg,side,half+bridge)
NAILS=['cb41ff','dd31ff','fd90f5','cd55ff','ff63e9']
def nail(mesh,sg,side,i,key,H,hull):
    h,t,pad=H['bones'][key];h,t=V(h)*1000,V(t)*1000
    length=(t-h).length
    u=unit(t-h);d=perp(u,-V(pad));l=unit(u.cross(d))
    verts=(H['verts'][H['weights'][key]>.31]*1000-np.array(h))
    uvw=verts@np.array((u,l,d)).T
    good=uvw[(uvw[:,0]>length*.09)&(uvw[:,0]<length*.89)]
    if len(good)<8: good=uvw
    # Fit to the measured dorsal surface and extend its tangent into a free edge.
    offsets=[]
    for k in (.14,.35,.54,.74,.88):
        g=uvw[(abs(uvw[:,0]-length*k)<length*.20)]
        if len(g)>0: offsets.append((k,float(np.percentile(g[:,2],98)),float(np.median(g[:,1]))))
    if len(offsets)<2: offsets=[(0,5.,0.),(1,4.,0.)]
    width=(np.percentile(good[:,1],97)-np.percentile(good[:,1],3))*.42
    width=clamp(width,4.72,7.55)
    f=lambda q:table(offsets,q)
    name=key+'.'+side
    c=NAILS[i]
    old=None
    def point(v,t):
        q=.15+1.10*v
        z,x=f(min(.72,q))
        start=h+u*(min(.76,q)*length)+l*(x*.53)+d*17
        hit=hull.ray_cast(start,-d,24.)[0]
        if hit is not None and abs((hit-h).dot(d)-z)<3.:
            z=mix(z,(hit-h).dot(d),.79)
        z+=.48-max(0,q-.65)*1.07
        w=width*max(.012,sin(pi*v))**(.43+.054*v)*(1.07-.09*v)
        return h+u*(q*length)+l*(x*.53+cos(t)*w)+d*(z+w*(.22*sin(t)-.29*cos(t)**2))
    for v in sample(13):
        row=[]
        for a in sample(10,True):
            k=sin(a*TAU)
            shine=[.31,.245,.349,.39,.30][i]
            co=tint(c,'fff1ff',.037+max(0,k)**3*shine+.09*v)
            if i in (1,3):
                co=tint(co,'ff9fff',(.17 if i==1 else .32)*max(0,k)**2)
            co=tint(co,'9d07cb',.37*max(0,-k))
            ww=weights(name,key[:-1]+'2.'+side,.22*smooth(.34,0,v))
            row.append(mesh.add(point(v,TAU*a),co,ww))
        if old: mesh.join(old,row,'Neon')
        else: mesh.seal(row,'Neon',True)
        old=row
    mesh.seal(old,'Neon')
    tube(mesh,[point(.22+q*.56,1.13+.22*q)+d*.07 for q in sample(8)],lambda v:max(.03,.51*sin(pi*v)**.55),'fff8ff',name,'Light',4)
    bead(mesh,point(.17,1.36)+d*.05,.41,'fff3ff',name,'Light',6,3)
def arm(mesh,sg,side,rim,hands):
    suffix='.'+side
    clav='Clavicle'+suffix;upper='UpperArm'+suffix;fore='Forearm'+suffix;hand='Hand'+suffix
    shoulder=V((sg*157,2,1433))
    elbow=V((sg*(241 if sg>0 else 306),-6,1157 if sg>0 else 1186))
    # Author part of the bend into the right elbow. This keeps the inner fold
    # well distributed in both the lifted portrait and relaxed dance poses.
    down=unit(elbow-shoulder)
    direction=unit((sg*.58,-.30,-.76)) if sg==1 else unit((sg*.905,-.31,-.19))
    wrist=elbow+direction*(251 if sg==1 else 257)
    palm=perp(direction,V((-sg*.40,.86,-.35))) if sg==1 else perp(direction,V((.05,.9,-.16)))
    hlen=166 if sg==1 else 164
    H=hands.build(side,np.array(wrist)*.001,direction,palm,hlen*.001,shape=0.,finger_length=1.19,
                  finger_width=1.34,smooth=True,elbow=np.array(elbow)*.001,arm_to=1.,arm_width=1.37,arm_roll=141.)
    bone(clav,(sg*20,0,1441),shoulder,'Chest',Z)
    bone(upper,shoulder,elbow,clav,-Y)
    bone(fore,elbow,wrist,upper,-Y)
    bone(hand,wrist,wrist+direction*78,fore,-palm)
    helper=bone('ElbowHalf'+suffix,elbow,elbow+direction*70,upper,-Y)
    for k,(h,t,pad) in H['bones'].items():
        if k[-1].isdigit():
            par=hand if k[-1]=='1' else k[:-1]+str(int(k[-1])-1)+suffix
            bone(k+suffix,V(h)*1000,V(t)*1000,par,pad)
    def bend(t):
        t=smooth(-65,71,t)
        return weights(weights(upper,helper,t),weights(helper,fore,t),t)
    # Bend over half of the elbow arc here. The other half remains a live helper.
    bisect=unit(down+direction)
    def elbowcurve(s):
        r=46.
        if s>=r: return elbow+direction*s,direction
        if s<=-r: return elbow+down*s,down
        t=(s+r)/(2*r)
        return elbow+down*s+(direction-down)*((s+r)**2/(4*r)),unit(down.lerp(direction,t))
    def fair(v):
        r=v-elbow
        s=r.dot(direction)
        if s>=164: return v
        p,d=elbowcurve(s)
        q=direction.rotation_difference(d)
        radial=reject(r,direction)
        radius=table([(0,24.2),(25,24.7),(58,25.4),(96,25.5),(124,25.3),(164,23.5)],max(0,s))[0]
        size=mix(radius,radial.length,.16*smooth(0,76,s)+.84*smooth(74,164,s))
        return p+q@unit(radial)*size
    offset=len(mesh)
    for i,p in enumerate(H['verts']):
        v=V(p)*1000
        r=v-elbow
        y=r.dot(direction)
        w={n+suffix:float(a[i]) for n,a in H['weights'].items() if a[i]>.00001}
        if y<164:
            v=fair(v)
            if y<71: w=bend(y)
        c=tint(SKIN,ROSE,.25*gauss(y,48)+.14*gauss(y-268,30)+.24*gauss(y-333,11)+.24*gauss(y-412,30))
        mesh.add(v,c,w)
    # Add three extra rings per span near the hinge. Long forearm quads are
    # retained elsewhere, where their silhouette is close to straight.
    joint=len(H['faces'])-len(H['ring'])*3
    for f in H['faces'][:joint]: mesh.face([offset+int(i) for i in f])
    spans={}
    def jointspan(i,j):
        if (i,j) not in spans:
            row=[offset+i]
            for f in (.25,.50,.75):
                v=V(H['verts'][i]).lerp(V(H['verts'][j]),f)*1000
                s=(v-elbow).dot(direction)
                w=bend(s) if s<=71 else weights(mesh.weights[offset+i],mesh.weights[offset+j],f)
                c=tint(mesh.colors[offset+i],mesh.colors[offset+j],f)
                row.append(mesh.add(fair(v),c,w))
            spans[i,j]=row+[offset+j]
        return spans[i,j]
    for f in H['faces'][joint:]:
        a,b,c,d=map(int,f)
        mesh.join(jointspan(a,d),jointspan(b,c),loop=False,flip=True)
    ring=[offset+int(k) for k in H['ring']]
    outer=perp(down,sg*X)
    front=unit(down.cross(outer))*(-sg)
    axis0=unit(sg*X-.0*Z)
    def vec(i):
        a=(i-6)/40*TAU
        return -cos(a)*outer+sg*sin(a)*front
    # Order around the existing 40-vertex elbow in the direction of the shoulder loop.
    rot=down.rotation_difference(bisect)
    dirs=[unit(mesh.points[k]-elbow) for k in ring]
    p,sign=max(((i,s) for s in (-1,1) for i in range(40)),key=lambda a:sum(dirs[(a[0]+j*a[1])%40].dot(rot@vec(j)) for j in range(0,40,4)))
    ring=[ring[(p+j*sign)%40] for j in range(40)]
    last=rim
    for u in (.09,.19,.31,.46,.63,.81,1.):
        row=[]
        for i,k in enumerate(rim):
            a=(i-6)/40*TAU;h=(1-cos(a))*.5
            r=vec(i)
            p0=mesh.points[k]
            p3=shoulder+down*63+r*37.9
            p1=p0+V((sg*(5+39*h),sg*4*sin(a),-4+6*h))
            p2=p3-down*(12+19*h)+r*(2+4*h)
            v=p0*(1-u)**3+3*p1*(1-u)**2*u+3*p2*(1-u)*u*u+p3*u**3
            row.append(mesh.add(v,SKIN,weights(mesh.weights[k],upper,smooth(0,1,u))))
        mesh.join(last,row);last=row
    upper_len=(elbow-shoulder).length
    for t in (80,102,125,148,172,194,213,230,244,256,267,276,282):
        if t>=upper_len-5: continue
        row=[];delta=t-upper_len
        radius=table([(63,37.9),(84,36.4),(130,34.),(166,32.6),(195,30.6),(228,27.7),(255,25.7),(291,23.1)],t)[0]
        for i,k in enumerate(ring):
            v=vec(i)
            center,axis=elbowcurve(delta)
            d=down.rotation_difference(axis)
            rr=(d@v)*radius
            curve0,_=elbowcurve(0)
            rr=rr.lerp(bisect.rotation_difference(axis)@(mesh.points[k]-curve0),smooth(-65,0,delta))
            point=center+rr
            w=bend(delta)
            c=tint(SKIN,ROSE,.25*gauss(delta,48))
            row.append(mesh.add(point,c,w))
        mesh.join(last,row);last=row
    mesh.join(last,ring)
    nails=Mesh('Iridescent almond nails  '+side,PART,'Neon',hand)
    hull=BVHTree.FromPolygons((H['verts']*1000).tolist(),H['faces'].tolist())
    for j,n in enumerate(hands.FINGERS): nail(nails,sg,side,j,n+'3',H,hull)
    nails.create(True)
    print('Forearm',side,'elbow',elbow,'wrist',wrist,'fingers',direction,'palm',palm,'mm',hlen,flush=True)
    return H

def anatomy(hands,face):
    frame()
    skin=Mesh('Opal   /   seamless skin',PART)
    bottom,neck,holes=trunk(skin)
    hand_data={}
    for sg,side in SIDES: hand_data[side]=arm(skin,sg,side,holes[side],hands)
    # Fair the quad transitions into the cap of each shoulder. Adjacent vertices
    # flank a rectangular opening and the rim itself has a round section.
    a=np.array(skin.points,dtype=float)
    ed=np.array([(a,b) for f in skin.faces for a,b in zip(f,f[1:]+f[:1])],dtype=np.int32)
    ed=np.vstack((ed,ed[:,::-1]))
    cnt=np.bincount(ed[:,0],minlength=len(a)).clip(1)[:,None]
    strength=np.array([.48*smooth(83,114,abs(p[0]))*smooth(1340,1390,p[2])*smooth(1500,1470,p[2]) for p in a])[:,None]
    for _ in range(23):
        avg=np.stack([np.bincount(ed[:,0],a[ed[:,1],k],len(a)) for k in range(3)],axis=1)/cnt
        a+=strength*(avg-a)
    skin.points=list(map(V,a))
    legs(skin,bottom)
    face(skin,neck)
    ob=skin.create(True)
    print('Skin vertices',len(skin),'faces',len(skin.faces),flush=True)
    return ob,hand_data
