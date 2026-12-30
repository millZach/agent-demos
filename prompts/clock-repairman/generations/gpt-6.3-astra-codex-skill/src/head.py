# Station profiles along the jaw. d, half width, front, mass centre, back, ridge, tilt
faceP=arr([
 (25,8,-14,1,16,0,0),(31,24,-27,0,25,0,0),(40,29,-36,-1,32,0,0),(49,31,-39,-1,34,0,0),
 (60,30.5,-40,-1,35,0,0),(68,29.6,-40.4,-1,35,0,0),(71,29.1,-39.6,-1,34,.2,0),
 (74,28.5,-38.9,-1,33,.8,0),(78,27.6,-38.6,-1,32,2.4,0),(82,26.6,-38.9,-1,31,4.4,0),
 (86,25.6,-39.2,-1,29,6.7,0),(89.5,24.6,-39.8,-1,27,8.4,0),(91,24.1,-39.9,-1,26,7.7,0),
 (93,23.6,-40.2,-1,24,2.8,0),(95,23,-40.4,-1,22,.3,0),(97.8,22.4,-40.7,-2,19,0,1.3),
 (100.3,21.7,-41.1,-4,15,0,2.6),(102,21.2,-39.6,-6,12,0,3.4),(104,20.8,-38.2,-8,8,0,4.4),
 (106,20.1,-37,-10,5,0,5.4),(110,16.2,-36.8,-14,0,0,7),(114.6,11.2,-37.1,-19,-4,0,5),
 (116.15,8.1,-36,-22,-9,0,3.5),(116.63,6.12,-33.6,-26,-15,0,2)])
fra=[0,.046,.093,.15,.224,.32,.43,.54,.65,.75,.84,.915,.972,1.]
XX=[-f for f in fra[:0:-1]]+fra
def ridge(f,width,d,a):
 h=max(0,1-f*f)**.34
 if f==1 or f==-1:h=0
 return h,a*max(0,1-abs(f*width)/5.4)**1.55
def facey(x,d):
 width,front,cy,back,a,tilt=lin(faceP,d)
 u=abs(x/width);k=min(len(fra)-1,max(1,np.searchsorted(fra,u)))
 def m(f):
  h,n=ridge(f,width,d,a)
  return cy+(front-cy)*h-n
 return mix(m(fra[k-1]),m(fra[k]),(u-fra[k-1])/(fra[k]-fra[k-1]))
