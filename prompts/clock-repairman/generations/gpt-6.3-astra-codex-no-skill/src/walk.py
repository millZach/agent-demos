walk=newAction('Walk',1,25)
walk.use_cyclic=True
def turn(q,d):return D(q@D(d))
def timed(profile,t):
 for i,(a,b) in enumerate(zip(profile,profile[1:])):
  if a[0]<=t<=b[0]:
   u=(t-a[0])/(b[0]-a[0])
   p=profile[max(0,i-1)];q=profile[min(len(profile)-1,i+2)]
   h00=2*u**3-3*u**2+1;h01=1-h00
   h10=u**3-2*u**2+u;h11=u**3-u**2
   return tuple(h00*v+h01*w+(b[0]-a[0])*(h10*(w-y)/(b[0]-p[0])+h11*(z-v)/(q[0]-a[0])) for v,w,y,z in zip(a[1:],b[1:],p[1:],q[1:]))
 return profile[0][1:]
def step(s,t):
 # stride in drawing units. The heel lifts, then the toe rolls off at the end of stance.
 lift,ang,roll=timed([(-.125,12,6,6),(-.06,4,-7,-7),(0,0,-11,-11),(.082,0,0,0),(.32,0,0,0),(.39,0,0,0),(.5,0,13,0),(.58333,0,33,0),(.6667,8,44,18),(.737,22,34,25),(.815,32,15,14),(.889,18,-2,-2),(.952,5,-13,-13),(1,0,-11,-11),(1.082,0,0,0)],t)
 yr=-126+t*464
 if t>.58333:
  yr=timed([(.47,-126+.47*464),(.58333,-126+.58333*464),(.636,156),(.69,140),(.755,82),(.82,1),(.90,-99),(.96,-137),(1,-126),(1.05,-102.8)],t)[0]
 if .082<=t<.39:ang=roll=0.
 if 0<=t<.082:lift=0
 if .39<=t<.58333:ang=max(0,ang);roll=0
 if .5833<t<.835:lift+=15*sin((t-.5833)/(.835-.5833)*pi)
 # rotate ankle around back of heel or front of sole
 qtoe=rot(Z,-8*s)@rot(X,roll)
 qfoot=rot(Z,-8*s)@rot(X,ang)
 pivot=V((0,29.9,-56)) if ang<0 else V((0,-54,-56))
 delta=pivot-rot(X,ang)@pivot
 pivot2=V((0,29.9,-56)) if ang<0 else V((13*s,-50.2,-44))
 adj=rot(Z,-8*s)@(pivot2-rot(X,ang)@pivot2)
 x=s*(34+4*max(0,-sin(t*tau)))+adj.x
 yr+=adj.y-delta.y
 return V((x,yr+delta.y,686-lift-delta.z)),qfoot,qtoe
def ik(m,s,h,target):
 su=lr(s)
 a=hip(s);b=knee(s);c=ankle(s)
 l1=(b-a).length;l2=(c-b).length
 span=(target-h).length
 if span>l1+l2:print('IK over',s,frame,span-l1-l2)
 span=min(l1+l2-.04,span)
 axis=unit(target-h);ahead=proj((.17*s,-1,0),axis)
 t=(l1*l1-l2*l2+span*span)/(2*span)
 elbow=h+axis*t+ahead*sqrt(max(0,l1*l1-t*t))
 m['thigh'+su]=align(b-a,Y,elbow-h,(-.126*s,1,0))
 m['shin'+su]=align(c-b,Y,target-elbow,(-.146*s,1,0))
for frame in range(1,26):
 phase=(frame-1)%24/24
 ang=phase*tau
 shift=V((10*sin(ang-.18),0,7+6.6*cos(ang*2-.92)))
 m={'root':ID,'hips':rot(Z,-6.8*cos(ang))@rot(Y,2.1*sin(ang-.23)),
 'spine':rot(Z,-1.15*cos(ang-.14))@rot(X,1.7),
 'chest':rot(Z,6*cos(ang-.2))@rot(X,2.6+1.1*sin(ang*2))@rot(Y,-1.33*sin(ang-.15)),
 'neck':rot(Z,2*cos(ang-.28))@rot(X,.9+1.05*sin(ang*2-.35)),
 'head':rot(Z,.75*cos(ang-.36))@rot(X,.48*sin(ang*2-.65))@rot(Y,.49*sin(ang-.19))}
 for s in (-1,1):
  t=(phase+(0 if s>0 else .5))%1
  su=lr(s);a=tau*t
  start=boneInfo['hips'][0]
  center=start+shift+turn(m['hips'],hip(s)-start)
  target,foot,toeQ=step(s,t)
  ik(m,s,center,target);m['foot'+su]=foot;m['toe'+su]=toeQ
  swing=cos(a-.16)
  m['clavicle'+su]=rot(Z,7*cos(ang-.2))@rot(X,3.2)@rot(Y,1.7*sin(ang))
  upper=unit((s*.323,.12+.329*swing,.953))
  lower=unit((s*.185,-.16+.405*cos(a-.305),.94))
  m['upper_arm'+su]=align(elbow(s)-shoulder(s),-Y,upper,(-.35*s,-1,0))
  m['forearm'+su]=align(wrist(s)-elbow(s),basis(s)[1],lower,(-.98*s,-.24,0))
  m['hand'+su]=align(basis(s)[2],basis(s)[1],unit((s*.056,lower.y-.026,.988)),(-s,-.11,0))
  handpose(m,s,'walk')
 m['wrench.front']=m['hips']@rot(X,-6.3+5.1*cos(ang+.23)-9*exp(-((phase-.349)/.094)**2))
 m['wrench.back']=m['hips']@rot(X,3.1+4.2*cos(ang-.32))
 m['cord']=m['hips']@rot(X,1.9+1.5*sin(ang*2-.26))@rot(Y,3.1*sin(ang-.46))
 pose(m,shift,frame)
freeze(walk)
scene.frame_start=1;scene.frame_end=24;scene.frame_set(1)
