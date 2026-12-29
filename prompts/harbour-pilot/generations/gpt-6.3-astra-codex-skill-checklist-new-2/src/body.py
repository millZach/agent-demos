# Measurements in full-figure pixels. Facing -Y, +X is the wearer's left.
bone('Root',(0,580,822),(0,580,762))
bone('Hips',(0,577,371),(0,576,320),'Root')
bone('Spine',(0,576,320),(0,575,255),'Hips')
bone('Chest',(0,575,255),(0,567,150),'Spine')
bone('Neck',(0,567,150),(0,557,95),'Chest')
bone('Head',(0,557,95),(0,557,31),'Neck')
for s in [-1,1]:
 side=sw(s)
 def B(name,h,t,parent):bone(name+side,h,t,parent+side if parent not in ['Hips','Chest'] else parent)
 B('Clavicle',(s*12,568,155),(s*63,575,173),'Chest')
 B('UpperArm',(s*63,575,173),(s*107,591,261),'Clavicle')
 B('Forearm',(s*107,591,261),(s*148,581,350),'UpperArm')
 B('Hand',(s*148,581,350),(s*165,578,390),'Forearm')
 B('Thigh',(s*40,577,367),(s*54,569,558),'Hips')
 B('Shin',(s*54,569,558),(s*72,582,761),'Thigh')
 B('Foot',(s*72,582,761),(s*76,537,804),'Shin')
 B('Toe',(s*76,537,804),(s*79,499,807),'Foot')
 B('Front flap',(s*57,514,315),(s*84,497,468),'Hips')
 B('Front hem',(s*84,497,468),(s*101,489,610),'Front flap')
 B('Back flap',(s*35,628,316),(s*54,644,465),'Hips')
 B('Back hem',(s*54,644,465),(s*66,653,610),'Back flap')
 B('Scarf',(s*24,525,161),(s*29,499,247),'Chest')
def core(x,y,h):
 a=chain(h,[(224,'Chest'),(266,'Spine'),(297,'Spine'),(350,'Hips')])
 if h<220 and abs(x)>37:a=combine(a,'Clavicle'+sw(x),.78*sm(abs(x),37,74)*sm(h,216,159))
 return a
def legs(x,y,h):
 sd=sw(x)
 return chain(h,[(354,'Hips'),(378,{'Hips':.61,'Thigh'+sd:.39}),(421,'Thigh'+sd),(531,'Thigh'+sd),(557,{'Thigh'+sd:.51,'Shin'+sd:.49}),(589,'Shin'+sd),(660,'Shin'+sd)])
def arms(x,y,h):
 sd=sw(x)
 return chain(h,[(137,'Clavicle'+sd),(161,{'Clavicle'+sd:.38,'UpperArm'+sd:.62}),(192,'UpperArm'+sd),(234,'UpperArm'+sd),(252,{'UpperArm'+sd:.75,'Forearm'+sd:.25}),(270,{'UpperArm'+sd:.23,'Forearm'+sd:.77}),(288,'Forearm'+sd)])
def tails(x,y,h):
 a=core(x,y,h)
 if h<304:return a
 def panel(s):
  sd=sw(s);b=sm(y,538,612)
  return combine(dual('Front flap'+sd,'Front hem'+sd,sm(h,427,513)),dual('Back flap'+sd,'Back hem'+sd,sm(h,427,513)),b)
 lw=sm(x,-21,21) if h<=455 else mix(sm(x,-20,20),int(x>0),sm(h,455,496))
 return combine(a,combine(panel(-1),panel(1),lw),sm(h,307,392))
def wool(u,v,d=112,g=180):
 x=u*d;y=v*g
 z=(x%4)-2
 f=(y*.225+abs(z)*.2)%1
 return 7*sin(f*TAU)+3*cos(x*3.142)+3*noise(x,y)+1.5*noise(x*3,y*3)
def cable(u,v):
 # alternating cables and narrow purl columns
 x=(u-.5)*12+.046*sin(v*19)+.02*cos(v*33+u*25);z=v*4.76+.015*sin(x*TAU)
 t=(x+.5)%1-.5
 theta=z*TAU+.045*sin(x*TAU*2)
 # give the top strand continuous shadow over the underpass
 ridge=np.full_like(x,-.81)
 for sign in (-1,1):
  q=sign*.208*np.tanh(1.59*sin(theta))
  a=(t-q)/(.149+.046*abs(cos(theta)))
  braid=(z*17+.12*cos(2*theta)-.69*abs((a*1.55+.5)%1-.5))
  bend=np.minimum(1.7,abs(a))
  rib=.121*sin(TAU*braid)+.16*cos(TAU*(a*1.61+.28+.047*sin(theta*8)))
  on=sm(cos(theta)*sign,-.83,.67)
  val=.602+.096*on-1.03*bend**2+rib-.89*(1-on)*ga(sin(theta),0,.396)
  if sign<0:first=val
  else:second=val
 ridge=np.maximum(1.01*np.maximum(first,second),-.78)
 side=.03+.334*cos((abs(t)-.401)*TAU*8.42)+.193*sin((z*20+abs(t%(.112)-.056)*7.9)*TAU)
 high=mix(ridge,side,sm(abs(t),.297,.359))
 shade=high*58+noise(u*500,v*650)*6+noise(u*1100,v*920)*7+5*sin(z*TAU*18+23*abs(t))
 c=V(191,168,141)+shade[...,None]
 return c,shade*1.4
