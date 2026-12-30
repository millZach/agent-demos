group='Belt and field kit'
side=1
bone='Pelvis'
loft([(0,-3,284,51.3,46.5),(0,-3,286.5,54,47),(0,-3,288,54.7,47.5),(0,-3,289,55,48),(0,-3,302.7,57.2,48.8),(0,-3,304.1,57.1,48.8),(0,-3,305,56.3,48.5),(0,-3,306,54,47)],['513321','79472d','915738','5b3729','8c512d','3e231b','341e1b'],32,k=.77,cap='533328')
U=V([1.,0,0]);H=V([0.,0,1]);F=V([0.,-1,0])
# keeper loops
for side in [1,-1]:
 for a in [28,63,115,147]:
  t=radians(a)
  pts=[]
  for p in [(284,49,45),(285.6,55,47.5),(287,56,48.4),(304,58.5,49.9),(306,57,48.6),(308,55,45)]:
   z,rx,ry=p
   pts.append([vertex((rx*sp(sin(g),.77),-3-ry*sp(cos(g),.77),z)) for g in [t-.061,t-.047,t+.047,t+.061]])
  edges=[]
  for idx in [0,3]:
   borders=[[p[idx],vertex(pos(p[idx])*V([.93,.92,1]))] for p in pts]
   edges.append([r[1] for r in borders])
   grid(borders,'573626',loop=False,rev=idx==0)
  grid(list(map(list,zip(*edges))),'563420',loop=False,rev=True)
  for i in [0,-1]:face(pts[i]+[edges[1][i],edges[0][i]],'573626',False,rev=i==0)
  grid(pts,lambda i,j:['6b4327','d9b684' if a in [28,147] else '784833','70452b'][i],loop=False)
side=1
# rectangular buckle
center=V([0,-52,296])
panel(center,U,H,roundrect(12,8.6,2),[(-2,1),(1,1),(1.4,.88)],['46251d','3c211d'],cap='683b28')
r=[]
for w,h,d in [(13,10,0),(13,10,2.3),(12.4,9.5,3),(10.7,7.8,3),(10,7.1,2.5),(10,7.1,1)]:
 r.append([vertex(center+F*d+U*x+H*z) for x,z in roundrect(w,h,2)])
grid(r+[r[0]],['413733','9b9086','d0c0a7','837a74','47372d','48342b'])
sweep([(-12,-55,296),(-3,-56,296),(2,-55,296)],'b5a797',1.35,6)
for x in [4,18,-20]:
 oval((x,-52.99 if x==4 else -50.15,296),(1.48,.68,1.48),'291a17',7,4)
# kit on left hip. Angled out to sit over thigh
def pouch(x,d,z):return weights('Pelvis','Thigh.L',step(z,310,367)*.52)
bone=pouch
o=V([57,-25,331])
u=norm(V([.64,.765,-.139]));h=norm(V([.218,0,1]));n=norm(np.cross(u,h));u=np.cross(h,n)
for k in [-1,1]:
 panel(o+u*k*15-h*26-n*6,u,h,roundrect(4,17,2),[(-3,.92),(4,1),(6,.86)],['573626','794a2c'],cap='744127')
panel(o,u,h,roundrect(22.5,29.8,7),[(-12,.88),(-9,1),(7,1),(9,.98),(10,.88),(13,.87),(15,.79)],['614524','77572e','412d1e','ac884e','70502b','846136'],cap=('644320','a07840'))
flap=[(-21,-10),(-19,-14),(-16,-15),(16,-15),(19,-14),(21,-10),(21,8),(18,11),(0,17),(-18,11),(-21,8)]
po=o+15*n-h*15
panel(po,u,h,flap,[(-13,.97),(-3,1),(2,1),(3,.95),(3.15,.88),(3.21,.84)],['967441','3a261b','7b542b','c39854','775334'],cap=('654522','b89050'))
pin=po+n*2.65+h*8.5
sweep([list(pin)+[3.6],list(pin+n*1.35)+[3.55],list(pin+n*2)+[2.5]],['47301c','1e1c19'],N=10,cap='463225')
sweep([pin+n*1.87,pin+n*2.45],'a28245',1.17,7)
# opposite hip, strap + wooden spool
def reel(x,d,z):return weights('Pelvis','Thigh.R',step(z,310,367)*.41)
bone=reel
o=V([-70,-22,331])
# line of shaft points outwards, angled back
ax=norm(V([-.87,.445,-.19]));e=norm(np.cross(H,ax));f=np.cross(ax,e)
panel(o+V([16,3,-24]),U,H,roundrect(11,16,3),[(-9,.88),(7,1),(8,.84)],['43291a','784728'],cap='784529')
def drum(sec,cols,N=24,cap='6e4029'):
 rows=[]
 for t,r in sec:
  rows.append([vertex(o+t*ax+r*(e*cos(2*pi*i/N)+f*sin(2*pi*i/N))) for i in range(N)])
 grid(rows,cols,cap=cap)
 return rows
drum([(-14,24),(-12,26),(-9,27.1),(-3,27),(3,27.2),(8,26.8),(12,26.8),(14,25)],quad(lambda i,j:(1020+600*i/24,668+320*j/7)))
for sgn in [-1,1]:
 seq=[(11.6,31),(13,34),(14.4,35),(17.4,34.9),(18.7,33.6),(19,31.8)]
 cols=['422317','996047','6d3927','ac6b46','47291e']
 rr=drum([(sgn*t,r) for t,r in seq[::sgn]],cols[::sgn],cap=False)
 for a,b in [(0,-1),(-1,1)]:
  face(rr[a],[(1832+155*cos(2*pi*i/24),830+155*sin(2*pi*i/24)) for i in range(24)],False,b<0)
 p=o+ax*19*sgn
 sweep([p-ax*sgn,p+ax*sgn*2],'573220',5,N=12,cap='815236')
# winding handle at outside rim
pt=o+ax*18+e*20+f*9
sweep([pt,pt+ax*10],'5b361f',3.5,N=10)
sweep([list(pt+ax*u)+[r] for u,r in [(3,4),(4,5),(7,5.5),(15,5.6),(18,5),(19,3.8)]],['45281c','a56c43','915331','84492c','5f331f'],N=10,cap='5d331f')
side=1
