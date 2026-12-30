f='lower.py';s=open(f).read()
s=s[:s.index('  outward=')]+'''  outward=unit([s*.976,0,-.20]);p=back(1);down=unit(np.cross(outward,p))*s
  center=np.array([s*85.4,-2.8,434.7])
  wrap(g,center,outward,down,82,'twill',s,lambda pt:legweight(pt,suf))
''' +s[s.index(' g.build()\ndef belt'):]
s=s[:s.index('def pouch():')]+'''def pouch():
 center=A([74.,-4.2,332.]);out=unit([.978,0,-.207]);d=unit([.207,0,.978])
 b=bone('Satchel',(51,-1,295),center,'Pelvis')
 g=Geo('13   Belt pouch',b,.58)
 for u in [-1,1]:
  g.block(A([53,u*15-1,302]),(back(1),-right(1),dz(1)),(7,12,30),2,'bag','bark')
 wrap(g,center,out,d,56,'oilskin',1,lambda p:b)
 g.build()

def wrap(g,center,out,down,H,fabric,s,w):
 cloth=fabric=='twill'
 # Saddle-shaped gussets hug both the front and rear planes of the hip.
 coords=[(0,7.5),(16,7),(24,5),(29,1.8),(32,-4),(34,-10),(35,-17),(35.4,-22)] if cloth else [(0,8),(13,7),(21,6),(27,2),(31,-5),(33,-14),(35,-22),(34,-31)]
 reverse=[(-v,q)for v,q in coords[:0:-1]]
 geom=A(reverse+coords)
 n=len(geom)
 for flap in (0,1):
  R=[];U=[];rim=[]
  height=27 if flap else H
  for j,y in enumerate([0,2.35,height-4.5,height-2.2,height]):
   rr=[];uu=[]
   for i,(z,t) in enumerate(geom):
    edge=i in (0,n-1)
    sec=abs(i-7)
    a=unit(geom[min(n-1,i+1)]-geom[max(0,i-1)])
    normvec=out*a[0]-back(a[1]);tangent=out*a[1]+back(a[0])
    bevel=(1.65 if j in (0,4) or edge else 0)
    pos=center+out*t+back(z)+normvec*((4.1 if flap else 0)-bevel)
    tip=0
    if edge:
     if j in (0,4):pos-=copysign(2,z)*tangent;tip=1.7 if not j else -2.6
    h=y-H/2+tip
    if flap:
     h+=(-1.3 + y/height*([2.2,-.5,-2.5,-3,-1.5,0,1.,-2][sec]))
    if not flap:h+=sm(y,height-8,height)*(-1.8 if edge else .2)
    pos=pos+down*h
    rr.append(g.v(pos,w(pos)))
    uu.append((i,(y/height-.5)*(30 if flap else 88)))
   R.append(rr);U.append(uu)
  # a bound flap folds over both corners
  for j in range(len(R)-1):
   for i in range(n-1):
    mn,mx=[(0,4),(4,10),(10,14)][0 if i<4 else 1 if i<10 else 2]
    def uvp(j,i):return ((i-mn)/(mx-mn)*58-29,U[j][i][1])
    ids=[R[j][i],R[j+1][i],R[j+1][i+1],R[j][i+1]]
    g.face(ids,fabric+('flap' if flap else 'bag'),[uvp(j,i),uvp(j+1,i),uvp(j+1,i+1),uvp(j,i+1)],s<0)
  rim=R[0]+[r[-1] for r in R[1:-1]]+R[-1][::-1]+[r[0] for r in R[-2:0:-1]]
  inner=[]
  for v in rim:
   q=g.V[v]-center;z=q[1]
   pt=g.V[v]-out*(3.4 if flap else 13)*sm(np.dot(q,out),-25,1)-back(z*(.1 if flap else .26))
   inner.append(g.v(pt,w(pt)))
  sides='canvas' if cloth else 'suede'
  g.join([rim,inner],sides,lambda j,i:(j*24,i*180/len(rim)),flip=s>0)
  # closed return on the back wraps inside the garment
  g.face(inner,'khaki' if cloth else 'bag',flip=s<0)
''' +s[s.index('def footwear'):]
s=s.replace('[-85.,-18.,332.]','[-83.,-23.,332.]').replace('.954,-.24,.178','.94,-.305,.231').replace('up*16+d*2.5','up*19+d*1.15')
s=s.replace('def lace(path,r=1.67)','def lace(path,r=1.46)').replace('theta=s*.309','theta=s*.342')
s=s.replace('   return g.join(R,k,U,caps=cap)','''   if not sole:return g.join(R,k,U,caps=cap)
   g.join(R,k,U,caps=(cap,None))
   ring=R[-1]
   for i in range(n//2):
    q=[ring[i],ring[i+1],ring[(-i-1)%n],ring[-i%n]]
    g.face(list(dict.fromkeys(q)),cap,flip=True)''')
s=s.replace('4.+6.*sm(z,738,750)','4.+6.6*sm(z,738,750)').replace('sm(y,-39,-15)*sm(y,0,-11)','sm(y,-45,-23)*sm(y,4,-4)')
open(f,'w').write(s)
