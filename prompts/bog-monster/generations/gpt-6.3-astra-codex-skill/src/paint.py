from math import pi
# Pigment / relief layers. All pixel values are display sRGB until packing.
reference=np.asarray(Image.open('reference.png'),dtype='f')
softref=nd.gaussian_filter(reference,(3.2,3.2,0))
medref=nd.gaussian_filter(reference,(.65,.65,0))
refdiff=reference-softref
rng=np.random.default_rng(2375)
noisegrid=rng.standard_normal((97,97,97),dtype='f')
rgb=np.full((N,N,3),[92,81,57],np.uint8)
norm=np.full((N,N,3),[128,128,255],np.uint8)
orm=np.full((N,N,3),[255,157,0],np.uint8)
glow=np.zeros((N,N,3),np.uint8)
def sat(x):return np.clip(x,0,1)
def sm(x):
 t=sat(x);return t*t*(3.-2.*t)
def bell(x):return np.exp(-x*x)
def mix(a,b,k):
 a,b=np.asarray(a,'f'),np.asarray(b,'f')
 if np.ndim(k)>0:k=k[:,:,None]
 return a+(b-a)*k
def source(u,v,img=reference):
 return np.stack([nd.map_coordinates(c,[v,u],order=1,mode='reflect') for c in img.transpose(2,0,1)],axis=-1)
def noise(x,y,z,s):
 return nd.map_coordinates(noisegrid,[x/s+13.2,y/s+6.3,z/s],order=1,mode='grid-wrap')
def scalar(a):return a[...,None]
def grad(a,w=1.):
 return np.gradient(nd.gaussian_filter(a,w))
