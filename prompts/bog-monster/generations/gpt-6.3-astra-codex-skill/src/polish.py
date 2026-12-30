p='form.py';s=open(p).read()
s=s.replace('wt2=blend(wt2,neck,.64*c*c*sm((y-526)/42))','''insidewt=wt2
  wt2=blend(wt2,neck,.68*c*c*sm((y-524)/43))''').replace('corner+.57+(2.8+2.2*sm(j/4))*c),wt2','corner+.57+(2.1+1.3*sm(j/4))*c),insidewt')
s=s.replace('((28,502,108),0),((32,513,107.5),5.8,6.1),((36,526,106),8.3,9),((40,538,104),9.5,10),((43,548,105),9,9),((46,556,105),7.6,6.4),((47,568,101),0)','((29,502,108),0),((34,513,107.5),5,5),((38,526,106),6.1,6.8),((43,538,104),8.1,8.1),((46,548,105),8,7.4),((48,556,105),6.9,5.5),((48,568,101),0)').replace('lambda p,j:ramp(j,[(0,jaw),(4,jaw),(6,blend(jaw,head,.41))])','lambda p,j:ramp(j,[(0,jaw),(4,jaw),(6,blend(jaw,head,.23))])')
s=s.replace('((0,557,106),0),((0,548,106),22,5),((0,530,105),25,4.8),((0,513,105),22,4.5),((0,497,105),13,3.1),((0,491,105),0)','((0,565,105),0),((0,552,104),24,5.3),((0,542,104),25,5.6),((0,530,104),25,4.8),((0,513,104),22,4.1),((0,497,104),13,3.1),((0,491,104),0)')
s=s.replace('  if j==0:v2=99.35+1.8*r','  if j==0:v2=99.25+1.78*r')
s=s.replace('  if rr is armrows and j>14:root+=(V*(28+slant*7.5)+X*5-Y*4)*sm(f)','''  if rr is armrows and j>14:root+=(V*(28+slant*7.5)+X*4-Y*6)*sm(f)''')
s=s.replace('  if rr is armrows and j<5:\n   root+=X*(-5*bell((root[2]-145)/24))','''  if rr is armrows and j<5:
   root+=X*(-9*bell((root[2]-145)/25))
   if j<.5:
    root+=V*(-9*sm(1-f)+4.2*sm(f))
    root+=Y*(cos(radians(t))*3.4*sm(f))''')
s=s.replace('root=mix(root,top,sm(1-f)*.67)','root=mix(root,top,sm(1-f)*.84)').replace('root+=X*(sm(f)*(-1.9)+.17*(90-abs(90-t))','root+=X*(sm(f)*(-1.9)+.121*(90-abs(90-t))')
s=s.replace('  w=limbwt(rr,at,an)','''  w=limbwt(rr,at,an)
  if rr is armrows and j<5:
   w=blend(chest,'UpperArm.L',sm((root[2]-109)/73)*.74+.26*sm((root[0]-78)/73))''')
s=s.replace('[(122,605,137,15,-.08),(154,657,122,15,.15),(165,629,144,12.3,.21),(141,594,161,13.4,.08),(171,659,161,14.2,.22)]','[(117,606,139,15,-.08),(140,667,134,14.8,.10),(160,641,151,12.4,.13),(139,606,165,13.2,.0),(165,672,168,13.9,.15)]').replace('w=blend(chest,\'UpperArm.L\',.50+.28*sm((z-124)/40))',"w=blend(chest,'UpperArm.L',.74*sm((z-109)/73)+.26*sm((x-78)/73))")
s=s.replace('(.24,-1.32),(.26,-.62),(.38,-.38),(.89,-.17)','(.24,-1.32),(.24,-.64),(.37,-.46),(.91,-.10)')
s=s.replace("[(0,blend(chest,t,.16)),(.29,blend(chest,t,.49)),(.49,t),(.76,g)]","[(0,blend(chest,t,.08)),(.29,blend(chest,t,.22)),(.53,t),(.78,g)]")
s=s.replace('top=A(88,650+sign*42,135);out=A(98,650+sign*56,202)','top=A(88,650+sign*42,136);out=A(101,650+sign*59,203)')
s=s.replace('  for i in range(8):\n   side=rand(-15,12)','  for i in range(8):\n   side=rand(-11,11)').replace('b=out+A(side,sign*rand(-2,6),rand(-10,18))','b=out+A(side,sign*rand(-2,6),rand(-12,15))')
s=s.replace('a=edge+rand(-33,-13) if sign==-1','a=edge+rand(-34,-12) if sign==-1').replace('rand(10,14)+Y*sign*4','rand(11,15)+Y*sign*6')
s=s.replace('  xx-=53*sm((j-39)/11)**1.23','  xx-=53*sm((j-37)/13)**1.57')
s=s.replace('             ', '             ')
s+="""
# Soften the ventral neck join and the continuous heel pad.
roundoff(faceend[0:9]+faceend[32:]+sum([row[:9]+row[-8:] for row in br[:4]],[])+low[-2][3:18],3,.51,.1)
for i,p in enumerate(P):
 x,y,z=p;ax=abs(x)
 if ax>73 and z<281:
  p[0]*=1.-.048*bell((z-143)/39)*sm((ax-73)/54)
 if z>500 and ax>47 and y<775:
  if z>625 and y>649:
   p[1]+=4.2*bell((z-655)/15)*sm((y-678)/27)
  elif z<566:
   p[1]+=7*bell((z-542)/20)*sm((y-696)/35)
 if ax<61 and z<132 and y<602:
  p[2]+=2.8*sm((603-y)/35)*sm((ax+26)/56)
 if ax<53 and y>768 and z>412:
  p[2]+=4*sm((y-768)/45)*sm((955-y)/39)
"""
open(p,'w').write(s)
p='animate.py';s=open(p).read()
s=s.replace('(-.12,-.97,-.06),(-.64,-.73,-.24)','(.06,-.97,-.18),(-.74,-.69,-.075)').replace('(-.16,-.97,-.28),(-.80,-.51,-.33)','(.03,-.97,-.33),(-.79,-.58,-.21)').replace('-jaw*.095','-jaw*.145')
open(p,'w').write(s)
