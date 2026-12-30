from core import *
def wrap(m,group,hip=False):
 # parametric box with a continuous return at both ends of the flap
 if hip:
  x,y,z=48.75,-5.4,302;w=31;h=56.7;d=26.7;tilt=.168
  base,shadow,edge,accent,ol='b1935e','896b40','78552a','d2b27a','281911'
 else:
  x,y,z=61.8,-4,393;w=28;h=79.4;d=20;tilt=.182
  base,shadow,edge,accent,ol='efddc3','bdab93','937e62','fff3d5','362319'
 def support(u,t):
  return x+tilt*t-(4.75 if hip else 7.65)*u*u
 def point(u,t,q,f=1):
  return A([support(u,t)+q*d*f,y+w*u,z+t+(.84 if hip else 1.41)*u*u-tilt*q*d*f])
 def section(t,offset,s,flap=False):
  lip=3.14 if flap else 0
  # begin at outer side, progress from anterior end to rear along the curved outer wall
  profile=[(-.86,1),(-.53,1),(0,1),(.53,1),(.86,1),(.966,.92),(1,.74),(1,.21),(.946,.034),(.72,0),(0,0),(-.72,0),(-.946,.034),(-1,.21),(-1,.74),(-.966,.92)]
  ps=[]
  for u,q in profile:
   uu=u*s*(1.026 if flap else 1)
   p=point(uu,t,q*(1-offset),1)
   p[0]+=lip*(.37+q*.63)
   if flap:p[1]+=2.04*u**3
   if flap and t>8:
    p[2]+=(5.1 if hip else 4)*(1-min(1,abs(u)*1.5))
    p[2]+=max(0,1-abs(q-.67)*2.25)*(3 if hip else 2.3)*abs(u)
   ps.append(p)
  return ps
 def make(rows,flap):
  mk=m.mark()
  ls=[[m.v(p,group) for p in section(t,o,s,flap)] for t,o,s in rows]
  us=[0,.11,.23,.35,.46,.484,.514,.63,.645,.66,.68,.7,.73,.747,.959,.984,1]
  for j in range(len(ls)-1):
   a,b=ls[j],ls[j+1];colors=[]
   for i in range(len(a)):
    if i<4:colors.append([accent,base,base,shadow,edge][j])
    elif i in [4,15]:colors.append(base if j<=2 else shadow)
    elif i in [5,14]:colors.append(shadow if j==2 else edge)
    elif i in [6,13]:colors.append(base if j<=2 else shadow)
    else:colors.append(shadow)
   m.bridge(a,b,colors)
  m.cap(ls[0],base,True);m.cap(ls[-1],edge)
  m.hull(mk,.9,ol)
  return ls
 p=make([(0,.145,.86),(1.85,.05,.975),(4,0,1),(h-5,0,1),(h-2,.048,.953),(h,.171,.854)],False)
 ht=20.9 if hip else 24.4
 f=make([(-1.6,.058,.96),(.43,.025,.997),(1.7,0,1),(ht-1.8,0,1),(ht,.026,.956),(ht+.7,.05,.919)],True)
 # topstitched contour running round the main flap
 for axis,aux in [(X,[0,1,2,3,4]),(-Y,[13,14]),(Y,[6,7])]:
  if len(aux)==2:
   a,b=[m.p[f[3][i]] for i in aux];path=[mix(a,b,k) for k in [0,.5,1]]
   path[1][2]+=1.9
  else:path=[m.p[f[3][i]] for i in aux]
  m.stroke([[*(q-.46*Z),.62] for q in path],group,edge,axis,bias=.59)
  m.stroke([[*(q-1.23*Z),.54] for q in path],group,accent,axis,bias=.62)
 def dot(center,n,rr):
  for delta,r,col in [(0,rr,'322117'),(.71,rr*.62,'90734a' if hip else 'cfbb94'),(1.25,rr*.23,'e1c090' if hip else 'fff4cf')]:
   a=center+n*delta
   m.tube([[*a,r],[*(a+n*.64),r*.93]],group,col,8,across=Z)
 for s,i,j in [(-1,13,14),(1,7,6)]:
  # small rivets on the ends of the flap
  ctr=mix(m.p[f[2][i]],m.p[f[2][j]],.754)
  ctr[2]=z+ht-5.5
  dot(ctr+Y*s*.3,Y*s,2.86 if hip else 2.19)
 dot(m.p[f[2][2]]+(Z+X*tilt)*(ht-4.1)+.49*X,X,3.15 if hip else 2.45)
 # fold seams on side return of pouch, dark ink beside a pale welt
 for sign,first,last in [(-1,13,14),(1,7,6)]:
  normal=sign*Y
  for cover,rr in [(True,f),(False,p)]:
   for id0,tq in [(first,0),(last,1)]:
    pp=[]
    for j in [1,2,3,4]:
     pos=mix(m.p[rr[j][first]],m.p[rr[j][last]],.09+.81*tq)
     pp.append([*pos,.53 if hip else .45])
    m.stroke(pp,group,edge,normal,1,.37)
   # overlap shadow directly below flap
   if cover:
    pp=[]
    for j,q in enumerate([0,.37,.78,1]):
     pos=mix(m.p[rr[3][first]],m.p[rr[3][last]],q)+Z*(.6+1.5*sin(pi*q))
     pp.append([*pos,.67])
    m.stroke(pp,group,ol,normal,1,.81)