def col(a):return np.asarray(a,np.float32)
def dist(x,y,x0,y0,a,b):return ((x-x0)/a)**2+((y-y0)/b)**2
for index,(pos,nn,ao) in enumerate(charts):
 part=C[index][0]
 tag={'finger':'hand','thumb':'hand','toe':'foot'}.get(part,part)
 x0,y0,w,h=rect[index]
 assert pos.shape==(h,w,3)
 x,y,z=pos.transpose(2,0,1);nx,ny,nz=nn.transpose(2,0,1);ax=np.abs(x)
 v,u=np.mgrid[0:h,0:w].astype('f');u/=w-1;v/=h-1
 large=noise(x,y,z,23)
 mar=noise(x,y,z,9)
 grain=noise(x,y,z,3.3)
 speck=noise(x,y,z,1.52)
 # small asymmetric pools, rippled edges in three dimensions
 warp=mar*1.67+grain*.62
 if tag in ('arm','torso','hand','foot','leg','face','chin','brow'):
  qx=ax+warp+.76*speck
  qy=y+warp*1.4
  qz=z+.36*ax+warp+2*np.sin(ax*.18+y*.03)+.5*grain
  cell=noise(qx*.78,qy*.68,qz*1.42,5.4)
  fold=noise(qx*.9+15,qy*.83,qz*2.1,8)
  furrows=bell((cell+.12)/.19)*sat(.81+fold*.54)
  roll=bell((cell-.33)/.23)*sat(.55+fold*.41)
  pulp=sm((noise(qx/1.5,qy,qz,2.7)-1.06)*2.8)
  small=bell((fold-.18)/.21)
  flake=sm((speck-1.04)*2.55)*sat(.57+.55*mar)
  relief=.32*mar+.14*grain-.38*furrows+.28*roll+.12*cell+.19*pulp+.14*small-.10*speck
  val=4*large+2.8*mar+3.3*grain+1.2*speck-12*furrows+8.6*roll+7.1*pulp+4*small+31*flake
  # Cold olive hide warms gradually on undersides
  base=mix([57,52,30],[81,79,59],sat(.50-.29*nz+.24*large))
  warm=sat(.37+ny*(-.35)+nz*.51+.11*large)
  base=mix(base,[99,85,51],warm*.35)
  rr=.40+.055*mar+.038*grain-.12*roll-.1*pulp
  if tag=='torso':
   # abdomen, breast and throat: retain the hand-painted direction of the original marks
   in_front=sm((653-y)/49)*sm((z-85)/45)
   ventral=in_front*sm((.95-ax/np.interp(z,[110,158,194,227,251,301,344,410],[50,62,85,88,77,60,60,30]))/.39)
   base=mix(base,[140,117,72],ventral*.87)
   cropx=x+250.5
   r=source(cropx,z)
   valid=sm((np.interp(z,[113,130,156,181,223,260,300,344,395,422],[38,49,58,73,78,70,57,51,23,7])-ax)/9)*sm((z-115)/12)*sm((424-z)/21)*in_front
   # Chest colour and scar. Retain broken highlights and sharp crease detail.
   refhigh=source(cropx,z,refdiff)
   rb=r*col([.90,.91,.95])+col([8,8,5])+refhigh*.28
   base=mix(base,rb,valid*.95);val*=1-.55*valid
   relief+=valid*(.013*refhigh[:,:,0]+.011*(r[:,:,0]-109))
   rr-=valid*.068
   # Neck and scapulae, rump, side and underside of tail
   desc=sm((y-685)/40)*sm((z-320)/108)
   caudal=sm((y-712)/34)
   belly=sm((nz-.09)*1.58)*caudal*sm((z-315)/90)
   base=mix(base,[92,80,43],belly*.63)
   backmask=sm((y-652)/40)*sm((z-69)/43)*sm((370-z)/55)*sm((ax-np.interp(z,[90,150,245,344],[44,54,41,37]))/11)*sm((82-ax)/11)
   rx=1298+x
   base=mix(base,source(rx,z)*.85+8,backmask*.63)
   # tendons radiating around the throat and into the armpit
   tendon=sm((z-96)/38)*sm((195-z)/32)*sm((632-y)/28)
   k=np.sin(.31*(ax+.65*z+.92*mar)+.8*np.sin(z*.094))
   val+=tendon*(13*bell((k+.30)/.41)-14*bell((k-.42)/.25))
   relief+=tendon*.54*k
   # Side strokes from tail, inside the side silhouette
   center=np.interp(y,[706,748,780,810,844,881,917,945,970,997,1019],[381,419,449,476,510,536,558,568,583,597,623])
   width=np.interp(y,[719,789,851,927,984,1019],[42,39,27,17,9,1])
   rz=center-np.interp(y,[760,810,844,881,917,945,970,997,1019],[0,2,8,12,16,20,27,29,26])+np.clip(z-center,-width*.6,width*.6)
   base=mix(base,source(y,rz)*.88+9,sm((y-757)/26)*sm((999-y)/44)*sm((np.abs(nx)-.28)/.49)*.71)
   base-=scalar(4.3*sm((y-652)/36)*sm((374-z)/37))
   relief+=bell((ax-29)/26)*sm((y-692)/23)*np.sin(z*.21+.09*x+.7*mar)*.53
  elif tag in ('face','brow','chin'):
   lip=sm((z-85)/20)
   light=sm((573-y)/80)
   base=mix([49,45,27],[86,80,60],sat(.52-nz*.50+.20*large+.05*mar))
   base=mix(base,[135,107,72],lip*.67)
   scar=0
   if tag=='chin':
    base=mix([89,76,45],[131,108,73],sm((555-y)/83))
    base-=scalar(16*sm((z-111)/9))
    base=mix(base,[82,70,45],sm((ax-30)/20)*sm((y-538)/36)*.58)
    line=bell((z-97+.06*(y-520))/2.2)
    val-=line*16
   if tag=='brow':
    base=mix(base,[60,54,37],sm((z-69)/14)*sm((y-503)/16)*.68)
   if tag=='face':
    sockets=sm((ax-23)/10)*sm((y-507)/15)*sm((553-y)/14)*sm((z-68)/11)*sm((93-z)/7)
    base=mix(base,[46,39,25],sockets*.87)
    # engraved central nasal ridges
    f=sm((y-471)/12)*sm((541-y)/25)
    stripe=bell((ax-5.5-.13*(y-482)+.9*mar)/1.6)*f
    val+=stripe*14;relief+=.35*stripe
    lipline=bell((z-99+4*sm((y-495)/20))/2.5)
    val-=9*lipline
   val+=5*grain+1.5*mar
   rr+=.045*sm((86-z)/15)
   base-=scalar(6*sm((81-z)/12))
  elif tag in ('arm','hand'):
   front=sm((-ny+.04)*1.36)
   soft=sm((z-396)/50)
   palm=sm((-nx*.72-ny*.67+.46+.13*mar)/.98)
   if tag=='hand':
    soft=np.maximum(soft,sm((z-399)/43))
    palm=np.maximum(palm,sm((z-449)/60)*.94)
    base=mix(base,[123,101,67],sm((z-420)/60)*.88)
    # fine compression creases over the small joints
    line=bell((np.sin(z*.31+x*.08+y*.06+.25*grain))/.34)*sm((z-460)/24)
    val-=line*6;relief-=.14*line
    rr+=.165*sm((82-z)/19)
   # palmar folds, scales and knuckle skin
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
     val+=14*roll2-24*crease
     relief+=.24*roll2-.49*crease
     rr-=.1*roll2
    rim=bell((v-.88+.028*np.sin(2*pi*u))/.033)
    val-=20*rim
   if part=='hand':
    palm_pad=(np.sqrt(dist(x+.42*grain,z,201,443,31,24))-.76)
    val+=palm*(13*bell((palm_pad+.12)/.09)-24*bell((palm_pad-.035)/.068))
    relief+=palm*.41*bell((palm_pad+.09)/.12)
   fore=sm((z-314)/39)*sm((408-z)/42)
   base=mix(base,[103,92,65],fore*.49)
   shade=sm((z-232)/19)*sm((300-z)/27)*front
   base=mix(base,source(250+x,z)*.78+13,shade*.63*sm((149-x)/25)*sm((x-95)/17))
  else:
   # thigh, calf, ankle and foot
   bottom=sm((z-604)/51)
   under=sm((nz+.26)/1.1)
   if tag=='leg':
    thigh=sm((z-347)/25)*sm((465-z)/22)*sm((-ny-.15)/.66)*sm((94-x)/20)*sm((x-39)/24)
    base=mix(base,source(x+250,z)*.83+12,thigh*.76)
    base=mix(base,[135,110,73],sm((y-698)/34)*sm((z-495)/29)*.89)
    rr-=sm((465-z)/95)*.034
   base=mix(base,[131,107,72],bottom*(.66+.18*under))
   if tag=='foot':
    base=mix(base,[161,135,98],sm((631-y)/47)*.85)
    val-=sm((z-665)/9)*31
    line=bell(np.sin(y*.31-x*.04+.1*mar)/.28)*sm((621-y)/22)
    val-=line*12;relief-=line*.21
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
    val+=gland*15*np.cos(z*.53+np.abs(ax-84)*.37+.5*mar)
  # Pull short, broken brush strokes from the turnaround. Mirrored tile boundaries
  # have zero jump, and 3D warping breaks up repetition over broad areas.
  def reflect(a,r):return r-np.abs((a%(2*r))-r)
  v1=reflect(.83*x+.40*y+.74*warp+12*large,31)
  v2=reflect(.85*z+.27*ax-.23*y+.26*warp+6*mar,32)
  v3=reflect(.84*y+.23*x+1.1*warp,25)
  brush=source(1855+v1,397+v2,refdiff)[:,:,0]*.43+source(1251+v3,161+v2,refdiff)[:,:,0]*.82
  brush*=.48
  if tag in ('hand','foot'):brush*=.54
  if tag=='torso':brush*=1-.62*valid
  relief+=brush*.015
  sheen=sm((brush+2)/21)
  if tag in ('arm','leg','foot','hand'):
   base+=col([5,4,3])
   val+=6*sheen+3*under if tag in ('leg','foot') else 7*sheen
   rr-=.038
  if tag in ('face','brow','chin'):
   base+=col([1,1,-3])
   rr+=.165*sm((82-z)/19)
   val+=4*sheen+5*roll
  if tag=='torso':
   base+=scalar(12*sm((z-211)/57)*sm((615-y)/38)+4*belly)
   val+=5*sheen
  rr-=.088*sheen
  # Short cream strokes on wet hide. More diffuse on ventral skin.
  wet=sm((speck*.62+grain*.57+fold*.13+roll*.4-1.01)*4.4)
  specks=wet*sm((.48-.30*nz+.26*mar)*1.3)
  if tag in ('hand','foot','chin'):specks*=.48
  val+=24*specks-5*sm((-cell-.48)/.13)
  rr-=.11*specks
  # Fine light/dark scales follow the local direction of the hide.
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
  val+=amount*(57*dot+28*flint+21*glint-16*ink)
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
   if part=='toe':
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

  if tag=='arm':base+=col([0,1,-2])
  if tag=='leg':base+=scalar(13*sm((y-628)/36)*bell((z-496)/32))
  if tag=='torso':base-=scalar(8*sm((y-641)/36)*sm((392-z)/76))
  if tag in ('arm','torso','leg'):base-=col([1,2,7])
  if tag=='leg':
   base-=scalar(10*thigh);base+=scalar(thigh)*col([0,0,10])
   base+=scalar(9*sm((z-542)/51))
  if tag=='foot':
   base+=scalar(14*sm((y-580)/54)*sm((721-y)/38))
   base+=col([1,2,4])
   base-=scalar(44*sm((651-z)/24)*sm((689-y)/54))
  if tag=='hand':
   base+=scalar(15*sm((457-z)/22)*palm-24*sm((x-207)/17)*sm((472-z)/21))
   base+=col([-6,-3,-2])
   val-=32*sm((x-199)/17)*sm((485-z)/23)
   val-=17*sm((175-x)/19)*sm((453-z)/22)
   val-=7*sm((607-y)/31)
   val+=15*sm((y-590)/21)*sm((z-431)/26)
   if part=='hand':val-=30*sm((x-210)/12)*sm((463-z)/16)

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
    val+=lobes*(24*bell((g-.036)/.019)-14*bell(g/.016)+32*bell((h2-.042)/.019)-22*bell(h2/.016))
    val-=22*sm((v-.83)/.11)
    val-=5*sm((.16-v)/.10)
    rr-=.04

  if tag in ('torso','chin'):
   window=sm((177-z)/29)*sm((y-546)/24)*sm((615-y)/32)*sm((z-91)/29)*sm((72-ax)/24)
   neckcolor=mix([70,60,36],[103,85,56],sm((z-115)/41))
   neckcolor+=scalar(9*mar+4.3*large+8.6*bell((np.sin((ax+.57*z+.58*mar)*.32)-.26)/.41))
   base=mix(base,neckcolor,window);val*=1-window*.4
  # Broad shallow scale outlines, shaded under-cuts and wet broken tips.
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
  val+=k*value*.51
  relief+=k*.69*style*(.38*pool-.36*crease+.28*highlight+.26*bright)
  rr-=.17*k*bright
  base-=np.asarray(k*2.91)[...,None]
  # paint the highlight edge of each tendinous band on the limbs
  line=.39*(x+.32*y+.34*z)+np.sin(.079*z+.16*y)+.36*wiggle
  if tag in ('leg','arm'):
   flare=bell((np.sin(line)-.72)/.26)
   crack=bell((np.sin(line)+.12)/.21)
   val+=sm((.7+mar)*.83)*(flare*16-crack*12)
   if tag=='leg':
    val+=19*sm((y-605)/49)*bell((z-496)/23)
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
  if tag=='torso':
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
   val+=28*sm((z-582)/16)
   base+=col([3,3,-2])*scalar(sm((y-673)/19)*bell((z-595)/62))
   base+=col([0,0,5])*scalar(bell((z-492)/23))
  if tag=='foot':
   val+=18*sm((y-616)/42)*bell((z-661)/18)-22*sm((y-661)/25)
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
     base+=col([1,3,5])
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
  # Smoother pools with small directional impasto highlights.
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
   base+=col([-4,6,13])
   val-=6*sm((v-.68)/.21)
  color=base+scalar(val+brush*1.43+1*grain+4*flake-5*furrows+5*roll)
 elif tag in ('scute','knee','spike','horn','talon','tooth','moss'):
  # Sinusoidal growth lines, split fibers and light-catching bevels
  jj=mar*1.52+grain*.70+.45*speck
  a=u*(6.2831853*(10 if tag=='spike' else 8))+.46*jj+np.sin(v*11.4+index*2.32)*.78+v*index%1*.0
  stripe=np.sin(a)+.49*np.sin(a*2.0+.9*mar)+.36*np.sin(a*3-speck*.35)
  dark=sm((-.36-stripe)*1.02)
  edge=sm((stripe-.53)*1.22)
  line=bell((stripe+.05)/.22)
  relief=.19*stripe-.15*dark+.145*grain+.044*speck+.09*mar
  val=5.5*large+4.35*mar+4*grain+3*speck+13*edge-14*dark+5*line
  rr=.55-.10*edge+.025*grain
  if tag in ('scute','knee'):
   upper=sm((v-.13)/.57)
   center=.5+.5*np.cos(2*np.pi*u)
   base=mix([31,26,13],[93,71,50],sat((.58*upper+.24*center+.12*np.sin(index*5.11)+.09*mar)))
   bevel=bell((v-.91+.04*grain)/.048)*.92+bell((center-.48)/.09)*.36
   split=bell(np.sin(12.566*u+.28*np.sin(8*v)+.12*grain)/.22)
   val+=52*bevel-9*split-18*sm((v-.974)/.024)
   relief+=.31*bevel-.22*split
   val+=12*edge-6*dark+7*grain+22*sm((speck-1.19)*2.7)+8*bell((v-.79)/.28)
   val+=6*bell((v-.77)/.22)-9*bell((v-.94)/.023)+30*sm((speck-1.26)*3)
   val-=7+15*sm((.64-v)/.41)
   val+=17*bell((v-.815+.032*grain)/.034)*sm((stripe+.84)/1.08)
   val+=40*bell((u-.046-.01*mar)/.015)*sm((v-.37)/.40)
   val-=16*bell((center-.55)/.095)
   rr-=.129
   base+=col([0,0,-3])
   # irregular chisel marks and hollow flutes
   streak=np.sin(u*38+.51*grain+np.sin(v*8.8)+.21*mar)
   val+=25*bell((streak-.74)/.26)-22*bell((streak+.56)/.34)
   val+=51*bell((v-.74+.066*grain)/.027)*sm((mar+.48)/.56)
   val+=34*sm((speck+.66*grain-1.15)*4)
   val-=22*sm((z-266)/26)*sm((448-z)/52)
   base+=col([0,0,-3])
   val+=22*sm((z-554)/48)
   base+=col([3,1,-4])*scalar(sm((z-554)/48))
   base-=col([9,9,15])*scalar(sm((z-268)/32)*sm((415-z)/47))
   val+=14*sm((z-529)/38)
   relief+=.28*streak
   rr-=.07*sm((stripe+.28)*1.52)
   if tag=='knee':base+=col([16,12,5])
  if tag in ('spike','horn'):
   base=mix([65,54,34],[175,149,110],sm((v-.08)/.64))
   if tag=='horn':base=mix([120,98,66],[200,173,143],sm((v+.10)/.91))
   dim=3.2*np.sin(25*u+grain)
   center=bell(np.sin(2*np.pi*u)/.19)
   val+=dim+19*center+17*edge-10*dark+13*sm((v-.84)/.14)
   if tag=='spike':
    base=mix([60,50,28],[171,145,106],sm((v-.18)/.42))
    rib=np.cos(8*pi*u+.29*grain)
    val+=32*sm((v-.41)/.18)*bell((u-.5)/.031)+16*bell((rib-.94)/.11)-19*bell((rib+.86)/.16)
    val+=26*sm((speck-1.03)*2.86)
    val+=13+14*np.cos(26*u+.61*grain)+24*bell((u-.5)/.04)*sm(v/.3)-12*sm((v-.8)/.19)
   if tag=='horn':
    base-=col([16,14,11])
    val+=13*edge-10*dark-22*bell((v-.21)/.035)
   cuts=np.sin(2*np.pi*(12*u)+.43*grain+.83*mar+np.sin(v*9+u*11)+.31*speck)
   fine=bell((cuts-.16)/.20)
   white=bell((cuts+.72)/.24)
   val+=fine*30-white*28+12*np.sin(29*u+1.6*mar+grain*1.16)
   if tag=='horn':
    val+=26*bell((v-.69-.12*np.sin(2*pi*u*6)+.035*grain)/.055)
    val-=49*sm((.39-v)/.20)
    val-=19*sm((607-y)/22)
    val+=32*bell((v-.26+.013*grain)/.024)-29*bell((v-.20+.02*grain)/.021)
    val+=13*sm((speck-.47)*1.3)
   else:
    val+=40*bell((u-.5)/.084)+52*sm((speck+.81*grain-1.13)*4.)
    val-=27*sm((.61-v)/.29)
    val-=12*sm((v-.59)/.26)
    crest=bell((u-.50+.007*grain)/.018)
    flutes=np.sin(15*np.pi*u+.4*mar+.33*grain)
    val+=sm((v-.35)/.4)*(-22*bell((flutes-.71)/.17)+16*bell((flutes+.68)/.21)+42*crest)
    relief+=.22*flutes
    val+=24*bell((v-.53+.07*mar)/.045)
   relief+=.16*fine-.26*white
   relief*=1.74
   rr-=.046
  if tag=='talon':
   base=mix([39,30,22],[77,69,61],sm((v-.07)/.57))
   val=val*.37+9*bell((v-.64)/.23)+9*np.sin(u*18.85+.23*grain)
   relief*=.19;val-=17;rr-=.35;val+=52*bell((u-.7+.021*grain)/.041);val+=81*bell((u-.20-.016*mar)/.048)-19*bell((v-.23)/.057)
   # ivory glint and dark root at the cuticle
   flashed=bell((nx*.42+ny*.76+nz*.5+.74)/.093)
   val+=65*flashed*bell((v-.49)/.258)+17*bell((v-.42)/.24)-32*bell((v-.25)/.064)
   rr+=.055
  if tag=='tooth':
   base=mix([114,88,58],[219,192,146],sm((v-.02)/.58))
   val*=.39;rr-=.24;relief*=.17
   val+=42*bell((v-.55)/.17)*bell((u-.38)/.16)-24*bell((v-.20)/.105)
  if tag=='moss':
   base=mix([48,46,10],[124,118,34],sat(.39+.15*large+.33*mar+.15*np.sin(index*.54)))
   val=val*.80+12*mar+13*np.sin(4*np.pi*u+grain*.52)+9*sm(v)
   val+=18*bell((mar+.33)/.19)-14*bell((mar-.03)/.15)+10*grain+16*sm((grain-1)*3)
   relief*=1.54;rr-=.09;val+=8;base+=col([5,3,-9])
   val+=48*sm((grain+mar*.76+.77*speck-1.31)*3.3)
  color=base+scalar(val)
 elif tag=='mushroom':
  # slightly translucent looking striations along the gills and fluted cap
  gill=np.sin(u*2*np.pi*22+.45*grain)
  stem=mix([98,56,25],[166,95,40],sm(v/.34))
  cap=mix([146,72,18],[198,128,54],sat(.56+.33*np.sin(2*np.pi*10*u+.63*mar)+.14*mar))
  lip=bell((v-.53)/.032)
  color=mix(stem,cap,sm((v-.49)/.06))+scalar(98*lip-36*bell((v-.465)/.04)+26*gill*sm(v/.27)*(1-.6*sm((v-.46)/.31))+5*grain+2*speck)
  color-=col([9,1,7])
  color+=scalar(18*sm((.57-v)/.11))
  relief=.09*gill+.15*lip+.045*speck;rr=.40+.04*grain
 elif tag=='eye':
  color=mix([37,27,12],[218,158,69],sm((v-.47)/.16))
  color=mix(color,[240,209,134],sm((v-.57)/.23))
  color=mix(color,[33,20,8],sm((v-.858)/.04))
  color=mix(color,[255,255,246],sm((.028-dist(u,v,.869,.823,.24,.24))/.023))
  rr=.25+0*x;relief=0*x
  glow[y0:y0+h,x0:x0+w]=np.uint8(np.clip(color,0,255))
 elif tag=='eyeRim':
  color=col([46,38,23])+scalar(grain*5)
  rr=.53+.04*grain;relief=.08*grain
 else:
  base={'gum':[85,39,32],'tonguebed':[109,43,36],'tongue':[151,64,55],'palette':[86,32,30],'throat':[41,14,16]}[tag]
  val=5*grain+6*mar+3*speck
  relief=.12*grain+.055*mar;rr=.35+.04*speck
  if tag=='tongue':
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
   relief+=.12*band
  if tag=='palette':val+=np.sin(y*.53+.10*x+mar*.3)*9
  color=col(base)+scalar(val)
 # color variation over ridges. Contact AO stays available as an independent map.
 # narrow modeled creases painted darker like the accents in the turnaround.
 if tag not in ('eye','eyeRim','tongue','tonguebed','palette','throat'):
  color*=scalar(.51+.49*sm(ao/.94))
  color+=scalar(1.5*speck)
 gy,gx=grad(relief,.68)
 t=np.stack([-gx,gy,np.ones_like(gy)*.88],axis=2)
 t/=np.linalg.norm(t,axis=2,keepdims=True)
 linear=np.stack([.26+.74*ao,sat(rr),x*0],axis=2)
 for tgt,src in [(rgb,color),(norm,127.5+127.5*t),(orm,linear*255)]:
  tgt[y0-pad:y0+h+pad,x0-pad:x0+w+pad]=np.pad(np.uint8(np.clip(np.rint(src),0,255)),((pad,pad),(pad,pad),(0,0)),mode='edge')
exec(open('blendseams.py').read())
for tgt,name in [(rgb,'Reedmaw_Color'),(norm,'Reedmaw_Normal'),(orm,'Reedmaw_ORM'),(glow,'Eyes')]:
 surface=Image.fromarray(tgt)
 if name=='Eyes':surface=surface.resize((512,512),Image.Resampling.BOX)
 if name=='Reedmaw_ORM':surface=surface.resize((1024,1024),Image.Resampling.LANCZOS)
 surface.save(name+'.png',compress_level=5)
print('paint',time.time()-t0,flush=True)
