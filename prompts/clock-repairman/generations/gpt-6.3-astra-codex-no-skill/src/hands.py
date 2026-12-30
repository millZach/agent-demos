fingers={}
digitNames=['little','ring','middle','index','thumb']
# A local hand basis. +x to thumb, +y to palmar surface, +z down the fingers
def basis(s):
 d=unit((.333*s,-.122,.935))
 u=unit((.935*s,0,-.333))
 n=proj(-Y,d)
 return u,n,d
def hand_axes(s,p):
 u,n,d=basis(s)
 return u*p[0]+n*p[1]+d*p[2]
for s in [-1,1]:
 suf=lr(s)
 Part('17   Artisan   •   Forearm and hand'+suf,'hand'+suf)
 U,N,T=basis(s)
 a=elbow(s);base=wrist(s);F=unit(base-a)
 def world(p):return base+hand_axes(s,p)
 fore='forearm'+suf;hand='hand'+suf
 def finger(i,j):return digitNames[i]+'.0'+str(j+1)+suf
 def fk(i,j,t):
  return blend(hand if j==0 else finger(i,j-1),finger(i,j),t)
 def new(p,b):return obj.vert(world(p),b)
 rings=[]
 # forearm from elbow to scaphoid, gradual flattening at wrist 
 sections=[(-.17,16,17),(-.06,20.6,20),(.055,21.4,20.6),(.16,22.27,21),(.29,21.4,19.6),(.43,19.6,18.6),(.56,17.1,16.1),(.71,14.4,13.25),(.83,13.3,11.5),(.916,12.96,10.6),(.966,13.16,9.58),(1,13.13,9.14)]
 for j,(f,w,h) in enumerate(sections):
  center=mix(a,base,f)
  center+=V((s*1.3,-1.6,1))*sin(pi*f)
  if j<5:center+=U*(-1.88*sin(pi*clamp(f/.5)))
  d=unit(mix(F,T,clamp((f-.79)/.21)))
  u=proj(U,d);n=u.cross(d)*s
  ring=[]
  for i in range(20):
   q=tau*(i-4)/20;xx=sin(q);yy=-cos(q)
   zz=1+(.042*sin(q*3.0+2*f)+.027*cos(q*4))*sin(pi*max(0,f))
   pt=center+(xx*w*u+yy*h*n)*zz
   b=armweight(s,pt) if f<.2 else blend(fore,hand,clamp((f-.881)/.244))
   ring.append(obj.vert(pt,b))
  rings.append(ring)
 obj.face(rings[0],'skin',smooth=False)
 for j,(old,r) in enumerate(zip(rings,rings[1:])):
  for i in range(20):
   ip=(i+1)%20
   uu=(i-19)%20/20
   vv=max(0,sections[j][0]);v1=max(0,sections[j+1][0])
   obj.face([old[i],old[ip],r[ip],r[i]],'skinarm',[(uu,vv),(uu+.05,vv),(uu+.05,v1),(uu,v1)])
 # bridge carpus into palm. Thumb aperture spans indices 8 to 11 
 palm=[rings[-1]]; coords=[]
 coords.append([V((13.13*sin(tau*(i-4)/20),-9.14*cos(tau*(i-4)/20),0)) for i in range(20)])
 starts=[(-14.68,1.66,38),(-5.33,.18,40.7),(4.6,-.3,41.5),(14.5,.35,40.35)]
 sizes=[(13.9,9.9,9.5),(17.3,12.3,11.3),(18.8,13.4,11.95),(17.1,11.9,10.9)]
 borders=[-19.32,-10.27,-.39,9.62,19.55]
 for j,(z,w,h,shift) in enumerate([(5,14,9.51,-.3),(12,16.76,10.1,-.9),(21,18.8,10.0,-.58),(29,19.6,9.13,0),(34.2,20.15,8.24,.12),(38.2,20.1,6.84,.05),(43,19.4,5.6,0)],1):
  ring=[];cr=[]
  for i in range(20):
   t=tau*(i-4)/20
   x0=math.copysign(abs(sin(t))**.86,sin(t))
   y0=-math.copysign(abs(cos(t))**.88,cos(t))
   x=shift+w*x0;y=h*y0
   if y0>.02:
    y+=2.35*exp(-((x-9.8)/7.6)**2-((z-17)/9.8)**2)
    y-=1.78*exp(-((x+.5)/7.1)**2-((z-23)/10.7)**2)
   if i in [8,9,10,11] and 1<=j<=4:
    x,y=[[(12.2,-3.1),(13.3,0),(12.8,3.6),(10.2,6.8)],[(14.4,-4.2),(16.8,-.15),(15,5.3),(10.6,9.4)],[(16.7,-4.2),(19.1,0),(17.3,6),(11.9,10.1)],[(16.6,-4.2),(15.35,-.3),(14.2,3.5),(12.25,7.6)]][j-1][i-8]
   pos=V((x,y,z))
   if i in (19,9):
    k=0 if i==19 else 3
    dest=V((borders[0 if i==19 else 4],starts[k][1],starts[k][2]+3.2))
   else:
    ii=i if i<=8 else 18-i;k=min(ii//2,3)
    near=starts[k]
    if ii%2==1:dest=V((near[0],near[1]+(5.27 if i>=10 else -5.1),near[2]+3.3))
    else:
     neighbor=starts[max(0,ii//2-1)]
     h0=min(neighbor[2],near[2])
     dest=V((borders[ii//2],(near[1]+neighbor[1])*.5+(3.45 if i>=10 else -3.7),h0+3.8))
   amount=[0,0,0,0,.02,.34,.69,1][j]
   if j<=6:
    p=mix(pos,dest,amount);p.z=z+(dest.z-44.2)*amount
   else:p=dest
   if j==4 and 8<=i<=11:p.z-=[1.1,1.7,1.85,2.1][i-8]
   if j==3 and 8<=i<=11:p.z-=1.9
   weights=blend(fore,hand,.75) if j==1 else hand
   if 8<=i<=11 and 1<=j<=4:weights=fk(4,0,[[.08,.14,.17,.14],[.26,.58,.61,.45],[.41,.64,.7,.5],[.22,.43,.45,.37]][j-1][i-8])
   if i in [12,13] and 1<j<5:weights=fk(4,0,.21 if i==12 else .089)
   if j in [6,7]:
    fac=.11 if j==6 else .62
    weights=fk(k,0,fac)
    if i not in [9,19] and ii in (2,4,6):
     fac=.1 if j==6 else .39
     weights={hand:1-fac,finger(k,0):fac*.5,finger(k-1,0):fac*.5}
   ring.append(new(p,weights) if not (i in (9,10) and j in (2,3)) else None);cr.append(p)
  palm.append(ring);coords.append(cr)
 for j in range(7):
  for i in range(20):
   if 1<=j<=3 and 8<=i<=10:continue
   ix=(i+1)%20
   pair=[(j,i),(j,ix),(j+1,ix),(j+1,i)]
   obj.face([palm[t][k] for t,k in pair],'dorsum' if i<9 or i==19 else 'palm',[(clamp(.5+coords[t][k].x/48),clamp(coords[t][k].z/48)) for t,k in pair])
 # common vertices between fingers at the commissures
 sides=[palm[-1][19]]
 for k in range(1,4):
  y=(starts[k-1][1]+starts[k][1])*.5
  sides.append(new((borders[k],y,min(starts[k-1][2],starts[k][2])+3.65),{hand:.55,finger(k-1,0):.225,finger(k,0):.225}))
 sides.append(palm[-1][9])
 def chain(k,startRing,centers,axes,radii,dist,diam):
  fingers[s,k]=[world(v)+(N*1.55 if k<4 else V((0,0,0))) for v in centers]
  u,n=axes
  last=startRing;vprev=0;count=len(last)
  for j,((anchor,off,wgt,vt),r) in enumerate(zip(dist,radii)):
   c=centers[anchor];d=unit(centers[anchor+1]-c)
   c=c+d*off
   b=fk(k,anchor,wgt)
   rnew=[]
   for i in range(count):
    t=tau*i/count
    x=-math.copysign(abs(cos(t))**.89,cos(t));y=math.copysign(abs(sin(t))**.88,sin(t))
    deep=1.01 if y>0 else (1.0 if vt<.78 else .91)
    # broad flexor pads, flattened nail plane
    a1=y*r*diam*deep
    if vt>.77 and y<-.6:a1=-diam*r*(.735+.19*abs(y))
    pt=c+u*x*r+n*(a1+(max(0,vt-.7)*.99 if vt>.7 else .0))
    if vt>.92 and y<-.25:pt-=d*.19
    rnew.append(new(pt,b))
   for i in range(count):
    h=(i+1)%count
    obj.face([last[i],last[h],rnew[h],rnew[i]],'digit',[(i/count,vprev),((i+1)/count,vprev),((i+1)/count,vt),(i/count,vt)])
   vprev=vt;last=rnew
  obj.face(last,'digit',[(.25, .985)]*len(last))
 for k,(x,y,z) in enumerate(starts):
  palmring=palm[-1];i=k*2
  start=[sides[k],palmring[18-i],palmring[17-i],palmring[16-i],sides[k+1],palmring[i+2],palmring[i+1],palmring[i]]
  l1,l2,l3=sizes[k]
  d=unit(([-.102,-.03,.022,.069][k],0,1))
  c=V((x,y,z));centers=[c+d*v for v in [0,l1,l1+l2,l1+l2+l3]]
  u=proj(X,d)
  dist=[(0,6.4,.96,.105),(0,l1-4.27,1,.32),(1,0,.5,.43),(1,4.2,1,.515),(1,l2-3.3,1,.659),(2,0,.5,.73),(2,3.1,1,.797),(2,l3-4.3,1,.889),(2,l3-2.6,1,.94),(2,l3-1.08,1,.973),(2,l3-.24,1,1)]
  rad=[4.55,4.12,4.3,4.03,3.69,3.76,3.6,3.7,3.35,2.48,.855]
  chain(k,start,centers,(u,Y),[r*[.9,.995,1.034,1.011][k] for r in rad],dist,1.09)
 # saddle joint of thumb, rotated nail
 start=([palm[4][i] for i in range(8,12)]+[palm[j][11] for j in (3,2,1)]+[palm[1][i] for i in (10,9,8)]+[palm[j][8] for j in (2,3)])
 th=[V(p) for p in [(9.2,2,9.2),(22.25,5.3,26.5),(30.85,7.15,38.5),(37.4,9.1,49.5)]]
 d=unit(th[1]-th[0])
 u=proj((.3,.93,-.46),d);n=d.cross(u)
 dist=[(0,19.3,.94,.205),(1,.75,.44,.43),(1,4,1,.525),(1,10.75,1,.64),(2,0,.53,.73),(2,3.7,1,.811),(2,8.5,1,.91),(2,10.45,1,.948),(2,12,1,.975),(2,12.9,1,1)]
 chain(4,start,th,(u,n),[6.9,6.47,5.75,5.23,5.43,4.98,4.83,4.52,3.18,1.075],dist,.956)
