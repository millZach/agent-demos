# Palm and fingers are one continuous skin with shared webs
def nailpaint(u,v):
 curve=(u-.5)**2
 l=.94+.14*sm(v+.36*curve,.73,.83)-.23*sm(abs(u-.5),.28,.5)-.1*ga(v,.05,.09)+.09*ga(v+.6*curve,.18,.12)+.028*sin(61*u+2*v)
 return tint(V(199,151,125),l)+multi(u*14,v*16)[...,None]
nail=chart('Nail shell',56,70,nailpaint,123,bump=.21)
def mottled(x,y,z):
 age=noise(.8*x+.59*y,z*.85,1,5)
 fleck=np.maximum(0,age-1.19)*25
 return vec(-fleck,-1.24*fleck,-1.12*fleck)+multi(1.9*x+y*.77,2.15*z)[...,None]*.6
crescent=plain('Nail edge',(215,177,149),144,0,.5)
def skinhand(u,v,x,y,h,back):
 x=abs(x)
 xx=232-x
 c=sample(clip(xx,42,85),clip(h,346,393))
 d=sample(clip(909-x,718,761),clip(h,348,393))
 t=sm(back,-.8,.8)
 valid=sm(h,345,352)*sm(h,398,388)*sm(x,144,151)*sm(x,188,180)
 valid*=sm(v,1,.86)*sm(u,0,.06)*sm(u,1,.94)
 l=V(175,120,90)+multi(x*2,h*2)[...,None]
 c=blend(l,c,sm(lum(c),99,136)*sm(c[...,0]-c[...,2],34,64)*sm(lum(c),199,176)*valid)
 d=blend(l,d,sm(lum(d),89,116)*sm(d[...,0]-d[...,2],32,54)*sm(lum(d),194,168)*valid*.9)
 color=blend(c,d,t)+multi(x*2+y,h*2)[...,None]*.94
 # paired thenar creases, knuckle pads and tendons
 depth=1+.061*ga(x,167,8)*ga(h,357,7)*sm(back,.55,-1)
 delta=h-372+(x-159)*.15-.009*(x-164)**2
 depth+=(-.133*ga(delta,0,.81)+.085*ga(delta,1.13,.94)-.106*ga(delta,4.8,.87)+.098*ga(delta,5.63,.68))*sm(back,.4,-1)*ga(x,162,17)
 turn=h-363+.32*(x-166)+.034*(x-166)**2
 depth+=(-.17*ga(turn,0,1.01)+.094*ga(turn,-1.5,.67))*sm(back,.4,-1)*ga(x,166,12)
 for xc,hh in [(153,393),(164,393),(173,389),(182,383)]:
  dx=x-xc+(hh-h)*(xc-148)/(hh-337)
  depth+=sm(back,-.2,1)*((.144*ga(dx,0,.89)-.133*ga(dx,1.35,.95))*ga(h,hh-13,15)+.146*ga(x,xc,3.3)*ga(h,hh-3,3.2))
 # broken fine flex lines across the palm and branching blue-grey veins
 vein=x-159-.31*(h-362)+1.8*cos(h*.39)
 depth+=(-.117*ga(vein,0,.56)+.11*ga(vein,-.94,.51))*ga(h,368,16)*sm(back,-.6,1)
 for i in range(4):
  line=h-359-i*5.9+sin(i*7+x*.24)*1.22+(x-159)*.29
  depth+=ga(x,157+i*3.5,9)*(-.14*ga(line,.0,.37)+.104*ga(line,-.65,.35))*sm(back,.48,-.5)
 color=tint(color,depth)+V(5,3,2)
 color=blend(color,V(171,118,89),sm(v,.83,1)*.44+sm(x,169,181)*.11)+mottled(x,y,h)
 return color,lum(color)+noise(x*3,h*3)*4
def fingerpaint(u,v):
 # fine wrinkles at the interphalangeal joints
 f=wool(u,v,30,54)*.45+noise(u*41,v*62,3)*3.2
 a=sin(TAU*u)
 g=v+.011*sin(TAU*u*2)+.005*sin(TAU*u*5)
 shade=1+-.032*a-.029*ga(v,.064,.11)-.014*sin(u*TAU*8)
 for t in [.335,.655]:
  shade+=-.258*ga(g,t,.013)+.151*ga(g,t-.025,.019)-.175*ga(g,t-.041,.012)-.121*ga(g,t+.035,.013)
  shade+=-.072*ga(g,t-.069,.008)+.075*ga(g,t-.086,.014)-.06*ga(g,t+.062,.007)
  shade+=ga(g,t,.095)*(.077*sin(u*TAU*6+.22)-.042*cos(g*90))
 shade+=.052*ga(v,.84,.072)+.089*ga(v,.345,.068)*ga(u,.753,.121)+.069*ga(v,.687,.043)*ga(u,.764,.131)+.076*cos(u*TAU*3.14)*ga(v,.38,.37)
 c=tint(V(184,131,101),1+.86*(shade-1))+f[...,None]
 return c,lum(c)+.55*f

