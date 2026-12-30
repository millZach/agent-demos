from kit import *
K=4.48
def pt(x,y,h):return A(x/K,y,69+(h-248)/K)
skin='fdc49b';rose='bf7559';deep='7a3e30'
# measured planes across each horizontal section of face
# height, half width, front, nasal relief, back, side-depth, downward shift at side
levels=[
 (92,12,-5,0,12,4,0),(123,68,-21,0,24,4,0),(159,87,-28.8,0,29,4,0),
 (196,95,-31.0,0,31,4,0),(220,96,-31.4,0,31,4,0),(232,96,-31.1,.2,31,4,0),
 (245,96,-30.2,1.3,31,4,0),(257,96,-30.5,2.4,31,4,0),(273,95,-31,3.2,30,4,0),
 (294,93,-31.2,4.8,29.5,4,0),(304,91.6,-31.4,5.8,28.5,4,0),(311,90.3,-31.8,3.5,27.2,3,0),
 (318,88.5,-32.25,.6,26.3,2,0),(329,85.4,-32.4,0,24.7,1,-2),
 (335,83.7,-32.52,0,23.5,.5,-3),(339,82.7,-32.22,0,23,.3,-3),(345,80.7,-31.93,0,22.2,-.5,-5),
 (353,77,-30.27,0,21,-1,-6),(363,70,-30.05,0,19.7,-2,-12),
 (379,52,-29.9,0,18,-5,-22),(390,39,-29.9,0,16.5,-9,-29),
 (399,26,-29.6,0,15,-11,-34),(403,18,-28,0,14,-13,-32)]
def section(h):
 return [np.interp(h,[v[0] for v in levels],[v[i] for v in levels]) for i in range(1,7)]
# add angular corner at the mandibular angle, keep chin flat
Xs=[0,.065,.142,.245,.366,.50,.64,.766,.862,.94,.985,1]
Ds=[0,.002,.007,.015,.032,.061,.133,.254,.379,.53,.721,1]
def fp(q,h,sec=None):
 w,y,r,back,side,dz=sec if sec is not None else section(h)
 x=q*w;d=np.interp(abs(q),Xs,Ds)
 yy=lerp(y,side,d)-r*exp(-abs(x/(7+4*smooth(279,318,h)))**1.7)
 yy+=.75*exp(-((abs(x)-48)/29)**2-((h-245)/16)**2)
 if h>353:
  t=(h-353)/50
  x=lerp(77*q,76*q,t)
  hh=lerp(353-6*abs(q)**3,403-52*max(0,(abs(q)-.156)/.844)**1.04,t)
  yy=lerp(yy,lerp(-29.6,-1,abs(q)**1.8),t)
  yy+=((1.0*smooth(386,403,h)+1.56*smooth(398,403,h))+.2*sin(t*2*pi))*max(0,1-abs(q)**1.4)
 else:hh=h+dz*abs(q)**3
 if 305<h<369:yy+=13.4*abs(q)**2.0*(1-abs(q)**3)*exp(-((h-337)/19)**2)
 return pt(x,yy,hh)
def surf(x,h,offset=0):
 j=max(1,min(len(levels)-1,np.searchsorted([r[0] for r in levels],h)))
 P=[]
 for i in (j-1,j):
  l,*sec=levels[i];q=min(.99999,abs(x)/sec[0]);k=np.searchsorted(Xs,q,side='right')
  P.append(lerp(fp(Xs[k-1],l,sec),fp(Xs[k],l,sec),(q-Xs[k-1])/(Xs[k]-Xs[k-1])))
 p=lerp(*P,(h-levels[j-1][0])/(levels[j][0]-levels[j-1][0]))
 p[0]=x/K;p[1]-=offset
 return p
