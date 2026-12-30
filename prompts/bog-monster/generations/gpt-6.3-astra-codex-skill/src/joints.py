p='form.py';s=open(p).read()
s+="""
# Align eyelid and eyeball pivots to the final tilt of the snout.
for n,(par,h,t) in B.items():
 if n.startswith(('Eye.','Lid.')):
  h[2]+=2.8
  t[2]+=2.8
"""
s=s.replace(" arm=bone('UpperArm.L',chest,(105,652,167),(146,654,291))",""" mantel=bone('Shoulder.L',chest,(105,652,167),(142,652,152))
 arm=bone('UpperArm.L',mantel,(105,652,167),(146,654,291))""")
s=s.replace('[(0,blend(chest,arm,.47)),(2,arm)',"[(0,blend(mantel,chest,.26)),(1,blend(mantel,arm,.33)),(2.7,arm)").replace('W[rr]=blend(W[rr],arm,.10+.13*sm((202-P[rr][2])/35))','W[rr]=blend(W[rr],mantel,.26+.26*sm((202-P[rr][2])/35))')
s=s.replace("w=blend(chest,'UpperArm.L',sm((root[2]-109)/73)*.74+.26*sm((root[0]-78)/73))","w=blend('Shoulder.L','UpperArm.L',sm((root[2]-158)/67)*.81)")
s=s.replace("w=blend(chest,'UpperArm.L',.74*sm((z-109)/73)+.26*sm((x-78)/73))","w=blend('Shoulder.L','UpperArm.L',sm((z-155)/65)*.8)")
s=s.replace("[(0,blend(chest,t,.08)),(.29,blend(chest,t,.22)),(.53,t),(.78,g)]","[(0,blend(chest,'Shoulder.L',.29)),(.31,'Shoulder.L'),(.56,t),(.78,g)]")
s=s.replace('p+6.5*(cos(t)','p+6.8*(cos(t)').replace('mix(p,P[q],.80)','mix(p,P[q],.91)')
s=s.replace("((14,500,84),0),((18,506,81.3),4.2,4.2),((23,513,76.8),6.5,5.5),((28,519,72.6),9,7)","((10,500,84),0),((14,506,81.3),4.7,4.4),((21,513,76.8),7.1,6.1),((27,519,72.6),9.65,7)")
s=s.replace('((46,548,105),8,7.4),((48,556,105),6.9,5.5),((48,568,101),0)','((45,548,105),8.9,8),((47,556,105),7.8,6.5),((45,569,101),0)')
s=s.replace('((38,526,106),6.1,6.8),((43,538,104),8.1,8.1)','((37.5,526,107),6.9,7.7),((42,538,106),8.7,8.7)')
s=s.replace('    root+=V*(-9*sm(1-f)+4.2*sm(f))','    root+=V*(-7*sm(1-f)+4.2*sm(f))')
s=s.replace('a=cen(rows[1]);b=cen(rows[2])','a=cen(rows[1]);b=cen(rows[2])')
s=s.replace('[(117,606,139,15,-.08),(140,667,134,14.8,.10),(160,641,151,12.4,.13),(139,606,165,13.2,.0),(165,672,168,13.9,.15)]','[(114,619,142,15,-.08),(143,655,141,15,.12),(149,636,153,12,.13),(125,619,166,13.1,.0),(156,656,169,14.2,.12)]')
# seat the near edge of the cap just outside the deltoid surface
s=s.replace('center=A(x,y,z);axis=unit(A(rot,(y-623)*.0025,-1))','center=A(x+7,y-5,z);axis=unit(A(rot,(y-623)*.0025,-1))')
open(p,'w').write(s)
p='animate.py';s=open(p).read()
s=s.replace('def walk(f):','''def shoulder(s,armq,offset=None):
 end='.L' if s==1 else '.R'
 par=world['Ribcage']
 place('Shoulder'+end,par.slerp(armq,.48),offset or xyz())
 place('UpperArm'+end,armq)
def walk(f):''')
s=s.replace("place('UpperArm'+end,armq);place","shoulder(s,armq);place")
s=s.replace("  place(a,world['Ribcage']@armq)","""  chestroll=cu((0,0),(43,0),(51,1),(56,1),(65,0)) if s<0 else 0
  lift=cu((0,0),(11,0),(23,1),(36,1),(47,0),(84,0))
  shiftr=xyz((8*lift+11*chestroll)*s,-8*chestroll,5*lift-13*chestroll)
  shoulder(s,world['Ribcage']@armq,world['Ribcage']@shiftr*scl)""")
