# Facial stations measured in the larger portrait, profile depths in the side elevation.
def H(v):return 59.45+(v-168)*.254
def skinpaint(u,v,x,z,k,Y,Z):
 # x = signed portrait abscissa, z = height in portrait, k = angle past temple
 d=abs(x);s=np.sign(x);v=z
 rim=lerp(v,[(28,5),(68,7),(71,27),(80,43),(100,60),(125,72),(160,84),(194,94),(220,86),(250,81),(280,77),(300,74),(320,63),(335,46),(350,19),(365,60),(380,63),(400,58),(415,30),(480,20)])
 # extend the last skin pixels smoothly under hair
 f=np.maximum(5,rim-3)
 xs=np.minimum(d,f)+np.maximum(0,d-f)*.15
 xs=np.where(xs>f+2,f+1+sin(xs-f),xs)
 zs=np.where((v>346)&(v<361),346+(v-346)*.93,np.maximum(v,72))
 c=sample(1485.5+xs*s,zs)
 c+=.32*(c-sample(1485.5+xs*s,zs,smooth))
 # avoid the shadow of a painted iris appearing on the closed upper lid
 arc=171.5-2.1*clip((d-24)/46,0,1)-.95*s-(8.1+1.16*clip((d-24)/46,0,1))*np.maximum(0,sin(pi*clip((d-24)/46,0,1)))**.78
 eyelid=ga(d,46,16.)*ga(zs-arc,-1.57,3.1)
 c=blend(c,V(156,103,73)+multi(xs,zs)[...,None],.63*eyelid)
 c=tint(c,1-.08*ga(v,97,45)-.09*ga(v,165,19)*ga(d,51,26))
 inset=sm(d,f-9,f+12)*sm(v,355,315)+sm(k,0,4)
 alt=sample(1485.5+s*(64+8*sin(x*.1)),200+np.mod(v*1.4,85))
 c=blend(c,tint(alt,.93),clip(inset,0,1)*.7)
 c=blend(c,V(122,79,50)+multi(x,v)[...,None],sm(k,0,7)*.77)
 c=blend(c,V(126,86,60)+multi(x,v)[...,None],sm(v,74,50))
 c=blend(c,V(119,80,51)+multi(x,v)[...,None],sm(v,391,420))
 # profile contributes sideburns, jaw plane and neck without smearing the portrait
 xa=clip(Y,529,579)
 side=sample(xa,np.maximum(Z,49))
 side=side+(side-sample(xa,np.maximum(Z,49),smooth))*.34
 # high-frequency skin from the large portrait is carried over the jaw plane
 xi=1485.5+s*(62.5+11.8*sin((Y-533)*.143+sin(Z*.22)*.7))
 zi=220+22*sin(.154*(Z-74)+.09*(Y-545))
 extra=sample(xi,zi)-sample(xi,zi,smooth)
 side+=tint(extra,.68*sm(Y,531,544)*sm(Y,566,555)*ga(Z,78,20))
 side=blend(side,V(122,74,45),sm(Y,551,555)*sm(Z,83,73)*.87)
 q=np.maximum(sm(d,68,98)*.93,sm(k,0,2))
 q=np.maximum(q,sm(Y,531,545)*sm(Z,50,67)*sm(Z,106,93)*.96)
 q=np.maximum(q,sm(z,354,380)*sm(d,19,63))
 side=blend(side,V(135,89,59)+multi(Y*2.9,Z*3.7)[...,None],sm(lum(side),166,202)*sm(Z,85,98))
 side=blend(side,V(151,98,70)+tint(extra,.75),sm(Y,558,548)*sm(Z,79,88)*.36)
 c=blend(c,side,q*sm(Z,38,54)*sm(Z,109,94))
 c+=multi(Y*5,Z*4)[...,None]*ga(d,91,16)[...,None]*.88
 c=blend(c,V(155,100,69)+multi(Y*2,Z*2)[...,None],q*ga(Z,87,7)*.29)
 c=blend(c,V(140,91,56)+multi(Y*3,Z*3)[...,None],sm(Z,91,105)*sm(Y,537,557))
 c=blend(c,V(122,82,56),sm(Y,562,591)*.84)
 c+=tint(extra,sm(Y,528,540)*sm(Y,559,550)*ga(Z,93,10)*.76)
 return c+.2+multi(Y*3,Z*3)[...,None]*q[...,None]*.84
def skinw(x,y,h):
 return chain(h,[(94,'Head'),(100,'Head'),(108,'Neck'),(120,'Chest')])
