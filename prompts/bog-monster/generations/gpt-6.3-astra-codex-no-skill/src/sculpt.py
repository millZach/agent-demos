import numpy as np, math, random, os, pickle, sys
from math import pi, sin, cos, sqrt, atan2, exp, radians
from collections import Counter
from scipy.interpolate import CubicSpline, PchipInterpolator
from numpy.linalg import norm
V=lambda *v:np.array(v, dtype=float)
X,Y,Z=np.eye(3)
def unit(v): return np.asarray(v)/max(1e-8,norm(v))
def lerp(a,b,x): return a+(b-a)*x
def sat(t):return min(1,max(0,t))
def sm(a,b,t):x=sat((t-a)/(b-a));return x*x*(3-2*x)
def ga(t):return exp(-t*t)
def pow1(t,e):return math.copysign(abs(t)**e,t)
def roll(v,a,t):return v*cos(t)+np.cross(a,v)*sin(t)+np.dot(a,v)*(1-cos(t))*a
def path(rows,k=1):
 a=np.asarray(rows,float)
 if k==1:return a
 t=np.arange(len(a))
 return PchipInterpolator(t,a,axis=0)(np.linspace(0,len(a)-1,round(k*(len(a)-1))+1))
random.seed(4242)
rand=random.uniform
shapes=[]
bones={}
def bone(n,h,t,parent=None):
 bones[n]=(np.asarray(h,float),np.asarray(t,float),parent)
 return n
def side(s):return '.L' if s==1 else '.R'
def weights(q,*chain):
 name=chain[0]
 for a,b,n in chain[1:]:
  if q<=a:return {name:1}
  if q<b:
   f=(q-a)/(b-a)
   f=.6*f+.4*f*f*(3-2*f)
   return {name:1-f,n:f}
  name=n
 return {name:1}
def wt(w,p):
 if callable(w):w=w(p)
 return {w:1} if isinstance(w,str) else w
def add(name,mat,grid,w,**opts):
 g=np.asarray(grid,dtype=float)
 ws=[[wt(w,p) for p in ring] for ring in g]
 shapes.append(dict(name=name,mat=mat,p=g,w=ws,**opts))
 return g
def loft(name,mat,rows,w,n=12,fn=None,k=1,axis=X,se=1,twist=0,**opts):
 r=path(rows,k)
 grid=[]
 directions=np.gradient(r[:,:3],axis=0)
 for j,row in enumerate(r):
  c=row[:3]
  a=row[3]
  b=row[4] if len(row)>4 else a
  t=j/(len(r)-1)
  tan=unit(directions[j])
  if len(row)>5:
   tan=V(0,sin(radians(row[5])),cos(radians(row[5])))
  e1=unit(axis-np.dot(axis,tan)*tan)
  if twist:e1=roll(e1,tan,twist*t)
  e2=np.cross(tan,e1)
  ring=[]
  for i in range(n):
   u=2*pi*i/n-pi
   sn,cs=sin(u),-cos(u)
   d=e1*a*pow1(sn,se)+e2*b*pow1(cs,se)
   p=c+d
   if fn is not None:p=fn(p,u,t,c,d,e1,e2)
   ring.append(p)
  grid.append(ring)
 return add(name,mat,grid,w,**opts)
def oval(name,mat,c,rad,w,n=10,rings=6,axes=None,fn=None,**opts):
 c=np.array(c,float)
 A,B,C=np.eye(3) if axes is None else np.asarray(axes)
 a,b,d=rad
 grid=[]
 for j in range(rings):
  v=(j+.23)/(rings-.54)*pi-pi/2
  row=[]
  for i in range(n):
   u=2*pi*i/n-pi
   off=A*a*sin(u)*cos(v)-B*b*cos(u)*cos(v)+C*d*sin(v)
   p=c+off
   if fn:p=fn(p,u,v,c,off,A,B)
   row.append(p)
  grid.append(row)
 return add(name,mat,grid,w,**opts)
