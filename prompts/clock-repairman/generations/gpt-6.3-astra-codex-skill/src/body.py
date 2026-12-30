import hands
sides=[(1,'.L'),(-1,'.R')]
shoulder=v(73,10,172); elbow=v(112,13,227); wrist=v(179,-13,334)
hip=v(40,3,354);knee=v(64,1,505);ankle=v(83,14,689)
def mirror(p,s):return p*v(s,1,1)
bone('Root',(0,0,742),(0,0,710))
bone('Hips',(0,3,356),(0,1,306),'Root')
bone('Spine',(0,1,306),(0,0,243),'Hips')
bone('Chest',(0,0,243),(0,3,142),'Spine')
bone('Neck',(0,3,142),(0,5,98),'Chest')
bone('Head',(0,5,98),(0,2,39),'Neck')
for s,L in sides:
 bone('Clavicle'+L,v(14*s,5,150),mirror(shoulder,s),'Chest')
 bone('UpperArm'+L,mirror(shoulder,s),mirror(elbow,s),'Clavicle'+L)
 bone('Forearm'+L,mirror(elbow,s),mirror(wrist,s),'UpperArm'+L)
 bone('Twist'+L,mirror(mix(elbow,wrist,.48),s),mirror(wrist,s),'Forearm'+L)
 bone('Hand'+L,mirror(wrist,s),mirror(wrist+v(9,-9,44),s),'Twist'+L)
 bone('Thigh'+L,mirror(hip,s),mirror(knee,s),'Hips')
 bone('Shin'+L,mirror(knee,s),mirror(ankle,s),'Thigh'+L)
 bone('Foot'+L,mirror(ankle,s),mirror(v(98,-40,725),s),'Shin'+L)
 bone('Toe'+L,mirror(v(98,-40,725),s),mirror(v(107,-68,727),s),'Foot'+L)
def topW(p):
 d=p[2];a=sm((d-194)/66);b=sm((d-260)/35)
 return {'Chest':1-a,'Spine':a-b,'Hips':b}
def neckW(p):
 d=p[2];a=sm((d-97)/22);b=sm((d-116)/29)
 return {'Head':1-a,'Neck':a-b,'Chest':b}
# Tailoring stations, measured in drawing units
vest=arr([(122,22,-18,25),(127,33,-23,32),(132,42,-29,38),(139,56,-35,43),(144,59,-38,47),(154,61,-43,51),(167,63,-50,55),(184,65,-54,57),(198,65.8,-55,56),(211,65,-55,54),(230,61,-54,50),(247,57.5,-53,46),(258,55,-53,42),(266,57,-53,40),(274,55,-51,39),(285,58.8,-51,42),(294,58.5,-49,43),(305,57,-47,44),(313,56,-46,43)])
def trunk(d,t,offset=0):
 W,F,R=lin(vest,d);a=.82
 return v((W+offset)*signpow(sin(t),a),(F+R)/2-((R-F)/2+offset)*signpow(cos(t),a),d)
def surface(x,d,off=0,back=False):
 W,F,R=lin(vest,d);h=max(0,1-min(1,abs(x/W))**(2/.82))**.41
 return v(x,(F+R)/2+(1 if back else -1)*((R-F)*.5*h+off),d)
def wrapping(d,x):
 W,F,R=lin(vest,d);t=asin(signpow(x/W,1/.82))
 return t
def button(o,n,r,w):
 n=unit(n);A=unit(cross(Z,n));F=unit(cross(n,A))
 section(o,A,F,n,[(-.42*r,r*.83,r*.83),(.19*r,r,r),(.48*r,r*.88,r*.88)],['ochre','metal'],w,10,.56,('bronze',None))
 disk(o+n*.49*r,A*.9*r,F*.9*r,'stud',w,10,n,.24)
def torso():
 group('05  •  Waistcoat')
 n=32
 G=[[trunk(z,t) for t in np.linspace(-pi,pi,n,endpoint=False)] for z in vest[:,0]]
 for i,row in enumerate(G[:3]):
  for P in row:
   if P[1]<0:P[1]+=5*(1-i/2)
 def vestC(i,j,I):return [uv('vest',b/n,(G[a][b%n][2]-120)/190) for a,b in I]
 grid(G,vestC,topW,.95,True,False,('grmid','grsh'))
 for i in range(4):
  d=204.4+25.34*i;button(surface(2,d,.96),-Y,4.52,topW)
 collar()