obj('01  •  Portrait',skinw)
# nose, brow shelves, infraorbital rim, alar lobes, cheeks, jowls, chin
# z | x= 0  8  15  23  30  38  46  57  68  80  91  100   width, y at side, rear
depths=[
[24, 554,554,554,554,554,554,554,554,554,554,554,554, 3,554,557],
[38,535,535,536,537,538,539,540,541,542,543,545,549,62,554,581],
[56,530,530,530,530,531,532,533,536,539,542,546,550,84,555,588],
[72,527,527,527,527,527,528,530,533,536,540,545,550,92,555,592],
[93,524,524,524,524,524,525,527,529,532,537,543,550,97,555,594],
[117,521.8,522,522,522,522,522.4,523.2,525,528,534,541,550,100,555,595],
[133,521,521,521,521,520.9,521,521.5,523,526,532,540,550,102,555,595],
[146,519.8,520,520.7,521.2,521.7,522,522.4,524.2,527.6,533.5,540,550,102,555,595],
[153,520.8,521.2,523,525.4,525,525,525.4,526.6,529,534,540,550,102,555,595],
[160,521.3,522.6,525.3,528,527.4,526,525.7,527.7,531.5,535,541,550,102,555,595],
[169,520,521.7,525.8,528.5,528.7,527.3,526.2,528.3,532,534,540,550,102,555,595],
[179,517.2,519.4,524.1,527.6,529,528,527,528.5,530,532.5,539,550,102,555,595],
[190,514.5,516.7,522,526,527.1,526.8,526.2,526.4,527,530,536,548,103,554,594],
[202,513.1,514.2,520,523.8,525.5,525,524.6,524.3,525.3,528,535,548,104,554,593],
[213,510.7,511.8,516,520,523.7,522.8,523,523.6,525.2,529,536,548,103,554,592],
[221,509.4,510.1,514,517.2,523,522,522.7,524.6,526,531.3,538,549,101,555,590],
[228,509.7,510,514.4,516.3,522.4,522.4,523,525.5,528,533,540,550,99,555,589],
[233,510.8,511.8,516,517.7,523.3,522.6,523.7,526.2,530,535,541,550,97,555,588],
[238,513.4,514,520,521,522.9,523.5,524.5,527.2,531.7,536.4,542,550,95,555,587],
[243,516.6,517.2,518.5,520.1,521.2,523.4,525,528,532.4,537,542.6,550,93,555,586],
[248,517.8,517.8,518.4,519.8,521.3,522.1,524.3,528.5,533.5,538,543,550,92,555,585],
[257,517.5,517.2,517.8,519,520,521.8,524,529,534.4,539,543,550,90,555,584],
[266,516.9,516.7,517.4,518.6,520,522,525,529.7,534.8,539,544,550,89,555,583],
[272,517.1,517.2,517.8,519,520.8,522.8,525.8,530.4,535,539,544,550,88,555,582],
[275,518.2,518.3,518.6,519.5,521,523,526,531,535,539,544,550,87,555,581],
[281,516.9,517.1,517.6,518.7,520.3,522,526,531,535,539,544,550,86,555,580],
[288,517.5,517.6,518.2,519.4,521,523.2,527,532,535,539,544,550,86,555,579],
[298,519,518.9,519.6,520.5,522.6,525.2,529,533.5,536,540,544,550,84,555,578],
[311,518.2,518.4,519,520.3,522.8,526.2,530,533.5,537,541,545,550,79,555,577],
[322,517.1,517.2,518,520,523.5,527,531,534,538,542,546,550,72,555,576],
[332,517.8,518.3,519,520.6,523,527.6,531,535,539,542,546,550,60,555,575],
[341,519.2,519.6,520.5,522,524.8,529.6,533,536,539,542,546,550,52,555,575],
[348,523,523.4,524,526,529,532,535,538,540,543,547,550,53,555,575],
[354,531,531,532,533,535,538,541,544,546,548,551,553,59,555,575],
[365,537,537.3,538,539,540,542,544,546,548,550,552,554,63,556,575],
[392,540,540,541,541,542,543,544,546,548,550,553,556,68,558,578],
[422,541,541,542,542,542,543,544,546,548,551,555,560,74,563,583],
[460,542,542,542,543,544,545,547,550,553,556,560,564,89,569,594]]
D=it.PchipInterpolator(A(depths)[:,0],A(depths)[:,1:])
xx=[0,4,8,11,15,18,21,24,27,30,34,38,42,46,50,54,58,62,66,70,75,80,85,90,94,98,100,101,102]
rows=[24,38,56,72,84,94,101,110,116,123,130,137,141,146,150,154,157,160,163,166,168,171,174,178,182,187,193,200,207,213,218,223,228,231,234,237,240,243,248,254,260,265,269,272,274,275,277,280,284,290,298,306,314,322,328,334,340,345,349,354,360,368,384,400,415,434,460]
ue,le=rows.index(168),rows.index(171)
um,lm=rows.index(274),rows.index(275)
def eyelines(x,s):
 q=clip((x-24)/46,0,1);t=sin(q*pi)**.78;tilt=(1 if s>0 else -1)
 m=171.5-2.1*q-.95*tilt
 return m-t*(8.1+1.16*q),m+t*4.19