def face():
 group("01  •  Portrait")
 G=[]
 for d,width,front,cy,back,a,tilt in faceP:
  row=[]
  for f in XX:
   h,n=ridge(f,width,d,a);row.append(v(f*width,cy+(front-cy)*h-n,d-tilt*.86*(1-h)))
  for t in np.arange(1,12)*pi/12:row.append(v(width*cos(t),cy+(back-cy)*sin(t),d-tilt*(.86+.1*sin(t))))
  G.append(row)
 buildjaw(G)
 # ears inclined outward
 for s,L in [(1,".L"),(-1,".R")]:
  O=v(s*26.31,4.9,82.4);A=v(.867*s,.711,0);B=v(-.11*s,-.03,1);N=unit(v(.64*s,-.77,0))
  ring=[(-5,-5),(-3,-8),(0,-10.4),(3,-10.3),(5.8,-8),(7,-4),(7,1),(5.5,4.8),(1,9),(-1,10.4),(-4,9.5),(-5.5,5),(-5.5,0)]
  G=[[O+x*k*A+d*k*B+h*N for x,d in ring] for h,k in [(-3,.71),(0,1),(1.36,.9),(1.85,.58),(.74,.32)]]
  def earUV(i,j,I):
   if i==0:return 'ear'
   return [uv("ear",(ring[b%len(ring)][0]*[.71,1,.9,.58,.32][a]+6)/13.3,(ring[b%len(ring)][1]*[.71,1,.9,.58,.32][a]+10.5)/21) for a,b in I]
  grid(G,earUV,'Head',.43,True,s<0,('shade','ear'))
 # eyes coordinate field
 group("02  •  Expression")
 for s,L in [(1,".L"),(-1,".R")]:
  def fp(x,z,off=.28):return v(s*x,facey(x,z)-off,z)
  eye='Eye'+L;blink='Lid'+L;brow='Brow'+L
  bone(eye,fp(12.7,74),fp(12.7,74)-4*Y,'Head')
  bone(blink,fp(12,72),fp(12,72)-Z*4,'Head')
  bone(brow,fp(12,69),fp(12,69)-Z*4,'Head')
  # whites, iris discs and moving lids
  ep=[(5.8,74.4,74.6),(7.4,73.36,75.55),(9.4,73,76.15),(11.5,72.85,76.42),(13.5,72.84,76.46),(15.5,72.85,76.2),(17.2,72.9,75.66),(18.7,73.15,74.2),(19.6,73.23,73.45)]
  def eyePatch(top,bot,col,off=.36,W='Head'):
   ribbon([fp(x,top(a,b),off) for x,a,b in ep],[fp(x,bot(a,b),off) for x,a,b in ep],col,W,out=-Y)
  eyePatch(lambda a,b:a,lambda a,b:b,'white')
  eyePatch(lambda a,b:a,lambda a,b:a*.64+b*.36,'sclera',.435)
  G=[[fp(10.28+4.86*j/5,71.39+4.85*i/5,.54) for j in range(6)] for i in range(6)]
  # circular pupil with radial uv
  I=[vert(fp(12.71,73.78,.62),eye)];T=[]
  for j in range(20):
   a=pi*j/10;I.append(vert(fp(12.71+2.38*cos(a),73.78+2.37*sin(a),.59),eye));T.append(uv("iris",.5+.5*cos(a),.5+.5*sin(a)))
  for j in range(20):fc([I[0],I[1+j],I[1+(j+1)%20]],[uv("iris",.5,.5) if False else uv("iris",.5,.5),T[j],T[(j+1)%20]],-Y)
  def lidweight(P):
   x=abs(P[0]);t=sm((x-5.65)/4)*sm((19.62-x)/3.9)
   return {blink:t,'Head':1-t}
  eyePatch(lambda a,b:b-.1,lambda a,b:b+1.35,'skin',.72)
  eyePatch(lambda a,b:b-.12,lambda a,b:b+.073,'soft',.78)
  A=[vert(fp(x,a-3,.78)) for x,a,b in ep];B1=[vert(fp(x,a-.08,.81),lidweight) for x,a,b in ep]
  for j in range(1,len(ep)):
   fc([A[j-1],A[j],B1[j],B1[j-1]],'skin' if j>1 else 'tan',-Y)
  top=[fp(x,a-(.13+.83*sin(j*pi/8)**.58),.87) for j,(x,a,b) in enumerate(ep)]
  bot=[fp(x,a+.21,.88) for x,a,b in ep]
  ribbon(top,bot,'ink',lidweight)
  patch([fp(16.4,72.3,1),fp(21.05,72.6,.86),fp(17.65,73.7,.96)],'ink',lidweight)
  patch([fp(5.53,74.9,.88),fp(7.2,72.5,.88),fp(9.4,72.2,.88),fp(7.6,73.49,.91)],'line',lidweight)
  # brow accent
  A=[(3.6,72.5),(5.3,70.05),(10,69.16),(16.7,67.96),(19.1,68.1),(22.55,69.7)]
  Q=[(3.7,72.6),(6.3,72.5),(11.4,71.15),(16.4,69.7),(19.1,69.06),(22.6,69.76)]
  ribbon([fp(x,d,1.01) for x,d in A],[fp(x,d,1.03) for x,d in Q],'line',brow)
  ribbon([fp(x+.15,d+.27,1.16) for x,d in A[:-1]]+[fp(21.61,69.19,1.1)],[fp(x+.2,d-.28,1.15) for x,d in Q[:-1]]+[fp(21.6,69.28,1.15)],'brow',brow)
 # fine smile and interior for Jaw
 bone('Jaw',v(0,-13,97),v(0,-34,110),'Head')
 lip=[(-10.35,99.82),(-9.8,100.28),(-8.22,100.57),(-4,100.48),(-1.55,100.39),(0,100.5),(2.7,100.31),(6,100.2),(8.5,100),(10.25,99.5),(11.4,99),(11.5,98.5)]
 def lower(P):
  f=sm((11-abs(P[0]))/6)
  return {'Jaw':f,'Head':1-f}
 upper=[v(x,jawBvh.ray_cast((x,-100,d),(0,1,0))[0][1]-.32,d) for x,d in lip]
 bottom=[vert(a+.25*Z,lower) for a in upper];top=[vert(a-.12*Z) for a in upper]
 teeth=[vert(a+.03*Z,lambda p:{'Head':.78,'Jaw':.22}) for a in upper]
 for j in range(1,len(lip)):
  for A,Q,col in [(top,teeth,'tooth'),(teeth,bottom,'mouth')]:
   fc([A[j-1],A[j],Q[j],Q[j-1]],col,-Y)
 ribbon([p-.12*Z-.04*Y for p in upper],[p+.14*Z-.05*Y for p in upper],'ink')
 twig([p+.13*Z-.09*Y for p in upper],[.23,.18,.13,.106,.125,.135,.109,.12,.15,.15,.23,.34],'line',lower,n=5)

