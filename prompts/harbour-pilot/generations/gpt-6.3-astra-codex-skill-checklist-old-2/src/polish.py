def replace(path,reps):
    s=open(path).read()
    for a,b in reps:
        if a not in s:print('miss',path,a[:54])
        s=s.replace(a,b)
    open(path,'w').write(s)
replace('portrait.py',[
("skin=mix(skin,alt,S(y,528,537)*.95)","""fade=S(y,528,538)*.935
    fade=np.maximum(fade,S(abs(x),19.35,22.75)*S(py,115,140)*S(py,185,155))
    skin=mix(skin,alt,fade)
    skin=tint(skin,1+.057*noise(y+z*.276,z,.72)*fade)"""),
("return tint(mix(p,q,S(y,539,558)),.975","return tint(mix(p,q,S(y,539,558)),.94"),
("b=.85*g(abs(t)-(.9-.5*v),.13)+.45*g(t,.21)","b=1.47*g(abs(t)-(.9-.64*v),.13)+.67*g(t,.19)"),
("ball('Ear',(27.25*s,560.8,73.4),(4.2,6.5,10.25)","ball('Ear',(27.65*s,559.4,73.4),(4.95,6.6,10.65)"),
("ball('Concha',(30.75*s,559.6,73.65),(1.08,2.22,3.5)","ball('Concha',(31.74*s,557.2,73.65),(1.12,2.22,3.5)"),
("return mix(p,[141,87,53],.3)","return tint(mix(p,[147,91,55],.36),1-.27*g(y-558.4,2.44)*g(z-73,4.9))")])
replace('hair.py',[
('p[:,0]*=s','p[:,0]*=s'),
("p[:,1]+=s*np.sin(np.linspace(0,5,len(p)))*1.1","""p[:,1]+=s*np.sin(np.linspace(0,5,len(p)))*1.1
            p[:,0]+=s*1.53*S(p[:,2],57,67)
            if k==0:p[:,1]-=.86"""),
("for i in [2,4,6,8]:","""# Fine escaped strands crossing the high temple
        strand=np.array([(19,534,43,.1),(22,533,53,.32),(27,537,61,.29),(36,541,72,.34),
                         (38,544,79,.24),(36,545,87,.17),(34,543,93,.15),(35,541,101,.13),(37,542,108,.065)],float)
        strand[:,0]*=s
        for j in range(2):
            p=spline(strand,24,'c')
            p[:,0]+=s*(np.cos(p[:,2]*.29+s)*1.3+1.51*j)
            p[:,1]-=1.8*j
            p[:,2]+=2.78*(s+j)*S(p[:,2],60,107)
            p[:,3]=np.clip(p[:,3],.064,.35)
            tube('Wisps',p,3,[(164,150,137),(203,191,178)][j],(5,21),lambda x,y,z,u,v,s=s:Wpair('Head','Curl'+side(s),S(z,60,76)),cap=0)
        for i in [2,4,6,8]:""")])
