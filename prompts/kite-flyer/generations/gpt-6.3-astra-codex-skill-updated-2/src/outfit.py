from kit import *
OR='da6b32';SEAM='732b13';OSH='893614';HIL='f58f47';DARK='4e2016'
sides=[(1,'L'),(-1,'R')]
def torso(x,y,z):
 return ramp([(147,'Chest'),(184,'Chest'),(218,'Spine.02'),(250,'Spine.01'),(286,'Hips')],z)
def shirt():
 m=Mesh('04  •  Charcoal jersey',torso)
 t=Tile('jersey',240,496,'484147',(-60,120,60,295))
 t.grad([(0,'393238'),(.23,'484147'),(.6,'453e45'),(.97,'393237'),(1,'201b22')])
 t.poly('221b22','-60 125 -39 128 -13 133 0 135 19 131 49 126 60 135 60 280 34 279 18 277 14 264 18 170 13 136 0 144 -18 137 -17 189 -23 175 -16 224 -17 277 -60 278')
 t.slash('1f181f','-3 183 1 193 8 208 14 216',[0,1.7,.7,0])
 t.slash('241c23','-21 266 -5 257 12 243 18 228',[.1,1,2.7,1])
 t.poly('211920','-20 262 -9 268 20 258 0 274 -7 272')
 t.poly('241e25','-53 278 -29 281 -19 280 -5 284 13 280 24 284 48 275 59 291 -60 295')
 t.slash('241e25','-55 273 -37 277 -14 280',[5,2,0])
 rows=[(125,29,32,1),(128,31,34,1),(134,42,39,1),(146,53,42,1),(166,60,46,.93),(187,59,46,.94),(219,53,45,.9),(247,51,45,.9),(264,50,43,.9),(277,49,42,.9),(280,52,45,.89),(284,52,45,.91),(289,48,41,.96),(295,46,40,1)]
 rings=[];uv=[];n=24
 for j,(z,rx,ry,pw) in enumerate(rows):
  r=[];u=[]
  for i in range(n):
   a=tau*i/n;d=cos(a);x=rx*signpow(sin(a),pw)
   y=-ry*signpow(d,pw)-3-2*smooth(245,282,z)
   zz=z+(9.4*max(d,0)**2-3*max(-d,0))*(1-smooth(125,151,z))
   if j>=9:zz+=1.35*sin(5*a+1.2*j)
   r.append(m.v((x,y,zz)));u.append(t.uv(x,zz))
  rings.append(r);uv.append(u)
 m.grid(rings,lambda i,j:t if i<6 or i>=18 else '343036',lambda i,j:.68 if (i<3 or i>=21 or j>7) else 0,True,uv=lambda i,j:uv[j][i%n])
 # rib at collar
 ring=[]
 for d,z in [(.94,0),(.99,-.7),(1.04,.1),(1.07,3.8),(1.06,4.7)]:
  ring.append([m.v(A(0,-3,z)+(m.V[i]-A(0,-3,0))*A(d,d,1)) for i in rings[0]])
 m.grid(ring,lambda i,j:['241b20','544951','494148','1b151b'][j],.29,True)
