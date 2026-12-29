from core import *
def stripe(rgb,x,a,w,color='171319',f=.77,aa=.25):
 return paste(rgb,col(color),f*line(x,a,w,aa))
def stitch(rgb,x,z,a,w,color='f2be74'):
 return stripe(rgb,x,a,w,color,.66*smooth(-.35,.15,cs(z*2.3)))
def base(n,c1,c2,amt=.21):
 l=dot(n,V([-.23,-.16,-.92]))
 return dark(tint(c2,c1,smooth(-.46,-.39,l)),.984+amt*.26*l)
def seam(rgb,x,a,w=.46,f=.71):
 return dark(rgb,1-line(x,a,w,.28)*f+.086*line(x,a-1,w,.36))
def cloth(n):return base(n,'ffca36','c5891c',.33)
def elastic(u,v,p,n):
 x,y,z=np.moveaxis(p,-1,0)
 rgb=cloth(n)
 rgb=seam(rgb,abs(sn(u*54+v*.066)),0,.039,.42)
 rgb=seam(rgb,v,0,.042,.61) if False else stripe(rgb,v,0,.053,'865514',.88,.03)
 rgb=stripe(rgb,v,1,.091,'6b4213',.79,.028)
 rgb=stripe(rgb,mn(u,1-u),.005,.004,'713c13',.89,.003)
 return rgb
def collartex(u,v,p,n):
 x,y,z=np.moveaxis(p,-1,0)
 e=mn(u,1-u)
 rgb=cloth(n)
 # edge tape and pin-tuck
 rgb=paste(rgb,col('ca8b19'),.77*smooth(179,182,z)*smooth(189,180,z)*smooth(.04,.095,e))
 rgb=stripe(rgb,e,.048,.002,'7d4310',.85,.0015)
 rgb=stripe(rgb,e,0,.005,'874c0d',.94,.002)
 rgb=stripe(rgb,v,.015,.015,'713705',.71,.009)
 rgb=stripe(rgb,v,.995,.017,'593618',.89,.012)
 rgb=paste(rgb,col('fff49a'),.7*line(v,.045,.013,.008))
 return rgb
def hoodtex(u,v,p,n):
 x,y,z=np.moveaxis(p,-1,0); rgb=cloth(n)
 rgb=seam(rgb,x,0,.46,.4)
 return stripe(rgb,v,.87,.022,'794419',.65,.014)
def jactex(u,v,p,n):
 x,y,z=np.moveaxis(p,-1,0); rgb=cloth(n)
 a=abs(x);f=clamp((-y+5)/12);b=clamp((y+4)/12)
 # back yoke and princess seams
 rgb=seam(rgb,z,220+8*b+.0022*x*x,.52,.55)
 rgb=seam(rgb,x,0,.55,.46*b)
 rgb=seam(rgb,a,37+4*cs((z-233)*.058),.43,.34*f)
 rgb=seam(rgb,a,19-.036*(z-215),.38,.32*f*smooth(216,225,z))
 rgb=seam(rgb,z,262+.17*(a-19),.46,.54*f*smooth(17,23,a)*smooth(49,41,a))
 rgb=seam(rgb,z,288+.86*sn(5*(u*2*pi)),.62,.58)
 e=mn(u,1-u)
 rgb=stripe(rgb,e,.017,.0014,'874812',.88,.001)
 rgb=stripe(rgb,e,.004,.0036,'693508',.82,.0015)
 rgb=stripe(rgb,e,.009,.0023,'ffe879',.78,.0017)
 for Z,X,W,A in [(269,39,16,.15),(229,51,11,-1.2),(199,20,12,.6),(284,44,9,-1.1)]:
  e=abs(a-X)/W; tri=smooth(1.03,.93,e+abs((z-Z-A*(a-X))/(4.3)))
  rgb=paste(rgb,col('99541c'),tri*f*.63)
 return rgb
