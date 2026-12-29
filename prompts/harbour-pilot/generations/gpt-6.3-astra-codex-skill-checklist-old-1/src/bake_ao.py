p='ao.py'
s=open(p).read().replace('occ={}', 'occ={}\nhiVis={}')
i=s.index("pickle.dump(")
s=s[:i]+'''    # Sample a denser intermediate surface so contact around rivets and
    # along thin welts stays local to the geometry casting the shadow.
    hiVis[obj.name]=subs={}
    for idx,(f,(m,uv)) in enumerate(zip(d['faces'],d['uv'])):
        if m not in ('coat-1','coat1','wool','sleeve','boot','topline','lapel','cuffs') or len(f)!=4:continue
        P=[me.vertices[i].co.copy() for i in f];N=[me.vertices[i].normal.copy() for i in f]
        step=5 if m in ('coat-1','coat1') else 3
        size=step+1
        sub=np.zeros((size,size),'f')
        radius=.034
        for i in range(size):
            q=i/step
            p0,p1=P[0].lerp(P[1],q),P[3].lerp(P[2],q)
            n0,n1=N[0].lerp(N[1],q),N[3].lerp(N[2],q)
            for j in range(size):
                t=j/step
                n=n0.lerp(n1,t).normalized()
                point=p0.lerp(p1,t)+n*.00041
                b=n.to_track_quat('Z','Y')
                val=0.
                for ray in hemis[::2]:
                    distance=tree.ray_cast(point,b@ray,radius)[3]
                    if distance is not None:val+=(1-distance/radius)**2
                sub[i,j]=1.-val/32
        subs[idx]=sub
pickle.dump((occ,weights,hiVis),open('work/occlusion.bin','wb'))
'''
open(p,'w').write(s)
p='shade.py';s=open(p).read().replace('occ,weights=','occ,weights,hiVis=').replace('from scipy.ndimage import gaussian_filter','from scipy.ndimage import gaussian_filter,map_coordinates').replace("for f,(m,coords) in zip(d['faces'],d['uv']):","for idx,(f,(m,coords)) in enumerate(zip(d['faces'],d['uv'])):").replace('            amount=weights[m]', '''            if idx in hiVis[name]:
                sub=hiVis[name][idx]
                params=[u+v,v] if i==1 else [u,u+v]
                visibility=map_coordinates(sub,(len(sub)-1)*np.array(params),order=1,mode='nearest')
            amount=weights[m]''')
open(p,'w').write(s)
