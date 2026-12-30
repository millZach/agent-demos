# Leather harness, field pouch, kite string reel and matching welt pockets.
def rbox(center,W,D,H,w,col,ink=.48,U=V(1,0,0),Y=V(0,1,0),Z=V(0,0,1),bevel=.8):
 P=[]
 for z,pad in [(-H/2,bevel),(-H/2+bevel,0),(H/2-bevel,0),(H/2,bevel)]:
  a=W/2-pad;b=D/2-pad;f=min(a*.4,b*.4,bevel)
  P.append([center+Z*z+U*x+Y*y for x,y in [(-a,-b),(a,-b),(a,b),(-a,b)]])
 grid(P,w,col,ink,True,False,(ifcol(col,0,0),ifcol(col,2,0)))
welt=Chart((1360,1308,373,128),(-125,0,125,83),TR)
welt.gradient((0,24,0,83),'d1b89c','eddbc4','eddac4','efdec9')
for s0 in (-1,1):
 welt.line('7c624c',3.22,(s0*73,6),(s0*73,75),(s0*66,79))
 welt.line('fff1d9',2.5,(s0*69,7),(s0*69,75),(s0*65,77))
 welt.line('ad8e75',.88,(s0*63,8),(s0*63,73))
welt.line('b79c83',1.3,(-94,75),(0,79),(94,75))
def pocket(c,u,d,h,w,width,deep,L,cols,kind):
 base,shade,light,dark,edge=cols
 def loc(x,y,z):return c+u*x+d*(y+(.0103 if kind else .0039 if x<0 else .0084)*x*x)+h*z
 # case with bound gusset and curved edges
 n=12;frontW=width*.5
 def casing(rows,flap=False):
  P=[]
  for i,(z,a,b,off) in enumerate(rows):
   row=[]
   for j,t in enumerate(ang(n)):
    x=signpow(sin(t),.51)*a;v=-signpow(cos(t),.5)*b
    f=0
    if flap and i>1:f=(1-(abs(x)/a)**1.4)*4.3
    row.append(loc(x,v+off,z+f))
   P.append(row)
  def clr(i,j):
   if i==0:return light
   if i==len(rows)-2:return dark if not flap else shade
   if i==len(rows)-3:return shade if not flap else edge
   if not flap and not kind and 3<=j<9 and i in [2,3]:
    return mapped(lambda a,b:welt(b*30-180,rows[a][0]))(i,j)
   if j in [3,8]:return shade if not flap else base
   if j in [2,9,1,10]:return dark if not flap else shade
   if j in [4,7]:return light if i==1 else base
   return base if i!=1 or flap else shade
  grid(P,w,clr,.72 if not flap else .66,True,False,(light,dark))
 r=frontW;b=deep*.5
 casing([(1,r-2,b-1,0),(3,r,b,0),(23,r,b,0),(28,r,b+.3,0),(L-8,r+.45,b+.85,0),(L-3,r-1.5,b,0),(L,r-4,b-2.7,0)])
 casing([(-1,r-2,3.77,1-b),(.74,r+.32,4,-b),(16.8,r+.5,3.76,-b-1.44),(21.4,r+.27,3.8,-b-2.08),(22.34,r-.35,3.64,-b-2),(23.45,r-.76,3.46,-b-1.74),(24.4,r-1.35,3.08,-b-1.64)],True)
 # press stud
 p=loc(2 if kind else -9,-b-6.15,20.15)
 ell(p,(2.61,1.15,3.21),w,lambda i,j:'d1ae74' if i==1 and j in [3,4] else '43372c',.35,8,4,u,d,h)
 # gusset seam
 for s0 in [-1,1]:
  path=[loc(s0*(r+.18),.1,k) for k in (5,28,L-8)]
  tube(path,.64,w,edge,0,4,d)
 if not kind:
  # dark welt around the three exposed edges
  path=[loc(si*a,v,z) for si,rows in [(-1,[(r*.938,-b*.733,23),(r*.938,-b*.733,28),((r+.45)*.938,-(b+.85)*.733,L-8),((r-1.5)*.938,-b*.733,L-3),((r-4)*.938,-(b-2.7)*.733,L-.02)]),(1,[])] for a,v,z in rows]
  path.extend([loc(x,-b+2.63,L) for x in (-14,0,14)])
  path.extend([loc(a,v,z) for a,v,z in [((r-4)*.938,-(b-2.7)*.733,L-.02),((r-1.5)*.938,-b*.733,L-3),((r+.45)*.938,-(b+.85)*.733,L-8),(r*.938,-b*.733,28),(r*.938,-b*.733,23)]])
  tube(path,.63,w,'5c4334',0,4,d)
for s,suf in [(1,'.L'),(-1,'.R')]:
 start('Bellows pockets',s)
 a=rad(66);h=unit(V(.208,-.018,1));u=unit(V(cos(a),sin(a),-.062));d=unit(np.cross(h,u));u=unit(np.cross(d,h))
 c=V(40.4,6.9,397)-d*40.04-h*3.3
 pocket(c,u,d,h,'Thigh'+suf,53.2,17.5,83,(TR,'c5ad91','fff0d5','967a60','563b2d'),False)
