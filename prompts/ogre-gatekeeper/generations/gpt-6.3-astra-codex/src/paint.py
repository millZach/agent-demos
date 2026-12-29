"""Build the painted maps. Projection from the supplied model sheet + material-specific brushwork."""
from atlas import *
import head
ref=np.asarray(Image.open('reference.png'),dtype=np.float32)
def background_distance(im):
 return edt((im[...,0]-im[...,2]>7)&(im.mean(-1)<222)).astype(np.float32)
border_dist=background_distance(ref)
rng=np.random.default_rng(1501)
seed=rng.standard_normal((68,68,68),dtype=np.float32)
def noise(x,y,z=None):
 if z is None:return mc(seed[23],[x,y],mode='grid-wrap',order=1)
 return mc(seed,[x,y,z],mode='grid-wrap',order=1)
def tap(x,y):
 return np.stack([mc(ref[:,:,i],[y-.5,x-.5],order=1,mode='nearest') for i in range(3)],-1)
def color(a,b,m):
 a,b=A(a),A(b)
 return a+(b-a)*broad(sat(m))
def image_patch(mx,my,w,h):
 im=ref[my:my+h,mx:mx+w].mean(-1)
 return im-gaussian_filter(im,6)
# local brush samples, not view projections
scales=image_patch(1112,564,53,44)
belly=image_patch(1856,635,48,35)
metal=image_patch(2010,245,66,52)
red=image_patch(1204,361,33,91)
leather=image_patch(1899,450,19,19)
def patch(img,u,v):
 return mc(img,[v,u],mode='reflect',order=1)