def sleevetex(u,v,p,n):
 x,y,z=np.moveaxis(p,-1,0)
 t=(u-.5)*2*pi
 rgb=cloth(n)
 back=smooth(-.44,.45,-cs(t))
 rgb=paste(rgb,col('ffc636'),.69*back)
 # broad shadow planes on the underside of the sleeves
 t0=(u+.5)%1-.5
 armfold=smooth(1.02,.91,abs(t0-.09)/.175+abs(v-.647-.46*t0)/.073)
 armfold+=smooth(1.04,.83,abs(t0+.15)/.117+abs(v-.68+1.15*t0)/.041)
 armfold+=smooth(1.08,.86,abs(t0-.071)/.15+abs(v-.766-.72*t0)/.032)
 rgb=paste(rgb,col('b27612'),.74*armfold)
 rgb=stripe(rgb,v,.336,.004,'995510',.93,.0027)
 rgb=stripe(rgb,v,.35,.006,'ffea7c',.74,.003)
 rgb=stripe(rgb,u,.225,.003,'75410f',.83,.002)
 rgb=stripe(rgb,u,.839,.0028,'a3650f',.71,.002)
 rgb=stripe(rgb,u,.56+.07*v,.002,'ad6816',.55*smooth(.6,.36,v),.002)
 for a,b,h,w,d in [(.41,.365,.08,.016,.65),(.79,.56,.092,.018,.24),(.54,.61,.14,.013,.48),(.87,.72,.154,.043,.37),(.27,.47,.079,.025,-.89),(.32,.92,.063,.025,.93),(.6,.96,.065,.031,-.61)]:
  f=smooth(1.06,.91,abs(u-a)/h+abs(v-b-d*(u-a))/w)
  rgb=paste(rgb,col('a86914'),.51*f)
 rgb=stripe(rgb,v,1,.018,'995210',.87,.006)
 return rgb
def knits(u,v,p,n):
 x,y,z=np.moveaxis(p,-1,0);a=abs(x);f=clamp(-y/6)
 rgb=base(n,'383541','24212c')
 rgb=paste(rgb,col('14141f'),smooth(304,307,z)*smooth(320,316,z)*smooth(3,10,a)*.44)
 rgb=seam(rgb,a,31+.19*mx(0,z-327),.57,.44*smooth(311,325,z))
 for Z,H,W in [(179,5,27),(192,3,26),(325,3,45),(336,2.75,29)]:
  rgb=paste(rgb,col('17151e'),.89*smooth(1.22,.72,abs(z-Z+.012*x*x)/H+abs(x)/W))
 rgb=seam(rgb,z,179-x*x*.012,.46,.58)
 return rgb
def band(u,v,p,n):
 rgb=base(n,'34323f','20202b')
 return stripe(stripe(rgb,v,0,.091,'171521',.89,.033),v,1,.10,'141520',.92,.02)
