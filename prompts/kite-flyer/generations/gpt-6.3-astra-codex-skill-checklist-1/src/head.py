bone('root',(0,0,752),(0,-50,752))
bone('pelvis',(0,0,342),(0,0,298),'root')
bone('spine',(0,0,298),(0,0,223),'pelvis')
bone('chest',(0,0,223),(0,0,131),'spine')
bone('neck',(0,0,131),(0,-4,92),'chest')
bone('head',(0,-4,92),(0,-6,30),'neck')
# Portrait construction. Horizontal units and facial landmarks follow the large panel.
F=Part('01   Face • expression')
skin='fec49b';ink0='281823'
H=lambda z:12.10+z*.230
K=lambda x:x*.230
ht=Art('complexion',736,736,skin,[-172,62,172,410]).bg('cb7d5a',(0.22,'f7ad7e'),(.49,'ffc298'),(.72,'fec298'),'ffcda6')
ht.path('M-169 123 L165 124 156 260 94 281 102 271 68 210 17 176 34 222 17 211 4 168 -53 169 -75 219 -92 263 -94 283 -144 267Z','c77d5b')
ht.path('M-108 232 L-82 174 -76 184 -70 210 -60 173 -34 158 4 156 72 210 85 228 110 229 128 190 112 80 -130 90Z','d99068')
ht.path('M-117 186 C-62 163 -22 156 3 169 L37 210 92 224 90 162 39 133 -100 134Z','8d4b39')
for s in [-1,1]:
 ht.c.save();ht.c.scale(s,1)
 ht.path('M12 253 L21 228 64 214 89 231 84 250 74 256 74 246 36 244 31 251 26 249Z','b36c4a')
 ht.path('M24 243 C43 236 59 233 78 239 L66 248 40 247Z','e39c71')
 ht.path('M15 244 L24 231 C49 226 66 210 75 220 L88 235 73 229 C64 228 52 236 15 244Z','20141c')
 ht.path('M19 242 L25 233 C52 226 64 216 70 220 L82 229 C67 222 54 235 19 242Z','392836')
 ht.path('M13 247 L21 227 8 242Z','e79b70')
 ht.path('M18 251 C27 236 44 233 57 234 C37 235 27 240 18 251Z','854936')
 ht.path('M22 257 L31 261 38 261Z','da8a60')
 ht.path('M76 257 L83 253 87 244Z','8d4b35')
 ht.c.restore()
ht.path('M-2 259 C-2 284 1 298 0 309 L1 308 1 282 -2 260Z','ca835c')
ht.path('M-6 293 L-4 299 -5 303 -7 301Z','fff1cd')
ht.path('M-13 311 L-9 307 -2 308 6 304 11 306 13 311 2 319 -1 320Z','bd7052')
ht.path('M-1 319 L2 306 3 313Z','8b4433')
ht.path('M-12 311 C-11 308 -7 308 -6 312Z M5 312 C6 307 10 308 10 310Z','492326')
ht.path('M-16 351 L16 351 C7 360 -2 362 -16 351Z','bf7455').line([-14,351,13,351],'834936',.8)
ht.path('M-43 337 L-30 340 10 339 35 338 40 336 38 340 -31 341Z','f3b48a')
ht.path('M-91 326 L-74 351 -21 396 0 401 24 396 79 346 98 310 97 379 32 410 -44 410 -93 375Z','bc7451')
ht.path('M-117 344 L-72 356 -26 395 -17 401 15 401 27 394 75 351 95 330 124 407 -117 409Z','7f4435')
# cheekbone, muzzle, chin and a narrow nose with a shaped bridge
profiles=[
(68,19,-5,6,0),(102,72,-25,19,0),(145,98,-33,26,0),(185,102,-36,27,0),(209,103,-36.6,27,0),(226,102,-36.8,26,0),
(240,101,-36.2,25,1.2),(250,100,-35.4,24,2.2),(257,99,-35.5,23,3.2),(276,98,-36.4,21,5.2),(299,95,-36.8,18,8.35),
(308,93,-36.9,15,8.15),(313,92,-37,13,7.8),(319,90,-37.1,11,4.6),(329,86,-37.5,8,1.2),(337,83,-38.2,5,.48),
(344,81,-37.8,2,0),(352,77,-37.5,-1,0),(365,65,-37.6,-5,0),(378,51,-37.6,-10,0),(392,35,-37.6,-9,0),
(401,22,-37.2,-15,0),(404,14,-36.1,-25,0)]
def fp(z):return [interp(z,[(p[0],p[k]) for p in profiles]) for k in range(1,5)]
def surface(x,z):
 r,y,b,n=fp(z)
 t=clamp(abs(x/r));depth=(b-y)*.53
 return y+(3.0*sin(t*pi)**2)*exp(-((z-339)/34)**2)+depth*(1-sqrt(max(0,1-t**2.39)))-n*exp(-((x/11.5)**2))
