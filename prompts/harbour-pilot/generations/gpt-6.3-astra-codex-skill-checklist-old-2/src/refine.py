def replace(path,reps):
    s=open(path).read()
    for a,b in reps:
        if a not in s:print('miss',path,a[:54])
        s=s.replace(a,b)
    open(path,'w').write(s)
replace('oilskin.py',[
('    return dict(col=tint(C,1+grain),bump=.77,rough=.61+.048*wax)','''    # Fresh bruises and worn wax. Bright filaments follow diagonal folds in the oilskin.
    C=C*np.array([.997,.953,.838],dtype='f')
    high=C-gaussian_filter(C,(2.32,2.32,0))
    p=x+.87*y
    w1=noise(p*.55+z*.72,p*1.21-z*.61,6.8)
    w2=noise(p-z*.8,p*.29+z,8.34)
    peal=(.15*g(w1,.085)+.093*g(w2,.092))*S(wax,-.3,.79)
    scrapes=clamp(noise(p+z*.6,z*.55,.96)-1.2)*.17
    worn=(peal+scrapes)*(.61+.69*S(z,412,602))
    C=tint(C+high*.89,1.01+grain)
    C=mix(C,[238,195,141],worn)
    return dict(col=C,bump=.91,rough=.66+.052*wax-.26*worn)'''),
('back=sample(px,np.clip(z,144,599))','back=sample(px,np.clip(z-S(z,552,610)*13.1,144,604))'),
('lower=sample(fx,np.clip(z,419,596))','lower=sample(fx,np.clip(z-S(z,541,608)*10,419,599))'),
('C=stitch(C,(1-v)*603,160*u)','''# stitched hem and reinforced rear seam
    dist=ip(v,(0,510),(26/28,20),(27/28,4),(1,0))
    C=stitch(C,dist,190*u)
    edge=(1-u)*22*w*.078
    C=tint(C,1-.32*g(edge,.68)*S(u,.87,.99)+.11*g(edge-1.53,.68)*S(u,.87,.99))
    C=tint(C,1-.13*g(u-.422,.0033)+.13*g(u-.415,.003))
    C=tint(C,1-.19*g(dist-6,.58)+.13*g(dist-6.86,.75))'''),
('1-.29*g(u-.35,.004)+.13*g(u-.34,.005)-.31*g(u-.65,.004)+.12*g(u-.66,.005)','1-.47*g(u-.35,.006)+.22*g(u-.34,.007)-.48*g(u-.65,.006)+.23*g(u-.66,.006)-.21*g(u-.01,.005)-.21*g(u-.99,.005)'),
('C=mix(C,c,.12)*.945','''C=mix(C,c,.11)*.943
        C=tint(C,1-.34*g(u-.455,.006)-.35*g(u-.96,.006)+.24*g(v-.315,.025)+.17*g(v-.52,.028))'''),
('C=stitch(C,v*87,x+z)','''C=stitch(C,v*87,x+z)
            C=tint(C,1-.21*g(u-.855,.017)+.16*g(u-.895,.027))'''),
('R=cols(s*lerp','R=cols(s*lerp'),
('C*1.085,x','C*1.03,x'),
('ctl[:,:,0]*=s','''# Flare the collar across the centre back and under the rolled scarf
        f=S(ctl[:,:,1],558,600)
        ctl[:,:,0]*=(1+.155*f)*s
        ctl[:,:,1]+=4.1*f
        ctl[:,:,2]+=f*2.2
        ctl[:2,:,2]+=np.array([0.,-.36,-.85,-.77,-.4,0.])'''),
("    for s in [-1,1]:\n        P=panel(s)","""    # Underlap: the vent stays open while a narrow inset protects the back of the legs.
    edges=np.array([[-17,629,446],[17,629,446],[-18,634,509],[18,634,509],[-24,639,559],[24,639,559],[-25,642,601],[25,642,601]])
    vertices=edges.reshape(4,2,3)
    sheet('Storm vent',vertices,lining,(85,242),lambda x,y,z,u,v:Wpair('Hips','Vent',S(z,325,560)),rev=True)
    for s in [-1,1]:
        P=panel(s)"""),
("    def minted(x,y,z,u,v):","    def minted(x,y,z,u,v):"),
("p['metal']=.54","""p['col']=tint(p['col'],1-.43*g(v-.56,.047)+.12*g(v-.42,.054))
        p['metal']=.61"""),
('x+y*','x+y*')])
replace('garb.py',[
('c=sample(1366','c=sample(1366'),
('return dict(col=tint(c,p),bump=2.,rough=.96)','''c=c+(c-gaussian_filter(c,(1.8,1.8,0)))*1.55
    return dict(col=tint(c,p*.947),bump=2.71,rough=.92)'''),
('z+12.3*np.cos(t)','z+11.7*np.cos(t)'),
('26.5+5.8*k+s,34.5+7.2*k+s*1.9','27.3+6.1*k+s,36.9+7.15*k+s*1.9'),
('return x,y,z+11.7','return x+1.67*np.sin(t)*S(y,565,598),y+2.6*S(y,576,600),z+11.7'),
('a=mix(a,rib,S(z,340,343))','''a=mix(a,rib,S(z,340,343))
    # braided cables
    w=(x+8.)%16-8
    strand=4.55*np.sin(z*.157)
    crease=g(abs(w)-5.36,.63)
    shadow=g(w-strand,1.13)
    highlight=g(w-strand-1.41,1.05)
    a=tint(a,1+(.093*highlight-.155*shadow-.155*crease+.041*g(abs(w)-6.72,.8))*S(z,343,339))
    a=a+(a-gaussian_filter(a,(2.1,2.1,0)))*.74'''),
('1.04+.051*grain','.99+.051*grain'),('480,135','480,141')])
replace('fittings.py',[
('xx=-56+a','xx=-55+a'),('514-j*3.61-22.7','515-j*3.21-17.4'),
('zz=365-j*4.56','''# Tuck the return end of each coil behind the lapel.
        yy+=S(-xx,52,63)*S(361-52*np.cos(t),395,311)*9.5
        zz=365-j*4.56'''),
('(.94-.30*g','(.887-.37*g'),
("mat['col']=tint(mat['col'],t)","""mat['col']=tint(mat['col'],t+.19*g(z-286,.33)+.145*g(z-303.3,.56))"""),
("p=brass","p=brass")])
replace('motion.py',[
('rx(-6.5+4.7*cos(a-.62))','rx(-4.45+2.04*cos(a-.69))')])
replace('hair.py',[
('np.linspace(0,8,16)','np.linspace(0,8,22)'),('np.linspace(0,12,31)','np.linspace(0,12,34)'),
('i+s*.05','i+s*.086'),('T=spline(guide,12','T=spline(guide,15'),
('spline(path,21','spline(path,23'),
('a=.98+.10*grain+.067*fine+.086*locks','a=.971+.121*grain+.115*fine+.118*locks'),
('+.077*np.cos','+.082*np.cos'),('1-.23*S(z,38,91)','1-.257*S(z,38,91)'),
('1-.13*g(v,.069)+.1','1-.12*g(v,.06)+.08'),
('(.87','(.87'),
('path=np.column_stack((T,amp*1.35,amp*.83))','path=np.column_stack((T,amp*1.27,amp*.7))'),
('P+=norm*ripple[...,None]','P+=norm*.77*ripple[...,None]'),
("P,strands(55,.99,off=s*10)","P,strands(53,1.,off=s*10)"),
('P[:,:,2]+=1.2*g','P[:,:,2]+=.93*g'),
('(.6*np','(.6*np'),
('s*.05','s*.05')])
replace('portrait.py',[
('skin=skin*.943+4','''skin=skin*.949*np.array([1,.981,.955])+2.9
    skin=skin+(skin-gaussian_filter(skin,(1.65,1.65,0)))*.51'''),
('(194,[202,0,178,0,141][l])','(224,[244,0,197,0,154][l])'),
('q=sample(np.clip(y,529,554)','q=sample(np.clip(y,529,554)'),
('return tint(mix(p,q,S(y,539,558)),1+.045*noise(y,z,.74))','''return tint(mix(p,q,S(y,539,558)),.975+.055*noise(y,z,.74)+.048*noise(x,y+z,1.4))''')])
replace('legs.py',[
('q=tint(q,1+.077','''# Pressed centre fly, seam and scooped folds pooling at the boot tops
    k=abs(x)-ctr
    a=z+8.4*np.sin(k*.069+z*.074)+6.9*np.sin(t*.117)
    folds=.153*np.cos(a*.264)+.083*np.sin(a*.47)
    q=tint(q,1+folds*S(z,551,602)*S(z,656,643)-.27*g(dx-2.5,.76)*S(z,416,390))
    q=tint(q,1+.077'''),
('-.2*fly','-.2*fly'),
('    return dict(col=C,rough=.49','''    sideEdge=abs(x)-right
    vamp=16.8*np.sqrt(clamp((z-741)/16.0))
    seam=S(y,575,560)*g(abs(sideEdge)-vamp,1.12)*S(z,738,744)*S(z,788,771)
    sideSeam=558+10*np.cos((z-739)*.053)
    scuff=g(z-799,4)*S(y,523,501)
    k=1-.33*seam+.18*g(abs(sideEdge)-vamp-.98,.71)*S(z,736,744)*S(z,791,770)*S(y,575,560)
    k+=.17*g(z-654,1.01)+.24*g(z-686,1)-.28*g(z-683,.92)
    k+=(-.26*g(y-sideSeam,1.)+.13*g(y-sideSeam-1.45,.96))*S(z,721,742)*S(z,792,775)
    k-=.39*g(z-803,1.2)*S(y,533,513)
    k+=.38*scuff
    k-=.32*g(sideEdge-1,.94)*S(y,591,607)*S(z,690,701)
    C=tint(C,k)
    C=C+np.clip(C-gaussian_filter(C,(2.6,2.6,0)),-24,24)*.8
    C=mix(C,[191,148,83],S(noise(x+y,z,.93),1.45,2.41)*.67)
    return dict(col=C,rough=.49''')])
