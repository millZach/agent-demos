from anatomy import *
from scipy.interpolate import LinearNDInterpolator
# Folding eyelid ribbons fitted to the rendered cheek surface
M.grp='16   /   Lids'
M.bone='Head'
P=next(g[2] for g in M.g if g[1]=='Cheeks')
P=P[(P[:,2]>84)&(P[:,2]<127)&(P[:,1]<-5)]
Y=LinearNDInterpolator(P[:,[0,2]],P[:,1])
def lidxyz(u,v,closed):
 q=u
 x=5.45+24.75*u
 t=sn(pi*clamp((q-.018)*1.045))
 top=101.65-5.83*t
 base=105.8-6.88*t
 z=top+(v*(6.47+13.46*t) if closed else .28+(base-top)*v)
 # Submerge the border. Only the eyelid touches the outside of the face.
 deep=mx(smooth(.073,.0,u),smooth(.911,1,u))
 deep=mx(deep,mx(smooth(.075,0,v),smooth(.93,1,v)))
 y=Y(x,z)+(.27 if not closed else -1.04+deep*1.87)
 assert np.isfinite(y).all()
 return arr(x,y,z)
def lidtex(u,v,p,n):
 x,y,z=np.moveaxis(p,-1,0)
 rgb=tint('ffd2b5','ffc6a6',.54*gauss(x,20,10)*gauss(z,113,4))
 rgb=paste(rgb,col('e8a07c'),.4*smooth(.47,.01,v)*sn(pi*u)**2)
 h=.905-.075*(2*u-1)**2-.047*sn(pi*u)
 thick=.043+.009*sn(pi*u)
 rgb=paste(rgb,col('efa27f'),.61*gauss(v,h-.125,.023))
 rgb=paste(rgb,col('52302a'),smooth(thick+.014,thick-.01,abs(v-h))*smooth(.06,.19,u)*smooth(.97,.9,u))
 rgb=paste(rgb,col('1e1516'),smooth(thick+.006,thick-.025,abs(v-h))*smooth(.05,.11,u)*smooth(.97,.91,u))
 rgb=paste(rgb,col('1a1214'),.95*line(v,.86-(u-.8)*.795,.021,.01)*smooth(.8,.83,u)*smooth(.946,.899,u))
 return rgb
steps=V([0.,.061,.25,.52,.75,.864,.939,1.])
nu=16
morphs=[]
for s in [1,-1]:
 M.s=s
 surface('Blink'+sides(s),lambda u,v:lidxyz(u,v,False),nu,steps,lidtex,(146,83),cyclic=False)
 u,v=np.meshgrid(np.linspace(0.,1.,nu+1),steps)
 morphs.append((lidxyz(u,v,True)*V([s,1,1])).reshape(-1,3).tolist())
M.s=1
with open('art/lids.bin','wb') as fp:pickle.dump(morphs,fp)
