from audit import *
for a in g['animations']:
 m,b=sample(a)
 def envelope(prefix):
  g=np.array([i for i,n in enumerate(ids) if n.startswith(prefix)])
  sel=np.any(np.isin(J,g)&(W>.3),axis=1)
  return skinpts(m,sel)
 print(a['name'])
 tail=envelope('Tail')
 low=tail[:,:,1].min(1)
 print('tail low',low.min(),low.argmin(),'peak',low.max())
 hand=envelope(('Index.03.R','Long.03.R','Outer.03.R','Thumb.03.R'))
 print('max reach',hand[:,:,2].max(),np.unravel_index(hand[:,:,2].argmax(),hand.shape[:2])[0])
 if a['name']=='Attack':
  traj=b[:,ids.index('Long.03.R'),:3,3]
  for i in [0,7,8,9,19,21,22,23,24,25,29,31,33,41,44,*range(45,58),62,66,69,75,84]:
   print(i,traj[i].round(2),np.round(np.max(tail[i,:,2]),2),'pelvis', round(b[i,ids.index('Pelvis'),1,3],2), 'skull height',round(b[i,ids.index('Skull'),1,3],2))
 print('range',a['samplers'][0])