def mix(w1,w2,t):
 return {k:w1.get(k,0)*(1-t)+w2.get(k,0)*t for k in set(w1)|set(w2)}
def skin(p,u,t,c,d,a,b):
 x,y,h=p
 return p+unit(d)*(.65*sin(x*.15+y*.054+h*.052)+.5*sin(x*.11-y*.13+h*.24)+.18*sin(x*.4+y*.7))
bone('Root',(0,660,675),(0,660,618))
bone('Hips',(0,664,366),(0,664,296),'Root')
bone('Spine',(0,664,296),(0,658,222),'Hips')
bone('Chest',(0,658,222),(0,639,151),'Spine')
bone('Neck',(0,639,151),(0,583,101),'Chest')
bone('Head',(0,583,101),(0,475,94),'Neck')
bone('Jaw',(0,558,99),(0,479,111),'Head')
def trunk(p):
 x,y,h=p
 q= h+.36*(y-630)
 a=weights(h,'Chest',(182,250,'Spine'),(258,335,'Hips'))
 b=weights(q,'Head',(68,111,'Neck'),(112,169,'Chest'))
 if h<180:return b
 return a
def body(p,u,t,c,d,a,b):
 p=skin(p,u,t,c,d,a,b)
 x,y,h=p;x=abs(x)
 front=sm(.1,.78,cos(u))
 f=0
 # clavicles and descending neck tendons
 f+=5*ga((x-18-.60*(169-h))/9)*ga((h-148)/42)
 f+=3*ga((x-7-.38*(160-h))/6)*ga((h-142)/32)
 f+=4*ga((h-176+.4*x)/7)*ga((x-45)/30)
 # paired pectoral mass, sharp inferior edge and midline
 f+=20*ga(((x-41)/43)**2+((h-212+.17*(x-38))/33)**2)
 f-=9*ga((h-244+.18*x)/5)*ga((x-42)/46)
 f-=8*ga(x/5)*ga((h-220)/92)
 for i in range(4):
  f+=6.2*ga((x-16)/17)*ga((h-(249+22*i)+.44*x)/12)
  f-=2.8*ga((h-(261+22*i)+.40*x)/4.3)*ga((x-16)/17)
  f+=4.7*ga((x-42)/19)*ga((h-260-i*23+.64*(x-34))/9)
 f+=4*ga((h-358+.92*x)/8)*ga((x-37)/24)
 f+=2.4*cos(.38*(h-.65*x))*ga((h-377)/32)
 p-=Y*front*(f + 8*ga((h-214)/26)-10*ga((h-164)/40))
 back=sm(-.15,-.8,cos(u))
 p+=b*back*(7*ga((x-32)/29)*ga((h-202)/55)+5*ga((x-24)/14)*ga((h-282)/67)-4*ga(x/9))
 return p