def sleeves():
 group('08  •  Rolled sleeves')
 # local cuff coordinates point down the forearm
 for s,L in sides:
  A=mirror(shoulder,s);J=mirror(elbow,s);H=mirror(wrist,s)
  def armW(P):
   a=sm(((P-A)@unit(J-A)+28)/52);b=sm(((P-J)@unit(H-J)+21)/38)
   c=sm((abs(P[0])-28)/26)
   return {'Chest':(1-c)*(1-a),'Clavicle'+L:(1-a)*c,'UpperArm'+L:a-b,'Forearm'+L:b}
  n=16
  outer=[(54,142),(59,141),(68,144.7),(80.5,149),(90.3,157.7),(97.4,169.9),(101.7,182.4),(108.6,186.4),(110.8,194.6),(117.1,201.6),(123.6,211.2),(124.6,215.4),(130.3,218.2),(133.1,222.8),(133.6,226.6),(138.3,232.8)]
  def sleeve(P):
   G=[]
   for cx,y,d,rx,ry,ang,vv in P:
    R=mirror(v(cos(radians(ang)),0,-sin(radians(ang))),s)
    O=v(s*cx,y,d);row=[]
    for t in np.arange(n)*2*pi/n:
     p=O+R*rx*cos(t)-Y*ry*sin(t)
     if len(P)==len(outer):
      xx,zz=outer[len(G)]
      p+=sm((cos(t)+.16)/1.16)*(v(s*xx,y,zz)-O-R*rx)
     else:
      q=sm(vv/26)
      zt=sm((cos(t)+.07)/1.07)
      p+=v(-s*(.9+zt*(3.7-1.64*q)),0,1.18+zt*(6.6-4.3*q))
     row.append(p)
    G.append(row)
   return G
  P=[(38,7,159,19,23,60,2),(45,9,165,31,29,51,12),(55,11,166.1,35,33,40,22),(63,12,170.1,35.7,35,36,31),(74,12,178,34,35,39,43),(82,13,184,32,34,38,54),(87,13,190,29,32,37,58),(92,14,193,32.6,32.6,37,63),(96,14,199,32,30,40,69),(99,14,206,30,29,39,76),(106,14,213,31,30,41,86),(111,14,220,30,28,43,92),(112,14,225,27,26,40,97),(117,12,229,30,28,38,104),(120,11,233,28,27,36,110),(124,9,240,23,23,35,120)]
  def paintSleeve(i,j,I):return [uv(tileName,b/n,clamp((P[a][-1]+s*2.2*sin(b/n*pi*4)*sin(a*pi/len(G)))/high)) for a,b in I]
  tileName='sleeve';high=124
  G=sleeve(P)
  grid(G,paintSleeve,armW,.8,True,s>0,('fold','fold'))
  n=18
  P=[(115,11,232,26,25,36,0),(117.2,11,234.7,30.3,29.4,36,3),(119.5,10,238,31.2,30,37,7),(122,9,242.7,29.8,28,38,12),(123,8.5,244,28.2,27.4,38,13),(125,8,245.7,30.8,29.7,38,15),(128.7,7,250,30.7,29.1,38,22),(130.5,6.2,253,29,27,38,27),(131,6.1,254,26,24,38,29),(129,6.8,252,20.8,18.4,38,30)]
  G=sleeve(P);tileName='cuff';high=30
  def cuff(i,j,I):return 'fold' if i==8 else paintSleeve(i,j,I)
  grid(G,cuff,'Forearm'+L,.83,True,s>0,('fold','seam'))
def anatomy():
 for s,L in sides:
  group('09  •  Skin'+L)
  J=mirror(elbow,s);H=mirror(wrist,s)
  def dims(k):
   x,y,w,h=tiles[k];return [(x+4)/2048,1-(y+h-4)/2048,(w-8)/2048,(h-8)/2048]
  A=hands.build(L[1],world(H),direction(mirror(v(.185,-.25,1),s)),direction(mirror(v(-.18,-1,-.06),s)),89*S,shape=.72,finger_length=1.012,finger_width=1.045,arm_width=1.8,elbow=world(J),arm_to=.866,uv_box=dims('hand')[:3],arm_box=dims('arm'))
  restFingers(A,L)
  def inv(G):return v(G[0]/S,G[1]/S,742-G[2]/S)
  for n,(a,b,z) in A['bones'].items():
   if n[-1].isdigit():bone(n+L,inv(a),inv(b),('Hand' if n[-1]=='1' else n[:-1]+str(int(n[-1])-1))+L,direction(z))
  ids=[]
  V=A['verts']
  adjacency=collections.defaultdict(set)
  for F in A['faces']:
   for i,j in zip(F,np.roll(F,1)):
    adjacency[i].add(j);adjacency[j].add(i)
  for _ in range(4):
   V=V.copy()
   for i,G in enumerate(A['verts']):
    t=(inv(G)-H)@(J-H)/(norm(J-H)**2)
    if .05<t<.43:
     neigh=A['verts'][list(adjacency[i])]
     z=(neigh-G)@unit(arr(world(J))-world(H))
     if z.max()>0 and z.min()<0:
      mid=mix(neigh[z.argmin()],neigh[z.argmax()],-z.min()/np.ptp(z))
      V[i]=mix(G,mid,.6*sm((t-.05)/.09)*sm((.43-t)/.12))
   A['verts']=V
  # Fair the contour through the two rows of the carpus, preserving the thumb pad.
  for _ in range(3):
   V=A['verts'].copy()
   for i,G in enumerate(A['verts']):
    t=(inv(G)-H)@(J-H)/(norm(J-H)**2)
    if -.097<t<.152:
     V[i]=mix(G,A['verts'][list(adjacency[i])].mean(0),.48*sm((t+.097)/.087)*sm((.152-t)/.114))
   A['verts']=V
  refineHand(A)
  for i,G in enumerate(A['verts']):
   P=inv(G);W={k+L:w[i] for k,w in A['weights'].items() if w[i]>0}
   t=(P-H)@(J-H)/(norm(J-H)**2)
   if t>.695:
    P=mix(P,H+t*(J-H),.29*sm((t-.695)/.169))
   if 'Forearm'+L in W:
    j=W['Forearm'+L];f=sm((t-.07)/.76)
    W['Forearm'+L]=j*f;W['Twist'+L]=j*(1-f)
   ids.append(vert(P,W,.53+.21*sm((t+.27)/.75)))
  for F,U in zip(A['faces'],A['uv']):fc([ids[j] for j in F],U,rev=True)
def body():
 torso();sleeves();anatomy()

