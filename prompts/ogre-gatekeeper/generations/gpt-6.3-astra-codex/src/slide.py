from geometry_check import *
v=np.array([perframe(i) for i in range(33)])
v[:,:,2]+=np.arange(33)[:,None]*1.008/32
for s in (1,-1):
 foot=(s*positions[:,0]>0)&(positions[:,1]<.035)
 step=v[:,foot,:]
 bottom=step[:,:,1].min(axis=1)
 same=(step[:-1,:,1]<.003)&(step[1:,:,1]<.003)
 delta=np.linalg.norm(np.diff(step,axis=0),axis=2)
 active=same.sum(axis=1)>0
 print(s,'contact frames',np.where(bottom<.002)[0])
 print('movement while planted in mm',np.round((delta*same).max(1)[active]*1000,3))
print('stride confidence: max heel excursion',np.max(v[:,:,1]))
