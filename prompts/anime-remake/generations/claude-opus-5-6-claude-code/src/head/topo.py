import numpy as np
from collections import defaultdict
d=np.load('raw.npz'); P=d['P'][:13380]; F=[tuple(f[f>=0]) for f in d['F']]
nb=defaultdict(set); ef=defaultdict(list)
for k,f in enumerate(F):
    for a,b in zip(f,f[1:]+f[:1]): nb[a].add(b);nb[b].add(a);ef[frozenset((a,b))].append(k)
def loop(a,b):
    L=[a,b]
    while True:
        p,c=L[-2],L[-1]
        if len(nb[c])!=4: return L,'open'
        fs=set(ef[frozenset((p,c))])
        n=[x for x in nb[c] if x!=p and not fs&set(ef[frozenset((c,x))])]
        if len(n)!=1: return L,'odd'
        if n[0]==L[0]: return L,'closed'
        if n[0] in L or len(L)>200: return L,'?'
        L.append(n[0])
def adj(a,near): return min(nb[a],key=lambda x:np.linalg.norm(P[x]-P[near]))
if __name__=='__main__':
    for a,b in ((13352,13353),(6785,6784),(11465,11466),(6787,6786),(6789,6788),(11515,11514),(6874,6873),(6930,6929),(6947,6946),(6953,6952)):
        L,s=loop(a,b) if b in nb[a] else ([],nb[a]); Q=P[L] if L else 0
        print(a,b,s,len(L), (Q.min(0).round(4),Q.max(0).round(4)) if L else '')
        if a in(6785,13352): print(L)
    print('mouth')
    for a in (467,509,468,474,520,493,494,513,495):
        n=[x for x in nb[a] if abs(P[x][0]-0)>.001]; 
        for b in n:
            if P[b][0]>0: L,s=loop(a,b); print(a,b,s,len(L),P[a].round(4),P[L].min(0).round(4),P[L].max(0).round(4)); 
            if P[b][0]>0 and a in (474,468,509): print(L)
    mid=[i for i in range(13380) if abs(P[i][0])<1e-5 and P[i][2]>1.5]
    mid.sort(key=lambda i:-P[i][2])
    print([(i,round(P[i][1],4),round(P[i][2],4)) for i in mid])
