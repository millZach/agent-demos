# waxed leather, sole, ankle pad, and individual lace crossings
BC='334346';BD='222f33';BL='485b5d';BS='172126';sole='373537'
B=Chart((725,1460,594,504),(-180,639,180,739),BC)
B.gradient((90,650,90,738),'2b3a3d','35474a','334346','2d3e42')
def boot_half():
 B.shape(BD,(0,639),(54,639),(44,681),(39,691),(29,710),(20,718),(3,719),(0,718))
 B.line('172025',1.2,(48,643),(37,683),(28,703),(18,713),(16,718))
 B.line('435154',1.25,(51,643),(40,684),(30,704),(20,713),(18,718))
 B.shape(BS,(73,687),(130,678),(113,686),(134,684),(111,692))
 B.shape(BD,(84,691),(144,680),(134,687),(119,691),(128,687))
 B.shape(BD,(140,660),(165,688),(155,662))
 B.line('121e21',1.6,(92,736),(91,708,139,696),(185,695))
 B.line('495b5b',1.2,(95,736),(94,710,140,698),(185,697))
 B.shape('415254',(120,716),(140,701),(183,700),(137,704))
 B.line('19252a',1.1,(160,660),(170,686),(178,691))
 B.line('152022',1.2,(-1,715),(32,716,46,730),(53,741))
 B.line(BL,.86,(-1,716),(31,717,45,731),(50,742))
 B.shape('526467',(-1,719),(12,719,22,722),(20,724),(5,724),(-1,723.8))
 B.shape(BD,(-2,734),(59,735),(116,732),(154,734),(184,731),(184,742),(-2,742))
B.sym(boot_half)
tread=Chart((1590,480,446,100),(-180,734,180,752),'403e40')
tread.rect('201e21',-184,731,368,5);tread.rect('534e4c',-184,736,368,2.8)
tread.rect('201e21',-184,749,368,6)
for a in [21,52,67,92,132,158]:
 for j in (a,-a):tread.rect('171619',j-2.1,746.4,4.2,8)
