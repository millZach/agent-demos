import pickle,math
from anatomy import *
v,w,f,*_=pickle.load(open("mesh.dat","rb"))['Bare hands and forearms']
def point(i):
 x,y,z=[l-r for l,r in zip(v[i],wrist)]
 return [cs*x-sn*z,y,sn*x+cs*z]
for i in list(range(1660,1700))+[647,676,677,646]:
 print(i,' '.join(f'{x:5.1f}' for x in point(i)),w[i])
