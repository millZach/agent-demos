group='Portrait'
head='Head'
F=.263
def row(v):return 64+F*(v-198)
def closeup(d):return 198+(d-64)/F
# Meridian stations on the portrait. Width, central plane, hinge, occiput.
landmarks=[
(-2,16,-6,2,18),(14,50,-20,2,29),(42,83,-31,2,37),(74,98,-36,0,41),(105,103,-38,-1,43),(134,104,-40,-2,44),(161,103,-41,-4,43),(174,102,-41,-6,42),(187,101,-39,-6,41),(200,101,-38,-6,40),(218,101,-38,-6,38),(233,100,-38,-6,35),(251,98,-39,-6,32),(266,95,-40,-6,28),(285,92,-40.3,-7,24),(302,89,-40,-9,21),(318,84,-39,-11,15),(329,80,-38.6,-13,8),(340,72,-39,-16,0),(349,59,-39,-19,-7),(357,43,-38,-23,-13),(362,29,-36,-25,-17),(366,14,-32,-26,-21),(367,6,-29,-26,-24)]
profile=PchipInterpolator(vec(landmarks)[:,0],vec(landmarks)[:,1:],extrapolate=True)
def facial(X,v):
 A=np.abs(X);w,f,y,z=np.moveaxis(profile(v),-1,0)
 u=np.clip(A/w,0,1);Y=f+(y-f)*(1-np.sqrt(1-u**2))**1.43
 def bump(x,d,rx,rd):return ga(A,x,rx)*ga(v,d,rd)
 # orbital, zygomatic and buccal fat pads; jaw and mental crease
 Y+=2.55*bump(46,194,30,20)+1.25*bump(88,183,18,34)-2.3*bump(47,172,28,11)
 Y-=2.6*bump(65,229,27,23)+1.7*bump(36,236,24,17)
 Y+=1.35*bump(79,270,12,23)+1.6*bump(44,290,11,11)
 Y-=2.35*bump(21,267,25,21)+2.6*bump(0,288,38,27)+3.7*bump(0,338,37,22)
 Y+=.48*bump(0,316,24,8)
 # dorsum, alae, tip, columella
 h=interp(v,[(135,0),(161,1.4),(179,3),(191,4),(199,5.3),(208,6.7),(217,8.6),(226,10.4),(234,12.15),(241,12.9),(246,13.05),(250,13.02),(254,11.6),(257,10),(260,7.2),(264,3.4),(268,1.9),(277,1.05),(295,0)])
 Y-=h*np.exp(-(A/interp(v,[(155,17),(191,13),(221,13.8),(238,17.8),(247,18.5),(254,16.5),(260,9),(274,8)]))**2)
 Y-=4.12*bump(21.7,251,9.5,10.9)+1.1*bump(24,242,8,12)
 Y+=1.96*bump(17.8,257,5,2.5)+.65*bump(28,256,5,6)
 # vermillion and philtrum, smile furrows
 fac=ga(A,0,36)**1.4
 Y-=.85*bump(7,273,4,10)
 Y+=.5*bump(0,274,4,8)+.9*ga(A,32+.62*(v-261),3.6)*ga(v,274,20)
 lipline=294-3*(A/43)**2
 Y-=fac*(3.64*ga(v,lipline-6+1.7*ga(A,11,5),8.4)+3.62*ga(v,lipline+7,8.2)-1.25*ga(v,lipline,2.5))
 # cornea and lids
 q=(A-46.5)/24
 curve=199-q*1.8
 top=curve-9.25*(1-q*q);bottom=curve+7.6*(1-q*q)
 Y-=4.15*ga(A,46,19)*ga(v,curve,13.5)+1.1*ga(A,45,22)*ga(v,205,13)
 Y+=ss(1.1,.75,abs(q))*(.86*ga(v,top-4,1.7)-1.0*ga(v,top,2.1)-.58*ga(v,bottom+1,2.9)+.47*ga(v,bottom+6,3.5))
 return Y
