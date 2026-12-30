from audit import *
m,b=sample(g['animations'][0])
for frame in [0,46,50]:
 def inv(p):
  v=np.linalg.inv(m[frame,ids.index('Palm.L')])@np.r_[p,1]
  x,y,z=v[:3]/.0045
  x-=209;z+=580-662;y-=674-467
  return np.round([x*.625+z*.78,-x*.78+z*.625,y]).astype(int).tolist()
 print(frame)
 for name in ('Thumb','Index','Long','Outer'):
  print(name,[inv(b[frame,ids.index(f'{name}.{i:02d}.L'),:3,3]) for i in range(1,4)])
  ix=ids.index(name+'.03.L')
  ix=np.where((J[:,0]==ix)&(W[:,0]>.95))[0]
  tip=ix[np.argmin(pos[ix,1])]
  print('tip',inv(skinpts(m[frame:frame+1],np.array([tip]))[0,0]))
