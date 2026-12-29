from anatomy import *
M.grp='05   /   Cropped shell'
M.bone=torso
gold='ffc737';honey='bf7a15'
def gap(v):
 z=176+117*v
 return .11+.64*gauss(z,172,20)+.035*gauss(z,288,40)
def opening(u,v):return mix(gap(v),2*pi-gap(v),u)
def folds(p,t,u,v):
 x,y,z=np.moveaxis(p,-1,0)
 d=2.3*gauss(z+sn(t*2)*8,271,5)*sn(t)**2+1.8*gauss(z-12*sn(3*t),285,5)
 return p+arr(-sn(t)*d,cs(t)*d,.9*sn(5*t)*smooth(259,288,z))
shellrows=[(176,0,4,25,23),(180,0,4,36,29),(187,0,4,52,38),(193,0,4,61,42),(203,0,3,64,46),(219,0,1,62,50),(233,0,-2,60,55),(246,0,-3,58,56),(259,0,-1,55,52),(271,0,1,54,48),(279,0,2,56,48),(287,0,2,55,46),(293,0,2,52,44)]
shell=loft('Shell',shellrows,32,20,jactex,(496,281),arc=opening,caps=False,deform=folds)
hem=loft('Elastic',[(287,0,2,54.3,46),(289,0,2,55.7,47),(299,0,2,56.1,46.8),(303,0,2,55,46),(305,0,2,53,44)],32,4,elastic,(445,56),arc=lambda u,v:.17+u*(2*pi-.34),caps=False)
def rim(fun,offset,name,c=simple(honey),bottom=False,nu=28):
 def fn(u,v):
  t=1-v if bottom else v
  p=fun(u,np.ones_like(u) if bottom else np.zeros_like(u))
  return p*(1-V(offset)*t[...,None]) if bottom else p*mix(V([1,1,1]),V([.94,.94,1]),t[...,None])+arr(0,0,.8*t)
 surface(name,fn,nu,1,c,(295,45),cyclic=False,flip=True)
rim(hem,(.2,.24,.0),'Elastic inner',bottom=True,nu=32)
def lining(fun,rows):
 for i in [0,1]:
  def fn(u,v):
   p=fun(np.zeros_like(u)+i,v)
   return p+arr((2*i-1)*.55*(1-u if i==0 else u),(1-u if i==0 else u)*rows,0)
  surface('Facing',fn,1,20 if fun is shell else 4,simple(honey),(22,180),cyclic=False)
lining(shell,16);lining(hem,14)
# folded hood, open collar
def hoodshape(p,t,u,v):
 return p+arr(0,1.4*cs(t*3),(-4+6*cs(t)+1.3*sn(t*3))*(1-v)+7*v*gauss(t,pi,.63))
def hoodgap(u,v):
 a=.43-.15*v
 return mix(a,2*pi-a,u)
collar=loft('Standing collar',[(161,0,7,49,48),(164,0,7,49,49),(173,0,7,47,47),(179,0,7,45,45),(185,0,7,49,50),(193,0,6,46,49),(201,0,6,35,44),(207,0,6,30,42)],32,10,collartex,(462,128),arc=hoodgap,caps=False,deform=hoodshape)
def inside(u,v):
 p=collar(1-u,v)
 return p*V([.94,.94,1])+arr(0,0,.8)
surface('Collar lining',inside,32,10,simple('bc7b14'),(272,71),cyclic=False)
rim(collar,(.06,.06,-.005),'Piping',nu=32)
for side in [0,1]:
 def f(u,v):return mix(collar(0*u+side,v),inside(0*u+1-side,v),(1-u if side==0 else u)[...,None])
 surface('Hood placket',f,1,10,simple(gold),(20,60),cyclic=False)
def collar_bottom(u,v):
 return mix(collar(u,np.ones_like(u)),inside(1-u,np.ones_like(u)),v[...,None])
surface('Undercollar',collar_bottom,32,1,simple('ad7014'),(145,15),cyclic=False)
def hoodfall(p,t,u,v):
 return p+arr(0,0,8*cs(t)**2-9*sn(t)**2)
loft('Fold',[(173,0,32,36,18),(179,0,35,48,21),(186,0,35,50,22),(195,0,34,40,19),(202,0,33,26,17),(205,0,34,11,13)],24,7,hoodtex,(224,85),deform=hoodfall)
M.grp='06   /   Sleeves'
def sleeve(s):
 M.s=s;M.bone=armwt(s)
 def wrinkle(p,t,u,v):
  z=p[...,2]; d=gauss(z,289+sn(t*2)*9,7)*4.9+gauss(z,313+cs(t*2)*10,7)*4.1+gauss(z,343+sn(t*3)*10,11)*2.2
  return p+arr(-sn(t)*d,cs(t)*d,0)
 rows=[(188,50,2,7,10,.93,.11),(192,55,1,13,19,.99,.18),(198,58,1,17,24,1,.26),(206,62,1,19,28,1,.3),(219,68,2,20,29,1,.36),(239,75,2,22,30,1,.41),(244,77,2,24,32,1,.43),(267,87,3,23,30,1,.44),(280,93,4,24,31,1,.43),(293,96,4,25,31,1,.41),(302,99,3,23,29,1,.41),(314,104,0,23,27,1,.5),(333,116,-3,23,25,1,.53),(347,124,-5,21,24,1,.54),(354,128,-6,18,19,1,.47),(357,129,-6,15,17,1,.47)]
 sleeve=loft('Windbreaker',rows,16,23,sleevetex,(306,337),deform=wrinkle)
 tube('Cuff',[(125,-5,352,17.8,18),(127,-5,358,18,18),(132,-5,368,17,17),(133,-5,369,15,15)],elastic,14,4,(145,40),axis=(1,0,0))
 tube('Rib',[(130,-5,364,14,14),(133,-5,370,14,14),(137,-5,379,14,14),(137.5,-5,380,13,13)],simple(knit,ends=.13),14,4,(108,38),axis=(1,0,0))
for s in [1,-1]:sleeve(s)
M.s=1
