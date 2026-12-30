exec(open('audit.py').read().split('for f in [0]')[0])
for f in [0,16,17,18,19,20,34,36,40,53,54,55,56,57,58,60]:
    show(hands,f)
    hx=surf(10,lambda v:sizes[idx[v]]>100 and v<1500)
    m=meshobj(10)
    verts=hx[2];faces=hx[1]
    def findmin(a,b):
        def ispart(v,n):return vname(m,v).startswith(n)
        v1=[x for x in faces if all(ispart(i,b) for i in x)]
        tree=BVHTree.FromPolygons(verts,v1)
        return round(min(tree.find_nearest(verts[i])[3]/S for i in range(1470) if ispart(i,a) and sizes[idx[i]]>100),2)
    print('pose',f,'tip-index',findmin('Thumb.03','Index'),'tip-mid',findmin('Thumb.03','Middle'),'dist palm',*(findmin(k+'.03','Hand') for k in ('Little','Ring','Middle','Index')),'intersects',bonecounts(10,10,hx,hx))