# replace the noisy cable pattern with a continuous, interwoven cable and herringbone
p='garb.py'
s=open(p).read()
i=s.index('    xx=1439');j=s.index('    return dict(col=a,bump',i)
s=s[:i]+'''    ph=z+.32*np.sin(x*.22)+.13*np.cos(z*.61)
    w=(x+7.65+.4*np.sin(z*.125))%15.3-7.65
    # herringbone ground
    p=(ph+abs(w)*.68)*3.53
    density=.91+.074*np.cos(p)+.052*np.sin(2*p)+.065*noise(x,z,.84)
    base=tint([195,172,140],density)
    # crossing cords and plies, offset near the ribs
    for k in [-1,1]:
        centre=k*2.56*clamp((6.15-abs(w))/.48)*np.tanh(2.2*np.sin(ph*.132+1.5))
        d=w-centre
        shade=1-.11*g(d-2.25,.66)-.16*g(d+2.07,.56)+.046*g(d,.78)
        y1=ph+k*1.36*np.cos(.132*ph+1.5)
        c=sample(1467+7.2*tri(d*.345),747+tri(y1*.071)*61)
        c=tint(c,shade)
        base=mix(base,c,S(abs(d),2.71,1.96))
    g1=g(w,5.78)
    twist=ph*.132+1.5
    cable=np.where(abs(np.sin(twist))<.745,1.,0.)
    x2=w-2.5*np.sin(twist)*np.sign(np.cos(twist))
    base=mix(base,sample(1466+tri(x2*.34)*9,752+tri(ph*.064)*57),S(abs(x2),2.46,2.04)*S(abs(np.sin(twist)),.99,.56))
    a=tint(base,1-.17*g(abs(w)-5.4,.64)+.068*g(abs(w)-6.1,.57))
    grain=noise(x*2,z*2)
    wave=np.cos(1.98*x+.22*np.sin(z*.63))
    rib=tint([188,166,138],1+.12*wave-.106*g(wave+1,.28))
    a=mix(a,rib,S(z,340,343))
    a=a+(a-gaussian_filter(a,(1.6,1.6,0)))*.56
    a=tint(a,(1.009+.052*grain+.041*noise(x,z,6))*(1-.23*S(abs(x),24,65))*(1-.16*S(z,270,283)*S(z,319,306)))
''' +s[j:]
s=s.replace("    ring('Aran jumper',jumper,32,knit,(680,529),torsoWt,mod=mod,cap=2)","""    j=ring('Aran jumper',jumper,32,knit,(680,529),torsoWt,mod=mod,cap=2)
    mesh.remove(j)
    P=j.p
    sheet('Aran jumper',P[:,10:23],knit,(386,732),torsoWt,joint='row')
    sheet('Aran jumper',np.concatenate([P[:,22:],P[:,1:11]],axis=1),knit,(216,236),torsoWt,joint='row')
    sheet('Rib underside',np.stack([P[-1],P[-1]*[.01,1,.99]+[0,0,2]]),(118,93,67),(46,12),torsoWt,joint='row')
""")
# widen the rolled scarf over the nape and tuck the ends under collar
s=s.replace('clip((v-.23)*108,0,67)','clip((v-.23)*101,0,67)')
s=s.replace("return x+1.67*np.sin(t)*S(y,565,598),y+2.6*S(y,576,600),z+11.7*np.cos(t)+s*(np.sin(t*1.3)*8.7*g(t,1.63))+2*np.cos(3*t+.3*s)","""rear=S(y,557,592)
            xx=x+5.53*np.sin(t)*S(y,550,598)
            yy=y+2.37*rear-2.16*S(y,556,518)
            zz=z+11.45*np.cos(t)+s*(np.sin(t*1.3)*8.5*g(t,1.63))+1.3*np.cos(3*t+.3*s)-2.8*rear
            return xx,yy,zz""")
s=s.replace('131+s*2+10.9*sin(a)','131+s*4.75+8.8*sin(a)').replace('27.3+6.1*k+s','28.23+6.76*k+s')
s=s.replace('36.9+7.15*k+s*1.9','36.62+7.06*k+s*1.46')
s=s.replace('return dict(col=tint(c,p*.947)','return dict(col=tint(c,p*.93)')
s=s.replace('1+.08*a-.115*g(a+1,.28)+.07*grain','1+.096*a-.148*g(a+1,.28)+.084*grain')
open(p,'w').write(s)
replace('legs.py',[
("    C=tint(C,k)","""    # Curved backstay with a top-stitched counter
    heel=S(y,581,603)
    top=772+.086*sideEdge**2
    high=g(z-top,1.14)
    k+=heel*(.36*high-.35*g(z-top-1.4,1.3)+.24*g(z-801,1.14)+.15*g(z-758,3))
    k*=1-.16*S(z,705,764)*S(z,780,761)
    C=tint(C,k)"""),
("    r+=S(z,536,610)*wrinkles*S(z,660,637)*1.25","    r+=S(z,522,592)*wrinkles*S(z,660,637)*1.48")])
replace('oilskin.py',[
("    # Turnback cuff","""    # Narrow raised sleeve welt follows the upper arm
    # Turnback cuff"""),
("C=tint(C,1-.17*g(u-.41,.009))","C=tint(C,1-.17*g(u-.41,.009))"),
("    tube('Oilskin sleeve',T","    cloth=tube('Oilskin sleeve',T"),
("    # Narrow raised sleeve welt","""    # raised welt
    ridge=cloth.p[3:17,16].copy()
    line('Sleeve welt',ridge,.745,(94,61,28),wt,4,sz=(8,68),cap=0)
    # Narrow raised sleeve welt"""),
("C=sample(921+u*29,197+v*112)","C=sample(921+u*29,197+v*112)"),
("ridges=np.array([[32,532,147,35,530,147]","ridges=np.array([[32,532,147,35,530,147]"),
("R=cols(s*lerp(xx,xf,a),lerp(yy,yf,a)-np.sin(a*pi)*1.35","R=cols(s*lerp(xx,xf,a),lerp(yy,yf,a)-np.sin(a*pi)*2.75"),
("        low=ctl+[0,.15,2.26]","        low=ctl+[0,.15,2.32]"),
("        for a,b,rev in [(ctl[:,-1]","""        # Dark folded facing between the backs of the revers and the coat
        under=ctl[:,0].copy()
        under[:,0]*=.78;under[:,2]+=16
        sheet('Collar facing',np.stack([ctl[:,0],under]),(95,62,31),(40,21),torsoWt,rev=s>0)
        for a,b,rev in [(ctl[:,-1]""")])