s=s.replace("  pb['Pelvis'].keyframe_insert","  for n in ['Shoulder.L','Shoulder.R']:pb[n].keyframe_insert(data_path='location',frame=f,group=n)\n  pb['Pelvis'].keyframe_insert")
s=s.replace('[67,146,203]','[55,136,209]').replace('-(i-1)*.049','-(i-1)*.013').replace('[.87,.954,.18]','[.86,.95,.04]').replace('[.48,.30,.79]','[.385,.43,.66]').replace('[.16,-.14,-.67]','[.42,-.21,-.86]')
s=s.replace('blink*97','blink*101')
open(p,'w').write(s)
p='stress.py';s=open(p).read().replace("place('UpperArm.L',rot(0,-137))","shoulder(1,rot(0,-135),xyz(19,0,13)*scl)");open(p,'w').write(s)
p='paint.py';s=open(p).read()
s=s.replace("window=sm((y-546)/24)", "window=sm((177-z)/29)*sm((y-546)/24)").replace("neckcolor=mix([76,63,39],[122,101,65]","neckcolor=mix([70,60,36],[103,85,56]")
s=s.replace("base-=scalar(10*thigh)","base-=scalar(10*thigh);base+=scalar(thigh)*col([0,0,10])")
s=s.replace("rr-=.038\n  elif tag in ('arm','hand')","rr+=.045*sm((86-z)/15)\n   base-=scalar(6*sm((81-z)/12))\n  elif tag in ('arm','hand')")
s=s.replace('   base+=col([1,2,4])','   base+=col([1,2,4])\n   base-=scalar(44*sm((651-z)/24)*sm((689-y)/54))')
s=s.replace('val+=8+14*np.cos(26*u','val+=13+14*np.cos(26*u')
s=s.replace("   val+=6*sheen+3*under", "   val+=6*sheen+3*under")
s=s.replace("   base+=col([-5,-2,0])","""   base+=col([-5,-2,0])
   # palm thenar pad, transverse creases over flexor sheaths
   pos1=(x-181)*.61-(y-583)*.79
   pos2=z-441
   disk=np.sqrt((pos1/24)**2+(pos2/19)**2)
   line=disk+.035*mar+.014*grain
   val+=palm*(33*bell((line-.68)/.12)-29*bell((line-.89)/.068))*sm((z-411)/16)*sm((471-z)/10)
   val+=palm*bell((pos2-16-.21*pos1)/8)*np.sin(pos2*1.15-.23*pos1)*16
   if part in ('finger','thumb'):
    g=(v-.38+.037*np.cos(u*6.283)+.006*mar)
    h2=(v-.674+.033*np.cos(u*6.283+.42)+.005*mar)
    lobes=sm((np.cos(u*12.566)+.66)/.84)
    val+=lobes*(48*bell((g-.036)/.019)-40*bell(g/.016)+58*bell((h2-.042)/.019)-52*bell(h2/.016))
    val-=30*sm((v-.83)/.11)
    val-=11*sm((.16-v)/.10)
    rr-=.104
""")
s=s.replace("rr-=.31;val+=57*bell","rr-=.35;val+=81*bell").replace("relief*=.22;rr-=.35","relief*=.19;val-=17;rr-=.35")
open(p,'w').write(s)
