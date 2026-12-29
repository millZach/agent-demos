import numpy as np,pickle
from collections import Counter,defaultdict
bones,meshes,tex=pickle.load(open('work/patterns.bin','rb'))
for n,d in meshes.items():
    F=d['faces'];V=np.array(d['pts']);UV=d['uv']
    cnt=Counter();ed=defaultdict(list);baduv=Counter();badtri=Counter()
    for fi,(f,(name,uv)) in enumerate(zip(F,UV)):
        for a,b in zip(f,f[1:]+f[:1]):ed[min(a,b),max(a,b)].append((b>a,fi))
        for a,b,c in zip(f[1:-1],f[2:],f[:1]*(len(f)-2)):
            if np.linalg.norm(np.cross(V[a]-V[c],V[b]-V[c]))<1e-5:badtri[name]+=1
        if len(set(map(tuple,uv)))<3:baduv[name]+=1
    for e,l in ed.items():
        if len(l)==2 and l[0][0]==l[1][0]:cnt[UV[l[0][1]][0],UV[l[1][1]][0]]+=1
    print(n,'nonmanifold edges',Counter(len(l) for l in ed.values()),'same',cnt,'badtri',badtri,'baduv',baduv,'unref',len(V)-len(set(sum((list(f) for f in F),[]))) if False else len(V)-len(set(x for f in F for x in f)))
