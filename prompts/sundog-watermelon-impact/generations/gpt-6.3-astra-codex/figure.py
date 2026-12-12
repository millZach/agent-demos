"""A faceless desert figure, stitched field cloth, a reflective disc and a sealed silhouette."""
def canvas(name,tint):
    m=mat(name,rough=.834)
    p=coords(m)
    y=noisy(m,p,10,3,.55,.78)
    fine=noisy(m,p,46,4,.711,.27)
    pat=blend(m,.26,y,fine)
    cs=[(.047,.034,.017),(.117,.111,.046),(.194,.141,.066),(.341,.262,.151),(.479,.422,.261)]
    c=color(m,pat,[(a,tuple(u*tint for u in col)) for a,col in zip([.28,.405,.48,.554,.70],cs)],'CONSTANT')
    setbs(m,'Base Color',blend(m,.34,c,fine,'MULTIPLY'))
    setbs(m,'Sheen Weight',.34)
    bump(m,blend(m,.83,fine,noisy(m,p,428,3,.7)),.0037,.643)
    return m
camo=canvas('Sand and sage camouflage',.94)
camo2=canvas('Weathered canvas',.653)
veil=noise_mat('Charcoal cotton scrim',(.004,.003,.002),(.038,.029,.019),56,390,.0011,.93)
setbs(veil,'Sheen Weight',.18)
leather=noise_mat('Worn glove leather',(.03,.017,.008),(.116,.087,.049),32,305,.0024,.595)
seam=noise_mat('Sun-bleached binding',(.126,.091,.042),(.334,.306,.18),60,311,.0023,.82)
prop=noise_mat('Satin black monolith',(.014,.011,.008),(.058,.05,.032),13,557,.00041,.488,.58)
propedge=noise_mat('Edge patina',(.036,.032,.022),(.183,.16,.111),14,340,.00061,.361,.78)
glass=mat('Smoked sapphire mirror',(.37,.59,.58),.041,.982)
setbs(glass,'Coat Weight',.53);setbs(glass,'Coat Roughness',.033)
glaze=mat('Indigo glass edge',(.027,.065,.074),.104,.834)
actor=obj('Desert lookout',None,(-35.36,0.,0.))
chest=obj('Quiet breath',None,(0,0,0),actor)
# Low figure pressed into a shallow fold in the ground.
def sleeve(name,path,widths,m,pa,wrinkles=.07,n=68):
    pts=[]
    for j in range(len(path)-1):
        p0=V(path[j]);p1=V(path[j+1])
        for k in range(7):
            t=k/7
            pts.append((p0.lerp(p1,t),mix(widths[j],widths[j+1],t)))
    pts.append((V(path[-1]),widths[-1]))
    rows=[]
    for j,(p,r) in enumerate(pts):
        guide=(pts[min(j+1,len(pts)-1)][0]-pts[max(j-1,0)][0]).normalized()
        U=guide.cross(V((0,0,1))).normalized()
        W=guide.cross(U)
        row=[]
        for i in range(n):
            a=tau*i/n
            pleat=sin(j*.87+2.43*sin(2*a+j*.19))+.54*sin(j*1.73+3.5*cos(a*3-j*.13))
            rad=r*(1+wrinkles*(pleat+.68*sin(7*a+.13*j)))
            row.append(p+(U*cos(a)+W*sin(a))*rad)
        rows.append(row)
    return rings_mesh(name,rows,m,parent=pa)
sleeve('Coat and shoulders',[(-1.63,.17,.12),(-1.24,.15,.19),(-.81,.13,.242),(-.55,.12,.26),(-.31,.12,.268),(-.131,.12,.256)],[.135,.195,.274,.335,.29,.173],camo,chest,.065)
sleeve('Near sleeve',[(-.54,-.041,.356),(-.392,-.146,.257),(-.273,-.304,.116),(-.136,-.349,.129),(.102,-.293,.246),(.279,-.206,.318)],[.167,.157,.117,.117,.095,.083],camo2,chest,.099)
sleeve('Far sleeve',[(-.41,.29,.322),(-.27,.381,.143),(-.046,.342,.119),(.24,.153,.27)],[.164,.123,.109,.081],camo,chest,.09)
# The gloved hands stay still, resting along the lower silhouette.
for side in [-1,1]:
    g=(.324 if side==-1 else .214,-.113+side*.075,.31)
    oval('Glove',g,(.155,.083,.073),leather,actor,(0,-.22,.07))
    for j in range(4):
        xx=g[0]+.001+j*.035
        oval('Curled leather', (xx,g[1]+side*.047,g[2]+.021-.008*j),(.021,.044,.049-j*.002),leather,actor,(.41*side,.25,.03),18)
    oval('Stitched knuckle guard',(g[0]-.031,g[1]+side*.067,g[2]+.035),(.064,.019,.029),camo2,actor,(.12,.18,-.076),22)
