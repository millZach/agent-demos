# A single skin surface from each rolled cuff through the thenar eminence and fingers.
Atex=Chart((725,782,399,655),(-180,-97,180,2),SKIN)
Atex.gradient((0,-90,0,5),'e8a17e','fdc29a','ffc69f','fac098')
Atex.shape(SK4,(-184,-104),(184,-104),(184,-72),(140,-74),(147,-68),(99,-75),(36,-74),(-14,-71),(-67,-74),(-108,-70),(-145,-74),(-184,-73))
Atex.shape(SK3,(-187,-74),(-108,-73),(-75,-75),(-17,-72),(30,-74),(126,-74),(186,-76),(184,-71),(140,-70),(92,-71),(44,-71),(-4,-68),(-52,-70),(-61,-66),(-118,-69),(-181,-70))
Atex.shape('df9772',(-108,-76),(-75,-46),(-87,-54),(-67,-39),(-94,-56),(-108,-34),(-86,-4),(-127,-45))
Atex.shape('da936f',(-52,-72),(-35,-52,-28,-48),(-45,-72))
Atex.shape('e1a17f',(10,-72),(24,-52),(17,-69))
Atex.shape('d78e6e',(-67,-32),(-52,-2),(-45,2),(-34,3),(-50,-2))
Atex.shape('e4a37d',(129,-70),(153,-43),(147,-54),(157,-48),(135,-71))
Atex.shape('d89473',(113,-35),(132,-15),(139,-6),(128,-23))
Atex.shape(SK3,(-158,-62),(-147,-51),(-146,-39),(-136,-21),(-147,-32))
Atex.shape(SK3,(-59,-10),(-24,-4),(40,-1),(-25,-3))
Atex.shape(SK3,(-20,-1),(-1,-.5),(15,1),(-33,.2))
Atex.shape('cc8062',(-112,-72),(-96,-62),(-90,-54),(-79,-48),(-87,-29),(-66,-6),(-75,-3),(-105,-36))
Atex.shape('ffdbb5',(60,-63),(71,-56),(75,-38),(71,-42))
Ptex=Chart((1145,779,595,514),(0,0,20,47),SKIN)
Ptex.gradient((0,0,0,46),'fac098','fec59d','fdc197','f3ae88')
Ptex.shape('df9975',(-.5,4),(1.2,.2),(.5,5),(.77,17),(1.17,27),(1,19),(2.09,32),(1.54,29),(2.29,35),(.2,31))
Ptex.shape('c47958',(2.2,8),(2.8,16,3.8,21),(5.9,25),(6.8,22),(8.5,18),(8,26),(6,29),(4,28),(2.91,24),(2.2,13))
Ptex.shape('b86851',(2.71,13.8),(3.3,19.7,4.74,22.8,6.3,23.9),(7.1,23),(6.28,24.9),(4.4,23.3,3.4,21.3,2.71,13.8))
Ptex.shape('e1a181',(1.18,24),(3.35,26),(5.24,27),(4,26),(5.9,30),(6.8,31),(3.8,31.6),(2.6,29.5))
Ptex.shape('b86c50',(.72,28),(4.82,32),(7.4,33.3),(5.7,33.1),(2.9,31))
Ptex.shape('ffceaa',(3,8),(3.8,11),(4,14),(4.3,18),(3.4,15))
Ptex.shape('db936f',(1.16,2),(1.76,4),(3.29,2),(2.19,2))
Ptex.shape('e1976e',(7.1,1),(6.8,4),(6.2,6.3),(6.1,8.6),(7.4,4))
Ptex.shape('db916d',(18.8,3),(18.1,17),(18.4,22),(18.5,17))
for i in range(4):
 x=i*2+1
 Ptex.shape('dc936f',(x-.8,40),(x-.41,36),(x-.28,39),(x+.23,38),(x+.65,40),(x+.13,39.6),(x-.31,40))
 Ptex.shape('be7658',(x-.8,43),(x-.19,42.2),(x+.6,43.3),(x+.16,42.9))
 x=18-x
 Ptex.shape('e9a47d',(x-.77,40),(x-.59,36),(x-.01,33),(x+.25,34),(x-.25,34),(x-.35,37))
 Ptex.shape('db8a66',(x-.01,37),(x+.27,37),(x+.53,38),(x+.6,41))
 Ptex.shape('e7a27c',(x+.37,33),(x+.68,27),(x+(15-x)*.35,7),(x+.23,24))
 Ptex.shape('ffcfaa',(x-.4,33.5),(x-.08,30),(x+.17,32),(x+.11,34.4),(x-.31,34.7))
 Ptex.shape('efb18b',(x-.45,41),(x-.22,42),(x+.53,41),(x+.18,42.56),(x-.14,42))