def rib(u,v):
 x=u*32+.075*cos(v*8+u*TAU*3)+.031*sin(u*TAU*5-v*8);t=x%1
 l=.993-.334*ga(t,.5,.13)+.114*ga(t,.17,.1)+.061*cos(TAU*(8*v+abs(t-.5)*.96))
 f=wool(u,v,320,90)*1.22+sin((x*4+abs(t-.5)*1.1+v*10)*TAU)*10
 return tint(V(201,177,144),l+.07*cos(v*13))+f[...,None]
ribs=chart('Ribbed wool',890,170,rib,224,bump=1.5)
woolfill=plain('Wool shadow',(132,105,77))
knit=chart('Aran cables',1120,760,cable,218,bump=1.2)
# Pullover, hem and rollneck
sweater=np.array([[121,19,543,585],[134,25,537,591],[152,52,534,600],[176,67,527,606],[205,71,520,611],[227,69,514,609],[257,60,515,606],[277,58,517,606],[296,53,521,605],[317,59,518,611],[340,64,514,614],[355,66,514,616],[364,67,515,616],[367,65,519,614]])
def ell(t,a,h,off=0):
 rx,fr,bk=ip(t,h).T if np.ndim(h)==0 else axes(ip(t,h))
 return vec((rx+off)*sin(a),(bk+fr)*.5-((bk-fr)*.5+off)*cos(a),h)
def fronty(t,x,h):
 r,f,b=axes(ip(t,h));return (b+f)*.5-(b-f)*.5*sqrt(clip(1-(x/r)**2,0,1))
obj('10  •  Aran pullover',core)
a=np.arange(28)*TAU/28+pi
p=[]
for h in (121,130,145,160,181,204,223,245,263,275,280,286,297,307,314,324,336,341,343,347,359,364,366,367):
 dz=sm(h,285,340)*(1.08*sin(a*6-1.2)+.72*cos(a*9+1.3))
 p.append(ell(sweater,a,h,1.34*sin(a*9+sin(h*.09))+.58*cos(a*16+1.2)+.7*ga(h,280,6))+vec(0,0,dz))
grid(p[:19],knit,v=(A(p[:19])[:,0,2]-121)/222)
grid(p[18:],ribs)
caploop(p[-1],woolfill)
obj('11  •  Rollneck',lambda x,y,h:chain(h,[(104,'Neck'),(124,{'Neck':.48,'Chest':.52}),(147,'Chest')]))
a=np.arange(64)*TAU/64+pi
p=[]
for h,rad,dep,y0,tilt in ((115,18,19,558,8),(108,19,20,558,8),(106,22,25,558,8),(106,24,28,559,8),(108,25,30,559,8),(112,26,31,559,8),(117,25,30,559,9),(126,24,28,560,10),(135,23,27,562,9),(143,22,24,564,8)):
 w=.63*cos(32*a)+.46*sin(13*a+.16*h)+.48*sin(a*7)
 p.append(vec((rad+w)*sin(a),y0-(dep+w)*cos(a),h+tilt*cos(a)+.98*sin(a*4)+2.0))
grid(p,ribs)
def green(u,v):
 c=sample(1358+64*u,560+154*v)
 return tint(c,.801)+wool(u,v,77,149)[...,None]*1.23+noise(u*75,v*132)[...,None]*4.2+V(-1,1,-1)
fir=chart('Spruce',225,420,green,223,bump=1.45)
def greenband(u,v):
 return tint(green((1-cos(u*TAU*3))*.46,v),1+.12*cos(v*TAU*3+3*sin(u*TAU*4))+.12*cos(14*TAU*u-2*v))
fir2=chart('Spruce • cowl',756,144,greenband,220,bump=1.5)
fringe=plain('Spruce • tassels',(32,38,31),225,.0,.73)
obj('12  •  Seaweed scarf',lambda x,y,h:combine('Chest','Neck',.31*sm(h,147,110)))
# scarf loops overlap on a bias
for layer in [0,1]:
 a=np.arange(32)[None,:]*TAU/32+pi;t=np.linspace(0,TAU,9)[:,None]
 t0=4.3*sin(a*2+1.45*layer)+2.2*sin(a*3.4)*cos(a*.5)
 r=(5.03+layer*.63)*cos(t)+.55*sin(t*3+a*2)+.3*sin(t*5)
 dz=9.15*sin(t)+sin(t*3-a*4)
 x=(28.44+layer*.94+r)*sin(a)
 y=560.5-(35.8+r+layer*1.25)*cos(a)-3.1*layer
 h=128.1+9.1*layer+12.2*cos(a)+dz+sin(a)*(-6.31+13*layer)*sm(cos(a),-.76,.91)+t0*.23
 grid(vec(x,y,h),fir2,rev=False)
for s in [-1,1]:
 obj('13  •  Scarf ends',lambda x,y,h:dual('Chest','Scarf'+sw(x),sm(h,156,204)))
 a=np.arange(14)*TAU/14+pi
 p=[]
 for h,x,y,rx,ry in [(130,23.4,542,4,4),(142,23.8,529,6,4),(157,24,522,7.9,4.3),(173,24.8,517,8.7,4.2),(190,25.5,511,9.5,4.1),(212,26.6,503,10.4,4.2),(230,27,499,11.4,4),(238,27.5,498,11.1,3.1),(239,27.5,498,11,2.9)]:
  twist=.85*sin(a)*sin(.05*h)+1.23*cos(4*a+h*.06)
  p.append(vec(x*s+rx*sin(a),y-(ry+twist)*cos(a)+1.1*s*sin(a),h+sm(h,190,230)*(3.3*sin(a)*s-2.5*s)))
 grid(p,fir,ends=True)
 for i in range(10):
  dx=(i-4.5)*2.24
  start=V(s*27.5+dx,497.1+s*dx*.1,236+s*dx*.29-2.5*s)
  z=20+sin(i*2.8+s)*3+3*cos(4*i)+1.22*s*cos(7*i)
  tube([start,start+[.4*s,-.65,5],start+[s*1.2+1.05*cos(i*2.3),-2.1,z*.62],start+[s*1.75+1.46*sin(i*4.6),-1.9+sin(i),z]], [1.24,1.02,.94,.64+sin(1.2*i)*.34],fringe,4)
