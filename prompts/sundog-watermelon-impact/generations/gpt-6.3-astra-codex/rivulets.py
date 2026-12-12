"""Dark syrup creeping through the wood grain, then falling from the ragged rim."""
runmat=mat('Syrup in the split grain',(.329,.016,.006),.154)
setbs(runmat,'Coat Weight',.648)
setbs(runmat,'Coat Roughness',.142)
runs=[];dropguide=[]
random2=random.Random(918)
for i in range(24):
    front=i<14
    side=1 if i%2 else -1
    across=random2.uniform(-.125,.125)
    anchor=V((across,-.139,1.17) if front else (.146*side,across,1.17))
    rad=random2.uniform(.00079,.00259)
    maxlen=random2.uniform(.052,.623)
    start=random2.randint(415,486)
    path=[]
    for j in range(19):
        u=j/18
        pt=anchor+V((.0022*sin(i+u*11)+u*.011 if front else side*.00074,.0013*cos(5*u+i) if front else .0072*sin(i+u*5),-u*maxlen))
        path.append((pt.x,pt.y,pt.z,(1.19-.59*u)*(.76+.22*sin(11*u+i))))
    o=lines('Thin trail',[path],runmat,post,rad,1)
    tip=oval('Juice bead',anchor,(rad*1.57,rad*1.55,rad*2.5),juice,post,seg=12)
    runs.append((o,tip,path,start,random2.randint(37,85)))
for j in range(19):
    a=random2.uniform(0,tau)
    x=.299*cos(a);y=.209*sin(a)
    start=random2.randint(450,568)
    radius=random2.uniform(.0029,.0064)
    bead=oval('Last falling droplets',(x,y,1.259),(radius,radius,radius*1.77),juice,post,seg=14)
    dropguide.append((bead,x,y,start,radius))
def finaldrops(f):
    for o,tip,path,start,lifetime in runs:
        u=ss(start,start+lifetime,f)
        visible=u>0
        for piece in [o,tip]:
            if piece.hide_render==visible:piece.hide_render=not visible
        if not visible:continue
        o.data.bevel_factor_end=u
        tip.location=V(path[0][:3]).lerp(V(path[-1][:3]),u)
        t=u*(len(path)-1)
        idx=min(len(path)-2,int(t))
        tip.location=V(path[idx][:3]).lerp(V(path[idx+1][:3]),t-idx)
    for bead,x,y,start,radius in dropguide:
        visible=(start-13<=f<=start+16)
        if bead.hide_render==visible:bead.hide_render=not visible
        if visible:
            t=max(0,(f-start)/30.)
            bead.location.z=max(radius,1.258-4.905*t*t)
            s=ss(start-13,start-1,f)*(1-ss(start+13,start+16,f))
            bead.scale=(s,s,s*(1+t))

