# bottom edge traverses from the chin to the ear, both halves sampled independently
edge=arr([(0,-33.6,116.75),(2,-33.5,116.74),(4.21,-33.1,116.68),(5.66,-32.3,116.4),(7.12,-30.6,115.9),(8.95,-27.2,114.5),(11.64,-22.9,111.94),(15.2,-18,108.46),(17.78,-13,105.91),(19.3,-9.3,104.2),(20.4,-5.2,102.27),(21.3,-2.5,100.37),(22.27,-.24,97.3),(22.9,1.3,94.2)])
def buildjaw(G):
 global jawIDs,jawLoop,jawBvh
 frontCount=len(XX)
 jaw=[]
 i0=13
 for i in range(i0,len(G)):
  z=faceP[i,0];t=(z-93)/23.63;L=[]
  for j in range(frontCount):
   k=abs(j-frontCount//2);s=1 if j>=frontCount//2 else -1
   ex,ey,ez=edge[k]
   a=G[i0][j];b=G[i][j]
   h=sm((k-4)/7)
   d=mix(z,ez,min(1,t**(2.42-1.42*h)))
   x=mix(a[0],ex*s,t**1.42)-s*sm((k-7)/5)*1.48*sm((d-93)/7)
   y=mix(a[1],ey,t**(5-4*h))+((faceP[i,2]-mix(-40.2,-33.6,t**(5-4*h)))*(1-sm((k-4)/7)))
   if k==0:x=0
   L.append(v(x,y,d))
  if i==i0:L=G[i0][:frontCount]
  jaw.append(L)
 def faceUV(i,j,I):
  if j>=len(XX)-1:return 'skin'
  return [uv('face',.5+G[a][b][0]/76,max(0,(G[a][b][2]-43)/76)) for a,b in I]
 U=grid(G[:i0+1],faceUV,'Head',.48,True,False,('skin',None))
 ids=U[-1][:frontCount]
 last=ids
 for i,row in enumerate(jaw[1:]):
  new=[vert(P,'Head',.49*sm((23.4-abs(P[0]))/1.73)) for P in row]
  for j in range(frontCount-1):
   Q=[last[j],last[j+1],new[j+1],new[j]]
   fc(Q,[uv('face',.5+B['p'][k][0]/76,(B['p'][k][2]-43)/76) for k in Q])
  for k,ix in [(0,-1),(-1,frontCount)]:
   fc([last[k],new[k],U[-1][ix]],'skin',out=(X if k else -X))
  last=new
 jawIDs=last+U[-1][frontCount:]
 jawLoop=[B['p'][j] for j in jawIDs]
 from mathutils.bvhtree import BVHTree
 jawBvh=BVHTree.FromPolygons([p.tolist() for p in B['p']],B['f'])
 st=[p+v(.30*np.sign(p[0]),-.04,.05) for p in jaw[-1][1:-1]]
 twig(st,[.12,.22]+[.335]*(len(st)-4)+[.22,.12],'line','Head',5,False)
def bridgejaw():
 # follow jaw edge with a sharp painted shadow before descending into throat
 n=26;A=jawIDs
 ts=np.r_[np.linspace(-pi/2,pi/2,15),np.linspace(pi/2,pi*1.5,13)[1:-1]]
 def row(t):
  h=cos(t)
  return v(19.48*signpow(sin(t),.86),6.5-(25.75 if h>0 else 22.6)*signpow(h,.79),99.5+(12.4 if h>=0 else 2.6)*h)
 V=[vert(row(t),neckW,.08) for t in ts]
 for lo,k,j0,m in [(0,26,0,14),(26,12,14,12)]:
  i=j=0
  while i<k or j<m:
   q=[A[(i+lo)%len(A)]];tone='shade' if lo==0 and 1<i<24 else 'skin'
   a=(i+1)/k;b=(j+1)/m
   if abs(a-b)<1.e-5:
    q.extend((A[(i+lo+1)%len(A)],V[(j+j0+1)%n]));i+=1;j+=1
   elif a<b:q.append(A[(i+lo+1)%len(A)]);i+=1
   else:q.append(V[(j+j0+1)%n]);j+=1
   q.append(V[(j+j0-int(a>=b-1.e-5))%n]);fc(q,tone)
 rows=[V]
 for d,x,fr,bk in [(115,22.2,-19.7,30.4),(120,22.8,-21,30.5),(126,23.5,-26.7,31.4),(132,26.4,-32.5,32.7),(138,26,-37,34.8),(145,24,-41.6,32),(157,24,-43.6,25)]:
  rr=[]
  for t in ts:
   h=cos(t);P=v(x*signpow(sin(t),.83),(fr+bk)*.5-(bk-fr)*.5*signpow(h,.81),d)
   if d>=126 and h>0:P[1]=mix(P[1],surface(P[0],d,1.9)[1],sm((d-123)/12)*sm((h-.35)/.5))
   rr.append(vert(P,neckW,.64))
  rows.append(rr)
 for i in range(1,len(rows)):
  for j in range(n):
   q=[rows[i-1][j],rows[i-1][(j+1)%n],rows[i][(j+1)%n],rows[i][j]]
   c='skin'
   if j<14:
    c=[uv('neck',.5+B['p'][a][0]/(100 if abs(hh-7)<6 else 60),clamp((B['p'][a][2]-101)/75)) for a,hh in zip(q,[j,j+1,j+1,j])]
   fc(q,c)