# Duster profile: chest width, centre seam of vent, front edge and drop
coat_tbl=np.array([
[115,26,25,561,591],[126,32,28,546,596],[137,57,29,539,607],[151,74,30,529,612],
[168,78,31.5,521,615],[193,81,34,510,617],[219,79,39,503,616],[239,76,43.5,501,615],[262,73.8,46,500,615],[284,78,48,499,617],[305,82,51,497,620],[332,89,56,494,624],[368,98,62,492,630],[407,105,68,491,637],[452,111,72.6,490,641],[502,118,77.3,488,646],[551,126.7,84,487,651],[584,133.8,89,486,655],[613,138,92,486,657]])
def oil(u,v,x,y,h,side=1):
 # blend painted panels from all three elevations, with reserved margins
 a=abs(x);rx,edge,f,b=axes(ip(coat_tbl,clip(h,116,612)))
 q=(a-edge)/(rx-edge)
 hz=clip(h-10*sm(h,555,610),143,599)
 sx=232+side*(a+1.)
 # wear field from unoccluded panels
 dx=y-560
 tk=abs(x)*1.07+y*.91+4*sin(h*.034+x*.06)
 ty=h+sin(y*.035)*20
 q1=852+abs((tk-28)%94-47)
 q2=231+abs((ty-50)%648-324)
 pat=sample(q1,q2)
 pat=blend(pat,V(127,87,44),.22)
 scratch=noise(tk*1.2+ty*.68,ty*.28,.48)
 pat+=np.maximum(scratch-1.02,0)[...,None]*28
 # front projection mask
 valid=sm(a-edge,2,8)*sm(q,.97,.66)*sm(h,166,218)
 for bx,bz in [(57,244),(57,262),(68,311),(81,391)]:
  valid*=sm(np.hypot(a-bx,h-bz),11,18)
 valid*=sm(h,588,566)+sm(h,566,588)*.61
 c=blend(pat,sample(sx,hz),clip(valid,0,1)*.94)
 sy=clip(y,512,612)
 z=sample(sy,hz)
 mask=sm(y,498,537)*sm(y,629,612)*sm(h,455,477)
 c=blend(c,z,mask)
 bx=909-side*clip(a,2,rx*.92)
 back=sample(bx,clip(h-11*sm(h,548,612),140,599))
 c=blend(c,back,sm(y,584,619)*sm(h,135,152)*sm(a,rx*.94,rx*.8)*.96)
 # seam channels, brightened abrasion and waxed weave
 wr=multi(x+y*.5,h)*.8+noise(x+y*.4,h,2.2)*2.5
 val=1+.045*sin(y*.28+x*.21+h*.01)+.012*sin(h*2.9)+.008*cos(4*x)
 ch=clip(1-sm(y,552,600),0,1)
 fdist=np.hypot((a-edge),(y-f)*.68)
 hem=607-13.4*(a/rx)**3+8.3*sm(y,566,648)-h
 dist=np.minimum(fdist,abs(hem))
 val+=.17*ga(dist,1,1.12)-.21*ga(dist,4,.54)+.12*ga(dist,4.79,.67)
 seam=y-(597+.028*(h-360))
 val+=-.19*ga(seam,0,.7)+.16*ga(seam,1.04,.84)
 val+=sm(y,604,623)*(-.15*ga(a,0,1.0)+.1*ga(a,1.7,.85))
 val+=.04*ga(dist,4.7,.45)*sin(2.9*(x+y+h))
 val+=.024*cos(.37*tk+.051*h)*ga(h,255,106)
 c=tint(c,val)+wr[...,None]*1.13-V(5,5,6)
 c=(c-V(128,91,46))*1.165+V(128,91,45)+np.maximum(scratch-1.21,0)[...,None]*24
 c+=np.maximum(noise(tk+2*sin(ty*.1)-ty*1.19,ty*.14,.65)-1.28,0)[...,None]*29
 # the denser topstitch catches salt and light
 dist=13.42*np.square(.43*sm(y,528,560))+np.hypot((a-edge),(y-f)*.76)
 crease=4.08+.43*sin(h*.071)
 c=tint(c,1+.23*ga(dist,crease,.61)*cos(2.24*h)+.08*ga(dist,2.7,.72))
 c+=sm(y,566,628)[...,None]*np.maximum(0,noise(x-.55*h,.16*h,.87)-1.15)[...,None]*25.
 c+=sm(y,581,545)[...,None]*np.maximum(0,noise(abs(x)*1.26+y*.89-.55*h,.22*h,.87)-1.5)[...,None]*23.
 c+=tint(V(9,7.1,2.1),sm(y,566,525)*sm(h,361,423)*sm(h,602,538))
 return c,lum(c)+.34*wr,clip(207-(lum(c)-75)*.48,129,220)
