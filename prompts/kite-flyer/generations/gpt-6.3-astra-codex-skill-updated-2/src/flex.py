from clearparams import *
import clearparams as cm
cm.setup()
for f in [19,37]:
 for dig in cm.hands:
  print(dig,[cm.base[gl.names[dig+str(j)+'.L']][f-1].as_rotvec(degrees=True).round(2) for j in [1,2,3]])
 for axis in [0,1,2]:
  for d in [-10,-5,5,10]:
   deltas={dig+str(k):(np.eye(3)[axis]*d) for dig in cm.hands[:4] if (dig!='Index' or f==19) for k in [1,2]}
   print('%2d %2d %2d'%(f,axis,d),*['%6.2f'%c for c in evaluate(f,deltas)])