V=vec([-2,14,42,68,88,107,125,141,154,164,171,178,183,187,190,193,196,199,203,206,210,214,220,226,233,239,244,249,253,256,259,262,265,270,276,281,285,289,292,294,296,299,303,307,312,318,326,336,345,352,357,362,366,367])
U=vec([0,4,8,12,16,20,24,28,32,37,42,47,52,57,62,67,72,78,83,88,92,95,97,98.8,99.75,100])/100
U=np.r_[-U[:0:-1],U][None,:];v=V[:,None];w,f,y,z=np.moveaxis(profile(v),-1,0)
xf=U*w;yf=facial(xf,v)
th=np.linspace(0,pi,10)[1:-1][None,:]
X=np.concatenate([xf,np.cos(th)*w],1)
Y=np.concatenate([yf,y+(z-y)*np.sin(th)],1)
G=np.stack([X*F,Y,np.broadcast_to(row(v),X.shape)],-1)
G[:4,:,:2]*=vec([.5,.63,.82,.94])[:,None,None]
G[:4,:,2]+=vec([9,7,3,0])[:,None]
def facecolour(x,y,d,u,v,i,j):
 C=closeup(d);X=x/F;A=abs(X)
 # Portrait camera and the temples behind her cheek
 samplex=1548+X
 skincol=photo(samplex,np.clip(C,54,363))
 temple=photo(1548+np.sign(X)*(75+10*np.cos(d*.12)),np.clip(C,162,313))
 temple=lay(temple,photo(np.clip(606+y,580,605),np.clip(d,66,91)),.59)
 more=photo(1492+10*np.sin(.12*y)+.24*y,267+36*np.sin(.095*d)+np.cos(y*.23)*5)
 temple=lay(temple,more,.48*ss(95,80,d))
 temple=add(temple,1.65*grain(u))
 earblend=ss(-25,-5,y)
 hair=ss(4,12,y)*ss(98,64,d)
 skincol=lay(skincol,temple,earblend)
 skincol=lay(skincol,vec([169,115,83]),ss(90,100,d)*ss(-32,-14,y)*.53)
 skincol=lay(skincol,vec([51,34,25]),hair)
 skincol=lay(skincol,vec([147,90,61]),ss(354,367,C)*.7)
 # De-light highlights, preserve pores and freckles
 c=skincol+.91*(skincol-cv2.GaussianBlur(skincol,(0,0),(1.25,1.25,0)))
 # Local colour for warm, dark irises and freckling
 eye=ga(A,46.4,22)*ga(C,198,9.2)
 ir=ss(10.6,7.84,np.hypot(A-46.1,C-198.85))
 c=add(c,-7.8*ga(C,148,78)*ga(A,0,69))
 c=tone(c,.967+.02*ss(60,98,A)-.113*eye)
 c=lay(c,c*vec([.91,.73,.6]),ir)
 c=lay(c,vec([33,21,16]),ss(4.6,3.45,np.hypot(A-46,C-199))*.93)
 gleam=ga(abs(X+2)-46.5,0,1.64)*ga(C,195,1.52)
 c=lay(c,vec([232,210,183]),.69*gleam)
 c=add(c,-12*ga(A,47,26)*ga(C,170,8.2))
 return add(c,noise(u,1)*1.27)
