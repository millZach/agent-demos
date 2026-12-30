# Tapered ribbon locks with oval sections and UVs that follow the flow.
def lock(path,width,thick,normal=-Y,w='Head',rows=9,r=.37,pale=True):
 ps=arr(path)
 if rows<=11:rows=max(4,round(rows*.79))
 G=[];last=None;switch=None
 for i,t in enumerate(np.linspace(0,1,rows)):
  O=spline(ps,t);along=unit(spline(ps,t+.002)-spline(ps,t-.002))
  N=normal(t) if callable(normal) else arr(normal)
  A=unit(cross(N,along))
  if last is not None and last@A<0:A=-A
  h=max(.08,spline(width,t));b=max(.08,spline(thick,t)) if type(thick) in (list,tuple) else min(thick,h*.87)
  F=unit(cross(along,A))
  if switch==None:switch=1 if F@N>0 else -1
  F=F*switch
  last=A
  G.append([O+h*x*A+b*z*F for x,z in [(-1,0),(-.71,.71),(-.05,1),(.67,.72),(1,0),(0,-.82)]])
 def color(i,j,I):
  if j>=4:return 'hmid' if pale else 'root2'
  if not pale:return ['root2','root','hmid','root','root2'][j]
  return [uv('hair',[0,.16,.47,.83,1][b],a/(rows-1)) for a,b in I]
 grid(G,color,w,lambda p,i,j:r*(.65 if i==rows-1 else 1),True,rev=(switch>0),cap=('hmid','root'))
def cap(t):
 # angle zero is between the temples
 a=abs((t+pi)%(2*pi)-pi);k=cos(t)
 return np.interp(a,[0,.18,.56,.87,1.00,1.15,1.34,1.48,1.65,1.93,2.15,2.48,pi],[55.8,54,54.8,59,63,77.5,79,74,69,72,86,98,101])+1.15*cos(t*19)*sm((a-2)/1)
def strap(t):
 return 55.5-21.6*cos(t)
