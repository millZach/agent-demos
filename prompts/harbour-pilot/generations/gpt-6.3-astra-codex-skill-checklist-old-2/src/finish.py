def fix(p,a,b):
    s=open(p).read()
    if a not in s:print('miss',p,a[:38])
    open(p,'w').write(s.replace(a,b))
fix('garb.py','return x+r*np.sin(t),y-r*np.cos(t)-5*S(y,574,609)','return x+r*np.sin(t),y-r*np.cos(t)-5*S(y,574,609)+7.4*S(z,154,119)*S(y,564,523)')
fix('garb.py','    for s in [-1,1]:','''    # Recessed layer below the two draped turns
    ring('Fold shadow',[(121,0,559,26,32),(124,0,559,27.6,33.5),(130,0,559,28,34.4),(137.6,0,559,26.5,31.5)],29,scarf,(174,37),lambda x,y,z,u,v:Wpair('Neck','Chest',S(z,113,152)),mod=lambda x,y,z,t,v,st:(x,y,z+11.2*np.cos(t)))
    for s in [-1,1]:''')
fix('garb.py','131+s*4.75+8.8*sin(a)','131+s*3.84+9.64*sin(a)')
fix('garb.py','*8.5*g(t,1.63)','*7.6*g(t,1.63)')
fix('garb.py','1+.096*a-.148*g(a+1,.28)+.084*grain','1+.085*a-.14*g(a+1,.28)+.074*grain')
fix('garb.py','return dict(col=tint(base,.94*rib)','return dict(col=tint(base,1.035*rib)')
# continuous Aran plait
p='garb.py';s=open(p).read()
i=s.index('    ph=z+.32');j=s.index('    grain=noise(x*2',i)
s=s[:i]+'''    ph=z+.21*np.sin(x*.22)+.11*np.cos(z*.61)
    w=(x+8.67+.26*np.sin(z*.125))%17.34-8.67
    # Triple cable knitted over a narrow chevron ground
    p=(ph+abs(w)*.52)*3.03
    ground=.945+.11*np.cos(p)+.042*np.sin(2*p)+.066*noise(x,z,.86)
    base=tint([192,167,134],ground)
    twist=ph*.115-.22
    for k in (-1,1):
        d=w-k*3.18*np.tanh(1.74*np.sin(twist))
        shade=1-.148*g(d-2.61,.63)-.158*g(d+2.55,.63)+.044*g(d+.5,1.09)
        tang=ph+.57*d
        c=sample(1461+tri(d*.24+1)*13,746+tri(tang*.055)*67)
        c=tint(c,shade+.042*np.cos(4*d+.5*ph))
        base=mix(base,c,S(abs(d),3.33,2.13))
    x2=w-3.2*np.tanh(1.74*np.sin(twist))*np.sign(np.cos(twist))
    c2=sample(1461+tri(x2*.24+1)*13,749+tri((ph+.61*x2)*.054)*64)
    c2=tint(c2,1.035-.134*g(abs(x2)-2.54,.68))
    base=mix(base,c2,S(abs(x2),3.33,2.22)*S(abs(np.sin(twist)),.94,.49))
    a=tint(base,1-.157*g(abs(w)-6.1,.58)+.056*g(abs(w)-6.9,.59))
''' +s[j:]
open(p,'w').write(s)
fix('garb.py','return dict(col=a,bump=1.35','return dict(col=a,bump=.92')
fix('oilskin.py',"    ridge=cloth.p[3:17,16].copy()","    ridge=cloth.p[2:18,17].copy()")
fix('oilskin.py',"    line('Sleeve welt',ridge,.745,(94,61,28),wt,4,sz=(8,68),cap=0)","    # seam is textured through the full panel")
fix('oilskin.py','    ridge=cloth.p[2:18,17].copy()','')
fix('oilskin.py','C=stitch(C,(v-.356)*92,x+y)','C=stitch(C,(v-.356)*92,x+y)\n            C=tint(C,1-.19*g(v-.39,.019))')
fix('oilskin.py','            C=stitch(C,v*87,x+z)','            C=stitch(C,v*87,x+z)\n            C=tint(C,1-.19*g(v-.093,.019)*S(u,.3,.7)+.17*g(v-.114,.026))')
fix('oilskin.py','Q[-1,:,2]-=.61','Q[-1,:,2]-=.6')
fix('legs.py','s*65.5,579,26.5,34.2','s*65.5,579,26.5,34.2')
fix('hair.py','(1,527,35,.37)','(.63,527,35,.43)')
fix('hair.py','(18,531,39,.28),(21,532.9,45,1.48)','(16,532,35,.31),(20.6,532,44,1.54)')
fix('hair.py','amp=(np.sin(w*pi)**.35)*r+.36','amp=(np.sin(w*pi)**.48)*r+.22')
fix('hair.py','1.04 if not k else 1.08','1.034 if not k else 1.08')
fix('portrait.py','ball(\'Tragus\',(29.55*s,556.7,74)','ball(\'Tragus\',(29.72*s,555.3,74)')
fix('portrait.py','(30*s,556,68),(31*s,558,66)','(30.75*s,555.7,68),(31.56*s,557.4,66)')
fix('portrait.py',"(31.74*s,557.2,73.65),(1.12,2.22,3.5)","(31.29*s,555.02,74.83),(1.27,1.66,2.24)")
fix('portrait.py',"        ball('Concha',","        line('Antihelix',[(29*s,553,73),(31*s,554.3,71),(32*s,555,75),(31.4*s,555.7,78.2),(29*s,557,80.7)],.794,(154,93,59),'Head',5)\n        ball('Concha',")
fix('portrait.py','skin=skin*.949*np.array([1,.981,.955])+2.9','skin=skin*.945*np.array([1,.985,.95])+2.4')
# keep full texture density on the face. allocate fewer texels to low-detail lining
fix('make.py','build(2560,2560,1.0)','''for p in mesh:
    w,h=p.size
    f={'Lining':.52,'Serge':.745,'Aran jumper':.91,'Tarred boot':.835,'Boot turnback':.79,'Welt':.64,
       'Oilskin':.898,'Oilskin sleeve':.91,'Coiled hawser':.821,'Storm vent':.6,'Lug':.55,'Lens':.19,
       'Scarf wrap':.88,'Turnback':.87,'Swept lock':.895,'Twined lock':.78,'Silver sweep':.95,
       'Palm':.87,'Pine wool':.9,'Jaw • temple':.79,'Storm collar':.94,'Belt':.81}.get(p.name,.955)
    if p.name=='Weathered skin':f=1.065
    p.size=(w*f,h*f)
build(2048,2048,1.,pad=5)''')
fix('pose.py',"D['Hawser']=rx(-33);D['Glass']=rx(-12)","D['Hawser']=rx(-47)@ry(10);D['Glass']=rx(-12)")
fix('assembly.py',"    objs=[o for o in scene.objects if o.type=='MESH' and o.find_armature()==rig]","    objs=sorted([o for o in scene.objects if o.type=='MESH' and o.find_armature()==rig],key=lambda o:o.name)")
fix('motion.py','look(\'Hand\'+n,hand,(76-2.9','look(\'Hand\'+n,hand,(64-2.9')
