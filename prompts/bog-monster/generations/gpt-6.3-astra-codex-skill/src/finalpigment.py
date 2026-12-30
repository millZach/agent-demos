p='paint.py';s=open('draft7/'+p).read()
s=s.replace('rz=center+np.clip(z-center,-width*.8,width*.8)','rz=center-np.interp(y,[760,810,844,881,917,945,970,997,1019],[0,2,8,12,16,20,27,29,26])+np.clip(z-center,-width*.6,width*.6)')
s=s.replace('  color=base+scalar(val+brush*1.43','''  if tag=='torso':
   # deeper flanks, streaks tracking the caudal plates
   val-=12*belly
   val-=4*valid
   ca=sm((y-739)/91)*sm((1022-y)/29)
   run=np.sin(y*.21+(z-.55*y)*.42+mar*.75+grain*.34+ax*.19)
   val+=ca*(25*bell((run-.72)/.18)-21*bell((run+.53)/.33))
   relief+=ca*run*.21
   rr+=.06*ca
  if tag=='leg':
   val-=14*thigh
   val+=12*sm((z-582)/16)
   base+=col([3,3,-2])*scalar(sm((y-673)/19)*bell((z-595)/62))
   base+=col([0,0,5])*scalar(bell((z-492)/23))
  if tag=='foot':
   val+=24*sm((y-616)/42)*bell((z-661)/18)
   if part=='toe':
    val+=17*sm((v-.19)/.38)
    base+=col([1,3,9])*scalar(sm((v-.16)/.44))
    val-=20*bell((v-.87-.017*mar)/.051)
    val+=31*bell((v-.79-.023*mar)/.042)
    rr-=.06
  if tag in ('hand','arm'):
   # smoothly warm over the heel of the hand
   low=sm((z-392)/41)*sm((464-z)/20)
   if tag=='hand':
    if part=='hand':val+=25*dorsal+6*low
    val-=22*palm*sm((x-205)/11)*sm((464-z)/11)
    if part in ('finger','thumb'):
     base+=col([2,5,8])
     h4=.50+.5*np.cos(2*pi*u)
     ring=bell((v-.305+.043*np.cos(2*pi*u+.53)+.006*mar)/.035)+bell((v-.63+.044*np.sin(2*pi*u)+.009*grain)/.032)
     val+=46*ring*sm((.93-h4)/.31)
     val-=32*bell((v-.89+.011*grain)/.035)
     val+=30*bell((v-.835+.018*grain)/.03)
     val+=8.4*sm((z-472)/12)
     rr+=.04
    else:
     # tendons from wrist to each large knuckle
     along=(x-205)*.625-(y-588)*.781
     shift=along+.105*(z-465)+1.2*mar
     for kn in (-23,1,23):
      jointpad=np.sqrt(((shift-kn)/11.5)**2+((z-461)/15.6)**2)
      val+=dorsal*(28*bell((jointpad-.61)/.23)-25*bell((jointpad-.94)/.12)+11*bell((shift-kn)/7))
      relief+=dorsal*.37*bell((jointpad-.62)/.29)
    val+=7*low
   else:
    val+=9*low
  color=base+scalar(val+brush*1.43''')
s=s.replace("val-=12*sm((z-266)/26)*sm((448-z)/52)","val-=18*sm((z-266)/26)*sm((448-z)/52)")
s=s.replace("    val+=16*bell((u-.5)/.061)","    val+=25*bell((u-.5)/.061)")
s=s.replace("    val-=37*sm((.31-v)/.16)","    val-=44*sm((.38-v)/.20)\n    val-=11*sm((607-y)/22)")
s=s.replace("  if tag=='tooth':","""   # ivory glint and dark root at the cuticle
   flashed=bell((nx*.42+ny*.76+nz*.5+.74)/.093)
   val+=65*flashed*bell((v-.49)/.258)+17*bell((v-.42)/.24)-32*bell((v-.25)/.064)
   rr+=.055
  if tag=='tooth':""")
s=s.replace('   val*=.34;rr-=.19;relief*=.17','   val*=.39;rr-=.24;relief*=.17\n   val+=42*bell((v-.55)/.17)*bell((u-.38)/.16)-24*bell((v-.20)/.105)')
s=s.replace('  if tag==\'tongue\':val-=bell(x/3)*20','''  if tag=='tongue':
   midline=bell((x+.3*mar)/1.7)
   fleck=sm((speck+.53*grain-.98)*3)
   val+=10*grain+4*speck+10*bell((ax-5)/5)-26*midline+36*fleck
   val-=35*sm((y-509)/29)
   relief+=.1*grain-.31*midline+.28*fleck
   rr-=.15*fleck+.07
  if tag in ('palette','tonguebed','throat'):
   band=np.cos(.67*(y+ax*.42)+mar*.42)
   val+=8*band+7*speck+10*bell((ax-28)/5)
   val-=27*sm((y-516)/36)*sm((42-ax)/22)
   if tag=='throat':val-=12
   rr+=.14*sm((y-523)/31)
   relief+=.12*band''')
s=s.replace('for tgt,name in [(rgb',"""exec(open('blendseams.py').read())
for tgt,name in [(rgb""")
open(p,'w').write(s)