start('Harness')
BT=Chart((1590,599,446,146),(-180,285,180,307),'653e2d')
BT.gradient((0,285,0,307),'36241d','895642','64402e','593326','2f211d')
for t in range(-180,181,15):
 BT.oval('351d16',t,296,1.45,1.28)
 BT.oval('ac7652',t,297,1,.42)
for y in [287.6,304.1]:
 BT.line('381e16',.62,(-185,y),(185,y))
beltrows=[(0,-.55,285,50.5,46.7),(0,-.55,287,53.1,48),(0,-.55,303,55,49.5),(0,-.55,306,54.4,49)]
loft(beltrows,32,hip,mapped(lambda i,j:BT(j*360/32-180,beltrows[i][2])),.54,('674232','31201a'))
for a in [-144,-108,-74,-42,-32,32,42,74,108,144]:
 theta=rad(a);u=V(cos(theta),sin(theta),0);d=V(-sin(theta),cos(theta),0)
 co=V(53.4*sin(theta),-49.1*cos(theta),296)
 cc=('c8a577','edd0a2','8b6749') if abs(a) in [32,144] else ('6a4331','986444','3c221a')
 rbox(co,5.7 if abs(a) in [32,144] else 8.2,6.14,23,hip,lambda i,j:[cc[1],cc[0],cc[2]][i],.39,u,d,bevel=1.35)
for x,y,z,wid,height in [(0,-52.56,286.3,24.7,3.75),(0,-52.56,305.4,24.7,3.75),(-11.29,-52.6,296,3.42,19.44),(11.29,-52.6,296,3.42,19.44),(-7.12,-54.1,295.5,9.31,2.81)]:
 rbox(V(x,y,z),wid,3.45,height,hip,lambda i,j:['e6ddcb','a39b98','514946'][i],.43,bevel=.72)
# satchel
start('Tool pouch')
pouch=bone('Pouch',(49,-26,296),(67,-29,356),hip)
h=unit(V(.199,-.049,1));u=unit(V(.654,.754,-.082));d=unit(np.cross(h,u));u=unit(np.cross(d,h))
c=V(59.36,-29.6,302.5)
rbox(V(50,-25,303),13.6,15.8,24,pouch,'714731',.45,u,d,h)
pocket(c,u,d,h,pouch,39.6,18,57,('a88a5b','8c7047','cfa969','73542d','4a311b'),True)
# Hand-cranked reel. Bevelled hardwood cheeks, thread layer, central ferrules.
start('Kite reel')
reel=bone('Reel',(-50,-12,296),(-84,-13,355),hip)
ax=unit(V(1,-.245,.18));u=unit(np.cross(V(0,0,1),ax));d=unit(np.cross(ax,u));cen=V(-86.4,-15.3,330.6)
def diskrow(rows,w,col,caps,ink=.49,n=20,center=cen,axis=ax,u=u,d=d):
 grid([ring(center+axis*z*.861,r*.962,r*.962,n,1,u,d) for z,r in rows],w,col,ink,True,False,caps)
rbox(V(-59,-12.1,302),21,14.6,23,reel,lambda i,j:['9a6e4b','65402c','422218'][i],.4,ax,u,d)
# punched straps on both hooks
rbox(V(-57,-17.65,297),4.44,7.23,19,reel,'82513b',.34,ax,u,d)
ell(V(-55,-20.83,299.8),(1.68,1.05,1.83),reel,'c99154',.33,6,3)
# hand-painted cotton wraps
Yarn=Chart((1359,1460,670,509),(-180,-16,180,16),'ecdcc1')
Yarn.gradient((-110,0,85,0),'af9b82','dfceb6','fff3da','ffeed2','c2a787')
Yarn.shape('c0a888',(0,-17),(20,-12),(12,-8),(20,-1),(28,7),(13,15),(21,18),(115,19),(115,-18))
rng=np.random.default_rng(188)
for z in np.arange(-16,16,.74):
 q=rng.uniform(-1,1)
 Yarn.line('ccb396',.132,(-182,z-.78),(2,z+q*4),(185,z-q*2))
 Yarn.line('fff5dc',.11,(-182,z-.44),(2,z+q*4+.31),(185,z-q*2+.25))
# angles defined from raised top to front
rows=[(-15,27.66),(-13,28.1),(12,28.34),(15,27.78)]
diskrow(rows,reel,mapped(lambda i,j:Yarn(j*18-180,rows[i][0])),('d6c4a1','cdb899'),.36)
for e in [-1,1]:
 rim=[(e*18.25-3.87,32.27),(e*18.25-2.59,34.3),(e*18.25+2.67,34.24),(e*18.25+3.86,32.33)]
 diskrow(rim,reel,lambda i,j:['ab7149','83452b' if j<12 else 'a0603b','663621'][i],('75442c','75432c'),.65)
 diskrow([(e*22.12-.6,6.4),(e*22.12+.6,6.4)],reel,'59301e',('51311d','563021'),.32,12)
 diskrow([(e*22.22-1.36,4.1),(e*22.22+1.36,4.1)],reel,'8e573a',('995938','936041'),.36,10)
# L-shaped winder spur towards the camera
cc=cen-ax*14-u*30.3
diskrow([(-12,4.06),(-10.76,5.33),(10.1,5.3),(12,4.36)],reel,lambda i,j:'b47049' if j in (3,4) else '7e472d',('704128','593726'),.58,10,cc)

