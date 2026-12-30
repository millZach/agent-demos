group='Canvas cargos'
def pants(x,d,z):
 if z<422:
  return weights('Pelvis','Thigh.#',step(z,307,393)*step(x,1,25))
 if z<550:return weights('Thigh.#','Shin.#',step(z,446,518))
 return weights('Shin.#','Boot.#',step(z,635,683))
bone=pants
# folded hips open into two continuous leg tubes
crotch={}
seat=[(287,50,45,41),(301,54,48,42),(317,59,49,42),(335,65,49,44),(346,68,48,43),(354,69,47,42),(362,70,46,41)]
leg=[(36,-4,374,35.7,44),(39,-4,388,36,44),(44,-5,412,36.5,43),(49,-6,438,36,41),(54,-6,461,35.4,40.5),(57,-6,476,35,40),
 (60,-5,488,34,39.6),(64,-2,506,32.7,38.8),(68,1,521,33,36),(72,3,542,35,39),(76,4,555,36,40),
 (79,5,566,34,38),(82,7,583,31,31),(85,7,592,32,34),(87,7,601,34,37.7),(89,7,610,30,33),(91,7,618,25,28),
 (92,7,622,24,25),(93,7,625,21,21),(94,7,626,18.3,20),(95,7,631,18,20),(97,7,641,17.8,19.3),(97,7,644,16,18)]
tops=[]
for side in (1,-1):
 rows=[]
 def middle(z,d):
  key=(z,round(d,4))
  if key not in crotch:crotch[key]=vertex([0,d,z],'Pelvis')
  return crotch[key]
 for j,(z,rx,fr,bk) in enumerate(seat):
  row=[]
  for i in range(15):
   t=pi*i/14; a=step(z,323,364)
   x=rx*mix(sp(sin(t),.83),sp(sin(t),1.36),a)
   d=-(fr if i<7 else bk)*sp(cos(t),.93)
   d+=a*(7*step(abs(i-7),4.2,7)*cos(t))
   row.append(vertex((x,d,z)) if 0<i<14 else middle(z,d))
  rows.append(row)
 grid(rows,quad(lambda i,j:((7+25*i)*1.12,1610+(seat[j][0]-273)*1.12)),loop=False)
 tops.append(rows[0])
 last=rows[-1]
 for i in range(1,6):last.append(middle(362+6*sin(pi*i/6),34.5-i*12.3))
 # seat to thigh transition
 below=[last]
 for j,(x,d,z,r,t) in enumerate(leg):
  pts=ring((x,d,z),(r,t),20,k=.91,t0=-pi/5)
  rr=[]
  for i,p in enumerate(pts):
   a=i*pi/10
   q=step(z,430,500)*step(z,625,601)
   if side==-1:a+=1.8
   p+=V([2.0*sin(a*4+j*.7)*q,1.6*sin(3*a-j*.87)*q,q*(5.3*sin(2*a-j*.83)+3.4*sin(a+j*.92))])
   if j<=1:p[0]+=1.55*step(p[0],14,0)
   if z>=625:p[2]+=1.6*sin(a-.8)
   rr.append(vertex(p))
  below.append(rr)
 grid(below,quad(lambda i,j:(1.12*(7+25*i+ (0 if side==1 else step(j,4,9)*sin(i*pi/10)*21)),1610+1.12*((leg[j-1][2] if j else 362)-273+(0 if side==1 else (13*sin(i*.65+j*.23)*step(j,4,10)*step(j,20,13)))))),cap=(None,'b69a79'))
 # pocket buckles and piped flap
 a=radians(12.5)
 o=V([79,-11,434]);u=V([.42,.905,-.075]);n=V([.9,-.42,-.19]);h=norm(np.cross(n,u));u=norm(u);n=norm(np.cross(u,h))
 # angled axes: u goes toward back, h goes down and slightly outward
 pocket=roundrect(27.4,42,6)
 panel(o,u,h,pocket,[(-16,.92),(-3,1),(8.7,1),(10.6,.96),(11,.87),(11.05,.83)],['ad9275','c8ab89','987e63','ebd5b6','c6aa8b'],cap=('c8ae8a','efdec7'))
 po=o-h*28+n*10
 flap=[(-28,-10),(-26,-12),(26,-12),(28,-10),(28,7),(25,11),(0,17),(-25,11),(-28,7)]
 panel(po,u,h,flap,[(-7,1),(.95,1),(2,.96),(2.05,.86),(2.1,.82)],['bfa685','8f725a','f2dfc3','c2a488'],cap=('b5906f','f7e6ce'))
 pin=po+n*2.1+h*9
 sweep([list(pin)+[3.3],list(pin+n*1.1)+[3.3],list(pin+n*1.7)+[2.4]],['694d32','a0865e'],N=10,cap='866d4d')