def jacket():
 m=Mesh('05  •  Flight jacket',torso)
 # from facing, around side to spine
 t=Tile('shell',500,439,OR,(0,110,160,271))
 t.grad([(0,'d15e2c'),(.2,'db6b32'),(.63,'db6b32'),(.92,'d76a32'),(1,'c9602e')])
 t.poly('8e3918','48 143 74 122 97 141 103 165 117 177 113 198 124 189 113 224 124 245 96 237 93 259 58 252 62 221 42 242 48 210 36 225 47 193')
 t.poly('732b15','53 179 71 130 85 138 105 173 88 225 66 257')
 t.poly('973b16','45 194 38 238 25 207 32 216')
 t.poly('873313','15 116 7 137 8 147 5 140 4 121')
 t.slash('953714','27 114 17 120 14 131',[5,2,0])
 t.slash('672711','33 191 39 163 46 147',[.1,1.7,.1])
 t.slash('f3873d','14 117 31 126 49 132 75 134 97 133 122 128 141 119',[1,2.1,.2,1.6,1])
 t.slash('953714','16 118 35 128 54 134 75 136 97 135 120 130 142 120',[.2,.66,.04,.66,.25])
 for dx in [0,1]:
  t.line(['873314','ff9548'][dx],[.9,.45][dx],[(8+dx*.75,155),(8.6+dx*.75,186),(8+dx*.75,218),(8.5+dx*.75,265)],True)
  t.line(['833719','f28943'][dx],[1,.5][dx],[(33+dx*.73,162),(34+dx*.73,175),(33+dx*.73,198),(34+dx*.73,220),(34+dx*.73,253)],True)
  t.line(['a1441e','e4773b'][dx],[1,.5][dx],[(135+dx*.8,160),(134+dx*.8,190),(135+dx*.8,233),(134+dx*.8,267)],True)
 t.poly(OR,'34 110 114 110 114 140 104 141 86 142 62 142 47 142 34 142')
 t.slash('ee853b','33 127 39 128 46 131 57 132',[.7,1.7,1.2,0])
 t.slash('963d15','33 128 39 129 46 132 57 133',[.4,.58,.45,0])
 t.slash('ec8439','93 133 106 131 114 129',[0,1.5,.82])
 t.slash('963d15','93 134 106 132 114 130',[0,.5,.4])
 t.slash('a84721','75 119 75 128 75 139',[0,1.1,0])
 t.slash('7e2c11','160 139 160 177 160 216',[0,1.3,.1])
 t.slash('913d1b','132 115 150 120 160 124',[.1,1.75,1.2])
 t.slash('742915','104 165 113 203 120 231',[.1,2.8,0])
 t.poly('913717','108 256 114 245 111 211 123 253')
 t.poly('db6a30','114 234 126 254 124 237 118 219 113 205')
 for col,y,w in [('fc924d',-1,1.4),('9f3716',-2,.5),('652411',.46,1.16),('f4813d',1.4,.68)]:
  t.line(col,w,[(1,161+y),(18,162+y),(34,164+y),(63,169+y),(100,168+y),(123,164+y),(143,162+y),(162,161+y)],True)
 t.line('9b431c',.9,'6 252 76 253 160 253')
 t.line('e98240',.4,'8 254 76 254 160 254')
 t.line('9b431c',.72,'7 265 70 266 160 266')
 t.line('f78742',1.3,'0 267 65 268 160 268')
 t.poly('d3652c','0 110 3.4 110 5.3 179 5 269 0 270')
 t.line('963719',.57,'4.5 114 4.9 164 5.7 268')
 t.line('f68640',.68,'1 128 1.4 198 1.35 267')
 # asymmetric diagonal dart on back
 tb=Tile('starboard',500,439,OR,t.box,scale=1).load(np.array(t.final()))
 tb.poly('843216','159.9 235 140 213 150 237 160 249')
 t.poly('843216','160 235 146 252 158 252 160 249')
 rows=[(116,30,29,5,17.3),(122,43,32,3,18.2),(129,61,37,1,21),(135,76.6,40,0,21.7),(148,77,45,0,20),(163,73,48,-1,20),(182,67,50,-1.8,20),(202,62,49,-2.5,20),(222,59,48,-3.4,20.5),(240,59.8,47,-4,20.7),(252,61,47.5,-4,20.6),(264,62,48,-4,20.5),(267.4,62,48,-4,20.5)]
 N=18
 for s,side in sides:
  grid=[];uv=[]
  for j,(z,w,ry,cy,gap) in enumerate(rows):
   q=[];tuv=[]
   for i in range(N+1):
    u=i/N
    a0=math.asin((gap/w)**(1/.835));a=lerp(a0,pi,u)
    d=cos(a);x=s*w*signpow(sin(a),.835);y=cy-ry*signpow(d,.91)
    zz=z+(21*max(0,d)**3-4*max(0,-d)**2)*(1-smooth(116,156,z))
    if j==0:zz-=2.8*sin(a)**2
    if j<5:y-=max(0,d)*[15,13,10,6,4.4][j]
    if i==0:y-=.95
    q.append(m.v((x,y,zz)));tuv.append(t.uv(160*u,zz))
   grid.append(q);uv.append(tuv)
  m.grid(grid,t if s==1 else tb,.92,flip=s<0,uv=lambda i,j:uv[j][i])
  front=[m.V[r[0]]+A(0,-.26,0) for r in grid]
  tube(m,front,.42,'511e10',4,b=torso)
  # hem lining inside open edges and front folds
  for edge,rev,dx,dy,dz in [([q[0] for q in grid],s==1,0,3,.05),(grid[-1],s<0,-3,0,-.2),(grid[0],s==1,-2,0,1)]:
   r=[]
   for i in edge:
    x,y,z=m.V[i]
    r.append(m.v([x+s*dx*abs(x)/62,y+dy-(y+3)*abs(dx)/47,z+dz]))
   m.grid([edge,r],'793316',.24,flip=rev)
 collar(m)