def hair():
 group('03  •  Crown & nape')
 G=[];n=36
 for i,(width,ry,cy) in enumerate([(8,10,0),(22,25,0),(31,34,-1),(36.2,40,-.3),(36,41.5,-.3),(34,40,-.4),(32.8,37,-.5),(31.3,34,-1.2),(29.8,31,-2.5)]):
  row=[]
  for t in np.arange(n)*2*pi/n:
   a=abs((t+pi)%(2*pi)-pi)
   base=cap(t);c=cos(t)
   d=[18.5,22,30,39-6*c,48-8*c,54.6-12*c,mix(54.6-12*c,base,.44),mix(54.6-12*c,base,.8),base][i]
   F=sm((a-1.5)/1.2)
   if i>=5:
    J=(i-5)/3; x=sin(t)*(width+J*(1.4-6*F));y=cy-c*(ry+J*(11.5-9.5*F))
    y+=(-.8-4*sm(1.1-a))*sm((i-4)/3)
   else:x,y=width*sin(t),cy-ry*c
   row.append(v(x,y,d))
  G.append(row)
 def c(i,j,I):
  if i<4:return ['hair','hair','ash','hmid'][i]
  return [uv('under',b/n,(a-4)/4) for a,b in I]
 grid(G,c,'Head',.46,True,False,('hair',None))
 grid([G[-1],[p*v(.79,.92,1)+v(0,0,-2) for p in G[-1]]],'root2','Head',.22,True)
 # downward textured widow's peak and temple points
 for s,L in [(1,'.L'),(-1,'.R')]:
  lock([(s*5,-40,43),(s*11,-41,48),(s*17,-38.7,51),(s*21,-34.6,54)],[5,5.4,3.2,.08],2.1,v(s*.35,-1,-.08),pale=False,rows=6)
  lock([(s*16,-38.5,44),(s*14,-42,49),(s*8,-44.3,51),(s*.2,-45.6,55.9)],[5,4.1,2.8,.1],2,v(s*.25,-1,0),rows=7)
  for t in [.24,.62,.96]:
   x=t*21
   lock([(s*(x-1),-45+x*.21,49.4),(s*(x-.9),-45.9+x*.187,52.2),(s*(x+2.6),-45+x*.195,54.8)],[2.4,1.7,.1],1.1,v(s*.3,-1,0),rows=4,r=.19,pale=False)
  # sideburn and short waves behind earpiece
  lock([(s*29,-19,52),(s*30.2,-17,63),(s*28.2,-14,77.4)],[4.5,5,.04],2.5,v(s,-.34,0),rows=6,pale=False)
  lock([(s*27,-12,39),(s*34,-6,47),(s*36,1,53),(s*37,10,61.5)],[7,8,5,.06],3.6,v(s,-.31,-.1),rows=8,r=.38)
  lock([(s*23,-15,35),(s*33,-11,40),(s*40,-5,46),(s*43,3,51)],[7,6.2,3.6,.07],3.7,v(s,-.48,-.28),rows=8)
  # flared wings under the strap
  lock([(s*14,-39,50),(s*21,-34,53),(s*29,-26,58),(s*36,-17,65),(s*40.8,-12,67)],[3.2,5.4,4.2,2.3,.08],3.45,v(s*.53,-1,-.12),rows=9,r=.37)
  lock([(s*21,-30,54),(s*28,-25,59),(s*33,-17,66),(s*34.4,-12,71.7)],[3,3.6,2.5,.07],2.6,v(s*.65,-.81,0),rows=7,r=.3)
  lock([(s*14,-38,52),(s*21,-33,53),(s*26,-28,55),(s*32,-20,59.5)],[2.3,3,1.8,.1],1.5,v(s*.44,-1,-.2),rows=6,r=.23)
  # bangs with a sprung root
  def fringe(x):
   h=sm((x[2]-47)/19)
   return {'Head':1-h,'Fringe'+L:h}
  bone('Fringe'+L,(s*8,-41,46),(s*14,-45,77),'Head')
  P=[(s*.09,-46.35,55.83),(s*4.75,-46.88,50.04),(s*11,-47,46),(s*14.95,-49.6,50.5),(s*17.8,-48.3,61),(s*18.1,-49.6,73),(s*16.4,-50.3,82)]
  if s<0:P=[(-.09,-46.35,55.83),(-3.5,-46.98,49.66),(-6.8,-47.3,45.5),(-10,-49.6,51),(-11.4,-49.6,63),(-10.2,-48,74),(-6.5,-47,82.6)]
  lock(P,[.92,2.46,3.08,2.78,2,1,.04],[1.02,2,2.66,2.62,1.8,1,.1],v(s*.07,-1,0),fringe,rows=15,r=.32)
  if s<0:lock([(-6,-43,47),(-12,-43.8,50.5),(-19,-46,61),(-21.5,-44,74),(-20.1,-45.3,87.4)],[1.9,3.3,2.4,1,.05],2.7,v(-.25,-1,0),fringe,rows=11,r=.32)
 # crown: overlapping sweeps, following the direction of the comb
 bone('Crown',(0,0,31),(7,15,15),'Head')
 def rich(p):return {'Head':1-sm((33-p[2])/19),'Crown':sm((33-p[2])/19)}
 for j in range(-3,4):
  s=j/3;rr=sqrt(1-.78*s*s);x=s*28.5
  # roll out at the nape
  lock([(x-5,-9,21+11*s*s),(x-5,13,20+10*s*s),(x+4,31*rr,28+10*s*s),(x+5,40*rr,42+9*s*s),(x-2,(46+3*sin(4*j))*rr,54+5*cos(4*j))],[6,10.5,10.3,7,.12],[3,5.9,6,4.3,.1],lambda t:unit(v(.53*s,sin(t*1.6),-cos(t*1.5))),rich,rows=11)
  lock([(x*1.03-3,22*rr,27+11*s*s),(x*1.05+2,34*rr,37+8*s*s),(x*.9+2,40.5*rr,53+6*s*s),(x*.66-4,(42+2*cos(j*3))*max(rr,.91),68.5-12*s*s)],[5.3,9,7,.07],4.5,unit(v(.69*s,1,-.29)),rows=8)
 for s in (-1,1):
  lock([(s*29,0,39),(s*32,18,48),(s*22,33,58),(s*6,43,66)],[6,8,6,.1],4,v(s*.65,1,.07),rows=9)
  lock([(s*22,-2,29),(s*33,9,37),(s*39,21,47),(s*43,28,51)],[5,6,5,.07],4.6,v(s,.45,-.3),rows=7)
  lock([(s*28,13,37),(s*35,14,43),(s*40,11,48),(s*45.7,8,49)],[4,5.3,2.65,.06],3.9,v(s*.80,.5,-.45),rows=8)
  lock([(s*18,23,29),(s*25,25,37),(s*30,30,40),(s*36,32,39)],[4.5,4,2.5,.04],3,v(s*.65,1,-.35),rows=7)
 # high forelock crests
 for P,H in [
  ([(-16,-24,32),(-21,-19,21),(-18,-13,14.7),(-12,-9,10.4)],[7,5,2.2,.08]),
  ([(-11,-26,28),(-9,-19,20),(-4,-10,14),(6,-3,10.6)],[8,6.5,3.2,.06]),
  ([(-11,-19,27),(-1,-20,20),(11,-13,16),(18,-7,17.5)],[9,6.1,3.5,.08]),
  ([(-6,-28,29),(7,-21,22),(18,-12,20.8),(26,-7,21),(34,-3,16.2)],[8,7,4.9,2,.05]),
  ([(6,-15,26),(19,-8,22),(25,7,23),(27,20,23),(29,31,20.7)],[4,6.4,4,2,.05]),
  ([(12,-19,28),(22,-12,24),(31,0,29),(41,11,24.5)],[8,7,4,.05]),
  ([(-15,-18,36),(-26,-14,30),(-33,-8,26),(-35,-1,21.6)],[6,7,4,.05]),
  ([(-24,-13,40),(-33,-9,39),(-39,-6,35),(-36.7,0,26.3)],[6,6,4,.06]),
  ([(24,-6,31),(34,1,33),(38,5,38),(42,11,40)],[4,5,3,.04]),
  ([(-30,-4,41),(-36,4,44),(-41,14,47),(-44,16,53)],[5,5,3,.05]),
  ([(30,5,42),(36,10,49),(39,16,54),(43,19,55)],[5,5,3,.05])
 ]:lock(P,H,4.9,v(0,-1,-.37),rich,rows=8,r=.37)