bodyrows=[
(0,552,104,26,13,77),(0,560,106,39,23,75),(0,566,106,48,30,72),
(0,583,104,55,42,62),(0,600,105,63,55,49),(0,608,111,68,63,42),
(0,618,120,75,72,38),(0,631,134,83,82,35),(0,646,149,92,87,29),
(0,655,166,98,85,23),(0,660,182,98,83,15),(0,662,198,95,81,10),
(0,662,211,93,81,5),(0,662,221,90,80,1),(0,662,230,87,78,0),
(0,662,237,84,76,0),(0,663,243,82,74,0),(0,663,251,78,71,0),
(0,664,260,73,69,0),(0,665,268,68,66,0),(0,666,278,64,64,0),
(0,667,288,61,62,0),(0,668,298,62,61,0),(0,668,308,66,64,0),
(0,668,317,75,69,0),(0,668,324,80,72,0),(0,667,330,77,72,0),
(0,667,340,78,72,0),(0,665,352,78,71,0),(0,665,366,74,70,0),
(0,665,377,67,66,0),(0,665,392,53,57,0),(0,663,405,36,46,0),(0,662,416,22,31,0),
(0,661,424,12,17,0),(0,661,426,4,8,0)]
loft('Mantle','body',bodyrows,trunk,48,body,se=.93)
# tail, long flexible taper
tailrows=[(0,670,350,47,47,53),(0,694,356,60,57,53),(0,709,367,59,60,52),
(0,727,385,54,60,50),(0,742,404,49,56,48),(0,760,425,47,55,48),
(0,778,444,43,52,51),(0,800,465,39,48,53),(0,821,483,35,44,58),(0,847,501,32,41,60),
(0,873,516,28,36,66),(0,897,527,24,32,71),(1,920,535,21,28,76),(2,944,543,17,23,74),
(3,966,552,13,16,68),(4,984,559,10,12,65),(5,1000,569,7.7,8,52),(5,1010,579,4.9,5.5,37),
(5,1016,590,2.9,3,22),(5,1018,597,.8,1,13)]
ty=[(r[1],r[2]) for r in tailrows]
tailjoints=[0,3,6,9,12,15,19]
for i,(a,b) in enumerate(zip(tailjoints,tailjoints[1:])):
 bone('Tail.%02d'%(i+1),tailrows[a][:3],tailrows[b][:3],'Tail.%02d'%i if i else 'Hips')
def tailwt(p):
 x,y,h=p
 q=y+.4*(h-350)
 return weights(q,'Hips',(681,711,'Tail.01'),(716,768,'Tail.02'),(771,858,'Tail.03'),(865,934,'Tail.04'),(938,1040,'Tail.05'),(1041,1092,'Tail.06'))
def tail(p,u,t,c,d,a,b):
 return p+unit(d)*min(1,norm(d)/10)*(1.5*cos(6*u+t*2)+.9*cos(t*100+3*cos(u))+.65*sin(5*u-30*t))
