p='boots.py';s=open(p).read()
s=s.replace('bh=(8.5*W1+4.48*W2+bend*.71*side)*f*(1-.56*top)','''# Diagonal folds follow a single continuous cloth grain instead of independent rings.
            bh=(5.85*W1+2.64*W2+bend*.51*side+3.1*sin(t*q+h*.072+.8*q))*f*(1-.52*top)''')
s=s.replace('amp*rad*(1-top*.64)*(.44+.56*W2+.39*cos(t*3+j*2.6))','amp*rad*(1-top*.56)*(.87+.47*W2+.31*cos(t*3+j*2.6))')
s=s.replace('row.append([x*q+(r+wrinkle)', '''wrinkle+=1.98*exp(-((h-686)/12.)**2)*(.77+.35*sin(t*5.-q))
            row.append([x*q+(r+wrinkle)''')
s=s.replace('P[1:-1,:,2]=np.maximum(P[:-2,:,2]+.85,P[1:-1,:,2])','''# Enforce positive row spacing on both sides of every break, keeping the mean height.
    ref=a([k[0] for k in data])
    spacing=np.maximum(.86,.40*np.diff(ref))
    for _ in range(12):
        for parity in (0,1):
            j=np.arange(parity,len(P)-1,2)
            d=np.maximum(0,spacing[j,None]-(P[j+1,:,2]-P[j,:,2]))*.5
            P[j+1,:,2]+=d;P[j,:,2]-=d
    assert np.diff(P[:,:,2],axis=0).min()>.39
    P[2:-1,:,2]=.79*P[2:-1,:,2]+.105*(np.roll(P[2:-1,:,2],1,1)+np.roll(P[2:-1,:,2],-1,1))''')
s=s.replace('P[1:-1]=.56*P[1:-1]+.22','P[1:-1]=.62*P[1:-1]+.19')
s=s.replace('radians(11.2)','radians(14.25)').replace('k-=.46*ramp','k-=.59*ramp').replace('shape=.979+.05','shape=.951+.053')
s=s.replace('t*(.54+.64*ramp(753,764,h)),.18+.64*ramp(753,757,h)-.39*abs(t)**9','t*(.55+.54*ramp(753,764,h)),.21+1.12*ramp(753,757,h)-1.57*abs(t)**9')
s=s.replace("grid(G,'cap',weight,flip=sg<0)","""# A stitched edge sinks into the vamp all the way around the toe.
    G=a(G)
    for k in [0,-1]:
        G[:,k]=.18*G[:,k]+.82*G[:,1 if k==0 else -2]
        G[:,k,0]-=.76*sg*(1 if k==-1 else -1)
        G[:,k,1]+=1.23
    grid(G,'cap',weight,flip=sg<0)""")
s=s.replace('1.16+(1.64+off)*sin','1.35+(1.75+off)*sin')
s=s.replace('p[2]-=1.+sin(pi*f)*(1.4+off*.4)','p[2]-=1.+sin(pi*f)*(1.39+off*.4+.76*sin(end[2]*.31+sg*1.15))')
s=s.replace('555,519,p[1]','552,519,p[1]').replace('up=5.3*toe','up=6.8*toe').replace('z-5.3*ramp(555,519,Y)','z-7.3*ramp(552,519,Y)').replace('(.7,1.),(1.,.976)','(.7,1.),(1.,.976)')
open(p,'w').write(s)
p='apron.py';s=open(p).read()
s=s.replace('G[7:-2,:,0]=.52*G[7:-2,:,0]+.24*(G[6:-3,:,0]+G[8:-1,:,0])','''for _ in range(3):
        G[7:-2,:,0]=.52*G[7:-2,:,0]+.24*(G[6:-3,:,0]+G[8:-1,:,0])
    G[7:,:,0]=np.sign(G[7:,:,0])*np.minimum(abs(G[7:,:,0]),63.+np.maximum(0.,269.-G[7:,:,2])*.14)
    # Offset from the pocket, small diagonal bunches where the belt draws in.
    X,Y,Z=G.transpose(2,0,1)
    F=ramp(257,268,Z)*ramp(294,282,Z)*ramp(576,558,Y)
    Y-=F*(2.61*np.sin(.48*Z+.093*X)+1.5*np.cos(.28*Z-.20*X)+1.5)''')
s=s.replace('r=1.16+.75','r=1.55+1.05').replace('6*max(0,c)**3','7.24*max(0,c)**3').replace('+.45*sin(t*11','+.45*sin(t*11')
s=s.replace('h+=.4*sin(3*t)','h+=.81*sin(3*t)+1.22*sin(5*t+.67)*q')
s=s.replace('P[12:22,:,2]+=.48','''P[12:22,:,2]+=.58
        # Keep the top and rear shoulder transition tangent. Seat the strap edges under load.
        sel=np.logical_and(P[:,2,1]>616.,P[:,2,2]<159.)
        for i in np.where(sel)[0]:
            P[i,0]=.54*P[i,0]+.46*(P[i,1]+(P[i,1]-P[i,2])*.136)
            P[i,4]=.54*P[i,4]+.46*(P[i,3]+(P[i,3]-P[i,2])*.136)
        for _ in range(2):
            j=np.where(sel)[0]
            P[j]=.48*P[j]+.26*(P[j-1]+P[j+1])
        P[0,[0,4],2]-=1.35''')
s=s.replace('stud(p,D[j,2],2.12,1.36','stud(p,D[j,2],2.42,1.57')
s=s.replace('ob.verts[j]=p-unit([x,y-600,0])*w*6.', '''q=p-unit([x,y-600,0])*w*6.
        if 226<h<293:q[0]=np.sign(q[0])*min(abs(q[0]),61.7+max(0,247-h)*.13)
        ob.verts[j]=q''')
open(p,'w').write(s)