def coatpoint(u,h,s):
 rx,edge,f,b=axes(ip(coat_tbl,h))
 # arc from front fastening to centre vent
 theta=pi*u
 shape=sin(.5*pi*clip(u*2,0,1))
 x=np.where(u<=.5,edge+(rx-edge)*shape,rx*sin(theta))
 x+=sm(h,456,623)*10.*sm(u,.79,1)
 x+=sm(h,285,375)*sm(h,489,400)*sm(u,.28,0)*3.15
 # slight rounding at the chest edges and alternating flutes down the skirt
 y=mix(f,b,.5-.5*cos(theta)) + 14*sin(theta)*sm(u,.53,.05)
 env=sm(h,142,238)*(.27+.73*sm(h,268,568))
 ripple=(sin(u*TAU*5.42+.74*sin(.019*h+u*8)+.5*s)*3.2+sin(u*TAU*9.4+h*.019)*1.02)
 ripple+=.81*sin(u*TAU*3+h*.048)
 ripple*=env*sm(u,0,.19)*sm(u,1,.92)
 x+=sin(theta)*ripple
 y-=cos(theta)*ripple
 y-=sm(h,281,349)*sm(h,500,447)*sm(u,.23,0)*6.3
 y+=sm(h,224,325)*sm(u,.62,.17)*2*cos(h*.043+u*15)
 y-=sm(h,160,130)*sm(u,.49,.37)*sm(u,.135,.34)*1.47
 dz=sm(h,508,613)*(-5.1-13.3*(x/rx)**3+9*sm(y,560,648)+1.62*cos(u*TAU*4+s))
 dz+=sm(h,181,128)*(10.72*sin(theta)**2-3.7*cos(theta))
 dz+=14.4*sm(u,.32,0)*sm(h,154,124)
 return vec(s*x,y,h+dz)
edgeoil=plain('Oilskin • welt',(160,116,65),163,.0,1.34)
seam=plain('Saddle seam',(88,54,24),202)
waxshade=plain('Oilskin • underfold',(92,61,31),185)
u=np.r_[0,.014,.032,.064,.103,.15,.2,.25,.30,.35,.4,.45,.5,.55,.6,.65,.7,.75,.79,.83,.87,.905,.94,.966,.987,1][None,:]
h=V(125,127,129,133,139,147,156,165,178,194,211,229,246,265,283,296,311,327,346,367,390,411,436,455,465,485,509,535,558,578,593,603,609,613)[:,None]
def line(p,color,r=.57,n=5,**kw):return tube(p,r,color,n,[0,1,0],**kw)
for s in [-1,1]:
 obj('14  •  Waxed canvas',tails)
 p=coatpoint(u,h,s)
 mat=surf(p,'Oilcloth'+sw(s),lambda u,v,x,y,z,s=s:oil(u,v,x,y,z,s),1136,1630,False,rough=171,bump=1.04)
 grid(p,mat,rev=s<0,loop=False)
 # turn the edge inwards, with a rolled cord on the exposed border
 edge=p[:,0];a=V(s*1.34,2.1,0)
 grid(np.stack([edge,edge+a,edge+[4*s,3.6,0]]),waxshade,rev=s<0,loop=False)
 line(edge+[0,-.19,0],edgeoil,.88,4)
 tube(p[-1],.92,edgeoil,4,[0,0,1])
 tube(p[23:,-1],.79,edgeoil,4,[0,1,0],w=lambda j,i:tails(*p[23+j,-1]))
 if s==1:line(p[:24,-1],seam,.64,4)
 # sloped shoulder overset
 tab=V(0,.2,.5,.8,1)
 if s>0:
  # Sewn underlap on the right side of the kick vent
  panel=[]
  for x0,y0,z0 in p[23:,-1]:
   l=sm(z0,451,557)
   panel.append([[(x0+2.8)*(1-2*xx),y0-6.4-2.6*sin(pi*xx),z0-4.5*l] for xx in (0,.25,.5,.75,1.)])
  def underlap(u,v):
   return tint(sample(872+24*u,433+136*v),.46+.18*u)
  grid(panel,chart("Inner facing",100,515,underlap),loop=False,rev=False,w=lambda j,i:combine(tails(*p[23+j,-1]),tails(-p[23+j,-1,0],p[23+j,-1,1],p[23+j,-1,2]),sm(i,.12,3.88)))
 # Collar and notched lapel, actual layered folded cloth
 lap=[
 [[30,530,150],[35,528,152],[40,527,156],[42,527,158]],
 [[31,524,158],[40,523,159],[51,525,164],[65,533,171]],
 [[32.3,519,165],[41,518,166],[56,523,172],[68,531,173]],
 [[34,513,177],[43,512,178],[55,516,180],[65,525,182]],
 [[36.2,508,190],[44,505,191],[52,509,193],[60,518,195]],
 [[39,502,204],[44,501,205],[49,503,206],[54,508,208]],
 [[41,499,218],[44,498,219],[47,500,221],[50,503,221]],
 [[43,497,231],[44,497,231],[45,497,232],[46,498,232]],
 [[44,499,239],[44.5,499,238],[45,499,238],[45.5,499,238]]]
 ps=A(lap)*V(s,1,1)
 def flappaint(u,v,x,y,h,s=s):
  c=sample(1486+x*3.85,clip(548+4*(h-152),541,719))
  base=sample(913+55*cos(2.6+u*2),270+v*180)
  l=lum(c)
  c=blend(tint(base,1.22),c,sm(l,84,121)*sm(l,190,157)*sm(h,224,192)*.9)
  return tint(c,1-.14*ga(u,.12,.13))+multi(y+x,h)[...,None]
 grid(ps,surf(ps,'Storm lapel'+sw(s),flappaint,208,360,False),rev=s<0,loop=False)
 tube(ps[:,-1],1.06,edgeoil,5,[0,1,0])
 tube(ps[1],.87,edgeoil,4,[0,1,0])
 tube(mix(ps[2:7,-1],ps[2:7,-2],.38),.31,seam,4,[0,1,0])
 line([V(s*51,517,175),V(s*56,519.4,177.8)],seam,.53)
 # folded collar, circling around to centre back
 collar=[
 [[32,527,152],[34,525,154],[37,525,156],[42,525.8,155.6]],
 [[31,530,142],[39,528,146],[48,527,151],[57,529,155.7]],
 [[29,536,128],[43,534,138],[55,534,150],[68,536.4,159.6]],
 [[31,545,126],[43,544,135],[55,541,146.8],[67.45,543.5,156.7]],
 [[32,558,124],[44,556,134],[55,554,141.4],[62,554.8,147.6]],
 [[31,573,122],[42,573,131],[50,571,135.2],[55,571,141.3]],
 [[29,585,121],[39,586,129],[45,586,132.5],[48,586,136.6]],
 [[24,593,121],[31,597,126],[38,599,131],[41,600,136]],
 [[13,596,120],[19,600,125],[24,605,130],[25,606,134]],
 [[0,598,120],[0,602,125],[0,607,130],[0,609,134]]]
 ps=A(collar)*V(s,1,1)
 def collarpaint(u,v,x,y,h):
  c=sample(829+54*u,315+v*132)
  return tint(c,1.012+.044*u-.21*ga(u,.07,.1)-.25*ga(u,.85,.026)+.11*ga(u,.88,.018)+.14*ga(u,.86,.022)*cos(v*TAU*31))+multi(u*72,v*144)[...,None]*1.58
 grid(ps,surf(ps,'Collar'+sw(s),collarpaint,172,475,False),rev=s>0,loop=False)
 tube(ps[:,-1],1.01,edgeoil,5,[0,0,1])
 tube(ps[:,0],.85,seam,4,[0,0,1])
 tube(mix(ps[:,-1],ps[:,-2],.37),.31,seam,4,[0,0,1])

