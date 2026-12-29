group='06 • Hands'
# Palm and webbing are a single surface with 4 loops coming out of one row and a fifth exiting the thenar pad.
for s in (1,-1):
    side=LR(s)
    palm=[];palmw=[]
    for i,(x0,x1,h0,h1,y,yr) in enumerate([
        (129,154,340,328,586,11),(133,158,346,333,586,11.5),
        (136,163,351,340,586,12),(137,167,355,346,585.5,12.4),
        (138,171,361,352,585,12.2),(139,173,367,360,585,11.5),
        (141,175,373,365,585,10.4),(143,177,380,370,585,9.7),
        (145,182,387,378,585.2,8.7),(146,184.8,392,380.6,585,7.8),
        (146,186.2,396,384,585,6.1)]):
        rr=[]
        for a in (1,-1):
            for k in (range(13) if a>0 else range(12,-1,-1)):
                u=k/12
                x=lerp(x0,x1,u)+sm(i,5,10)*(-1.15*sin(pi*u))
                h=lerp(h0,h1,u)+sm(i,4,9)*3.95*sin(pi*u)-sm(i,8,10)*.65*cos(u*8*pi)
                yo=yr*(.30+.70*sin(pi*u)**.58)+ga(i-4,1.6)*ga(u-.97,.09)*3.1
                yo=lerp(yo,3.3+1.9*sin(pi*(k%3)/3),sm(i,8,10))
                if a==1:
                    yo+=ga(u-.80,.18)*ga(i-5,2.2)*5.75+ga(u-.19,.19)*ga(i-6,2.7)*2.7
                    yo-=ga(u-.46,.22)*ga(i-7,1.6)*2.03
                else:yo+=.74*sin((k-1)*2.094)*ga(i-6,3)
                rr.append([x,y-a*yo-sm(i,3,9)*4*(u-.58)**2*3,h])
        palm.append(rr+[rr[0]])
        palmw.append([mix('Forearm'+side,'Hand'+side,sm(i,0,4))]*27)
    palm=V(palm)
    knuckles=['Little.01'+side,'Ring.01'+side,'Middle.01'+side,'Index.01'+side]
    for i in range(2,11):
        for k in range(27):
            f=k if k<=12 else 25-k if k<26 else 0
            if i>=8:
                d=f/3-.5;idx=int(np.clip(round(d),0,3))
                partner=int(np.clip(idx+(1 if d>=idx else -1),0,3))
                joints=mix(knuckles[idx],knuckles[partner],sm(abs(d-idx),.21,.77))
                palmw[i][k]=mix('Hand'+side,joints,sm(i,7.5,11)*(.69 if k<13 or k==26 else .66))
            elif i<=6:
                palmw[i][k]=mix(palmw[i][k],'Thumb.01'+side,sm(f,6,12)*sm(i,1,4)*sm(i,8,4)*.71)
    grid('Skin'+side,reflect(palm,s),'hand',palmw,flip=s<0,skip={(i,12) for i in range(2,6)},den=3.45,meta=s)
    fingers=[
     ('Little',[(150,582,390),(148.9,582,405),(148.1,580,414),(147.8,577,422)],3.89),
     ('Ring',[(159,584,390),(163,584,409),(166.7,581,421),(170,576,431)],4.46),
     ('Middle',[(169,585,387),(178,585,404),(184,582,416),(189.5,578,426)],4.64),
     ('Index',[(179,584,382),(190,585,393),(199,583,402.5),(205,579,411)],4.58),
     ('Thumb',[(161,582,354),(181.2,579.5,354.8),(191,577,356.6),(202,573,354)],5.9)]
    for k,(name,ps,radius) in enumerate(fingers):
        # align the digit to the sloped knuckle row
        if k<4:
            start=V([palm[-1,j] for j in [k*3+i for i in range(4)]+[25-k*3-i for i in [3,2,1,0]]])
        else:
            start=V([palm[i,13] for i in range(2,7)]+[palm[i,12] for i in range(6,1,-1)])
        centers=V(ps,float)
        if k<4:
            centers[0]=start.mean(0)-unit(centers[1]-centers[0])*4.8
        else:centers[0]=start.mean(0)-[8,0,0]
        names=[name+'.0'+str(i+1)+side for i in range(3)]
        for m,n in enumerate(names):bone(n,reflect(centers[m],s),reflect(centers[m+1],s),names[m-1] if m else 'Hand'+side)
        t0=.454 if k!=4 else .69
        knots=[t0,.62 if k!=4 else .84,.875 if k!=4 else .96,1.04,1.28,1.78,2.02,2.26,2.58,2.78,2.93,3.]
        radii=[1.185,1.035,.992,1.04,.935,.891,.95,.895,.868,.75,.47,0]
        C=CubicSpline([0,1,2,3],centers,bc_type='natural')
        rings=[wrap(start)];W=[['Hand'+side]*(len(start)+1)]
        tngs=[]
        for z,r in zip(knots,radii):
            p=C(z);t=unit(C(z,1))
            if k==4:
                # opposition: nail turns to the outside
                Y=unit(np.cross(t,[0,.36,-1]));X=unit(np.cross(Y,t));phi=.67
            else:
                X=unit(np.cross([0,1,0],t));Y=unit(np.cross(t,X));phi=pi/8
            tngs.append((X,Y,t))
            ang=angles(len(start),phi-pi)
            if k==4:ang=angles(len(start),.27)
            ring=V([p+radius*r*(X*cos(a)+Y*1.039*sin(a)) for a in ang])
            if z==t0:ring=.64*ring+.36*(wrap(start)+t*(2.55 if k<4 else 3.2))
            if z==t0 and k==4:ring[:,0]+=.6;ring[:,1]-=.53
            rings.append(ring)
            wt=bind(z,(0,'Hand'+side),(.53,names[0]),(.84,names[0]),(1.22,names[1]),(1.78,names[1]),(2.25,names[2]))
            W.append([wt]*len(ring))
        grid('Skin'+side,reflect(rings,s),'finger',W,flip=s<0,den=4.65,meta=(s,k),extra=V([[(a-pi/2,z) for a in ang] for z in [0]+knots]))
