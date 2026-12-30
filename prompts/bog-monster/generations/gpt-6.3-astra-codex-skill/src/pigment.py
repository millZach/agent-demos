p='paint.py';s=open('draft6/'+p).read()
s=s.replace('   base=mix(base,[137,110,60],belly*.71)','   base=mix(base,[92,80,43],belly*.63)')
s=s.replace('[381,419,449,474,502,524,542,548,556,568,597]','[381,419,449,476,510,536,558,568,583,597,623]')
s=s.replace('].clip(','].clip(')
s=s.replace('val+=55*specks-6*sm','val+=24*specks-5*sm')
s=s.replace('val+=amount*(96*dot+49*flint+38*glint-21*ink)','val+=amount*(57*dot+28*flint+21*glint-16*ink)')
s=s.replace('brush*=.32','brush*=.48')
s=s.replace('1*grain+15*flake-6*furrows+7*roll','1*grain+4*flake-5*furrows+5*roll')
s=s.replace('val+=lobes*(48*bell((g-.036)/.019)-40*bell(g/.016)+58*bell((h2-.042)/.019)-52*bell(h2/.016))','val+=lobes*(24*bell((g-.036)/.019)-14*bell(g/.016)+32*bell((h2-.042)/.019)-22*bell(h2/.016))')
s=s.replace('val+=19*roll2-32*crease','val+=14*roll2-24*crease').replace('val-=11*sm((.16-v)/.10)','val-=5*sm((.16-v)/.10)')
s=s.replace('val-=line*13;relief-=.23*line','val-=line*6;relief-=.14*line')
s=s.replace('val-=30*sm((v-.83)/.11)','val-=22*sm((v-.83)/.11)')
s=s.replace('   if part==\'toe\':val-=12*sm((y-595)/21)','''   if part=='toe':
    val-=16*sm((y-595)/21)
    val-=29*sm((.78-v)/.39)*sm((647-z)/9)
    val+=24*bell((v-.57+.03*mar)/.04)
    base+=col([4,4,8])*scalar(sm((v-.46)/.28))
   else:
    val-=31*sm((651-z)/13)*sm((683-y)/35)
    # muscles wrapping the upper heel cord
    heel=sm((y-675)/26)
    posh=np.sqrt(((x-112)/32)**2+((z-656)/22)**2)
    val+=heel*(15*bell((posh-.67)/.18)-12*bell((posh-.86)/.085))
    val-=11*sm((y-635)/33)
''')
s=s.replace('    rr-=.104','    rr-=.04')
s=s.replace("   base+=col([-5,-2,0])","""   base+=col([-6,-3,-2])
   val-=32*sm((x-199)/17)*sm((485-z)/23)
   val-=17*sm((175-x)/19)*sm((453-z)/22)
   val-=7*sm((607-y)/31)
   val+=15*sm((y-590)/21)*sm((z-431)/26)
   if part=='hand':val-=30*sm((x-210)/12)*sm((463-z)/16)
""")
s=s.replace('  color=base+scalar(val+brush*1.43','''  # Broad shallow scale outlines, shaded under-cuts and wet broken tips.
  a1=.39*x+.63*y+.26*z
  a2=z+.31*x-.47*y
  if tag=='leg':a1=x+.27*y-.22*z;a2=z+.29*x+.7*y
  if tag in ('arm','hand'):a1=x-.46*y-.4*z;a2=z+.39*y+.58*x
  if tag in ('face','brow','chin'):a1=x-.38*y+.25*z;a2=z+.19*y-.24*x
  if tag=='torso':
   a1=x-.19*y+.21*z
   a2=z+ax*.59-y*.43
  wiggle=1.66*mar+.50*grain+.37*speck+large*.87
  style=sm((mar+.85)/1.62)+.14
  swirl=noise(a1*.62+wiggle,a2*1.43+wiggle*.97,y*.71,8.9)
  layer=noise(a1*.52+6+wiggle,a2*1.43+wiggle*.97+1.96,y*.71,8.9)
  crease=bell((swirl+.41)/.115)
  glisten=bell((swirl+.17)/.105)
  highlight=bell((swirl-.08)/.132)
  bright=bell((layer-.48)/.18)*sm((mar+.16)/.77)
  pool=sm((swirl+.4)/.8)
  k={'hand':.24,'arm':1.18,'foot':.43,'face':1.08,'brow':1.14,'chin':.74,'leg':1.02,'torso':1.1}[tag]
  if tag=='torso':k*=1-.76*valid
  value=style*(-44*crease+33*glisten+18*highlight+8*pool+59*bright)
  val+=k*value
  relief+=k*style*(.38*pool-.36*crease+.28*highlight+.26*bright)
  rr-=.17*k*bright
  base-=scalar(k*4.5)
  # paint the highlight edge of each tendinous band on the limbs
  line=.39*(x+.32*y+.34*z)+np.sin(.079*z+.16*y)+.36*wiggle
  if tag in ('leg','arm'):
   flare=bell((np.sin(line)-.72)/.26)
   crack=bell((np.sin(line)+.12)/.21)
   val+=sm((.7+mar)*.83)*(flare*24-crack*17)
   if tag=='leg':
    val+=24*sm((y-605)/49)*bell((z-496)/23)
    val-=15*sm((z-551)/22)*sm((630-z)/18)
  if tag in ('brow','face'):
   val-=sm((81-z)/14)*8
   val+=9*sm((z-80)/13)
   base+=col([2,-1,-5])
  if tag=='face':
   line=.48*(x+.23*y)+1.7*np.sin(y*.19+.073*x)+.36*mar
   lip=sm((z-83)/13)
   val+=lip*(38*bell(np.sin(line)/.39)-31*bell((np.sin(line)+.72)/.32))
   fold2=bell((ax-13-.39*(y-492)+.52*grain)/2.78)*sm((534-y)/17)
   val-=23*fold2
   relief+=.25*fold2
   # raised bony ridges sweeping up the nose
   val+=13*bell((ax-3.7-.19*(y-482)+.24*mar)/1.6)*sm((541-y)/12)
   val-=12*sm((78-z)/7)
  if tag=='chin':
   val+=sm((z-107)/10)*(12*np.sin(.36*y+.35*x+.45*grain)-9)
  if tag=='torso':
   # shading under chin, at the hip and along the lower lip of the abdominal plates
   val-=12*sm((157-z)/25)*sm((610-y)/30)
   val+=10*sm((606-y)/10)*sm((z-312)/21)*sm((392-z)/16)
  color=base+scalar(val+brush*1.43''')
