exec(open('tune.py').read().split("change('head'")[0])
change('head',('p=[xp/4,y,Z(z)]','''# The jaw turns in below the ear. Increase texel space around the profile.
            y-=5.5*G((z-309)/45)*(x/rad)**3
            y-=1.1*G((x-41-(366-z)*.41)/7)*G((z-376)/30)
            p=[xp/4,y,Z(z)]'''),('uvp=[.5+xp/210,sat((z-25)/408)]','''wrap=max(0,np.arcsin(x/rad)-.91)/.661
            turn=wrap**1.24*39+(1-rad/96)*40*(x/rad)**4
            uvp=[.5+np.sign(xp)*(x+turn)/380,sat((z-25)/408)]'''),('uvp=[.995,sat((z-25)/408)]','''p[1]-=5.5*G((z-309)/45)*cos(theta)**4
            uvp=[.5+np.sign(cos(theta)+.001)*(135+54*(1-abs(cos(theta))))/380,sat((z-25)/408)]'''),('UV=np.concatenate([UV,UV[:,-1:]],axis=1)','''for k in range(5):
    sm=(np.roll(H,1,axis=1)+np.roll(H,-1,axis=1)+np.roll(H,1,axis=0)+np.roll(H,-1,axis=0))*.25
    H=rgbmix(H,sm,.65*smooth((H[:,:,2]-83)/12)*smooth((123-H[:,:,2])/15)*(.45+.55*smooth((H[:,:,1]+50)/17)))
offset=6
H,UV,D,BL,BR=[np.roll(A,offset,axis=1) for A in (H,UV,D,BL,BR)]
cw+=offset
UV=np.concatenate([UV,UV[:,:1].copy()],axis=1)
UV[:,-1,0]=.999
UV[:,0,0]=.001'''),('z-=smooth((val-290)/60)*smooth((389-val)/39)*18','z-=smooth((val-284)/60)*smooth((389-val)/39)*22'),('z-290)/60)*smooth((389-z)/39)*4.5','z-284)/60)*smooth((389-z)/39)*5.5'),('x=18+q*62+k','x=18+q*60+k'),('.11+.56','.1+.48'),('-.43,Z(T)','-.26,Z(T)'),('7.05**2','7.05**2'),('for k in range(3):','for k in range(3):'))
change('paint',('u*210-105','u*380-190'),('195+16*sin(x*.45+t*.078)','194+11*sin(x*.21+t*.078)'),('side=grade(q,[152,100,69],.42)+ch(noise(u,73,106)*3+grain(u,2))','''j=sample(1485+np.sign(x)*(60+14*sin(.041*x+.024*t)),250+40*sin(.031*t+.007*x))
    side=grade(rgbmix(q,j,smooth((t-196)/57)),[161,105,70],.52)+ch(noise(u,122,126)*3+grain(u,2))
    side+=ch(-15*G((abs(x)-112)/17)*G((t-230)/31)-19*G((t-325)/23)+7*sin(x*.26+t*.085)*G((t-349)/40))'''),('p=p+ch((151-grey(soften(p,22)))*.31)','''p=p+ch((145-grey(soften(p,24)))*.16)
    p+=.28*(p-soften(p,1.74))
    p+=ch(-9*G((t-140)/26)*G((abs(x)-41)/26))'''),('424,804','716,790'),('skinpaint,.64,0,.26','skinpaint,.73,0,.41'),('1.52))','1.91))'),('cos(ang)\n    rgb=a([166,132,106])','cos(ang)\n    rgb=a([186,151,121])'),('[6,7,2]','[14,9,3]'),('35,0,.05','38,0,.05'))
change('hair',('(.05','(.05')) if False else None
change('hair',('n=20 if k<2 else 12','n=22 if k<2 else 12'),('p+=outward*ch((.55','''p[:,2]-=1.42*G((p[:,2]-27)/9)
        p[:,0]+=s*1.28*G((p[:,2]-55)/19)*sin(t*pi)
        p+=outward*ch((.55'''),('vec=outward)','vec=outward)'),('q[[0,-1]]=p[[0,-1]]','''q[[0,-1]]=p[[0,-1]]
                q=spline(q,17) if len(q)<17 else q
                phase=seq(len(q))'''),('.045+.22*sin(t*pi)','.045+.21*sin(phase*pi)'),('[(22,-1,81),(26,4,86),(23,8,94),(16,8,97),(12,4,96)]','[(20,-6,80),(23,1,86),(21,7,91),(16,8,94),(12,4,96)]'),('t=seq(23)','t=seq(23)'),('18 if j==0 else 13','25 if j==0 else 18'),('(.62 if k==0 else .23)','(.61 if k==0 else .27)'))
with open('hair.py','a') as f:f.write("""
# The forward part is made of short, finer locks rather than a solid fringe.
for s in [-1,1]:
    for j in range(5):
        p=spline([(0.08,-44,35.1),(3,-46.2,33.8),(8,-46.7,32.8),(13,-44,34.6),(17,-40,40),(21,-37,49),(25,-35,55),(31,-29,60),(34,-21,65),(36,-13,72),(33,-11,79)],23)
        q=seq(len(p))
        p[:,0]=s*(p[:,0]+j*.57+sin(q*16+j*.51)*sin(q*pi)*1.55)
        p[:,1]+=sin(j*1.9)*sin(q*15+2.3)-.35*j
        p[:,2]-=sin(q*pi)*(2.35*j+1.77*cos(q*17+s))
        p[:,2]+=1.84*sin(24*q+j*2.4)*smooth((q-.33)/.56)
        tube(p,(.12+.33*sin(pi*q),.15+.85*sin(q*pi)),['locks1','locks3','locks0','locks1','locks3'][j],'Head',4,caps=False,vec=hairNormal(p))
    # Parting at the roots
    for j in range(3):
        p=spline([(0,-46,34),(.7,-46,31),(4,-42,26),(6,-34,23),(8,-24,22),(9,-13,23),(7,5,27)],12)
        p[:,0]=s*(p[:,0]+j*.58)
        p[:,1]+=j*2.84
        tube(p,.25+1.35*sin(seq(12)*pi),'locks1' if j!=0 else 'locks3','Head',5,caps=False)
""")
change('gear',('y-=(1-cos(t))*1.2*j','y-=(1-cos(t))*1.2*j\n    y+=5.3*smooth((-x-49)/11)'),('13.75+1.15*j','13.75+1.54*j'),('(.037','(.037')) if False else None
change('gear',('y-=(1-cos(t))*1.2*j','y-=(1-cos(t))*1.2*j\n    y+=4.5*smooth((-x-49)/10)'),('13.75+1.15*j','13.75+1.24*j'),('44,-51,296','44,-51,296'))