# Sleeves, softened accordion folds, deep turned cuffs.
def armtex(u,v,x,y,h,t):
 drape=sample(850+37*cos(t),210+1.2*(h-157)+3*sin(t))
 # map open sleeve without borrowing skin or sky at borders
 xi=abs(x);cx=lerp(h,[(146,66),(176,71),(211,85),(250,106),(290,122),(341,146)])
 dx=clip(xi-cx,-15,15)
 front=sample(232+np.sign(x)*(cx+dx),clip(h,177,301))
 side=sample(clip(y,566,601),clip(h,175,306))
 c=blend(drape,front,.69*sm(h,172,192)*sm(h,312,280)*sm(y,590,556)*sm(abs(xi-cx),23,14))
 c=blend(c,side,.83*sm(sin(t),-.1,.78)*sm(h,158,196)*sm(h,316,282))
 c=blend(c,sample(914+44*cos(t),312+1.1*(h-164)),sm(y,581,615)*.96)
 seam=arctan2(sin(t-2.62),cos(t-2.62))
 c=tint(c,1-.38*ga(seam,0,.037)+.18*ga(seam,.064,.043)+.08*ga(seam,-.071,.035))
 c+=multi(y+.7*xi,h)[...,None]*1.32
 c=(c-V(120,88,51))*1.26+V(123,89,48)
 c+=np.maximum(0,noise(xi-.66*y-h*.82,.22*h,.85)-1.15)[...,None]*22
 c+=np.maximum(0,noise(xi+.5*y+h*.72,.25*h,.6)-1.27)[...,None]*22
 return c-V(1,2,4),lum(c),186
# centre, depth, girth, amplitude of wrinkles
armtbl=[
(146.2,63,574,5,6,0),(147.1,64.2,574,10.2,13.7,.3),(152,65,574,14.74,19.41,.46),(162,67,574,18.67,24.3,1.1),(176,71,575,23.25,27.6,1.3),(190,78,577,24.3,28.7,1.3),(206,85,580,24.2,28.4,1.5),(219,91,583,23.5,27.8,1.22),(234,97,586,22.6,27,1.6),(245,102,589,23,27.3,1.9),(252,104.5,590,23.9,28.3,1.89),(259,107,591,24.1,29.7,2.82),(266,110,591,24.7,30,2.32),(274,114,590,23.3,29,2.16),(282,118,589,23.1,28.4,2.42),(295,124,587,23.6,27.7,1.46),(310,132,585,23.2,27,1.08),(323,137,583,23,26,.86),(336,143,582,22.5,24,.7),(343,146,581,20.8,21.7,0)]
def sleeve(row,s,t,folds=True):
 h,x,y,rx,ry,amp=row
 sy=sin(t);cy=cos(t)
 w=amp*(.51*sin(t*4+h*.053)+.26*cos(t*7-.12*h))
 if folds:
  w+=amp*(.49*sin(t*2+.27*h)+.41*sin(t*2.2-.36*h)+.22*cos(t*4-.2*h))*ga(h,266,38)
  w+=.78*sin(t*4.0+h*.032)*sm(h,321,229)
 r=(rx+w)*sy
 if not folds:r+=.61*cos(4*t+.128*h)
 pitch=sm(h,150,189)*.44
 return vec(s*(x+.917*r),y-(ry+w)*cy,h-pitch*r+ga(h,268,25)*2.5*sin(t*2+h*.035)+(.0 if folds else 1.28*sin(t*3)+.9*cos(t+s)))
