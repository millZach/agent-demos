# Coat: front, back and half width of the cut at each level
Part('06   Cross-wrap',52)
chestprof=[(153,20,-18,21),(158,28,-23,26),(162,40,-26,29),(166,56,-31,33),(169,62,-34,35),(174,62,-37,37),(185,56,-45,39),(197,51,-55,40),(208,51.7,-61,41),(219,52,-63.5,41.5),(227,50.8,-62,40.5),(235,47,-58,39),(244,43.7,-52,37),(254,41.7,-49.6,35.5),(264,39,-48,33),(270,38.6,-47,32),(276,41,-49,33.5),(281,42.8,-51,35),(286,41.6,-49,34),(291,43.2,-46.5,36),(300,44,-46,37),(306,43,-43,36)]
def torso(u,h):
 r,f,b=sample(chestprof,h);a=(u-.5)*tau;co=cos(a);si=sin(a)
 y=(b+f)*.5-(b-f)*.5*co
 y-=max(0,co)*(2.6*sin(a*2)**2-1.8*mexp(-(si/.23)**2))*mexp(-((h-220)/26)**2)
 rr=r+sin(3*a+.6)*1.25*mexp(-((h-280)/15)**2)
 return V(rr*si,y,h+max(0,17-(h-153))*max(0,1-abs(si)*1.4)*max(co,0))
def trunk(u,t,p):return wm(-p.z,(203,'Chest'),(244,'Spine'),(269,'Spine'),(295,'Hips'))
grid([c[0] for c in chestprof],24,torso,'coat',trunk,.78,uv=lambda u,h,p:(u,(-p.z-150)/155),caps=[-1])
# collar open wedge, gold around edge, dark lining
def stand(u,t):
 slit=lerp(.39,-.013,t)
 a=slit+u*(tau-2*slit)
 h=lerp(142+2.7*cos(a)+2.6*max(0,cos(a)),161.5+7.95*cos(a),t)
 r=22.35+.76*t+2.4*t**4
 return V(r*sin(a),2.65-(22+16.2*t*max(0,cos(a))**2.5+2*t)*cos(a),h)
grid([0,.12,.46,.82,1],26,stand,'collar',CHEST,wrap=False,inside=11)
# narrow gold binding across the turned edge
def piping(u,t):
 p=stand(u,0);p.y-=2.65;p*=1 if t<.5 else .941;p.y+=2.65
 if t>.5:p.z/=.941
 p.z+=.08
 return p
grid([0,1],26,piping,31,CHEST,wrap=False,flip=True,inside=31)
for t in (0.,1.):
 cord([tuple((p.x,p.y,-p.z)) for p in [stand(t,j/4) for j in range(5)]],.45,52,CHEST,n=4,steps=1)
for t in (0.,1.):
 margin=.024 if t else 0
 cord([(p.x,p.y,-p.z) for p in [stand(margin+j/30*(1-2*margin),t) for j in range(31)]],.38 if t else .36,52,CHEST,n=4,steps=1)
# overlapping edge of the diagonal band into the notch of the collar
def cross_edge(u,t):
 x,d,h,w=sample([(0,2.36,-33.5,164.4,3.76),(.3,1.67,-36.62,167.97,3.99),(.51,.93,-38.35,169.45,4.35),(.73,-1.6,-38.63,171.2,5.1),(1,-4.17,-39.15,173.45,5.49)],t)
 return V(x+w*(u-.5),d,h)