loft('Sweep','tail',tailrows,tailwt,22,tail,k=1.4)
# limbs
def limbs(s):
 S=side(s)
 def pt(x,y,h):return (x*s,y,h)
 def rows(r):return [(s*x,*p) for x,*p in r]
 shoulder,upper,fore,palm=['Clavicle'+S,'UpperArm'+S,'Forearm'+S,'Palm'+S]
 bone(shoulder,pt(26,642,158),pt(101,656,183),'Chest')
 bone(upper,pt(101,656,183),pt(143,673,293),shoulder)
 bone(fore,pt(143,673,293),pt(194,595,421),upper)
 bone(palm,pt(194,595,421),pt(193,575,480),fore)
 def armwt(p):
  x,y,h=p
  q=h+.25*(abs(x)-145)-.15*(y-660)
  z=weights(q,shoulder,(114,178,upper),(264,321,fore),(402,471,palm))
  return z
 def arm(p,u,t,c,d,a,b):
  p=skin(p,u,t,c,d,a,b)
  x,y,h=p; x=abs(x)
  f=7*ga((h-246)/38)*ga((x-118)/26)*sm(656,629,y)
  f+=4*ga((h-352)/38)*ga((x-148)/23)*sm(657,610,y)
  return p+unit(d)*(f+2.2*sin(4*u+s*t*5)*ga((h-342)/59)+2.3*cos(3*u)*ga((h-225)/44))
 r=[(91,656,126,12,16),(98,657,133,30,31),(102,657,147,41,46),(108,658,170,48,54),
 (113,658,193,46,53),(117,657,211,43,51),(120,657,229,40,47),(124,658,246,38,44),
 (129,662,261,35,39),(135,667,273,31,33),(139,672,283,29,30),(143,673,293,28,30),
 (146,671,302,29,31),(149,665,312,34,35),(154,657,328,37,39),(159,650,344,36,39),
 (166,640,361,33,37),(173,629,377,28,32),(180,616,390,25,28),(185,606,403,23,26),
 (192,598,415,24,25),(196,592,428,25,25),(197,589,437,23,23),(196,587,448,18,18)]
 loft('Brachium'+S,'arm',rows(r),armwt,18,arm,k=1.2)
 # palms and opposing thumb with 3 articulated long fingers
 def palmfn(p,u,t,c,d,a,b):
  x,y,h=p
  return p+unit(d)*((1.8*cos(u*5+t*3)+1.1*sin(h*.22+u*4))*sin(pi*t))
 r=[(196,601,409,16,15,0),(197,596,417,21,20,-15),(197,591,427,25,23,-16),
 (195,586,437,29,25,-17),(194,583,447,31,25,-18),(194,581,456,31,24,-18),
 (195,578,466,30,21,-18),(196,575,476,30,18,-18),(197,573,484,26,13,-18),(198,572,489,14,8,-18)]
 loft('Thenar'+S,'palm',rows(r),armwt,18,palmfn,se=.88)
 fingers=[
 ('Spur',[(177,578,439,18),(168,570,445,16),(151,553,457,12.2),(141,540,468,9),(137,536,479,6),(137,535,487,1)]),
 ('First',[(177,580,472,14),(174,575,482,13.8),(163,562,500,12.6),(156,553,516,10.4),(149,550,525,6),(148,546,531,1)]),
 ('Middle',[(195,573,476,15),(195,567,490,14.8),(197,552,511,13.3),(192,545,533,11.3),(186,545,545,7.3),(181,546,551,1)]),
 ('Outer',[(214,580,471,13.1),(219,575,484,12.1),(225,563,503,11.2),(225,561,524,9.6),(221,564,537,6),(218,566,542,1)])]
 for name,nodes in fingers:
  r=rows(nodes)
  p0,p1,p2,p3,p4,p5=[np.array(i[:3],float) for i in r]
  a=bone(name+'.01'+S,p0,p2,palm)
  b=bone(name+'.02'+S,p2,p3,a)
  c=bone(name+'.03'+S,p3,p5,b)
  def fingerwt(p):
   return weights(np.dot(p-p0,unit(p3-p0)),palm,(-5,14,a),(norm(p2-p0)-8,norm(p2-p0)+8,b),(norm(p3-p0)-7,norm(p3-p0)+4,c))
  digit=[]
  for i,scale in [(0,1),(.52,1),(1,.96),(1.55,.83),(1.85,.95),(2,1.04),(2.18,.97),(2.46,.85),(2.72,.99),(2.94,1.04),(3.08,.87),(3.22,.52)]:
   q=int(i);v=lerp(np.array(r[q]),np.array(r[q+1]),i-q)
   digit.append((*v[:3],v[3]*scale))
  ax=unit(np.cross(unit(p3-p0),Y))
  loft(name+S,'finger',digit,fingerwt,9,axis=ax,se=.87)
  claw=[]
  for j,scale in [(2.95,.47),(3.07,.72),(3.35,.67),(3.8,.46),(4.5,.25),(5,.065)]:
   q=min(4,int(j));p=lerp(np.array(r[q]),np.array(r[q+1]),j-q)[:3]
   p[1]-=sin((j-3)*pi*.5)*2.2
   if name!='Spur':p[0]-=4.2*s*max(0,j-3.6)
   claw.append((*p,scale*r[3][3]))
  loft('Talon.'+name+S,'claw',claw,c,8,axis=ax)
 hip,knee,hock,foot,toes=['Thigh'+S,'Shin'+S,'Hock'+S,'Foot'+S,'Toes'+S]
 bone(hip,pt(66,661,362),pt(94,610,472),'Hips')
 bone(knee,pt(94,610,472),pt(83,718,540),hip)
 bone(hock,pt(83,718,540),pt(99,687,646),knee)
 bone(foot,pt(99,687,646),pt(111,646,654),hock)
 bone(toes,pt(111,646,654),pt(128,584,658),foot)
 def legwt(p):
  x,y,h=p
  q=h+.08*(y-620)
  if h<425:return weights(h+.88*(s*x-68),'Hips',(302,388,hip))
  if h<496 and y<666:return weights(h-.02*(y-620),hip,(446,496,knee))
  if h<615:return weights(h+.25*(y-709),knee,(510,570,hock))
  return weights(h,hock,(618,655,foot))
 def leg(p,u,t,c,d,a,b):
  p=skin(p,u,t,c,d,a,b)
  x,y,h=p;x=abs(x)
  f=5.3*ga((h-407)/40)*cos(u*3+s*t*4)+2.8*ga((h-488)/32)*cos(u*4+s*t*6)
  f+=4*ga((h-581)/42)*cos(u*3+.4)
  return p+unit(d)*f
 r=[(60,666,311,12,13,0),(62,663,321,26,32,-6),(63,659,338,37,47,-14),
 (65,653,359,43,58,-17),(67,646,381,44,60,-22),(70,638,400,43,57,-27),
 (76,627,418,40,52,-29),(84,617,435,36,45,-23),(89,612,451,32,37,-14),
 (92,610,463,30,33,11),(94,610,472,29,32,28),(93,619,481,29,31,43),
 (91,629,488,30,32,52),(89,644,494,33,35,56),(87,661,500,35,36,58),
 (86,678,509,33,35,57),(85,695,520,29,31,55),(84,710,531,26,30,43),
 (84,718,541,25,29,20),(85,718,550,24,28,0),(86,715,560,23,26,-13),
 (88,709,572,21,24,-18),(91,705,587,21,23,-15),(94,700,603,20,22,-15),
 (97,695,618,22,23,-14),(99,691,635,24,26,-10),(99,689,646,26,27,0),
 (99,688,657,25,25,0),(99,688,668,21,21,0),(99,688,672,14,14,0)]
 loft('Haunch'+S,'leg',rows(r),legwt,20,leg,k=1.25)
 def solewt(p):
  x,y,h=p
  if y>669:return weights(h,hock,(619,656,foot))
  return weights(671-y,foot,(8,43,toes))
 r=[(98,692,612,15,17,0),(99,687,623,22,25,0),(101,679,633,26,33,0),
 (104,671,642,31,44,0),(107,663,650,36,54,0),(109,661,660,37,57,0),
 (109,661,669,37,56,0),(109,661,674,31,53,0),(109,661,675,17,27,0)]
 loft('Pad'+S,'foot',rows(r),solewt,18,skin,se=.78)
 for j,dx in enumerate((-1,0,1)):
  x=124+38*dx
  y=586+16*abs(dx)-dx*4
  r=[(106+dx*18,671,650,18,16,-90),(111+dx*24,648,652,19,20,-90),
     (117+dx*30,631,654,17,17,-90),(121+dx*34,y+20,655,16,17,-90),
     (x,y+11,655,17,18.5,-90),(x,y+4,655,16,17,-90),(x+2,y-2,655,12,12,-90),
     (x+2,y-4,655,7,8,-90)]
  def flatten(p,*args):
   p[2]=min(p[2],674.8)
   return p
  loft('Toe.%d'%j+S,'toe',rows(r),solewt,11,flatten,se=.8)
  r=[(x,y+4,657,8,8),(x+1,y-1,657,11,11),(x+3+dx*3,y-8,658,10,10),
     (x+5+dx*6,y-15,662,7,8),(x+7+dx*7,y-21,668,4,4),(x+8+dx*7,y-24,672,1,1)]
  loft('Hook.%d'%j+S,'claw',rows(r),toes,9)
for s in [1,-1]:limbs(s)
for f in ('face','carapace','reed','detail'):
 if os.path.exists(f+'.py'):exec(open(f+'.py').read())
def summary():
 counts=Counter()
 for g in shapes:
  a,b=g['p'].shape[:2]
  counts[g['mat']]+=2*(a-1)*b+2*(b-2)
 print(len(shapes),len(bones),sum(counts.values()),counts)
summary()
with open('work/sculpt.pkl','wb') as fp:pickle.dump((bones,shapes),fp)
