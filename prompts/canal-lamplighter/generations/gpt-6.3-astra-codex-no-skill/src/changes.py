p='rig.py';s=open(p).read()
s=s.replace("    for k,ra in poses[A].items():","""    accum={}
    for k,ra in poses[A].items():""")
s=s.replace("        q=ra.to_quaternion().slerp(poses[B][k].to_quaternion(),sstep(t))","""        rb=poses[B][k]
        prev=k[:-1]+str(int(k[-1])-1)
        if prev in accum:
            ra=poses[A][prev].transposed()@ra
            rb=poses[B][prev].transposed()@rb
        step=ra.to_quaternion().slerp(rb.to_quaternion(),sstep(t)).to_matrix()
        accum[k]=accum.get(prev,ident)@step
        q=accum[k].to_quaternion()""")
s=s.replace("(.46,-.80,.39),(-.59,-.72,.45),(-.87,-.05,.48)","(.37,-.895,.25),(-.50,-.824,.34),(-.83,-.16,.56)").replace("(.47,-.8,.36),(-.76,-.57,.31),(-.78,-.03,.62)","(.33,-.89,.3),(-.61,-.735,.29),(-.75,-.14,.65)")
s=s.replace("(.42,-.51,.77),(.05,-.33,.94),(-.24,-.17,.96)","(.468,-.371,.80),(.14,-.31,.94),(-.11,-.185,.97)")
s=s.replace("[-15,-35,-51]","[-33,-68,-97]").replace("[-16,-35,-54]","[-33,-68,-97]")
s=s.replace("(.285+.028*q","(.419+.018*q").replace("(.163+.043*q","(.254+.019*q")
s=s.replace("112,","112,").replace("-62,706,-4","-62,722,-4").replace("119,686,-38","119,695,-36").replace("36,694,-26","36,704,-24")
s=s.replace(".29*fwd+1.4",".247*fwd+1.6").replace(".30*aft-3.2",".26*aft-3.2")
s=s.replace("    return data,location","""    data['Lamp']=data['Hips']@rot(17.5+3.7*sin(2*t-.65),-2+1.5*sin(t),0)
    data['Sash.01']=data['Hips']@rot(24.5+4.2*sin(2*t+.35),1.2+1.7*sin(t),0)
    data['Sash.02']=data['Hips']@rot(26.5+6*sin(2*t-.6),1.2+2*sin(t-.4),0)
    return data,location""")
open(p,'w').write(s)
p='arms.py';s=open(p).read().replace('l1-3.9','l1-5.15').replace('l1+3.9','l1+5.15')
s=s.replace('l1+l2-3.35','l1+l2-3.8').replace('l1+l2+3.35','l1+l2+3.8')
s=s.replace("w=blend(hand,digitname(4,0),.8)","w=blend(hand,digitname(4,0),.73)")
s=s.replace("(.83*B+.55*A", "(.5*B+.866*A").replace("normal=.83*B+.55*A","normal=.5*B+.866*A").replace("cross=.83*A-.55*B","cross=.5*A-.866*B")
open(p,'w').write(s)
p="gear.py";s=open(p).read().replace("-51-.47*(h-350)","-55-.48*(h-350)").replace("(-62,-48.5,346)","(-62,-50.5,346)").replace("(-63,-52,352)","(-63,-54,352)")
open(p,'w').write(s)
