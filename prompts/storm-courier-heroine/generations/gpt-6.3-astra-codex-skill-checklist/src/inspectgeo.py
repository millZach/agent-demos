import pickle,numpy as np
m=pickle.load(open('model.bin','rb'))
def makegeo(names):
 t=[]
 for name,g in m.items():
  if name[:2]not in names:continue
  for f in g['faces']:
   for j in range(1,len(f)-1):t.append(g['verts'][[f[0],f[j],f[j+1]]])
 return np.array(t)
def project(t,x,z):
 q=t[:,:,[0,2]]
 a,b,c=q.transpose(1,0,2)
 def cross(u,v):return u[:,0]*v[:,1]-u[:,1]*v[:,0]
 p=[x,z];det=cross(b-a,c-a);det[np.abs(det)<1e-6]=1.e-7
 u=cross(p-a,c-a)/det;v=cross(b-a,p-a)/det
 mask=(u>=0)&(v>=0)&(u+v<=1)
 y=(t[:,:,1]*np.column_stack((1-u-v,u,v))).sum(1)[mask]
 return (round(min(y),1),round(max(y),1))if len(y)else (0,0)
if __name__=='__main__':
 t=makegeo(['06','07','09','11'])
 for i,f in enumerate(m['15   Crossbody  /  harness']['verts'][:28*6].reshape(-1,6,3)):
  x,y,z=f.mean(0)
  print(i,*(round(float(q),2) for q in (x,y,z,*project(t,x,z))))