grid(G,head,paint=facecolour,size=(770,591),cap=True,mat='skin',detail=.29)
# tinted lid margins, wet corneal surface, fine separated lashes
for s in [-1,1]:
 def pos(A,v,p=0):
  return [s*A*F,float(facial(s*A,v))-p,row(v)]
 for upper in (True,False):
  points=[]
  for q in np.linspace(-1,1.09 if upper else .97,13):
   h=199-q*1.8+(-9.3 if upper else 7.6)*(1-q*q)
   points.append(pos(46.5+24*q,h,.17 if upper else .07))
  line(points,[.03,.07,.12,.16,.16,.19,.19,.21,.21,.2,.18,.13,.02] if upper else [.025]+[.08]*11+[.025],head,'lash' if upper else 'tan',4)
  if upper:
   for k,q in enumerate(np.linspace(-.4,1,8)):
    h=199-q*1.8-9.3*(1-q*q)
    pt=vec(pos(46.5+24*q,h,.2))
    line([pt,pt+a(s*.28,-.54,-.035),pt+a(s*(.41+.04*k),-.92,-.53)], [.072,.056,.009],head,'lash',3,cap=False)
 # contour of nostril
 p=[pos(A,v,.13) for A,v in [(11,258),(15,256),(18,255.5),(21,256),(23,257)]]
 line(p,[.02,.18,.26,.15,.025],head,'shadow',5)
 # detached light hair arcs on brow
 for k in range(3):
  p=[pos(A,v+k*.83,.1) for A,v in [(16+k*2,180),(25,171+k),(46,166),(60,166),(71,171),(81-k,178)]]
  line(p,[.025,.081,.11,.089,.05,.01],head,'strand',3,cap=False)
 # sculpted ear with helix, antihelix, conchal arch and lobule
 def ep(u,v,z=0):return [s*(28.9+u*.37+z),2.7+u+.17*(v-70),v]
 def epiderm(x,y,d,u,v,i,j):
  return add(photo(np.clip(610+(y-2.7)*.83,603,618),np.clip(d,60.2,81.4)),2*grain(u))
 ball(ep(.35,70),[4,6.95,11.64],head,None,12,9,axisrot([0,0,1],-s*.36)@axisrot([1,0,0],-.21),paint=epiderm,size=(104,112),mat='skin',detail=.28)
 ear=[ep(u,v,z) for u,v,z in [(-4,64,1.4),(-3,61.1,2.1),(1,59.7,1.6),(4,60.8,1.35),(6,64,1.25),(6,68,1.6),(4,74,1.75),(1.5,78,1.62),(-.5,80,.98),(-2.4,79,1.5)]]
 line(ear,[.45,1,1.04,1.09,1.1,.97,.8,.71,1.2,.48],head,'skin',5,13)
 line([ep(u,v,z) for u,v,z in [(-2,64,2.8),(1.1,64.4,3),(2.52,67,3.08),(.9,70,3.7),(-1.0,74,3.9),(-1.4,76.1,3.1)]],[.45,.63,.57,.65,.6,.22],head,'skin',5,8)
 ball(ep(-3.16,71,4),[.81,1.66,2.18],head,'tan',7,5)
# neck blended into jaw
def necktex(x,y,d,u,v,i,j):
 C=closeup(d)
 col=photo(np.clip(1548+x/F,1477,1621),np.clip(382+17*np.sin((d-110)*.104),362,400))
 col=lay(col,photo(np.clip(600+y*.51,593,614),np.clip(d,100,108)),ss(-9,8,y)*.88)
 return add(tone(col,.94-.15*ga(d,106,5)*ss(-.2,-18,y)),grain(u)*2.39)
loft([(81,0,1,19,19),(89,0,2,21,24),(97,0,2,21.6,24),(104,0,3,21.2,24.6),(111,0,5,21.6,24),(118,0,5,22.3,24.2),(126,0,5,24.7,23.1),(134,0,5,28,22.9),(146,0,5,34,25)],26,trunk,paint=necktex,size=(328,140),mat='skin',detail=.4)


group='Waves and plait'
def haircap(t,l):
 k=abs(t)*180/pi
 end=interp(k,[(0,32.5),(17,31.6),(35,35),(47,38),(59,49),(72,55),(82,63),(90,61),(98,68),(117,89),(133,93),(180,99)])
 p=np.arccos((56-end)/43.7)*l
 dr=(.92*np.cos(t*11+p*4.5)+.71*np.cos(24*t+np.sin(p*9))+.68*np.cos(t*7-p*11))*np.sin(p)
 x=(33.4+dr)*np.sin(t)*np.sin(p)
 y=6.1-(45.93+dr)*np.cos(t)*np.sin(p)
 d=56-43.7*np.cos(p)+dr*.81
 return np.stack([x,y,d],-1)