def cuffpaint(u,v):
 c=sample(851+abs(u*183%104-52),440+v*49+5*cos(u*8))
 l=1.0-.26*ga(v,.167,.013)+.19*ga(v,.15,.025)-.29*ga(v,.67,.011)+.13*ga(v,.699,.019)
 l-=.43*sm(v,.81,.92)
 c=V(147,107,53)+(c-V(122,90,50))*1.21
 return tint(c,l)+multi(170*u,62*v)[...,None]*1.45+np.maximum(0,noise(u*144+v*30,v*12)-1.06)[...,None]*29
cuff=chart('Double oilcloth',576,170,cuffpaint,174,bump=1.14)
for s in [-1,1]:
 obj('15  •  Coat sleeves',arms)
 t=np.arange(18)*TAU/18-pi*.5
 p=A([sleeve(row,s,t) for row in armtbl])
 p[:, :, :2]=ndi.gaussian_filter(p[:,:,:2],(.48,.42,0),mode=("nearest","wrap","nearest"))
 coords=np.concatenate((p,np.broadcast_to(t,p.shape[:2])[...,None]),axis=2)
 mat=surf(coords,'Sleeve'+sw(s),armtex,636,766,rough=178,bump=1.08)
 grid(p,mat,rev=s<0,ends=True)
 # topstitch at rear; curved to pass over the folds
 tube(p[2:18,12],.51,seam,4,[0,1,0])
 p=[]
 for h,rx,ry in [(320,21,25),(318,24,27.8),(317.5,25.1,28.3),(319,26.8,29.5),(322,27.3,29.9),(342,27.8,30.5),(347,28.6,30.3),(349,28.4,30.2),(350.3,26.9,28.5),(349.6,23.7,24.2),(346.7,22.3,22.5),(340.5,21.3,21.1)]:
  p.append(sleeve((h,148+(h-350)*.46,581-(h-350)*.12,rx,ry,.82),s,t,False))
 grid(p,cuff,rev=s<0,v=V(.0,.025,.053,.08,.129,.648,.704,.768,.79,.83,.9,1))
 tube(p[4],.72,edgeoil,4,[.44*s,-.11,1],closed=True)
 tube(p[7],.74,edgeoil,4,[.44*s,-.11,1],closed=True)
 # dark facing visible inside the sleeve
 a=oval(143*s,581,342,14.1,15.2,18,-pi*.5)
 a[:,0]*=1
 if s<0:a[:,0]=s*286-a[:,0]
 grid([p[-1],a],waxshade,rev=s<0)
# Sailcloth trousers. The upper seam is shared across the crotch
trouser=[(332,33,571,35,44),(345,34,571,36,46),(362,35,571,37.8,48),(377,36,572,39.4,49),(392,37,572,39.4,49),(405,38,572,39.7,48.5),(417,39.5,571,39,47),(430,40.2,571,38.5,45.2),(445,42,570,38.8,44.7),(464,44,569,38.3,43.3),(482,46.5,569,38,42.8),(501,48,568.5,37.3,41.4),(522,50,568.4,36.4,41),(539,51,568.7,35.4,40.7),(551,52,569,35,41.3),(560,53,570,35.7,41),(570,54,571,35.3,40.5),(585,55.5,572,36.8,43.3),(596,57.4,573,35,43.2),(608,59.7,575,34.4,42.2),(617,62,576,36.2,43.2),(628,63,577,35.7,43.1),(637,64.5,577.5,33.6,42.3),(645,65.1,578,29,37),(652,65.7,578,25.7,32),(662,66.1,578,24,31),(672,66.4,578,23,28)]
def pants(u,v,x,y,h):
 a=abs(x)
 cx=38+clip(h-379,0,300)*.096
 k=clip(a-cx,-21,17)
 ff=sample(232+np.sign(x)*(cx+k),clip(h,383,647))
 # navy cloth from a section that is clear of the gear
 base=sample(187+13*cos(x*.16+y*.03),486+50*cos(h*.069+y*.075))
 bb=sample(909-np.sign(x)*(60+k),clip(h,622,643))
 c=blend(base,ff,sm(y,592,550)*sm(h,410,458)*sm(abs(k),23,13)*.84)
 c=blend(c,bb,sm(y,587,606)*sm(h,608,629)*.68)
 c=tint(c,1-.29*ga(y,581,1.05)+.13*ga(y,582.4,.77))
 knee=sm(h,528,591)*sm(h,658,642)
 z=h+.38*(a-cx)*cos(h*.074)+3.8*sin(x*.079+y*.062)
 c=tint(c,1+knee*(.216*cos(z*.244)-.26*ga(sin(z*.24),-.94,.17)+.105*sin(x*.23+y*.07+h*.3)))
 fly=sm(y,553,530)*sm(h,365,374)*sm(h,406,396)
 c=tint(c,1+fly*(-.54*ga(x,-2,.9)+.22*ga(x,.1,.98)-.25*ga(x,6,.8)+.18*ga(x,7,.72)))
 c+=np.maximum(0,noise(x+.49*y+h*.78,.35*h)-1.31)[...,None]*7.1
 c+=multi(x+y*.31,h)[...,None]*.82+sin((x*.6+y*.5+h)*TAU*.75)[...,None]*1.23
 return c+V(1,2,3)
