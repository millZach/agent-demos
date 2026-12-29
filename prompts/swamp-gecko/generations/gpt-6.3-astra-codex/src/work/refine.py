p='work/model.py'
s=open("work/model0.py").read()
def replace(old,new):
    global s
    assert old in s,old
    s=s.replace(old,new)
replace('centers=[','back=[(x,y,z+.185*smooth((i-15)/5)-.073*smooth((i-24)/8),r,h) for i,(x,y,z,r,h) in enumerate(back)]\ncenters=[')
replace("e+n*(cos(radians(ang))*.506)","e+glance*(cos(radians(ang))*.506)")
replace("    rings=[]\n    for v,r,zz", "    glance=norm(n+s*.273*a+b*.029)\n    ac,bc=axes(glance)\n    bc=-bc\n    rings=[]\n    for v,r,zz")
replace("eye.ring(c,a*rad,b*rad","eye.ring(c,ac*rad,bc*rad")
replace("(.44,0,-.91),.166,.158","(.49,.19,-.91),.154,.158")
replace("1.437,1.253,.291),side(.083,.70,-.54),.18,.196","1.437,1.226,.296),side(.13,.76,-.565),.183,.189")
replace("1.546,1.37,.16),side(.645,-.61,-.48),.161,.107","1.555,1.383,.164),side(.73,-.479,-.471),.169,.113")
replace("1.45,1.424,.216","1.45,1.391,.219")
replace("1.024,.91,.972),side(.92,-.324,-.239),.445,.417","1.079,.91,.936),side(.975,-.226,-.164),.423,.404")
replace("1.19,.77,.9),side(.77,-.503,-.442),.425,.412","1.216,.77,.88),side(.816,-.422,-.39),.411,.401")
# two rounds of local smoothing of the haunch and ankle
replace("    skin.loft(rings,name,vs)",'''    skin.loft(rings,name,vs)
    for _ in range(3):
        moves={}
        for ii in range(1,len(rings)-1):
            r=rings[ii]
            strength=(.29 if ii<=2 else .17 if ii<7 else .36 if ii<=10 else .13) if hind else (.26 if ii<=2 else .119)
            for jj,idv in enumerate(r):
                neighbors=[rings[ii-1][jj],rings[ii+1][jj],r[(jj-1)%20],r[(jj+1)%20]]
                mean=sum((skin.pts[q] for q in neighbors),V())/4
                moves[idv]=skin.pts[idv].lerp(mean,strength)
        for idv,co in moves.items():skin.pts[idv]=co''')
replace("s*.237,-2.517,1.545","s*.237,-2.498,1.54")
replace("bb*.039,nn*.020","bb*.044,nn*.029")
replace("fade=1-(edge/10)**4","fade=1-(edge/10)**2.9")
replace("z0=.937+.045*sin(theta)**2+.313*rise**1.74","z0=.937+.029*sin(theta)**2+.335*rise**1.76")
replace("pr=rad*fade-.012*rise","pr=rad*fade-.012*rise")
replace("z0=1.298-.174*smooth((edge-10)/4)","z0=1.311-.141*smooth((edge-10)/5)")
replace("z=z0+sz*(1+1.22*smooth((edge-10)/3))","z=z0+sz*(.154+1.82*smooth((edge-10)/3))")
replace("c=(x*(1.249+pr),hc-.036+y*(1.091+pr),z)\n            w=wt*.135","c=(x*(1.249+pr),hc-.036+y*(1.091+pr),z)\n            w=wt*.135")
replace("(.927+.024*i,.927+.024*(i+1))","(.93+.023*i,.93+.023*(i+1))")
replace(".86,1.])",".86,.93])")
replace("1.172,1.046,.841,-.023,.251","1.172,1.046,.841,-.023,.216")
# retract mouth pocket fully inward by corner
replace("pr=rad*fade-.012*rise","pr=rad*fade-.012*rise-.037*rise**4")
replace("pr=-.014+(.051 if row==11 else -.023)*smooth((edge-10)/3)","pr=-.014+(.051 if row==11 else -.023)*smooth((edge-10)/3)-.038*(1-smooth((edge-10)/1.6))")
replace("    # nostril","    # nostril")
open(p,'w').write(s)
