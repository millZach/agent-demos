p='paint.py';s=open('draft8/'+p).read()
s=s.replace('  val+=k*value','  val+=k*value*.51').replace('  relief+=k*style*','  relief+=k*.69*style*')
s=s.replace('base-=np.asarray(k*4.5)','base-=np.asarray(k*2.91)')
s=s.replace('   val+=sm((.7+mar)*.83)*(flare*24-crack*17)','   val+=sm((.7+mar)*.83)*(flare*16-crack*12)')
s=s.replace('    val+=24*sm((y-605)/49)','    val+=19*sm((y-605)/49)')
s=s.replace('   val+=24*sm((y-616)/42)*bell((z-661)/18)','   val+=18*sm((y-616)/42)*bell((z-661)/18)-12*sm((y-668)/24)')
s=s.replace('   val+=12*sm((z-582)/16)','   val+=19*sm((z-582)/16)')
s=s.replace('   base+=col([2,5,8])','   base+=col([1,3,5])')
s=s.replace("  color=base+scalar(val+brush*1.43","""  # Smoother pools with small directional impasto highlights.
  accent=noise(x*.79+.61*mar,1.7*z+.51*x-y*.26+.51*grain,.81*y,3.86)
  specks=sm((accent-.88)*5.0)*sm((.35+grain+.36*mar+.21*large)*.94)
  imp=sm((accent-.63)*6.3)*sm((mar+.13)*.88)*sm((.67-nz)*1.24)
  shine=58*specks+33*imp
  if tag=='torso':shine*=1-valid*.68
  if tag in ('foot','hand'):shine*=.43
  val+=shine
  rr-=.101*imp
  relief+=.08*imp
  if tag in ('torso','arm','leg','face','brow','chin'):
   base+=col([2,1,-3])
   if tag=='torso':
    val-=5.8*sm((y-631)/49)*sm((400-z)/95)
   if tag=='leg':val-=3*sm((481-z)/34)
   if tag=='brow':val+=3.5
  if tag=='hand':
   base+=col([1,0,2])
   if part=='hand':
    val-=13*sm((x-204)/13)*palm*sm((471-z)/14)
   else:
    val-=19*sm((y-557)/28)*dorsal
    base+=col([0,-2,-4])
  if tag=='foot' and part=='toe':
   base+=col([-5,-1,5])
   val-=4*sm((v-.68)/.21)
  color=base+scalar(val+brush*1.43""")
s=s.replace('    val-=44*sm((.38-v)/.20)','    val-=49*sm((.39-v)/.20)')
s=s.replace('    val-=11*sm((607-y)/22)','    val-=19*sm((607-y)/22)')
s=s.replace("    val-=31*sm((.48-v)/.19)","""    val-=27*sm((.61-v)/.29)
    val-=12*sm((v-.59)/.26)
    crest=bell((u-.50+.007*grain)/.018)
    flutes=np.sin(15*np.pi*u+.4*mar+.33*grain)
    val+=sm((v-.35)/.4)*(-22*bell((flutes-.71)/.17)+16*bell((flutes+.68)/.21)+42*crest)
    relief+=.22*flutes""")
s=s.replace('   val-=18*sm((z-266)/26)*sm((448-z)/52)','   val-=22*sm((z-266)/26)*sm((448-z)/52)\n   base+=col([0,0,-3])\n   val+=9.5*sm((z-554)/48)')
s=s.replace('   relief*=1.45;rr-=.045;val+=9;base+=col([6,4,-6])','   relief*=1.45;rr-=.09;val+=9;base+=col([5,3,-9])\n   val+=48*sm((grain+mar*.76+.77*speck-1.31)*3.3)')
s=s.replace('  color-=col([10,3,7])','  color-=col([9,1,7])')
s=s.replace("  color=col([35,28,15])+scalar(grain*3)","  color=col([46,38,23])+scalar(grain*5)")
open(p,'w').write(s)
