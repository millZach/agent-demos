from clearparams import *
import clearparams as cm
cm.setup()
for f in [19,37]:
 for name,qp in [('a',[-14,-14,0]),('b',[-8,-14,-12]),('c',[-6,-16,-16]),('d',[-16,-10,-6]),('e',[-9,-19,-5]),('f',[-12,-18,-10]),('g',[-12,-14,-10]),('h',[-10,-16,-7]),('i',[-16,-16,-5])]:
  deltas={dig+str(k+1):[d,0,0] for dig in cm.hands[:4] if (dig!='Index' or f==19) for k,d in enumerate(qp)}
  print(f,name,qp,*['%6.2f'%c for c in evaluate(f,deltas)])
