# Small extension between the girdles for space to swing the tucked pair of legs.
for i,(x,y,z,w,h) in enumerate(back):
    off=-.12+.375*smooth((i-6)/5)
    back[i]=(x,y+off,z,w,h)
    centers[i].y+=off
    for k in set(rib[i]):skin.pts[k].y+=off
for (s,hind),(nms,lnodes) in legs.items():
    r=limbrings[(s,hind)]
    dx=([0,.119,.20,.25,.264,.26,.235,.206,.189,.177,.17,.17,.17,.17] if hind else
        [0,.088,.167,.215,.227,.227,.22,.199,.18,.161,.148,.14,.14,.14])
    dy=([0,.076,.119,.149,.16,.158,.129,.078,.023,.003,0,0,0,0] if hind else
        [0,-.063,-.115,-.14,-.145,-.136,-.102,-.073,-.042,-.015,0,0,0,0])
    off=.255 if hind else -.12
    dx.append(dx[-1]);dy.append(0)
    for i,row in enumerate(r):
        if i==0:continue
        for k in set(row):
            skin.pts[k]+=V((s*dx[i],dy[i]+off,0))
    for j in range(1,11):
        for k in r[j]:
            if hind:
                skin.w[k]=mixw({'Pelvis':1},weights(nms[0],nms[1],[0,0,.034,.145,.347,.606,.827,.976,1,1,1][j]),[0,.48,.86,1,1,1,1,1,1,1,1][j])
                skin.w[k]=mixw(skin.w[k],nms[2],[0,0,0,0,0,0,0,.04,.218,.495,.787][j])
            else:
                skin.w[k]=mixw({'Chest':1},weights(nms[0],nms[1],[0,0,.05,.182,.407,.66,.881,1,1,1,1][j]),[0,.51,.874,1,1,1,1,1,1,1,1][j])
                skin.w[k]=mixw(skin.w[k],nms[2],[0,0,0,0,0,0,0,.031,.184,.485,.83][j])
    low=r[-1][0]+1
    for k in range(low,low+5*62):
        skin.pts[k]+=V((s*dx[-1],off,0))
    for i,k in enumerate([0,4,9,12,13]):
        lnodes[i]+=V((s*dx[k],dy[k]+off,0))
    # Ease the compressed interior of a bent limb across three rings.
    for _ in range(5):
        moves={}
        for j in range(1,11):
            for t,k in enumerate(r[j]):
                elbow=exp(-.5*((j-4.2)/1.72)**2)*max(0,cos(2*pi*(t-(18.31 if hind else 11.5))/20))**1.35
                ankle=exp(-.5*((j-9)/1.19)**2)*max(0,cos(2*pi*(t-8.33)/20))**1.65 if hind else 0
                alpha=.57*elbow+.54*ankle
                if alpha>0:
                    mean=(skin.pts[r[j-1][t]]+skin.pts[r[j+1][t]])/2
                    moves[k]=skin.pts[k].lerp(mean,alpha)
        for k,co in moves.items():skin.pts[k]=co
