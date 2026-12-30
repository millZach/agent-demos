def leg(s):
 global group
 group='Twill'
 suf=side(s)
 hip=a(s*40,-8,365);knee=a(s*61,-11,560);ankle=a(s*76,3,727)
 shoeangle=.153
 def shoe(x,y,d):
  return [s*(76+x*cos(shoeangle)-y*sin(shoeangle)),x*sin(shoeangle)+y*cos(shoeangle),d]
 thigh=bone('Thigh'+suf,hip,knee,'Pelvis')
 shin=bone('Shin'+suf,knee,ankle,thigh)
 foot=bone('Foot'+suf,ankle,shoe(0,-46,767),shin)
 toe=bone('Toe'+suf,shoe(0,-46,767),shoe(0,-84,767),foot)
 def legweight(x,y,d):
  return chain(d,[(320,'Pelvis'),(365,bw('Pelvis',thigh,.47)),(404,thigh),(524,thigh),(544,bw(thigh,shin,.23)),(559,bw(thigh,shin,.51)),(578,bw(thigh,shin,.83)),(596,shin)])
 def bootweight(x,y,d):
  sy=-(s*x-76)*sin(shoeangle)+y*cos(shoeangle)
  t=ss(-37,-58,sy)
  return weights((shin,(1-t)*ss(736,706,d)),(foot,(1-t)*ss(706,736,d)),(toe,t))
 pants=[(309,32,-11,30,37),(356,36,-9,38,47),(391,41,-8,40,47),(429,44,-7,40,45),(467,48,-7,38,42),(500,51,-8,36,43),(520,54,-7,35,43),(533,56,-7,35,43),(546,58,-6,34,43),(557,60,-6,32.7,42),(566,61,-5,31.8,41),(577,63,-2,31,40),(584,64,2,32,39),(591,65,5,31,38),(598,66,7,31,36.7),(607,67,9,32,36.5),(620,68,9,33,35),(635,69,9,33,34),(646,71,9,31,33.8),(652,72,8,31.6,33),(658,73,8,28.7,32),(664,73,7,27.2,32),(670,74,6,27.9,33.3),(677,74,4,26,30),(682,75,4,26.3,30),(687,75,4,25.5,29),(692,75,4,23.8,26),(697,75,4,18.4,20),(701,76,4,18,20)]
 def wrinkles(X,Y,D,t,d):
  m=ss(416,541,d)
  hx=2.6*np.sin(.157*D+np.sin(t*3+s)*1.95+t)+1.12*np.cos(D*.28+np.cos(3*t+.43*s)*2-t)+1.69*np.cos(7*t+.057*D)
  dr=(hx*.62-.65*np.sin(4*t+.2*d))*m
  u=D+np.sin(t*2+.4*s)*6+np.sin(t*4+s)*2
  for x,q in [(579,1),(604,-1),(651,1),(671,-1),(682,1),(690,-1)]:
   fold=D-x+q*7.4*np.cos(2*t+x*.015)-2.6*np.sin(t*3)
   dr+=2.39*ga(fold,0,5.1)-1.53*ga(fold,5.9,3.7)
  dr-=1.7*ga(abs(t),pi*.5,.11)
  return (X+np.sin(t)*dr)*s,Y-np.cos(t)*dr,mix(D,u,.65*m)
 def denim(x,y,d,u,v,i,j):
  C=np.interp(d,*vec([(r[0],r[1]) for r in pants]).T)
  W=np.interp(d,*vec([(r[0],r[3]) for r in pants]).T)
  z=np.where(d<539,535+(539-d)*.47,d)
  Z=np.clip(z,539,691)
  CX=np.interp(Z,*vec([(r[0],r[1]) for r in pants]).T)
  rel=(s*x-C)/W
  F=photo(254+s*(CX+np.clip(rel,-.85,.85)*W*.88),Z)
  K=photo(941-s*(CX+np.clip(rel,-.81,.8)*W*.88),Z)
  side=photo(606+np.clip(y,-21,29),Z)
  c=lay(F,K,ss(-12,12,y))
  c=lay(c,side,ss(.6,.95,abs(rel)))
  c=lay(c,vec([59,51,46]),ss(83,130,c[:,:,1]))
  c=bindings(c,(np.minimum(abs(i-.25),abs(i-.75)))*215,d,1,.88)
  return cloth(tone(c,.929-.25*ss(567,493,d)),u,1.1)
 G=loft(pants,19,legweight,fn=wrinkles,paint=denim,size=(322,434),flip=s<0)
 group='Lace boots'
 def bootpaint(x,y,d,u,v,i,j):
  X=(x*s-76)*cos(shoeangle)+y*sin(shoeangle)
  Y=-(x*s-76)*sin(shoeangle)+y*cos(shoeangle)
  # Leather panel, scuffed toe cap and heel counter, with a stitched backstay
  c=photo(607+13*np.sin(.051*Y+1.2)+2*np.sin(.23*d),np.clip(d,702,765))
  c=lay(c,vec([93,66,46]),.26)
  c=add(c,noise(u,7.6)*4.8+noise(u,18)*4.3+noise(u,2.7)*2.3)
  c=bindings(c,Y-8+np.sin(d*.13),d,1.05)
  c=bindings(c,d-742+np.minimum(Y-18,0)*.71,Y,1.17,ss(-19,4,Y))
  c=bindings(c,abs(X)-5,d,1.31,ss(16,26,Y))
  c=bindings(c,Y+65-X*.11,d,.96)
  c=bindings(c,d-701,Y,.86)
  c=add(c,ga(Y,-78,15)*12-13*ga(Y,-64,1.21))
  c=add(c,-13*ss(8,15,abs(X))*ga(d,704+(-Y-12)*.91,7.5)*ss(1,-22,Y))
  c=add(c,6*np.sin(Y*.91+X*.7)*ga(Y,-53,12))
  toe=photo(254+s*(89+np.clip(X,-19,19)),np.clip(d,757,767))
  c=lay(c,toe,ss(-70,-84,Y)*ss(762,766,d)*.46)
  c=lay(c,vec([86,61,45]),ss(123,162,c[:,:,1]))
  c=add(c,noise(u,1)*2.8)
  c=add(c,ga(d,759,3)*ga(Y,-73,28)*8)
  c=add(c,ga(Y,-72,25)*noise(u,3)*4.4)
  return cloth(tone(c,.903),u,1.29)
 def footwear(rows,n,tex,cap=True,texture=None,sole=False):
  # lasting board wider at the ball, fitted waist and flared heel
  t=np.arange(n)*2*pi/n-pi
  out=[]
  for d,front,back,r in rows:
   q=(1-spow(np.cos(t),.8))*.5
   y=front+(back-front)*q
   x=r*spow(np.sin(t),.77)
   fac=ss(-43,-78,front)
   x*=1+fac*(.131*ga(y,-58,24)-.16*ga(y,-14,16)-.051*ga(y,14,17))
   x-=.06*fac*np.maximum(0,-y-50)
   z=d-fac*(ss(-57,-89,y)*5.3+.81*ga(y,-6,11))
   if not sole:z-=1.11*np.cos(y*.08)*np.sin(t*3)*ss(763,718,d)
   out.append([shoe(*p) for p in zip(x,y,z)])
  G=vec(out)
  if texture:grid(G,bootweight,None,cap=cap,flip=s<0,paint=texture,size=(386,154),mat='hide')
  else:grid(G,bootweight,tex,cap=cap,flip=s<0)
  return G
 upper=footwear([(693,-22,31,19),(698,-24,32,20),(708,-24,31,19.3),(717,-24,29,18.6),(723,-26,29,18.4),(729,-30,31,18),(735,-36,31,18.9),(741,-43,32,20.2),(747,-52,33,21.9),(751,-59,33,22.5),(755,-70,33,23.1),(760,-82,33,24.2),(766,-86,33,24.5),(771,-86,33,24.7),(774,-85,33,24.8)],20,None,True,bootpaint)
 footwear([(772,-87.5,34,25.4),(773,-88.7,34.8,26.7),(776.4,-89,35.2,27.2),(778.2,-88.6,35,26.4)],22,'welt')
 footwear([(776,-88.7,35,26.6),(777.1,-89,35,27.1),(780,-89,35,26.9),(781,-86,34.4,26.8)],22,'sole')
 footwear([(779,-8,34,21.7),(781,-8,34.5,21.85),(784,-7.9,34,21.6)],14,'sole')
 footwear([(779,-86,-12,24.3),(781,-85,-13,24.3),(784,-83,-13,24)],18,'sole')
 # shallow traction blocks
 for k in range(5):
  y=-72+k*11
  rx=17.67+3.1*sin(k*pi/4)
  G=vec([[shoe(x-1,y+dy,z-ss(-57,-89,y)*5.3) for x,dy in [(-rx,3.7),(-rx,-3.7),(rx,-3.7),(rx,3.7)]] for z in [779.3,783.8]])
  grid(G,bootweight,'sole',cap='base',flip=s<0)
 # cuff, raised seams, tongue and rows of crossed rawhide
 footwear([(693.6,-23.4,32.1,19.8),(694,-24.4,33.1,20.6),(700,-25,33.1,20.6),(701.3,-23,32.4,19.2)],16,'boot',False)
 lace=[(-24,700,10.3),(-24,708,10.6),(-24,716,10.9),(-27,724,10.8),(-32.2,731,11.2),(-38.6,737,11.9),(-46,743,12.4),(-55.7,749,12.4)]
 tongue=vec([[shoe(x*w,y+x*x*4.23-.68+ss(1,1.3,abs(x))*3.7,d-.51+1.81*x*x) for x in [-1.3,-1,0,1,1.3]] for y,d,w in [(-21.3,693.8,11.5),(-24.1,695.8,12),*lace,(-60,752,11)]])
 grid(tongue,bootweight,'boot',False,flip=s<0)
 for k in [-1,1]:
  line(tongue[:,1 if k<0 else 3],1.15,bootweight,'welt',4,cap=False)
  for i,(y,d,w) in enumerate(lace):
   x=k*w
   v=a(0,-1,-ss(713,745,d)*1.4)
   p=vec(shoe(x,y+2.3,d))
   line([p+v*.08,p+v*1.22],[1.91,1.84],bootweight,'antique',6,cap='base')
   if i:
    y0,d0,w0=lace[i-1]
    line([p+v*.67,shoe(x*.49,y-1.7,d-2.2),shoe(0,(y+y0)*.5-2.8,(d+d0)/2-1.7),shoe(-k*w0,y0+1.3,d0-.46)],.89,bootweight,'cord',4,cap=False)
  line([shoe(x*k,y,d) for x,y,d in [(1,-27,704),(6,-29,700),(15,-26,699),(17,-27,703),(13,-29,706),(3,-30,703),(1,-28,704),(7,-31,711),(13,-32,719)]],.82,bootweight,'cord',4,12,cap=False)
 line([shoe(-2,-28,703),shoe(2,-28,703)],2.5,bootweight,'cord',6)
for s in [1,-1]:leg(s)

