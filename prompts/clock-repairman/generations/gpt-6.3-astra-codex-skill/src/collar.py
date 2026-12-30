def collar():
 # Curvilinear rows shared by neck, lining and placket
 group('07  •  Ivory linen')
 level=[(117.2,22.4,-10.4),(119,23.2,-15.8),(122,23.5,-20.65),(126,22.46,-26.9),(131,21.16,-31.2),(137,18.62,-36.45),(144,14.73,-40.91),(151,10.95,-44.82),(157.8,7.29,-47.84),(164.5,2.92,-51.7),(169.7,0.15,-53.48)]
 # throat flare follows front edge, preserving the cavity under the collar
 def throat(d,x,y):
  row=[]
  for t in np.linspace(-1,1,17):
   q=surface(t*x,d,2.23)[1]
   row.append(v(t*x,mix(min(q,y),y,abs(t)**3),d))
  return row
 G=[throat(d,x,y) for d,x,y in level[2:]]
 def skinUV(i,j,I):return [uv('neck',.5+G[a][b][0]/100,(G[a][b][2]-101)/75) for a,b in I]
 grid(G,skinUV,topW,out=-Y)
 # back neck band connects to both wings
 n=20
 Q=[]
 for w,f,h,dx in [(25.4,31.9,0,0),(27.75,34,.64,-.15),(33.5,39,12,0),(33.5,39.2,13.45,0)]:
  row=[]
  for t in np.linspace(1.104,2*pi-1.104,n+1):
   u=cos(t)
   row.append(v(w*sin(t),3.5-u*(f-3.5)-max(0,u)*9+dx,116.32+h+3.1*u))
  Q.append(row)
 grid(Q,['lit','linen','fold2'],'Chest',.6,False,out=Y)
 grid([Q[0],Q[-1]],'fold','Chest',0,False,out=-Y)
 for s,L in sides:
  K=0 if s>0 else -1
  # linen panel below the notches.
  G=[[surface(s*x*t,d,1.05) for t in np.linspace(0,1,7)] for d,x in [(124,23),(131,27),(137,29.6),(148,26.7),(158,22.95),(168,17.4),(176,11.8),(185,5.6),(191,.20)]]
  grid(G,lambda i,j,I:[uv('shirt',.5+G[a][b][0]/80,(G[a][b][2]-120)/75) for a,b in I],topW,out=-Y)
  twig([row[-1] for row in G],.38,'grlo',topW,5)
  U=[v(s*x,y-.56,d) for d,x,y in level]
  # outside fold of collar is a softly curved ledge, inside is shadowed
  P=[Q[0][K],v(s*25.7,-14.6,118.8),v(s*28.25,-19.2,121.78),v(s*31,-24.45,126.55),v(s*33.8,-28.8,131.42),v(37.2*s,-32.4,137),v(40.8*s,-35.69,143.3),v(44.8*s,-38.1,150.65)]
  V=[U[0],U[1],U[2],U[3],U[4],v(s*24.7,-37.7,137.2),v(s*28.69,-39.95,139),v(s*44.68,-38.41,150.78)]
  # connect the roll of the collar to the ends of the curved band
  grid([[q[K] for q in Q],[P[1],P[2],P[4],P[5]]],'linen','Chest',0,False,out=X*s)
  ribbon(P,V,'ivory','Chest',-Y,0,True)
  T=[v(s*22.6,-8,117.6),v(s*22.2,-12,119.5),v(s*21.25,-17.2,121.95),v(s*20.32,-22,125.6),v(20*s,-28,131)]
  ribbon(U[:5],T,'fold','Chest',-Y,0,True)

  A=[U[4],V[5],V[6],v(s*22.05,-42.3,145.2),v(s*24.61,-45.76,153.53),v(s*11.53,-49.24,161.78),U[-1]+.08*s*X]
  # lapel from inner fold to notch point
  I=[U[4],mix(U[4],U[5],.45),U[5],U[6],U[7],U[8],U[-1]]
  ribbon(I[1:],A[1:],'ivory','Chest',-Y,0,True)
  patch([I[0],I[1],A[1]],'ivory','Chest',-Y);patch([I[0],I[1],A[1]],'ivory','Chest',Y)
  patch([I[-2],U[-2],I[-1]],'ivory','Chest')
  ribbon(A[2:], [p+v(.3*s,5.1,1.3) for p in A[2:]],'fold','Chest',-Y,0,True)
  ribbon(U[4:],[p+v(-.13*s,4,.12) for p in U[4:]],'fold2','Chest',-Y,0,True)
  twig(P+[V[-2]]+A[3:],.36,'line','Chest',5)
  twig(U,.31,'soft','Chest',5)
  twig(T,.26,'seam','Chest',4)
 # off-white four-millimetre shirt button
 O=surface(2,180,2.7)
 section(O,X,Z,-Y,[(-1.05,2.38,2.38),(.4,2.46,2.46),(.81,2.19,2.19)],['seam','lit'],'Chest',12,.33,('fold','ivory'))
