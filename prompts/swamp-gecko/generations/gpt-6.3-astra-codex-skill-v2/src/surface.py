"""Atlas parametrisation, sculpt details, and palette."""
from shape import legv,np,sm,g,unit,xyz,pi,sin,cos,sqrt,exp,clip
from PIL import Image
from collections import defaultdict
from scipy.ndimage import gaussian_filter
SIZE=2048
def layout(parts):
 grids={'body':(0,0,1024,1152,1,1),'head':(1024,0,1024,624,1,1),
 'jaw':(1024,624,1024,440,1,1),'mouth':(1024,1064,448,152,1,1),'tongue':(1472,1064,576,152,1,1),
 'eye':(0,1152,1024,320,2,1),'brow':(0,1472,1024,258,2,1),
 'lid':(0,1730,768,318,2,2),'leg':(1024,1216,1024,400,4,1),
 'leaf':(1024,1616,512,240,1,1),'digit':(1536,1616,512,432,4,4),
 'petal':(1024,1856,512,192,5,2),'crest':(768,1730,256,190,3,2),
 'pollen':(768,1920,110,128,1,1),'nose':(878,1920,146,128,2,1)}
 used=defaultdict(int)
 for p in parts:
  x,y,w,h,n,m=grids[p.group]
  k=used[p.group];used[p.group]+=1
  assert k<n*m
  x1=x+round(w*(k%n)/n);y1=y+round(h*(k//n)/m)
  x2=x+round(w*(k%n+1)/n);y2=y+round(h*(k//n+1)/m)
  pad=10 if min(x2-x1,y2-y1)>140 else 7
  p.rect=(x1+pad,y1+pad,x2-x1-pad*2,y2-y1-pad*2,pad)
def pack_uv(p):
 x,y,w,h,pad=p.rect
 return (p.uv*[w,h]+[x,y])/SIZE
def col(s):
 if isinstance(s,str):return np.array(list(bytes.fromhex(s)),dtype=float)
 return s
def mix(a,b,t):
 t=np.asarray(t)[...,None]
 return col(a)*(1-t)+col(b)*t
def disk(x,y,a,b,r,h=None,feather=.12):
 return sm(1+feather,1-feather,np.hypot((x-a)/r,(y-b)/(h or r)))
def speckles(x,y,pairs):
 d=0.
 for p in pairs:d=np.maximum(d,disk(x,y,*p))
 return d
def texture(p,u,v,co):
 x,y,z=np.moveaxis(co,-1,0);ax=abs(x)
 a=(u-.5)*2*pi;aa=abs(a)
 top=cos(a)
 group=p.group
 rough=np.full_like(u,.5)
 height=np.zeros_like(u)
 # Shallow sculpted scales. Warped close-packed rosettes follow the coat.
 if group in ('head','brow','body','leg','lid','jaw'):
  if group=='body':sx,sy,amp=66.,75.,1.
  if group=='leg':sx,sy,amp=22.,32.,.76
  if group=='head':sx,sy,amp=88.,37.,.7
  if group=='jaw':sx,sy,amp=88.,34.,.5
  if group=='brow':sx,sy,amp=43.,23.,.73
  if group=='lid':sx,sy,amp=24.,17.,.53
  U=u*sx+.19*sin(v*52+sin(a*4))+.123*cos(17*a+15*v)
  V=v*sy+.2*cos(12*a+.3*sin(v*52))+.093*sin(16*a+67*v)
  r2=np.minimum(((U+.5)%1-.5)**2+((V+1)%2-1)**2, ((U%1)-.5)**2+((V%2)-1)**2)
  sc=exp(-r2*6.8)-.32
  h=.61+.24*sin(13*a+124*v)+.12*sin(27*a+44*v)+.13*sin(89*v-8*a)
  height=.00465*sc*h*sm(0,.24,v)*sm(1.,.85,v)*amp
  if group=='lid':height*=sm(.045,.175,u)*sm(.955,.825,u)
  rough=.551-.092*sc+.024*cos(x*39-y*53+z*42)
 else:sc=0.
 # Terrapin-green back with a lighter sea-glass edge
 if group=='body':
  b=v*27
  ripple=.061*sin(1.52*b+.6*sin(b))+.056*sin(2.9*b-.35)+.04*sin(3*a)*sin(.8*b)
  vein=aa+ripple
  c=mix('158476','24b796',sm(.3,1.58,aa))
  c=mix(c,'126c69',.34*sm(1.,.03,aa))
  base=mix('69d696','b9e68a',sm(1.21,1.93,vein))
  c=mix(c,base,sm(1.,2.2,vein))
  # A chain of linked, broken saddle markings flowing into wide tail bars.
  start=sm(2.5,4.6,b);stop=sm(14.2,11.5,b)
  braid=.45+.22*cos((b-.43)*1.91)+.06*sin(2.69*b-.7)
  band=sm(braid+.086,braid-.01,vein)*start*stop
  c=mix(c,'0c6368',band*.8)
  c=mix(c,'198574',sm(.16,.07,aa)*stop)
  line=.98+.18*sin(1.85*b+1.16)+.052*cos(3.21*b)
  c=mix(c,'095d63',sm(.29,.16,abs(vein-line))*stop*.91)
  c=mix(c,'5ce1a5',sm(.12,.039,abs(vein-line-.24))*stop*.8)
  wave=b+.39*cos(a*2.17)+.116*sin(4*a+1.25*b)
  stripes=sm(.04,.27,cos((wave-14.87)*2.09))*sm(11.4,13.,b)*sm(24.4,22.,b)
  c=mix(c,mix('0d5662','118878',sm(.5,2.4,aa)),stripes)
  c=mix(c,'8cdb79',sm(.19,.01,abs(cos((wave-14.87)*2.09)+.32))*sm(12,14,b)*sm(23.,21.,b)*.75)
  c=mix(c,'84d594',sm(1.54,2.08,vein))
  c=mix(c,'fbe8a5',sm(1.953,2.028,vein))
  c=mix(c,'fff4c5',sm(2.05,2.87,vein))
  # Luminous droplets in triplets
  marks=speckles(aa,b,[(.17,5.65,.063,.175),(.346,5.4,.058,.144),(.33,8.42,.135,.389),(.515,8.08,.057,.145),(.152,8.9,.057,.14),(.19,11.55,.128,.325),(.40,11.28,.08,.19),(.047,11.14,.038,.11),(1.05,4.38,.15,.341),(.86,6.09,.124,.265),(.999,6.56,.06,.14),(1.08,7.95,.12,.315),(.911,7.51,.053,.147),(.797,9.89,.126,.29),(.969,10.25,.065,.16),(.98,11.9,.112,.22),(.691,14.68,.163,.383),(.432,14.34,.072,.172),(.47,17.56,.152,.329),(.692,17.92,.075,.151),(.585,20.61,.19,.313),(.391,20.97,.078,.148)])
  c=mix(c,'ffc745',marks)
  height+=.0029*marks
  c=mix(c,'ace862',sm(21.,23.5,wave))
  c=mix(c,'ffce54',sm(23.15,23.54,wave))
  c=mix(c,'ff8142',sm(23.65,26.44,b))
 elif group=='head':
  h=v*15
  # Shadowed sides, freckled snout and curved butter-yellow cheek bands
  c=mix('77dd92','1aab88',sm(1.00,1.39,z))
  c=mix(c,'118477',sm(1.31,1.64,z))
  c=mix(c,'1f9474',sm(-1.32,-.48,y)*.32)
  shade=sm(.99,1.11,aa)*sm(1.38,1.23,z)*sm(.994,1.11,z)
  c=mix(c,'107470',shade)
  edge=.952+.143*sm(.41,1.22,aa)+.058*g((aa-1.38)/.26)+.095*sm(1.43,2.79,aa)
  line=sm(.77,1.27,aa)*sm(2.62,1.66,aa)
  c=mix(c,'fbdd69',sm(.085,.045,abs(z-edge))*line)
  c=mix(c,'fff092',sm(.03,.014,abs(z-edge))*line)
  blush=g((aa-1.06)/.238)*g((z-1.084)/.065)
  c=mix(c,'ff9051',blush*.97)
  spots=speckles(aa,z,[(.95,1.022,.029,.021),(1.064,1.083,.038,.031),(1.157,1.106,.022,.018),(1.31,1.294,.047,.043),(1.409,1.24,.024,.023),(1.553,1.249,.047,.041),(1.674,1.302,.022,.019)])
  c=mix(c,'fff4ad',spots)
  flecks=speckles(ax,y,[(.115,-1.806,.038,.027),(.218,-1.83,.019,.015),(.165,-1.743,.02),(.282,-1.872,.022),(.08,-1.552,.05,.065),(.136,-1.451,.022,.03)])
  c=mix(c,'0d846f',flecks*sm(1.1,1.19,z)*.85)
  c=mix(c,'a4e86b',disk(x,y,0,-1.552,.057,.079)*sm(1.29,1.4,z))
  pit=disk(ax,y,.211,-2.008,.085,.041,.55)*g((z-1.06)/.089)
  c=mix(c,'367965',pit*.75)
  c=mix(c,'c8eb8e',sm(7.39,6.27,h)*.75)
  c=mix(c,'562539',sm(6.04,5.49,h))
  c=mix(c,'38192d',sm(4.75,2.35,h))
  c=mix(c,'66ce88',sm(1.35,1.75,aa)*sm(7.3,5.81,h))
  height+=spots*.004
 elif group=='jaw':
  h=v*12
  c=mix('ffedb1','ffe298',sm(1.,7.,h))
  c=mix(c,'86d880',sm(1.08,1.89,aa)*sm(3.,6.5,h))
  c=mix(c,'e58663',sm(6.59,7.41,h))
  c=mix(c,'652437',sm(7.42,7.84,h))
  c=mix(c,'351728',sm(8,10,h))
  c=mix(c,'65cd8a',sm(1.35,1.75,aa)*sm(5.2,7.64,h))
 elif group=='tongue':
  c=mix('96284b','fc7280',sm(-1.51,-1.899,y))
  c=mix(c,'ffa397',sm(-1.851,-1.99,y))
  c=mix(c,'9c3054',.44*g(x/.017)*sm(-2.,-1.88,y))
  rough*=.61
 elif group=='mouth':c=mix('301122','561a35',sm(.84,.773,z))
 elif group=='nose':c=mix('163633','2f5846',sm(1.053,1.02,z));rough*=1.38
 elif group=='brow':
  c=mix('4fc587','178679',sm(1.22,1.77,z))
  c=mix(c,'0d6768',sm(1.75,1.82,z)*.77)
  c=mix(c,'97df51',sm(.053,.029,abs(z-.28*y-2.108))*sm(-1.21,-1.49,y)*sm(.34,.72,ax)*.82)
 elif group=='crest':
  c=mix('157c6a','9ada54',sm(.23,.77,v))
  c=mix(c,'ffe06b',sm(.65,.93,v))
 elif group=='lid':
  h=v*11
  c=mix('2fb484','148074',sm(1.2,1.8,z))
  c=mix(c,'7dcd4b',sm(4.4,2.22,h))
  c=mix(c,'ffda57',sm(3.1,2.02,h))
  c=mix(c,'102e37',sm(1.97,1.51,h))
  c=mix(c,'144b48',sm(6.,8.,h))
 elif group=='eye':
  # Off-axis elliptical cat's eye with a soft, stepped vertical pupil
  px=sin(pi*v)*sin(a);pz=sin(pi*v)*cos(a)
  bx=px+.332*p.s*cos(pi*v);bz=pz-.045
  rr=np.hypot(bx,bz)
  phi=np.arctan2(bz,bx)
  streaks=(.45*sin(37*phi+rr*10)+.23*sin(89*phi-rr*6)+.22*sin(113*phi+9*rr)+.32*sin(17*phi))*.5
  glow=sm(.49,-.74,bz)
  c=mix('923424','ffa622',glow)
  c=mix(c,'ffeb72',sm(.0,-.72,bz)*.97)
  c=mix(c,'ffdc62',.25*sm(.1,.56,rr))
  c+=streaks[...,None]*[21,36,16]
  c=mix(c,'e4711b',sm(.62,.765,rr)*.82)
  c=mix(c,'122232',sm(.762,.812,rr))
  rl=np.hypot(bx/.443,bz/.65)
  c=mix(c,'ffd654',sm(1.12,1.03,rl))
  c=mix(c,mix('100e22','24243c',sm(.04,.61,bz)),sm(1.023,.982,rl))
  c=mix(c,'0c1b2c',sm(.425,.5,v))
  # Permanent, soft catchlight for a readable expression at game distances.
  flash=disk(bx,bz,-.173,.309,.14,.145,.064)
  tiny=disk(bx,bz,.114,.45,.062,.065,.091)
  glint=disk(bx,bz,.194,-.335,.049,.05,.15)
  c=mix(c,'fffef5',(flash+tiny+.9*glint)*sm(.44,.35,v))
  rough[:]=.175
 elif group=='leg':
  h=14*legv(v)
  c=mix('239f82','42bf79',sm(1.,9.,h))
  c=mix(c,'64d498',sm(.13,.78,z)*.22)
  c=mix(c,'afdf78',sm(7.8,11.5,h))
  c=mix(c,'efcf59',sm(10.85,13.,h))
  for i,t in enumerate([4.26,7.27]):
   bar=h-t-.42*cos(2*a+1.1)
   c=mix(c,'0a786b',sm(.97,.66,abs(bar))*.9*sm(-.9,0.,top))
  marks=speckles(a*p.s,h,[(.64,3.71,.245,.36),(.92,4.39,.111,.19),(-.67,4.65,.231,.314),(.42,7.26,.182,.275),(.837,7.,.123,.147),(-.35,7.4,.191,.237)])
  c=mix(c,'ffe263',marks);height+=.004*marks
  c=mix(c,'fff0a8',sm(-.66,-.984,top)*.89)
 elif group=='digit':
  c=mix('e2cd52','ffb23e',sm(.17,.69,v))
  c=mix(c,'ff833d',sm(.56,.888,v))
  c=mix(c,'ffdf6b',sm(.67,.95,top)*sm(.6,.757,v))
  c=mix(c,'ffd890',sm(-.16,-.69,top))
  c=mix(c,'d17e48',sm(-.6,-.95,top)*sm(.51,.66,v)*(.23+.17*sin(97*v)))
 elif group=='leaf':
  h=v*8
  c=mix('18553e','6abe32',sm(4.,7.94,h))
  c=mix(c,'a6d841',sm(5.5,4.01,h)*sm(2.27,3.78,h))
  c=mix(c,'d9ec65',sm(.39,.027,abs(h-4.))*.87)
  lines=sm(.185,.014,abs(sin(a*6+.45*cos(h))))*sm(4.,5.15,h)
  c=mix(c,'d9f274',lines*.7)
  height=.006*lines
 elif group=='petal':
  c=mix('fc8951' if p.inner else 'ed466e','ffb588' if p.inner else 'ff87a3',sm(.1,.76,v))
  c=mix(c,'fff0cb',sm(.61,1.,v))
  c=mix(c,'d8265d',sm(.11,.92,abs(sin(a)))*sm(.95,.34,v)*.55)
  c=mix(c,'fff7cb',sm(.66,1.,top)*.26)
  rough*=.87
 elif group=='pollen':
  c=mix('ff8923','ffe342',sm(.29,.76,v))
  c=mix(c,'fff5a3',sm(.74,1.,v))
 else: raise ValueError(group)
 c+=np.asarray(sc)[...,None]*8.
 return c,height,rough

def sculpt(p,u,v,base):
 c,height,rough=texture(p,u,v,base)
 du=np.gradient(base,axis=1);dv=np.gradient(base,axis=0)
 n=unit(np.cross(du,dv))
 # Offset along the actual sculpt normal, then project back through the same UV patch.
 if getattr(p,'reverse',False):n=-n
 return base+n*height[...,None],c,rough
def make_maps(parts):
 layout(parts)
 color=np.zeros((SIZE,SIZE,3),dtype=np.uint8)
 orm=np.zeros_like(color);normal=np.zeros_like(color)
 for p in parts:
  x,y,w,h,pad=p.rect
  rgb=np.empty((h,w,3));rgh=np.empty((h,w));nrm=np.empty((h,w,3))
  for offset in range(0,h,160):
   row0=max(0,offset-4);row1=min(h,offset+164)
   V,U=np.mgrid[row0:row1,0:w];V=(V+.5)/h;U=(U+.5)/w
   low=p.f(U,V)
   du=unit(np.gradient(low,axis=1));dv=unit(np.gradient(low,axis=0))
   n=unit(np.cross(du,dv))
   p.reverse=False
   ctr=p.center if hasattr(p,'center') else low.mean((0,1))
   if p.group in ('lid','head','jaw','leaf','eye','petal','body','leg','digit','crest'):
    p.reverse=orientation(p)
   else:p.reverse=np.mean((n*(low-ctr)).sum(-1))<0
   high,albedo,rough=sculpt(p,U,V,low)
   tan=du
   bitan=unit(np.cross(n,du))
   if p.reverse:n=-n
   ns=unit(np.cross(np.gradient(high,axis=1),np.gradient(high,axis=0)))
   if p.reverse:ns=-ns
   nm=xyz((ns*tan).sum(-1),(ns*bitan).sum(-1),(ns*n).sum(-1))
   nm=unit(mix([0.,0.,1.],nm,sm(.0,.08,V)*sm(1.,.92,V)*sm(.08,.61,nm[...,2])))
   inp=slice(offset-row0,min(offset+160,h)-row0)
   sl=slice(offset,min(offset+160,h))
   rgb[sl]=albedo[inp];rgh[sl]=rough[inp];nrm[sl]=nm[inp]
  dst=(slice(y-pad,y+h+pad),slice(x-pad,x+w+pad))
  for arr,out in [(rgb,color),(xyz(255,rgh*255.,0),orm),((nrm+1)*127.5,normal)]:
   out[dst]=np.pad(clip(np.round(arr),0,255).astype('uint8'),((pad,pad),(pad,pad),(0,0)),mode='edge')
  print(p.key,flush=True)
 for arr,name in [(color,'Base'),(orm,'ORM_raw'),(normal,'Normal')]:Image.fromarray(arr[::-1]).save('work/'+name+'.png')
def orientation(p):
 v,u=np.mgrid[0:1:complex(p.m+1),0:1:complex(p.n+1)]
 co=p.f(u,v)
 ctr=getattr(p,'center',co.mean((0,1)))
 return (np.cross(co[:-1,1:]-co[:-1,:-1],co[1:,1:]-co[:-1,:-1])*(co[:-1,:-1]-ctr)).sum()<0
if __name__=='__main__':
 from shape import parts
 make_maps(parts(4))
