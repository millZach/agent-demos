from scipy.spatial import cKDTree
ref=f32(Image.open('reference.png'))
luma=ref.mean(axis=-1)
detail=luma-blur(luma,4.1)
rng=np.random.default_rng(163)
field0=rng.normal(size=(88,88,88)).astype('f')
def noise(x,y,z):
 return coords(field0,(x,y,z),mode='grid-wrap',order=1)
def cn(x):return np.asarray(x,dtype='f')
def ext(z):return np.asarray(z)[...,None]
def sat(x):return np.clip(x,0,1)
def sm(a,b,t):
 r=sat((t-a)/(b-a))
 return r*r*(3-2*r)
def mix(x,y,a):
 a=ext(a)
 return cn(x)*(1-a)+cn(y)*a
def sample(x,y,img=ref):
 if img.ndim==3:return np.stack([coords(channel,(y,x),order=1,mode='nearest') for channel in img.transpose(2,0,1)],2)
 return coords(img,(y,x),order=1,mode='nearest')
def ga(x):return np.exp(-x*x)
def cells(x,y,z,pitch):
 # scale cells cut from 3D noisy distance field
 pts=f32(np.stack([x/pitch,y/pitch,z/pitch],-1).reshape(-1,3))
 center=rng.uniform(-.5,.5,(34000,3)).astype('f')*32+16
 tree=cKDTree(center,boxsize=32)
 d,k=tree.query(pts%32,2)
 d1,d2=cn(d).T.reshape(2,*x.shape)
 return d1,d2-d1
