# Sphagnum drapes, in bunches with hanging tendrils
for s in (1,-1):
 S=side(s)
 def trapweight(p):
  return weights(abs(p[0]),'Chest',(45,84,'Clavicle'+S),(85,126,'UpperArm'+S))
 loft('Trapezius'+S,'arm',[(s*x,y,h,r,d) for x,y,h,r,d in [(27,630,130,30,30),(49,641,135,49,45),(71,649,147,54,47),(91,655,158,50,45),(105,656,166,44,42),(129,657,174,31,31),(145,657,178,11,11)]],trapweight,14,skin,axis=Y)

 for k in (0,1):
  # points around shoulder girdle, front, top & back
  w='UpperArm'+S
  if k==1:w='Forearm'+S
  for j in range(2 if k else 3):
   if not k:
    if j==0: base=V(s*87,607,126);middle=V(s*89,586,168);end=V(s*96,593,227)
    if j==1: base=V(s*88,685,114);middle=V(s*91,714,153);end=V(s*95,714,220)
    if j==2: base=V(s*51,642,105);middle=V(s*106,651,117);end=V(s*142,674,164)
    a=find('Brachium'+S)
    if j==0:
     base=V(s*70,630,119);middle=V(s*87,589,149);end=V(s*93,591,211)
    if j==1:
     base=V(s*72,675,118);middle=V(s*91,717,149);end=V(s*95,711,210)
   else:
    if j==0:base=V(s*143,643,290);middle=V(s*154,615,308);end=V(s*160,601,349)
    else:base=V(s*153,691,299);middle=V(s*156,703,320);end=V(s*165,696,368)
   for i in range(5 if j<2 else 4):
    lateral=(X*s if j<2 else Y)
    off=(i-2)*5.2
    b=base+off*.63*lateral+V(0,0,5.)
    m=middle+off*lateral+Y*(rand(-4,3))+Z*rand(-6,5)
    e=end+off*lateral*1.1+Y*(rand(-5,5))+Z*rand(-23,22)
    if j==2:e-=Z*rand(3,15)
    dangling=(rand(25,88) if not k else rand(13,47)) if j<2 else rand(8,24)
    if i==2:dangling*=1.25
    r0=rand(3.2,5.9)
    path0=[b,lerp(b,m,.6)-Z*6,m,lerp(m,e,.56),e,e+Z*dangling*.48,e+Z*dangling*.74,e+Z*dangling*.91,e+Z*dangling]
    radius=[.75,1.11,1.24,1.16,.72,.4,.48,.21,.047]
    rows=[(*(v+V(rand(-1.7,1.7),rand(-2,2),0)),r*r0) for v,r in zip(path0,radius)]
    loft('Drapery'+S,'moss',rows,w,5,axis=X if j<2 else Y,twist=2.5,focus=.84)
    if j<2 and i%2==0:
     o=V(0,-1 if j==0 else 1,0)
     r=rand(15,48);r0=rand(3,4.3)
     b0=lerp(m,e,.32)+o*3
     loft('Vine'+S,'moss',[(*b0,r0),(*(b0+o*5+Z*12),r0*1.25),(*(b0+Z*r*.83+o*5+X*s*4),r0*.62),(*(b0+Z*r*1.42+X*s*4+o*4),.41)],w,4,focus=.75)
# a cluster of five saffron mushrooms on left shoulder
for j,(x,y,h,r,tilt) in enumerate([(102,596,144,15,-.32),(155,621,150,13,.20),(128,592,153,12,.08),(108,581,167,13,-.12),(142,591,172,14,.31)]):
 c=V(x,y,h)
 d=unit(V(tilt*.7,-.08,-1))
 e1=unit(np.cross(Y,d));e2=unit(np.cross(d,e1))
 w='UpperArm.L'
 start=c-d*17+V(-10,24,0)
 loft('Stipe','stem',[(*start,r*.31),(*(c-d*9+V(-2,3,0)),r*.22),(*(c-d*3),r*.18),(*c,r*.4)],w,7,focus=1.45)
 grid=[]
 for t,rad in [(0,.11),(.02,.71),(.095,1),(.21,.94),(.5,.59),(.63,.2)]:
  row=[]
  for i in range(13):
   u=i/13*2*pi
   row.append(c+r*(d*(t+.034*sin(u*3+j))+(e1*cos(u)+e2*sin(u))*(rad*(1+.041*cos(u*4+j)))))
  grid.append(row)
 add('Honeycap','fungus',grid,w,focus=2)
# Fine trailing tips, little side leaflets breaking up the drape
random.seed(5671)
for g in list(shapes):
 if not g['name'].startswith('Drapery'): continue
 if g['p'][0,:,2].mean()<124: continue
 s=-1 if g['name'].endswith('R') else 1
 k=g['p'][0,:,2].mean()>200
 d=1 if g['p'][2,:,1].mean()>660 else -1
 for i in range(2 if k else 3):
  m=rand(2.25,4.85)
  start=surf(g,m,rand(-150,140))
  start=lerp(start,lerp(g['p'][int(m)].mean(axis=0),g['p'][int(m)+1].mean(axis=0),m%1),.91)
  e=rand(12,33) if i!=1 else rand(50,86)
  t=V(s*rand(-8,9),d*rand(3,8),e)
  r=rand(2.4,4.4) if i!=1 else rand(1.25,2.1)
  loft('Frond'+side(s),'moss',[(*start,r*.53),(*(start+t*.27+Y*4*d),r),(*(start+t*.72+X*s*rand(-3,3)),r*.68),(*(start+t),.23)],g['w'][0][0],4,axis=X,twist=.9,focus=.82)
for s in (1,-1):
 S=side(s)
 for k,y,h,x,w in [('Shoulder',593,197,94,'UpperArm'),('Cuff',607,337,157,'Forearm')]:
  for j,back in enumerate(['Near','Far']):
   P=V(x*s,(716 if k=='Shoulder' else 699) if j else y,h)
   if k=='Cuff' and j:P[2]+=15
   b=bone('Moss.'+k+back+S,P,P+V(0,0,47),w+S)
   for g in shapes:
    if g['mat']!='moss' or g['name'][-2:]!=S:continue
    p=g['p']
    if (p[:,:,1].mean()>656)!=bool(j):continue
    if w+S not in g['w'][0][0]:continue
    g['w']=[[weights(q[2],w+S,(P[2]-22,P[2]+24,b)) for q in ring] for ring in p]
