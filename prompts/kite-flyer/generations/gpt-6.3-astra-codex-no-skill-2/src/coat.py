side=1
group='Portrait'
def neck(x,d,z):
 if z>110:return weights('Neck','Chest',step(z,110,131))
 return weights('Neck','Head',step(z,100,82))
def uvloft(pts,func,N=24,w=None,cap=True,k=1):
 rows=[];uv=[]
 for p in pts:
  vs=ring(p[:3],p[3:],N,k=k)
  rows.append([vertex(x,w) for x in vs]);uv.append([func(*x) for x in vs])
 grid(rows,quad(lambda i,j:uv[j][i%N]),cap=cap)
uvloft([(0,4,75,15,19),(0,4,87,18,20),(0,3,101,18,21),(0,2,112,19,22),(0,1,119,20,23),(0,0,126,30,29),(0,0,132,39,31),(0,0,144,40,33)],lambda x,d,z:(1236+176+4*x,1024+4*(z-67)),w=neck,cap='df9775')
def torso(x,d,z):
 if z<212:return weights('Chest','Spine',step(z,169,212))
 return weights('Spine','Pelvis',step(z,227,296))
group='Midnight tee'
bone=torso
# neckline
def scoop(q,j,i):
 x,d,z=q
 return V([x*(1-.20*step(abs(x),15,33)*step(z,150,125)),d*(1.-.12*step(abs(x),15,29)*step(z,150,125)-.19*step(d,0,10)*step(z,280,260)),z+max(-cos(i*pi/16)*-1,0)**2*[13,13,13,12,9,3,0,0,0,0,0,0,0,0,0,0,0,0,0][j]])
shirt=[(0,0,122,29,30.5),(0,0,121,31,33),(0,0,122,34,34),(0,0,128,45,37),
 (0,0,129,47,36.4),(0,0,143,60,39),(0,-2,164,62,43.7),(0,-3,188,57,45),(0,-3,204,54,44),
 (0,-3,227,53,46),(0,-2,248,52,49),(0,-2,262,52,50),(0,-2,271,51,50),(0,-2,274,53,51),(0,-2,278,51,50),
 (0,-2,281,48,48),(0,-2,285,51,47),(0,-1,291,48,44)]
def shirtcol(i,j):
 if j<4:return ['261b24','584950','483e45','241c27'][j]
 return [(1600+(pos(q)[0]+95)*2.3,1024+(pos(q)[2]-120)*2.3) for q in [sr[j][i],sr[j][(i+1)%32],sr[j+1][(i+1)%32],sr[j+1][i]]]
sr=[[vertex(scoop(q,j,i)) for i,q in enumerate(ring(p[:3],p[3:],32,k=.89))] for j,p in enumerate(shirt)]
throat=[vertex(pos(v)*V([.67,.62,1])+V([0,0,3])) for v in sr[0]]
grid([throat,sr[0]],'302630',cap=('2c2530',None))
grid(sr,shirtcol,cap=(None,'352a35'))
group='Mandarin jacket'
# half coat: width, front, back, placket x, y
coat=[(31,34,32,16,115),(35,34,32,17,120),(60,40,37,18.5,128),(77,43,41,19,135),(73,48,44,20,148),
 (70,50,46,20,161),(67,51,46,20,170),(64,51,44,20,193),(61,50.5,43,20,209),(58,51,43,20,229),
 (60,53,45,20,242),(62,54,46,20,253),(63,55,46,20,265),(62,54,45,20,268)]
def jacketrow(p):
 rx,fr,bk,x,z=p;out=[]
 a0=asin((x/rx)**(1/.82))
 for i in range(19):
  t=mix(a0,pi,i/18)
  d=-sp(cos(t),.82)*(fr if t<pi*.5 else bk)
  if z<135:d=min(d,-(36+.28*(z-115))*step(t,1.32,a0)) if t<1.32 else d
  xx=rx*sp(sin(t),.82)
  out.append(V([xx,d,z+step(z,135,115)*step(t,1.5,a0)*12]))
 return out
for side in (1,-1):
 pts=[jacketrow(p) for p in coat]
 rows=[[vertex(p) for p in row] for row in pts]
 grid(rows,quad(lambda i,j:(3.5*(5+i*199/18),1024+3.5*(coat[j][4]-108))),loop=False)
 # placket binding
 front=[]
 for o in pts:
  u=norm(o[1]-o[0]);n=V([u[1],-u[0],0])
  front.append([vertex(o[0]+u*a+n*b) for a,b in [(-.2,-5),(-.8,0),(-.2,1.3),(1,1.6),(7.4,1.6),(8.25,1.5),(9.4,1.25),(10,-1)]])
 grid(front,lambda i,j:['8a361b','6d2814','ff9a49','e87530','9f3f1b','f58236','903216','77341f'][i],loop=True,cap='8a381c')
 # hem inner return
 bot=[rows[-1],[vertex(p*V([.89,.89,1])) for p in pts[-1]]]
 grid(bot,'7d331c',loop=False)

 # Stand collar shares its outside lower edge with the yoke
 coll=[]
 for j,(rx,ry,colx,zfront,zback) in enumerate([
  (24.5,26,16,137,127),(27.5,29.3,16.5,130,119),(29,30,16.3,121,104),
  (29.4,31,16.3,119.2,102.6),(31.4,33.3,16.8,118.8,102.4),
  (31.7,33.6,16.8,119.6,103.3),(31.7,33.65,16.8,120,103.8)]):
  row=[]
  for i in range(19):
   a0=asin((colx/rx)**(1/.82)); t=mix(a0,pi,i/18)
   x=rx*sp(sin(t),.82)
   d=-ry*sp(cos(t),.82)-step(t,1.5,a0)*[3,3,5,5.3,5.6,5.6,5.8][j]
   z=mix(zback,zfront,(cos(t)+1)/(cos(a0)+1))
   row.append(vertex((x,d,z)))
  coll.append(row)
 coll.append(rows[0])
 inner=[[vertex(q*V([.89,.89,1])) for q in pp] for pp in pts[:-1]]+[bot[-1]]
 # move the bottom of the stand inside the shell
 for k,idx in enumerate(coll[0]):
  q=pos(inner[0][k])
  verts,ws,*_=data()
  verts[idx]=(side*q[0],q[1],q[2])
  ws[idx]=ws[inner[0][k]]
 coll[0]=inner[0]
 coll.pop(1)
 grid(coll,['863316','79311c','fc8b41','913016','ff9848','e16c2e'],loop=False)
 face([r[0] for r in coll],'8f3918',False)
 grid(inner,'8f381c',loop=False,rev=True)
 grid([[a[0],b[0]] for a,b in zip(rows,inner)],'7d3218',loop=False,rev=True)
side=1
# share the centre back seam
def sew():
 vs,ws,fs,uv,m=data();v2=[];w2=[];seam={};index={}
 for faceid,f in enumerate(fs):
  for i in f:
   if i in index:continue
   p=vs[i]
   key=(round(p[1],5),round(p[2],5)) if abs(p[0])<.00001 else i
   if key not in seam:
    seam[key]=len(v2);v2.append(p);w2.append(ws[i])
   index[i]=seam[key]
  fs[faceid]=tuple(index[i] for i in f)
 D[group]=(v2,w2,fs,uv,m)
sew()