def head():
 f=Mesh('01  •  Portrait','Head')
 t=Tile('Face',576,704,skin,(-137,75,137,422))
 t.grad([(0,'dd936b'),(.32,'fac097'),(.59,'ffc79e'),(.79,'fdc39a'),(1,'fac097')])
 # broken rim of cast shadows and hair roots
 t.poly('c07a5b','-137 87 137 87 137 321 103 319 88 333 95 283 92 278 84 264 66 289 80 255 68 226 29 198 20 223 10 235 18 276 1 263 -16 278 -10 247 -24 223 -33 242 -36 210 -52 165 -58 223 -75 242 -70 272 -60 288 -79 282 -88 250 -98 241 -137 240')
 t.poly('703c30','-130 98 130 98 116 226 87 239 84 234 35 205 18 178 -17 171 -42 161 -67 224 -103 228')
 for s in [-1,1]:
  def p(X):return path(X)*[s,1]
  t.poly('c17a5a',p('9 242 18 215 17 233 69 216 80 222 74 231 57 231 29 241'))
  t.poly('9f573e',p('12 250 19 232 70 218 77 231 53 229 27 244'))
  t.slash('da8e6a',p('20 256 30 259 38 261'),[0,1.6,0])
  t.slash('edaa87',p('27 257 41 259 58 258'),[0,1.3,0])
  t.slash('a45e48',p('16 249 23 245 34 242'),[0,1.4,0])
  t.slash('e3a37f',p('52 262 62 260 72 257'),[0,1.1,0])
 # carved nose, reflected light
 t.poly('c47d5e','-14 311 -9 307 -3 308 1 305 5 302 10 304 12 309 1 320')
 t.poly('ae644e','0 307 8 305 9 309 1 318')
 t.slash('ab5b40','1 269 1.4 287 0 316',[0,1,1.1,.2])
 t.slash('71382b','-13 312 -10 309.7 -5 311.4',[.4,2.4,.2])
 t.slash('71382b','4 311 6.5 309 9 310',[.6,2.5,.5])
 t.dot('ffe7c9',-3,299,1,3)
 t.poly('bb7257','-17 351 15 351 8 357 2 358 -3 358')
 t.slash('854b39','-17 351 -2 352 15 351',[.6,1.4,.5])
 t.slash('7f402f','34 338 39 336 42 333',[1.25,1.7,0])
 t.slash('7f402f','-34 338 -39 336 -42 333',[1.25,1.7,0])
 t.slash('ffe1bb','-11 340 1 340 12 340',[0,1.6,0])
 ids=[];uv=[]
 qs=[-v for v in Xs[:0:-1]]+Xs
 for h,*sec in levels:
  pts=[fp(q,h,sec) for q in qs]
  u=[t.uv(p[0]*K,248+(p[2]-69)*K) for p in pts]
  w,y,r,back,side,dz=sec
  for a in np.linspace(0,pi,13)[1:-1]:
   if h>353:
    tt=(h-353)/50;pts.append(pt((77-tt)*cos(a),lerp(-1,lerp(21,19,tt),sin(a)),347+4.5*tt+sin(a)*(6+17*tt)))
   else:pts.append(pt(w*cos(a),lerp(side,back,sin(a)),h+dz*(1-sin(a))))
   u.append(t.uv(129,h))
  ids.append([f.v(p) for p in pts]);uv.append(u)
 f.grid(ids,lambda i,j:t if i<len(qs)-1 else 'eaa77f',lambda i,j:.43 if (j>=5 and (i<len(qs)-1 or j>13)) else 0,True,uv=lambda i,j:uv[j][i%len(uv[j])],cap=('3e242d',None),capink=0)
 # Jaw line
 J=Mesh('Contour  •  Jaw','Head')
 jaw=[f.V[i]+A(0,-.18,0) for i in ids[-1][:len(qs)]]
 tube(J,jaw,[.105+.19*sin(pi*i/(len(jaw)-1))**.5 for i in range(len(jaw))],'3b1e1c',n=4)
 # neck directly into mandibular plane
 n=len(ids[-1]);ring=ids[-1];rows=[ring]; texcoords=[[]]
 for i in range(n):
  p=f.V[ring[i]];a=atan2(p[0],3-p[1]);texcoords[0].append(a)
 for z,rx,ry,cy in [(100,17,16,4),(103,18.3,16.9,4.4),(110,18.6,17.3,5.5),(117,18.8,18.7,5.8),(122.5,22.8,21,4),(127,32,29,3),(136,37,33,3)]:
  row=[]
  for i,a in enumerate(texcoords[0]):
   a0=pi*(i-(len(qs)-1)/2)/((len(qs)-1)/2)*.5 if i<len(qs) else pi/2+(i-len(qs)+1)*pi/12
   a1=a0
   p=A(rx*sin(a1),cy-ry*cos(a1),z)
   if z==100:p=lerp(f.V[ring[i]],p,.68);p[2]=max(p[2],f.V[ring[i]][2]+.35)
   if z>=117:p[2]-=max(0,-cos(a1))*min(5,(z-117)*.37)
   if z>=122:p[1]-=max(0,cos(a1))**2*max(0,(z-119)*.30)
   row.append(f.v(p,ramp([(94,'Head'),(104,'Neck'),(114,'Neck'),(125,'Chest')],z)))
  rows.append(row)
 neck=Tile('throat',384,208,skin,(-120,0,120,100))
 neck.poly('bf7658','-120 0 120 0 120 14 68 17 40 22 9 45 0 51 -5 49 -37 28 -76 20 -120 18')
 neck.poly('71402d','-120 0 120 0 120 3 50 4 14 14 0 16 -16 14 -51 4 -120 3')
 for s in [-1,1]:
  def p(X):return path(X)*[s,1]
  neck.slash('b86f51',p('8 90 16 80 24 65 38 37'),[5,3,1,0])
  neck.slash('93523b',p('9 90 26 86 44 85 59 81 66 73'),[1.6,1.3,.8,0])
  neck.poly('c0795d',p('25 86 30 80 35 65 35 80 40 84'))
  neck.slash('a86247',p('40 18 35 33 32 49'),[4,1.4,0])
 rows=[row[-6:]+row[:-6] for row in rows]
 f.grid(rows,neck,.36,True,uv=lambda i,j:(i/n,[0,.1,.21,.41,.59,.75,.90,1][j]))
 # stylised ear bowl & helix
 ear=Tile('helix',128,210,skin,(-1,-1,1,1))
 ear.poly('bd7455','-.95 -.12 -.51 -.65 -.12 -.87 .32 -.79 .65 -.53 .7 .19 .23 .57 -.24 .7 -.66 .73 -.55 .27')
 ear.slash('643027','-.74 -.22 -.24 -.71 .12 -.76 .49 -.44 .58 .03',[.12,.12,.063,.013])
 ear.slash('f6b78a','-.39 -.09 .08 -.32 .43 -.25 .58 .03',[.14,.15,.17,.03])
 ear.slash('78402d','-.77 .62 -.39 .32 -.47 .06 -.28 -.24 .12 -.37',[.06,.09,.10,.02])
 ear.slash('f6b88f','-.75 .5 -.55 .3 -.61 .06 -.31 -.21',[.07,.14,.09,0])
 ear.slash('7b3525','-.77 .61 -.47 .58 -.24 .4 -.22 .19 -.32 0',[.035,.072,.051,.01])
 ear.slash('e59a73','-.72 -.41 -.34 -.85 .12 -.92 .62 -.65',[.025,.082,.045,.01])
 ear.slash('f3b489','-.43 .61 -.12 .5 .19 .24 .24 -.04',[0,.12,.09,0])
 for s in [-1,1]:
  R=[];cu=[]
  for rad,dp in [(.08,.6),(.53,-.28),(.84,1),(1,0),(.82,-2),(.08,-2.5)]:
   row=[];ur=[]
   for a in np.arange(14)*tau/14:
    u=rad*cos(a);v=rad*sin(a)
    x=101+19*u-6*v-3*v*v
    row.append(f.v(pt(s*x,5+u*4+v*.35-dp,285+36*v)))
    ur.append(ear.uv(u,v))
   R.append(row);cu.append(ur)
  f.grid(R,lambda i,j:ear if j<=2 else 'de9874',.38,True,flip=s==1,uv=lambda i,j:cu[j][i%14],cap=(rose,rose))
 features()
