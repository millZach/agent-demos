def find(name):return next(g for g in shapes if g['name']==name)
def surf(obj,t,theta):
 p=obj['p'];m,n=p.shape[:2]
 u=(theta/360+.5)%1*n
 t=min(max(t,0),m-1.001)
 i=int(t);j=int(u)
 return lerp(lerp(p[i,j],p[i,(j+1)%n],u-j),lerp(p[i+1,j],p[i+1,(j+1)%n],u-j),t-i)
def surfwt(obj,t,theta):
 p=obj['p'];m,n=p.shape[:2]
 return obj['w'][round(t)][round((theta/360+.5)*n)%n]
# Swept chevrons growing out of the dorsal midline
dorsal=[
 (657,83,714,50,42,16,{'Chest':.55,'Neck':.45}),
 (702,111,783,85,55,23,'Chest'),
 (734,178,817,156,39,23,'Chest'),
 (734,239,808,240,34,21,{'Chest':.25,'Spine':.75}),
 (720,299,801,302,32,20,{'Hips':.65,'Spine':.35}),
 (756,344,821,352,30,20,'Tail.01'),
 (791,391,854,399,26,17,'Tail.02'),
 (833,443,894,442,22,16,{'Tail.02':.4,'Tail.03':.6}),
 (876,486,926,488,17,13,'Tail.03')]
for j,(y,h,tip,peak,w,d,wt0) in enumerate(dorsal):
 grid=[]
 for f,ww,dd in [(-.24,.58,.67),(.04,.91,1),(.28,1,.91),(.56,.91,.63),(.82,.57,.37),(.97,.24,.16),(1,.057,.052)]:
  row=[]
  for k in range(14):
   a=k*2*pi/14
   x=sin(a);z=cos(a)
   r=1+.14*cos(6*a+f*1.3)+.046*sin(4*a-3*f+j)
   # taper at the apex, extend lobes out to either side
   Y0=lerp(y,tip,f)+d*.25*sin(pi*f)-sin(a)**2*w*.17
   Z0=lerp(h,peak,f)-d*.15*sin(pi*f)+ww*w*.92*abs(x)**1.16-dd*d*.18
   row.append(V(x*ww*w*r*.98,Y0,Z0+z*dd*d*r-d*.22*ww*(1-abs(x))))
  grid.append(row)
 add('Keel.%02d'%j,'scute',grid,wt0,focus=1.23)
# armor plates built from curved, keeled shells
def shell(n,kind,root,mid,end,norm0,w,d,weight,seed):
 grid=[]
 for t,k,r in [(0,.4,.39),(.32,1,1),(.68,.87,.92),(.9,.52,.48),(1,.11,.15)]:
  c=root*(1-t)**2+mid*(2*t*(1-t))+end*t*t
  A=unit(np.cross(norm0,end-root))
  B=unit(np.cross(end-root,A))
  row=[]
  for x,z in [(0,-.47),(-.91,-.23),(-1,.21),(-.58,.7),(0,1.13),(.61,.56),(1,.12),(.91,-.24)]:
   row.append(c+A*(w*x*k+1.1*sin(seed+5*t))+B*(d*r*z-1.5*x*x)+unit(end-root)*(2.1*x*sin(seed+5*t)))
  grid.append(row)
 return add(n,kind,grid,weight,focus=.98)
for s in [1,-1]:
 S=side(s)
 a=find('Brachium'+S);l=find('Haunch'+S)
 def band(obj,part,t0,t1,begin,end,count,w,d,lift,drift=0,group=None):
  for j,theta in enumerate(np.linspace(begin,end,count)):
   q=(j/(count-1)-.5)*2
   u=s*(theta+rand(-4,4))
   v=u+s*(drift+rand(-7,7))
   a0=t0+rand(-.28,.28);a1=t1+rand(-.42,.42)-.45*abs(q)
   def pt(r,t):return surf(obj,r,t)
   def normal(r,t):
    return unit(pt(r,t)-obj['p'][min(round(r),len(obj['p'])-1)].mean(axis=0))
   r0=pt(a0,u)
   m=(a0+a1)/2
   N=normal(m,(u+v)*.5)
   rr=r0-4*normal(a0,u)
   ee=pt(a1,v)+normal(a1,v)*(lift+rand(-2,2))
   mid=pt(m,(u+v)*.5)+N*(lift*.7+rand(3,6))
   wt0=group or surfwt(obj,m,(u+v)*.5)
   shell(part+S,'armor',rr,mid,ee,N,w*rand(.94,1.12),d*rand(.64,.88),wt0,rand(0,6))
 # shoulders, layered down and out
 band(a,'Pauldron',3.25,8.0,20,160,6,17.5,6.7,15,2,'UpperArm'+S)
 band(a,'Pauldron',1.6,6.55,8,170,7,18,7.4,19,1,'UpperArm'+S)
 band(a,'Pauldron',.45,4.72,10,167,6,17.5,7.7,17,2,'UpperArm'+S)
 # overlapping laminae down the forearm
 for i in range(5):
  band(a,'Vambrace',12.65+i*2.74,17.85+i*2.74,21+i%2*9,145-i*6,5 if i<3 else 4,
       14.2-i*.95,6.7-i*.4,17-i*.4,-8,'Forearm'+S)
 # thigh, knee, shin, ankle 
 band(l,'Hip guard',3.1,6.6,77,135,4,12,5.8,6,6,'Thigh'+S)
 band(l,'Cuissard',5,9.9,52,125,4,12.6,5.6,6,-16,'Thigh'+S)
 band(l,'Cuissard',7.7,11.6,33,87,3,12,5,5,-22,'Thigh'+S)
 band(l,'Knee',9.4,13.6,-7,32,2,14.2,6,5,-1,{'Thigh'+S:.6,'Shin'+S:.4})
 band(l,'Greave',12.4,17.6,13,103,4,13.4,5.2,7,-6,'Shin'+S)
 band(l,'Greave',15,20.4,2,97,4,13,5.6,6,-5,'Shin'+S)
 band(l,'Fetlock',23.7,28.1,-36,107,5,10.3,5.4,9,-4,'Hock'+S)
 band(l,'Fetlock',26.4,31.4,-21,73,4,10.4,4.7,5,-4,'Hock'+S)