def eyey(x,v,s):
 return 532.6+.084*(x-46)-.244*sqrt(max(.05,29**2-(x-46)**2-(v-167.4+s)**2))
def lips(x):
 return 274.8-1.78*ga(x,23,12)-2.9*ga(x,43,7)
def headpt(j,i,s):
 v=rows[j];a=D(v);wid,ya,back=a[-3:]
 wid+=9*ga(v,337,18)
 if i>=len(xx)-1:
  k=i-len(xx)+1;ang=pi*.5*k/6
  x=wid*cos(ang);y=ya+(back-ya)*sin(ang)-8*sm(v,132,42)*sin(ang)
  h=H(v)-sm(v,267,355)*(1-sm(v,355,421))*(8.65+5*sin(ang))
  return [s*x*.255,y,h+6*sm(v,83,36)*sin(ang)],[s*wid,v,k+1]
 d=xx[i];t=d/102;norm=d*min(1,wid/102)
 x=d*min(1,wid/102)
 if 60<v<355:x=mix(x,d+(wid-102)*t**3,sm(v,60,100)*sm(v,338,265))
 z=v
 # Rings surround slanted almond openings, gathering at the canthi.
 if 146<=v<=193:
  u,l=eyelines(d,s)
  if j<=ue:b=u-168;f=(v-146)/22
  else:b=l-171;f=(193-v)/22
  z+=b*f*sm(d,12,24)*sm(d,84,70)
 if 257<v<=298:
  q=sm(d,55,43)
  if j<=um:z+=(lips(d)-274.48)*q*(v-257)/17
  else:z+=(lips(d)-274.52)*q*(298-v)/23
 if d==24 or d==70:
  if j in (ue,le):z=np.mean(eyelines(d,s))
 if d==46 and j in (um,lm):z=lips(d)
 # maintain the curvature of the chin and mandibular angle as it joins the neck
 if v>267:z-=sm(v,267,355)*(1-sm(v,355,421))*(34*t**2.32)
 a=D(v)
 dist=d
 y=np.interp(dist,[0,8,15,23,30,38,46,57,68,80,91,100,102],a[:-3].tolist()+[ya])
 if 146<=v<=193 and 17<=d<=80:
  q=sm(d,17,24)*sm(d,78,70)
  e=eyey(d,z,s);depth=abs(j-(ue if j<=ue else le))
  edge=[.25,.68,.9,.15,-.72,.5][min(5,depth)]
  y=mix(y,e-edge,q*sm(depth,6,1))
  if (d-46)**2+(z-167.4+s)**2<29**2 and depth>=1:y=min(y,e-.24)
 # fine planes of the alae, naris, philtrum and nasolabial crease
 y+=1.28*ga(d,20,5.4)*ga(v,235.2,2.8)-.94*ga(d,26,3.8)*ga(v,228,8)
 if 200<v<265:z+=(-10*ga(d,22,10)+.6*ga(d,0,8))*ga(v,244,24)
 y+=1.05*ga(d,33+(v-230)*.46,3.8)*ga(v,253,33)
 y-=.6*ga(d,8,4)*ga(v,255,9)
 y+=.8*ga(d,53-(v-267)*.15,3)*ga(v,285,19)
 y+=.36*ga(d,52,21)*ga(v,207,15)
 y-=.64*ga(d,6,7.8)*ga(v,233,6.8)+1.18*ga(d,0,12)*ga(v,235.3,5.14)
 z+=5.45*ga(d,0,11.4)*ga(v,232,13.7)
 # rounded tip curling under toward the columella in the side elevation
 if 200<v<260 and d<24:
  y+=ga(d,0,10.8)*lerp(v,[(200,0),(207,-.18),(213,-.62),(218,-.69),(223,-.7),(228,-.46),(231,-.11),(234,.25),(237,.135),(240,0),(260,0)])
  z+=ga(d,0,10.1)*lerp(v,[(200,0),(218,-.9),(223,-.35),(228,.6),(231,1.36),(234,2.81),(237,3.16),(240,2.9),(243,2.41),(248,1.22),(260,0)])
 y+=.56*ga(d,11,3)*ga(v,133,16)
 if j in (um,lm):y+=.21*sm(d,46,0)
 if j==lm:z-=.672*sm(d,46,33)
 if j==um-1:y-=.32*ga(d,11,13)
 if v>355:y-=.95*ga(d,46,6)*ga(v,396,38)
 return [s*x*.255,y,H(z)],[s*x,z,0]
