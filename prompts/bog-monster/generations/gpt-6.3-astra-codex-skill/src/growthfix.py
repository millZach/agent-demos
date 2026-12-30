p='form.py';s=open('draft7/'+p).read()
s=s.replace('   p=onlimb(armrows,3,a)','   p=mix(onlimb(armrows,3,a),cen(armrows[3]),.26)')
s=s.replace('   top=onlimb(armrows,9,a)','   top=mix(onlimb(armrows,9,a),cen(armrows[9]),.36)')
s=s.replace('q=mix(pts[j],pts[j+1],ran(-.20,.46))','h2=ran(.09,.39);q=mix(pts[j],pts[j+1],h2)').replace('ran(16,31),wt(j/9)','ran(16,31),blend(wt(j/9),wt((j+1)/9),h2)')
s=s.replace('   creeper(pts,rand(3.2,6.1),lambda a:ramp(a,[(0,blend(t,fore,.4)),(.32,fore),(.75,g)]),rand(-1,1))','''   def wtrail(a):return ramp(a,[(0,blend(t,fore,.53)),(.32,fore),(.75,g)])
   creeper(pts,rand(3.2,6.1),wtrail,rand(-1,1))''').replace('ran(16,25),fore)','ran(16,25),blend(wtrail(j/7),wtrail((j+1)/7),.22))')
s=s.replace('  if lower:anchor+=V*4.5+ax*.81','  if lower:anchor+=V*4.5+ax*.81\n  if i==2:anchor+=A(-1.05,1.24,.17)').replace('anchor-V*sign*2.9-ax*1.6','anchor-V*sign*2.9-ax*(3.65 if i==2 else 2.21)')
# Lift tip to sculpt a rounder claw, wind moss to the hand.
s=s.replace('  top=A(88,650+sign*42,136);out=A(101,650+sign*59,203)','  top=A(88,650+sign*42,131);out=A(98,650+sign*59,203)')
s=s.replace('b+A(j*rand(.7,1.7),rand(-3,2),j*rand(12,17))','b+A(j*rand(.7,1.7),rand(-3,2),j*rand(12.5,16.2))')
s=s.replace('   end=rand(235,307)','   end=rand(235,308)')
s=s.replace('   a=edge+rand(-34,-12) if sign==-1 else edge+rand(-13,12)','   a=edge+rand(-36,-19) if sign==-1 else edge+rand(-17,9)')
s=s.replace('   pts=[top,mix(top,b,.31)+Y*sign*6,mix(top,b,.68)+X*5,b]','''   if sign<0:b+=A(-4,-7,0)
   pts=[top,mix(top,b,.31)+Y*sign*6,mix(top,b,.68)+X*4,b]''')
# Mouth side offset versus reference profile
s=s.replace('bottom=bot-.6*bell((y-511)/31)-5.2*bell((y-533)/35)+32*sm((y-540)/40)','bottom=bot+1.2*bell((y-511)/31)-3.3*bell((y-533)/35)+30*sm((y-539)/41)')
s=s.replace('  v2-=3.2*bell((c-.5)/.19)','  v2-=2.4*bell((c-.5)/.19)')
s=s.replace('  if j==0:v=98.6+1.65*r','  if j==0:v=98.6+1.65*r\n  v+=1.8*sm((c-.04)/.39)*sm((y-517)/18)*sm((566-y)/21)')
s=s.replace('   if j<.5:\n    root+=V*(-7*sm(1-f)+4.2*sm(f))','   if j<.5:\n    root+=V*(1.9*sm(1-f)+4.2*sm(f))')
s=s.replace('-.17,.12,.49,.95,1.40,1.78','-.18,.12,.49,.95,1.4,1.78')
# Back hand scutes narrow and curl away from palm, the weight-bearing plates taper to a lip.
s=s.replace('V*(28+slant*7.5)+X*4-Y*6','V*(25+slant*6.5)+X*6-Y*6')
s=s.replace('(.21,.77,1,2.6),(.47,1,.87,4),(.68,.81,1,3),(.88,.44,1.05,1.8)','(.21,.72,1,2.4),(.47,1,.87,3.8),(.68,.86,1,3),(.88,.54,1.05,1.75)')
# A long tail with a rounded bend, slight roll at the taper.
s=s.replace('xx-=58*(max(0,(j-36)/14))**3.36','xx-=58*(max(0,(j-34)/16))**2.87')
s=s.replace('xx+=s*sm((j-35)/7)*(1-sm((j-44)/6))*5.4','xx+=s*sm((j-35)/7)*(1-sm((j-44)/6))*5.9')
s=s.replace('25.7*sm((j-36)/14)+6.3*bell((j-40)/3)-5*bell((j-45.6)/2.5)','26*sm((j-36)/14)+5.3*bell((j-40)/3)-4*bell((j-45.6)/2.5)')
s=s.replace('  xx+=s*2.8*bell((j-46)/2.35)','  xx+=s*2.8*bell((j-46)/2.35)\n  if j>=40:zz+=s*6.8*bell((j-45.2)/3.1)+c*1.8*bell((j-46)/2.2)')
s+="""
# Roll the far end of the tail through the plane of curvature.
roundoff(sum(br[38:],[]),2,.29,.05)
"""
open(p,'w').write(s)