def captex(x,y,d,u,v,i,j):
 t=(i-.5)*2*pi
 X=1548+x/F
 front=photo(np.clip(X,1426,1670),np.clip(closeup(d),43,193))
 side=photo(np.clip(606+y,575,649),np.clip(d,22,93))
 back=photo(np.clip(944-x,913,972),np.clip(d,24,90))
 c=lay(lay(front,side,ss(.56,1.26,abs(t))),back,ss(1.85,2.65,abs(t)))
 c=lay(c,vec([46,32,27]),ss(59,96,c[:,:,0]))
 q=t*1.6+6.4*j+np.sin(7*t+11*j)*.32+.47*np.sin(3*t-4*j)
 return add(tone(c,.617),2.65*grain(u)+np.cos(66*q)*5+np.sin(121*q)*4+np.cos(10*q)*8)
cap=haircap(np.arange(38)[None,:]*pi/19-pi,np.linspace(.003,1,14)[:,None])
grid(cap,head,None,paint=captex,size=(455,208),cap='top',mat='hair',detail=.78)
# Combed locks, laid around the crown and drawn towards the nape
locks=[
 ([(1,-34,32),(6,-36,28),(15,-33,28),(23,-27,36),(31,-17,40),(34,-7,49),(32,7,55),(32,17,61),(24,30,71),(5,41,82)],[.7,3.6,4.5,5.4,5,5,4.1,4.8,4,1.2]),
 ([(0,-29,29),(5,-32,24),(13,-25,21),(21,-21,26),(25,-13,33),(32,0,35),(32,11,42),(30,23,46),(26,30,58),(13,44,67),(4,45,79)],[.7,3.5,4.4,5.5,6.2,5.5,5.5,5,4.5,5.1,1]),
 ([(0,-24,24),(7,-19,18),(14,-8,17.5),(22,1,23),(24,16,24),(26,29,33),(21,35,44),(21,43,52),(12,49,67),(2,47,83)],[1,4.4,5,5.7,6.3,5.7,6,5.2,4.8,1]),
 ([(2,-13,20),(5,-4,15),(9,10,15.5),(7,23,17.5),(13,34,24),(10,43,33),(13,47,46),(6,52,60),(0,49,80)],[1,3.8,5.8,6.2,6.4,6.2,6,6.9,2]),
 ([(19,-26,40),(26,-25,42),(28,-20,50),(32,-13,54),(30,-4,57),(32,9,57),(30,19,69),(28,26,78),(17,33,84),(4,39,94)],[1.4,3,4,3.7,4.2,4,4.8,4.8,5,1.4]),
 ([(29,9,53),(30,14,64),(28,15,73),(26,21,82),(20,24,88),(12,31,91),(2,38,98)],[1.4,3,4.4,5.2,5.5,5.4,2.5]),
 ([(25,27,54),(27,32,63),(23,37,70),(16,42,78),(9,45,88),(-5,39,97)],[2,6.5,6.7,7,6.7,2])]