for s in [-1,1]:
 obj('16  •  Sailcloth trousers',legs)
 t=np.arange(20)*TAU/20-pi/2
 p=[]
 for h,x,y,r,d in trouser:
  z=sin(t);f=cos(t)
  w=1.57*sin(t*5+h*.016+s*.16)+.74*cos(t*3.0-h*.04)+.92*sin(t*6.0+h*.12)
  w+=sm(h,523,586)*(2.16*sin(t*2+.254*h+.84*sin(t*2.0))+1.25*sin(3*t-.283*h))
  hh=h+sm(h,520,604)*(4.8*sin(t*2.1+.09*h)+1.4*cos(t*4+.12*h))
  ax=x+(r+w)*z
  ay=y-(d+w)*f
  if h<=405:
   # continuous centre yoke and shared crotch
   m=sm(h,409,356)
   root=max(0,1-ramp(h,392,416))
   ax=abs(ax)
   for j in [0,1,2,3,17,18,19]:
    ax[j]=0
    ay[j]=572-48.4*f[j]
   for j in [4,16]:
    ax[j]=11
    ay[j]=572-48.3*f[j]
   if h==405:hh=hh+sm(z,-.48,-1)*9
  elif h==417:ax=np.maximum(ax,1.55)
  fit=sm(h,403,355)
  ax*=1-.14*fit
  ay=572+(ay-572)*(1-.167*sm(h,427,364))
  p.append(vec(s*ax,ay,hh))
 p=A(p)
 p[:,:,:2]=ndi.gaussian_filter(p[:,:,:2],(.42,.32,0),mode=("nearest","wrap","nearest"))
 p[:6,:4,0]=0.;p[:6,-3:,0]=0.
 grid(p,surf(p,'Sailcloth'+sw(s),pants,658,992,rough=221,bump=1.34),rev=s<0,skip=lambda j,i:j<5 and (i<3 or i>=17))
# Boots: leather shaft, vamp, cuff, protective toe and lugged welt.
def footweight(x,y,h):
 sd=sw(x)
 g=sm(h,733,782);toe=sm(y,555,519)
 return combine('Shin'+sd,dual('Foot'+sd,'Toe'+sd,toe),g)
def bootpaint(u,v,x,y,h):
 x0=67+sm(h,670,770)*5.4+sm(y,571,507)*5
 d=abs(x)-x0
 c0=sample(clip(296+d*.8,280,309),clip(h,661,801))
 c0=blend(c0,sample(clip(309+d*.83,293,324),clip(h,758,805)),sm(h,773,791)*sm(y,541,512)*.68)
 c1=sample(clip(y,499,607),clip(h,662,799))
 # reject background highlights at silhouette
 base=V(50,46,43)+multi(y+x*.42,h)[...,None]
 c0=blend(c0,base,sm(lum(c0),81,124))
 c1=blend(c1,base,sm(lum(c1),82,122))
 c=blend(c0,c1,sm(abs(d),8,19))
 c=blend(c,base,.33)
 # vamp and rounded caps. Extend the calf hide over the toe box
 toe=sm(y,541,506)
 grain=sample(156+13*sin(d*.068+y*.037),713.7+11*cos(h*.17+d*.11))
 toecol=blend(base,grain,.56)
 toecol+=(-7.1*ga(h,805,3)+10.3*ga(h,795,3)*ga(y,499,21)+4.8*ga(d,-7,6.5))[...,None]
 c=blend(c,toecol,toe*.969)
 scuff=noise(y*.5+x,h,.9)+.58*noise(y,h,2)
 panel=ga(h,786,10)*sm(y,570,591)
 c+=np.maximum(scuff-1.35,0)[...,None]*24+vec(2,1,0)+multi(x+y,h)[...,None]*.32
 c=(c-V(54,49,45))*1.34+V(43,39,36)
 toe=y-529.3-.32*abs(d)
 line=ga(toe,0,1.07)*sm(h,771,791)*sm(h,810,801)
 c=tint(c,1-.42*line+.31*ga(toe,1.93,.93)*sm(h,771,791))
 # broad sweeping quarter seam and double stitching on the heel
 q=y-579.9+.24*(h-784)+.0094*(h-784)**2
 heel=sm(y,563,577)*sm(h,777,795)
 seam=1+(-.56*ga(q,0,1.17)+.47*ga(q,1.69,.92)+.28*ga(q,-2.12,.61)*cos(h*2.31))*heel
 c=tint(c,seam)
 c+=ga(h,779,6.3)[...,None]*ga(y,553.3,7.7)[...,None]*10.
 c+=(ga(h,795,4.8)*ga(d,-4,11)*ga(y,504,15)*15+ga(h,754,21)*ga(d,-6.5,4)*sm(y,580,550)*8.)[...,None]
 return c,lum(c)+scuff*6,clip(103-(lum(c)-36)*.57,65,163)
bootprof=[(662,66,26,548,612),(676,66,26,550,612),(687,66.8,26,550,612),(701,68,24.4,552,611),(720,69.6,21.5,554,609),(737,71,19.4,556,607),(748,71.6,18.8,555,606),(756,72,18.5,554,605.8),(764,72,18.7,551,607.1),(772,72.8,19.6,546,608.4),(778,73,20.1,540,609.7),(784,73.5,20.9,532,610.8),(789,74.1,21.8,520,611.9),(792,74.4,22.9,509,612.2),(795,74.8,23.7,500.4,612.4),(800,75,24.3,495.9,612),(805,75,24.4,494.9,611.3),(809,75,24.2,495.6,611.4)]
sole=plain('Rubber',(54,46,39),185)
welt=plain('Edge dressing',(91,77,65),171,0,1.1)
polish=plain('Leather beading',(98,83,68),153,0,1.08)
def shoe(s,h,x,rx,fr,bk,t,extra=0):
 f=cos(t);z=sin(t)
 y=.5*(fr+bk-(bk-fr)*f)+ga(h,793.2,3.3)*ga(arctan2(sin(t),cos(t)),0,.77)*1.1
 xx=x+sm(y,567,507)*3.71-sm(y,566,591)*2.0
 fwd=sm(h,775,798)
 fac=1+fwd*(.138*f+.098*f*f-.107*ga(y,565,11)+.19*ga(y,592,10))
 w=ga(h,760,18)*(.92*sin(t*4+h*.39)+.71*sin(t*3-h*.26))
 ax=xx+(rx*fac+w+extra)*z
 return vec(s*ax,y-extra*f+w*f,h+ga(h,761,19)*sin(t*2-h*.2)*1.86-fwd*sm(h,792,810)*(5*sm(y,555,585)+4*sm(y,525,490)+4.45*ga(y,571,16)+2.21*sm(h,804,819)*ga(y,568,15))+ga(h,794,4.93)*sm(y,527,491)*.38)
