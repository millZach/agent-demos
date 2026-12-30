p='paint.py';s=open(p).read()
s=s.replace(" tag=C[index][0]",""" part=C[index][0]
 tag={'finger':'hand','thumb':'hand','toe':'foot'}.get(part,part)""")
s=s.replace("base={'tonguebed'","base={'gum':[85,39,32],'tonguebed'").replace("[68,62,40],[95,90,74]","[57,52,30],[81,79,59]").replace('base=mix(base,[103,87,57],warm*.4)','base=mix(base,[99,85,51],warm*.35)').replace('rr=.47+','rr=.40+')
s=s.replace('  val=6*large+3.8*mar+4.3*grain+2.7*speck','  val=4*large+2.8*mar+3.3*grain+1.2*speck').replace('  roll=bell((cell-.33)/.26)','  roll=bell((cell-.33)/.23)').replace('  relief=.38*mar+.17*grain-.44*furrows','  relief=.32*mar+.14*grain-.38*furrows')
s=s.replace('   base=mix(base,[142,120,82],ventral*.89)','   base=mix(base,[140,117,72],ventral*.87)').replace('   base=mix(base,[125,103,68],belly*.68)','   base=mix(base,[137,110,60],belly*.71)').replace('   base=mix(base,source(rx,z)*.80+16,backmask*.56)','''   base=mix(base,source(rx,z)*.85+8,backmask*.63)
   # tendons radiating around the throat and into the armpit
   tendon=sm((z-96)/38)*sm((195-z)/32)*sm((632-y)/28)
   k=np.sin(.31*(ax+.65*z+.92*mar)+.8*np.sin(z*.094))
   val+=tendon*(13*bell((k+.30)/.41)-14*bell((k-.42)/.25))
   relief+=tendon*.54*k''')
s=s.replace('base=mix([74,69,47],[110,102,84]','base=mix([55,50,31],[91,84,64]').replace('base=mix(base,[141,116,82],lip*.76)','base=mix(base,[135,107,72],lip*.67)').replace('base=mix([119,98,62],[159,134,97]','base=mix([95,79,48],[148,121,85]').replace('base-=scalar(16*sm((z-111)/9))','''base-=scalar(16*sm((z-111)/9))
    base=mix(base,[82,70,45],sm((ax-30)/20)*sm((y-538)/36)*.58)
    line=bell((z-97+.06*(y-520))/2.2)
    val-=line*16''')
s=s.replace('   rr-=.074','   rr-=.038').replace('   rr+=.03','   rr+=.014').replace('base+=col([5,4,1])','base+=col([3,3,1])')
s=s.replace('   base=mix(base,[160,139,109],palm*soft*.86)','''   # palmar folds, scales and knuckle skin
   base=mix(base,[170,147,112],palm*soft*.88)
   dorsal=sm((nx*.67+ny*.73+.14)/.84)*sm((z-405)/39)
   base=mix(base,[80,71,47],dorsal*.81)
   if part in ('finger','thumb'):
    base=mix(base,[170,146,110],sm((z-461)/32)*(.78-.52*dorsal))
    val*=.58;relief*=.64
    d=((u+.5)%1)-.5
    for at in ([.37,.66] if part=='finger' else [.29,.63]):
     f=v-at+.036*np.cos(np.pi*2*u)+.010*mar+.007*grain
     crease=bell(f/.019)*(.68+.38*np.cos(u*4*pi))
     roll2=bell((f-.036)/.021)
     val+=19*roll2-32*crease
     relief+=.24*roll2-.49*crease
     rr-=.1*roll2
    rim=bell((v-.88+.028*np.sin(2*pi*u))/.033)
    val-=20*rim
   if part=='hand':
    pad=(np.sqrt(dist(x+.42*grain,z,201,443,31,24))-.76)
    val+=palm*(13*bell((pad+.12)/.09)-24*bell((pad-.035)/.068))
    relief+=palm*.41*bell((pad+.09)/.12)''')
