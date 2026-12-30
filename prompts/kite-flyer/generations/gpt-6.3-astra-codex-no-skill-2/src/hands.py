exec(open('anatomy.py').read())
def finger_uv(i,y):
 return (1702+4*(2+80*((i+1)/12)),1456+4*(4+y))
def handuv(q,back):
 x,y,z=q
 return (1312+5*(38+x),1460+290*back+5*(6+z))
def armuv(i,z):
 return (1012+2.75*(2+100*i/36),1610+2.75*(110+z))
for side in [1,-1]:
 group='Bare hands and forearms'
 P={}
 def pt(q,w):
  i=vertex(local(*q),w);P[i]=V(q);return i
 def handface(ids,back):
  face(ids,[handuv(P[i],back) for i in ids])
 def manual(x,y,z):
  return weights('Forearm.#','Hand.#',step(z,-10,8))
 def profile(z,rx,ry,offset,yd,n):
  pts=[]
  for i in range(n):
   t=i*2*pi/n-pi*.5
   x=rx*sp(sin(t),.91)
   y=-ry*sp(cos(t),.94)
   q=step(z,-93,-70)*step(z,-12,-64)
   # flexor and extensor masses 
   x+=q*(.66*cos(t*3)-.2*sin(2*t))
   y+=q*1.05*sin(3*t+.58)
   v=(x+offset,y+yd,z)
   w=manual(*v) if z>-23 else (weights('ForearmBase.#','Forearm.#',step(z,-80,-24)) if z>=-78 else weights('UpperArm.#','ForearmBase.#',step(z,-109,-78)))
   pts.append(pt(v,w))
  return pts
 armp=[(-105,13,13,-.2,13),(-98,15,15.2,-.2,12.5),(-92,15.8,16,-.4,12),(-85,16.3,16.5,-.8,11),(-78,16.9,17.4,-1,9.8),(-70,17,17.1,-1.4,8.2),(-60,15.7,15.5,-1.8,6.75),(-48,13.65,13.8,-1.36,5),(-35,11.8,11.48,-1.1,3.5),(-23,10.4,9.57,-.87,2.25),(-15,9.9,8.58,-.62,1.3),(-10,10.55,8.17,-.46,.84),(-5,10.57,8.2,-.13,.36),(0,10.68,8.1,0.,0.)]
 fore=[profile(*p,36) for p in armp]
 grid(fore,quad(lambda i,j:armuv(i,armp[j][0])),cap=('d18566',None))
 # palm section, index 0 and 18 sit on the two sides
 rows=[fore[-1]]
 sockets=[(-16.3,1.52,37.1),(-8.55,.7,39.5),(-.25,.15,40.5),(8.6,-.15,40),(17,-.3,38.5)]
 for j,(z,rx,ry,off,dy) in enumerate([(4,11.4,8.2,.1,-.1),(8,12.6,8.7,.35,-.18),(12,13.85,9,.6,-.4),(16,14.85,9.4,.7,-.4),(20,15.85,9.15,.8,-.2),(24,16.85,8.6,.86,-.08),(28,17.2,7.95,.74,.1),(31.5,17.3,7.36,.5,.2),(34.5,17.2,6.66,.32,.2),(37,17.1,5.64,.23,.2),(39.5,17.,4.92,.18,.12)],1):
  row=[]
  for i in range(36):
   if 12<i<19 and 2<j<7:
    row.append(None);continue
   ang=pi*i/18-pi*.5
   x=off+rx*sp(sin(ang),.88)
   y=dy-ry*sp(cos(ang),.85)
   # hypothenar pad, thenar mound, shallow cup and dorsal tendons
   if i<18:
    q=step(z,0,17)*step(z,38,23)
    y+=q*(2.7*exp(-((x+2)/6)**2)-2.1*exp(-((x-7)/5)**2)-1.62*exp(-((x+10)/5)**2))
   else:
    y+=step(z,5,25)*(.3*cos((x-4)*.72)-.04*x)
   a=min(i,36-i);l=max(0,min(a-1,16));k=min(l//4,3);r=(l-4*k)/4
   root=mix(V(sockets[k]),V(sockets[k+1]),r)
   ax=(r-.5)*2
   back=1 if i>18 else -1
   q=step(z,19,39)
   factor=1. if a not in (0,18) else 0.
   h=mix(4.45,2.63+1.57*(1-ax*ax),step(z,34,39.5))*factor
   dest=root+V([0,h*back,0])
   if a in (0,18):dest[0]+=(-.74 if a==0 else .74)
   v=mix(V([x,y,z]),dest+V([0,0,z-39.5]),q)
   weight=manual(*v)
   if j>=9:
    weight={'Hand.#':1}
    for ix,f in enumerate(finger_data):
     dist=abs(v[0]-f[1])
     eff=step(dist,7.2,1.5)*[.06,.23,.42][j-9]
     if eff>.001:weight[f[0]+'1.#']=eff;weight['Hand.#']-=eff
   if i>=11 and i<20 and 1<j<8:
    weight=weights('Hand.#','Thumb1.#',step(v[0],4,17)*step(z,31,20)*.68)
   row.append(pt(v,weight))
  rows.append(row)
 for j,(r0,r1) in enumerate(zip(rows,rows[1:])):
  for i in range(36):
   if 12<=i<19 and 2<=j<7:continue
   a=(i+1)%36;handface([r0[i],r0[a],r1[a],r1[i]],i>=18)
 ends=rows[-1]
 webs=[ends[0]]+[pt(sockets[k],{'Hand.#':.6,finger_data[k-1][0]+'1.#':.2,finger_data[k][0]+'1.#':.2}) for k in range(1,4)]+[ends[18]]
 # each phalanx has support rings before and after the bend
 def digit(name,origin,axis,basis,width,a,b,c,initial,thumb=False):
  bone1=name+'1.#';bone2=name+'2.#';bone3=name+'3.#'
  if not thumb:
   params=[(2.75,1.02,.0,5),(5.3,1,.0,13),(a-4,.95,0,43),(a-2.1,.981,.12,52),(a,1.01,.5,60),(a+2.05,.978,.88,66),(a+4,.929,1,71)]
  else:params=[(-3.6,1.17,0,45),(-1.7,1.1,.15,52),(0,1.03,.5,60),(2.25,1,.9,66),(4,.97,1,71)]
  params+=[(a+b-3,.9,1,85),(a+b-1.65,.924,1.105,90),(a+b,.916,1.5,94),(a+b+1.6,.88,1.89,100),
   (a+b+c*.4,.853,2,108),(a+b+c*.7,.825,2,119),(a+b+c*.86,.679,2,125),(a+b+c*.958,.45,2,129),(a+b+c,.2,2,131)]
  link=[initial]
  for j,(length,scale,ratio,tex) in enumerate(params):
   pp=origin+axis*length
   if thumb:
    pp=V(thumb_mcp)+axis*length if length<b else V(thumb_ip)+norm(V(thumb_tip)-V(thumb_ip))*(length-b)
   else:pp[1]-=.48*step(length,a,a+b+c)
   row=[]
   for i in range(12):
    t=(i-2)*pi/6
    x=sp(sin(t),.895);d=-sp(cos(t),.895)
    # slight flattening at nail and knuckles
    p=pp+(basis[0]*x+basis[1]*d*(1.125 if length<a+b else 1.09))*width*scale
    if length>a+b+.4:
     p-=basis[1]*width*.067*max(d,0)
    if thumb:ratio=sat(.5+length/10) if length<b*.5 else 1+sat(.5+(length-b)/9.6)
    if not thumb:
     # flexor-side weights distributed over a wider arc to keep the inner crease from folding over
     dp=max(-d,0)
     reach=width*(.88+.67*dp)
     distance=length-a
     if distance<b*.5:ratio=sat(.5+distance/(2*min(reach,b*.5)))
     else:ratio=1+sat(.5+(distance-b)/(2*min(reach*.86,b*.5)))
    if ratio<=1:w=weights(bone1,bone2,ratio)
    else:w=weights(bone2,bone3,ratio-1)
    if not thumb and j==0:w=weights('Hand.#',bone1,.719)
    row.append(pt(p,w))
   link.append(row)
  def ink(i,j):
   return [finger_uv((i+1)%12-1+k,l) for k,l in [(0,(params[j-1][-1] if j>0 else (38 if thumb else 1))),(1,(params[j-1][-1] if j>0 else (38 if thumb else 1))),(1,params[j][-1]),(0,params[j][-1])]]
  grid(link,ink,cap=(None,'ffb58a'))
 for k,(name,x0,d0,h0,r,a,b,c,sp1) in enumerate(finger_data):
  p=1+4*k
  initial=[*ends[p:p+5],webs[k+1],*[ends[36-m] for m in range(p+4,p-1,-1)],webs[k]]
  axis=V([sin(sp1),0,cos(sp1)])
  digit(name,V([x0,d0,h0]),axis,(V([cos(sp1),0,-sin(sp1)]),V([0,1,0])),r,a,b,c,initial)
 # thumb web loop, oriented along the saddle to avoid a pole at the index
 ringBase=[*rows[2][12:19],*[rows[j][19] for j in range(2,7)],*rows[7][19:12:-1],*[rows[j][12] for j in range(7,2,-1)]]
 T=norm(V(thumb_mcp)-V(thumb_base))
 # align base vertices to a fitted ellipse by projecting radial vectors
 mean=np.mean([P[i] for i in ringBase],axis=0)
 a=norm(sum((P[q]-mean)*cos(k*pi/12) for k,q in enumerate(ringBase)))
 b=norm(np.cross(T,a));a=np.cross(b,T)
 socket=[]
 for i in range(24):
  angle=pi*i/12
  point=V(thumb_base)+T*6.9+(a*cos(angle)+b*sin(angle))*6.5
  point=mix(point,P[ringBase[i]],.33)
  socket.append(pt(point,weights('Hand.#','Thumb1.#',.84)))
 for i in range(24):
  j=(i+1)%24
  handface([ringBase[i],ringBase[j],socket[j],socket[i]],False)
 ta=norm(V(thumb_ip)-V(thumb_mcp))
 # thumb nail faces out in opposition
 ty=norm(V([.88,.44,-.16]));tx=norm(np.cross(ty,ta));ty=norm(np.cross(ta,tx))
 first=[]
 for i in range(12):
  t=(i-2)*pi/6
  p=V(thumb_mcp)-ta*5.6+(tx*sin(t)-ty*cos(t))*5.93
  first.append(pt(p,'Thumb1.#'))
 start=min(range(24),key=lambda k:sum(np.linalg.norm(P[first[i]]-P[socket[(k+2*i)%24]]) for i in range(12)))
 for i in range(12):
  n=(start+i*2)%24
  handface([socket[n],socket[(n+1)%24],first[i]],False)
  handface([socket[(n+1)%24],socket[(n+2)%24],first[(i+1)%12],first[i]],False)
 digit('Thumb',V(thumb_mcp),ta,(tx,ty),4.89,0,np.linalg.norm(V(thumb_ip)-thumb_mcp),np.linalg.norm(V(thumb_tip)-thumb_ip),first,True)
 # relax the quad fan over the saddle and diffuse skin weights into the thenar
 vertices,ws,polys,uvs,_=data()
 import collections
 adj=collections.defaultdict(set)
 for poly in polys:
  if poly[0] not in P:continue
  for v,t in zip(poly,(*poly[1:],poly[0])):
   adj[v].add(t);adj[t].add(v)
 inner=set(socket+first+list(range(first[-1]+1,first[-1]+1+24)))
 around=inner.union(ringBase)
 zone=around.union(*(adj[q] for q in around))
 for j in range(12):
  delta={}
  for v in zone:
   k=.68 if v in inner else (.46 if v in around else .11)
   nxt=sum(P[t] for t in adj[v])/len(adj[v])
   delta[v]=(nxt-P[v])*k
  for v,offset in delta.items():P[v]+=offset
 for j in range(9):
  revised={}
  for v in zone:
   w=collections.defaultdict(float)
   for t in adj[v]:
    for name,fac in ws[t].items():w[name]+=.72*fac/len(adj[v])
   for name,fac in ws[v].items():w[name]+=.28*fac
   revised[v]=dict(w)
  for v in zone:ws[v]=revised[v]
 for v in zone:
  x,y,z=local(*P[v]);vertices[v]=(x*side,y,z)
  wg=dict(sorted(ws[v].items(),key=lambda x:-x[1])[:4]);ws[v]={key:val/sum(wg.values()) for key,val in wg.items()}
 # re-project the palm artwork over the sculpted saddle 
 for rowID,poly in enumerate(polys):
  uvrow=list(uvs[rowID]);uvs[rowID]=uvrow
  if not any(i in zone for i in poly):continue
  for l,v in enumerate(poly):
   u,q=uvrow[l]
   if 1312<u<1692:uvrow[l]=handuv(P[v],q>1746)
side=1