# Wrist yaw gives the fan of fingers depth when viewed from the beam.
replace('hands.py',[
('def hand(s):','''def yawhand(p):
    x,y,z=p[...,0],p[...,1],p[...,2]
    return cols(x,y-.49*(abs(x)-145.-.397*(z-344))*S(z,332,370),z)
def hand(s):'''),
('    suf=side(s)\n    # back','    first=len(mesh)\n    suf=side(s)\n    # back'),
("        sheet('Jointed '+digits[k],np.concatenate([start[None],V]),fingertex,(70,118),digitweight(s,k),rev=rev,loop=True,cap=2,joint=shared)","""        sheet('Jointed '+digits[k],np.concatenate([start[None],V]),fingertex,(70,118),digitweight(s,k),rev=rev,loop=True,cap=2,joint=shared)
    for patch in mesh[first:]:
        original=patch.tex
        patch.p=yawhand(patch.p)
        def painted(x,y,z,u,v,original=original):
            yo=y+.49*(abs(x)-145.-.397*(z-344))*S(z,332,370)
            info=original(x,yo,z,u,v)
            c=info['col']
            info['col']=c+(c-gaussian_filter(c,(2.8,2.8,0)))*.62
            return info
        patch.tex=painted""")])
replace('skeleton.py',[('joints[k][i],joints[k][i+1]','yawhand(joints[k][i]),yawhand(joints[k][i+1])')])