def collar(m):
 t=Tile('Standing collar',336,100,OR,(0,0,100,25))
 t.grad([(0,'ec7736'),(.3,'de6d32'),(.96,'cc5d2b'),(1,'a9471b')])
 t.line('f89249',.55,'1 22 1 1 100 1')
 t.line('7a2e12',.55,'2.8 25 2.8 2.4 100 2.4')
 t.slash('8f3516','0 23 19 22 46 24 71 22 100 23',[.4,2,.6])
 n=32;G=[]
 for k,(w,dep,h) in enumerate([(26.8,27,1),(27,27,0),(29.2,29,-.045),(30.4,31,.075),(29.5,31.3,.84),(29,31.4,1.18)]):
  ring=[]
  for i in range(n+1):
   u=i/n;a=lerp(.63,2*pi-.63,u);d=cos(a)
   x=w*sin(a);y=4-dep*d-(12+5*h)*max(0,d)
   z=109.2+3.9*d+8*max(0,d)**3+19.5*h+(3.9*max(0,d)*h)
   ring.append(m.v((x,y,z),'Chest'))
  G.append(ring)
 m.grid(G,lambda i,j:['813619','ad4e22','ef843e',t,t][j],.53,uv=lambda i,j:(min(i,n-i)*2/n,[1,0,0,0,.8,1][j]))
 for i in (0,-1):
  m.f([row[i] for row in G],'a54118',ink=.32,flip=i==0)
def sleeves():
 t=Tile('Sleeve',390,300,OR,(-100,0,100,100))
 t.grad([(0,'c75a2a'),(.23,'da6b32'),(.8,'d76630'),(1,'bd5224')])
 for s in (-1,1):
  def p(X):return path(X)*[s,1]
  t.poly('873213',p('0 35 15 60 18 17 25 56 39 71 21 72 35 79 23 93 59 84 69 86 78 89 100 89 100 102 0 102'))
  t.poly('6d2511',p('0 22 8 47 15 60 7 53 0 55'))
  t.poly('9e3c19',p('34 78 47 73 42 46 51 66 53 79 46 91 26 88'))
  t.slash('863013',p('46 79 57 86 75 85 98 93'),[0,3,7,0])
  t.slash('823113',p('96 24 86 35 76 41'),[.1,3.6,0]) if s==1 else None
  t.poly('853416',p('98 48 69 51 84 48 96 46')) if s==1 else None
  t.slash('703013',p('59 54 76 50 95 49'),[0,2.4,0])
  t.line('803313',1.25,p('1 3 48 3 82 3 100 3'))
  t.line('f78b46',.65,p('1 4 48 4 82 4 100 4'))
 cuff=Tile('Cuff',376,104,'f28d46',(-100,0,100,100))
 cuff.grad([(0,'ad4721'),(.13,'f39349'),(.45,'f58f48'),(.81,'f18c47'),(1,'bf5a28')])
 for s in [-1,1]:
  def p(X):return path(X)*[s,1]
  cuff.poly('be5825',p('0 0 25 0 13 33 31 24 19 43 25 66 19 87 65 82 85 100 0 100'))
  cuff.slash('963a14',p('0 17 22 5 72 8 105 10'),[8,2,0])
  cuff.slash('923b18',p('70 92 50 92 26 96 15 94'),[0,3.4,4])
  cuff.slash('b75323',p('100 46 88 45 77 56'),[9,4,0])
  cuff.line('ffad5e',1,p('9 19 41 11 74 13 100 17'),True)
 for s,side in sides:
  m=Mesh('06  •  Rolled sleeve '+side,'UpperArm.'+side)
  def b(z,x):
   up=wt('Clavicle.'+side,'UpperArm.'+side,smooth(128,162,z)*.61+smooth(70,92,abs(x))*.39)
   return wt(up,'Forearm.'+side,smooth(187,226,z))
  n=16;G=[];uv=[]
  for j,(x,y,z,rx,ry,ang,u) in enumerate([(66,3,164.2,30.7,29.8,72,0),(69.5,3,165.4,31.2,30.6,70,4),(76,4,169,31,31,60,15),(81,4,175,30,30,49,29),(85,5,183,29.8,29.4,35,42),(88,6,188,31,30,33,49),(91,6,194,30.8,29,26,58),(94,6,199,33.2,30,25,64),(97,6,207,33.2,30,26,74),(100,6,212,31.2,26,27,82),(103,5,215,27.2,24,28,88),(106,4,221,25,22,29,100)]):
   row=[];ur=[]
   for i in range(n):
    a=tau*i/n;ang0=radians(ang);dx=(rx-2.85*smooth(166,193,z))*cos(a);dy=(ry-2.65*smooth(166,193,z))*sin(a)
    dr=sin(4*a-j*.65)*smooth(148,201,z)
    if j==0:dr=0
    xx=s*(x-1.3*smooth(166,193,z)+(dx+dr)*cos(ang0));yy=y+dy;zz=z-sin(ang0)*dx+dr
    row.append(m.v((xx,yy,zz),b(z,xx)))
   G.append(row)
  m.grid(G,t,.8,True,flip=s<0,uv=lambda i,j:(i/n,[0,.04,.15,.29,.42,.49,.58,.64,.74,.82,.88,1][j]),cap=('a4481b','923a1a'))
  G=[]
  for j,(off,r,ry) in enumerate([(-10,23,20),(-11,26,23),(-8,27.4,24.5),(-2,27,24),(4,28,25),(9,26.8,23),(10.4,24.5,21),(9,18,17)]):
   row=[]
   for i in range(n):
    a=tau*i/n;dx=(r-1)*cos(a);dy=ry*sin(a)
    p=A(111*s,2,227)+A(.49*s,-.15,.86)*(off*1.095)+A(.868*s,0,-.494)*dx+A(.08*s,1,.14)*dy
    p[2]+=.87*sin(a*3+.2*j)
    row.append(m.v(p,'Forearm.'+side))
   G.append(row)
  m.grid(G,lambda i,j:cuff if j<6 else '8c391c',.64,True,flip=s<0,uv=lambda i,j:(i/n,[0,.04,.16,.46,.69,.91,1,1][j]))