def denim(u,v,p,n):
 x,y,z=np.moveaxis(p,-1,0)
 t=(u-.5)*pi*2
 a=sn(t)
 f=smooth(-.14,.36,cs(t))
 rgb=base(n,'393e54','24273a',.56)
 # welt and fly
 rgb=seam(rgb,x,0,.35,.38*smooth(439,424,z))
 rgb=seam(rgb,x,10,.43,.61*smooth(408,400,z)*f*smooth(-2,-13,y))
 rgb=seam(rgb,z,399+sqrt(mx(0,100-x**2)),.55,.58*f*smooth(11,9,x))
 rgb=seam(rgb,x,45+.63*(z-362)+.004*(z-380)**2,.76,.77*f*smooth(404,397,z))
 rgb=seam(rgb,x,47+.63*(z-362)+.004*(z-380)**2,.5,.57*f*smooth(404,397,z))
 # side panels, double-stitched outseam
 rgb=stripe(rgb,u,.59,.00165,'121622',.62*smooth(393,428,z),.0013)
 rgb=stripe(rgb,u,.908,.0019,'121622',.65*smooth(393,424,z),.0014)
 rgb=stripe(rgb,u,.75,.0015,'121622',.54*smooth(404,446,z),.0015)
 rgb=paste(rgb,col('161928'),.51*smooth(.06,.18,a)*smooth(459,466,z)*smooth(559,539,z))
 rgb=paste(rgb,col('181925'),.46*smooth(1.09,.94,abs(z-425-.43*x)/6+x/53))
 rgb=paste(rgb,col('191b2d'),.62*smooth(1.12,.88,abs(z-413+.32*x)/5+x/38))
 rgb=paste(rgb,col('191925'),.44*smooth(1.12,.82,abs(z-416-x*1.67)/9+x/46))
 # angular fold shadows, knees and stacked cuffs
 for Z,A,W,B,Q in [(523,.69,10,.74,.71),(566,-.38,7,-.65,.57),(592,.87,12,.03,1.1),(623,-1.14,12,-.46,.89),(640,-.71,9,.86,.79),(671,1.16,10,-.39,.84),(695,-.53,11,.54,.82),(714,.38,10,-.48,.91),(725,-.39,8,.48,.85),(739,.21,6,-.19,.9)]:
  Z+=M.s*7*sn(Z*3.7128)+8*cs(t)
  ease=smooth(1.1,.89,abs(a-B)/Q+abs(z-Z-A*27*(a-B)-3*cs(4*t))/W)
  ease*=smooth(-.45,.08,sn(Z*.14+u*3.7))
  rgb=paste(rgb,col('161927'),.76*ease)
 return rgb
def pocketpaint(flap=False):
 def paint(u,v,p,n):
  rgb=base(n,'3a3e54','252735')
  q=mn(abs(u-.5),mn(u,1-u))
  if not flap:
   rgb=dark(rgb,1-.31*smooth(.46,.26,v))
   for Q in [.056,.20]:
    rgb=stripe(rgb,q,Q,.0036,'191925',.79,.0031)
    rgb=stripe(rgb,q,Q+.009,.003,'606075',.41,.0026)
  else:rgb=stripe(rgb,v,.82,.015,'141621',.78,.009)
  rgb=stripe(rgb,q,.178,.004,'171823',.74,.0025)
  rgb=stripe(rgb,v,.953,.031,'131423',.91,.017)
  rgb=stripe(rgb,v,0,.047,'131623',.86,.02)
  return rgb
 return paint
def straps(u,v,p,n):
 q=mn(abs(u-.5),mn(u,1-u))
 rgb=base(n,'83563f','643a28')
 rgb=stripe(rgb,q,.216,.044,'371f1b',.93,.02)
 rgb=stripe(rgb,q,.135,.013,'472820',.84,.012)
 rgb=stripe(rgb,q,.117,.009,'c59065',.84*smooth(-.16,.3,sn(331*v)),.011)
 return rgb
def satcheltex(lid=False):
 def paint(u,v,p,n):
  q=mn(abs(u-.5),mn(u,1-u))
  rgb=base(n,'875941' if lid else '754831','502d22',.53)
  if not lid:rgb=dark(rgb,1-.27*gauss(v,.48,.136))
  for Q in [.15,.224]:
   rgb=stripe(rgb,q,Q,.006,'321f19',.85,.003)
   rgb=stripe(rgb,q,Q-.007,.003,'e6a96e',.61,.002)
  rgb=stripe(rgb,v,.918,.018,'c7875b',.54,.01)
  rgb=stripe(rgb,v,.956,.027,'301b1a',.88,.018)
  rgb=stripe(rgb,v,.867,.006,'dda56c',.62*smooth(-.28,.3,sn(194*u)),.007)
  return rgb
 return paint
def gloves(u,v,p,n):
 rgb=base(n,'3a353c','27252a')
 rgb=stripe(rgb,v,.726,.015,'1a161f',.83,.011)
 rgb=stripe(rgb,v,.79,.01,'51494f',.64,.008)
 rgb=stripe(rgb,u,.725,.006,'231e24',.65,.004)
 return rgb