def flowpaint(x,y,d,u,v,i,j):
 # Each lock gets a distinct fibre pattern and a sample of the corresponding hair tone.
 q=abs(x)/38
 t=1548+x/F
 brow=photo(np.clip(t,1417,1681),np.clip(closeup(d),38,194))
 profile=photo(np.clip(606+y,572,649),np.clip(d,24,89))
 rear=photo(np.clip(944-x,917,973),np.clip(d,23,89))
 col=lay(lay(brow,profile,ss(-34,-13,y)),rear,ss(15,40,y))
 col=lay(col,vec([50,36,30]),ss(65,84,col[:,:,0]))
 # Strand noise with a lengthwise wave. Keep scattered bright fibres between dark masses.
 io=rand(0,2*pi)
 q0=1.1*np.sin(v*19+io+5*u)+.77*np.sin(v*9+io+9*u)
 w=u+.0088*np.sin(v*16+u*19+io)+.011*q0
 wave=np.interp((w%1)*109,np.arange(110),np.random.uniform(-12.5,14,110))
 fibre=9*np.sin(w*77+io)+6*np.cos(w*151)+4*np.sin(w*248+.17*q0)+wave
 light=np.cos(25*w+io+6*v)*5.11+np.sin(36*w+io)*5.4+np.sin(6*v+io)*3.54
 worn=ss(.83,.993,np.cos(141*w+io))*ss(.27,.83,np.sin(v*11+w*15+io))*22
 return add(lay(col,vec([46,31,24]),.68),fibre+light+worn+noise(u,1)*1.38-3.24)
def ribbon(path,radii,b,tex):
 p=vec(path);tang=unit(np.gradient(p,axis=0));up=unit(p-vec([0,4,52]));right=unit(cross(up,tang))
 w=right*vec(radii)[:,None]
 grid(np.stack([p-w,p+w],1),b,tex,False)
for s in [-1,1]:
 for k,(pts,rs) in enumerate(locks):
  P=vec(pts)*[s,1,1]
  P+=np.random.uniform(-1,1,P.shape)*[1.1,1.57,1.7]
  if k<3:
   P[:,2]+=np.cos(np.arange(len(P))*.83+s*.9)*1.43
   P[:4,0]-=1.06
   P[:4,1]-=1
  if k==4 and s>0:P[:,2]+=1.12
  strand=interp3(P,21 if k<4 else 13)
  r=np.interp(np.linspace(0,1,len(strand)),np.linspace(0,1,len(rs)),rs)
  strand[:,2]+=np.sin(np.arange(len(strand))*.94+k)*.66
  strand-=unit(strand-a(0,4,54))*1.43
  r*=1.17
  strand[1:-1]=.49*strand[1:-1]+.255*(strand[:-2]+strand[2:])
  if k in [1,2,4]:strand[:,0]+=s*1.1
  if k in [1,2,3,4]:
   strand[1:-1]=.37*strand[1:-1]+.315*(strand[:-2]+strand[2:])
  g=sweep(strand,r,head,None,6,ratio=.98,twist=np.linspace(0,.53,len(r)),cap=False,paint=flowpaint,size=(99,218),mat='hair',detail=1.18)
  # Draw a glint along a few ridges
  if k<6:
   N=unit(strand-a(0,4,55));T=unit(np.gradient(strand,axis=0));across=unit(cross(N,T))
   for m in range(4 if k==0 else 3):
    phase=rand(0,2*pi)
    wave=np.linspace(0,10,len(strand))
    phi=rand(-.84,.82)+np.sin(wave*1.42+phase)*.36
    haz=N*np.cos(phi[:,None])+across*np.sin(phi[:,None])
    flight=strand+haz*(r*(1.04+.136*np.sin(wave*.93+phase)))[:,None]+.54*np.sin(wave*1.77+phase)[:,None]*across
    w=(rand(.135,.42)+.04*np.cos(wave))*np.sin(wave*pi/10)**.43+.009
    ribbon(flight,w,head,random.choice(['strand','hairlight','bark','hair']))
 for k in range(3):
  # Short curls framing the ears
  P=vec([ (13,-32,34),(22,-30,37),(25,-26,43),(28,-21,49),(32,-17,53),(30,-13,59),(28,-14,65),(30,-11,70),(31,-10,78),(29,-11,84),(29,-8,90),(33,-6,98),(30,-5,106),(30,-3,112)])*[s,1,1]
  if k==1:P[:,0]+=s*np.linspace(1,5,len(P));P[:,1]+=np.linspace(-1.1,3,len(P))
  if k==2:P[:,0]+=s*np.linspace(.5,2,len(P));P[:,1]+=np.linspace(-2,-6,len(P))
  P+=np.random.uniform(-1.1,1.1,P.shape)
  if s<0:P[:,2]+=np.linspace(-2,2,len(P))
  P[:,0]+=.78*np.sin(P[:,2]*.26+k)+s*np.sin(.32*P[:,2])*.63
  if k==0:r=[1.1,1.83,1.78,1.69,1.63,1.24,.91,.72,.49,.42,.31,.22,.115,.015]
  else:r=[.3,.54,.49,.47,.5,.34,.3,.22,.14,.14,.12,.11,.09,.018]
  line(P,r,head,['hair','bark','strand'][k],4 if k==0 else 3,30,cap=False)
 # wisps around the crown and sides 
 for k in range(5):
  u=np.linspace(0,1,12)
  t=(.14+k*.45+u*1.15)*s
  p=haircap(t,np.clip(.28+.115*k+u*.35,0,1))
  p+=unit(p-a(0,3,54))*(np.sin(u[:,None]*pi)*rand(4,7))
  p[:,2]+=np.sin(u*13+k)*1.44
  ribbon(p,[.016]+[rand(.08,.2)]*10+[.02],head,"strand")
