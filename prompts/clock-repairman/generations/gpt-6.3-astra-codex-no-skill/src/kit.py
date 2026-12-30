Part('13   Harness   •   Waist belt','hips')
n=40; beltrows=[]
for w,d,z in [(56,44,297),(64,49,297),(66,51,298.6),(69.9,53.4,319.8),(69.7,53.7,321.5),(68.7,53,322.6),(61,45,322.5)]:
 beltrows.append(oval((0,-17,z),X*w,Y*d,n,.87))
grid(beltrows,lambda j,i:'belt' if 1<=j<=4 else 'edge',uv=lambda j,i,p:((i%10)/10,[0,0,.08,.84,.94,1,1][j]),caps='saddle')
p0=V((3,-72.9,309.6))
frame(p0,X,Z,13.3,12,3.3,2.32,'brass')
block(p0+Y*1.25,X,Z,-Y,10,9.4,1.68,1.4,.8,['edge','saddle','hide'])
tube([p0-X*13-Y*2,p0-X*5-Y*2],1.55,'gold',7)
for i in range(3):
 p0=V((-18-11*i,-68.75+i*2.25,310))
 lathe(p0,X,Z,-Y,[(-1.8,1.85),(.27,1.8),(.44,1.23)],['edge','saddle'],9,cap=('saddle','coal'))
for b in [-1,1]:
 for s in [-1,1]:
  u=unit((1,-b*.55*s,0));N=unit((s*.55,b,0))
  a=V((s*40.8,-17+b*42.5,298))
  block(a,u,Z,N,6.33,6.5,2.38,1.66,.75,['saddle','light','hide'])
  tube([a-u*6-Z*5,a+u*6-Z*5],1.3,'buckle',7)
 # two small saddle bags
 for j in [0,1]:
  num='A' if j==0 else 'B'
  Part('14   Parts pouch   •   '+('Fore ' if b<0 else 'Aft ')+num,'hips')
  t=radians(25.8 if j==0 else 54.5)
  N=unit((sin(t)*.86,b*cos(t),0));u=unit((cos(t),-b*sin(t)*.86,0))
  c=V(((72-j*2.4)*sin(t)**.84,-17+b*55*cos(t)**.89,326))+N*(8.3 if j==0 else 8.5)
  rw=16.62 if j==0 else 15.25
  down=unit(Z+N*.12);out=unit(N-Z*.12)
  block(c,u,down,out,rw,25.7,10,4,2,['edge','saddle','hide'])
  # folded lid
  rows=[]
  for h,d,r in [(-13,-10,0),(-22,-10.7,0),(-26,-7.5,0),(-27,3,0),(-26,8,0),(-24,11.5,0),(-21,12.4,0),(-4,12.9,.55),(-1.5,12.6,2),(-.45,12.2,4.7)]:
   w=rw-r
   rows.append([c+u*(i*w)+down*h+out*(d+(.46 if abs(i)<.95 else 0)) for i in [-1,-.91,.91,1]])
  panel(rows,'case','edge',-out*1.86,'edge',uv=lambda jj,ii,p:([0,.07,.93,1][ii],[0,.1,.18,.25,.31,.38,.44,.88,.965,1][jj]))
  button(c+out*13.3-down*8.4,out,3.47,n=10)
 # open-ended spanner on leather hanger, independent pendulum
 name='wrench.'+('front' if b<0 else 'back')
 Part('15   Tools   •   '+name,name)
 N=unit((-.5,b,0));u=unit((1,b*.5,0))
 base=V((-53 if b<0 else -58,-17+(47.5 if b<0 else 44)*b,313))
 def toolpoint(x,y,d):
  return base+u*x+Z*y+N*(d+y*.168)+X*y*(-.011 if b<0 else -.081)
 # silhouette, rolled bevel 
 profile=[(0,1.2),(3.8,.25),(5.9,-2.2),(6.1,-9.5),(7,-10.4),(9,-9.7),(11.5,-6.6),(13,-2.4),(13,2.2),(11,6.4),(7,10.5),(5.53,14),(5,64),(6.3,69),(9.8,72.5),(12.4,77),(13,83),(12.1,88.5),(9.8,92),(7.75,93.9),(6.15,93.1),(6,85),(4.5,82),(2.5,80.7),(0,80.4)]
 profile=profile+[(-x,y) for x,y in profile[-2:0:-1]]
 rows=[]
 for w,d in [(1,-2.4),(0,-1.6),(0,1.63),(.94,2.75)]:
  row=[]
  for i,(x,y) in enumerate(profile):
   aa=unit((x-profile[i-1][0],y-profile[i-1][1]));bb=unit((profile[(i+1)%len(profile)][0]-x,profile[(i+1)%len(profile)][1]-y))
   mid=unit(aa+bb)
   row.append(toolpoint(x-w*mid.y,y+w*mid.x,d))
  rows.append(row)
 grid(rows,['iron','steel','silv'],caps='metal',smooth=False)
 block(toolpoint(0,42,2.72),u,unit(Z+N*.17),N,2.4,23,.45,2,.29,['steel','silv','steel'])
 block(toolpoint(0,20,-5.9),u,Z,N,9.9,9,6.55,2.4,1.27,['saddle','edge','hide'])
 block(toolpoint(0,20,2.3),u,Z,N,9.8,6.6,2.55,1.85,.81,['saddle','saddle','hide'])
 block(toolpoint(0,-8,0),u,Z,N,4.3,9,2.94,2.8,1,['saddle','edge','hide'])
Part('16   Tools   •   Coiled line','cord')
for j in range(3):
 center=V((0,46.25+2.2*j,351.4-j*.5))
 rows=[];n=32
 for i in range(n):
  t=i*tau/n
  C=center+V((sin(t)*(28.6-j*5.4),-3.3*cos(t),-cos(t)*(31.65-j*5.2)))
  out=unit((sin(t),0,-cos(t)))
  rows.append(oval(C,Y*3.17,out*3.15,7))
 grid(rows+[rows[0]],'cord',uv=lambda j,i,p:(i/7,j/4%1 if j%4 else 0))
block((0,39.5,318),X,Z,Y,5,20,4.9,2,1,['edge','saddle','light'])
block((0,54,323),X,Z,Y,4.13,12.1,3.77,1.4,1,['saddle','buckle','thread'])
block((0,35,301),X,Z,Y,5.1,8.65,4.75,2.3,1,['bronze','buckle','brass'])
frame((0,53.6,311),X,-Z,7.33,5.6,2.7,1.87)
tube([(0,29.4,304),(0,34,295),(0,42,296),(0,49.9,301),(0,51.2,313)],2.56,'brass',8)