for s in (-1,1):
 ar=np.array([[headpt(j,i,s) for i in range(len(xx)+6)] for j in range(len(rows))])
 pt,coords=ar[:,:,0],ar[:,:,1]
 # soften masseter and transition into the neck
 region=sm(abs(pt[:,:,0]),12.2,18.)*sm(pt[:,:,2],65,77)*sm(pt[:,:,2],108,99)
 filt=ndi.gaussian_filter(pt,(2.4,1.32,0))
 pt=mix(pt,filt,(region*.83)[...,None])
 pt[:,:,0]+=s*ga(pt[:,:,2],92,4)*region*.47
 pt[:,:,0]+=s*ga(pt[:,:,2],101,5)*sm(abs(pt[:,:,0]),0,8)*sm(pt[:,:,1],545,526)*.79
 pt[:,:,1]+=ga(pt[:,:,2],73,4)*ga(pt[:,:,0],0,4)*.52
 pt[:,0,0]=0;pt[:,-1,0]=0
 shade=surf(np.concatenate((coords,pt[:,:,1:]),2),'Weathered skin'+sw(s),skinpaint,494,1144,False,rough=162,bump=.56)
 ids=grid(pt,shade,rev=s<0,loop=False,skip=lambda j,i:(j==ue and 24<=xx[min(i,28)]<70) or (j==um and i<13))
 for i,d in enumerate(xx):
  if 24<d<70:
   u,l=eyelines(d,s)
   for j in range(ue-4,le+4):
    dz=(l-u)*([.06,.21,.43,.64,.80][j-ue+4] if j<=ue else [-.20,-.12,-.05,-.02][j-le])
    p=pt[j,i];z0=(p[2]-H(0))/.254
    dy=eyey(d,z0+dz,s)-eyey(d,z0,s)
    shape(ids[j,i],'Blink'+sw(s),[0,dy-.36*ga(j,ue,2.8),dz*.254])
  if d<62:
   for j in range(37,62):
    p=pt[j,i];z=rows[j]
    f=sm(z,254,274)*.12 if j<=um else sm(z,355,335)*sm(z,275,292)
    if j>=lm:f=.80+.2*f
    f*=sm(d,63,18) if j<=um else sm(d,74,19)
    if j in (um,lm) and d>=46:f=.22
    delta=[0,1.35*f,4.4*f] if j>=lm else [0,-.24*f,-2.9*f]
    shape(ids[j,i],'Speak',delta)
 # Inner lip returns
 for jj in (um,lm):
  b=pt[jj,:14];g=np.stack([b,b+[0,1.45,(-.15 if jj==um else .15)],b+[0,4.3,(-.65 if jj==um else .65)]])
  mat=plain('Wine shadow',(73,33,25))
  ii=grid(g,mat,rev=(s<0)^(jj==lm),loop=False)
  for j in (1,2):
   for i,d in enumerate(xx[:14]):
    shape(ii[j,i],'Speak',cur['keys']['Speak'][int(ii[0,i])])
 # Small insets on the skin itself
 nost=plain('Nostril',(60,32,22))
 a=np.linspace(13,25,6)
 zz=237.2-3.2*sin(pi*(a-13)/12)
 pa=np.array([[np.interp(x,xx,row[:len(xx),k]) for k in range(3)] for row in [pt[34]] for x in a])
 # follow the alar rim
 for i,x in enumerate(a):
  co=pt[33:37,:,1];pa[i,1]=np.interp(x,xx,co[1,:len(xx)])-.31
 pa[:,2]=[pt[34,xx.index(21),2]+.16+.38*((x-20)/6)**2 for x in a]
 tube(pa,.22*sin(np.linspace(0,pi,6))+.015,nost,4,[0,1,0])
 # Lash edges following the actual eye seam
 edge=pt[ue,7:20]+[0,-.17,.01]
 ii=tube(edge,.21+.29*sin(np.linspace(0,pi,13)),plain('Lash line',(48,29,21)),4,[0,1,0])
 for i,row in enumerate(ii):
  for p in row:
   shape(vid(p),'Blink'+sw(s),cur['keys']['Blink'+sw(s)].get(int(ids[ue,i+7]),(0,0,0)))
 # slim lower waterline and sculpted brow silhouette
 for r in [0,1]:
  ps=pt[13-r,6:22].copy();ps[:,1]-=.37
  ps[:,2]+=.49*cos(np.linspace(0,TAU,16))-.4
  tube(ps,.055+(.37-r*.12)*sin(np.linspace(0,pi,16)),plain('Silver brow' if r else 'Brow umber',(125,106,86) if r else (74,56,42)),4,[0,1,0])