s=s.replace('  if tag in (\'arm\',\'leg\',\'foot\',\'hand\'):',"""  if tag in ('arm','leg','foot','hand'):""")
s=s.replace('    val-=line*12;relief-=line*.21','''    val-=line*12;relief-=line*.21
    base=mix(base,[153,128,89],sm((686-y)/40)*.45)
    if part=='toe':
     base+=col([6,6,6])
     band=np.sin(v*16+mar*.29+np.sin(u*6.283)*.35)
     val-=bell(band/.23)*23
     val+=bell((band-.4)/.21)*15
     relief+=.18*band
     val-=23*bell((v-.83)/.068)
    else:
     tendons=np.cos((x+.33*(y-675))*.185+.4*mar)
     val+=tendons*13*sm((670-z)/20)
     relief+=.55*tendons*sm((664-z)/15)
   if tag=='leg':
    calf=sm((y-622)/36)*bell((z-496)/32)
    base+=scalar(calf*18)
    val+=16*calf*sm((roll-.32)*3)
    # scored muscular shapes, warm wrinkles at the ankle
    gland=bell((z-537)/34)*sm((y-688)/39)
    val+=gland*15*np.cos(z*.53+np.abs(ax-84)*.37+.5*mar)''')
s=s.replace('  brush*=.39','  brush*=.32\n  if tag in (\'hand\',\'foot\'):brush*=.54')
s=s.replace('  rr-=.094*sheen','''  rr-=.088*sheen
  # Short cream strokes on wet hide. More diffuse on ventral skin.
  wet=sm((speck*.62+grain*.57+fold*.13+roll*.4-1.01)*4.4)
  specks=wet*sm((.48-.30*nz+.26*mar)*1.3)
  if tag in ('hand','foot','chin'):specks*=.48
  val+=55*specks-6*sm((-cell-.48)/.13)
  rr-=.11*specks''')
s=s.replace('mix([53,42,29],[118,94,72]','mix([36,28,15],[103,80,57]').replace('   val+=43*bevel','   val+=52*bevel').replace('   rr-=.085','''   val+=16*bell((v-.77)/.22)-9*bell((v-.94)/.023)+30*sm((speck-1.26)*3)
   rr-=.115''')
s=s.replace('base=mix([75,61,34],[174,146,104],sm((v-.02)/.52))','base=mix([58,46,25],[154,132,96],sm((v-.17)/.51))').replace('   relief*=1.68','''   if tag=='horn':
    base-=col([16,14,11])
    val+=13*edge-10*dark-22*bell((v-.21)/.035)
   relief*=1.74''')
s=s.replace('base=mix([56,46,29],[103,92,77]','base=mix([39,30,22],[77,69,61]').replace('relief*=.24;rr-=.20','relief*=.22;rr-=.30;val+=26*bell((u-.20-.016*mar)/.048)-19*bell((v-.23)/.057)')
s=s.replace('base=mix([126,100,68],[230,206,166]','base=mix([114,88,58],[219,192,146]').replace('sat(.44+.13*large+.24*mar','sat(.39+.15*large+.33*mar').replace('relief*=1.14;rr+=.013','''val+=18*bell((mar+.33)/.19)-14*bell((mar-.03)/.15)+10*grain+16*sm((grain-1)*3)
   relief*=1.45;rr-=.045''')
s=s.replace('  color=mix(color,[255,232,164]','  color=mix(color,[248,211,137]').replace('  color=mix([35,27,15],[254,202,93]','  color=mix([23,17,10],[218,158,69]').replace('  rr=.21+0*x','  rr=.25+0*x')
s=s.replace('(.73+.27*sm(ao/.89))','(.55+.45*sm(ao/.94))')
open(p,'w').write(s)
p='material.py';s=open(p).read().replace('default_value=.72','default_value=.46').replace('mesh.materials.append(m);','mesh.materials.append(m);m.use_backface_culling=True;')
open(p,'w').write(s)
p='animate.py';s=open(p).read().replace('axis=xyz(0,0,-1).cross(delta[n])','axis=xyz(0,0,1).cross(delta[n])').replace('blink*111','blink*97').replace('(.31,-.09,-.92),(.27,-.45,-.86)','(.38,-.09,-.91),(.37,-.45,-.86)').replace('(.50,.39,-.75),(.22,-.21,-.95)','(.54,.39,-.75),(.38,-.21,-.95)').replace('[.87,.954,.52]','[.87,.954,.18]').replace('[.48,.30,.66]','[.48,.30,.79]').replace('[.14,-.12,-.52]','[.16,-.14,-.67]')
open(p,'w').write(s)