Dtex=Chart((1760,778,273,653),(0,0,8,100),SK2)
Dtex.gradient((0,0,0,100),'f5b089','fec49b','ffc69f','ffc39b','f8b58c')
for t in [42,72]:
 Dtex.shape('de926f',(.28,t+3),(1.45,t-.8),(2.24,t-.67),(3.3,t+1),(2.69,t),(1.74,t+1))
 Dtex.shape('ce8764',(1.3,t+3),(2.28,t+1.4),(2.92,t+2.25),(2.08,t+2.18))
 Dtex.shape('e8a67f',(4.56,t-5),(5.3,t+1),(5.03,t+2),(5.27,t+6),(4.66,t+2))
 Dtex.shape('d9926e',(5.3,t-1),(5.56,t-2),(6.41,t-2.2),(6.65,t-1),(5.85,t-1.27))
 Dtex.shape('ffdaa9',(5.5,t-3),(6,t-6),(6.65,t-3),(5.97,t-3.7))
Dtex.shape('efac85',(.24,0),(.57,23),(.67,35),(.71,24),(1.14,3))
Dtex.shape('dc936f',(.1,67),(.88,94),(.13,101),(-.2,100))
# Short tapered shadows on the underside of the digits
Dtex.shape('d59372',(-.1,1),(.58,0),(.82,11),(.61,38),(.82,44),(.62,60),(.73,72),(.49,88),(1.14,97),(.18,102),(-.1,101))
Dtex.shape('e59774',(3.93,3),(4.24,24),(3.99,39),(4.09,45),(3.95,48),(3.58,32))
Dtex.shape('eca77e',(7.35,46),(7.9,38),(8.1,21),(8.1,98),(7.76,87))
Dtex.shape('ffdbb5',(1.4,85),(1.72,82),(2.72,83),(2.14,84))
# Shaped, recessed nail beds on the dorsal arc
Dtex.shape('c17a5e',(4.91,92),(4.86,82,5.03,78.6,6,78.6),(6.95,78.6,7.04,81,7.09,88),(7,95),(6.75,97.3,5.2,97.3,5,95))
Dtex.shape('ffceaf',(5.02,92),(4.96,82,5.22,79.65,6,79.65),(6.85,79.65,6.95,82,6.94,93),(6.93,97,5,97,5.02,92))
Dtex.shape('f5b092',(5.03,86),(5.01,80,5.65,79.8,6,79.8),(6.8,79.8,6.96,81,6.91,88),(6.74,83,5.9,81.4,5.03,86))
Dtex.shape('ffdebe',(5.15,92),(5.58,93,6.83,92,6.9,90),(6.89,94.4),(6.19,96.2,5.42,95,5.15,94))
Dtex.oval('ffefce',5.53,86,.13,2.55)
# The sheet's hand is canted outward, palm open towards the camera.
B0=V(149,-4,312)
H=unit(V(.46,-.065,.89));U=unit(np.cross(V(0,1,0),H));D=unit(np.cross(H,U))
M=np.column_stack((U,D,H))
def hp(x,v,d):return B0+(M@V(x,v,d))*(1+.062*ss(0,22,d))
fingerdata={}
def hbone(n,a,b,par):return sidebone(n,hp(*a),hp(*b),par)
for s,suf in [(1,'.L'),(-1,'.R')]:
 start('Hands and forearms',s)
 fore='Forearm'+suf;upper='UpperArm'+suf
 hand=hbone('Hand',(0,0,0),(0,0,37),fore)
 aa=np.linspace(-.5*pi,.5*pi,11)[1:-1]
 angles=np.r_[aa,pi*.5,pi+aa,-.5*pi]
 # forearm broad at the extensors, gently stepped ulna
 fa=[(-104,16.8,16.9,1.3),(-96,18.1,17.4,1),(-87,18,18.3,.32),(-80,18.5,18.7,0),(-72,18.8,18.6,.3),(-62,18.4,17.6,.68),(-51,17.2,16.2,1.03),(-36,14.4,13.8,.5),(-20,11.85,11.5,0),(-10,10.7,9.6,0),(-5,10.6,9.3,0),(-2.2,10.8,9.4,0),(0,10.7,9,0)]
 rings=[]
 for i,(d,r,b,off) in enumerate(fa):
  row=[]
  w=sequence(d,(-108,upper),(-86,fore),(-9,fore),(7,hand))
  for j,a in enumerate(angles):
   u=r*sin(a)+off
   v=-b*cos(a)+ss(-18,-90,d)*6.1
   v+=ss(-23,-1,d)*(.5*cos(5*a)+.31*sin(4*a))
   row.append(vert(hp(u,v,d),w,.47))
  rings.append(row)
  if i:
   def at(j):
    a=(j-4)*18
    if a>=180:a-=360
    return [Atex(a,fa[i-1][0]+6*ss(-32,-63,fa[i-1][0])),Atex(a,d+6*ss(-32,-63,d)),Atex(a+18,d+6*ss(-32,-63,d)),Atex(a+18,fa[i-1][0]+6*ss(-32,-63,fa[i-1][0]))]
   join(rings[i-1],row,at)
 cap(rings[0],SK4)
 # Eight palm spans, two per ray, with shallow arch and fuller radial pad
 dist=[0,4,9,16.5,24,30,34.5,39]
 palm=[rings[-1]]
 arcY=[-1.15,-.17,.92,1.66,2.02,2.12,1.77,1.14,.45]
 ds=[34.9,35.5,38.4,39.3,40,40.5,40.2,39.1,38.7]
 kn=[-15.22,-11.97,-8.39,-4.35,-.4,3.8,8.03,12.07,15.97]
 for i,d in enumerate(dist[1:],1):
  row=[]
  for j in range(20):
   k=min(8,j,18-j) if j<19 else 0
   L=ss(0,36,d)
   u=mix(10.8*sin(aa[k]),kn[k],ss(0,30,d))
   v=mix(0,arcY[k],L)
   u+=ss(.04,.6,k/8)*2.23*exp(-((d-15.5)/6.9)**2)
   if j==9 or j==19:
    u+=(1 if j==9 else -1)*mix(1.27,.57,L);v-=.4
   elif j<=8:
    v-=mix(8.19*cos(aa[k])**.74,4.04 if k%2 else 3.37,L)
    v-=2.5*exp(-((d-15)/10)**2)*exp(-((k-6)/2.35)**2)
    v-=1.27*exp(-((d-20)/12)**2)*exp(-((k-1)/1.7)**2)
    v+=1.5*exp(-((k-3.5)/2)**2)*exp(-((d-23)/8)**2)
   else:
    v+=mix(8.73*cos(aa[k])**.61,4.55 if k%2 else 3.51,L)
    v+=.35*(k%2)*exp(-((d-30)/8)**2)
   h=d+(ds[k]-39)*ss(12,39,d)
   if j==19:h+=.3
   row.append(vert(hp(u,v,h),blend(fore,hand,ss(-9,7,d)),.43))
  palm.append(row)
  for j in range(20):
   if 3<=i<=4 and j in (7,8):continue
   k=(j+1)%20
   face([palm[-2][j],row[j],row[k],palm[-2][k]],mapped(lambda a,b:Ptex(b,dist[a]*1.12))(i-1,j))
 # metacarpal wedges and web forks
 tips=palm[-1]
 bases=[tips[19]]+[vert(hp(kn[j],arcY[j]-.38,ds[j]+3.65),hand,.3) for j in (2,4,6)]+[tips[9]]
 for jj in range(1,4):
  weights[bases[jj]]={hand:.36,['Pinky','Ring','Middle'][jj-1]+'.01'+suf:.32,['Ring','Middle','Index'][jj-1]+'.01'+suf:.32}
 for jj in (0,4):weights[bases[jj]]=blend(hand,('Index' if jj else 'Pinky')+'.01'+suf,.47)
 for f,(name,L,spread,rx) in enumerate([('Pinky',31,-.172,3.31),('Ring',38,-.065,3.72),('Middle',41,.031,3.94),('Index',37.4,.149,3.91)]):
  k=2*f+1
  # phalange proportions, an individually canted plane of flexion
  phi=spread
  V0=V(kn[k],arcY[k]-.07,ds[k]-.25)
  R=V(cos(phi),0,-sin(phi));F=V(0,1,0);Z=V(sin(phi),0,cos(phi))
  fingers=[]
  def axis(a):return Z*cos(a)-F*sin(a)
  angs=[rad(1.2),rad(3.8),rad(8.5)]
  p=.43*L;q=.72*L
  centers=[V0,V0+axis(angs[0])*p]
  centers.extend([centers[-1]+axis(angs[1])*(q-p)])
  centers.append(centers[-1]+axis(angs[2])*(L-q))
  for t,(a,b) in enumerate(zip(centers,centers[1:])):
   fingers.append(hbone(name+'.0'+str(t+1),a,b,fingers[-1] if t else hand))
  if s==1:fingerdata[name]=(phi,centers,angs)
  rr=[bases[f],tips[k-1],tips[k],tips[k+1],bases[f+1],tips[17-k],tips[18-k],tips[19-k]]
  for kk in [k,18-k]:weights[tips[kk]]=blend(hand,fingers[0],.495)
  for jj in (k-1,k+1,17-k,19-k):weights[tips[jj]]=blend(weights[tips[jj]],fingers[0],.263)
  # blend MCP knuckle poles less than web, to permit splay
  prev=0
  for t,(h,fat) in enumerate([(6.25,.98),(p-2.66,.92),(p,1),(p+2.35,.94),((p+q)*.5,.865),(q-1.91,.89),(q,.908),(q+1.69,.852),(L-4.24,.845),(L-2.27,.795),(L-1.03,.62),(L-.18,.325)]):
   a=0 if h<=p else 1 if h<=q else 2
   C=centers[a]+axis(angs[a])*(h-[0,p,q][a])
   w=blend(hand,fingers[0],sat((h+5.8)/12)) if h<7 else blend(fingers[0],fingers[1],sat((h-p)/10.9+.5)) if h<(p+q)/2 else blend(fingers[1],fingers[2],sat((h-q)/7.9+.5))
   row=[]
   for j,th in enumerate(np.arange(8)*pi/4-pi/2):
    x=signpow(sin(th),.84);v=-signpow(cos(th),.89)
    if j in [0,4] and t<=1:x*=.919
    if t>=8 and j in (5,6,7):v=.78 if j==6 else .704
    if j==6 and t in [2,6]:v+=.125
    if j in (1,2,3) and t in [1,2,3]:v*=.9 if t!=2 else .82
    g=C+rx*fat*(R*x+v*(F*cos(angs[a])+Z*sin(angs[a]))*1.04)
    row.append(vert(hp(*g),w,.311 if t<10 else .266))
   join(rr,row,mapped(lambda i,j:Dtex(j,[prev,h][i]*100/L)) if False else lambda j:mapped(lambda i,b:Dtex(b,[prev,h][i]*100/L))(0,j))
   rr=row;prev=h
  cap(rr,'f7b48c',True)
 # Thumb is grown directly out of the thenar side wall.
 tb=[V(8,-2.45,11),V(18.56,-8.31,21.99),V(23.64,-9.4,32.38),V(27.82,-9.6,42.37)]
 if s==1:fingerdata['Thumb']=tb
 tbones=[hbone('Thumb.01',tb[0],tb[1],hand)]
 for i in (1,2):tbones.append(hbone('Thumb.0'+str(i+1),tb[i],tb[i+1],tbones[-1]))
 rr=[palm[k][j] for k,j in [(2,7),(2,8),(2,9),(3,9),(4,9),(4,8),(4,7),(3,7)]]
 for j,i in enumerate(rr):
  weights[i]=blend(hand,tbones[0],[.14,.27,.37,.73,.5,.26,.19,.35][j])
 prev=0
 for t,(pos,r,texH) in enumerate([(.865,4.63,9),(1.033,4.56,20),(1.22,4.42,30),(1.52,4.18,39),(1.8,4.28,47),(2,4.37,53),(2.18,4.01,60),(2.44,3.96,72),(2.61,3.96,79),(2.8,3.51,89),(2.94,2.57,96),(3,1.28,99)]):
  a=min(int(pos),2)
  C=mix(tb[a],tb[a+1],pos-a)
  Z=unit(tb[a+1]-tb[a]);R=unit(np.cross(V(-.6,.2,1),Z));F=unit(np.cross(Z,R))
  w=blend(tbones[0],tbones[1],sat((pos-.6)/.85)) if pos<1.46 else blend(tbones[1],tbones[2],sat((pos-1.66)/.73))
  row=[]
  for j,th in enumerate(np.arange(8)*pi/4-pi/4):
   x=signpow(sin(th),.9);v=-signpow(cos(th),.89)
   if j==2 and pos>2.4:x=.87
   pt=C+(R*x+F*v)*r
   if t==0:pt=mix(M.T@(sv(rr[j])-B0)/1.049,pt,.68)
   row.append(vert(hp(*pt),w,.38))
  join(rr,row,lambda j:mapped(lambda i,b:Dtex((j+4)%8+(b-j),[prev,texH][i]))(0,j))
  rr=row;prev=texH
 cap(rr,'f5b38b',True)
with open('hand.pkl','wb') as fp:
 data={k:([list(map(float,i)) for i in v] if k=='Thumb' else (float(v[0]),[list(map(float,p)) for p in v[1]],list(map(float,v[2])))) for k,v in fingerdata.items()}
 pickle.dump((M.tolist(),data),fp)