def hands_arms():
 T=Tile('Hands',768,768,scale=1).load(np.load('work/palm.npy'))
 T2=Tile('Forearm',384,384,scale=1).load(np.load('work/arm.npy'))
 # Ink along finger pads and across the arch of the palm
 T.box=(0,0,608,608)
 T.poly('e6a47e','389 468 397 461 404 449 417 448 435 447 454 450 467 451 453 454 442 460 430 469 422 485 417 512 412 490 411 474 407 466')
 T.slash('c27c5b','402 453 421 456 441 452 470 442',[0,5,8,0])
 T.poly('e9a681','471 428 506 415 491 436 478 446 457 453 428 462 422 473 425 456 444 448')
 T.slash('a65940','410 452 426 456 449 450 473 444',[0,2.6,2.8,0])
 T.slash('c88160','337 467 373 453 403 443 423 426',[0,2.9,2.2,0])
 T.slash('d28b69','307 422 340 406 388 396 437 387 467 390',[1,8,12,9,2])
 for p in ('333 413 343 426 346 431','361 405 372 415 374 423','407 396 407 408 405 415','445 389 443 399 438 407'):
  T.slash('ca8462',p,[0,2.8,.2])
 T.slash('d18b67','406 529 407 547 418 569',[0,2,0])
 T.slash('ffd7ae','460 479 455 495 455 512',[0,2,0])
 T.slash('cd7e5c','111 128 121 145 145 157',[.1,4,0])
 for p in ('110 156 123 166 125 175','155 155 164 166 167 179','197 148 199 159 197 170','237 145 236 154 233 165'):
  T.slash('d8906f',p,[0,3,0])
 T2.slash('cc8765','164 381 157 358 150 329',[0,1.75,0])
 H=pickle.load(open('work/armdata','rb'))
 for s,side in sides:
  h=H[side];m=Mesh('07  •  Palm and forearm '+side,'Hand.'+side)
  for i,v in enumerate(h['verts']):
   w={k+'.'+side:val[i] for k,val in h['weights'].items() if val[i]>1e-5}
   # Narrow the wrist gently without a hard transition at the carpus.
   centre=A(s*151,-12,310)
   ax=unit(A(.495*s,-.14,.86));along=(v-centre)@ax
   delta=v-centre-ax*along
   m.v(v-.057*math.exp(-((along+2)/19)**2)*delta,w)
  for j,(f,u) in enumerate(zip(h['faces'],h['uv'])):
   isArm=j>=len(h['faces'])-h['arm_faces']
   m.f(f,T2 if isArm else T,u*[1,-1]+[0,1],.82 if isArm else .57,flip=True)
def makebody():
 shirt();jacket();sleeves();hands_arms()
 import lower
 lower.chinos()
 import gear
 gear.build()
 import boots
 boots.build()
