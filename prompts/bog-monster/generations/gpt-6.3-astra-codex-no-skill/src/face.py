H,J='Head','Jaw'
# sculpt sockets and oral cavity as continuous arched sections
cranium=[
# y, halfwidth, roof, lip
(471,5,92,99.6),(473,13,88.7,100.5),(477,20,86,101.8),
(482,24,83.8,102.8),(489,27.7,82,101.3),(496,29,79.4,100.7),(503,30.5,77,98.2),
(511,32.5,74,100),(519,34,71,99),(527,35.3,68,96),(536,39.5,65.5,95.1),
(545,42,63.1,94),(553,46.5,61,93),(561,49,59,95.1),(569,49,57,101),(579,46,56,112),
(591,43,55,116),(601,35,56,115),(611,21,62,107),(615,9,72,99)]
def headatlas(rows,jaw=False):
 grid=[]
 for y,r,roof,lip in path(rows,1.26):
  ring=[]
  val=1 if jaw else -1
  # 22 loops across outer snout plus palate
  for i in range(28):
   u=i/28*2*pi
   k=abs(14-i)
   f=i/11 if i<=11 else (i-28)/11 if i>=17 else None
   if f is not None:
    x=r*pow1(sin(f*pi*.61),.92)
    h=lerp(roof,lip,(1-cos(f*pi*.61))/(1-cos(pi*.61)))
    if not jaw:
     h+=1.65*ga(x/3.7)*ga((y-511)/48)-1.6*ga((abs(x)-9)/5)*ga((y-522)/55)
     h-=1.3*ga((abs(x)-.56*r)/5)*ga((y-567)/27)
     h+=.9*sin(y*.24+abs(x)*.32)*sin(pi*f)**2
    else:
     h+=1.2*ga((abs(x)-.59*r)/7)*ga((y-552)/16)
     h+=1.3*sin(.24*y-abs(x)*.36)*(1-abs(f))
   else:
    x=r*((14-i)/3)*.91
    h=lip+val*max(.3,(lip-roof)*(-val))*.14*(1-abs(x/r))
   ring.append(V(x,y,h))
  grid.append(ring)
 return add('Mandible' if jaw else 'Crown','jowl' if jaw else 'head',grid,J if jaw else H,focus=2.3)
headatlas(cranium)
mandible=[(473,5,105,101),(475,13,109,100),(479,19,112,101.1),(486,24.8,116,103),
 (495,28,117,101.7),(503,29,117.6,99.4),(512,32,118,101),(520,34,118,100.3),(529,36,119,97.2),
 (536,38,120,96.3),(545,41,120,95),(553,43,118,94.4),(561,43,115,96),(568,39,110,98),(574,31,104,99)]
headatlas(mandible,True)
# dark fleshy ridges on palate, gums and muscular tongue
for q in [0,1]:
 rows=[]
 for y,w,hi,lo in (mandible if q else cranium)[:14]:
  rows.append((0,y,lo+(.35 if q else -.35),w*.9,2+1.3*sm(487,540,y),90))
 loft('Gum','mouth',rows,J if q else H,12,se=.69,focus=1.3)