side=1
face(tops[0]+tops[1][-2:0:-1],'b2997a',False,True)
group='Storm boots'
def shoeweight(x,d,z):
 if z<682:return weights('Shin.#','Boot.#',step(z,641,685))
 return weights('Boot.#','Toe.#',step(d,-28,-55-27*step(z,744,713)))
bone=shoeweight
for side in [1,-1]:
 # horizontal outline relative to ankle
 ang=radians(13)
 U=V([cos(ang),sin(ang),0]);Y=V([-sin(ang),cos(ang),0]);Z=V([0,0,1])
 def boot(x,d,z):return V([101,8,z])+U*x+Y*d
 def shell(p,col,cap,k=.72,t=20,sole=False):
  rows=[]
  for z,fore,bk,r in p:
   row=[]
   for i in range(t):
    a=i*2*pi/t
    d=mix(-fore,bk,.5-.5*sp(cos(a),k))
    width=r*sp(sin(a),k)*(1-.145*step(d,-34,4))
    y=z-2.5*step(d,-63,-83)*step(z,716,733)
    if sole:y-=3.8*step(z,734,746)*exp(-((d+16)/14)**2)
    row.append(vertex(boot(width,d,y)))
   rows.append(row)
  return grid(rows,col,cap=cap)
 main=[(640,19,19,16),(645,20,20,18.4),(655,22,22,19.6),(672,23,21,19.1),(681,23,22,20),(686,25,25,20.5),(690,24,24,20.2),(696,30,25,21.1),(702,36,27,21.7),(710,47,28,22.4),(714,55,28,23),(716,68,29,23.6),(719,76,29,24.2),(725,80,29,24.9),(734,80.5,28,25),(738,79,26,24.7)]
 shell(main,quad(lambda i,j:(596+2*(4+190*i/20),1610+(main[j][0]-580)*2)),('18282d','162326'))
 shell([(646,19,19,19.8),(648,23,23,22),(650,24,24,22.6),(663,23,24,22),(666,22,23,21.5),(667,21,21,20)],['142123','3b5357','293f43','19292f','0c181c'], '142529')
 # toe and heel rand
 base=[(734,80.5,28,25.1),(736,83,30,26.5),(738,84,31,27),(740,84,31,27),(747,84,31,27.2),(749,83,30,26)]
 shell(base,['10191c','212327','50464b','373539','1a1920'],'1c1b20',.65,24,True)
 for y,r,rx in [(-71,9,19),(-55,6,24),(-40,6.4,24),(-26,5,21),(2,6,19),(17,6.5,18.7)]:
  z=752 if y>-70 else 750
  # tread blocks
  panel(boot(0,y,z),U,Y,roundrect(rx,r,2),[(-7,.99),(-.8,1),(0,.95)],['201e24','16161a'],cap='27262b')
 # leather tongue and laces
 tab=[(643,-24.6,9.5),(648,-25,11),(660,-25,11),(674,-24,10),(685,-26,10),(696,-30.5,11),(702,-37,12),(710,-48,13),(714,-56,14),(717,-64,15),(722,-66,15)]
 rows=[]
 for z,d,x in tab:rows.append([vertex(boot(a*x,d+3*a*a,z+1.5*a*a)) for a in (-1,-.8,0,.8,1)])
 inner=[[vertex(pos(v)+Y*3.2+Z*1.55) for v in (row[0],row[-1])] for row in rows]
 closed=[row+[ir[1],ir[0]] for row,ir in zip(rows,inner)]
 grid(closed,lambda i,j:['182529','26393d','26393d','142124','152125','172526','192c31'][i],loop=True,cap='1c2d32')
 eyelets=[(655,-23.6,11),(669,-22.3,10.8),(681,-22.8,11),(692,-26.1,11.8),(702,-35.3,12),(710,-46,12.6),(715,-57,13)]
 for sign in [-1,1]:
  for k,(z,d,x) in enumerate(eyelets):
   u=norm(Y+Z*(k*.10))
   # ferrules
   a=boot(sign*x,d,z)
   sweep([a+u*2.7,a-u*1.6],'745131',2.65,N=7,cap='a07641')
   if k==len(eyelets)-1:continue
   z1,d1,x1=eyelets[k+1];p2=boot(-sign*x1,d1,z1)
   l=1 if sign>0 else -1
   mid=(a+p2)*.5-V([0,4.6+.63*l,(k/6)**2*5+1.1*l])
   sweep([a-u*1.6,mid,p2-u*1.6],'ec6c19' if l==1 else 'cd5116',1.48,N=5,num=4)
  sweep([boot(sign*10,-25,655),boot(sign*3,-28.5,655),boot(sign*2.5,-29,659),boot(sign*7,-29,666)],'ed6816',1.72,N=5,num=6)
 oval(boot(0,-28,655),(3.8,2.1,3.5),'c84d14',8,4)
side=1
