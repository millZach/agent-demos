from core import *
from paint import *
skin='ffd3b4';ink='2a191c';glove='373338'
def torso(p,u,v):
 z=p[...,2]
 return chain(['Pelvis','Spine','Chest','Neck'],[smooth(361,302,z),smooth(288,223,z),smooth(187,163,z)])
def legwt(s):
 def f(p,u,v):
  x,y,z=np.moveaxis(p,-1,0)
  a=sides(s)
  h=smooth(376,448,z+clip((x-34)*.24,-8,5))
  h*=1-(1-smooth(418,465,z))*(1-smooth(.04,43,x))
  return chain(['Pelvis','Thigh'+a,'Shin'+a,'Foot'+a,'Toe'+a],[h,smooth(548,610,z-y*.2),smooth(754,810,z),smooth(-34,-64,y)*smooth(808,838,z)])
 return f
def armwt(s):
 def f(p,u,v):
  x,y,z=np.moveaxis(p,-1,0)
  a=sides(s)
  return chain(['Chest','Clavicle'+a,'Arm'+a,'Forearm'+a,'Hand'+a],[smooth(16,43,x+(z-194)*.53),smooth(47,74,x+(z-197)*.78),smooth(270,324,z+.31*(x-96)),smooth(379,403,z+.26*(x-137))])
 return f
M.grp='01   /   Portrait'
def neckwt(p,u,v):
 z=p[...,2]
 return chain(['Chest','Neck','Head'],[smooth(183,157,z),smooth(156,133,z)])
def necktex(u,v,p,n):
 x,y,z=np.moveaxis(p,-1,0)
 sh=smooth(1,-1,z-162+.68*abs(x)+.25*(y+12))
 return tint('ffd0af','bd7258',sh*.88)
loft('Neck',[(120,0,7,17,17),(140,0,5,15.8,16),(160,0,5,16.1,16.7),(177,0,6,19,19),(197,0,5,36,30)],16,6,necktex,(120,110),neckwt)
# soft heart-shaped jaw, tapered chin. nose, lips and orbital planes modelled in profile
face_rows=[
 (53,0,8,7,12,.99),(64,0,6,25,29,.98),(76,0,5,33,38,.93),
 (88,0,4,36,40,.85),(98,0,4,36,39,.82),(106,0,4,35.3,38.5,.8),
 (113,0,3,34.8,38,.82),(119,0,3,33.8,37.8,.84),(124,0,2,31.6,36.5,.85),
 (130,0,1,29,34.4,.87),(135,0,-.6,26.5,31.8,.88),
 (141,0,-5,21.6,26.1,.93),(146,0,-11,14.8,19.5,.96),
 (151,0,-21,7,8.1),(153,0,-25,3,3.1),(153.4,0,-26,.55,.55)]
def sculpt(p,t,u,v):
 x,y,z=np.moveaxis(p,-1,0)
 front=clamp(cs(t)*4)
 orbit=gauss(z,105,6)*gauss(abs(x),18,9)
 nose=(gauss(z,120.7,4.6)*4.7+gauss(z,117,9)*2.2)*gauss(x,0,3.6)
 lips=(gauss(z,131,2.7)*1.6+gauss(z,135,2.2)*1.9-gauss(z,138.6,1.5)*.75)*gauss(x,0,7)
 p[...,1]+=front*(orbit-nose-lips-.7*gauss(z,113,6)*gauss(abs(x),17,9))
 return p
from facepaint import facepaint,earpaint
zs=V([53,64,76,86,95,100,104,108,112,116,118.5,120.5,122.5,125.5,129,131,133,135,138,141,144,147,150,152.3,153.4])
face=loft('Cheeks',face_rows,np.r_[np.arange(0,12,2),np.arange(12,36),np.arange(36,49,2)]/48,(zs-53)/100.4,facepaint,(1140,588),deform=sculpt)
for s in [1,-1]:
 M.s=s
 blob('Ear',(34.45,.8,115),(5.85,7.8,10.4),earpaint,12,7,(65,85),rot=[[.96,0,-.28],[0,1,0],[.28,0,.96]])
