exec(open('audit.py').read().split('for f in [0]')[0])
for f in [20,34,40,55,60]:
    show(hands,f)
    e,fa,vs=surf(10,lambda v:sizes[idx[v]]>100)
    def vstr(x,arr):
        return tuple(round(k,2) for k in handxyz(basepoint(arr[x].co if hasattr(arr[x],'co') else arr[x])))
    seen=set()
    for a,b in e.overlap(e):
        if a>=b or set(fa[a])&set(fa[b]) or vs[fa[a][0]].x<0:continue
        i=fa[a][0];j=fa[b][0]
        if (i,j) in seen:continue
        seen.add((i,j))
        print(f,i,j,vstr(i,meshobj(10).data.vertices),vstr(j,meshobj(10).data.vertices),'->',vstr(i,vs),vstr(j,vs))
