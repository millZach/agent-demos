exec(open('audit.py').read())
def trans(pos):return (pos-np.array([149,-4,312]))@np.array(handBasis)
lbs=np.array(weights_of(hands))
for t in [0,17,18,36,54]:
 select('Hands',t);p=trans(verts(hands))
 for name in ['Thumb','Index','Middle','Ring','Pinky']:
  v=p[(lbs==name)&(p[:,0]>-23)]
  if name=='Thumb':
   thumb=v
   print('frame',t,'thumb')
   if t in [18,36]:print(np.round(v[-96:].reshape((12,8,3)).mean(1),2))
  if name in ['Middle','Index','Ring']:
   rr=np.linalg.norm(v[:,None]-thumb[None,-54:],axis=2);x,y=np.unravel_index(rr.argmin(),rr.shape)
   print(name,'thumb-dist',round(rr.min(),2),'closest',np.round(v[x],1),np.round(thumb[-54+y],1))
