from mesh import *
# Corrections from the turntable
for name,(v,b,f,uv) in objs.items():
    for i,pos in enumerate(v):
        x,y,t=pos
        if 'Plait' in name and t<248:
            from portrait import plait
            cx,cy=plait(t)
            x=cx+(x-cx)*(.82+.16*smooth((t-229)/18))
            y=cy+(y-cy)*(.92+.08*smooth((t-229)/18))+smooth((163-t)/31)*5
        if 'Bob' in name or 'Fringe' in name:
            if t>90 and t<152 and x>33 and y>2:
                y+=6*smooth((x-33)/12)*smooth((t-90)/32)
            if 'Fringe' in name and t<50 and y<7:
                x=x*.975+1.2
            # Taper thin tips clear of face on the profile
            if t>92 and y<-26 and -18<x<12:
                y-=smooth((t-92)/18)*3.7
        if 'Shell sleeves' in name:
            t+=smooth((t-184)/17)*smooth((272-t)/27)*1.7
        if 'Bellows' in name:
            # bring the lid over the pleat
            y=9+(y-9)*1.04
        if 'Cargo trousers' in name or 'Bellows' in name:
            # narrow slightly near top of the thigh
            x*=1.-.018*smooth((t-384)/30)*smooth((538-t)/62)
        v[i]=(x,y,t)
# Slightly grade the strap end and add clearance near the sleeve
for name,(v,b,f,uv) in objs.items():
    for i,(x,y,t) in enumerate(v):
        if 'case' in name.lower() or 'fittings' in name.lower():
            x+=3.7*smooth((t-346)/11)*smooth((-x-89)/13)
        if 'Plait' in name:
            y-=7.5*smooth((t-145)/29)*smooth((257-t)/44)
            y+=6.5*smooth((166-t)/17)*smooth((t-123)/14)
        if 'Cargo trousers' in name:
            x+=sgn(x)*3.8*smooth(abs(x)/3)*smooth((t-424)/31)*smooth((549-t)/53)*smooth((27-abs(x))/22)
        v[i]=(x,y,t)