loft('Tongue','tongue',[(0,483,103.2,6,1.4,90),(0,489,100.3,13,4,90),(0,506,98.6,19,5.3,90),
(0,521,97.5,22,7,90),(0,539,96.5,23,7.8,90),(0,553,98,23,7,90),(0,565,101,15,4,90)],J,14,
lambda p,u,t,c,d,a,b:p+Z*ga(p[0]/3)*1.7*sm(1,.4,t),k=1.7,focus=2)
def throatwt(p):return weights(p[2],H,(95,111,J))
oval('Gullet','mouth',(0,546,101),(36,18,17),throatwt,16,8)
for s in (1,-1):
 S=side(s)
 def rows(r):return [(s*x,*p) for x,*p in r]
 def line(n,m,r,w=H,N=9,k=1.2,ax=X,fn=None,**opts):
  return loft(n+S,m,rows(r),w,N,fn,k,ax,**opts)
 line('Lower lip','jowl',[(6,474,102,1.6,1.8),(15,476,104,2.3,3.1),(22.6,481,105.2,2.8,3.9),(27.2,491,104,2.4,3.2),
 (29.4,498,103.5,2.55,3.8),(32.2,507,104,3.25,4),(33.1,514,103.2,2.7,3.6),(35,524,102,2.3,2.3),(39,540,100,1.8,2)],J,N=8,k=1.18,ax=Z,focus=1.55)
 # swept cheek & flared lip
 line('Malar','brow',[(28,511,96,2,2),(32,519,94,4.4,4),
 (36,528,93,5.3,4.5),(42,541,91,6,5.8),(46,551,89,7,6.4),
 (50,563,89,8,8),(54,575,92,6,5.3),(55,588,91,3.4,3.9),(53,596,88,.6,.8)],N=10,focus=2)
 line('Chin','jowl',[(28,522,110,2,3),(34,530,108,4.3,6),(39,544,106,5,8),
 (40,555,105,4,7),(39,565,102,.7,1.2)],J,N=8,focus=1.75)
 line('Lip','lip',[(-2,472.4,96.1,1.7,2.6),(8,472,97.5,2.5,3.5),(15,475,98.5,2.8,3.8),
 (21,479,99.4,2.5,4),(25,486,99,2.4,4),(27.5,494,97.7,2.9,4.1),(30,502,95.6,3.3,4.2),
 (31,511,96.7,3,4.2),(33.5,518,95.9,3.7,4.2),(36,530,93,3.7,4.1),(39,546,91,2,3)],ax=Z,focus=2)
 # swept cantilevered supraorbital overhang
 line('Brow','brow',[(14,510,77,1,2),(21,515,75,5.7,5.7),(29,521,74.3,7.3,6.3),
 (34,528,72.4,8,6.5),(39,536,70.1,9.1,7),(43,545,69,9.1,6.8),
 (46,554,70,8,6.4),(48,562,73,5.8,6.7),(49,573,78,1.5,2.7)],N=11,k=1.4,focus=2.5)
 line('Crest','brow',[(5,497,81,1),(10,512,76,3.5),(17,530,70,5),(22,544,66,5.8),
 (22,558,64,5.3),(19,573,62,4.3),(16,591,57,2),(10,602,61,.5)],N=8,focus=2)
 # amber eyes, inset in a dark orbital membrane
 for j,(x,y,h,r) in enumerate([(35,525.8,83.2,3.55),(42.5,541.8,80.3,3.9)]):
  c=V(s*x,y,h)
  A=unit(V(.74*s,-.67,.045));C=unit(V(.03*s,-.035,-1))
  B0=unit(np.cross(C,A));C=unit(np.cross(A,B0))
  frame=[B0,C,A]
  def bead(name,kind,dep,rad,N=10,m=6):
   return oval(name+str(j)+S,kind,c+A*dep,rad,H,N,m,frame,focus=3)
  bead('Orbit','socket',-.9,(r*2.91,r*1.97,r*1.44),12,6)
  bead('Iris','eye',2.55,(r,r,.75*r),12,7)
  bead('Pupil','pupil',2.55+r*.68,(.405*r,.44*r,.17*r),9,5)
  bead('Glint','white',2.55+r*.85,(.13*r,.13*r,.12*r),6,4)[:]+=C*r*.22-B0*.17*r
  curve=[]
  for theta in np.linspace(-.25,pi+.18,8):
   ring=c+B0*(r*1.94*cos(theta))-C*r*1.32*sin(theta)+A*1.65
   curve.append((*ring,1+.56*sin(theta)))
  loft('Lid','brow',curve,H,6,axis=A,focus=2)
 # nostril roll, inset slit
 line('Nasal','lip',[(3,476,93,1),(8,475,91,2.5),(12,477,89,3.6),(14,482,87,2),(14,487,85,.7)],ax=Z,N=8,focus=2)
 A=unit(V(.64*s,-.61,-.47));B1=unit(np.cross(Z,A));C=unit(np.cross(A,B1))
 oval('Naris'+S,'nose',(13*s,474.8,89.6),(1.18,2.28,1.38),H,8,5,[B1,C,A],focus=2)
 # varied interlocking teeth
 for i,(x,y,h,L,r,up) in enumerate([
 (4,471.5,99.1,4.6,1.25,0),(12,473,99,6.2,1.85,0),(19,476,98.4,9,2.3,0),
 (23,481,104,10.4,2.1,1),(26.2,485,99,8,2.05,0),(28.6,491,99,6.1,1.55,0),
 (29.5,496,102,5.9,1.75,1),(31.4,501,96,9.6,2.25,0),(33.8,508,102,11.5,2.45,1),
 (34.4,513,98,9,2.4,0),(36,520,96,5.7,1.65,0),(39,529,94,6.2,1.9,0),
 (41.3,537,94,4.6,1.3,0)]):
  sg=-1 if up else 1
  x+=rand(-.38,.38);L*=rand(.87,1.1)
  cy=rand(.8,3.3)
  rr=[(x+.55*sin(t*pi)+(.8*t if up else -.35*t),y-.65*sin(t*3)+cy*t*t,h+t*L*sg,r*ra) for t,ra in [(-.1,.68),(.16,1.07),(.54,.79),(.84,.44),(1,.105)]]
  line('Fang','teeth',rr,J if up else H,N=7 if L>8 else 6,k=1,focus=1.7)
 # broken bark horns
 def horn(p,u,t,c,d,a,b):
  q=1+.068*cos(6*u+t*4)+.046*sin(4*u-t*8)+.023*sin(9*u+t*12)
  return c+d*q
 line('Horn','horn',[(33,566,78,12,13),(39,576,72,14.2,14.6),(42,584,68,15.2,15),
 (45,592,64,13.3,13),(48,600,59,12,11.7),(51,610,56,10.7,10.6),(55,619,53,9.7,10),
 (57,629,51,8.1,8.2),(59,638,48,7,7.3),(60.5,646,44,5.6,5.9),(61.5,652,39,4.4,4.6),
 (62.5,656,34,3.5,3.5),(62,659,29,2.3,2.5),(61.5,660,26,.7,.8)],N=15,k=1,fn=horn,focus=2)
 line('Horn root','brow',[(35,562,78,11,12),(39,574,73,17.5,17),(41,578,71,18,17.5),(42,583,69,14,13)],N=13,k=1,fn=horn,focus=1.4)
