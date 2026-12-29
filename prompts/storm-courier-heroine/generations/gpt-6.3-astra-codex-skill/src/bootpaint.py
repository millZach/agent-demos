from paint import *
def boottex(u,v,p,n):
 x,y,z=np.moveaxis(p,-1,0)
 rgb=base(n,'3a3639','252329')
 a=abs(u-.5)
 rgb=seam(rgb,y,-55.5+9*cs(x*.11),.8,.64)
 rgb=seam(rgb,a,.107+smooth(793,825,z)*.036,.003 if False else .0002,.0)
 rgb=stripe(rgb,a,.115+.021*sn(v*4.3),.004,'171519',.91,.003)
 rgb=stripe(rgb,a,.126+.021*sn(v*4.3),.002,'80665c',.53,.002)
 rgb=stripe(rgb,a,.263-.071*gauss(z,802,11),.0036,'1d191a',.86,.0025)
 heel=z-(.032*(y-31)**2+808)
 rgb=paste(rgb,col('29262a'),.65*smooth(-1.4,-.8,heel))
 rgb=seam(rgb,heel,0,.93,.68)
 rgb=seam(rgb,heel,4.6,.63,.43)
 rgb=seam(rgb,z,833+4*cs(u*7*pi),.42,.4)
 return rgb
def bootrim(u,v,p,n):
 rgb=base(n,'433d40','2a2527')
 rgb=stripe(rgb,v,.16,.038,'242027',.87,.013)
 rgb=stripe(rgb,v,.245,.016,'665b59',.85,.015)
 rgb=stripe(rgb,v,.83,.02,'27252a',.81,.014)
 return rgb
def outsole(u,v,p,n):
 rgb=base(n,'514a4a','372f30')
 t=mn(abs(u-.5),mn(u,1-u))
 rgb=stripe(rgb,v,.23,.052,'302c2f',.94,.036)
 rgb=stripe(rgb,v,.31,.047,'756960',.87,.033)
 rgb=stripe(rgb,v,.85,.038,'2f292b',.92,.03)
 rgb=paste(rgb,col('2b2528'),.82*smooth(.47,.58,v)*smooth(.85,.95,cs(t*98)))
 return rgb
def cord(u,v,p,n):
 return tint('54321d','cf9753',smooth(-.24,-.01,sun(n))*.87+.13*gauss(sun(n),.72,.14))
