p='boots.py';s=open(p).read()
a=s.index('    P=[]\n    for h,x,y,r,d in legs');b=s.index("    grid(P,'denim'",a)
s=s[:a]+'''    P=[]
    # Each turn of cloth is one sequence of backing, fold crown, lip, tuck and backing.
    # Tip adjacent folds in opposite directions, thinning them at alternate sides.
    profile=PchipInterpolator(a(legs)[:,0],a(legs)[:,1:])
    data=[(h,0,0,0,0) for h in (361,399,438,470,496,514,531,543)]
    for j,(h,bend,amp,width) in enumerate([(557,-13,2,6),(579,10,3.2,6.6),(608,-15,3.6,6.8),(629,11,3.7,6.3),(654,-10,3.6,5.1),(673,6,3.7,4),(688,-3,2.56,2.92)]):
        for k,rad in [(-1.4,.08),(-.58,1.08),(-.07,.89),(.34,-.75),(1.,-.30)]:
            data.append((h+k*width,j,bend,amp,rad))
    data+=[(h,0,0,0,0) for h in (694,699,708)]
    for h,j,bend,amp,rad in data:
        row=[]
        for i in range(20):
            t=i*tau/20
            side=sin(t*q)
            f=ramp(482,565,h)*ramp(699,686,h)
            top=max(0,cos(t))**2*ramp(582,538,h)
            W1=.65*sin(2*t*q+.24*j+.4*q)+.35*cos(3*t*q+.78*j+.3*q)
            W2=.50*cos(3*t*q+j*2.12+q*.79)+.5*sin(2*t*q+j*3.5)
            bh=(7.8*W1+3.06*W2+bend*.47*side)*f*(1-.56*top)
            bh*=ramp(701,664,h)
            x,y,r,d=profile(np.clip(h+bh,361,708))
            k=(h-550)/31+q*.87
            long=sin(t*6+h*.037+q)+.67*cos(t*4-h*.026+q*.7)+.53*sin(t*9+h*.068)
            wrinkle=(amp*rad*(1-top*.64)*(.81+.5*W2)+(1.16+f*.46)*long)*ramp(703,678,h)
            row.append([x*q+(r+wrinkle)*sin(t),y-(d+wrinkle)*cos(t),h+bh])
        P.append(row)
    P=a(P)
    P[1:]=P[1:]*.72+.14*(np.roll(P[1:],1,axis=1)+np.roll(P[1:],-1,axis=1))
''' +s[b:]
s=s.replace('uq=0','uq=0')
s=s.replace("grid([G[-1],np.mean(G[-1],axis=0)+(a(G[-1])-np.mean(G[-1],axis=0))*[.36,.36,.2]],'tread',weight,True,flip=sg<0)","""# Continuous outsole. Bridge opposite points, with a single close row across the ball.
    fore=G[-1][:13];aft=[G[-1][-i%24] for i in range(13)]
    grid(np.stack((fore,aft),axis=1)[1:-1],'tread',weight,flip=sg<0)
    for k,j in ((0,1),(-1,-2)):
        o=obj('Boots | stacked soles')
        o.face([o.add(p,weight) for p in (fore[k],aft[j],fore[j])],[(.5,0),(0,.2),(1,.2)],'tread',flip=(sg<0)^(k==0))""")
s=s.replace('[(619,21.8,21.98,777),(558,38.,24.5,781)]','[(619,20.8,20.19,776.2)]').replace('h0+(784-h0)*k-up','h0+(784-h0)*k-up').replace('    # Lacing flaps','''    # Coarse blocks are inset into the sole. Brisk bevel along the toe rand.
    obj('Boots | oiled leather')
    G=[]
    for h in [753.52,754.64,756.,758.5,761,765,768,771]:
        row=[]
        for t in np.linspace(-1,1,13):
            row.append(outside(h,t*(.49+.62*ramp(753,764,h)),.24+.81*ramp(753,757,h)))
        G.append(row)
    grid(G,'cap',weight,flip=sg<0)
    # Lacing flaps''')
s=s.replace('1.36+(3.78+off)','1.15+(2.07+off)').replace('1.+sin(pi*f)*(2.2+off*.4)','1.+sin(pi*f)*(1.53+off*.4)').replace('coord(0,580,698)','coord(0,582,698)').replace('coord(15*q,576,721+q*2)','coord(15*q,580,721+q*2)')
s=s.replace('(.402-', '(.402-')
open(p,'w').write(s)
