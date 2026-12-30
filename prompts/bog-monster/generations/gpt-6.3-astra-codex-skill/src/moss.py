p='form.py';s=open(p).read()
# elastic webbing across hand fingers and leaner outer arm guard
s=s.replace('  if rr is armrows and j>9:root+=(-Y*5+V*4+X*4)*sm(f)','  if rr is armrows and j>9:root+=(-Y*5+V*4-X*2)*sm(f)').replace('  root+=normal*sm(f)*2.6','''  root+=normal*sm(f)*1.22
  if rr is armrows and j>8:root+=Y*(4-9*sm(f))
  if rr is armrows and j<5:
   root-=V*sm(f)*7.3
   root+=X*(sm(f)*(-1.9)+.17*(90-abs(90-t))*bell((at-1.02)/.73))
   if j<.5:root+=Y*(3.7*cos(radians(t)))''')
s=s.replace('root=mix(root,top,sm(1-f)*.77)','root=mix(root,top,sm(1-f)*.67)').replace('root+=X*(-6*bell((root[2]-145)/24))','root+=X*(-5*bell((root[2]-145)/24))')
s=s.replace('  if rr is legrows and j>16:root+=(-normal*5+V*(6+slant*3.8))*sm(f)','''  if rr is legrows and j>16:
   root+=(-normal*5+V*(3+slant*5.8)-Y*6)*sm(f)
   if t>64 and j>20:root+=V*sm(f)*11-Y*sm(f)*9
  if rr is legrows and 12<=j<13:root+=V*sm(f)*3''')
s=s.replace('  if rr is legrows and j<6:root+=(-Y*5+X*1)*sm(f)','  if rr is legrows and j<6:root+=(-Y*4-X*4)*sm(f)')
s=s.replace('a+(a-90)*.21+rand(-2,2)','a+(a-90)*.15+rand(-5,5)').replace('r,(j,end,lo,hi,num,width,lift)','r,(j,end,lo,hi,num,width,lift)').replace('a-9+rand(-5,5)','a-14+rand(-8,7)')
s=s.replace('(.18,.81,1,2.6),(.45,1,.87,4),(.72,.83,1,3),(.91,.46,1.05,1.8)','(.21,.77,1,2.6),(.47,1,.87,4),(.68,.81,1,3),(.88,.44,1.05,1.8)')
s=s.replace('  at=mix(j,j2,f);an=mix(t,t2,f)+sin(f*pi)*zig','  at=mix(j,j2,f);an=mix(t,t2,f)+sin(f*pi)*zig')
s=s.replace('  w=limbwt(rr,at,an)','  w=limbwt(rr,at,an)')
s=s.replace('[(124,614,133,16,.27),(146,669,131,15,.46),(159,642,147,12.6,.52),(140,600,164,13.6,.26),(166,684,168,14.7,.55)]','[(122,605,137,15,-.08),(154,657,122,15,.15),(165,629,144,12.3,.21),(141,594,161,13.4,.08),(171,659,161,14.2,.22)]')
s=s.replace('axis=unit(A(rot,(y-650)*.005,-1))','axis=unit(A(rot,(y-623)*.0025,-1))').replace('A(-12,-(y-650)*.25,.3)*sm((4-j)/4)','A(-21,-(y-650)*.40,2.3)*sm((4-j)/4)').replace('(.24,-1.32),(.33,-.63),(.49,-.46),(.92,-.18)','(.24,-1.32),(.26,-.62),(.38,-.38),(.89,-.17)')
# Shredded tufts layered into the crossing of the longer blades.
s=s.replace('def growth():','''mossrng=random.Random(322)
def tuft(at,tan,norm,wide,length,wt):
 u=unit(np.cross(tan,norm));v=unit(np.cross(tan,u))
 q=at
 f=[(q,0),(q+tan*.23*length+norm*wide*.69,wide,wide*.68,u,v),(q+tan*.58*length+norm*wide,wide*.75,wide*.54,u,v),(q+tan*length+norm*wide*.85,0)]
 loft(f,wt,'moss',5,quality=.79)
def growth():''')
s=s.replace('a=top+A(side-33,sign*rand(-31,-16),rand(-32,-12))','a=top+A(side-44,sign*rand(-30,-18),rand(-21,-7))').replace('b=out+A(side,sign*rand(-1,6),rand(-16,19))','b=out+A(side,sign*rand(-2,6),rand(-10,18))')
s=s.replace('pts=[a,a+A(8,sign*19,-6),mix(a,b,.33)+Y*(sign*16)-V*14,mix(a,b,.57)+Y*(sign*15)-V*10,mix(a,b,.79)+Y*(sign*4)+X*rand(-4,3),b]','''pts=[a,a+A(16,sign*10,0),mix(a,b,.39)+Y*(sign*12)-V*17,mix(a,b,.62)+Y*(sign*13)-V*14,mix(a,b,.77)+Y*(sign*6)+X*rand(-6,5),b]''')
s=s.replace('p=mix(b,A(b[0]+rand(-11,9),b[1]+rand(-3,3),end),j/4)','p=mix(b,A(b[0]+rand(-4,4),b[1]+rand(-2,2),end),j/4)').replace('   def wt(f):return ramp(f,[(0,blend(chest,t,.39)),(.39,t),(.49,t),(.76,g)])','   def wt(f):return ramp(f,[(0,blend(chest,t,.16)),(.29,blend(chest,t,.49)),(.49,t),(.76,g)])')
s=s.replace('   creeper(pts,rand(4.2,7.9),wt,rand(-.7,.7))','''   creeper(pts,rand(3.2,6.2),wt,rand(-.7,.7))
   # sprouts point out, then droop in the direction of the main blade
   ran=mossrng.uniform
   for j in ([2,3,4,5] if i%3==0 else [3,4]):
    q=mix(pts[j],pts[j+1],ran(-.20,.46))
    tangent=unit(pts[j+1]-pts[j]+A(ran(-8,8),sign*ran(-2,2),3))
    tuft(q,tangent,Y*sign,ran(3.8,6.4),ran(16,31),wt(j/9))''')