def goggles():
 group('04  •  Brass optics')
 # wrapped headband
 n=32;G=[]
 for k,q in [(-4.5,.6),(-3.7,1.4),(3,1.5),(4.7,.4),(4,-2),(-4.5,-2)]:
  row=[]
  for t in np.arange(n)*2*pi/n:
   d=strap(t)+k;z=sm((d-55)/20)
   row.append(v((37.6+q-5*z)*sin(t),-(43.3+q-6.55*z-9.7*sm((cos(t)-.55)/.35))*cos(t),d))
  G.append(row)
 G.append(G[0]);grid(G,['leash','tire','lacquer','jet','jet','leash'],'Head',.57,True)
 for s in [1,-1]:
  O=v(s*15.2,-41,35.82);N=unit(v(s*.38,-.694,-.618))
  A=unit(v(s,.03,.535));A=unit(A-N*(A@N));B=unit(cross(N,A))*s
  # B points down
  section(O,A,B,N,[(-9,10.6,10.6),(-6,13.2,13.2),(-5.15,13.2,13.2),(-4.9,12.9,12.9),(-4.88,11.65,11.65),(1.3,11.55,11.55),(2,11.1,11.1),(2,10.04,10.04),(1.36,9.6,9.6),(1.25,9.57,9.57)],['jet','tire','lacquer','ink','metal','flash','gold','bronze','line'],'Head',n=26,r=.4,cap=('tire',None))
  disk(O+1.27*N,A*(s*9.66),B*9.66,'lens',n=26,out=N,r=.22)
  # slim metal lips
  for R,h,col in []:
   twig([O+N*h+R*(A*cos(a)+B*sin(a)) for a in np.linspace(0,2*pi,24,endpoint=False)],.19,col,n=4,closed=True)
  P=v(s*27.3,-30.25,42.5);D=unit(v(s*.86,-.58,0));E=unit(v(s*.58,.86,0))
  section(P,E,Z,D,[(-4,4.3,5),(-1,4.6,5),(1.75,4.5,4.9),(2.5,4.15,4.6)],['leash','hideink','tire'],n=10,r=.42,cap=('tire','lacquer'),power=.6)
  twig([O+9.3*A,P-Z*2,P+2*Y+Z*4],1.33,'metal',r=.32)
  section(P-Z*2,E,Z,D,[(1.7,2.4,2.4),(3.3,2.25,2.25),(4.1,1.7,1.7)],['metal','gold'],n=10,r=.32,cap=(None,'brass'))
  # keeper on strap
  t=s*1.32;K=v(38.9*sin(t),-44.5*cos(t),strap(t))
  twig([K+v(0,-2.35,-4.5),K+v(0,2.35,4.5)],1.25,'leash',n=6,r=.33)
 twig([(-7,-38,39),(-3,-40,38),(3,-40,38),(7,-38,39)],2.6,'tire',r=.38)
 twig([(-6,-46.5,35.3),(-2,-46.75,34.9),(2,-46.75,34.9),(6,-46.5,35.3)],1.22,'brass',n=8,r=.41)
 for s in [1,-1]:twig([(s*2.8,-46.7,35.1),(s*4.8,-46.6,35.2)],1.9,'gold',n=8,r=.35)

