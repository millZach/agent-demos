exec(open('surfcheck.py').read().split("print('self")[0])
from collections import defaultdict
root=list(range(len(p)))
def leader(i):
 while root[i]!=i:
  root[i]=root[root[i]]
  i=root[i]
 return i
def join(i,j):root[leader(i)]=leader(j)
for x,y,z in t.tolist():join(x,y);join(y,z)
orig=np.array([leader(i) for i in t[:,0]])
for i,j in zip(a,d):join(t[i][0],t[j][0])
final=np.array([leader(i) for i in t[:,0]])
print('contact groups',len(set(final)))
skin=Counter(final).most_common()[0][0]
for key in np.unique(final):
 if key==skin:continue
 ix=np.where(final==key)[0]
 print('floating',len(ix),[(i,c[i][0]) for i in set(cc[ix].tolist())],p[t[ix]].mean((0,1)).round(1))
