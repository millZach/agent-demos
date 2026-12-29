from studio import *
from clothes import sides
base='383538'; coal='17161a'; welt='534e4d'
@lru_cache(None)
def bootpaint():
 t=Paint(426,293,'39373a',(0,744,1,852))
 t.gradient([(744,'27272b'),(749,'423e3f'),(755,'353438'),(764,'363538'),(768,'262428'),(780,'373437'),(803,'38363a'),(811,'2c2a2e'),(815,'393538'),(827,'403e40'),(840,'3a383b'),(844,'27262a'),(850,'1a191b')])
 for i in [0,1]:
  a=1 if i==0 else -1
  def p(*path):return [(i+a*x,z)for x,z in path]
  t.poly('26242a',*p((.055,774),(.15,790),(.229,798),(.161,795),(.212,805),(.143,804),(.08,790),(.041,795)))
  t.poly('211f21',*p((.105,814),(.197,813),(.308,803),(.24,812),(.169,817),(.26,815),(.332,808),(.243,819),(.106,821)))
  t.poly('494649',*p((.16,752),(.29,751),(.333,755),(.164,754)))
  t.poly('2b292c',*p((.349,746),(.363,763),(.352,780),(.375,803),(.382,811),(.402,832),(.414,779),(.415,747)))
  t.line('1b1a1e',2,*p((.0,770),(.28,770),(.355,768)))
  t.line('151419',1.8,*p((.36,746),(.351,778),(.356,800),(.344,816),(.327,823),(.31,828),(.305,845)))
  t.line('565052',1.15,*p((.354,751),(.347,784),(.351,799),(.339,816),(.321,824)))
  t.line('1b191e',3.5,*p((.0,808),(.055,809),(.114,819),(.158,841)))
  t.line('514d50',2,*p((.0,811),(.058,812),(.104,820),(.147,842)))
  t.line('232225',1.5,*p((.167,830),(.195,825),(.244,823),(.31,830)))
  t.line('242426',1.4,*p((.335,826),(.411,821),(.453,815),(.496,814)))
 t.line('4c4a4c',3,(.447,828),(.493,826),(.548,828))
 t.line('232126',1.7,(.414,836),(.438,831),(.492,829),(.557,831),(.597,837))
 return t
@lru_cache(None)
def leatherlace():
 t=Paint(60,36,'bc7d37');t.gradient([(0,'543122'),(.15,'402418'),(.229,'543018'),(.315,'dc964a'),(.41,'efb06a'),(.535,'ac6e38'),(.63,'ab692e'),(.703,'5d381c'),(.8,'291e18'),(1,'18171a')],0)
 return t
@lru_cache(None)
def solepaint():
 t=Paint(200,71,'595453');t.gradient([(0,'19181b'),(.1,'514f50'),(.19,'635e5d'),(.26,'544f4d'),(.66,'4f4a49'),(.86,'373433'),(1,'262526')])
 return t
def footwt(s,h):
 def f(p,i):
  x,y,z=p
  if z<=815:return wm('Shin'+h,'Foot'+h,ramp(756,808,z))
  return wm('Foot'+h,'Toe'+h,ramp(-30,-55,y))
 return f