# The swirls nearest the part blend the roots into the pulled-back hair.
for s in [-1,1]:
 for k,(p,r) in enumerate([
  ([(0,-33,31),(2,-34,26),(6,-28,22),(7,-17,19),(3,-7,16),(5,8,16),(3,23,20),(5,39,31),(-3,45,51)],[.6,2.2,3.4,4,4,4.5,4.7,6,5]),
  ([(16,-22,28),(26,-14,33),(29,-7,39),(33,5,42),(33,16,49),(30,23,53),(25,35,63),(14,43,72),(0,46,86)],[.4,3,4.7,5.7,5.8,6.1,6,4.2,2]),
  ([(4,16,21),(7,28,22),(6,39,26),(3,45,34),(8,50,42),(6,52,56),(1,51,68),(4,48,76),(1,43,81)],[2,3.6,5.3,7.1,7,7.8,7,6,5])]):
  p=vec(p)*[s,1,1]+np.random.uniform(-1.38,1.38,(len(p),3))
  p=interp3(p,17);p[1:-1]=.57*p[1:-1]+.215*(p[:-2]+p[2:])
  line(p,np.interp(np.arange(17)*.5,np.arange(9),r),head,None,6,cap=False,paint=flowpaint,size=(91,209),mat='hair',detail=1.18)
# Narrower undulating bands, with irregular loose strands crossing the combed sections
for s in [-1,1]:
 for q,(points,rad) in enumerate([
 ([(11,-33,31),(20,-31,34),(25,-26,39),(30,-21,46),(35,-11,49),(34,0,51),(33,12,57),(32,20,62),(27,28,69),(16,38,83),(3,44,90)],[.16,1.75,2.2,3.54,4.4,4.91,4,3.8,3.1,2.9,.13]),
 ([(4,-30,26),(14,-28,23),(21,-19,27),(27,-8,31),(33,2,38),(32,16,40),(29,27,47),(26,35,54),(18,43,61),(9,46,71),(0,45,86)],[.21,2.1,2.55,3.4,3.71,4.8,4.7,4.4,3.5,3.25,.4]),
 ([(2,-22,22),(11,-16,17.9),(15,-4,19),(20,11,19),(23,22,27),(22,32,34),(21,39,45),(15,46,52),(13,47,61),(7,46,76),(0,45,81)],[.09,2.6,2.8,3.85,3.1,5.26,5,4.11,4.02,3,.09])]):
  p=vec(points)*[s,1,1]+np.random.uniform(-1,1,(11,3))
  P=interp3(p,18)
  width=np.interp(np.linspace(0,10,len(P)),np.arange(11),rad)
  sweep(P,width,head,['bark','hair','umber'][q],5,cap=False)
  for j in range(2):
   n=unit(P-vec([0,1,57]));W=unit(cross(n,np.gradient(P,axis=0)))
   w=np.linspace(0,pi,len(P))
   flight=P+n*(width*(1.14+.26*np.sin(w*3.78+q)))[:,None]+W*np.sin(w[:,None]*4.2+j*1.91)*1.52
   ribbon(flight,np.sin(w)*rand(.15,.4)+.016,head,'hairlight' if j==1 else 'bark')
 for j in range(6):
  p=vec([(23,-28,36),(32,-21,46),(35,-15,51),(34,-10,58),(32,-8,64),(32,-10,73),(34,-8,81),(32,-8,91),(34,-7,98),(32,-4,108),(31,-2,112)])
  p+=np.random.uniform(-2.24,2.24,p.shape)
  p[:,0]*=s
  p[:,1]+=3.86*np.sin(j*1.16)
  p[:,2]+=np.linspace(0,rand(-14,4),len(p))
  if j<3:p=p[:6]
  P=interp3(p,2*len(p)+1)
  width=np.linspace(rand(.1,.23),.013,len(P))
  ribbon(P,width,head,'strand')