def paint(a,P,N,u,v):
 m=a.mat
 x,d,h=np.moveaxis(P,-1,0);nx,nd,nh=np.moveaxis(N,-1,0);ax=abs(x)
 W,H=a.box[2:4]
 big=noise(x/24,d/24,h/24)
 small=noise(x/6+4,d/6,h/6)
 fine=noise(x/1.64,d/1.64,h/1.64)
 micro=rng.normal(0,1,u.shape)
 # surface patterns
 px=x+.63*d+.29*h+big*4;py=h+.52*d-.23*x+small*.8
 grey=big*7+small*6+fine*3+micro*1.9
 al=A([141,126,96])+broad(grey)
 rough=.67-fine*.035-small*.02
 met=0*rough
 height=grey*.42
 def grain(c,k=1):return A(c)+broad(grey*k)
 def sample_sheet(ix,iy,default=al,safe=1,low=0,high=238,boost=0):
  c=tap(ix,iy)
  w=sm((c[...,0]-c[...,2]-6)/12)*sm((c.mean(-1)-low)/15)*sm((high-c.mean(-1))/18)
  if m in ('face','leg','foot','arm','skin','ear','finger'):
   edge=mc(border_dist,[iy-.5,ix-.5],order=1,mode='nearest')
   w*=sm((edge-.85)/3.85)
  return color(default,c+boost,w*safe)
 if m in ('face','nose','brow','lip','lid','ear','beard','tusk','eye'):
  X=x/head.F;Y=(h-head.O)/head.F
  # close portrait
  U=1840+X;V=Y
  aX=abs(X)
  if m=='face':
   # isolate face paint where overlapping features have separate geometry
   ck=sm((110-aX)/16)
   closer=sm((-d-55)/24)*sm((Y-33)/13)
   closer*=sm((1.0-aX/np.maximum(15,head.profile(Y)[...,0]))/.139)
   jaw=sm((Y-195)/42)
   on=sm((125+23*jaw-aX)/15)
   under=sm((aX-35)/10)+sm((143-Y)/7)+sm((Y-184)/8)
   under=sat(under)
   under*=1-sm((60-aX)/12)*sm((Y-254)/16)
   under*=1-sm((aX-46)/12)*sm((106-aX)/13)*sm((Y-170)/13)*sm((264-Y)/15)
   under*=1-sm((Y-213-.0036*aX**2)/5)*sm((240+.0029*aX**2-Y)/5)
   under*=1-sm((Y-138)/4)*sm((154-Y)/5)*sm((aX-20)/7)*sm((78-aX)/5)
   col=grain([135,118,91],1.0)+broad(patch(belly,px*2.55,py*2.55)*.92)
   col=color(col,grain([110,83,61]),gs(aX,Y,55,144,28,17)*.94)
   col=color(col,grain([176,145,113]),gs(aX,Y,18,205,47,37)*.72)
   al=sample_sheet(U,V,col,closer*on*sat(under),44,234,10)
   al-=broad(22*gs(aX,Y,49,146,31,19)*closer+22*G((aX-49-.74*(Y-167))/6)*G((Y-196)/28)*closer)
   # near-profile skin, jaw folds and temple
   al+=broad(fine*1.6)
   height=al.mean(-1)*.75
   al-=broad(14*G((Y-102)/87)*closer)
  if m=='ear':
   mask=np.minimum((aX-101)/11,(155-aX)/8)
   col=grain([141,99,78])
   al=sample_sheet(U,V,col,sm(mask)*sm((-nd+.53)/.89)*sm((Y-128)/13)*sm((202-Y)/14),34,221,18)
   al-=broad(32*G((v-.15)/.17));height=al.mean(-1)*.44+grey*.27
  if m in ('brow','lip','nose','lid'):
   col=grain(dict(brow=[164,141,105],lip=[182,135,110],nose=[186,134,107],lid=[128,101,78])[m])
   if m=='lid':
    V=np.maximum(154+.04*(aX-48),V) if a.info else np.minimum(V,138)
   if m=='nose':
    V=np.minimum(184,V)
   r=tap(U,V)
   al=color(col,r+10,sm((-nd+.25)/.78)*sm((r[...,0]-r[...,2])/17))
   al+=broad(micro*1.9)
   rough-=.053;height=al.mean(-1)*.78
   if m=='brow':al*=.91
  if m=='eye':
   # gold-flecked blue iris, limbal ring, inset pupil and two catchlights
   q=X-a.info*50.9;j=Y-144.35
   rad=sqrt(q*q+j*j);theta=arctan2(j,q)
   col=grain([88,61,41])
   al=color(col,[31,20,15],sm((14.5-rad)/3))
   al=color(al,grain([76,100,121])+broad(7*sin(theta*24)+j*2.6),sm((9.3-rad)/2.45))
   al=color(al,[14,11,8],sm((5.8-rad)/1.75))
   al=color(al,[255,242,215],gs(q,j,-3,-3,1.72,1.75)+gs(q,j,4,-1,.85,.8)*.5)
   rough*=.3;height=0*grey
  if m=='beard':
   col=grain([142,132,112])
   streaks=sin(X*.72+sin(Y*.067+X*.045)*2.4)+.6*sin(X*.47+sin(Y*.1+X*.065)*1.7)+.62*sin(X*1.62+.13*Y)
   col+=broad(streaks*19)
   proj=tap(U,V)
   # high-contrast silver filaments
   al=color(col,proj*1.1+5,sm((22-abs(proj[...,0]-proj[...,1]))/10)*.89)
   al+=broad(9*streaks-13)
   height=al.mean(-1)*.54;rough+=.08
  if m=='tusk':
   al=color([172,120,72],[250,230,192],sm(v*1.53))+broad(fine*3+micro*2.2+4*sin(u*103))
   al=color(al,tap(U,V)+4,sm((v-.08)*4)*sm(-nd)*.72)
   rough-=.21;height=grey*.26
 elif m in ('skin','arm','leg','finger','toe','foot'):
  px1=x+big*3+small*.5;py1=h+big*2
  depth=d+big*2
  def tri(img,k):
   return patch(img,px1*k,py1*k)*nd**2+patch(img,px1*k,depth*k)*nh**2+patch(img,depth*k,py1*k)*nx**2
  detail=tri(scales,1.02)*1.27+tri(belly,2.26)*.58
  mottled=noise(px/5.,py/5.)*3+noise(px/15,py/11)*5
  col=grain([134,122,92])+broad(detail*1.02+mottled)
  al=col.copy()
  if m=='skin':
   # exposed belly, sternum and upper flank
   front=sm((-d-10)/72)
   paler=sm((h-97)/99)*sm((130-ax)/66)*front
   al=color(al,grain([206,165,131])+broad(detail+mottled),paler)
   # torso front, with the baldric, beard, belt and underarm clipped out
   import kit
   strap=kit.sashpath(h,True)[0]
   safe=sm((ax-17)/10)+sm((h-167)/9)
   safe=sat(safe)*sm((abs(x-strap)-21)/11)*sm((335-h)/17)*sm((108-ax)/28)*sm((h-133)/14)
   al=sample_sheet(x+309,h,al,safe*front*.73,73,228,8)
   # portrait-scale scar tissue and chest grain
   X=x*2.39+1840;Y=2.58*h+9
   mask=sm((h-131)/15)*sm((259-h)/20)*sm((97-ax)/18)*sm((abs(x-strap)-22)/11)
   mask*=sat(sm((ax-19)/9)+sm((h-185)/9))
   al=sample_sheet(X,Y,al,mask*front*.79,51,232,7)
   # scars: inset claret line, stretched pale edge, interrupted cuts
   for side,hc,xc,xs,k in [(1,276,72,19,1),(-1,146,-61,13,-1)]:
    dist=h-hc+1.12*(x-xc)+1.4*sin(x*.48)+.46*small
    w=G((x-xc)/xs)**2*front*(.12 if k==-1 else .7)
    al=color(al,[242,177,156],G((dist-2.8)/4.7)*w)
    al=color(al,[99,37,33],G(dist/1.68)*w)
    for f in (-8,1,9):
     al=color(al,[123,48,41],G(((x-xc)-f-.3*dist)/1.2)*G((dist-1)/6)*w*.7)
   # back and shoulder view
   bk=sm((d-29)/51)
   strap=kit.sashpath(h,False)[0]
   safe=sm((abs(x-strap)-21)/10)*sm((301-h)/17)*sm((133-ax)/37)*sm((h-40)/16)*sm((87-x)/30)
   al=sample_sheet(1250-x,h,al,bk*safe*.94,58,223,13)
   al+=broad((4*big+3*small)*(1-paler))
   # spine, lat fold
   al-=broad((17*G(x/7)*G((h-107)/108)+9*G((h-159-.72*ax)/5))*bk)
  if m=='arm':
   # biceps, forearm and dorsal hand
   center=np.interp(h,[65,103,149,212,244,290,357,412,445],[116,136,158,170,196,225,241,251,255])
   diff=ax-center
   front=sm((-nd+.1)/.75);back=sm((nd+.01)/.8)
   safe=sm((45-abs(diff))/18)*sm((270-h)/31)*sm((h-96)/26)
   safe*=sat(sm((h-173)/31)+sm(-x))
   # even out view lighting at crop edges
   al=sample_sheet(310+x,h,al,safe*front*.34,68,202,12)
   al=sample_sheet(1250-x,h,al,safe*back*.39,57,202,16)
   warm=gs(diff,h,0,239,24,23)*back
   al=color(al,grain([171,122,90])+broad(detail+9*sin(h*1.34+.33*x)),warm*.83)
   al-=broad(12*G((h-227-.19*diff)/3.1)*front+7*G((h-164-.42*diff)/6)*front)
   palm=sm((h-365)/54)
   al=color(al,grain([173,137,103])+broad(detail),palm*.48)
   al=sample_sheet(309+x,h,al,sm((h-371)/12)*sm((34-abs(diff))/12)*front*.83,64,205,14)
   al=sample_sheet(1250-x,h,al,sm((h-386)/9)*sm((34-abs(diff))/9)*sm((428-h)/15)*back*.82,56,203,12)
  if m=='leg':
   front=sm((-nd+.1)/.78);back=sm((nd+.01)/.81)
   shift=ax-np.interp(h,[480,520,595,638],[98,109,117,122])
   safe=sm((h-514)/32)*sm((46-abs(shift))/19)*sm((656-h)/19)
   al=sample_sheet(310+ax,h,al,safe*front*.83,66,200,12)
   al=sample_sheet(1250-ax,h,al,safe*back*.85,57,200,11)
   al-=broad(12*G((h-615+2*cos(x*.11))/2.6)+14*G((h-626-.08*x)/2.4))
   # kneecap swirls and tendon
   rad=np.hypot(shift,h-522)
   al+=broad((9*sin(.52*rad+small)+11)*G(rad/25)*front)
  if m in ('foot','toe','finger'):
   q=sm(v)
   if m=='foot':
    al=sample_sheet(310+x,h,al,sm((h-638)/16)*sm((664-h)/9)*sm(-nh+.1)*sm((43-abs(ax-125))/19)*.72,50,199,12)
    al=color(al,grain([160,119,94])+broad(detail),sm((h-672)/22)*.73)
   else:
    w=sm((1-v)*3) if m=='toe' else q
    al=color(al,grain([161,125,93])+broad(detail),w*.88)
    radius=(h-402) if m=='finger' else d
    arc=cos(2*pi*u)*.014+.008*small
    if m=='finger' and a.info!=4:
     # leathery dorsal knuckle patches
     ix=A([224,244,266,285])[a.info]+A([-15,-2,4,6])[a.info]*v
     deg=sm((-nd-.17)*2.2)*sm((v-.14)*12)*sm((.807-v)*14)
     al=sample_sheet(309+ix+(u-.5)*51,h,al,deg*.65,68,218,9)
     for hp in [.266,.544]:
      r=sqrt(((u-.5)*6)**2+((v-hp)*7)**2)
      al+=broad((16*sin(21*r)-13)*G(r/.71)*sm(-nd*3))
    if m=='toe':
     al-=broad(18*G((v-.26)/.04)*sm(-nh*3)+25*G((v-.12)/.06)*sm(-nh*3))
    for k in ([.23,.49,.74] if m=='finger' else [.47,.61]):
     r=v-k+arc
     al+=broad((14*sin(200*r)-25)*G(r/.036))
  height=al.mean(-1)*.56+grey*.21
 elif m=='claw':
  border=np.minimum(np.minimum(u,1-u),np.minimum(v,1-v))
  al=grain([190,148,113])+broad(3.8*sin(u*52+1.5*big)-50*G(border/.089)-21*G((v-.916)/.05)+21*G((v-.14)/.085))
  height=al.mean(-1)*.54
  rough-=.13
 elif m in ('areola','nipple','wart','nail','cord','dark'):
  al=grain({'areola':[141,92,73],'nipple':[158,103,80],'wart':[179,126,78] if not a.info else [192,132,85],'nail':[190,150,117],'cord':[138,95,60],'dark':[44,22,17]}[m])
  if m=='nail':
   al-=broad(59*G((abs(u-.5)-.187)/.035)+23*G((v-.23)/.05)+19*sm((v-.65)/.2))
   al-=broad(30*G((v-.85)/.09)+15*G((v-.2)/.06))
   al+=broad(4*sin(137*u)+22*G((v-.75)/.14)-23*G((v-.06)/.13))
  if m=='cord':al+=broad(11*sin(24*u+v*73))
  if m=='wart':al+=broad(7*small-8*nh-7+20*G((v-.38)/.061))
  rough-=.2
 elif m in ('belt','sash','wrap','keeper','hide'):
  detail=clip(patch(leather,px,py),-23,28)*.38+fine*2+small*4
  al=grain([84,56,44],.7)+broad(detail)
  if m=='hide':al-=19
  if m=='wrap':al-=8
  rough-=.1
  if m not in ('keeper','hide'):
   # stitched channel, rolled edge, matched to strip arc lengths
   dv=a.dv
   if m=='sash':lo=dv[2];hi=dv[8]
   if m=='belt':lo=dv[2];hi=dv[8]
   if m=='wrap':lo=dv[2];hi=dv[-3]
   strip=(v-lo)/(hi-lo)
   dist=np.minimum(strip,1-strip)
   if m=='wrap':dist*=.79
   edge=G((dist+.004)/.054)
   seam=G((dist-.113)/.025)
   al+=broad(38*edge-33*seam-21*G((dist-.065)/.021)-21*sm(-dist*14))
   phase=2*pi*round(a.dim[0]/11)*u+small*.21+3*dist
   knot=G((dist-.122-.006*fine)/.027)*sm((cos(phase)+.19)*4)
   al=color(al,grain([220,164,106]),knot)
   if m!='wrap':
    # alternating stamped lozenges
    line=G((abs((u*a.dim[0]/36)%1-.5)+abs(strip-.5)*1.35-.35)/.038)*sm((dist-.16)*33)
    al-=broad(17*line)
  elif m=='keeper':al+=broad(37*G((np.minimum(u,1-u)-.076)/.045))
  height=.65*al.mean(-1);rough-=sat(detail/31)*.14
 elif m in ('stud','iron','shield','plate','trim','lame'):
  detail=patch(metal,px*1.41,py*1.33)
  high=small*11+fine*5+detail*.47
  bronze=m in ('stud','trim')
  al=grain([126,107,92] if bronze else [108,99,95],1)+broad(high)
  met+=.59 if not bronze else .5
  rough-=.22
  if m in ('plate','shield','lame'):
   al=grain([94,89,88],1.14)+broad(high*.74)
   met-=.13;rough+=.08
   if m=='shield':
    cen=a.p.mean(0)
    w=41 if cen[2]>450 else 33
    X=(x-cen[0])/w;Y=(h-cen[2])/(w*.9)
    tex=tap(198+40*X,530+35*Y)
    al=color(al,tex+9,sm((.88-np.hypot(X,Y))/.17)*.78)
    al+=broad(41*G((v-a.dv[5])/.039)-28*G((v-a.dv[4])/.029)+16*G((v-a.dv[6])/.05))
   else:
    # front quarter and side hammered fields
    proj=tap(2136-139*(1-np.minimum(1,v*1.24)),178+232*(1-u*1.52))
    sx=772+d;sy=h
    al=sample_sheet(sx,sy,al,sm((nx-.13)*2.2)*sm((h-58)/23)*sm((124-h)/27)*sm((98-abs(d-25))/25)*.87,43,227,6)
    al=color(al,proj,sm((.47-u)/.24)*sm((u-.005)*10)*sm((v-.11)*4)*sm((1.-v)*3)*.56)
    al+=broad(14*sin(8*u-1.1)*sin(12*v+.41)+8*big)
   # copper revealed in gouges
   q=noise(px/13,py/11)+.2*small
   al=color(al,[67,40,30],G((q+.49)/.068)*.42)
   al+=broad(25*G((q+.62)/.061))
  if m=='trim' or 'Rolled' in a.name:al-=25
  if m=='trim':
   edge=np.minimum(v,1-v);al+=broad(39*G((edge-.09)/.083)-31*G((edge-.21)/.071))
  if m=='iron':al+=broad(16*sin(u*12.56)+23*G((u-.58)/.046))
  if m=='stud':al+=broad(25*G((v-.34)/.1)-22*G((v-.88)/.091))
  height=al.mean(-1)*.35+small*5;rough-=sat(high/45)*.12
 elif m=='horn':
  al=grain([130,112,86])+broad(23*G((v-.66)/.29)+13*sin(u*pi*16));rough-=.25
  al-=broad(40*G((cos(u*pi*16)+.83*sin(7*v))/.145))
 elif m=='kilt':
  # crimson brocade, raised and abraded at hems
  col=grain([108,46,36],.84)+broad(patch(red,x*.87+d*.72,h)*.84)
  pa=x*.042+d*.041+sin(h*.099+small*.21)*.16;pb=h*.046+big*.41
  petal=sin(pa*5+pb*.47)*cos(pb*4+pa*.74)+.42*sin(pb*7.2+pa*4.1)
  weave=(cos(u*W*2.61)+sin(v*H*3.1))*.8
  val=(23*G((petal-.37)/.18)-17*G((petal-.14)/.16)+6*small+6*big+weave)
  al=col+broad(val)
  if a.info==-1:al*=.65
  else:
   edge=np.minimum(u,1-u)
   al+=broad(6*sin(5*pa+2*pb)+6*sin(19*pa+.9*pb)-7*sm((.19-v)*9)+16*sm((v-.84)*7)+19*G((v-.98)/.018)+13*G((edge-.031)/.014)-19*G((edge-.1)/.07)+7*cos(15*u+.34*small))
  height=al.mean(-1)*1.07+weave;rough+=.18
 else:raise ValueError(m)
 return al,rough,met,height