grid([0,.3,.51,.73,1],3,cross_edge,31,CHEST,wrap=False,inside=31)
Part('07   Rolled sleeves',52)
limbs={}
for s,l in [(1,'L'),(-1,'R')]:
 a,b,c=V(s*54,6,188),V(s*93,3,251),V(s*159,-14,354)
 limbs[l]=(s,a,b,c)
 upper,low,hand=['UpperArm.'+l,'Forearm.'+l,'Hand.'+l]
 bone('Clavicle.'+l,V(7*s,4,177),a,CHEST)
 bone(upper,a,b,'Clavicle.'+l,F)
 bone(low,b,c,upper,F)
 bone(hand,c,c+(c-b).normalized()*39,low,F)
 def w(u,t,p):
  return wm(t,(0,'Clavicle.'+l),(.28,upper),(.79,upper),(.97,low))
 # cap section angled near the armpit
 sr=[(0,56,6,167.5,3,5),(.07,56,6,170,9.5,12),(.14,56,5,176,15,18),(.23,57.7,4.4,184,19.4,22.4),(.34,61,3.3,194.5,21.2,24.5),(.46,66,3.5,205,20.9,24),(.58,73,3,214,21,23.4),(.69,79,3,224,20,22.1),(.8,84,3,234,18.9,21),(.87,87.2,3,240,19.7,21),(.94,91,3,247,18.6,20.1),(1,94,2,254,18.7,18)]
 def upperarm(u,t):
  a=(u-.5)*tau;h0,x,y,h,rx,ry=sr[0] if t==0 else [t,*sample(sr,t)]
  ang=sm(0,.43,t)*.526
  return V(x*s+sin(a)*rx*cos(ang),y-ry*cos(a),h-s*sin(a)*rx*sin(ang))
 grid([r[0] for r in sr],16,upperarm,'sleeve',w,.69,uv=lambda u,t,p:((u if s==1 else 1-u),t),caps=True)
 # two folds of a single roll
 def roll(u,t):
  a=(u-.5)*tau;d=(c-b).normalized();N=(F-d*F.dot(d)).normalized();W=N.cross(d)
  r=sample([(0,19.5),(.09,23.5),(.22,24.9),(.47,24.2),(.58,23.7),(.77,24.7),(.91,23.5),(1,20.6)],t)[0]
  return b+d*(-7+t*31+1.8*sin(3*a+1.48*s+t*2))+W*(sin(a)*r)+N*(cos(a)*r*1.04)
 grid([0,.09,.22,.47,.58,.77,.91,1],16,roll,'cuff',lambda u,t,p:mix(upper,low,.46+.54*sm(0,.65,t)),.83,uv=lambda u,t,p:(u if s==1 else 1-u,t),caps=True,capkey=11)
execute('hands_lod.py')
# continuous forearm & fingers from the hand library, custom-fitted to the arm axes
hands.FORE[1:7,1]=[1.034,1.147,1.274,1.394,1.516,1.608]
for l,(s,a,b,c) in limbs.items():
 Part('08   Palm and forearm • '+l,2)
 palm=Vec((s*.24,-1,.0));direction=(c-b).normalized()
 H=hands.build(l,c,direction,palm,76.3,shape=.075,finger_length=1.018,finger_width=.98,smooth=True,elbow=b,arm_to=.968,arm_width=1.565)
 if "full" not in args:H=adaptive(H)
 for n,(h,t,z) in H['bones'].items():
  if n[-1].isdigit():bone(n+'.'+l,Vec(h),Vec(t),('Hand' if n[-1]=='1' else n[:-1]+str(int(n[-1])-1))+'.'+l,Vec(z))
 for i,P in enumerate(H['verts']):
  w={k+'.'+l:v[i] for k,v in H['weights'].items() if v[i]>.0001}
  f=(Vec(P)-c).dot(direction)
  pt.vert(Vec(P),w,.385+.165*sm(34,-28,f))
 for i,ids in enumerate(H['faces']):
  k='arm' if i>=len(H['faces'])-H['arm_faces'] else 'palm'
  pt.face(ids,k,[(u,1-v) for u,v in H['uv'][i]])
# trousers, inside robe
Part('09   Gathered trousers',44)
legdata={}
for s,l in [(1,'L'),(-1,'R')]:
 a=V(35*s,3,354);b=V(59*s,-3,549);c=V(78*s,6,737);d=V(81*s,-40,781)
 legdata[l]=(s,a,b,c,d)
 thigh,shin,foot,toe=[k+'.'+l for k in ('Thigh','Shin','Foot','Toe')]
 bone(thigh,a,b,HIP,F);bone(shin,b,c,thigh,F);bone(foot,c,d,shin,U);bone(toe,d,V(86*s,-70,782),foot,U)
 pp=[(327,32,3,23,30),(349,33,2,30,35),(376,35,2,32.3,35),(408,41,0,33.8,36),(451,47,-1,34.5,36),(498,52,-2,34,35),(528,56,-3,34.7,36),(544,58,-3,35.6,37),(558,60,-3,35.7,37.6),(571,62,-2,35.6,36.8),(591,66,1,32,36),(605,69,4,34,36.9),(619,71,7,38.2,40.2),(627,71,7,39,41),(636,69.2,7,33.5,38),(642,71,6,29,33),(646,72,6,29.7,31),(651,72,5,26.3,28),(654,72,5,23,26.8),(658,72,5,22.4,23.9),(664,73,5,20.3,21),(674,73,5,16,16)]
 def pants(u,h):
  a=(u-.5)*tau;x,y,rx,ry=sample(pp,h)
  m=sin(3*a+s*.8+h*.041*s)*mexp(-((h-632)/40)**2)
  return V(s*x+sin(a)*(rx+1.45*m),y-(ry+2*m)*cos(a),h+3.8*m)
 def lw(u,h,p):return wm(h,(331,HIP),(391,thigh),(527,thigh),(575,shin))
 grid([r[0] for r in pp],16,pants,'linen',lw,.77,uv=lambda u,h,p:(1-u if s==1 else u,(h-330)/340),caps=True)