s=s.replace('   base-=col([2,2,5])','''   base+=col([0,0,-3])
   # irregular chisel marks and hollow flutes
   streak=np.sin(u*38+.51*grain+np.sin(v*8.8)+.21*mar)
   val+=25*bell((streak-.74)/.26)-22*bell((streak+.56)/.34)
   val+=51*bell((v-.74+.066*grain)/.027)*sm((mar+.48)/.56)
   val+=34*sm((speck+.66*grain-1.15)*4)
   val-=12*sm((z-266)/26)*sm((448-z)/52)
   val+=14*sm((z-529)/38)
   relief+=.28*streak
   rr-=.07*sm((stripe+.28)*1.52)''')
s=s.replace("   relief*=1.74","""   cuts=np.sin(2*np.pi*(12*u)+.43*grain+.83*mar+np.sin(v*9+u*11)+.31*speck)
   fine=bell((cuts-.16)/.20)
   white=bell((cuts+.72)/.24)
   val+=fine*30-white*28+12*np.sin(29*u+1.6*mar+grain*1.16)
   if tag=='horn':
    val+=26*bell((v-.69-.12*np.sin(2*pi*u*6)+.035*grain)/.055)
    val-=37*sm((.31-v)/.16)
    val+=32*bell((v-.26+.013*grain)/.024)-29*bell((v-.20+.02*grain)/.021)
    val+=13*sm((speck-.47)*1.3)
   else:
    val+=16*bell((u-.5)/.061)+52*sm((speck+.81*grain-1.13)*4.)
    val-=31*sm((.48-v)/.19)
    val+=24*bell((v-.53+.07*mar)/.045)
   relief+=.16*fine-.26*white
   relief*=1.74""")
s=s.replace('val-=17;rr-=.35;','val-=17;rr-=.35;val+=52*bell((u-.7+.021*grain)/.041);')
s=s.replace('  lip=bell((v-.53)/.042)','  lip=bell((v-.53)/.032)').replace('scalar(83*lip+14*gill','scalar(98*lip-36*bell((v-.465)/.04)+26*gill').replace('  relief=.09*gill','  color-=col([10,3,7])\n  relief=.09*gill')
s=s.replace('  color=mix(color,[247,217,142]','  color=mix(color,[240,209,134]').replace('color=mix([23,17,10]','color=mix([37,27,12]')
open(p,'w').write(s)