def features():
 m=Mesh('02  •  Expression','Head')
 # UV painted irises are carried on the eyelid aperture.
 eye=Tile('Amber',320,136,'fcf8ee',(13,231,84,261),scale=3)
 eye.grad([(0,'a96748'),(.37,'c3aa95'),(.45,'f9ecda'),(.8,'fffbf1'),(1,'e3c4ac')])
 eye.dot('2c130c',48.3,246.4,10.1,10.3);eye.dot('9e4e0d',48.3,246.4,8.45,9.2)
 eye.dot('d97514',48.3,249,7.5,6.1);eye.dot('e8872b',48.4,251,5.65,3.4)
 eye.dot('27100a',48.3,245.8,4.8,6.35);eye.dot('170e0d',48.3,245,4,5.7)
 eye.poly('482112','39 244 40 239 54 239 57 245 52 243 43 245')
 eye.dot('fff6cf',53.5,246,1.8,1.72);eye.dot('fff4be',43.4,251.5,.85,.85)
 for s,side in [(1,'L'),(-1,'R')]:
  lid='Lid.'+side;gaze='Eye.'+side
  def strip(x,up,low,tx,off,b=None,rows=1,uv=None):
   G=[];T=[]
   for j in range(rows+1):
    row=[];ur=[]
    for i,u in enumerate(x):
     v=lerp(up[i],low[i],j/rows)
     b1=b(u,v,j/rows) if callable(b) else b
     row.append(m.v(surf(s*u,v,off),b1));ur.append(uv(u,v) if uv else (.5,.5))
    G.append(row);T.append(ur)
   m.grid(G,tx,flip=s<0,uv=lambda i,j:T[j][i])
  x=[19,23,28,35,40,44,48,52,57,62,68,74,78]
  upper=[249,246,243.5,242.7,242.1,241.9,241.7,241.7,241.8,242.3,243.2,244.7,245.7]
  lower=[249.55,251,253.4,254.4,254.8,254.9,255,255,254.8,254.7,253.25,249,246.15]
  def bw(u,v,f):return wt(lid,gaze,smooth(28,39,u)*smooth(71,58,u))
  upper=[z+1.02 for z in upper];lower=[z+.52 for z in lower]
  strip(x,upper,lower,eye,.26,bw,3,eye.uv)
  strip(x,[i-.6 for i in lower],[i+.33+1.3*smooth(56,72,u) for u,i in zip(x,lower)],'663929',.36,lid)
  strip(x,[i-.46 for i in lower],[i+.12+2.2*smooth(60,79,u) for u,i in zip(x,lower)],'24151a',.43,lid)
  # bold tapered outer lash
  xa=[15,19,23,29,36,41,48,54,62,69,76,82,86]
  up=[252,245.3,241.4,239.8,239.4,239,238.6,238.5,238.8,239.7,241.6,243.4,243.5]
  lo=[252.15,249,246.6,244.3,243.6,243.2,243,243,243.2,244.4,248.5,244.6,243.6]
  strip(xa,[z+.6 for z in up],[z+1.05 for z in lo],'130d10',.55,'Lash.'+side)
  strip([11,18,26,37,54,67,75,80],[243,231,229,225.5,220,217,218,223],[244,242,240,237,233,229,225,223.2],'140d16',.56,'Brow.'+side)
  strip([14,20,28,37,54,67,74,79],[242,232,230,227,221,217.8,219,222.6],[242.3,240.2,238,235.2,231,226.5,223.7,223],'302029',.66,'Brow.'+side)
  strip([18,27,36,54,65],[242,240.1,236.8,233.2,230],[243.6,241,237.7,234,230.1],'84412f',.4,'Brow.'+side)
 # mouth weighted lower arc, dark opening with a painted tongue for speaking
 lip=Tile('Smile',192,64,'32151b')
 lip.poly('ad4b43','27 64 37 52 73 39 100 37 148 43 175 62 184 64')
 lip.poly('672d22','4 0 188 0 179 9 160 13 99 17 30 13 8 8')
 lip.line('30161b',4,'0 0 192 0')
 X=[-42,-38,-34,-29,-22,-14,-8,0,9,16,25,30,35,38,42]
 H=[334.6,335,336.7,337.4,337.7,337.4,337.4,338,337.6,337.5,337.6,337.3,336.3,334.6,333.66]
 R=[]
 for j in range(3):
  r=[]
  for i,(x,z) in enumerate(zip(X,H)):
   h=z+[0,.95,2.03][j]*smooth(43,37,abs(x))
   r.append(m.v(surf(x,h,.4),wt('Head','Smile',j/2*smooth(39,29,abs(x)))))
  R.append(r)
 m.grid(R,lip,uv=lambda i,j:((X[i]+42)/84,[0,.075,1][j]))