# Loose perimeter hairs above the temples and along the crown
for s in [-1,1]:
 for k in range(8):
  t=np.linspace(0,1,21)
  q=rand(0,2*pi)
  meridian=(.11+.195*k)+t*rand(.31,.82)+.072*np.sin(7*t+q)
  h=.23+.046*k+.39*t+.051*np.sin(9.1*t+k)
  base=haircap(s*meridian,np.clip(h,0,1))
  normal=unit(base-[0,5,55])
  length=rand(5.7,9.1)*np.sin(t*pi)+1.02*np.sin(17*t+q)
  wobble=.72*np.sin(25*t+q)
  base+=normal*length[:,None]
  base[:,2]+=wobble
  base[:,1]+=.41*np.cos(q+38*t)
  ribbon(base,.007+rand(.069,.139)*np.sin(pi*t)**.59,head,'bark' if k%2==1 else 'strand')
bone('Braid.01',(0,38,88),(0,46,128),'Head')
bone('Braid.02',(0,46,128),(0,49,170),'Braid.01')
bone('Braid.03',(0,49,170),(0,50,211),'Braid.02')
def plait(x,y,d):return chain(d,[(85,'Head'),(101,'Braid.01'),(120,'Braid.01'),(138,'Braid.02'),(162,'Braid.02'),(179,'Braid.03')])
def braidY(d):return interp(d,[(78,40),(94,39.8),(106,40.2),(121,44),(140,48),(163,50),(180,50),(207,51)])
D=np.linspace(80,188,47)
for k in range(3):
 t=(D-80)*(.125+.00036*(D-80))+k*2*pi/3
 w=interp(D,[(80,9.6),(97,7.7),(128,6.34),(158,4.6),(179,3.6),(188,2.1)])
 x=w*np.sin(t)+np.cos(D*.1)*.7
 y=braidY(D)+w*.64*np.sin(2*t)
 P=np.stack([x,y,D],-1)
 r=w*1.08+.09
 s=sweep(P,r,plait,['umber','bark','hair'][k],6,ratio=.92,twist=t*.18,cap=False)
 for j in [1,-1]:
  path=P+r[:,None]*unit(np.stack([x,(y-braidY(D))*1.33+j*.74,D*0],1))*.97
  ribbon(path,np.linspace(.26,.09,len(path)),plait,"hairlight" if j==1 else "bark")
for d in [182.1,184.4,186.3]:
 line([(0,50,d-1.35),(0,50,d+1.35)],[5.24,4.99],plait,'dark',9,cap=False)
for k in range(6):
 P=vec([(0,50,185),(rand(-2,2),51,191),(rand(-4,4),53,199),(rand(-3,3),51,205),(rand(-5,4),rand(48,54),rand(208,215))])
 line(P,[1.9,3.1,2.52,1,.01],plait,['umber','bark','hair'][k%3],5,8,cap=False)