for s in [-1,1]:
 obj('17  •  Sea boots',footweight)
 t=np.arange(22)*TAU/22
 p=A([shoe(s,*row,t) for row in bootprof])
 grid(p,surf(p,'Boots'+sw(s),bootpaint,610,674,rough=146,bump=.86),rev=s<0)
 # heel counters and instep stitching
 for sign in (-1,1):
  q=p[:,4 if sign==1 else -4].copy()
  # the outer counter follows the long curve around the heel
  heel=A([mix(p[r,int(k)*sign],p[r,(int(k)+1)*sign],k-int(k)) for r,k in [(6,9.44),(7,8.66),(8,7.79),(9,6.97),(10,6.55),(11,6.31),(12,6.22),(13,6.18),(14,6.34),(15,6.52),(16,6.8),(17,7.16)]])
  tube(heel,.63,welt,4,[0,1,0])
 tube(p[3:10,11],.57,welt,4,[1,0,0])
 # arched seam across the instep
 way=[(6,0),(6.18,1.03),(6.66,1.94),(7.32,2.52),(8.12,2.95),(9.0,3.21),(9.87,3.47),(10.78,3.76),(11.55,4.13),(12.19,4.71),(12.68,5.33),(13.2,5.6),(14,5.88),(15,6.04)]
 def outline(sgn,r,j):
  i=int(r);k=int(j)
  def interp(a):return mix(p[a,k*sgn],p[a,(k+1)*sgn],j-k)
  return mix(interp(i),interp(i+1),r-i)+V(.19*s*sgn*sin(j*.27),-.19*cos(j*.27),0)
 panel=A([outline(-1,r,j) for r,j in way[:0:-1]]+[outline(1,r,j) for r,j in way])
 tube(panel,.59,polish,4,[0,1,0])
 for ind in [7,-7]:
  stud=p[15,ind]
  ball(stud,[1.04,.96,1.05],plain("Boot rivet",(132,93,55),151,124),6,3)
 # roll-over cuff
 a=np.arange(18)*TAU/18
 cuffs=[(661,25.1,32),(655,26.2,33.9),(652.5,28.8,36.7),(653.5,30.5,37.5),(657,31.5,37.8),(681,31.3,37.1),(687,31.6,37.2),(689,30.2,36.1),(690.1,26.1,32.4),(688.4,24,29.1)]
 p=A([vec(s*(66.7+rx*sin(a)),580-ry*cos(a),h+.98*sin(a*3+s)+1.4*cos(a)) for h,rx,ry in cuffs])
 grid(p,surf(p,'Turn down'+sw(s),bootpaint,572,160,bump=1.1),rev=s<0)
 tube(p[3],.72,polish,4,[0,0,1],closed=True)
 tube(p[-3],.67,welt,4,[0,0,1],closed=True)
 # welt and outsole
 p=A([shoe(s,h,75,24.24,495,611.5,t,i) for h,i in [(807.1,.25),(807.5,1.7),(809.4,2.25),(812.4,2.2),(815.91,2.),(818.64,1.6)]])
 grid(p,sole,rev=s<0,ends='last')
 tube(p[2],1.29,welt,5,[0,0,1],closed=True)
 # Leather heel stack behind the arch
 heel_outline=np.array([[-18,577],[-8,575],[9,575],[18,578],[21,587],[19,600],[15,608],[8,611],[-8,611],[-16,607],[-20,599],[-21,588]])
 hx,hy=heel_outline.T
 stackp=[vec(s*(73+hx*scale),592+(hy-592)*scale,zz) for zz,scale in [(809,1.005),(814,1.01),(818.8,1.004),(819,.982)]]
 grid(stackp,sole,rev=s<0,ends=True)
 tube(stackp[1],.54,welt,4,[0,0,1],closed=True)
 # separate tread blocks leave a real arch
 for i,(yy,hgt,sz,ww) in enumerate([(505,818.4,8,16.7),(516,821.2,9.75,23),(528,822,10.8,25),(540,822,10.6,25),(551,821,9,22),(585,821.5,12.6,19.6),(597,822,10,18.9),(607,821.1,7.7,13.9)]):
  z0=813 if yy<560 else 810
  mid=75+sm(yy,567,507)*3.71-sm(yy,566,591)*2
  offset=sz/2
  feet=[(-1,-.22),(-.82,-1),(.82,-1),(1,-.22),(.99,.68),(.78,1),(-.78,1),(-1,.4)]
  p=A([vec(s*(mid+k*ww*taper),yy+j*offset*taper,h) for h,taper in [(z0,1.032),(hgt-1.1,1.0),(hgt,.947)] for k,j in feet]).reshape((3,-1,3))
  grid(p,sole,rev=s<0,ends=True)

