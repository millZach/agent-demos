# Ease the transition at the thumb saddle, webbing and knuckles
for s in (1,-1):
    handpatch=[p for p in patches if p['name']=='Skin'+LR(s)]
    ids={};weights={};edges=collections.defaultdict(set);refs=collections.defaultdict(list)
    for i,p in enumerate(handpatch):
        for j,r in enumerate(p['v']):
            for k,q in enumerate(r):
                a=tuple(q)
                if a not in ids:
                    ids[a]=len(ids);weights[a]=p['w'][j][k]
                refs[a].append((i,j,k))
                for r1,c1 in [(j,k-1),(j-1,k)]:
                    if r1<0 or c1<0 or (i==0 and 3<=j<=5 and k==13 and c1==12):continue
                    b=tuple(p['v'][r1,c1])
                    if a!=b:edges[a].add(b);edges[b].add(a)
    pts={q:V(q) for q in ids}
    for step in range(3):
        new=pts.copy();w2=weights.copy()
        for a in ids:
            i,j,k=refs[a][0]
            if i==0:
                t=max(sm(abs(a[0]),151,169)*sm(a[2],330,346)*sm(a[2],377,366)*.72,.38*sm(a[2],359,389))
            elif i==5:t=.61*sm(j,5,1)
            else:t=.36*sm(j,3,1)
            if t<.0001:continue
            new[a]=lerp(pts[a],np.mean([pts[b] for b in edges[a]],axis=0),t)
            blend=collections.Counter()
            for b in edges[a]:
                w=weights[b];blend.update(w if type(w)==dict else {w:1})
            result=mix(weights[a],{key:v/len(edges[a]) for key,v in blend.items()},t*.7)
            few=collections.Counter(result).most_common(4)
            w2[a]={key:v/sum(x[1] for x in few) for key,v in few}
        pts=new;weights=w2
    for a,co in pts.items():
        for i,j,k in refs[a]:
            handpatch[i]['v'][j,k]=co
            handpatch[i]['w'][j][k]=weights[a]

