from forge import *
def torsoWt(x,y,z,u=0,v=0):
    if z<157:return Wpair('Neck','Chest',S(z,115,144))
    if z<257:return Wpair('Chest','Spine',S(z,195,257))
    return Wpair('Spine','Hips',S(z,257,312))
def tri(t):return 1-abs((t%2)-1)
def yarn(x,y,z,u,v):
    grain=noise(u*250,v*260)
    angle=2*pi*u*26
    a=np.cos(angle-v*1.6+np.cos(angle*.49)*.6)
    rib=1+.085*a-.14*g(a+1,.28)+.074*grain
    samplex=1482.+tri(u*11)*45
    sampley=415+np.clip((v-.23)*101,0,67)
    base=sample(samplex,sampley)
    return dict(col=tint(base,1.035*rib),rough=.9,bump=1.32)
def knit(x,y,z,u,v):
    # picked-out cables and the ribbed band under the belt
    ph=z+.21*np.sin(x*.22)+.11*np.cos(z*.61)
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
    grain=noise(x*2,z*2)
    wave=np.cos(1.98*x+.22*np.sin(z*.63))
    rib=tint([188,166,138],1+.12*wave-.106*g(wave+1,.28))
    a=mix(a,rib,S(z,340,343))
    a=a+(a-gaussian_filter(a,(1.6,1.6,0)))*.56
    a=tint(a,(1.009+.052*grain+.041*noise(x,z,6))*(1-.23*S(abs(x),24,65))*(1-.16*S(z,270,283)*S(z,319,306)))
    return dict(col=a,bump=.92,rough=.88)
def scarf(x,y,z,u,v):
    c=sample(1366+tri(6*u+v*.25)*53,574+tri(v*2)*144)
    p=(.83+.14*np.sin(23*u+v*5)+.065*noise(x+y,z,.75))
    c=c+(c-gaussian_filter(c,(1.8,1.8,0)))*1.55
    return dict(col=tint(c,p*.93),bump=2.71,rough=.92)
# centre, width and depth of the jumper, also used for contact with the lanyard
jumper=np.array([
(121,0,560,21,26),(131,0,562,33,30),(141,0,564,51,34),(150,0,565,64,39),(163,0,565,68,43),(183,0,563,68,50),(203,0,561,68,55),(222,0,559,67,57),(237,0,558,65,55),(250,0,558,63,52),(267,0,558,62.5,51),(276,0,558,65,52),(281,0,558,64,51),(286,0,558,61,47.5),(296,0,558,61,47.5),(304,0,558,61,47.5),(310,0,558,64,51),(323,0,559,66.5,52),(338,0,561,68,53),(343,0,561.75,68,53.3),(348,0,562,67.7,53.3),(361,0,563,68,54),(365,0,563,68,54),(367,0,563,66,53)],float)
def chest(z,x=0):
    xc,yc,w,d=[np.interp(z,jumper[:,0],c) for c in jumper.T[1:]]
    return yc-np.sqrt(clamp(1-((x-xc)/w)**2))*d
def torso():
    def mod(x,y,z,t,v,st):
        r=(.66*np.cos(t*13+z*.022)+.91*np.sin(t*8-z*.098))*(1-S(z,277,285)*S(z,312,305))
        return x+r*np.sin(t),y-r*np.cos(t)-5*S(y,574,609)+7.4*S(z,154,119)*S(y,564,523),z+.95*np.cos(t*5+1.07)*(S(z,325,355)+g(z-277,8))
    j=ring('Aran jumper',jumper,32,knit,(680,529),torsoWt,mod=mod,cap=2)
    mesh.remove(j)
    P=j.p
    sheet('Aran jumper',P[:,10:23],knit,(386,732),torsoWt,joint='row')
    sheet('Aran jumper',np.concatenate([P[:,22:],P[:,1:11]],axis=1),knit,(216,236),torsoWt,joint='row')
    sheet('Rib underside',np.stack([P[-1],P[-1]*[.01,1,.99]+[0,0,2]]),(118,93,67),(46,12),torsoWt,joint='row')

    def neck(x,y,z,t,v,st):
        r=.27*np.sin(t*26)
        return x+np.sin(t)*r,y-np.cos(t)*r,z+10.4*np.cos(t)+.62*np.sin(3*t+.7)
    ring('Folded rib neck',[(122,0,558,17.5,22),(112,0,558.5,18,23),(108.3,0,558.8,21,26),(106.9,0,559,23,27.5),(107.5,0,559,25.5,29.2),(110.3,0,559,26.5,30.1),(114,0,559,26.1,29),(122,0,560.5,24.5,27.5),(129,0,561.7,25,28.1),(134,0,562,28.1,30),(138,0,562.8,28,31)],56,yarn,(480,141),lambda x,y,z,u,v:Wpair('Neck','Chest',S(z,118,153)),mod=neck)
    # Recessed layer below the two draped turns
    ring('Fold shadow',[(121,0,559,26,32),(124,0,559,27.6,33.5),(130,0,559,28,34.4),(137.6,0,559,26.5,31.5)],29,scarf,(174,37),lambda x,y,z,u,v:Wpair('Neck','Chest',S(z,113,152)),mod=lambda x,y,z,t,v,st:(x,y,z+11.2*np.cos(t)))
    for s in [-1,1]:
        suf=side(s)
        # Flat woollen tails with longitudinal fluting
        st=np.array([(119,22,555,4,7),(130,25.6,541,8,9),(145,25.5,527,9.5,8),(157,25.8,521,10.4,7.5),(171,26.3,515,10.9,7),(190,27.5,507.8,11.5,6.3),(208,28,502.5,12.5,6),(226,29,500,13,5.6),(237-4*s,29.7,500,13.55,5.6)])
        st[:,1]*=s
        def mod(x,y,z,t,v,st):
            return x,y+.8*np.sin(x*1.48+z*.055),z+S(z,200,235)*(-s*(x-s*29.)*.21+1.5*np.sin(x*.33))
        def weight(x,y,z,u,v):
            return Wpair('Chest','Scarf'+suf,S(z,165,237)*.74)
        ring('Pine wool',st,16,scarf,(148,279),weight,mod=mod,cap=2)
        for j in range(8):
            x=s*(17.8+j*3.35)
            y=500-4.*sin(j*pi/7)
            z=235-4*s-1.5*sin(x*.33)-(j-3)*.73
            l=27+rng.normal()*2.1
            line('Fringe',[(x,y,z-3,1.49),(x+s*.9,y-.64,z+l*.44,1.34),(x+s*1.05+sin(j),y+1,z+l-1,1.44),(x+s*1.17+sin(j),y+1,z+l,.87)],1.3,scarf,weight,5,(16,60),cap=2)
        def wrap(x,y,z,t,v,st):
            # peaked and cross-wrapped
            rear=S(y,557,592)
            xx=x+5.53*np.sin(t)*S(y,550,598)
            yy=y+2.37*rear-2.16*S(y,556,518)
            zz=z+11.45*np.cos(t)+s*(np.sin(t*1.3)*7.6*g(t,1.63))+1.3*np.cos(3*t+.3*s)-2.8*rear
            return xx,yy,zz
        rows=[]
        for a in np.linspace(-pi,pi,10):
            k=cos(a)
            rows.append([131+s*3.84+9.64*sin(a),0,558,28.23+6.76*k+s,36.62+7.06*k+s*1.46])
        ring('Scarf wrap',rows,33,scarf,(458,128),lambda x,y,z,u,v:Wpair('Neck','Chest',S(z,113,152)),mod=wrap)