s=s.replace('   creeper(pts,rand(4.1,7.6),lambda a:ramp(a,[(0,blend(t,fore,.4)),(.32,fore),(.75,g)]),rand(-1,1))','''   creeper(pts,rand(3.2,6.1),lambda a:ramp(a,[(0,blend(t,fore,.4)),(.32,fore),(.75,g)]),rand(-1,1))
   j=(i%3)+1
   tuft(mix(pts[j],pts[j+1],.22),unit(pts[j+1]-pts[j]+X*ran(-6,6)),Y*sign,ran(3.9,5.8),ran(16,25),fore)''')
s=s.replace('  for i in range(10):\n   side=rand','  for i in range(8):\n   side=rand')
s=s.replace('  for i in range(7):\n   a=edge','  for i in range(6):\n   a=edge').replace('  for i in range(4):\n   a=rand(17','  for i in range(5):\n   a=rand(17')
s=s.replace('rand(4.2,7.9)','rand(3.6,6.0)')
# Add an upturned barb to the tip and start the lateral sweep earlier.
s=s.replace('xx-=53*sm((j-39)/11)**1.56','xx-=53*sm((j-39)/11)**1.23').replace('  yy-=sin(ca)*3.7','  yy-=sin(ca)*3.7').replace('  zz+=cos(ca)*3.7*c*bell((j-46)/2.35)','''  zz+=cos(ca)*3.7*c*bell((j-46)/2.35)
  zz-=7.5*bell((j-44.5)/2.3)
  yy-=2*bell((j-45)/2.8)''')
# Sharper highlights at central ridge
s=s.replace('offset=thick*g*(-c+1.1*absx**1.34-.20)','offset=thick*g*(-c+1.19*absx**1.3-.17)').replace('offset-=scale*10.4*sin','offset-=scale*8.7*sin').replace('pos=center+across*offset+X*cx','pos=center+across*offset+X*cx+axis*scale*2.2*g*cos(t*6+.42*j)')
open(p,'w').write(s)