for s,suf in [(1,'.L'),(-1,'.R')]:
 start('Trail boots',s)
 foot='Foot'+suf;shin='Calf'+suf;toe='Toe'+suf
 yaw=.37;u=V(cos(yaw),sin(yaw),0);d=V(-sin(yaw),cos(yaw),0);h=V(0,0,1)
 origin=V(97,10,0)
 def boot(x,y,z):return origin+u*x+d*y+h*z
 def boot_w(p):
  return blend(blend(shin,foot,ss(640,690,p[2])),toe,ss(-22,-55,p[1]))
 def shape_b(rows,tex,expo=.83,ink=.52,capcols=(BS,BS),solemode=False,n=20):
  P=[]
  for j,(z,w,fr,ba) in enumerate(rows):
   row=[]
   angles=ang(n)
   if solemode:
    angles=np.array([0,.07,.146,.215,.28,.33,.39,.427,.44,.462,.5,.542,.634,.73,.822,.91,1])
    angles=np.r_[angles[:-1],2-angles[:0:-1]]*pi-pi
   for a in angles:
    y1=(ba+fr)*.5-signpow(cos(a),expo)*(ba-fr)*.5
    x1=signpow(sin(a),expo)*w
    if z>711:x1*=1-.204*ss(-29,12,y1)
    z1=z
    if solemode:
     z1-=ss(-53,-77,y1)*3.25
     z1-=ss(739,750,z)*ss(-40,-21,y1)*ss(-4.7,-8.5,y1)*8.1
    row.append(boot(x1,y1,z1))
   P.append(row)
  rs=grid(P,lambda i,j:boot_w(P[i][j]),tex,ink,True,False,None if solemode else capcols)
  if solemode:
   cap(rs[0],capcols[0])
   bot=rs[-1]
   for j in range(len(bot)//2):face([bot[j],bot[-j],bot[-j-1],bot[j+1]],capcols[1])
 # visible boot sock, cuff, tongue
 shape_b([(632,14.8,-15,15),(646,15.1,-16,16),(658,16.2,-17,16)],'85503e',.94,.4,(SK4,SUL),False,12)
 rows=[(647,17.6,-19,19),(656,18.5,-20,21),(666,18,-21,22),(678,18.1,-22.8,21),(686,18.9,-25.6,20.2),(692,18.35,-29,20.2),(699,19.1,-35.8,22),(707,20,-45,23.5),(713,21.2,-54,24.2),(716,22.4,-65,25),(720,23.9,-74,25),(727,24.5,-77,26),(737,24.9,-77,26)]
 shape_b(rows,mapped(lambda i,j:B(j/20*360-180,rows[i][0])),.729)
 shape_b([(649,20,-23,22),(650.5,21,-24,24),(664.8,21,-24,24),(667,20,-23,23)],lambda i,j:'405358' if not i else '2b3c40' if j not in [0,19] else '233237',.77,.56,(BD,BS))
 shape_b([(733.8,24.8,-77,27),(735.4,26,-79,28),(739,26.6,-79,28),(748.9,26.61,-79,28),(751.6,25.95,-78,27)],mapped(lambda i,j:tread(j*360/32-180,[734,735.4,739,749,752][i])),.717,.64,('222123','211e22'),True)
 # Curved top of tongue rises above the shaft
 tongue=[(641,11,-16),(642,11,-19.5),(645,12,-23.5),(657,13,-25.4),(665,12.5,-25.6),(674,12,-24.1),(683,11,-25.7),(692,11,-30),(701,12,-38.8),(709,13,-49),(715,13,-62)]
 tl=[[boot(x*w,y+x*x*2.5,z+abs(x)*.6) for x in [-1,-.83,0,.83,1]] for z,w,y in tongue]
 rt=grid(tl,lambda i,j:boot_w(tl[i][j]),lambda i,j:BD if j in [0,3] else '29383b' if i>0 else BL,.42,False)
 # Fold the leather over the top edge and behind the tongue
 flap=[vert(sv(t)+d*.66+h*2.2,weights[t],.25) for t in rt[0]]
 join(rt[0],flap,BL,False,True)
 lining=[vert(sv(t)+d*5,weights[t]) for t in rt[2]]
 join(flap,lining,BD,False,True)
 for j in (0,-1):face([rt[0][j],rt[1][j],rt[2][j],lining[j],flap[j]],BD,j==0)
 start('Laces',s)
 laces=[(657,-27.2,10),(669,-26,10.6),(680,-26.1,10.6),(690,-30.4,10.6),(699,-38.01,10.5),(707,-47.65,11.3),(713,-59.1,11.55)]
 def lace(path,r=1.46,ink=.27,caps=None):
  pts=[boot(*x) for x in path]
  tube(pts,r,lambda i,j:boot_w(pts[i]),lambda i,j:['d65514','ed6c1b','ff8a28','c84b0b'][j],ink,4,V(0,-1,-.34),len(path)!=5 if caps is None else caps)
 for i,((z,y,x),(z1,y1,x1)) in enumerate(zip(laces, laces[1:])):
  for e in [1,-1]:
   off=.52 if e==1 else 3.22
   lace([(e*x,y+5.5,z),(e*(x-1.36),y+.31,z+.35),(.69+1.2*sin(i*1.7),(y+y1)*.5-off,(z+z1)*.5-off*.27+.99*sin(i)),(-e*(x1-1),y1+.02,z1+.42),(-e*x1,y1+5.2,z1+.91)])
 for e in [-1,1]:
  lace([(0,-30,655),(e*8,-30,653.5),(e*12.42,-28.6,652.4),(e*13.43,-28,654.15),(e*12.47,-27.6,655.91),(e*6,-29,656),(0,-30,655.6)],1.45)
  lace([(e*10.4,-21.55,657.4),(e*9.29,-27.6,657.15),(0,-30,655.59)],1.4,0,True)
  lace([(0,-30.3,655),(e*4.2,-31,663),(e*8,-31,666),(e*8.4,-30,669)],1.69)
 ell(boot(0,-31,655.5),(3.62,3.02,3.42),boot_w(boot(0,-31,655.5)),lambda i,j:'fa8127' if i<2 else 'cd4d13',.33,7,4,u,d,h)