M.s=1
M.grp='02   /   Undersuit'
M.bone=torso
knit='353340'
loft('Rollneck',[(155.8,0,5,18,18.6),(157,0,5,19.4,20),(173,0,4,20,21),(179,0,4,23,24),(189,0,4,42,33),(204,0,1,54,38),(224,0,-2,53,44),(241,0,-3,51,46),(262,0,1,47,39),(280,0,3,43,34),(306,0,3,46,36),(319,0,3,46,37),(324,0,4,48,39),(329,0,4,47,40),(346,0,3,55,45),(361,0,2,61,49),(367,0,2,62,50)],22,(V([155.8,158,169,174,179,188,204,225,244,266,283,298,307,317,324,330,347,360,367])-155.8)/(367-155.8),knits,(448,350))
loft('Ribbed waistband',[(351,0,2,58,48),(354,0,2,61,50),(365,0,2,64,52),(367,0,2,63,51)],28,4,band,(305,45),deform=lambda p,t,u,v:p+arr(0,0,3*cs(t*2)))
M.grp='03   /   Utility pants'
def pants(s):
 M.s=s
 M.bone=legwt(s)
 # sewn crotch, oblique knee folds
 half=herm([[49,40,3],[66.4,50,2],[78,54,1],[82,53,1],[83,53,1]],[345,378,403,417,440])
 rows=[(345,35,3,30,41),(365,36,2,34,45),(389,39,2,37,48),(407,41,1,39,49),(424,42,0,41,48),
 (440,43,-.5,41,48),(473,47,-1,40,45),(516,53,-2,40,44),
 (537,56,-3,39,44),(558,57,-4,37,41),
 (570,58,-5,37,42),(589,64,-2,37,46),(605,67,1,34,42),
 (624,66,3,34,40),(642,70,4,36,42),(667,74,6,32,39),(674,75,6,32,38),
 (695,76,7,39,42),(707,77,6,40,39),(719,78,6,35,37),(728,78,6,25,28),(734,79,6,25,28),
 (742,79,6,21,24),(755,80,6,21,23),(769,80,6,19,20)]
 def crease(p,t,u,v):
  x,y,z=np.moveaxis(p.copy(),-1,0)
  A,B,C=np.moveaxis(half(mn(z,440)),-1,0)
  q=clip((t+pi*.5)*.62+.48,0,pi)
  # at upper part bridge the centre seam with a short saddle
  q=clip((t+.75)*pi/4.65,0,pi)
  hipx=A*sn(q)
  hipy=C-B*cs(q)
  inner=t<-.75
  hipy=np.where(inner,C-B*clip((t+pi)/(pi-.75),0,1),hipy)
  # last portion of circle meets inside seam
  q=clip((np.where(t<-1.55,t+2*pi,t)+.65)*pi/(pi+1.3),0,pi)
  hipx=A*sn(q)
  hipy=C-B*cs(q)
  hipy=np.where((t<-.65)&(t>=-1.55),C-B*clamp((t+1.55)/.90),hipy)
  hipy=np.where((np.where(t<-1.55,t+2*pi,t)>pi+.65),C+B*clamp((2*pi-1.55-np.where(t<-1.55,t+2*pi,t))/.94),hipy)
  h=smooth(419,451,z)
  # lower ring bends to join opposite half along inseam
  x=mix(hipx,x,h);y=mix(hipy,y,h)
  x-=.27*(1-h)*smooth(3,.1,x)
  zz=z-5*gauss(sn(t),-1,.32)*gauss(z,435,20)
  for base,slope,depth,width in [(445,.61,4,8),(550,-.8,3,13),(585,.85,6,9),(613,-1.,6,10),(661,.74,4,10),(689,-.45,6,7),(717,.36,4,6),(738,-.26,3,4)]:
   val=gauss(z,base+sn(t)*slope*34+s*2,width)*(.5+.5*cs(t*2+.5)**2)
   val*=smooth(418,438,z)
   x-=depth*sn(t)*val;y+=depth*cs(t)*val
  inner=(t>=-2.445)&(t<=-.6975)
  x=np.where(inner&(z<=418.00001),0,x)
  return arr(x,y,zz)
 leg=loft('Cargos',rows,18,(V([345,361,378,395,408,418,425,435,450,470,500,525,546,559,570,581,593,605,616,627,642,657,674,687,696,706,715,723,730,736,743,753,769])-345)/424,denim,(422,656),deform=crease,caps=(False,True))
 # join left and right halves along seat, fly and saddle
 if not M.dense:
  g,name,xyz,F,uv,W,idx=M.g[-2]
  keep=(F[:,0]//18>=6) | (F[:,0]%18<2) | (F[:,0]%18>=7)
  # first vertex may be on either edge depending on winding
  keep=(F.min(axis=1)//18>=5) | (F[:,0]%18<2) | (F[:,0]%18>=7)
  M.g[-2]=(g,name,xyz,F[keep],uv[keep],W,idx)
for s in [1,-1]:pants(s)
M.s=1
M.grp='04   /   Gloves & fingers'
def hand(s):
 M.s=s;M.bone=armwt(s)
 a=sides(s)
 tube('Wrist',[(126,-3,363,11),(134,-5,384,10.4),(141,-6,401,12.3)],simple(skin),12,4,(65,70))
 tube('Fingerless mitt',[(136,-5,386,13,12.8),(141,-6,396,13.25,12.4),(146,-6.6,406,16.4,11.8),(150,-6.8,419,17,9.2),(154,-7,429,17.9,8.7)],gloves,12,7,(130,95),axis=(1,0,0),power=.74)
 tube('Binding',[(137,-5,388,12.8,12.3),(137.5,-5.3,390,13,12.5),(140,-6,397,13.1,12.5),(142,-6,401.5,14.2,13.4)],simple('444049',ends=.14),12,3,(94,31),axis=(1,0,0))
 paths=[[(139,-7,424),(139,-8,442),(138,-10,454)],[(147,-7,427),(151,-8,445),(154,-11,462)],[(157,-7,425),(164,-8,444),(172,-12,459)],[(166,-7,422),(176,-7,438),(188,-11,451)],[(155,-4,404),(172,-3,413),(188,-6,418)]]
 for i,(A,B,C) in enumerate(paths):
  r=[3.2,3.7,3.85,3.64,4.1][i]
  f=['Little','Ring','Middle','Index','Thumb'][i]
  a0=f+'.01'+a;a1=f+'.02'+a
  finger=lambda p,u,v:chain(['Hand'+a,a0,a1],[smooth(0,.27,v),smooth(.38,.68,v)])
  pts=[(*A,r*1.06),(*B,r),(*C,r*.79),(*(V(C)+unit(V(C)-V(B))*r*.7),r*.39)]
  tube(f,pts,simple(skin),7,6,(41,61),w=finger)
  P0=mix(V(A),V(B),-.23);P1=mix(V(A),V(B),.26 if i!=4 else .61)
  if i==4:P0=V([149,-4,401]);r=6.4
  tube(f+' hem',[(*P0,r*1.36),(*mix(P0,P1,.77),r*1.27),(*P1,r*1.21)],simple('322f38',ends=.14),7,2,(50,28),w='Hand'+a)
for s in [1,-1]:hand(s)
M.s=1