def paint(i,g,P,N,u,v,ao):
 m=g['mat']
 x,y,z=P.transpose(2,0,1);nx,ny,nz=N.transpose(2,0,1)
 ax=np.abs(x);az=np.abs(nz)
 p=x+.4*y;q=y-.33*x
 a=noise(p*.027,q*.03,z*.027);b=noise(x*.11,y*.104,z*.11)
 d=noise(p*.264,q*.27,.27*z);e=noise(x*.54,y*.54,z*.54)
 grit=noise(p*.96,q*.9,z*1.16)
 grain=3.8*a+4.1*b+3.6*d+3.2*e+2.6*grit
 light=1-.47*ao
 base=cn((103,93,69))
 h=.145*d+.08*e+.034*grit
 ro=.5+.045*b+.04*e+.12*ao
 seed=1.83*i
 if m in ('body','tail','head','arm','leg','jowl','brow','lip','palm','toe','foot','finger','ridge'):
  belly=0*u
  top=sm(.36,-.78,nz)
  if m=='body':
   belly=sm(650,578,y)*sm(416,337,z)*sm(94,163,z)*sm(85,25,ax)
   belly=np.maximum(belly,.76*sm(618,553,y)*sm(100,154,z))
  if m=='tail':belly=sm(.14,.97,nz)*.68
  if m=='leg':belly=sm(75,32,ax)*.64+.14*sm(.0,.9,nz)
  if m=='arm':belly=.47*sm(362,426,z)+.29*sm(.35,.91,nz)
  if m in ('finger','palm'):belly=.36+.65*sm(.32,-.75,ny)+.14*sm(428,484,z)
  if m=='toe':belly=.61+.29*sm(640,595,y)
  if m=='foot':belly=.25+.4*sm(675,611,y)
  if m=='jowl':belly=.61+.26*sm(557,485,y)
  if m=='lip':belly=.28+.34*sm(530,475,y)
  if m=='head':belly=.25*sm(68,100,z)
  base=mix([82,78,60],[165,140,102],sat(belly+.05*a+.03*b))
  # Mottled olive and bronze
  base+=ext(7*top+3*a+3*b)+cn([2.6,2,1])*ext(b)
  if m in ('head','brow','jowl','lip','ridge'):
   base+=ext(-4+4*top)
  if m=='body':
   # hand-painted sternum, abdomen, throat and old scar from the front study
   width=np.interp(z,[111,134,164,207,240,282,315,345,368,399,422],[40,58,74,80,78,59,65,59,35,21,14])
   mask=sm(width-2,width-17,ax)*sm(667,613,y)*sm(111,132,z)*sm(427,395,z)
   src=sample(x+250,z)
   high=sample(x+250,z,detail)
   w=sm(.1,.92,mask)
   base=mix(base,src*1.015+5,.91*mask)
   h+=.039*mask*high
   # folded hide on the sides and under jaw
   wave=z+(.6+.09*np.sin(z*.04))*ax+1.6*b
   r=sm(102,164,z)*sm(405,325,z)*sm(648,605,y)
   notch=ga((np.sin((wave*.148)))/.19)*r
   base-=ext(15*notch);h-=notch*.9
   h+=r*np.sin(wave*.296)*.45
   scar=ga((x-(z-248)*.85+2*b)*.38)*sm(168,185,z)*sm(246,226,z)*sm(644,598,y)
   base=mix(base,[213,174,148],.51*scar)
   h+=.87*scar
   # painted hide on the back either side of the keel
   mask=sm(65,75,ax)*sm(90,81,ax)*sm(654,705,y)*sm(162,183,z)*sm(280,238,z)
   base+=ext(mask*sample(1298+x,z,detail))
  if m in ('head','brow','lip','jowl'):
   # detailing sampled from the painted head study
   U=1640.5+2.05*(y-470)+1.86*ax
   W=(z-26)*2.09+25+.053*(y-502)
   mask=sm(1664,1695,U)*sm(1960,1914,U)*sm(92,127,W)*sm(255,224,W)
   mask*=sm(40,52,np.sqrt(((U-1838)*.75)**2+((W-150)*2.3)**2))
   mask*=sm(187,169,W)+sm(216,235,W)
   base+=ext(mask*sample(U,W,detail)*.92)
   h+=.018*mask*sample(U,W,detail)
   if m=='brow':
    base-=ext(22*sm(.25,.86,nz))
    r=np.sin((z+.05*y+1.35*b+.46*d)*1.54)
    base+=ext(4*r);h+=.092*r
   if m=='head':
    ro+=.07*top
    base-=ext(23*sm(75,93,z)*sm(516,526,y)*sm(563,551,y))
    # mottling and central depression
    furrow=ga(ax/2)*sm(486,513,y)*sm(592,564,y)*top
    base-=ext(22*furrow);h-=.43*furrow
  if m in ('arm','leg','tail','foot','palm'):
   loc=0
   if m=='arm':
    loc=z-.5*ax+.37*y
    if g['name'].startswith('Brachium'):
     mask=sm(177,218,z)*sm(310,270,z)*sm(660,622,y)*sm(133,121,ax)*sm(87,106,ax)
     base+=ext(mask*sample(250+x,z,detail)*.9)
   if m=='tail':loc=.7*z+.78*y+.32*ax
   if m=='leg':
    loc=z+.21*y-.37*ax
    mask=sm(356,380,z)*sm(468,425,z)*sm(659,600,y)*sm(95,76,ax)*sm(31,49,ax)
    base+=ext(mask*sample(250+x,z,detail)*.91)
   if m=='palm' or m=='foot':loc=z-.34*y
   fold=loc+.77*np.sin(x*.2)+b*2.1+1.3*d+.8*a
   k=np.sin(fold*.28)
   cuts=ga((k+1)*7.2)
   base+=ext(4*k-11*cuts);h+=.33*k-.47*cuts
  if m in ('finger','toe'):
   k=6.3*(v+.017*d+.012*b)
   ch=ga(np.sin(k*2.86)*5)
   base+=ext(6*np.sin(k*5.72)-20*ch-17*sm(.78,1,v))
   h+=.37*np.sin(k*5.72)-.37*ch
  # nonperiodic lacertilian pebbles and folded edges
  pitch=5.9 if m in ('jowl','brow','head','finger','lip') else 9
  tex=1.0 if m not in ('body','finger','toe') else .68
  tx=x+.67*b+.41*e+.8*d;ty=y+.75*d+.38*e+1.5*b;tz=z+1.6*b+.63*d+.31*e
  if m=='body':tz+=ax*(.55*sm(655,618,y)-.34*sm(644,706,y))
  elif m=='tail':tz-=.37*y
  elif m=='head':tz+=y*.25
  r,delta=cells(tx,ty*.91,tz*1.35,pitch)
  seam=ga(delta/.063)
  raised=ga((delta-.15)/.058)*sat(.3+(.41*b+.53*d+.38*e))
  gleam=sm(.66,1.27,d+.6*e)*ga((delta-.12)/.15)
  val=tex*(5-7*r-14*seam+20*raised+28*gleam)
  base+=ext(val)
  h+=tex*(.40*sm(.0,.23,delta)-.30*r+.11*raised+.12*gleam)
  # leathery highlights and small salt speckles
  bright=sm(1,1.66,e+.26*grit+.42*b)
  base+=ext(tex*34*bright+2*top)
  ro-=.053*top+.12*bright
  ro+=.04*seam+.04
  if m in ('lip','jowl'):ro-=.045
  if m in ('palm','finger','toe'):ro+=.035
  if m in ('leg','foot','toe'):
   base-=ext(37*sm(654,677,z));h-=.24*sm(654,677,z)
 elif m in ('armor','horn','scute','claw','teeth'):
  count=dict(armor=8,horn=10,scute=13,claw=6,teeth=5)[m]
  # tapering keratin striations, chipped outer edges
  phase=(u*count+.25*np.sin(6.28*u*3+seed+v*3.1)+.17*b+.092*d+.12*np.sin(11*v+seed+3*u*6.28))*2*pi
  cut=ga(np.sin(phase*.5)*3.7)
  border0=ga(np.sin(phase*.5-.56)*3.12)
  furrows=3.6*np.sin(phase)-14*cut+16*border0
  streaks=ga(np.sin(.5*phase*3+.26*d+.4*e)*3.3)
  band=ga(np.sin((v+.021*d+.02*b)*pi*6)*5)
  if m=='armor':
   rim=sm(.53,.99,v+.044*d+.054*b)
   sweep=sm(.45,.8,v)*sm(.991,.9,v)
   base=mix([46,36,32],[125,87,52],.16+.46*v+.14*np.cos(seed)+.11*a+.064*b)
   # dark edges and faded bronze tips
   rel=u-.5
   vein=ga((rel+.02*b+.009*e)*26)
   notch=ga((np.abs(rel)-.11+.02*b)*54)
   base+=ext(10*np.sin(pi*v)+27*rim+furrows*1.34-8*streaks-19*notch+31*vein)
   base+=ext(ga((rel+.017*d)*73)*26+ga((np.abs(rel)-.24+.014*b)*49)*21)
   base-=ext(14*sm(.26,.39,np.abs(rel)))
   h+=.53*vein-.37*notch
   base+=ext(28*sm(.62,1,b+.27*e)*sweep)
   base+=ext(6*ga(np.sin(pi*(u-.5))/.2))
   bark=ga(np.sin(u*10*pi+v*.8+.21*d)/.26)
   mark=ga((v-.81+.17*np.abs(np.sin(u*5+seed))+.027*d)/.033)
   base+=ext(43*bark*sm(.24,.84,v)+30*mark*sm(.34,.86,b)+26*ga((v-.94)/.036))
   h+=bark*.43
   base-=ext(15*sm(.29,.12,abs(u-.5))*(1-v))
   h+=.18*np.sin(phase)+.28*border0-.45*cut+.07*streaks-.084*band
   ro=.63+.084*cut-.102*rim+.05*e
  if m=='horn' or m=='scute':
   base=mix([75,58,35],[162,135,93],sat(.14+v*.81+.1*a+.074*b))
   if m=='horn':base+=cn([15,12,14])+ext(-19*sm(.85,1,v))
   base+=ext(furrows*1.75-7*streaks-9*band+22*sm(.4,.93,b+.31*d))
   h+=.31*np.sin(phase)+.45*border0-.53*cut-.21*band+.12*streaks
   ro-=.035*sm(.1,.85,v)
  if m=='teeth':
   base=mix([147,109,67],[250,224,172],sm(.03,.61,v))
   base+=ext(furrows*.44)
   h=.04*e-.06*cut;ro=.36+.11*cut
   light=1-.31*ao
  if m=='claw':
   base=mix([58,51,45],[115,98,75],sm(.32,1,v)*.72)
   base+=ext(furrows*.66+13*sm(.35,.7,-nz))
   h=.074*d-.17*cut+.04*streaks;ro=.34+.13*cut+.07*e
 elif m=='moss':
  stripe=np.sin(6*pi*u+7*v+seed+1.4*d)
  base=mix([51,52,17],[132,125,46],sat(.57+.16*np.sin(seed)+.19*a+.17*b+.11*stripe))
  base+=ext(5*d+12*stripe+18*sm(.56,1.2,b)+9*sm(.6,1,v))
  h+=.49*stripe+.33*b
  ro=.75+.065*b
 elif m in ('fungus','stem'):
  if m=='fungus':
   uv=u*2*pi
   spokes=ga(np.sin(uv*8+.24*b)*4)
   base=mix([130,68,25],[220,146,63],sm(.45,.89,v))
   base+=ext(spokes*39+11*np.sin(uv*8)+6*e)
   gills=mix([110,56,22],[229,171,93],.39+.35*np.cos(uv*20))
   base=mix(gills,base,sm(.4,.54,v))
   edge=ga((v-.56)/.048)
   base=mix(base,[248,198,116],edge)
   h=.34*edge+.15*spokes+.049*b+.064*d
   ro=.55+.11*edge
  else:
   base=cn([197,142,85])+ext(12*np.sin(u*6*pi+v)+0*b)
   h=.08*d
 elif m in ('mouth','tongue'):
  base=mix([56,19,23],[166,74,65],sm(556,479,y)*(.9 if m=='tongue' else .34))
  base+=ext(6*b+4*d)
  if m=='tongue':
   base-=ext(24*ga(x*.4));h-=.52*ga(x*.4)
  ro=.34+.04*e
  if g['name']=='Gullet':
   opening=ga((x/21)**2+((z-100)/8)**2)
   fold=np.cos(.96*z-.26*np.abs(x)+b*.38)
   base*=ext(1-opening*.74)
   base+=ext((1-opening)*(10*fold+5*b))
   ro=.57+.12*opening
   h+=.53*fold+.5*d
  if m=='tongue':
   h+=.23*np.cos((y-.35*np.abs(x))*.73+.52*b)
   base+=ext(9*np.sin(.79*y+.23*np.abs(x))-.7*abs(x))
 else:
  base=cn(dict(socket=[42,30,15],nose=[38,28,21],pupil=[17,11,6],white=[255,249,213],eye=[250,193,79])[m])+ext(u*0)
  if m=='eye':
   base=mix([157,91,32],[255,220,121],sm(.42,.72,v))
   base+=ext(np.sin(30*pi*u)*9)
  grain*=.2
  light=1-.11*ao
  h=0
  ro=(.57 if m in ('socket','nose') else .27)
 if m not in ('eye','teeth','nose','pupil','white','socket'):
  base*=cn([.946,.937,.91])
  if m in ('toe','finger','palm','foot'):
   base+=ext(-4+11*ga(np.sin(12*v+.3*d)/.27))
   seam0=ga(np.sin(12*v+.3*d+.22)/.24)
   base-=ext(seam0*17)
   h-=.31*seam0
  if m in ('head','brow','jowl','lip','arm','leg','body','tail','foot'):
   # tiny comma-shaped deposits on wet skin
   dots=sm(1.37,1.67,.78*e+.71*grit+.48*d)
   base+=ext(42*dots)
   if m in ('arm','tail','leg','foot'):
    curl=z-.45*y+.39*ax+1.32*b+.83*d
    if m=='tail':curl=z+.86*y+.3*ax+1.55*b+.62*d
    chip=ga(np.sin(curl*.34)/.26)
    fleck=sm(.18,.81,e*.48+b*.34+d*.47)*chip
    base+=ext(47*fleck+4.5)
    h+=fleck*.22
   ro-=.16*dots
  if m=='body':
   cut=sm(172,184,z)*sm(244,231,z)*sm(641,594,y)
   line0=x-(z-248)*.85+.79*b+.61*d
   scar=ga(line0/2.2)*cut
   base=mix(base,[228,192,163],.71*scar)
   base-=ext(ga((line0-3.1)/1.47)*cut*29)
   h+=1.25*scar
   base-=ext(9*sm(104,175,z)*sm(288,225,z))
  if m=='scute':
   keel=ga(np.sin(pi*u*2)*5.4)
   split=ga((np.abs(np.sin(pi*u*2))-.29)*12)
   base+=ext(keel*43-split*20+6*(v-.5))
   h+=1.2*keel-.49*split
  if m=='moss':
   base+=ext(12*sm(.45,.76,b)*np.cos(7*2*pi*u)-9+.12*grain)
   base+=ext(24*ga((np.sin(u*6*pi+3*v+.4*d))/.31))
  if m=='armor':
   # cold, dark seams against the warm chipped surface
   light*=1-.16*sm(.57,.08,v)
  if m=='fungus':
   light*=.93
 al=(base+ext(grain))*ext(light)
 return al,h,np.clip(ro,.2,.93)
