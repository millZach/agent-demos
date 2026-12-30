p='paint.py';s=open(p).read()
s=s.replace('   # Chest colour','   # Chest colour').replace('   desc=sm','   desc=sm')
s=s.replace('   base=mix(base,source(y,rz)*.88+9,sm((y-757)/26)*sm((999-y)/44)*sm((np.abs(nx)-.28)/.49)*.73)','''   base=mix(base,source(y,rz)*.88+9,sm((y-757)/26)*sm((999-y)/44)*sm((np.abs(nx)-.28)/.49)*.71)
   base-=scalar(4.3*sm((y-652)/36)*sm((374-z)/37))
   relief+=bell((ax-29)/26)*sm((y-692)/23)*np.sin(z*.21+.09*x+.7*mar)*.53''')
s=s.replace('   base=mix([55,50,31],[91,84,64]','   base=mix([49,45,27],[86,80,60]').replace('base=mix([95,79,48],[148,121,85]','base=mix([89,76,45],[131,108,73]').replace('   rr+=.014','   rr+=.08*sm((82-z)/19)').replace('   if tag==\'face\':','   if tag==\'face\':').replace('  color=base+scalar(val+brush*1.50+1*grain+16*flake-6*furrows+7*roll)','''  # Fine light/dark scales follow the local direction of the hide.
  f1=x+y*.52+.39*mar+1.35*grain
  f2=z+.51*ax+.53*y+1.77*mar+.48*grain
  if tag=='torso':f2=z+.41*ax+.26*y+1.65*mar+.32*grain
  tile=noise(f1*.83,f2*2.13,y*.56+3,5.7)
  ink=bell((tile+.45)/.20)*sm((mar+.57)*1.35)
  glint=bell((tile-.07)/.152)*sm((mar+.4)*1.36)
  flint=sm((speck+grain*.78+.35*fold-1.35)*3.7)
  dot=sm((noise(x*1.24+.76,y,z*1.39-.39,1.26)-1.31)*4.7)
  amount={'hand':.23,'foot':.51,'face':1.03,'brow':.94,'chin':.46}.get(tag,.86)
  if tag=='torso':amount*=1-.64*valid
  if tag=='leg':amount*=.98
  if tag=='arm':amount*=1.02
  val+=amount*(96*dot+49*flint+38*glint-21*ink)
  relief+=amount*(.23*glint-.16*ink+.21*flint)
  rr-=amount*(.08*glint+.09*flint)
  if tag in ('hand','foot'):val-=8*furrows
  if tag=='hand':
   base-=scalar(11*sm((470-z)/26)+5*sm((x-221)/14))
   val-=19*dorsal*sm((484-z)/28)
   val+=bell((y-564)/22)*sm((z-472)/21)*5
   if part in ('finger','thumb'):
    val+=13*bell((v-.48+.02*np.cos(2*pi*u))/.09)-15*bell((v-.86)/.021)
    base+=col([0,2,6])
  if tag=='foot':
   base+=col([3,3,4])
   if part=='toe':val-=12*sm((y-595)/21)
  if tag=='arm':base+=col([0,1,-2])
  if tag=='leg':base+=scalar(13*sm((y-628)/36)*bell((z-496)/32))
  if tag=='torso':base-=scalar(8*sm((y-641)/36)*sm((392-z)/76))
  color=base+scalar(val+brush*1.43+1*grain+15*flake-6*furrows+7*roll)''')
s=s.replace('mix([36,28,15],[103,80,57]','mix([31,26,13],[93,71,50]').replace('   val+=16*bell((v-.77)/.22)-9*bell','   val+=6*bell((v-.77)/.22)-9*bell').replace('   rr-=.115','''   val-=7+15*sm((.64-v)/.41)
   val+=17*bell((v-.815+.032*grain)/.034)*sm((stripe+.84)/1.08)
   val+=40*bell((u-.046-.01*mar)/.015)*sm((v-.37)/.40)
   val-=16*bell((center-.55)/.095)
   rr-=.129''')
s=s.replace('base=mix([58,46,25],[154,132,96],sm((v-.17)/.51))','''base=mix([60,50,28],[171,145,106],sm((v-.18)/.42))
    rib=np.cos(8*pi*u+.29*grain)
    val+=32*sm((v-.41)/.18)*bell((u-.5)/.031)+16*bell((rib-.94)/.11)-19*bell((rib+.86)/.16)
    val+=26*sm((speck-1.03)*2.86)''')
s=s.replace('relief*=.22;rr-=.30;val+=26*bell','relief*=.22;rr-=.31;val+=57*bell').replace('val*=.34;rr-=.16','val*=.34;rr-=.19')
s=s.replace('mix([56,52,17],[133,127,44]','mix([48,46,10],[124,118,34]').replace('mix([170,88,29],[218,147,72]','mix([146,72,18],[198,128,54]').replace('64*lip','83*lip').replace('  color=mix(color,[248,211,137]','  color=mix(color,[247,217,142]')
s=s.replace('  color*=scalar(.55+.45*sm(ao/.94))','  color*=scalar(.51+.49*sm(ao/.94))')
s=s.replace(" Image.fromarray(tgt).save(name+'.png',compress_level=3)",""" surface=Image.fromarray(tgt)
 if name=='Eyes':surface=surface.resize((512,512),Image.Resampling.BOX)
 if name=='Reedmaw_ORM':surface=surface.resize((1024,1024),Image.Resampling.LANCZOS)
 surface.save(name+'.png',compress_level=5)""")
open(p,'w').write(s)