# Rolled seams and worn patches on the stationary glove.
stitch=[]
for j in range(4):
    xx=.325+.035*j
    h=.047-.0017*j
    path=[]
    for k in range(16):
        a=-1.04+k/15*2.34
        path.append((xx+.009*cos(a),-.237-.004*cos(a)+h*.16*sin(a),.337-j*.006+h*sin(a),.7))
    stitch.append(path)
    oval('Ribbed glove inset',(xx+.001,-.223,.311+.007*(3-j)),(.017,.016,.028),camo2,actor,(-.41,.25,.03),26)
lines('Knuckle seams',stitch,leather,actor,.00134,1)
oval('Leather cuff',(.246,-.211,.305),(.055,.092,.079),leather,actor,(.07,-.47,.29),34)
oval('Cuff tape',(.251,-.28,.297),(.051,.023,.062),camo2,actor,(.07,-.54,.31),30)
# Inner opening, entirely hidden in coarsely woven fabric.
oval('Hidden head',(-.087,.052,.557),(.183,.169,.207),veil,chest,(0,.12,0),54)
oval('Shadowed face',(.043,.033,.566),(.096,.134,.147),veil,chest,(0,.03,-.14),48)
for i in range(7):
    oval('Gathered scarf',(.024-.012*i,.05,.343+i*.026),(.152,.168,.046),camo2,chest,(rnd(-.1,.1),rnd(-.13,.09),.08),34)
# A deep hood cut with a ragged scalloped opening, folds gathered at the neck.
def hoodcoord(t,a):
    u=t**.79
    radius=(sin(u*pi*.698)**.7)*(.997+.08*cos(a*2))
    fold=.042*sin(8*a+3*u)+.025*cos(13*a-4*u)+.022*sin(18*a+sin(u*5)+.8)+.035*cos(u*21+4*sin(2*a+u*3))
    dr=radius*(1+fold)
    x=-.397+u*.518+.071*max(0,sin(a))*u**3+.022*cos(3*a)*u+.017*sin(8*a+u)*u
    y=.065+.247*dr*cos(a)-.048*u
    z=.532+.296*dr*sin(a)-.046*(1-u)+.038*u
    if sin(a)<-.23:z-=.084*abs(sin(a))**2*(1-u*.5)
    return V((x,y,z))
n=136;rows=[]
for j in range(62):
    t=(j+.05)/61.05
    rows.append([hoodcoord(t,tau*i/n) for i in range(n)])
hood=rings_mesh('Ripstop cowl',rows,camo,parent=chest,cap=False)
sh=hood.modifiers.new('Rolled seam','SOLIDIFY');sh.thickness=.005
paths=[[(*hoodcoord(t,tau*j/192),.97+.17*sin(.21*j)) for j in range(193)] for t in [.951,1]]
lines('Taupe hem',paths,seam,chest,.0048,1)
lines('Sunward seam',[[(*hoodcoord(.035+.934*k/43,a+.039*sin(k/9)),.9) for k in range(44)] for a in (1.08,1.24,2.12,2.798)],seam,chest,.00226,0)
# Uneven strips of netting and fine loose raffia catch the low sun.
fibermats=[]
for j,c in enumerate([(.118,.094,.054),(.258,.226,.113),(.416,.282,.118),(.468,.424,.276),(.059,.061,.029)]):
    m=mat('Loose bast fiber %d'%j,c,.719);setbs(m,'Sheen Weight',.47);fibermats.append(m)