# slit apron panels: lifted by the leading thigh and free to drag in back.
Part('10   Gold-edged panels',52)
for side in ('Front','Back'):
 for s,l in [(1,'L'),(-1,'R')]:
  front=side=='Front'
  bone('Hem.'+side+'.'+l,V(s*35,-1 if front else 8,355),V(s*49,-58 if front else 63,559),('Thigh.'+l) if front else HIP)
  if front:bone('Drape.'+l,V(s*46,-63,514),V(s*54,-69,565),'Hem.Front.'+l)
for front in [True,False]:
 k='Front' if front else 'Back'
 skirt=[(297,46,-45,37,0),(308,52,-48,43,0),(318,56,-51,48,0),(338,63,-54,53,0),(356,68,-57,56,0),(362,69,-58,57,0),(387,74,-60,59,.15),(421,80,-63,61,.32),(464,88,-65,64,.56),(502,95,-67,66,.73),(520,98.35,-68,67,.82),(536,101.4,-69,68,.90),(559,106,-71,70,1),(565,107,-72,71,1)]
 def coatp(u,h):
  a=(u-.5)*pi;sn=sin(a);co=cos(a)
  rx,yf,yb,sep=sample(skirt,h);edge=5
  if front:
   blend=sm(0,.39,sep);x=lerp(rx,69+4.8*sin(sep*pi),blend)*lerp(sn,2*u-1,.94*blend)
   seam=5-47.6*(1-(1-sep)**2.47)
   y=seam+(yf-seam)*co**.76
   cx,cy,txr,tyr=sample(pp,h)
   if h>345 and abs(x)>cx*.28 and abs(x)-cx<txr+2:y=min(y,cy-(tyr+3)*sqrt(max(0,1-((abs(x)-cx)/(txr+2))**2)))
   return V(x,y,h-2.47*(1-co)*sep+1.65*sep)
  else:
   blend=sm(0,.41,sep)
   x=-lerp(rx,74+1.65*sin(sep*pi),blend)*lerp(sn,2*u-1,.93*blend)
   seam=5+34*(1-(1-sep)**2.24)
   y=seam+(yb-seam)*co**.84
   cx,cy,txr,tyr=sample(pp,h)
   if h>345 and abs(x)>cx*.28 and abs(x)-cx<txr+2:y=max(y,cy+(tyr+3)*sqrt(max(0,1-((abs(x)-cx)/(txr+2))**2)))
   return V(x,y,h-sep*(1+.85*(1-co)))
 def clothwt(u,h,p):
  t=sm(331,407,h);a=sm(-42,42,p.x)
  if front and h>454:
   d=sm(466,550,h)
   return {'Hem.Front.L':a*(1-d),'Hem.Front.R':(1-a)*(1-d),'Drape.L':a*d,'Drape.R':(1-a)*d}
  return {HIP:1-t,'Hem.'+k+'.L':a*t,'Hem.'+k+'.R':(1-a)*t}
 grid([r[0] for r in skirt],20,coatp,'apron' if front else 'backflap',clothwt,wrap=False,uv=lambda u,h,p:(u,(h-297)/268),inside=10)
 # narrow ink at the exposed hem
 for u in (0,1):
  path=[coatp(u,r[0]) for r in skirt if r[0]>=356]
  cord([(p.x,p.y,-p.z) for p in path],.71,52,lambda u,t,p:clothwt(u,-p.z,p),n=4,steps=1)
 path=[coatp(j/20,565) for j in range(21)]
 cord([(p.x,p.y,-p.z) for p in path],.75,52,lambda u,t,p:clothwt(u,-p.z,p),n=4,steps=1)

# Two narrow side gores break away from the back panel.
for s,l in [(1,'L'),(-1,'R')]:
 n='Gore.'+l
 bone(n,V(s*67,5,359),V(s*101,31,554),'Hem.Back.'+l)
 def gore(u,h):
  rx,yf,yb,t=sample(skirt,h)
  return V(s*(rx+1.35*t-u*(1.8+14*t)),4.35+21*t+u*(3.8+9*t),h-6*t+u*2.5*t)
 def gw(u,h,p):return mix(HIP,n,sm(350,402,h))
 grid([r[0] for r in skirt if r[0]>=356],2,gore,'gore',gw,uv=lambda u,h,p:(u,(h-356)/209),wrap=False,flip=s==-1,inside="gore")
 for u in [0,1]:
  Q=[gore(u,r[0]) for r in skirt if r[0]>=357]
  cord([(p.x,p.y,-p.z) for p in Q],.62,52,lambda u,t,p:gw(u,-p.z,p),n=4,steps=1)