def boots():
 setgroup('13   Trail boots')
 for s,h in sides:
  w=footwt(s,h)
  def loc(x,y,z):return A([s*(79+x-(y-10)*.094),y,z])
  prof=[(746,22,25,10),(749,25,29,10),(763,24,28,10),(768,22.5,26.5,10),(778,21.1,26,10),(789,20.5,26.5,9),(796,22,28,7),(802,22,29,5),(810,23,34,3),(816,25.5,41,-3),(821,27.5,52,-13),(826,28.6,56,-17),(834,29,57,-18),(843,29,57,-18),(848,28.5,56,-18)]
  def form(p,a,j):
   x,y,z=p
   if z>815:
    # instep and toe
    z-=3.9*ramp(-36,-72,y)*ramp(825,845,z)
    x*=1-.14*ramp(-17,23,y)
    z-=2.8*np.exp(-((y+4)/20)**2)
   return loc(x,y,z)
  lathe(prof,bootpaint(),w,n=16,power=.81,deform=form,uvfn=lambda p,a,j:[.5+s*a/(2*pi),(prof[j][0]-744)/108],flip=s<0,edge=1.29,edgecolor=coal,capcolor='211f24')
  # padded tongue
  tube([(*loc(0,y,z),rx,d)for y,z,rx,d in [(-16,743,10,2),(-17,746,15,5),(-17,768,15,3),(-20,790,14.5,4),(-27,804,15,4),(-40,814,16,3.5),(-51,819,14,2.5)]],'444043',w,n=8,edge=.65,power=.73,axis=X,edgecolor=coal)
  # welt, lifted arch and tread
  def sole(p,a,j):
   x,y,z=p
   arch=ramp(-24,-9,y)*ramp(13,-1,y)
   z-=5.8*ramp(-44,-80,y)+5*arch
   return loc(x*(1-.145*ramp(-12,25,y)-.094*arch),y,z)
  lathe([(842,29,58,-18),(844,31,59,-18),(848,32,59.7,-18),(856.3,32,60,-18),(860,31.1,60,-18)],solepaint(),w,n=16,power=.68,deform=sole,flip=s<0,edge=1.05,edgecolor='181619',capcolor='2b292c')
  for y,r,d in [(-70,23,6),(-56,29.5,5.7),(-41,31,6.8),(-25,30.8,6),(8,26,6),(22,27,6),(34,23,6)]:
   def lug(p,a,j):
    x,y,z=p
    z-=5.8*ramp(-44,-80,y)
    return loc(x,y+.11*abs(x)*(-1 if y>0 else 1),z)
   lathe([(855.2,r+1,d,y),(865.93,r-.32,d-.12,y)],'312f32',w,n=8,power=.38,deform=lug,flip=s<0,edge=0,edgecolor='171719',capcolor='242226')
  setgroup('14   Waxed laces')
  # rings for eyelets and crisscrossing laces
  path=[(16,-17.8,758),(15.9,-18,775),(15.5,-20,791),(16,-27,805),(16,-39,814),(15,-53,821)]
  for q in [1,-1]:
   for j,(x,y,z) in enumerate(path):
    a=[.15,.22,.26,.55,.95,1.18][j]
    N=A([.41*q*s,-cos(a),-sin(a)]);D=norm(np.cross(N,X));T=norm(np.cross(N,D))
    p=loc(q*x,y,z)
    # octagonal eyelet: dark core, brass lip
    tube([*( [(*p,3.6),(*(p+N*1.7),3.45)] )],'af7a3e',w,n=6,edge=0,axis=T,capcolor='694225',edgecolor='241913')
    if j!=0:
     x0,y0,z0=path[j-1]
     mid=loc(0,(y+y0)/2-5.5*cos(a),(z+z0)/2-5.5*sin(a)+q*.7)
     line([p+N*1.83,mid,loc(-q*x0,y0-1.6*cos(a),z0-1.3*sin(a))],1.29,leatherlace(),w,n=5,edge=0,side=-Y-Z*.28,edgecolor='281810')
   # bow
   line([loc(q*x,y,z)for x,y,z in [(1,-24,756),(9,-23,754),(17,-22,756),(20,-22,760),(19,-23,764),(15,-25,766),(11,-27,765),(6,-27,761),(1,-26,757)]],1.29,leatherlace(),w,n=5,edge=.4,side=-Y,edgecolor='291818')
   line([loc(q*x,y,z)for x,y,z in [(1,-27,756),(7,-27,771),(10,-27,781),(13,-28,788+3*q)]],1.19,leatherlace(),w,n=5,edge=.42,side=-Y,edgecolor='251710')
   line([loc(q*x,y,z)for x,y,z in [(13,-28,788+3*q),(13.6,-28,792+3*q)]],1.64,'c49458',w,n=5,edge=.43)
  ball(loc(0,-27,756),(3.4,2.65,3.45),'c78e51',w,n=7,k=4,edge=.55)
  setgroup('13   Trail boots')