# eyes with iris, limbal ring and painted corneal reflection
def iris(u,v,x,z,n):
 z=z+1.28;r=np.hypot(x,z)*.89;theta=arctan2(z,x)
 c=V(149,122,103)-sm(r,10,26)[...,None]*V(65,58,52)
 iris=V(98,80,57)+vec(14,14,13)*(sin(theta*32+sin(r)*1.2)*.29+sin(theta*69)*.26+noise(x,z,2)*.28+.7*ga(r,5,1.5))[...,None]
 iris=blend(iris,V(46,36,29),sm(r,6.2,8.3))
 c=blend(c,iris,sm(r,8.8,7.7))
 c=blend(c,V(24,19,15),sm(r,4.6,3.35))
 c=tint(c,1-.56*sm(z,.7,-6)-.18*sm(r,9,16))
 c=blend(c,V(254,250,236),ga(x,-2.1,2.09)*ga(z,-1.4,1.49)+.65*ga(x,1.24,1.29)*ga(z,-1.3,.95))
 return c
for s in [-1,1]:
 name='Eye'+sw(s);o=V(46*.255*s,532.6,H(167.4-s))
 bone(name,o,o+[0,-6,0],'Head')
 obj('02  •  Hazel eyes',name)
 th=np.linspace(-1.21,1.21,15);ph=np.linspace(-1.14,1.14,13)[:,None]
 x,z=29*sin(th)*cos(ph),29*sin(ph)+th*0
 p=vec(x*.255*s,(-29*cos(th)*cos(ph))*.244+.084*x,z*.254)+o
 mat=surf(vec(x*s,z,0),'Hazel'+sw(s),iris,200,200,False,rough=92,bump=.04)
 grid(p,mat,rev=s<0,loop=False)
obj('03  •  Mouth interior','Head')
ball([0,526.6,88.7],[10.25,5.2,4.2],plain('Mouth',(43,17,14)),12,5)
# a curved dental strip behind the lips
for k in [-3,-2,-1,1,2,3]:
 x=np.sign(k)*([1.24,3.52,5.5][abs(k)-1])
 angle=np.arange(6)*TAU/6+pi/6
 xr=[1.31,1.16,1.07][abs(k)-1]
 tooth=[]
 for z0,size in [(85.25,.89),(86.41,1),(87.71,1),(88.07,.85)]:
  xx0=x+xr*np.sign(sin(angle))*abs(sin(angle))**.48*size
  tooth.append(vec(xx0,520.53+.082*xx0*xx0-.89*np.sign(cos(angle))*abs(cos(angle))**.59*size,z0-.18*(abs(k)-1)))
 grid(tooth,plain('Ivory',(160,127,95)),ends=True)
# auricles - sculpted bowl, rolled outer helix and lobule
for s in (-1,1):
 obj('04  •  Ears','Head')
 outline=np.array([[.6,-8.4],[4,-8],[6.6,-5],[7,-1.2],[6,2.6],[3.9,5.4],[.5,8.2],[-2.6,8.9],[-4.8,7.5],[-5.5,5],[-6,1],[-6.5,-2.5],[-6.2,-6],[-4,-8.6]])
 ear=[]
 for f,dx in [(.07,-2),(.59,-.75),(.93,.8),(1,2.35),(.9,3.14),(.73,2.79),(.58,1.41),(.43,2.33),(.28,1.32),(.15,.7),(.01,.42)]:
  y,z=outline.T*f
  ear.append(vec(s*(26.38+dx+.34*y-.14*z),562+y,73.3+z))
 def earpaint(u,v):
  c=V(157,104,68)+multi(u*56,v*72)[...,None]*1.67
  return tint(c,1+.31*ga(v,.41,.086)-.66*sm(v,.57,1)+.14*ga(u,.54,.1)+.18*ga(v,.68,.047)-.24*ga(v,.6,.063)-.21*ga(v,.76,.043)*ga(u,.89,.15)+.15*ga(v,.66+.06*cos(u*9),.029))
 grid(ear,chart('Helix',125,120,earpaint),rev=s<0,ends=True)
 ball([s*27.4,559.3,74],[1.56,1.65,1.89],plain('Tragus',(148,99,65)),7,4)

