from audit import *
M,b=sample(next(a for a in g['animations'] if a['name']=='Attack'))
D=np.array([-.78,0,.625]); Z=np.array([0,1,0]); U=np.array([.625,0,.78])
def check(f):
 pi=ids.index('Palm.L')
 def project(v):
  return np.round((((v-b[f,pi,:3,3])@M[f,pi,:3,:3])@np.stack([U,D,Z]).T)/.0045,1)
 for n in ['Thumb','Index','Long','Outer']:
  p=[ids.index(n+'.0'+str(i)+'.L') for i in (1,2,3)]
  print(n,'joints',project(b[f,p,:3,3]).tolist())
  for i in [2]:
   sel=np.any((J==p[i]) & (W>.53),axis=1)
   q=project(skinpts(M[[f]],sel)[0])
   print(' tip',q.min(0),q.max(0),q.mean(0).round(1))
for f in [0,47]:check(f)