def hand(s):
 side=sw(s);base='Hand'+side
 obj('18  •  Working hands',base)
 # 13 vertices across the palm, 13 across the dorsum
 sk=[(142,583,335,12.8,11.5),(146,582,343,13.1,11.4),(150,581,350,13.45,10.6),(153,580,355.4,15.1,10.2),(156.2,579.8,361.3,17.3,10.1),(158.1,579.4,366.5,18.5,9.6),(160.6,579,372.2,18.2,8.7),(162.6,578.6,377.5,18.9,8.1),(164.3,578.6,382,19.5,7.46)]
 palm=[];extra=[]
 for j,(x,y,h,r,d) in enumerate(sk):
  row=[];sig=[]
  for k in range(26):
   front=k<=12;i=k if front else 25-k
   t=(i-6)/6
   ct=math.copysign((.925 if abs(t)==1 else abs(t)*.986),t)
   ang=.36-.046*sm(j,3,8)
   p=x+r*ct*cos(ang)
   z=h-r*ct*sin(ang)
   a=-1 if front else 1
   bump=4.16*ga(t,.46,.33)*ga(j,4.4,2)+1.86*ga(t,-.67,.31)*ga(j,5.4,3)+.97*ga(j,7.91,.8)*cos((i-1.5)*TAU/3) if front else 1.43*cos((i-1.5)*TAU/3)*sm(j,2,7)
   w=(d*sqrt(1-ct**2)**.72+bump)
   center=y-2.4*t**2-sm(j,3,6)*ga(t,.85,.3)*2.1
   row.append([p,center+a*w,z]);sig.append(a)
  palm.append(row);extra.append(sig)
 # four root rings share palm vertices, from pinkie across to index
 fp=[
 ('Little',(153,574.1,393),(153.3,571.9,405.7),(153.1,568,416),(152.8,563,424.6),3.81),
 ('Ring',(163.6,578,392.6),(169.2,576.6,408.7),(171,573,420.7),(173.2,568.1,431.5),4.38),
 ('Middle',(173.2,578.7,388.7),(183.1,577.4,405.1),(189.4,573.7,416.3),(193.7,568.5,426.4),4.58),
 ('Index',(182.2,576.8,383.1),(195.6,575.5,395),(203.1,572.8,403.6),(210.7,567.6,411.8),4.46)]
 def phalanges(n,joints):
  names=[]
  for i,(p,q) in enumerate(zip(joints,joints[1:])):
   k=n+'.'+str(i+1).zfill(2)+side
   bone(k,A(p)*V(s,1,1),A(q)*V(s,1,1),names[-1] if names else base)
   names.append(k)
  return names
 rootrow=np.zeros((26,3))
 rootweights=[None]*26
 # web origins - incised and slightly lower between the digits
 for j,(n,p,q,r,end,rad) in enumerate(fp):
  o=A(p);ax=unit(A(q)-p);w=unit(np.cross([0,1,0],ax))
  for k in range(4):
   sign=(k/3-.5)*2
   pos=o+w*(sign*rad*1.17)+ax*(1.95*abs(sign)-.45)
   if k in [0,3]:
    loc=[[148.3,572.4,395.1],[158.2,575,395],[168.6,577.5,392.4],[178.4,578,387.3],[186.5,575.7,380.6]][j+int(k==3)]
    pos=A(loc)
   for a,key in [(-1,3*j+k),(1,25-(3*j+k))]:
    rootrow[key]=pos+[0,a*(3.58 if k in [0,3] else rad*1.32),0]
    rootweights[key]=base if k in [0,3] else dual(base,n+'.01'+side,.45)
 palm.append(rootrow);extra.append([-1]*13+[1]*13)
 palm=A(palm)
 # pull the thumb web back into the palm
 for r,w in [(4,.9),(5,1.8),(6,2.42),(7,1.35)]:
  palm[r,10:16,0]-=w*V(.36,.73,1,1,.73,.36)
 palm[3,10:16,0]+=V(.58,1.26,2.16,2.16,1.26,.58)
 palm[3,10:16,2]+=V(-.14,-.6,-1.1,-1.1,-.6,-.14)
 # pad and forearm
 pp=palm*V(s,1,1)
 def wr(j,i):
  if j==9:return rootweights[i]
  if j<3:return dual('Forearm'+side,base,[0,.35,.83][j])
  if j in (3,4,5) and 11<=i<=14:return dual(base,'Thumb.01'+side,.26+.1*(j-3))
  return base
 coords=np.concatenate((pp,A(extra)[...,None]),2)
 grid(pp,surf(coords,'Tendons'+side,skinhand,375,378,bump=.81),rev=s<0,w=wr,skip=lambda j,i:3<=j<6 and 11<=i<14,ends='first')
 for n,p,q,r,end,rad in fp:
  j=['Little','Ring','Middle','Index'].index(n)
  portion=list(range(j*3,j*3+4))
  web=rootrow[portion+[25-k for k in portion[::-1]]]
  basepts=np.array([p,q,r,end])
  names=phalanges(n,basepts)
  t=V(.16,.26,.333,.394,.53,.61,.667,.735,.83,.916,.966,.988,1)
  radii=V(1.079,.97,1.081,.965,.893,.873,.99,.891,.854,.794,.613,.408,0)
  def makefinger(joints,names,web,rad,t,radii,nailup,angles):
   spline=it.CubicSpline([0,1/3,2/3,1],joints,bc_type='natural')
   centers=spline(t)
   ax=unit(spline(t,1));right=unit(np.cross(nailup,ax));up=np.cross(ax,right)
   q=right[:,None,:]*cos(angles)[None,:,None]+up[:,None,:]*sin(angles)[None,:,None]*.986
   rows=centers[:,None,:]+q*radii[:,None,None]*rad
   if len(angles)==12:
    rows[0]=mix(web,rows[1],.52)+[.52,-.74,.14]
    rows[1]=mix(rows[1],mix(rows[0],rows[2],.59),.44)
   allp=np.concatenate([web[None,:,:],rows])*V(s,1,1)
   def fw(j,i):
    return chain(0 if j==0 else t[j-1],[(0,base),(.15,names[0]),(.258,names[0]),(.405,names[1]),(.599,names[1]),(.75,names[2])])
   # carry the exact palm parametrisation through the web into the first joint
   border=rim if len(angles)==12 else [(9,kk) for kk in portion+[25-k for k in portion[::-1]]]
   ext=np.array([[ix/26,jx/9,extra[jx][ix]] for jx,ix in border])
   aux=np.broadcast_to(ext,(len(allp),)+ext.shape)
   par=np.broadcast_to(np.r_[0,t][:,None,None],(*allp.shape[:2],1))
   def jointpaint(u,v,x,y,z,pu,pv,sgn,f):
    c,h=fingerpaint(u,f)
    pal=skinhand(pu,pv,x,y,z,sgn)[0]
    c=blend(pal,c+mottled(abs(x),y,z),sm(f,0,.271))
    return c,lum(c)+noise(abs(x)*3,z*3)*3.58
   digit=surf(np.concatenate((allp,aux,par),axis=2),'Knuckle '+names[0].split('.')[0],jointpaint,135,293,bump=.76)
   grid(allp,digit,rev=s<0,w=fw,ends='last')
   # curved nail bed
   r=V(.807,.835,.905,.94,.962)
   b=V(-.635,-.32,0,.32,.635)
   p=[]
   for i,z in enumerate(r):
    center=spline(z);T=unit(spline(z,1));X=unit(np.cross(nailup,T));Y=np.cross(T,X)
    radius=np.interp(z,t,radii)*rad
    cap=V(.56,.9,.98,.95,.72)[i]
    nailrow=center+X*(radius*sin(b)*cap)[:,None]+Y*(radius*(.933+.087*cos(b*2)-.161*b*b)+.124)[:,None]
    p.append(nailrow)
   p=A(p)*V(s,1,1)
   grid(p,nail,rev=s>0,loop=False,w=names[-1])
   # nail tips are inset in the pad
  ang=np.linspace(-pi+.415,pi-.415,8)
  makefinger(basepts,names,web,rad,t,radii,[0,1,0],ang)
 # Thumb grows from lateral port in the thenar pad
 rim=[(6,11),(5,11),(4,11),(3,11),(3,12),(3,13),(3,14),(4,14),(5,14),(6,14),(6,13),(6,12)]
 web=A([palm[ii] for ii in rim])
 # axis toward +x. Right vector points up (-h), nailup toward back of hand
 joints=A([[168,574,356.8],[182,568,355.4],[194.66,565.1,356.4],[206.8,562.1,354.2]])
 names=phalanges('Thumb',joints)
 ang=np.linspace(-pi+.66,pi+.66,12,endpoint=False)
 makefinger(joints,names,web,6.15,t,V(1.33,1.15,1.055,.967,.796,.759,.819,.777,.805,.705,.582,.38,0),[0,.86,-.51],ang)
for s in [-1,1]:hand(s)