def create(size=2048,reset=False):
 if reset:oc=ao(96);np.save('work/ao',oc)
 else:oc=np.load('work/ao.npy')
 base=np.full((size,size,3),53,np.uint8);normal=np.zeros_like(base);normal[:]=[128,128,255]
 mr=np.zeros_like(base);mr[:]=[255,183,0]
 k=0
 for a in parts:
  x,y,w,h,r=a.box
  P,N,u,v=pixels(a)
  occl=gaussian_filter(oc[k:k+w*h].reshape(h,w),1.13)
  k+=w*h
  al,ro,me,ht=paint(a,P,N,u,v)
  # pigment, retained ambient shade and cavity
  darkness=1-.485*occl
  if a.mat in ['eye','brow','face','lip','nose','tusk','beard','ear','lid']:darkness=1-.255*occl
  if a.mat in ['belt','wrap','sash','kilt','keeper']:darkness=1-.43*occl
  al=al*broad(darkness)+broad(sm(-N[:,:,2])*.067*al.mean(-1))+2
  if a.mat in ('skin','face','arm','leg','foot','finger','lid','brow','nose','lip','wart','areola','nipple','ear','beard'):
   al*=broad(1.-.075*sm((-N[:,:,2]+.04)/.78))
  if a.mat=='eye':al+=broad(5*sm(-N[:,:,1]))
  if a.mat in ('arm','face','skin','brow','lid','nose','leg','foot','toe','beard','kilt','plate','lame','lip','ear','finger'):
   # catch the painted ridges at game scale
   lum=al.mean(-1)
   al+=broad(clip(lum-gaussian_filter(lum,1.72),-22,22)*.31)
  if a.mat in ('toe','finger'):
   if a.mat=='toe':
    al=color(al,np.mean(al[:4],axis=(0,1)),sm((.067-v)/.055))
   else:
    al=color(al,np.mean(al[-3:],axis=(0,1)),sm((v-.938)/.06))
  if a.mat not in ('eye','tusk','beard','nail','claw','dark','cord'):
   al*=.988
  ht=gaussian_filter(ht,.5)
  gy,gx=np.gradient(ht);mx=.029 if a.mat not in ('plate','shield','lame','skin','face') else .037
  if r:gx,gy=gy,gx
  nor=unit(stack(-mx*gx,mx*gy,1))*127+128
  # mildly subdue height around poles
  nor=color(nor,[128,128,255],sm((.04-np.minimum(v,1-v))/.04)*.85)
  mat=stack(1,clip(ro,.18,.98),clip(me,0,1))*255
  for canvas,data in [(base,al),(normal,nor),(mr,mat)]:
   D=data.transpose(1,0,2) if r else data
   j,i=D.shape[:2]
   canvas[y-4:y+j+4,x-4:x+i+4]=np.pad(clip(D,0,255).astype(np.uint8),((4,4),(4,4),(0,0)),mode='edge')
 assert k==len(oc)
 for key,data in [('Pigment',base),('Relief',normal),('Finish',mr)]:Image.fromarray(data).save('work/'+key+'.png',compress_level=3)
 return base
def preview(base):
 def shader(a,p,n,uv):
  x,y,w,h,r=a.box
  v=uv*A([w-1,h-1])
  if r:v=v[:,::-1]
  xi,yi=(v+[x,y]).T
  return np.stack([mc(base[...,i],[yi,xi],order=1) for i in range(3)],-1)
 for i,yaw in enumerate([0,90,180,35,-65]):
  img('paint'+str(i),yaw,0 if i!=3 else 7,w=[650,400,650,650,630][i],paint=shader,shade=.58,aa=1)
 for i,yaw in enumerate([0,50,92]):
  img('mug'+str(i),yaw,1,4,860,750,(0,-61,101),paint=shader,shade=.48,aa=1)
if __name__=='__main__':
 build();improve();pack(2048)
 t=time.time()
 base=create(reset='ao' in sys.argv)
 print('Baked in',time.time()-t)
 if 'fast' not in sys.argv:preview(base)
