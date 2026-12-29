exec(open('tune.py').read().split("change('head'")[0])
p='clothes.py'
s=open(p).read()
s=s[:s.index('    # Painted sample')]+'''    # Vertical wool cable with a seed stitch gutter
    q=(u*8+.34)%1
    x=1429+31*q
    y=717+83*sin(v*5*pi+.47)
    y=639+167*abs(((v*5+.38)%2)-1)
    p=sample(x,y)
    return grade(p,[203,180,151],1.1)+ch(4*sin(380*u+sin(192*v))+grain(u,4))
'''+s[s.index("tile('wool'"):]
s=s.replace("384,504","520,580").replace("patch(S[:17],'wool',body,True,uv=linearuv(41,(a(rows)[:17,0]-121)/227))","""knit_uv=uvgrid(.5+.48*np.clip(np.r_[np.linspace(-1,-.99,10),np.linspace(-.97,.97,21),np.linspace(.99,1,10)],-1,1),ch((a(rows)[:17,0]-121)/227))
patch(S[:17],'wool',body,True,uv=knit_uv)""")
open(p,'w').write(s)
change('clothes',('S[:,:,1]+=','S[:,:,1]-=5*smooth((S[:,:,1]-12)/29)\nS[:,:,1]+='),('130+d*5+cos(angle)*14+4*sin(2*angle+d*2)+4*cos(angle*2)','125+d*6+cos(angle)*14+4*sin(angle*1.4+d*2)*smooth((cos(angle)+1)*.5)+4*cos(angle*2)'),('125+d*6','124+d*7'),('sin(angle*1.4','sin(angle*2'),('-9-(34+1*d)*cos(angle)','-11-(31+1*d)*cos(angle)-5*smooth(-cos(angle))'),('(7.9,6.2)','(8.25,6.3)'),('(25+2*d)','(26+1*d)'),('127,22,-26','128,22,-23'),('145,22,-35','145,22,-33'),('p=p-soften(p,22)*.69+[94,64,30]','p=p-soften(p,22)*.76+[94,65,27]'),('118,81,41','111,77,33'),('q=sample(540+31*sin(u*7.1+v*5+side)+4*cos(v*4),376+215*v+7*sin(11*u))','q=sample(520+160*u+3*sin(v*4),330+252*v+7*sin(11*u))'),('z=sample(569+side*(u-.26)*134,428+159*v+7*cos(30*u-29*v))','z=sample(555+side*(u-.19)*182,369+220*v+6*cos(12*u-9*v))'),('rgbmix(q,z,.72)','rgbmix(q,z,.58)'),('s+=12*G(edge/2)+12*G(bottom/2)-8*G((edge-20)/14)','s+=20*G(edge/2)+16*G(bottom/2)-10*G((edge-20)/14)'),('0,20,109,0,40,135','0,24,119,0,40,135'),('15,17,109,30,35,135','15,21,118,30,35,135'),('24,10,111,49,28,136','24,12,116,49,28,136'),('29,-2,115,58,12,139','29,-2,117,58,12,139'),('0*U,1.25','0*U,1.45'),('U,T[-1]','U,T[-1]'))
