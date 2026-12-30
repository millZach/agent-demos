from math import atan
def direction(ang,s=1):
 return np.array([[s*cos(ang),0,s*sin(ang)],[0,1,0],[-sin(ang),0,cos(ang)]])
def local(X,o,R):return (vec(X)-o)@R
def pores(u,amount=1):
 spot=noise(u,1.8)
 return amount*(grain(u)*2.0+noise(u,6)*1.7-noise(u,13)*1.8-23*ss(1.95,2.95,spot)-9*ss(2.0,2.66,noise(u,3.4)))
def wrinkle(c,t,w=.21,f=1,k=14):
 return add(c,(ga(t,w,w)*k*.52-ga(t,0,w)*k)*f)
def nailplate(center,normal,U,T,rx,L,b):
 # narrow bevel, cuticle, ivory free edge
 G=[]
 for k,w,z in [(-.48,.62,-.10),(-.39,.97,.08),(0,1,.12),(.39,.955,.19),(.49,.71,.09)]:
  G.append([center+(k*L+.24*np.sign(-k)*m**2)*T+m*rx*w*U+normal*(z-rx*(m*w)**2*.29) for m in [-1,-.78,0,.78,1]])
 grid(G,b,'nail',False)
def armset(s):
 global group
 suf=side(s)
 shoulder=a(s*66,3,165);elbow=a(s*112,2,251);wrist=a(s*161,-17,350)
 A=.238;R=direction(A,s)
 def XYZ(v):return vec(v)@R.T+wrist
 upper=bone('UpperArm'+suf,shoulder,elbow,'Clavicle'+suf)
 fore=bone('Forearm'+suf,elbow,wrist,upper)
 twist=bone('Twist'+suf,mix(elbow,wrist,.48),wrist,fore)
 palm=bone('Hand'+suf,wrist,XYZ([0,0,37]),twist)
 clav=bone('Clavicle'+suf,(s*16,1,157),shoulder,'Chest')
 group='Rolled sleeves'
 def sleeveweights(x,y,d):
  w=ss(52,80,abs(x))*ss(143,177,d)+ss(165,193,d)*ss(80,50,abs(x))
  return weights((upper,min(1,w)),(bw('Chest',clav,.67),1-min(1,w)))
 def sleevepaint(x,y,d,u,v,i,j):
  X=abs(x)
  C=photo(1548+s*np.clip(X*3.8,225,370),np.clip(closeup(d),492,784))
  C2=photo(254+s*X,np.clip(d,147,226))
  rear=photo(944-s*X,np.clip(d,148,221))
  C=lay(C2,C,ss(205,193,d)*ss(101,88,X))
  C=lay(C,rear,ss(-5,16,y))
  clean=photo(1548+s*(210+35*np.sin(u*12)+v*20),510+v*173)
  C=lay(clean,C,ss(1.17,1.44,C[:,:,0]/np.maximum(1,C[:,:,1]))*ss(159,112,C[:,:,1]))
  C=bindings(C,d+np.maximum(0,X-69)*.27-155-3*np.cos(i*pi*2),i*176,1.07,.47)
  return cloth(tone(C,.898),u,1.14)
 def rolled(x,y,d,u,v,i,j):
  col=photo(1548+s*(310+41*np.sin(i*7.1)),718+v*68)
  col=lay(vec([139,67,52])+np.zeros_like(col),col,ss(1.32,1.64,col[:,:,0]/np.maximum(col[:,:,1],1)))
  return cloth(bindings(tone(col,.92),v*23-3.1,i*172,.94),u,1.32)
 def sleeve(rows,rolled_up=False):
  T=np.linspace(-pi,pi,20,endpoint=False)
  G=[]
  for j,(xc,dc,r,l,angle) in enumerate(rows):
   y=3+1.6*sin(dc*.081)
   freq=(1.09 if rolled_up else 1.24)
   h=np.cos(3*T+dc*.121+s)+.68*np.sin(T*7-.095*dc)+.56*np.sin(T*10+s*1.35+dc*.091)
   h*=ss(140,162,dc)
   K=np.sin(dc*.37+T*4+np.sin(T*3+dc*.21)*2.16)*ss(162,192,dc)
   d=(np.cos(2*T+dc*.11)+1.72*np.cos(3*T+.2*s)+np.cos(6*T+.91*dc))*ss(144,173,dc)
   if rolled_up:
    d+=1.22*np.cos(T*5+dc*.21+j*.23)
   X=(r+h*freq+K*1.14)*np.sin(T)
   Y=-(l+h*freq+K*1.16)*np.cos(T)
   G.append(np.stack([X,Y,d],1)@direction(angle,s).T+[s*xc,y,dc])
  G=vec(G)
  grid(G,sleeveweights if not rolled_up else upper,None,True,cap=not rolled_up,flip=s<0,paint=rolled if rolled_up else sleevepaint,size=(290,98) if rolled_up else (333,208))
  return G
 shell=sleeve([(60,141,6,11,.28),(63,146,13,18,.34),(65.5,151,18,25,.45),(69.4,160,23,30,.46),(73,169,24,32,.5),(77,179,25,32,.42),(80,188,26,33,.45),(83,194,25,31,.47),(85,198,27,32,.49),(87,201,27,31,.48),(89,205,24,29,.5),(91,210,27,32,.52),(93,214,24,28,.49),(95,217,25,28,.45),(97,222,25,28,.5),(98,226,22,24,.49),(101,232,20,20,.5)])
 cuff=sleeve([(90,214,24,27,.51),(90,214,28,32,.51),(92,217,29,33,.51),(94,221,27,31,.5),(95,223,28.8,31.8,.49),(97,226,27.9,31,.48),(99,230,28.3,31,.52),(101,233,27,30,.52),(102,235,23,25,.52),(102,234,19,20,.52)],True)
 C=np.vstack([cuff[2],cuff[2,0]])
 line(C,.42,upper,'red',4,cap=False)
 # Continuous forearm, wrist and palm, opening on the thenar side for the thumb
 group='Arms and hands'
 def armpaint(x,y,d,u,v,i,j):
  A=abs(x)
  I=interp(d,[(218,91),(247,108),(267,118),(290,129),(324,148),(350,161),(365,169)])
  W=interp(d,[(226,14),(250,15),(270,17),(290,18),(308,16),(329,12),(350,11)])
  X=I+np.clip((A-I)*.86,-W,W)
  col=photo(254+s*X,np.clip(d,248,348))
  colback=photo(944-s*(X+1.1),np.clip(d,247,346))
  col=lay(col,colback,ss(-13,6,y))
  base=vec([197,143,111])+np.zeros_like(col)
  col=lay(base,col,ss(153,185,col[:,:,0])*ss(187,156,col[:,:,1])*.73)
  col=lay(col,vec([187,131,99]),ss(271,241,d)*.72)
  col=tone(col,.971-.115*ga(d,233,10)-.052*ga(d,251,7)*ga(y,-15,11))
  col=lay(col,vec([188,131,99]),ss(309,348,d)*.95)
  # subtle paired flexor tendons
  ox,oy,oz=local(np.stack([x,y,d],-1),wrist,R).transpose(2,0,1)
  col=wrinkle(col,ox-oz*.21+1.7,.9,ga(oz,-12,22)*ss(-1,-6,oy),9)
  col=wrinkle(col,ox-oz*.19-4,.8,ga(oz,-14,25)*ss(-1,-6,oy),7)
  col=wrinkle(col,oz+3+.016*ox**2,.39,ss(-.1,-6,oy),18)
  col=lay(col,vec([175,123,95]),ga(oz,-32,26)*ga(ox,3+.21*oz+1.53*np.sin(oz*.15),1.36)*ss(-2,-8,oy)*.35)
  return add(col,pores(u,1.26))
 theta=(np.arange(28)/28-.25)*pi*2
 X=np.sin(theta);Y=-np.cos(theta)
 # stations correspond to radius, ulna, extensor and flexor masses
 G=[];W=[]
 for c,d,y,rx,ry,t in [(94,218,3,19,20,.52),(102,232,3,19,20,.52),(107,241,2,18,19,.52),(110,246,2,18.5,19.7,.51),(112,251,2,19.3,20,.48),(114,256,1,19.6,20,.45),(117,263,0,20,20.6,.43),(121,271,-2,20.9,21,.41),(126,282,-5,20.7,20.6,.42),(130,292,-7,19.9,18.4,.44),(135,302,-10,18.1,16.8,.49),(141,314,-12,15.5,14.2,.53),(148,326,-13.5,13.77,11.86,.54),(153,335,-15,13.09,10.47,.476),(156.9,341,-16,13,9.7,.4),(159,345.6,-16.5,13.05,9.3,.32),(161,350,-17,12.9,9,.238)]:
  h=ga(d,251,14)*np.cos(theta*2)*1.3+ga(d,285,28)*np.sin(theta*3)*1.02+ga(d,312,21)*np.cos(theta*3)*.66
  yy=(ry+h)*Y+ga(d,250,10)*ga(Y,1,.23)*2-ga(d,339,21)*ga(X,-.04,.19)*ga(Y,-1,.15)*.69
  xx=(rx+h*.56)*X+ga(d,340,5)*ga(X,1,.13)*1.09
  p=np.stack([xx,yy,np.zeros_like(X)],1)@direction(t,s).T+[s*c,y,d]
  G.append(p);W.append(chain(d,[(231,upper),(242,bw(upper,fore,.2)),(251,bw(upper,fore,.55)),(264,fore),(272,fore),(303,bw(fore,twist,.38)),(341,twist),(346,bw(twist,palm,.15)),(350,bw(twist,palm,.48))]))
 armid=grid(G,W,None,flip=s<0,paint=armpaint,size=(320,345),mat='skin',detail=.42)
 # knuckle locations ordered from ulnar to radial
 names=['Little','Ring','Middle','Index']
 xm=[-13.4,-4.91,4.08,13.04];ym=[-.9,.18,.53,-.4];zm=[36,39.7,40.1,38.7]
 dims=[[14.2,9.2,8.5],[17,11.7,10.1],[18.1,12.5,10.8],[16.7,11.35,10.3]]
 widths=[3.68,4.06,4.21,4.17];splays=[-.123,-.042,.001,.091]
 jointlist=[]
 for k,label in enumerate(names):
  o=a(xm[k],ym[k],zm[k]);t=a(sin(splays[k]),0,cos(splays[k]))
  j=[o+t*l for l in np.r_[0,np.cumsum(dims[k])]]
  jointlist.append(j)
  parent=palm
  for m in range(3):parent=bone(label+'.0'+str(m+1)+suf,XYZ(j[m]),XYZ(j[m+1]),parent)
 thumb=[a(8.2,-2,9),a(19.6,-7.1,19.1),a(30.2,-8.6,28.4),a(37.7,-8.45,35.1)]
 Q=unit(thumb[-1]-thumb[1])
 parent=palm
 for l in range(3):parent=bone('Thumb.0'+str(l+1)+suf,XYZ(thumb[l]),XYZ(thumb[l+1]),parent)
 G=[local(G[-1],wrist,R)];B=[W[-1]]
 bounds=[-17.43,-9.31,-.44,8.56,17.75]
 for d,rx,ry in [(3.8,13.4,9.4),(8.4,14.9,10.1),(15,16.6,10.52),(22,17.55,10.17),(28.2,17.8,9.0),(34.6,17.85,7.94),(39,18.2,6.88),(43.1,17.9,5.49)]:
  P=[];wb=[]
  for h in range(28):
   idx=13-abs(14-h)
   back=h>14;Z=d
   k=max(0,min(3,idx//3));f=np.clip(idx/3-k,0,1)
   a0=ss(0,36,d)
   newx=mix(bounds[k],bounds[k+1],f)
   xx=mix(X[h]*rx,newx,a0)
   xx-=.96*ga(d,15,10)
   if h in [0,14]:xx=np.sign(X[h])*(rx+.54)
   Z+=a0*(interp(xx,[(-19,-4.05),(-12,-2.94),(-4,.12),(4,.72),(13,-.82),(19,-2.2)])+.62)
   yy=Y[h]*ry
   if h not in [0,14]:
    yy=mix(yy,np.sign(Y[h])*(ry-1.65*(f-.5)**2*3.65-.21*abs(xx)*.29),ss(3,30,d))
    yy-=.0065*xx*xx
    if back:
     yy+=ga(d,37,4)*ga(f,.5,.38)*1.08
     yy+=ga(f,.5,.32)*ga(d,25,14)*.6
    else:
     yy-=ga(xx,8.7,8)*ga(d,16,11)*3.5+ga(xx,-12,5.7)*ga(d,19,12)*.99
     yy+=ga(xx,0,6.8)*ga(d,27,7)*1.82
     yy-=ga(f,.5,.32)*ga(d,39,4)*.85
    if d>40:Z+=.61*abs(f-.5)
   fac=ss(32.2,45,d)
   w=bw(palm,names[k]+'.01'+suf,fac)
   if d==3.8:w=bw(twist,palm,.82)
   if idx%3==0 and 0<idx<12:w=weights((palm,1-fac),(names[k]+'.01'+suf,.5*fac),(names[k-1]+'.01'+suf,.5*fac))
   if idx>=9 and d<31:w=bw(w,'Thumb.01'+suf,float(ss(8,13,idx)*ss(3,14,d)*ss(32,21,d))*.73)
   P.append([xx,yy,Z]);wb.append(w)
  G.append(P);B.append(wb)
 G=vec(G)
 def palmskin(X,Y,D,u,v,i,j):
  x,y,d=local(np.stack([X,Y,D],-1),wrist,R).transpose(2,0,1)
  front=ss(3,-3,y)
  c=vec([188,131,99])+np.zeros(x.shape+(3,))
  c=lay(c,vec([208,145,118]),front*.76*ss(-1,12,d))
  c=lay(c,vec([197,117,91]),ga(d,38,7)*.6+ga(d,14,7)*ga(x,8,7)*.44)
  for k in range(4):
   f=x-xm[k]*(.69+.31*d/39)
   c=wrinkle(c,f+.82,.83,ga(d,25,19)*(1-front),12)
   c=wrinkle(c,d-zm[k]+.043*f*f,.28,ga(f,0,3.4)*(1-front),14)
   c=wrinkle(c,d-zm[k]-3+.038*f*f,.26,ga(f,0,4.1)*front,21)
  c=wrinkle(c,d-2-.015*x*x+.33*np.sin(x*.42),.39,front,19)
  c=wrinkle(c,d-4.32-.087*x,.26,front*ga(x,0,9),13)
  c=wrinkle(c,x-1.43-.036*(d-13)**2,.46,front*ga(d,17,14),24)
  c=wrinkle(c,d-27.4-.19*x-.012*x*x,.42,front*ga(x,0,15),22)
  c=wrinkle(c,d-33+.29*x+.009*x*x,.39,front*ga(x,-6.4,12),26)
  c=wrinkle(c,d-34.9+.31*x-.002*x*x,.28,front*ga(x,-6.4,10),14)
  c=wrinkle(c,d-7-.14*x+.009*x*x,.28,front*ga(x,-2.2,8),9)
  c=wrinkle(c,x-3.18-.04*(d-13.6)**2,.23,front*ga(d,17,11),12)
  c=wrinkle(c,x+3.4-.22*d-.64*np.sin(.29*d),.22,front*.54,14)
  c=wrinkle(c,x+7-.13*d-.72*np.sin(.24*d),.28,front*.62,12)
  c=wrinkle(c,x+10-.19*d-1.42*np.cos(.37*d),.67,(1-front)*ga(d,20,18),13)
  c=lay(c,vec([139,101,78]),ga(x,-7+1.28*np.sin(.32*d),1.05)*(1-front)*.39)
  return add(c,pores(u,1.14)+2.62*np.sin(x*.8+d*.31)+2.9*np.sin(y*.29+d*.4))
 mid=np.full((len(G),28),-1);mid[0]=armid[-1]
 cut=len(faces)
 mid=grid(XYZ(G),B,None,flip=s<0,paint=palmskin,size=(342,199),mat='skin',detail=.44,ids=mid)
 # remove 3x3 palm patch to leave one continuous thumb socket
 for j in reversed(range(2,5)):
  for i in reversed(range(11,14)):
   k=cut+j*28+i
   groups.pop(k);faces.pop(k);uvs.pop(k);counts[group]-=2
 def finger(o,T,U,D,dimensions,radius,bs,label,baseid,basepoints,m=10,thumb=False):
  # Start ring wraps from the ulnar edge, through palm, to the back
  lengths=np.cumsum(dimensions);PIP,DIP,L=lengths
  fs=[0,PIP-3.2,PIP-1.28,PIP,PIP+1.69,PIP+4.4,DIP-2,DIP,DIP+1.57,DIP+(L-DIP)*.49,L-2.85,L-1.09,L-.36,L]
  rs=[1.006,.954,.988,1.022,.978,.884,.874,.901,.871,.864,.829,.665,.463,.12]
  if not thumb:fs[0]=7.34
  else:fs[0]=12.15
  theta=np.arange(m)*(2*pi/m)-pi/2
  if not thumb:theta=vec([-90,-56,-19,19,56,90,124,161,199,236])*pi/180
  X=np.sin(theta);Y=-np.cos(theta)
  rows=[basepoints];W=[palm]
  for z,r in zip(fs,rs):
   # flatter nail bed, soft volar pad
   x=X*radius*r
   y=Y*radius*r*(1.047-.065*ss(DIP,L,z))
   y+=ga(z,PIP,2.8)*.36*sat(Y)-ga(z,L-4.2,3.1)*.62*sat(-Y)
   y-=ga(z,L-.11,1.87)*.55
   C=o+T*z
   row=C+np.outer(x,U)+np.outer(y,D)
   if thumb and len(rows)==1:
    bridge=mix(basepoints,row,.44)+np.outer(X,U)*.87+np.outer(Y,D)*.85
    rows.append(bridge);W.append(bw(palm,bs[0],.76))
   rows.append(row)
   W.append(chain(z,[(0,palm),(fs[0],bs[0]),(PIP-3.2,bs[0]),(PIP,bw(bs[0],bs[1],.5)),(PIP+3.3,bs[1]),(DIP-2.7,bs[1]),(DIP,bw(bs[1],bs[2],.51)),(DIP+2.7,bs[2])]))
  def digitcol(X,Y,Z,u,v,i,j):
   p=local(np.stack([X,Y,Z],-1),wrist,R)-o
   x=p@U;y=p@D;d=p@T
   front=ss(1,-2,y)
   c=vec([189,125,98])+np.zeros(u.shape+(3,))
   c=lay(c,vec([206,141,114]),front*.76)
   c=lay(c,vec([189,107,83]),ga(d,PIP,4.1)*.53+ga(d,DIP,3.15)*.49+ga(d,L-1,3.2)*.57)
   for k in [PIP,DIP]:
    q=d-k+.034*x**2+.2*np.sin(x*1.65)
    c=wrinkle(c,q,.27,front+.81*(1-front),23)
    c=wrinkle(c,q-1.22-.26*np.sin(x*.74),.23,.76,19)
    c=wrinkle(c,q+.94+.23*np.sin(x*.9),.19,(1-front)*.96,14)
   c=add(c,-14*ga(d,5,2.4)-4*ga(d,L-.04,2)-11*ga(d,DIP+2.5,1.2)*(1-front))
   if thumb:
    hand=local(np.stack([X,Y,Z],-1),wrist,R)
    palmColor=palmskin(X,Y,Z,u,v,i,j)
    c=lay(palmColor,c,ss(.003,.166,j))
   seam=ss(8.5,14,d) if thumb else ss(3,7,d)
   if not thumb:c=lay(palmskin(X,Y,Z,u,v,i,j),c,ss(0,.112,j))
   return add(c,pores(u,1.09))
  ids=np.full((len(rows),m),-1);ids[0]=baseid
  grid(XYZ(rows),W,None,True,'base',flip=s<0,paint=digitcol,size=(123,184) if thumb else (110,168),mat='skin',detail=.38,ids=ids)
  # anatomically curved nail plate
  # seat plates on the actual transverse profile so the edges meet the cuticle
  G=[]
  for z,wid in [(DIP+1.74,.4),(DIP+2.36,.585),(L-5.07,.617),(L-2.85,.608),(L-1.36,.54),(L-1.06,.38)]:
   pts=[]
   for x in sorted(set([-.999,-.756,-.443,0,.443,.756,.999])):
    xx=x*wid*radius
    ylist=[]
    for ring in rows[-len(fs):]:
     q=ring-o
     keep=Y>=-.001
     xxr=(q@U)[keep];yyr=(q@D)[keep]
     I=np.argsort(xxr)
     ylist.append(np.interp(xx,xxr[I],yyr[I]))
    y0=np.interp(z,fs,ylist)+.133-.066*x*x
    if z>L-2.83:y0+=.085
    pts.append(XYZ(o+T*z+U*xx+D*y0))
   G.append(pts)
  grid(G,bs[-1],'nail',False,flip=s>0)
 # bridge web faces and initiate the first finger loop
 bridges=[]
 for k in range(5):
  if k in (0,4):bridges.append(mid[-1,0 if k==0 else 14]);continue
  P=(G[-1,1+3*k]+G[-1,27-3*k])*.5
  P[2]+=.47
  bridges.append(newv(XYZ(P),weights((names[k-1]+'.01'+suf,.45),(names[k]+'.01'+suf,.45),(palm,.1))))
 for k,label in enumerate(names):
  ids=[bridges[k]]+list(mid[-1,1+3*k:5+3*k])+[bridges[k+1]]+[mid[-1,27-h] for h in range(3*k+3,3*k-1,-1)]
  bp=local(vec(verts)[ids],wrist,R)
  T=unit(jointlist[k][1]-jointlist[k][0]);D=a(0,1,0);U=cross(D,T)
  finger(jointlist[k][0],T,U,D,dims[k],widths[k],[label+'.0'+str(m+1)+suf for m in range(3)],label,ids,bp)
 # Thumb cutout perimeter in palmar topology
 ids=[mid[2,i] for i in range(11,15)]+[mid[j,14] for j in range(3,6)]+[mid[5,i] for i in range(13,10,-1)]+[mid[j,11] for j in range(4,2,-1)]
 bp=local(vec(verts)[ids],wrist,R)
 T=unit(thumb[-1]-thumb[0]);D=unit(a(.44,.74,-.4)-T*(T@a(.44,.74,-.4)));U=cross(D,T)
 # order around the bone for zero twist
 theta=np.arange(12)*2*pi/12-pi/2
 det=np.sum(np.cross(bp-bp.mean(0),np.roll(bp,-1,axis=0)-bp.mean(0)),axis=0)@T
 if det<0:ids=ids[::-1];bp=bp[::-1]
 goal=np.outer(np.sin(theta),U)-np.outer(np.cos(theta),D)
 k=max(range(12),key=lambda k:np.sum(goal*np.roll(bp,k,0)))
 ids=np.roll(ids,k);bp=np.roll(bp,k,0)
 finger(thumb[0],T,U,D,[16.1,14.1,10.1],5.38,['Thumb.0'+str(m+1)+suf for m in range(3)],'Thumb',ids,bp,12,True)
 # Flow the thenar eminence into the first metacarpal and soften the webbing
 targets={idx:.62 for idx in ids}
 for j in [1,2,3,4,5,6]:
  for h in range(9,17):
   if mid[j,h] not in targets:targets[mid[j,h]]=.29
 for j in [7,8]:
  for h in range(28):targets[mid[j,h]]=.22
 for idx in range(len(verts)-15*12-42,len(verts)-13*12-42):
  targets[idx]=.44
 neighbors=defaultdict(set)
 for f in faces[cut:]:
  for ii,h in enumerate(f):
   if h in targets:neighbors[h].update((f[ii-1],f[(ii+1)%len(f)]))
 for count in range(3):
  newpos={}
  for idx,w in targets.items():
   if not neighbors[idx]:continue
   q=np.mean([verts[h] for h in neighbors[idx]],0)
   p=vec(verts[idx])
   newpos[idx]=mix(p,q,w)
  for idx,p in newpos.items():verts[idx]=p
for s in [1,-1]:armset(s)