fiberwind=[]
for band in range(5):
    strands=[]; verts=[];faces=[];weights=[]
    for z in range(278):
        if z<205:
            t=rnd(.03,.964);a=rnd(-.7,3.77)
            basep=hoodcoord(t,a);N=norm((t-.64,cos(a),sin(a)))
        else:
            a=rnd(-.1,3.9);xx=rnd(-.941,-.347);N=norm((-.21,cos(a),sin(a)))
            basep=V((xx,.13,.239))+N*rnd(.252,.342)
        length=rnd(.041,.223)
        vel=V((rnd(-.84,-.22),rnd(-.38,.22),rnd(-.67,.549)))
        d=.001*rnd(.4,1.32)
        path=[]
        for j in range(6):
            t=j/5
            pt=basep+N*(.003+length*(.21*sin(2.1*t)+.18*t))+vel*(t*length)+V((.002*sin(a*14+12*t),.0021*cos(7*t+a),-.24*t*t*length))
            path.append((*pt,1.23-t))
            if z%3==0:
                i=len(verts)
                shift=V((.001,.0035*sin(a),.0035*cos(a)))*rnd(.58,1.69)*(1-t*.72)
                verts.extend([pt-shift,pt+shift]);weights.extend([t,t])
                if j:faces.append((i-2,i-1,i+1,i))
        strands.append(path)
    o=lines('Raffia spray',strands,fibermats[band],chest,.000713)
    fiberwind.append((o,band))
    ribbons=mesh('Faded jute',verts,faces,fibermats[band],parent=chest)
    fiberwind.append((ribbons,band))
# Abstract sealed prop. All forms are solid shells with no working parts.
propbody=turn('One-piece silhouette','x',[(-.33,.036),(-.315,.058),(-.18,.079),(.046,.081),(.399,.072),(.531,.048),(.912,.035),(1.13,.035),(1.188,.046),(1.268,.046),(1.276,.041),(1.279,.001)],prop,(0,-.107,.428),actor)
oval('Soft wrap',(.135,-.101,.487),(.268,.065,.087),camo2,actor,(0,.04,0),38)
turn('Sealed viewing glass','x',[(-.192,.063),(-.181,.075),(-.041,.077),(.031,.065),(.207,.07),(.296,.091),(.36,.107),(.389,.109),(.403,.106),(.404,.098),(.401,.094)],prop,(0,-.103,.592),actor)
turn('Beveled trim','x',[(.371,.109),(.375,.111),(.391,.11),(.394,.109)],propedge,(0,-.103,.592),actor)
turn('Blue perimeter','x',[(.403,.095),(.405,.099),(.407,.098),(.41,.091)],glaze,(0,-.103,.592),actor)
# A shallow convex mirror. Its reflection is calculated by Cycles from the set.
turn('Range reflection','x',[(.407+.0295*(1-(i/32)**2),.094*i/32+.00001) for i in range(32,-1,-1)],glass,(0,-.103,.592),actor,144)
for i in range(12):
    xx=.48+.0215*i
    turn('Canvas wrap','x',[(xx,.051-i*.00093),(xx+.004,.053-i*.00093),(xx+.023,.052-i*.00093)],camo2 if i%4 else seam,(0,-.107,.428),actor,30,.022)
tassels=[]
for j in range(95):
    x=rnd(.478,.731);a=rnd(0,tau);u=rnd(.024,.18)
    tassels.append([(x-t*u,-.108+.054*cos(a)+.027*t*cos(a),.425+.057*sin(a)+.025*sin(a)*t-.067*t*t,1.34-t) for t in (0,.22,.55,1)])
lines('Windblown ties',tassels,seam,actor,.00127)
# Shallow warm bounce just outside the frame.
bounce=light('Warm sand bounce','AREA',(-34.09,-1.74,1.42),(-35.42,0,.54),(1.,.767,.505),16,1.7)
bounce.visible_glossy=False
def figureanim(f):
    chest.location.z=.0061*sin(f*.114+.5)-.005*ss(146,162,f)
    chest.rotation_euler[1]=.009*sin(f*.098)
    for o,band in fiberwind:
        o.rotation_euler[0]=.009*sin(.237*f+band)+.004*sin(.35*f+band*3.1)
        o.location.x=.0033*cos(f*.22+band*2)