def facial(x,z,gap=0):return (K(x),surface(x,z)-gap,H(z))
X=[0,.062,.12,.2,.29,.4,.53,.64,.74,.825,.9,.96,.99,1]
QX=X+[cos(i*pi/14) for i in range(1,8)]
QX=[-t for t in QX[:0:-1]]+QX[:-1]
N=len(QX)
def fpos(i,j):
 z,r,y,b,n=profiles[j];t=QX[i];x=t*r;back=abs(i-N//2)>len(X)-1
 by=y+(b-y)*.53+(b-y)*.47*sqrt(max(0,1-t*t))
 # sloping mandibular angle towards the ear
 h=H(z)-smooth((z-342)/60)*smooth((abs(i-N//2)-9)/10)*4
 return V((K(x),by if back else surface(x,z),h))
def fuv(i,j):
 z,r,y,b,n=profiles[j];x=r*QX[i%N];k=abs(i-N//2)
 if k>=len(X):x=sgn(i-N//2)*(r+(k-len(X)+1)*12)
 return ht.uv(x,z)
rows=closedgrid(F,[[fpos(i,j) for i in range(N)] for j in range(len(profiles))],'head',ht.name,.41,fuv,caps=(True,'86422e'))
# Eye patches ride the cheek surface. Local shapes pull lashes down, and shift iris columns.
eye=Art('amber',396,192,'fff8e4',[0,0,60,21]).bg('23151b',(0.11,'49282a'),(.42,'b6a796'),(.66,'fff8e9'),'fffdf0')
eye.ell(26,9,11.2,13,'201115')
eye.ell(26,9,9.3,11.2,eye.grad('251114',(.56,'6e2a09'),(.78,'d57518'),'ffb43b'))
eye.ell(26,8,4.7,7.1,'200f14')
eye.path('M19 12 L21 15 24 17 29 17 33 12 32 16 29 18 23 18Z','ffc047')
eye.ell(22.5,8.6,2.2,2.3,'fff9d9');eye.ell(30.5,14,.82,.8,'ffdd7e')
eye.path('M0 0 L60 0 60 21 55 12 C44 4 18 4 9 10 L0 19Z','1c1118')
eye.path('M0 0 L60 0 60 8 C43 4 15 3 0 14Z','301c21')
eye.path('M0 18 C20 21 35 21 50 18 L60 0 60 21 0 21Z','49251f')
eye.line('M11 20 C25 21 42 20 55 18','502820',1.4)
@both
def lids(s,sf):
 cols=[0,5,11,15,21,27,33,38,42,49,54,58,60]
 layers=[0,.25,.52,.8,1];rows=[]
 for t in layers:
  r=[]
  for k in cols:
   u=k/60;x=17.9+k*1.025
   top=interp(u,[(0,254),(.12,246),(.32,242),(.55,240),(.72,240),(.87,242),(1,246)])
   bottom=interp(u,[(0,254.5),(.14,255),(.44,256),(.73,255),(.89,251),(1,246.6)])
   z=lerp(top-1.3,bottom+.34,t);idx=F.v(facial(s*x,z,.35),'head')
   closed=254-7*u+4*sin(pi*u)
   F.key('Blink'+sf,idx,facial(s*x,closed+min(.25,t)*9+.002*t,.39-.085*t))
   for d,lab in [(1,'Look left'),(-1,'Look right')]:
    dx=d*s*7.8*min(1,u/.26,(1-u)/.37)
    F.key(lab,idx,facial(s*(x+dx),z-.11*dx,.30))
   r.append(idx)
  rows.append(r)
 F.patch(rows,eye.name,lambda i,j:(cols[i]/60,layers[j]),flip=s<0,out=False)
mouth=Art('mouth',368,112,'391825').bg('311221',(.28,'29181b'),(.62,'3b1c22'),(.69,'b05b5f'),'c77669')
mouth.path('M0 0 L1 0 1 .08 C.78 .17 .21 .17 0 .05Z','fff3da')
liprows=[]
for t in [0,.20,.55,.85,1]:
 r=[]
 for x in [-38,-36,-32,-23,-11,0,11,23,32,36,38]:
  u=abs(x)/38;z=338.2-.43*sin(pi*u)-2.8*smooth((u-.75)/.25)
  idx=F.v(facial(x,z+(t-.5)*(2.2+1.27*u),.28),'head')
  F.key('Ah',idx,facial(x*.88,z+(t-.2)*(1.9+21*(1-u*u)),.3))
  F.key('Smile',idx,facial(x*1.13,z-7*u*u+(t-.5)*(2.1+2*(1-u*u)),.29))
  r.append(idx)
 liprows.append(r)
F.patch(liprows,mouth.name,lambda i,j:(i/10,[0,.2,.55,.85,1][j]))
# Ears with cupped concha, outer helix and warm shadows
ear=Art('ear',192,256,skin,[-1,-1,1,1]).bg('f6b17f',skin,'ffc796')
ear.path('M-.92 .72 C-.82 -.57 .02 -1.2 .53 -.76 C.83 -.5 .86 -.1 .68 .2 C.65 -.15 .53 -.45 .27 -.42 L-.3 -.15 C.24 .01 .28 .38 -.2 .44 L-.58 .56Z','b06748')
ear.path('M-.68 .54 C-.2 .22 .11 .07 -.23 -.09 C.22 -.14 .48 .31 -.28 .51Z','8a4938')
ear.path('M-.52 -.17 C-.27 -.44 -.1 -.69 .15 -.63 L.39 -.44 .03 -.45Z','6f372d')
ear.line('M-.89 .71 C-.59 -.61 .21 -1.08 .44 -.68','682e25',.083)
ear.line('M-.81 .63 C.02 .45 .17 .16 -.19 -.1','.0'.replace('.0','833c30'),.06)
ear.line('M.21 .52 C.47 .37 .67 .08 .63 -.03','ce8256',.08)
@both
def ears(s,sf):
 pts=[];rs=[.11,.41,.68,.83,1,.86,.32]
 for j,r in enumerate(rs):
  line=[]
  for i in range(12):
   a=i/12*pi*2;u=sin(a)*r;v=-cos(a)*r
   line.append((s*K(101+u*17.9-v*6.6-[0,-1,-2.9,-3.5,-1,1.3,2][j]*2.6),-3+6.04*u-2.7*v+[0,-1,-2.9,-3.5,-1,1.3,2][j]*.73,H(285+v*37)))
  pts.append(line)
 closedgrid(F,pts,'head',ear.name,.31,lambda i,j:((sin(i/12*pi*2)*rs[j]+1)/2,(-cos(i/12*pi*2)*rs[j]+1)/2),s>0)
# neck sculpted to flare at the clavicle
neck=Art('neck',560,240,skin,[-1,79,1,150]).bg('985137',(.25,'e5986b'),(.54,'ffbf93'),(.74,'ffc49b'),'ffc79e')
neck.path('M-.44 80 L.48 80 .25 104 .105 109 .02 117 -.006 117 -.11 108 -.25 104Z','bd7255')
neck.path('M-.28 81 L.28 81 .25 96 .07 107 .04 109 -.045 109 -.08 107 -.25 96Z','7e402e')
for s in [-1,1]:
 neck.c.save();neck.c.scale(s,1)
 neck.path('M.057 134 L.14 104 .08 126 .10 130Z M.14 126 L.165 116 .16 125 .25 130Z M.31 121 L.43 97 .28 118 .21 128Z','b96c4d')
 neck.path('M.008 133 L.066 129 .22 129 .26 130 .058 130Z','965137')
 neck.c.restore()
neckrows=[(81,12,14,0,-4),(87,17.3,19,0,-4),(96,18.5,21,0,-4),(106,18.9,21.4,0,-4),(115,19.4,22,0,-3),(122,23,24,0,-2),(128,31,29,0,-3),(134,34,32,0,-4),(145,38,35,0,-4)]
neckw=lambda z:seq(z,[(84,'head'),(99,'neck'),(113,'neck'),(132,'chest')])
neckrows=neckrows[:5]+[(120,20,22.2,0,-3.5),(122,21,23,0,-4),(124,24,26,0,-5)]
def nshape(p,a,j):
 if j>4:p.z+=[4.6,8.8,12.3][j-5]*max(0,cos(a))**1.8
 return p
loft(F,neckrows,20,lambda p,i,j:neckw(p[2]),neck.name,.38,caps=(False,False),transform=nshape,uv=lambda i,j:neck.uv(i/10-1,neckrows[j][0]+(max(0,cos((i/10-1)*pi))**1.8*[0,0,0,0,0,4.6,8.8,12.3][j])))
read('hair')
