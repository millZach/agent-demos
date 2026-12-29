from core import *
def metal(u,v,p,n):
 a=sun(n)
 rgb=tint('693917','c18534',smooth(-.3,-.11,a))
 rgb=paste(rgb,col('ffce6b'),smooth(.29,.45,a))
 rgb=paste(rgb,col('fff5bd'),.98*smooth(.88,.96,dot(n,V([-.32,-.77,-.55]))))
 rgb=paste(rgb,col('643610'),.55*smooth(-.7,-.94,a))
 return rgb
def silver(u,v,p,n):
 a=sun(n)
 return tint('423e42','c2b9b4',.22+.5*smooth(-.12,.06,a)+.28*smooth(.8,.89,a))
def bronze(u,v,p,n):
 return dark(metal(u,v,p,n),.82)
def button(name,center,r,d=0,clr=bronze):
 mat=[[cos(d),-sin(d),0],[sin(d),cos(d),0],[0,0,1]]
 mid=V(center)
 blob(name+' rim',mid,(r,.47*r,r),simple('332420'),8,3,(36,25),rot=mat)
 blob(name,mid+.34*r*V([sin(d),-cos(d),0]),(.77*r,.36*r,.77*r),clr,8,3,(45,27),rot=mat)
def arrow():
 M.bone='Head';M.grp='13   /   Arrow pin'
 def pin(x):return V([x,-41+(x-21)*.36,74.3-(x-21)*.096])
 pts=[pin(x) for x in [25,38,51,55]]
 pipe('Shaft',pts,1.1,metal,8,4,tex=(35,72))
 tube('Broadhead',[(*pin(20.8),.19,.26),(*pin(27.8),3.25,1.55),(*pin(27.1),1.4,1.)],metal,8,3,(59,48),axis=(0,0,1),power=.86,k=.5)
 for k in [0,1,2]:
  for s in [-1,1]:
   A=pin(44.9+k*2.4)
   B=pin(47.5+k*2.4)+V([0,0,3.43*s])
   tube('Fletching',[(*A,1.25,.76),(*B,1.06,.74)],metal,6,1,(26,25),axis=(1,0,0),power=.37)
 x=36;P=pin(x)
 blob('Pivot',P+(0,-.86,0),(2.45,1.94,2.45),metal,12,7,(48,38))
 pipe('Drop',[P,P+(.0,-.12,3),P+(.12,.25,10.5)],.93,metal,8,3,tex=(33,49))
 blob('Drop end',P+(.14,.25,10.6),(4.31,1.6,1.25),metal,10,5,(51,25))
 # clasp goes back into hair
 pipe('Barrette',[P,P+(2,8,1)],1.25,bronze,6,1,tex=(19,18))
arrow()
